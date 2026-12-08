"""Channel-scoped retrieval assistant trained on example questions about the UIU server."""
from __future__ import annotations

import math
import re
import time
from collections import Counter, OrderedDict
from difflib import get_close_matches
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from desk_activities import AI_CHANNEL, SITE, brief_minutes, briefing


IA_CHANNEL = 1579948285781741698
MANAGER_ROLES = {
    1531277167089160253: "UIU Director",
    1531278108781445140: "Deputy Director",
    1531725877170274474: "Admin",
    1564354936559378463: "Internal Affairs",
    1531725780940357792: "Senior Moderator",
    1531725562790285364: "Moderator",
    1564353947899142265: "Head of Internal Affairs",
}
GUIDE = f"<{SITE}?page=unit#member-guide>"
DEPARTMENT_GUIDE = f"<{SITE}?page=unit#departments>"
DEPARTMENTS = {
    "adv": ("ADV", "andreix (GOI-21)", "maritime roleplay with Amphibious Detachment \"Vermont\"",
            r"\b(?:adv|amphibious|vermont|maritime)\b"),
    "tod": ("TOD", "Joe Papa (GOI-23), Trial TOD Director", "tactical roleplay as the Tactical Operations Division",
            r"\b(?:tod|tactical operations division)\b"),
    "moot": ("M.O.O.T.", "SiloMaro", "field investigations into unusual incidents and backup for operations",
             r"\b(?:moot|mobile occult)\b"),
    "pilots": ("Tactical Pilots", "Impaled (GOI-22)", "aviation and air support",
               r"\b(?:pilots?|aviation|air support)\b"),
    "finance": ("Finance", "Shaxx (GOI-25)", "fictional unit funding and financial investigations",
                r"\b(?:finance|financial)\b"),
    "ia": ("Internal Affairs", "Shaxx (GOI-25)", "internal conduct reviews",
           r"\b(?:ia|internal affairs)\b"),
}
MORE_TOPICS = {
    "welcome": (("im new where do i start", "just joined what should i do first", "new here first day",
                 "newbie onboarding getting started"), f"Welcome to UIU. Start with the [Member Guide]({SITE}?page=unit#member-guide). "
                f"Want to try the roleplay first? [The Second Tide]({SITE}case-trial.html) is a short investigation you can play on your own."),
    "news": (("any news updates announcements", "what did staff announce", "latest bulletin", "anything new on the server"), ""),
    "stats": (("how many members do we have", "member count server size", "how many people we got",
               "how many open and closed cases", "server stats numbers"), ""),
    "profile": (("whats my callsign", "where is my profile dossier", "show my rank or department",
                 "what medals do i have", "where are my training results"),
                "Run `/profile` to see your callsign, department, rank and service record privately. For training outcomes, use `/training results`."),
    "report": (("how do i report a staff member", "file a complaint about a mod", "report misconduct privately",
                "where do i send evidence of a rule violation"), "Contact **Shaxx (GOI-25)** or IA staff privately and ask for the approved reporting route. Keep names and evidence out of this channel."),
    "dm": (("bot never dmed me", "didnt get the dm", "no questions in dms", "application dm blocked"),
           "Allow direct messages from members of this server, then run `/apply` again with the same position. If you already answered a question, your draft resumes there."),
    "decision": (("my application got denied what now", "did i get accepted", "was my app declined", "check my application result"),
                 "Run `/applications status` for your decision. If you want feedback, ask the reviewer privately and include your application number."),
    "age": (("how old do i need to be", "minimum age age requirement", "can i join at 13", "can i join at 14"), "The minimum age to join UIU is **14**."),
    "mic": (("need a microphone", "can i join without a mic", "do i have to talk in voice"), "A microphone is optional. You can join and communicate in English by text."),
    "device": (("can i play on xbox", "can mobile players join", "do i need a computer", "is ps5 allowed"),
               "PC, console and phone players can join. A PC is optional."),
    "promotion": (("how do i get promoted", "how do promotions work", "give someone a rank", "rank up promotion"),
                  "Ask your department lead about the criteria for your next rank. Authorized staff record approved promotions with `/promotion`."),
    "kit": (("do i need a kit", "uniform required", "where do i find the outfit guide"),
            f"You need to be able to buy your department’s in-game kit. Check with your lead for the correct outfit before buying anything. {DEPARTMENT_GUIDE}"),
}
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
TOPICS.update(MORE_TOPICS)
STOP = set("a an and are as at be can do does for how i in is it me my of on or our please the to we what where which who with you yo bro pls plz whats whos im rn any get".split())
ALIASES = {"ops": "operation", "op": "operation", "operations": "operation", "trainings": "training",
           "applications": "application", "mods": "moderator", "mod": "moderator", "departments": "department"}


