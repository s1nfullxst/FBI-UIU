"""Channel-scoped retrieval assistant trained on example questions about the UIU server."""
from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime

import discord
from discord import app_commands


IA_CHANNEL = 1579948285781741698
AI_CHANNEL = 1579949493053558895
MANAGER_ROLES = {
    1531277167089160253: "UIU Director",
    1531278108781445140: "Deputy Director",
    1531725877170274474: "Admin",
    1564354936559378463: "Internal Affairs",
    1531725780940357792: "Senior Moderator",
    1531725562790285364: "Moderator",
    1564353947899142265: "Head of Internal Affairs",
}
SITE = "https://s1nfullxst.github.io/FBI-UIU/"
GUIDE = f"<{SITE}?page=unit#member-guide>"
MENU = ("I'm the UIU Desk. Ask me how to join, what a department does, how applications work, "
        "or when the next operation or training session is.")
TOPICS = {
    "join": (("how can i join the uiu server", "recruitment requirements age english microphone kit",
              "do i need a mic pc console xbox phone to join", "minimum age can i join at fourteen"),
             f"UIU recruits must be 14+, speak English, and be able to buy their in-game kit. PC, console and phone players can join. A mic is optional. <{SITE}?page=unit#recruitment>"),
    "apply": (("how do i apply for ia internal affairs", "apply for mod moderator application",
               "join the moderation team application form", "where are applications"),
              "Use `/apply` in the server and choose IA or Moderator. I DM you four questions. Review your answers, then type `submit`."),
    "application": (("check my application status pending accepted denied", "how do i edit cancel resume my draft",
                     "bot cannot dm me application messages blocked", "did my application go through"),
                    "Use `/applications status` to see your own result. For a draft, run `/apply` with the same position. In DMs, `back` edits the last answer and `cancel` discards the draft. Enable server DMs if you didn't get the questions."),
    "review": (("how do staff review applications", "where do submitted ia forms go", "reviewer inbox accept decline an applicant"),
               f"Submitted IA forms go to <#{IA_CHANNEL}>. Moderator forms go to their assigned reviewer by DM. Authorized reviewers use `/applications inbox`, `view` and `decide`."),
    "departments": (("list the departments", "what divisions are there", "which department can i join"),
                    f"UIU has TOD, Tactical Pilots, M.O.O.T., ADV, Internal Affairs and Finance. Find their contacts and openings here: <{SITE}?page=unit#departments>"),
    "adv": (("what is adv amphibious detachment vermont", "sea maritime division water team", "who leads adv who is andreix"),
            'Amphibious Detachment "Vermont" (ADV) is the maritime counterpart to TOD. Its department lead is andreix, GOI-21.'),
    "tod": (("what does tod do tactical operations division", "who runs tod joe papa", "what is the tactical team"),
            "TOD is the Tactical Operations Division for tactical roleplay. Joe Papa is listed as Trial TOD Director (GOI-23)."),
    "moot": (("what is moot mobile occult operations team", "which team provides backup", "what does m.o.o.t. do"),
             "M.O.O.T. is the Mobile Occult Operations Team. It provides backup for UIU operations."),
    "ia": (("what does internal affairs ia do", "what is the job of ia", "who handles internal complaints"),
           "Internal Affairs handles internal conduct concerns. Contact IA staff privately about an actual report. For the staff application, choose IA in `/apply`."),
    "finance": (("what does finance do", "financial department funds budget", "who handles financial questions"),
                f"The Financial department handles the unit's finances. Its department listing has the contact details. <{SITE}?page=unit#departments>"),
    "pilots": (("who are the tactical pilots", "aviation division air support pilot department"),
               f"Tactical Pilots is the unit's aviation department. Check its listing for recruitment and contact information. <{SITE}?page=unit#departments>"),
    "games": (("what games does the uiu play", "roblox erlc brm5 emergency response liberty county blackhawk rescue mission"),
              "The UIU is a Roblox roleplay community that runs operations in ER:LC and BRM5. Check `/operation list` for the game attached to each briefing."),
    "moderation": (("what does a moderator do", "what is the role of a mod on the server"),
                   "Moderators handle server rules, chat disputes and member reports. Use `/apply` and select Moderator to apply."),
    "managers": (("who can manage the bot", "which roles are bot managers", "what roles have staff permissions"),
                 "Bot managers are the UIU Director, Deputy Director, Admin, Internal Affairs, Senior Moderator, Moderator and Head of Internal Affairs. They can use staff commands and review applications."),
    "leadership": (("who is in command leadership list", "chain of command directors who leads the unit"),
                   f"The leadership directory lists unit directors and department leads with their callsigns. <{SITE}?page=unit#leadership>"),
    "trial": (("where can i try the practice case", "second tide interactive evidence recruitment trial",
              "is practice case progress shared"),
             f"Try **The Second Tide**. Inspect evidence, connect clues and reconstruct the timeline. Progress saves in your browser. <{SITE}case-trial.html>"),
    "case": (("how do staff open close a case", "commands for case notes evidence and assignments", "how do i see my cases"),
            "Staff use `/case open`, `/case note`, `/case assign` and `/case close`. Members can use `/mycases` for their own assignments."),
    "operations": (("when is the next operation", "upcoming ops schedule", "any operations planned this week",
                    "where do i see upcoming events missions"), ""),
    "training": (("when is the next training session", "training schedule upcoming sessions", "any trainings planned"), ""),
    "signup": (("join an operation sign up for an op", "how do i sign up for training", "how do i get on the roster"),
              "For an operation, open its briefing and use **Join operation**. For training, use `/training sessions`, then `/training join` with the session ID."),
    "commands": (("what bot commands are available help menu", "what can you do", "how do i use the bot"),
                f"Run `/help` for bot commands. I can help with applications, departments and event schedules. Member guide: {GUIDE}"),
}
STOP = set("a an and are as at be can do does for how i in is it me my of on or our please the to we what where which who with you".split())
ALIASES = {"ops": "operation", "op": "operation", "operations": "operation", "trainings": "training",
           "applications": "application", "mods": "moderator", "mod": "moderator", "departments": "department"}


