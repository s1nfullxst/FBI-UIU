"""Cooperative fictional investigations, activity briefings and host-approved reports."""
from __future__ import annotations

import asyncio
import re
import secrets
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
NO_PINGS = discord.AllowedMentions.none()
AI_CHANNEL = 1579949493053558895
SITE = "https://s1nfullxst.github.io/FBI-UIU/"
CASES = (
    ("The Borrowed Minute",
     "A museum volunteer says the clock sounded thirteen times at 19:00, immediately before the gallery lights went out.",
     "The gallery recorder lists a blackout at 18:52. The tower maintenance sheet says its clock was eight minutes fast.",
     ("Two separate blackouts", "The tower clock ran fast", "The recorder lost an hour"), 1,
     "The tower showed 19:00 at 18:52 recorder time. Both clues describe the same blackout."),
    ("The Wrong Pier",
     "The ferryman saw the specimen box at the blue pier. He wrote down the number painted on the floating sign: 4.",
     "The harbor log places the box at berth 6. A maintenance note says signs 4 and 6 were exchanged before opening. Berth 6 is blue.",
     ("The box crossed the harbor", "The witness saw a second box", "The pier signs were swapped"), 2,
     "The blue berth was number 6 on the map but carried sign 4 that morning."),
    ("An Echo in Records",
     "An archivist heard the same six-word announcement twice. Between them she heard exactly one station chime.",
     "The transmitter logged one broadcast at 08:10. The annex receiver replayed its buffer at the 08:15 station chime.",
     ("The receiver replayed the recording", "Two operators read the line", "The chime stopped the broadcast"), 0,
     "The transmitter sent once. The annex replay at the chime accounts for the second announcement."),
)


