"""Private FBI UIU staff applications. Slash commands start in the configured server."""
from __future__ import annotations

import json
import logging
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
            for entry in ids:
                row = db.execute("SELECT * FROM staff_applications WHERE id=? AND track='IA' AND status!='draft'",
                                 (entry[0],)).fetchone()
                if row is not None:
                    if entry["notice_only"]:
                        embed = discord.Embed(title=f"Internal Affairs application #{row['id']}", color=0xC6AC72,
                                              description="Submitted before this channel opened. Authorized reviewers can "
                                                          f"read the saved answers with `/applications view application_id:{row['id']}`.")
                    else:
                        embed = dossier(row)
                        embed.description = f"Applicant <@{row['member_id']}> · Review using `/applications decide`."
                    posted = await channel.send(embed=embed, nonce=row["last_message"], allowed_mentions=NO_PINGS)
                    LOG.info("IA application #%d delivered to channel %d as message %s", row["id"], channel.id, posted.id)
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

    @group.command(name="status", description="Check your latest application for each position")
    async def status(interaction: discord.Interaction):
        lines = []
        for track, label in TRACKS.items():
            row = db.execute("SELECT id,status FROM staff_applications WHERE member_id=? AND track=? ORDER BY id DESC LIMIT 1",
                             (str(interaction.user.id), track)).fetchone()
            if row:
                lines.append(f"{label} #{row['id']} · {row['status']}")
        await interaction.response.send_message("\n".join(lines) or "You haven't started an application yet.", ephemeral=True)

    def authorized(interaction, track):
        return (interaction.user.id in (interaction.guild.owner_id, reviewer_id(bot, interaction.guild, track))
                or has_manager_role(interaction.user))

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
        if not authorized(interaction, position):
            raise app_commands.CheckFailure("Reviewer access required")
        rows = db.execute("SELECT id,member_id FROM staff_applications WHERE track=? AND status='pending' "
                          "ORDER BY id LIMIT 15 OFFSET ?", (position, (page - 1) * 15))
        lines = [f"#{row['id']} · <@{row['member_id']}>" for row in rows]
        await interaction.response.send_message("\n".join(lines) or "No pending applications on this page.",
                                                allowed_mentions=NO_PINGS, ephemeral=True)

    def review_record(interaction, application_id):
        row = db.execute("SELECT * FROM staff_applications WHERE id=? AND status!='draft'", (application_id,)).fetchone()
        if row is None or not authorized(interaction, row["track"]):
            raise ValueError("No submitted application with that ID is available to you.")
        return row

    @group.command(name="view", description="Reviewers: read a submitted application privately")
    async def view(interaction: discord.Interaction, application_id: int):
        row = review_record(interaction, application_id)
        embed = dossier(row)
        embed.description = f"Applicant <@{row['member_id']}> · {row['status']}"
        await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=NO_PINGS)

    @group.command(name="decide", description="Reviewers: accept or decline an application and notify the applicant")
    async def decide(interaction: discord.Interaction, application_id: int, decision: Literal["accepted", "declined"]):
        await interaction.response.defer(ephemeral=True, thinking=True)
        row = review_record(interaction, application_id)
        if str(interaction.user.id) == row["member_id"]:
            raise ValueError("Another reviewer must decide your application.")
        with db:
            changed = db.execute("UPDATE staff_applications SET status=? WHERE id=? AND status='pending'",
                                 (decision, application_id)).rowcount
        if not changed:
            raise ValueError("This application already has a decision.")
        sent = await dm_member(interaction.guild, row["member_id"],
                               content=f"Your {TRACKS[row['track']]} application **#{application_id}** was **{decision}**.")
        delivery = "Applicant notified by DM." if sent else "Their DMs are unavailable. They can check `/applications status`."
        await interaction.followup.send(f"Decision saved. {delivery}", ephemeral=True)

    bot.tree.add_command(group)
