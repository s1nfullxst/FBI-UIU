"""Private FBI UIU staff applications. Slash commands start in the configured server."""
from __future__ import annotations

import json
import logging
import re
from typing import Literal

import discord
from discord import app_commands
from server_assistant import IA_CHANNEL, has_manager_role


TRACKS = {"IA": "Internal Affairs", "Moderator": "Moderator"}
Track = Literal["IA", "Moderator"]
QUESTIONS = {
    "IA": (
        "Why do you want to join Internal Affairs?",
        "Two members describe the same incident differently. What would you check first?",
        "A complaint involves a close friend. How would you handle the conflict of interest?",
        "What would you put in a case summary, and who should see it?",
    ),
    "Moderator": (
        "Why do you want to moderate the UIU server?",
        "Two members are arguing in a public channel. What would you do first?",
        "A friend breaks a server rule. How would you handle it fairly?",
        "A member appeals a warning you issued. What would you record and who would you involve?",
    ),
}
NO_PINGS = discord.AllowedMentions.none()
LOG = logging.getLogger("uiu.applications")


def create_tables(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS staff_applications(
            id INTEGER PRIMARY KEY AUTOINCREMENT, member_id TEXT NOT NULL, track TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','pending','accepted','declined')),
            answers TEXT NOT NULL DEFAULT '[]', last_message INTEGER NOT NULL DEFAULT 0);
        CREATE UNIQUE INDEX IF NOT EXISTS staff_application_draft
            ON staff_applications(member_id) WHERE status='draft';
        CREATE UNIQUE INDEX IF NOT EXISTS staff_application_pending
            ON staff_applications(member_id,track) WHERE status='pending';
        CREATE TABLE IF NOT EXISTS ia_delivery_queue(application_id INTEGER PRIMARY KEY);
    """)
    # Older applicants agreed to share answers with their reviewer by DM.
    # Their submission snowflakes predate the review channel itself.
    with db:
        db.execute("BEGIN IMMEDIATE")
        columns = db.execute("PRAGMA table_info(ia_delivery_queue)").fetchall()
        if not any(column[1] == "notice_only" for column in columns):
            db.execute("ALTER TABLE ia_delivery_queue ADD COLUMN notice_only INTEGER NOT NULL DEFAULT 0")
            db.execute("""
                INSERT OR IGNORE INTO ia_delivery_queue(application_id, notice_only)
                SELECT id, 1 FROM staff_applications
                WHERE track='IA' AND status!='draft' AND last_message > 0 AND last_message < ?
            """, (IA_CHANNEL,))
        columns = db.execute("PRAGMA table_info(staff_applications)").fetchall()
        if not any(column[1] == "ia_message_id" for column in columns):
            db.execute("ALTER TABLE staff_applications ADD COLUMN ia_message_id INTEGER")
            db.execute("ALTER TABLE staff_applications ADD COLUMN ia_private_answers INTEGER NOT NULL DEFAULT 0")
            db.execute("CREATE UNIQUE INDEX ia_review_message ON staff_applications(ia_message_id) WHERE ia_message_id > 0")
            # Zero marks cards posted by a version which did not store their Discord IDs.
            db.execute("""UPDATE staff_applications SET ia_message_id=0 WHERE track='IA' AND status!='draft'
                          AND id NOT IN (SELECT application_id FROM ia_delivery_queue)""")
            db.execute("""INSERT INTO ia_delivery_queue(application_id, notice_only)
                          SELECT id,last_message < ? FROM staff_applications WHERE ia_message_id=0""", (IA_CHANNEL,))
        db.execute("""UPDATE staff_applications SET ia_private_answers=1 WHERE ia_private_answers=0
                      AND id IN (SELECT application_id FROM ia_delivery_queue WHERE notice_only=1)""")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ia_followups'").fetchone():
            db.execute("CREATE TABLE ia_followups(application_id INTEGER PRIMARY KEY, question TEXT NOT NULL, answer TEXT)")
            db.execute("""INSERT OR IGNORE INTO ia_delivery_queue(application_id,notice_only)
                          SELECT id,ia_private_answers FROM staff_applications WHERE track='IA' AND status='pending'""")


def dossier(row):
    embed = discord.Embed(title=f"{TRACKS[row['track']]} application #{row['id']}", color=0xC6AC72)
    for question, answer in zip(QUESTIONS[row["track"]], json.loads(row["answers"])):
        embed.add_field(name=question, value=answer, inline=False)
    return embed


def prompt(row):
    answers = json.loads(row["answers"])
    questions = QUESTIONS[row["track"]]
    if len(answers) == len(questions):
        destination = f"the IA review channel <#{IA_CHANNEL}>" if row["track"] == "IA" else "the Moderator reviewer"
        return {"content": f"**Final step: reply `submit` to send your application to {destination}.**\n"
                           "Your four answers are saved as a draft. Type `back` to edit the last answer "
                           "or `cancel` to discard the draft.",
                "embed": dossier(row)}
    return {"content": f"**{TRACKS[row['track']]} · {len(answers) + 1}/{len(questions)}**\n"
                       f"{questions[len(answers)]}\nReply in text. Type `back` or `cancel` at any time."}


def reviewer_id(bot, guild, track):
    return int(bot.records.setting(f"application_reviewer_{track}") or guild.owner_id)


async def dm_member(guild, uid, **payload):
    try:
        member = await guild.fetch_member(int(uid))
        await member.send(**payload, allowed_mentions=NO_PINGS)
        return True
    except discord.HTTPException:
        return False


def authorized(bot, interaction, track):
    return (interaction.guild is not None and interaction.guild.id == bot.guild_id
            and (interaction.user.id in (interaction.guild.owner_id, reviewer_id(bot, interaction.guild, track))
                 or has_manager_role(interaction.user)))


STATUS_LABEL = {"pending": "Awaiting review", "accepted": "Accepted", "declined": "Denied"}


def suggest_question(answers):
    evidence, conflict, summary = (answers + [""] * 4)[1:4]
    if re.search(r"\b(evidence|logs?|proof|recordings?|screenshots?)\b", evidence, re.I):
        return "If the record you checked supported only part of each witness’s account, how would you document what is still uncertain?"
    if re.search(r"\b(friend|recuse|hand over|step aside|someone else)\b", conflict, re.I):
        return "When handing a friend's case to another reviewer, what would you tell them and what would you leave out?"
    if re.search(r"\b(private|confidential|staff|need.to.know)\b", summary, re.I):
        return "How would you write one finding so an authorized reviewer can distinguish a confirmed fact from a witness's claim?"
    return "Using a fictional example, what would you check first if two witnesses disagree, and what would make you revise your conclusion?"


class SendQuestion(discord.ui.View):
    def __init__(self, bot, application_id, reviewer, question):
        super().__init__(timeout=300)
        self.bot, self.application_id, self.reviewer, self.question = bot, application_id, reviewer, question

    @discord.ui.button(label="Send to applicant", style=discord.ButtonStyle.primary)
    async def send_question(self, interaction, button):
        if (interaction.user.id != self.reviewer or interaction.channel_id != IA_CHANNEL
                or not authorized(self.bot, interaction, "IA")):
            await interaction.response.send_message("Only the requesting reviewer can send this question.", ephemeral=True)
            return
        db = self.bot.records.db
        row = db.execute("SELECT member_id FROM staff_applications WHERE id=? AND track='IA' AND status='pending'",
                         (self.application_id,)).fetchone()
        if not row or row[0] == str(interaction.user.id):
            await interaction.response.send_message("This application is unavailable for follow-up.", ephemeral=True)
            return
        with db:
            reserved = db.execute("INSERT OR IGNORE INTO ia_followups(application_id,question) VALUES(?,?)",
                                  (self.application_id, self.question)).rowcount
        await interaction.response.defer(ephemeral=True, thinking=True)
        if not reserved:
            text = "A follow-up was already requested on this application."
        else:
            delivered = await dm_member(interaction.guild, row[0], content=(
                f"**IA follow-up · Application #{self.application_id}**\n{self.question}\n"
                f"Reply here with `followup {self.application_id} your answer` (up to 600 characters). Only reviewers can read your response."))
            if not delivered:
                with db:
                    db.execute("DELETE FROM ia_followups WHERE application_id=? AND answer IS NULL", (self.application_id,))
            text = "Question sent. Open Follow-up on the card to check the reply." if delivered else "Their DMs are unavailable. You can try again."
        await interaction.followup.send(text, ephemeral=True)


class IAReview(discord.ui.View):
    def __init__(self, bot, *, private_answers=True, closed=False):
        super().__init__(timeout=None)
        self.bot = bot
        if not private_answers:
            self.remove_item(self.read)
        if closed:
            self.remove_item(self.followup)
        self.accept.disabled = self.deny.disabled = closed

    async def review(self, interaction, decision=None):
        if interaction.channel_id != IA_CHANNEL or not authorized(self.bot, interaction, "IA"):
            await interaction.response.send_message("Only authorized IA reviewers can use these buttons.", ephemeral=True)
            return
        row = self.bot.records.db.execute(
            "SELECT * FROM staff_applications WHERE ia_message_id=? AND track='IA' AND status!='draft'",
            (interaction.message.id,)).fetchone()
        if row is None:
            await interaction.response.send_message("This review card is unavailable.", ephemeral=True)
        elif decision is None:
            await interaction.response.send_message(embed=private_review(self.bot, row), ephemeral=True, allowed_mentions=NO_PINGS)
        elif decision == "followup":
            saved = self.bot.records.db.execute("SELECT question,answer FROM ia_followups WHERE application_id=?", (row["id"],)).fetchone()
            if saved:
                await interaction.response.send_message(f"**Question**\n{saved[0]}\n**Applicant reply**\n{saved[1] or 'Awaiting reply.'}",
                                                        ephemeral=True, allowed_mentions=NO_PINGS)
            elif row["status"] != "pending" or row["member_id"] == str(interaction.user.id):
                await interaction.response.send_message("Only another reviewer can request a follow-up on an open application.", ephemeral=True)
            else:
                question = suggest_question(json.loads(row["answers"]))
                await interaction.response.send_message(question, view=SendQuestion(self.bot, row["id"], interaction.user.id, question), ephemeral=True)
        else:
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                await decide_application(self.bot, interaction, row, decision)
            except ValueError as exc:
                await interaction.followup.send(str(exc), ephemeral=True)

    @discord.ui.button(label="View application", style=discord.ButtonStyle.secondary, custom_id="uiu:ia:read")
    async def read(self, interaction, button):
        await self.review(interaction)

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success, custom_id="uiu:ia:accept")
    async def accept(self, interaction, button):
        await self.review(interaction, "accepted")

    @discord.ui.button(label="Deny", style=discord.ButtonStyle.danger, custom_id="uiu:ia:deny")
    async def deny(self, interaction, button):
        await self.review(interaction, "declined")

    @discord.ui.button(label="Suggest follow-up", style=discord.ButtonStyle.secondary, custom_id="uiu:ia:followup")
    async def followup(self, interaction, button):
        await self.review(interaction, "followup")


def private_review(bot, row):
    embed = review_embed(row, False)
    extra = bot.records.db.execute("SELECT question,answer FROM ia_followups WHERE application_id=?", (row["id"],)).fetchone()
    if extra:
        embed.add_field(name=extra[0], value=extra[1] or "Awaiting reply.", inline=False)
    return embed

def review_embed(row, private_answers):
    if private_answers:
        embed = discord.Embed(title=f"Internal Affairs application #{row['id']}",
                              description="Select **View application** to read the applicant and all four answers privately.")
    else:
        embed = dossier(row)
        embed.description = f"Applicant <@{row['member_id']}>"
    embed.color = {"pending": 0xC6AC72, "accepted": 0x35834B, "declined": 0xC54343}[row["status"]]
    embed.set_footer(text=STATUS_LABEL[row["status"]])
    return embed


async def decide_application(bot, interaction, row, decision):
    if not authorized(bot, interaction, row["track"]):
        raise ValueError("Reviewer access required.")
    if str(interaction.user.id) == row["member_id"]:
        raise ValueError("Another reviewer must decide your application.")
    application_id = row["id"]
    db = bot.records.db
    with db:
        changed = db.execute("UPDATE staff_applications SET status=? WHERE id=? AND status='pending'",
                             (decision, application_id)).rowcount
        if not changed:
            raise ValueError("This application already has a decision.")
        if row["track"] == "IA":
            db.execute("INSERT OR IGNORE INTO ia_delivery_queue(application_id,notice_only) VALUES(?,?)",
                       (application_id, row["ia_private_answers"]))
    sent = await dm_member(interaction.guild, row["member_id"],
                           content=f"Your {TRACKS[row['track']]} application **#{application_id}** was **{decision}**.")
    if row["track"] == "IA":
        await deliver_ia(bot)
    delivery = "Applicant notified by DM." if sent else "Their DMs are unavailable. They can check `/applications status`."
    await interaction.followup.send(f"**{STATUS_LABEL[decision]}** · Application #{application_id}. {delivery}", ephemeral=True)


async def locate_review_cards(bot, channel, db):
    missing = {f"Internal Affairs application #{r[0]}": r[0] for r in
               db.execute("SELECT id FROM staff_applications WHERE ia_message_id=0")}
    if not missing:
        return
    async for post in channel.history(limit=None, after=discord.Object(id=IA_CHANNEL), oldest_first=False):
        if post.author.id == bot.user.id and post.embeds:
            application_id = missing.pop(post.embeds[0].title, None)
            if application_id is not None:
                with db:
                    db.execute("UPDATE staff_applications SET ia_message_id=? WHERE id=?", (post.id, application_id))
                if not missing:
                    break
    with db:
        db.executemany("UPDATE staff_applications SET ia_message_id=NULL WHERE id=?",
                       ((application_id,) for application_id in missing.values()))


async def deliver_ia(bot):
    async with bot.ia_delivery_lock:
        db = bot.records.db
        ids = db.execute("SELECT application_id,notice_only FROM ia_delivery_queue ORDER BY application_id LIMIT 30").fetchall()
        if not ids:
            return
        try:
            channel = bot.get_channel(IA_CHANNEL) or await bot.fetch_channel(IA_CHANNEL)
            if not isinstance(channel, (discord.TextChannel, discord.Thread)) or channel.guild.id != bot.guild_id:
                LOG.warning("IA delivery queued: configured channel is unavailable in this server")
                return
            await locate_review_cards(bot, channel, db)
            for entry in ids:
                row = db.execute("SELECT * FROM staff_applications WHERE id=? AND track='IA' AND status!='draft'",
                                 (entry[0],)).fetchone()
                if row is not None:
                    card = dict(embed=review_embed(row, entry["notice_only"]), allowed_mentions=NO_PINGS,
                                view=IAReview(bot, private_answers=entry["notice_only"], closed=row["status"] != "pending"))
                    if row["ia_message_id"]:
                        try:
                            posted = await channel.get_partial_message(row["ia_message_id"]).edit(**card)
                        except discord.NotFound as exc:
                            if exc.code != 10008:
                                raise
                            posted = await channel.send(**card, nonce=row["last_message"])
                    else:
                        posted = await channel.send(**card, nonce=row["last_message"])
                    LOG.info("IA review card #%d synced: %s (%s), message %s", row["id"], row["status"],
                             ", ".join(item.label for item in card["view"].children), posted.id)
                    with db:
                        db.execute("UPDATE staff_applications SET ia_message_id=? WHERE id=?", (posted.id, row["id"]))
                        # A decision can land while Discord is sending the previous card.
                        db.execute("""DELETE FROM ia_delivery_queue WHERE application_id=? AND notice_only=? AND EXISTS
                                      (SELECT 1 FROM staff_applications WHERE id=? AND status=?)""",
                                   (row["id"], entry["notice_only"], row["id"], row["status"]))
                    continue
                with db:
                    db.execute("DELETE FROM ia_delivery_queue WHERE application_id=?", (entry[0],))
        except discord.HTTPException as exc:
            LOG.warning("IA application delivery queued for retry in channel %d (Discord HTTP %s, code %s)",
                        IA_CHANNEL, exc.status, exc.code)


async def application_message(bot, message):
    if message.guild is not None or message.author.bot or not isinstance(message.channel, discord.DMChannel):
        return
    uid = str(message.author.id)
    db = bot.records.db
    followup = re.fullmatch(r"followup\s+(\d{1,18})\s+(.+)", message.content.strip(), re.I | re.S)
    if followup:
        answer = followup[2].strip()
        if not answer or len(answer.encode("utf-16-le")) // 2 > 600 or message.attachments:
            await message.channel.send("Send one text answer of up to 600 characters.")
            return
        with db:
            saved = db.execute("""UPDATE ia_followups SET answer=? WHERE application_id=? AND answer IS NULL
                AND application_id IN (SELECT id FROM staff_applications WHERE member_id=? AND status='pending')""",
                               (answer, int(followup[1]), uid)).rowcount
        await message.channel.send("Your follow-up answer is saved for the IA reviewers." if saved else "No unanswered follow-up is available for that application.")
        return
    row = db.execute("SELECT * FROM staff_applications WHERE member_id=? AND status='draft'", (uid,)).fetchone()
    if not row or message.id <= row["last_message"]:
        return
    content = message.content.strip()
    command = content.casefold()
    answers = json.loads(row["answers"])
    track = row["track"]
    # Update the draft before sending a reply, so a failed DM or restart preserves the last step.
    if command == "cancel":
        with db:
            db.execute("DELETE FROM staff_applications WHERE id=? AND status='draft'", (row["id"],))
        await message.channel.send("Draft discarded. You can start again with `/apply` in the server.")
        return
    if command == "submit" and len(answers) == len(QUESTIONS[track]):
        guild = bot.get_guild(bot.guild_id)
        if guild is None:
            await message.channel.send("I can't reach the server. Your draft is saved. Try `submit` again later.")
            return
        try:
            await guild.fetch_member(message.author.id)
        except discord.NotFound:
            await message.channel.send("Only current server members can submit. Type `cancel` to discard this draft.")
            return
        except discord.HTTPException:
            await message.channel.send("I couldn't check your membership. Your draft is saved. Try `submit` again.")
            return
        with db:
            updated = db.execute(
                "UPDATE staff_applications SET status='pending', last_message=? "
                "WHERE id=? AND status='draft' AND last_message=?",
                (message.id, row["id"], row["last_message"])).rowcount
            if updated and track == "IA":
                db.execute("INSERT INTO ia_delivery_queue(application_id) VALUES(?)", (row["id"],))
        if not updated:
            return
        if track == "IA":
            await deliver_ia(bot)
            queued = db.execute("SELECT 1 FROM ia_delivery_queue WHERE application_id=?", (row["id"],)).fetchone()
            receipt = ("Saved for review. Channel delivery is delayed and will retry automatically."
                       if queued else f"Delivered to the IA review channel <#{IA_CHANNEL}>.")
        else:
            embed = dossier(row)
            embed.description = f"Applicant <@{uid}> · ID `{uid}`\nReview with `/applications decide` in the server."
            delivered = await dm_member(guild, reviewer_id(bot, guild, track), embed=embed)
            if not delivered:
                LOG.warning("Reviewer DM unavailable for application %s; saved to inbox", row["id"])
            receipt = "Check `/applications status` in the server."
        await message.channel.send(f"Application **#{row['id']}** was submitted. {receipt}")
        return
    if command == "back" and answers:
        answers.pop()
    elif command == "back" or command == "submit" or len(answers) == len(QUESTIONS[track]):
        await message.channel.send(**prompt(row), allowed_mentions=NO_PINGS)
        return
    elif not content or message.attachments or len(content.encode("utf-16-le")) // 2 > 600:
        await message.channel.send("Send one text answer of up to 600 characters. Leave out attachments.")
        return
    else:
        answers.append(content)
    with db:
        db.execute("UPDATE staff_applications SET answers=?, last_message=? WHERE id=?",
                   (json.dumps(answers, ensure_ascii=False), message.id, row["id"]))
    updated = db.execute("SELECT * FROM staff_applications WHERE id=?", (row["id"],)).fetchone()
    await message.channel.send(**prompt(updated), allowed_mentions=NO_PINGS)


def install_applications(bot):
    db = bot.records.db
    bot.add_view(IAReview(bot))
    counts = db.execute("""
        SELECT COUNT(CASE WHEN status='draft' AND json_array_length(answers) < ? THEN 1 END),
               COUNT(CASE WHEN status='draft' AND json_array_length(answers) = ? THEN 1 END),
               COUNT(CASE WHEN status!='draft' THEN 1 END),
               (SELECT COUNT(*) FROM ia_delivery_queue)
        FROM staff_applications WHERE track='IA'
    """, (len(QUESTIONS["IA"]), len(QUESTIONS["IA"]))).fetchone()
    LOG.info("IA application totals: answering=%d awaiting_submit=%d submitted=%d queued=%d", *counts)

    @bot.tree.command(name="apply", description="Start or resume an Internal Affairs or Moderator application in DMs")
    @app_commands.guild_only()
    async def apply(interaction: discord.Interaction, position: Track):
        await interaction.response.defer(ephemeral=True, thinking=True)
        uid = str(interaction.user.id)
        row = db.execute("SELECT * FROM staff_applications WHERE member_id=? AND status='draft'", (uid,)).fetchone()
        if row and row["track"] != position:
            await interaction.followup.send(f"You have a {TRACKS[row['track']]} draft. Choose that position to resume, "
                                           "or DM me `cancel` before switching.", ephemeral=True)
            return
        pending = db.execute("SELECT id FROM staff_applications WHERE member_id=? AND track=? AND status='pending'",
                             (uid, position)).fetchone()
        if pending:
            await interaction.followup.send(f"Application #{pending['id']} is already awaiting review.", ephemeral=True)
            return
        if row is None:
            with db:
                new_id = db.execute("INSERT INTO staff_applications(member_id,track) VALUES(?,?)",
                                    (uid, position)).lastrowid
            row = db.execute("SELECT * FROM staff_applications WHERE id=?", (new_id,)).fetchone()
        payload = prompt(row)
        audience = (f"Submitting posts your answers in the IA review channel <#{IA_CHANNEL}>." if position == "IA"
                    else "Submitting sends your answers to the Moderator reviewer.")
        payload["content"] = (f"**{interaction.guild.name} · {TRACKS[position]} application**\n"
                              "Use fictional examples and keep personal details out. Your draft saves as you reply. "
                              f"{audience} Bot managers can review submissions.\n\n" + payload["content"])
        try:
            await interaction.user.send(**payload, allowed_mentions=NO_PINGS)
        except discord.HTTPException:
            # An undelivered, empty draft should not block the other track.
            with db:
                db.execute("DELETE FROM staff_applications WHERE id=? AND last_message=0 AND status='draft'", (row["id"],))
            await interaction.followup.send("I couldn't DM you. Allow direct messages from this server, then run `/apply` again.",
                                            ephemeral=True)
            return
        await interaction.followup.send("Check your DMs for your application.", ephemeral=True)

    group = app_commands.Group(name="applications", description="Check or review staff applications", guild_only=True)

    @group.command(name="share", description="Show your previously private IA answers on your review channel card")
    @app_commands.describe(application_id="Your submitted IA application", confirm="Publish all four answers in the IA review channel")
    async def share(interaction: discord.Interaction, application_id: int, confirm: bool):
        if not confirm:
            await interaction.response.send_message("Your answers stay private. Choose True to share them in the IA review channel.",
                                                    ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        with db:
            changed = db.execute("""UPDATE staff_applications SET ia_private_answers=0 WHERE id=? AND member_id=?
                                    AND track='IA' AND status!='draft' AND ia_private_answers=1""",
                                 (application_id, str(interaction.user.id))).rowcount
            if changed:
                db.execute("INSERT OR REPLACE INTO ia_delivery_queue(application_id,notice_only) VALUES(?,0)", (application_id,))
        if not changed:
            await interaction.followup.send("You have no private IA submission with that number to share.", ephemeral=True)
            return
        await deliver_ia(bot)
        await interaction.followup.send(f"Sharing enabled for application #{application_id} in <#{IA_CHANNEL}>.", ephemeral=True)

    @group.command(name="status", description="Check your latest application for each position")
    async def status(interaction: discord.Interaction):
        lines = []
        for track, label in TRACKS.items():
            row = db.execute("SELECT id,status FROM staff_applications WHERE member_id=? AND track=? ORDER BY id DESC LIMIT 1",
                             (str(interaction.user.id), track)).fetchone()
            if row:
                lines.append(f"{label} #{row['id']} · {row['status']}")
        await interaction.response.send_message("\n".join(lines) or "You haven't started an application yet.", ephemeral=True)

    @group.command(name="reviewer", description="Server owner: assign a reviewer for one position")
    async def reviewer(interaction: discord.Interaction, position: Track, member: discord.Member):
        if interaction.user.id != interaction.guild.owner_id:
            raise app_commands.CheckFailure("Only the server owner can assign reviewers")
        if member.bot:
            raise ValueError("Choose a human reviewer.")
        bot.records.setting(f"application_reviewer_{position}", member.id)
        await interaction.response.send_message(f"{member.mention} can review {TRACKS[position]} applications.",
                                                allowed_mentions=NO_PINGS, ephemeral=True)

    @group.command(name="inbox", description="Reviewers: show pending applications for one position")
    async def inbox(interaction: discord.Interaction, position: Track, page: app_commands.Range[int, 1, 100000] = 1):
        if not authorized(bot, interaction, position):
            raise app_commands.CheckFailure("Reviewer access required")
        rows = db.execute("SELECT id,member_id FROM staff_applications WHERE track=? AND status='pending' "
                          "ORDER BY id LIMIT 15 OFFSET ?", (position, (page - 1) * 15))
        lines = [f"#{row['id']} · <@{row['member_id']}>" for row in rows]
        await interaction.response.send_message("\n".join(lines) or "No pending applications on this page.",
                                                allowed_mentions=NO_PINGS, ephemeral=True)

    def review_record(interaction, application_id):
        row = db.execute("SELECT * FROM staff_applications WHERE id=? AND status!='draft'", (application_id,)).fetchone()
        if row is None or not authorized(bot, interaction, row["track"]):
            raise ValueError("No submitted application with that ID is available to you.")
        return row

    @group.command(name="view", description="Reviewers: read a submitted application privately")
    async def view(interaction: discord.Interaction, application_id: int):
        row = review_record(interaction, application_id)
        embed = private_review(bot, row) if row["track"] == "IA" else dossier(row)
        embed.description = f"Applicant <@{row['member_id']}> · {row['status']}"
        await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=NO_PINGS)

    @group.command(name="decide", description="Reviewers: accept or decline an application and notify the applicant")
    async def decide(interaction: discord.Interaction, application_id: int, decision: Literal["accepted", "declined"]):
        await interaction.response.defer(ephemeral=True, thinking=True)
        row = review_record(interaction, application_id)
        await decide_application(bot, interaction, row, decision)

    bot.tree.add_command(group)
