import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot import Records, UIUBot, install_commands
from desk_activities import CASES, PartnerControls, ReportEditor
from server_assistant import AI_CHANNEL, desk_payload


class ActivityTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.records = Records(Path(temp.name) / "test.sqlite")
        self.addCleanup(self.records.db.close)
        self.bot = UIUBot(42, self.records)
        install_commands(self.bot)
        self.channel = SimpleNamespace(id=AI_CHANNEL, parent_id=None, send=AsyncMock(), permissions_for=lambda _: SimpleNamespace(view_channel=True))

    def click(self, uid=10001, channel=None):
        channel = channel or self.channel
        return SimpleNamespace(user=SimpleNamespace(id=uid, mention=f"<@{uid}>", bot=False), channel=channel, channel_id=channel.id,
                               guild_id=42, response=AsyncMock(), followup=AsyncMock())

    async def test_brief_assignments_signup_and_fit(self):
        start = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
        self.records.schedule("Harbor shift", "Bring a notebook", "BRM5", start, 10001)
        self.records.schedule_training("Records workshop", start, 10001)
        text, view = desk_payload(self.bot, "I've got 30 minutes what can I do?", 10001)
        self.assertIn("Harbor shift", text)
        self.assertIn("Records workshop", text)
        self.assertNotIn("assignment", text)
        self.assertIn("solo", desk_payload(self.bot, "brief me for 2 minutes", 10001)[0])
        for button in view.children:
            i = self.click()
            await button.callback(i)
            self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
        self.assertEqual(self.records.profile(10001)["scheduled_operations"], 1)
        self.assertEqual(self.records.db.execute("SELECT COUNT(*) FROM training_signups").fetchone()[0], 1)
        fit = desk_payload(self.bot, "Xbox no mic and I like sea ops", 10001)[0]
        self.assertIn("andreix", fit)
        self.assertIn("mic is optional", fit)

    async def test_case_has_distinct_clues_and_one_resolution(self):
        thread = SimpleNamespace(id=52, parent_id=AI_CHANNEL, mention="<#52>", send=AsyncMock(), add_user=AsyncMock())
        self.channel.create_thread = AsyncMock(return_value=thread)
        await self.bot.tree.get_command("case-partner").callback(self.click(), self.click(10002).user)
        view = PartnerControls(self.bot)
        first, second, other = (self.click(i, thread) for i in (10001,10002,10003))
        await view.clue.callback(other)
        self.assertIn("two investigators", other.response.send_message.await_args.args[0])
        await view.clue.callback(first)
        self.assertIn("Witness", first.response.send_message.await_args.args[0])
        await view.solve.callback(first)
        self.assertNotIn("view", first.response.send_message.await_args.kwargs)
        await view.clue.callback(second)
        self.assertIn("Dispatch", second.response.send_message.await_args.args[0])
        await view.solve.callback(first)
        select = first.response.send_message.await_args.kwargs["view"].children[0]
        scenario = self.records.db.execute("SELECT scenario FROM partner_cases").fetchone()[0]
        select._values = [str(CASES[scenario][4])]
        await select.callback(first)
        self.assertIn("Case closed", first.response.send_message.await_args.args[0])
        await select.callback(first)
        self.assertIn("closed or unavailable", first.response.send_message.await_args.args[0])

    async def test_report_draft_edit_resume_publish(self):
        start = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        op = self.records.schedule("Field desk", "Rehearsal", "BRM5", start, 10001)
        self.records.db.execute("UPDATE operations SET status='completed' WHERE id=?", (op,))
        cmd = self.bot.tree.get_command("debrief")
        other = self.click(10002)
        await cmd.callback(other, op, "Unrelated")
        self.assertNotIn("view", other.response.send_message.await_args.kwargs)
        host = self.click()
        await cmd.callback(host, op, "Catalogued the files. Radios worked well. Next time bring labels.")
        initial = host.response.send_message.await_args.kwargs
        self.assertTrue(initial["ephemeral"])
        self.assertEqual(initial["embed"].fields[1].value, "Radios worked well.")
        await initial["view"].edit.callback(host)
        modal = host.response.send_modal.await_args.args[0]
        self.assertIsInstance(modal, ReportEditor)
        for item, value in zip(modal.children, ("Logged the exhibit.", "Clear handover.", "Bring labels.")):
            item._value = value
        await modal.on_submit(host)
        await cmd.callback(host, op, None)
        draft = host.response.send_message.await_args.kwargs
        host.message = SimpleNamespace(embeds=[draft["embed"]])
        self.channel.send.return_value = SimpleNamespace(id=900)
        await draft["view"].publish.callback(host)
        await draft["view"].publish.callback(host)
        self.channel.send.assert_awaited_once()
        self.assertEqual(self.channel.send.await_args.kwargs["embed"].fields[0].value, "Logged the exhibit.")
