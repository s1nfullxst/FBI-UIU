import unittest
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from server_assistant import AI_CHANNEL, STARTERS, DeskOptions, answer, member_answer


class DeskTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bot = SimpleNamespace(guild_id=42, desk_topics=OrderedDict(), stats=Mock(return_value={
            "members": 35, "open_cases": 2, "closed_cases": 4,
            "announcements": [{"title": "Training change", "body": "Bring your callsign."}],
        }), public_activity=Mock(return_value={"upcoming_operations": [], "upcoming_training": []}))

    def test_questions_members_actually_ask(self):
        checks = [("yo im new where do i start", "Member Guide"), ("how do i jion adv", "andreix"),
                  ("any news", "Bring your callsign."), ("how many members we got", "35 members"),
                  ("can i host a training", "/training schedule"), ("whats my callsign", "/profile"),
                  ("my app got denied what now", "/applications status"), ("can i use my phone", "phone"),
                  ("what happens if i need a mic", "microphone is optional"), ("do i need a kit", "kit"),
                  ("where does my ia application go", "1579948285781741698"), ("tod vs adv", "tactical"),
                  ("how do i get promoted", "/promotion"), ("how do i report a mod", "privately")]
        for question, expected in checks:
            with self.subTest(question=question):
                self.assertIn(expected.lower(), answer(question, self.bot).lower())

    def test_followups_are_personal_and_expire(self):
        with patch("server_assistant.time.monotonic", return_value=100):
            member_answer("what is ADV", self.bot, 1)
            member_answer("what is TOD", self.bot, 2)
            self.assertIn("andreix", member_answer("who leads it", self.bot, 1))
            self.assertIn("Joe Papa", member_answer("how do i join it", self.bot, 2))
            self.assertNotIn("andreix", member_answer("who leads it", self.bot, 3))
        with patch("server_assistant.time.monotonic", return_value=400):
            self.assertNotIn("andreix", member_answer("who leads it", self.bot, 1))

    def test_schedule_and_followup(self):
        future = (datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=12)
        event = {"id": 16, "title": "Harbor call", "game": "BRM5", "starts_at": future.isoformat()}
        self.bot.public_activity.return_value["upcoming_operations"].append(event)
        msg = member_answer("when is the next op", self.bot, 1)
        self.assertIn("#16 Harbor call", msg)
        self.assertIn("<t:", msg)
        self.assertIn("/operation view", member_answer("how do i sign up for it", self.bot, 1))
        self.assertNotIn("Harbor call", answer("whats going on today", self.bot))
        self.assertIn("Harbor call", answer("events tomorrow", self.bot))

    async def test_shortcut_posts_publicly_only_in_desk_channel(self):
        select = DeskOptions(self.bot).children[0]
        interaction = SimpleNamespace(guild_id=42, channel_id=AI_CHANNEL, user=SimpleNamespace(id=12),
                                      data={"values": [str(STARTERS.index("Any news?"))]}, response=AsyncMock())
        await select.callback(interaction)
        self.assertIn("Training change", interaction.response.send_message.await_args.args[0])
        self.assertFalse(interaction.response.send_message.await_args.kwargs.get("ephemeral", False))
        interaction.channel_id = 123
        await select.callback(interaction)
        self.assertNotIn("Training change", interaction.response.send_message.await_args.args[0])
        self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])