def create_desk_tables(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS partner_cases(
            thread_id INTEGER PRIMARY KEY, lead TEXT NOT NULL, partner TEXT NOT NULL,
            scenario INTEGER NOT NULL, opened INTEGER NOT NULL DEFAULT 0, solved INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS operation_reports(
            operation_id INTEGER PRIMARY KEY, summary TEXT NOT NULL, strength TEXT NOT NULL,
            improvement TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
    """)


def brief_minutes(text):
    if not re.search(r"\b(brief me|briefing for me|what (?:can|should) i do|got \d+ (?:minutes?|mins?|hours?)|have \d+ (?:minutes?|mins?|hours?))\b", text.lower()):
        return None
    amount = re.search(r"\b(\d{1,4})\s*(minutes?|mins?|hours?|hrs?)\b", text.lower())
    return min(1440, max(1, int(amount[1]) * (60 if amount[2].startswith("h") else 1))) if amount else 30


def briefing(bot, minutes):
    now = datetime.now(timezone.utc)
    until = now + timedelta(minutes=minutes)
    groups = bot.public_activity()
    events = []
    for kind, key in (("operation", "upcoming_operations"), ("training", "upcoming_training")):
        for item in groups[key]:
            start = datetime.fromisoformat(item["starts_at"])
            if now <= start <= until:
                events.append((start, kind, item))
    lines = [f"**Your next {minutes} minutes**"]
    view = BriefActions(bot)
    for start, kind, item in sorted(events, key=lambda event: event[0])[:3]:
        title = discord.utils.escape_markdown(item["title"])
        lines.append(f"{kind.capitalize()} **#{item['id']} {title}** starts <t:{int(start.timestamp())}:R>.")
        view.add_signup(kind, item["id"])
    if not events:
        lines.append("No scheduled op or training starts in that window. Try a five-minute case solo, or start a two-person investigation with `/case-partner`.")
        view.add_item(discord.ui.Button(label="Try the solo case", url=SITE + "case-trial.html"))
    return "\n".join(lines), view


class BriefActions(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=900)
        self.bot = bot

    @discord.ui.button(label="My assignments", style=discord.ButtonStyle.secondary)
    async def assignments(self, interaction, button):
        rows = self.bot.records.db.execute("""SELECT c.id,c.title FROM cases c JOIN assignments a ON a.case_id=c.id
            WHERE a.member_id=? AND c.status='open' ORDER BY c.id DESC LIMIT 10""", (str(interaction.user.id),))
        lines = [f"**#{row['id']}** {discord.utils.escape_markdown(row['title'])}" for row in rows]
        await interaction.response.send_message("\n".join(lines) or "You have no open case assignments.", ephemeral=True,
                                                allowed_mentions=NO_PINGS)

    def add_signup(self, kind, event_id):
        button = discord.ui.Button(label=f"Join {kind} #{event_id}", style=discord.ButtonStyle.success)
        async def signup(interaction):
            try:
                if kind == "operation":
                    reply = self.bot.records.signup(event_id, interaction.user.id, True)
                else:
                    self.bot.records.training_signup(event_id, interaction.user.id, True)
                    reply = "You're on the training roster."
            except ValueError as exc:
                reply = str(exc)
            await interaction.response.send_message(reply, ephemeral=True)
        button.callback = signup
        self.add_item(button)


class PartnerControls(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    def session(self, interaction):
        db = self.bot.records.db
        if interaction.guild_id != self.bot.guild_id or getattr(interaction.channel, "parent_id", None) != AI_CHANNEL:
            return None
        return db.execute("SELECT * FROM partner_cases WHERE thread_id=? AND (lead=? OR partner=?)",
                          (interaction.channel_id, str(interaction.user.id), str(interaction.user.id))).fetchone()

    @discord.ui.button(label="Read my clue", style=discord.ButtonStyle.primary, custom_id="uiu:partner:clue")
    async def clue(self, interaction, button):
        row = self.session(interaction)
        if not row:
            await interaction.response.send_message("These clues belong to the two investigators on this case.", ephemeral=True)
            return
        role = 1 if row["lead"] == str(interaction.user.id) else 2
        with self.bot.records.db as db:
            db.execute("UPDATE partner_cases SET opened=opened | ? WHERE thread_id=?", (role, interaction.channel_id))
        heading = "Witness statement" if role == 1 else "Dispatch record"
        await interaction.response.send_message(f"**{heading}**\n{CASES[row['scenario']][role]}\nCompare notes in this thread.", ephemeral=True)

    @discord.ui.button(label="File a conclusion", style=discord.ButtonStyle.success, custom_id="uiu:partner:solve")
    async def solve(self, interaction, button):
        row = self.session(interaction)
        if not row or row["solved"] or row["opened"] != 3:
            await interaction.response.send_message("Both assigned investigators must open their clues before filing an open case.", ephemeral=True)
            return
        case = CASES[row["scenario"]]
        choices = discord.ui.View(timeout=180)
        select = discord.ui.Select(placeholder="Which explanation fits both clues?",
                                   options=[discord.SelectOption(label=t, value=str(i)) for i, t in enumerate(case[3])])
        async def pick(click):
            current = self.session(click)
            if not current or current["solved"]:
                await click.response.send_message("This case is closed or unavailable.", ephemeral=True)
            elif int(select.values[0]) != case[4]:
                await click.response.send_message("That doesn't account for both records. Compare your two clues and try again.", ephemeral=True)
            else:
                with self.bot.records.db as db:
                    changed = db.execute("UPDATE partner_cases SET solved=1 WHERE thread_id=? AND solved=0 AND opened=3",
                                         (click.channel_id,)).rowcount
                await click.response.send_message(f"**Case closed · {case[0]}**\n{case[5]}" if changed else "Already solved.",
                                                  ephemeral=not bool(changed))
        select.callback = pick
        choices.add_item(select)
        await interaction.response.send_message("File the explanation you and your partner agree on.", view=choices, ephemeral=True)


def report_draft(notes):
    sections = [[], [], []]
    for line in re.split(r"\n+|(?<=[.!?;])\s+|,\s*(?=but\b|next time\b)", notes.strip()):
        if not line.strip():
            continue
        if re.search(r"\b(next time|improve|late|delay|missed|confus\w*|struggl\w*|need(?:s|ed)? to|problem|failed|slow)\b", line, re.I):
            section = 2
        elif re.search(r"\b(well|worked|clear|smooth\w*|on time|success\w*|quick\w*|good)\b", line, re.I):
            section = 1
        else:
            section = 0
        sections[section].append(line.strip())
    return [" ".join(s) for s in sections]


def report_embed(op, fields):
    embed = discord.Embed(title=f"After-action report · #{op['id']} {op['title']}", color=0xC6AC72)
    for label, value in zip(("What happened", "What went well", "What to change"), fields):
        embed.add_field(name=label, value=value or "No observation recorded.", inline=False)
    return embed


class ReportEditor(discord.ui.Modal, title="Edit after-action report"):
    def __init__(self, bot, op, fields):
        super().__init__()
        self.bot, self.op = bot, op
        for name, value in zip(("What happened", "What went well", "What to change"), fields):
            self.add_item(discord.ui.TextInput(label=name, style=discord.TextStyle.paragraph, default=value or None,
                                               required=name == "What happened", max_length=1000))

    async def on_submit(self, interaction):
        db = self.bot.records.db
        values = [str(field).strip() for field in self.children]
        if str(interaction.user.id) != self.op["created_by"] or not values[0]:
            await interaction.response.send_message("The operation host must enter a summary.", ephemeral=True)
            return
        with db:
            changed = db.execute("""UPDATE operation_reports SET summary=?,strength=?,improvement=?
                WHERE operation_id=? AND published=0""", (*values, self.op["id"])).rowcount
        if not changed:
            await interaction.response.send_message("This draft has already been published.", ephemeral=True)
            return
        await interaction.response.edit_message(embed=report_embed(self.op, values), view=ReportControls(self.bot, self.op))


class ReportControls(discord.ui.View):
    def __init__(self, bot, op):
        super().__init__(timeout=900)
        self.bot, self.op = bot, op

    async def interaction_check(self, interaction):
        if interaction.guild_id == self.bot.guild_id and str(interaction.user.id) == self.op["created_by"] and interaction.channel_id == AI_CHANNEL:
            return True
        await interaction.response.send_message("Only the operation host can edit or publish this report in UIU Desk.", ephemeral=True)
        return False

    def fields(self):
        return self.bot.records.db.execute("SELECT summary,strength,improvement FROM operation_reports WHERE operation_id=?",
                                           (self.op["id"],)).fetchone()

    @discord.ui.button(label="Edit", style=discord.ButtonStyle.secondary)
    async def edit(self, interaction, button):
        await interaction.response.send_modal(ReportEditor(self.bot, self.op, self.fields()))

    @discord.ui.button(label="Publish to UIU Desk", style=discord.ButtonStyle.success)
    async def publish(self, interaction, button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self.bot.report_lock:
            db = self.bot.records.db
            row = db.execute("SELECT * FROM operation_reports WHERE operation_id=?", (self.op["id"],)).fetchone()
            fields = [row[k] for k in ("summary","strength","improvement")]
            if row["published"]:
                text = "This report was already published."
            elif not fields[0]:
                text = "Use Edit to add what happened before publishing."
            elif not interaction.message.embeds or interaction.message.embeds[0].to_dict()["fields"] != report_embed(self.op, fields).to_dict()["fields"]:
                text = "The draft has changed. Reopen it with `/debrief` to review the latest version."
            else:
                try:
                    post = await interaction.channel.send(embed=report_embed(self.op, fields), allowed_mentions=NO_PINGS,
                                                          nonce=f"uiu-report-{self.op['id']}")
                except discord.HTTPException:
                    text = "Discord could not confirm publication. Your draft is saved."
                else:
                    with db:
                        db.execute("UPDATE operation_reports SET published=? WHERE operation_id=?", (post.id, self.op["id"]))
                    text = "Report published to UIU Desk."
            await interaction.followup.send(text, ephemeral=True)


def install_activities(bot):
    bot.report_lock = asyncio.Lock()
    bot.add_view(PartnerControls(bot))
    async def desk_only(interaction):
        if interaction.guild_id == bot.guild_id and interaction.channel_id == AI_CHANNEL:
            return True
        await interaction.response.send_message(f"Use this in <#{AI_CHANNEL}>.", ephemeral=True)
        return False

    @bot.tree.command(name="brief", description="Find activities starting within your available time and check your assignments")
    @app_commands.guild_only()
    async def brief(interaction: discord.Interaction, minutes: app_commands.Range[int, 1, 1440] = 30):
        if await desk_only(interaction):
            text, view = briefing(bot, minutes)
            await interaction.response.send_message(text, view=view, allowed_mentions=NO_PINGS)

    @bot.tree.command(name="case-partner", description="Open a five-minute fictional investigation thread with a partner")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 60, key=lambda i: i.user.id)
    async def case_partner(interaction: discord.Interaction, partner: discord.Member):
        if not await desk_only(interaction):
            return
        if partner.bot or partner.id == interaction.user.id or not interaction.channel.permissions_for(partner).view_channel:
            await interaction.response.send_message("Choose another member who can see UIU Desk.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        scenario = secrets.randbelow(len(CASES))
        case = CASES[scenario]
        try:
            thread = await interaction.channel.create_thread(name=f"Practice case · {case[0]}", type=discord.ChannelType.public_thread,
                                                             auto_archive_duration=60)
            with bot.records.db as db:
                db.execute("INSERT INTO partner_cases(thread_id,lead,partner,scenario) VALUES(?,?,?,?)",
                           (thread.id, str(interaction.user.id), str(partner.id), scenario))
            await thread.send(f"**{case[0]}** · Fictional training case\n{interaction.user.mention} holds the witness statement. "
                              f"{partner.mention} holds the dispatch record. Each of you should read your own clue, then compare notes here.",
                              view=PartnerControls(bot), allowed_mentions=NO_PINGS)
            try:
                await thread.add_user(partner)
                await thread.add_user(interaction.user)
            except discord.HTTPException:
                pass  # The host can still share the public thread link.
        except discord.HTTPException:
            await interaction.followup.send("I couldn't start the case. Check Create Public Threads and Send Messages in Threads.", ephemeral=True)
            return
        await interaction.followup.send(f"Your investigation is ready in {thread.mention}. Share that thread with your partner.", ephemeral=True)

    @bot.tree.command(name="debrief", description="Host: draft, edit and approve an after-action report for a finished operation")
    @app_commands.guild_only()
    async def debrief(interaction: discord.Interaction, operation_id: int, recap: app_commands.Range[str, 1, 1000] | None = None):
        if not await desk_only(interaction):
            return
        op = bot.records.operation(operation_id)
        if not op or op["created_by"] != str(interaction.user.id) or op["status"] != "completed":
            await interaction.response.send_message("The recorded host can debrief a completed operation.", ephemeral=True)
            return
        db = bot.records.db
        if recap:
            fields = report_draft(recap)
            with db:
                db.execute("""INSERT INTO operation_reports(operation_id,summary,strength,improvement) VALUES(?,?,?,?)
                           ON CONFLICT(operation_id) DO UPDATE SET summary=excluded.summary,strength=excluded.strength,
                           improvement=excluded.improvement WHERE published=0""", (operation_id, *fields))
        row = db.execute("SELECT * FROM operation_reports WHERE operation_id=?", (operation_id,)).fetchone()
        if not row or row["published"]:
            text = "Add a short recap to start the draft." if not row else "This report has already been published."
            await interaction.response.send_message(text, ephemeral=True)
            return
        fields = [row[k] for k in ("summary","strength","improvement")]
        await interaction.response.send_message(content=f"Review your draft before publishing to <#{AI_CHANNEL}>.",
                                                embed=report_embed(op, fields), view=ReportControls(bot, op), ephemeral=True)