def has_manager_role(member):
    return any(role.id in MANAGER_ROLES for role in getattr(member, "roles", ()))


ALIASES.update({"jion": "join", "aply": "apply", "appy": "apply", "app": "application", "apps": "application",
                "dept": "department", "depts": "department", "ppl": "people", "whens": "when", "whats": "what",
                "whos": "who", "trng": "training", "dmed": "dm", "dms": "dm", "ps5": "console"})


def normalize(text):
    text = text[:1000].lower().replace("m.o.o.t", "moot").replace("er:lc", "erlc")
    text = text.replace("’", "").replace("'", "")
    words = re.findall(r"[a-z0-9]+", text)
    return " ".join(ALIASES.get(w, w) for w in words)


def features(text):
    words = normalize(text).split()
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
VOCAB = tuple(word for word in IDF if " " not in word)


def spelling(word):
    if word in IDF or len(word) < 5 or len(word) > 22:
        return word
    return next(iter(get_close_matches(word, VOCAB, n=1, cutoff=.85)), word)


def match_topic(question):
    bag = features(" ".join(spelling(w) for w in question.split()))
    query = vector(bag)
    if not query or sum(1 for term in bag if " " not in term and term in IDF) < max(1, sum(" " not in t for t in bag) / 3):
        return None
    scores = Counter()
    for topic, example in INDEX:
        scores[topic] = max(scores[topic], sum(value * query.get(t, 0) for t, value in example.items()))
    (best, score), (_, second) = scores.most_common(2)
    return best if score >= .35 and score - second >= .045 else None


def schedule(bot, topic, day=None):
    groups = ("operations", "training") if topic == "events" else (topic,)
    activity = bot.public_activity()
    upcoming = sorted(((datetime.fromisoformat(e["starts_at"]).timestamp(), group, e)
                       for group in groups for e in activity["upcoming_" + group]), key=lambda item: item[0])
    command = {"operations": "`/operation list`", "training": "`/training sessions`",
               "events": "`/operation list` or `/training sessions`"}[topic]
    if day:
        target = datetime.now(timezone.utc).date() + timedelta(days=int(day == "tomorrow"))
        upcoming = [e for e in upcoming if datetime.fromtimestamp(e[0], timezone.utc).date() == target]
    events = upcoming[:3]
    window = f" {day} (UTC)" if day else ""
    if not events:
        return f"No upcoming {topic}{window} listed on the bot's schedule. Check {command} for updates."
    lines = []
    for ts, group, e in events:
        label = "Training" if group == "training" else discord.utils.escape_markdown(e["game"])
        lines.append(f"**#{e['id']} {discord.utils.escape_markdown(e['title'])}** · {label} · <t:{int(ts)}:F> (<t:{int(ts)}:R>)")
    heading = f"On the schedule {day} (UTC):\n" if day else ""
    return heading + "\n".join(lines) + f"\nDetails in {command}."


def department_answer(dept, words):
    name, lead, work, _ = DEPARTMENTS[dept]
    if words & {"join", "joining", "apply", "signup", "recruitment", "enlist", "application"}:
        if dept == "ia":
            return "Run `/apply`, select **IA**, and answer the four questions in DMs. Type `submit` after reviewing your answers."
        return f"To join **{name}**, contact **{lead}** in Discord. Ask about the next intake and what to prepare. {DEPARTMENT_GUIDE}"
    if words & {"who", "lead", "leads", "leader", "runs", "head", "heads", "charge", "contact", "director"}:
        return f"Your contact for **{name}** is **{lead}**."
    return f"**{name}** handles {work}. Its listed contact is **{lead}**."