def has_manager_role(member):
    return any(role.id in MANAGER_ROLES for role in getattr(member, "roles", ()))


def features(text):
    words = re.findall(r"[a-z0-9]+", text.lower().replace("m.o.o.t", "moot"))
    words = [ALIASES.get(w, w) for w in words if w not in STOP]
    return Counter(words + [a + " " + b for a, b in zip(words, words[1:])])


# TF-IDF cosine similarity over the example questions. No user messages enter the index.
EXAMPLES = [(topic, features(example)) for topic, (examples, _) in TOPICS.items() for example in examples]
DOC_FREQ = Counter(term for _, bag in EXAMPLES for term in bag)
IDF = {term: 1 + math.log((len(EXAMPLES) + 1) / (count + 1)) for term, count in DOC_FREQ.items()}


def vector(bag):
    weighted = {t: n * IDF[t] for t, n in bag.items() if t in IDF}
    length = math.sqrt(sum(w * w for w in weighted.values())) or 1
    return {t: w / length for t, w in weighted.items()}


INDEX = [(topic, vector(bag)) for topic, bag in EXAMPLES]


def answer(question, bot):
    bag = features(question[:1000])
    query = vector(bag)
    if not query or sum(1 for term in bag if " " not in term and term in IDF) < max(1, sum(" " not in t for t in bag) / 3):
        return MENU
    score, topic = max((sum(value * query.get(t, 0) for t, value in example.items()), topic)
                       for topic, example in INDEX)
    if score < 0.30:
        return MENU
    if topic not in ("operations", "training"):
        return TOPICS[topic][1]
    activity = bot.public_activity()
    events = activity["upcoming_" + topic][:3]
    command = "/operation list" if topic == "operations" else "/training sessions"
    if not events:
        return f"No upcoming {topic} on the bot's schedule yet. Check `{command}` for updates."
    lines = []
    for event in events:
        timestamp = int(datetime.fromisoformat(event["starts_at"]).timestamp())
        lines.append(f"• {discord.utils.escape_markdown(event['title'])} · <t:{timestamp}:F>")
    return "Next on the UIU schedule:\n" + "\n".join(lines) + f"\nDetails in `{command}`."


async def chat_message(bot, message):
    if (message.guild is None or message.guild.id != bot.guild_id or message.channel.id != AI_CHANNEL
            or message.author.bot or message.webhook_id or not message.content):
        return
    question = re.sub(r"<@!?\d+>", "", message.content).strip()
    await message.channel.send(answer(question, bot), allowed_mentions=discord.AllowedMentions.none(),
                               suppress_embeds=True)


def install_assistant(bot):
    @bot.tree.command(name="ask", description="Ask the UIU Desk about the server, applications or upcoming events")
    @app_commands.guild_only()
    async def ask(interaction: discord.Interaction, question: app_commands.Range[str, 1, 1000]):
        if interaction.guild_id != bot.guild_id or interaction.channel_id != AI_CHANNEL:
            await interaction.response.send_message(f"Use `/ask` in <#{AI_CHANNEL}>.", ephemeral=True)
            return
        await interaction.response.send_message(answer(question, bot), allowed_mentions=discord.AllowedMentions.none(),
                                                suppress_embeds=True)