def respond(question, bot, previous=None):
    q = normalize(question)
    w = set(q.split())
    interests = (("adv", {"sea","boats","seaops","diving","water","sailing","maritime","naval"}),
                 ("pilots", {"flying","flight","helicopters","aircraft"}), ("moot", {"paranormal","anomalies","occult"}),
                 ("finance", {"budget","budgeting","accounting"}), ("ia", {"conduct","impartiality"}),
                 ("tod", {"ground","tactics","tactical"}))
    picks = [d for d, terms in interests if w & terms]
    if picks and w & {"like","enjoy","love","prefer","interested","fit","recommend","suits","into","want"}:
        lines = [department_answer(d, {"join"}) + f" Its focus is {DEPARTMENTS[d][2]}." for d in picks[:2]]
        if w & {"xbox","console","phone","mobile","pc","playstation","mic","microphone"}:
            lines.append("UIU accepts PC, console and phone players. A mic is optional.")
        return "\n".join(lines), picks[0]
    if "case partner" in q or "case with a friend" in q:
        return "Run `/case-partner` in UIU Desk and choose a partner. Open your separate clues in the investigation thread.", "trial"
    if "after action" in q or "debrief" in w:
        return "The host of a completed op can run `/debrief` in UIU Desk, edit the draft and publish the approved report.", "operations"
    if q in {"hi", "hey", "yo", "hello", "sup", "hey bot", "help", ""}:
        return ("Hey! Try “who leads ADV?”, “any news?” or “when’s the next op?”", previous)
    if q in {"thanks", "thank you", "ty", "thx", "cheers"}:
        return "Anytime.", previous
    depts = [dept for dept, (_, _, _, pat) in DEPARTMENTS.items() if re.search(pat, q)]
    if len(depts) > 1:
        return "\n".join(f"**{DEPARTMENTS[d][0]}** — {DEPARTMENTS[d][2]}. Contact **{DEPARTMENTS[d][1]}**." for d in depts), None
    topic = match_topic(q)
    if "complaint" in w or "report" in w and w & {"member", "moderator", "staff", "misconduct", "abuse", "someone"}:
        return TOPICS["report"][1], "report"
    if "application" in w and re.search(r"where .*go|who (?:sees|reads|gets|receives)|sent to|where .*sent", q):
        return TOPICS["review"][1], "review"
    followup = bool(w & {"it", "them", "one", "they", "that", "there", "their"}) or q in {
        "how do i join", "who leads", "who runs it", "how to join", "sign up", "who do i contact"}
    if not depts and previous not in DEPARTMENTS and followup and w & {"leads", "charge", "runs", "contact"}:
        return "Which department do you mean? I can look up the lead for ADV, TOD, M.O.O.T., Tactical Pilots, Finance or IA.", None
    if topic in {"report", "review", "decision", "dm", "application", "managers"}:
        return TOPICS[topic][1], topic
    if depts or (previous in DEPARTMENTS and followup):
        dept = depts[0] if depts else previous
        return department_answer(dept, w), dept
    event = ("training" if w & {"training", "trainings"} else "operations" if "operation" in w
             else previous if followup and previous in {"operations", "training"} else None)
    if event:
        if w & {"host", "organize", "create", "schedule"} and (w & {"host", "organize", "create"} or re.search(r"schedule (?:a|an|the|new)", q)):
            cmd = "/training schedule" if event == "training" else "/operation schedule"
            args = "a title and start time" if event == "training" else "a title, game, start time and briefing"
            return f"Staff can host one with `{cmd}`. Enter {args}, including the UTC offset for the start time.", event
        if w & {"join", "signup", "register", "sign", "enroll", "attend"}:
            if event == "training":
                return "Find the session ID in `/training sessions`, then use `/training join` and select that ID.", event
            return "Find the operation ID in `/operation list`. Open it with `/operation view` and press **Join operation** on the briefing.", event
    device = {"xbox", "pc", "console", "mobile", "phone", "computer", "playstation"} & w
    microphone = {"mic", "microphone"} & w
    if device and microphone:
        return "PC, console and phone players can join. A microphone is optional.", "join"
    if device and (topic in {"commands", "device", "join", None} or "play" in w):
        return TOPICS["device"][1], "device"
    if microphone and topic in {"mic", "join", None}:
        return TOPICS["mic"][1], "mic"
    day = next((d for d in ("today", "tomorrow") if d in w), None)
    if event and (topic in {"operations", "training", "signup", None} or w & {"next", "upcoming", "when"}):
        return schedule(bot, event, day), event
    if not event and (w & {"events", "event", "schedule"} or day and re.search(r"going on|happening|planned|anything", q)) and not w & {"host", "create"}:
        return schedule(bot, "events", day), "events"
    if "director" in w and ("who" in w or "contact" in w):
        return f"The [leadership directory]({SITE}?page=unit#leadership) lists both UIU command and FBI leadership. Which one do you mean?", "leadership"
    if topic == "news":
        posts = bot.stats()["announcements"][:3]
        if not posts:
            return "Staff haven't published any announcements to the bot yet.", topic
        lines = []
        for post in posts:
            excerpt = post['body'] if len(post['body']) <= 260 else post['body'][:259].rstrip() + "…"
            lines.append(f"**{discord.utils.escape_markdown(post['title'])}**\n{discord.utils.escape_markdown(excerpt)}")
        return "\n\n".join(lines)[:1900], topic
    if topic == "stats":
        stats = bot.stats()
        members = "Member count is updating" if stats["members"] is None else f"{stats['members']} members (people + the UIU bot)"
        return f"{members}. The bot tracks **{stats['open_cases']} open** and **{stats['closed_cases']} closed** cases.", topic
    if topic in {"operations", "training"}:
        return schedule(bot, topic), topic
    if topic:
        return TOPICS[topic][1], topic
    if followup or "join" in w:
        return "Which one do you mean — a department, an operation, or a training session?", previous
    return "I couldn't match that to a UIU topic. What are you trying to do? Try “join ADV”, “check my application” or “see the latest news”.", None


def answer(question, bot):
    return respond(question, bot)[0]


def member_answer(question, bot, user_id):
    now = time.monotonic()
    contexts = bot.desk_topics
    while contexts and next(iter(contexts.values()))[0] <= now:
        contexts.popitem(last=False)
    _, previous = contexts.pop(user_id, (0, None))
    text, topic = respond(question, bot, previous)
    if topic:
        contexts[user_id] = (now + 180, topic)
        if len(contexts) > 256:
            contexts.popitem(last=False)
    return text


STARTERS = ("I'm new, where do I start?", "Compare TOD and ADV", "Who leads IA?", "How do I join ADV?",
            "How do I apply for Moderator?", "When is the next operation?", "How do I host a training?",
            "What's happening today?", "Any news?", "How many members do we have?", "What's my callsign?",
            "Brief me for 30 minutes", "I like sea ops. Which department fits?", "Try a case with a friend", "How do I debrief?")


def desk_payload(bot, question, user_id):
    minutes = brief_minutes(question)
    if minutes is not None:
        return briefing(bot, minutes)
    return member_answer(question, bot, user_id), DeskOptions(bot)


class DeskOptions(discord.ui.View):
    """Public shortcuts have self-contained questions and never perform staff actions."""
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.select(custom_id="uiu:desk:topics:v1", placeholder="Pick a question to ask in this channel",
                       options=[discord.SelectOption(label=q, value=str(i)) for i, q in enumerate(STARTERS)])
    async def choose(self, interaction: discord.Interaction, selection: discord.ui.Select):
        if interaction.guild_id != self.bot.guild_id or interaction.channel_id != AI_CHANNEL:
            await interaction.response.send_message(f"Open <#{AI_CHANNEL}> to use UIU Desk.", ephemeral=True)
            return
        choice = STARTERS[int(interaction.data["values"][0])]
        text, view = desk_payload(self.bot, choice, interaction.user.id)
        await interaction.response.send_message(f"**{choice}**\n{text}",
                                                allowed_mentions=discord.AllowedMentions.none(), suppress_embeds=True, view=view)


async def chat_message(bot, message):
    if (message.guild is None or message.guild.id != bot.guild_id or message.channel.id != AI_CHANNEL
            or message.author.bot or message.webhook_id or not message.content):
        return
    question = re.sub(r"<@!?\d+>", "", message.content).strip()
    text, view = desk_payload(bot, question, message.author.id)
    await message.channel.send(text, allowed_mentions=discord.AllowedMentions.none(), suppress_embeds=True, view=view)


def install_assistant(bot):
    bot.desk_topics = OrderedDict()
    bot.add_view(DeskOptions(bot))
    @bot.tree.command(name="ask", description="Ask the UIU Desk about the server, applications or upcoming events")
    @app_commands.guild_only()
    async def ask(interaction: discord.Interaction, question: app_commands.Range[str, 1, 1000]):
        if interaction.guild_id != bot.guild_id or interaction.channel_id != AI_CHANNEL:
            await interaction.response.send_message(f"Use `/ask` in <#{AI_CHANNEL}>.", ephemeral=True)
            return
        text, view = desk_payload(bot, question, interaction.user.id)
        await interaction.response.send_message(text, allowed_mentions=discord.AllowedMentions.none(), suppress_embeds=True, view=view)

    @ask.autocomplete("question")
    async def suggest(interaction: discord.Interaction, current: str):
        if interaction.channel_id != AI_CHANNEL:
            return []
        words = set(normalize(current).split()) - STOP
        ordered = sorted(STARTERS, key=lambda q: len(words.intersection(normalize(q).split())), reverse=True)
        return [app_commands.Choice(name=q, value=q) for q in ordered[:8]]
