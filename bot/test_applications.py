import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
from discord import app_commands
from applications import QUESTIONS
from bot import Records, UIUBot, install_commands


class ApplicationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "uiu.sqlite3"
        self.records = Records(self.path)
        self.addCleanup(lambda: self.records.db.close())
        self.bot = UIUBot(42, self.records)
        install_commands(self.bot)
        self.owner = SimpleNamespace(id=10001, send=AsyncMock(), bot=False)
        self.applicant = SimpleNamespace(id=10002, send=AsyncMock(), bot=False)
        self.reviewer = SimpleNamespace(id=10003, send=AsyncMock(), bot=False, mention="<@10003>")
        members = {m.id: m for m in (self.owner, self.applicant, self.reviewer)}
        self.guild = SimpleNamespace(id=42, name="Test UIU", owner_id=self.owner.id,
                                     fetch_member=AsyncMock(side_effect=members.__getitem__))
        self.bot.get_guild = Mock(return_value=self.guild)
        self.channel = Mock(spec=discord.DMChannel)
        self.channel.send = AsyncMock()
        self.seq = 100

    def interaction(self, user):
        return SimpleNamespace(user=user, guild=self.guild, response=AsyncMock(), followup=AsyncMock())

    async def command(self, name, user, *args):
        command = self.bot.tree.get_command("apply") if name == "apply" else self.bot.tree.get_command("applications").get_command(name)
        interaction = self.interaction(user)
        await command.callback(interaction, *args)
        return interaction

    async def reply(self, body, guild=None):
        self.seq += 1
        message = SimpleNamespace(author=self.applicant, channel=self.channel, content=body,
                                  id=self.seq, guild=guild, attachments=[])
        await self.bot.on_message(message)
        return message

    def row(self):
        return self.records.db.execute("SELECT * FROM staff_applications ORDER BY id DESC LIMIT 1").fetchone()

    async def test_complete_both_tracks_and_review_scope(self):
        await self.command("reviewer", self.owner, "IA", self.reviewer)
        for track in QUESTIONS:
            await self.command("apply", self.applicant, track)
            for n, _ in enumerate(QUESTIONS[track]):
                await self.reply(f"Example answer {n}")
            self.assertEqual(len(self.channel.send.await_args.kwargs["embed"].fields), 4)
            await self.reply("submit")
            row = self.row()
            self.assertEqual(row["status"], "pending")
            target = self.reviewer if track == "IA" else self.owner
            self.assertEqual(len(target.send.await_args.kwargs["embed"].fields), 4)
            await self.command("apply", self.applicant, track)
            self.assertEqual(self.row()["id"], row["id"])
            with self.assertRaises((ValueError, app_commands.CheckFailure)):
                await self.command("view", self.applicant, row["id"])
            if track == "Moderator":
                with self.assertRaises(ValueError):
                    await self.command("view", self.reviewer, row["id"])
            await self.command("decide", target, row["id"], "accepted")
            with self.assertRaises(ValueError):
                await self.command("decide", target, row["id"], "declined")
            self.assertEqual(self.row()["status"], "accepted")
        status = await self.command("status", self.applicant)
        self.assertEqual(status.response.send_message.await_args.args[0].count("accepted"), 2)

    async def test_resume_cancel_and_private_data(self):
        await self.command("apply", self.applicant, "Moderator")
        await self.reply("This public reply must be ignored", self.guild)
        self.assertEqual(self.row()["answers"], "[]")
        msg = await self.reply("Draft one")
        await self.bot.on_message(msg)
        self.assertEqual(self.row()["answers"], '["Draft one"]')
        await self.command("apply", self.applicant, "IA")
        self.assertEqual(self.row()["track"], "Moderator")
        self.records.db.close()
        self.records = Records(self.path)
        self.bot = UIUBot(42, self.records)
        install_commands(self.bot)
        await self.command("apply", self.applicant, "Moderator")
        self.assertIn("2/4", self.applicant.send.await_args.kwargs["content"])
        await self.reply("back")
        self.assertEqual(self.row()["answers"], "[]")
        await self.reply("cancel")
        self.assertIsNone(self.row())
        await self.command("apply", self.applicant, "IA")
        await self.reply("My private example")
        self.assertNotIn("My private example", str(self.bot.stats()))
        self.records.erase_user(self.applicant.id)
        self.assertIsNone(self.row())

    async def test_closed_dms_and_permissions(self):
        forbidden = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "DM closed")
        self.applicant.send.side_effect = forbidden
        result = await self.command("apply", self.applicant, "IA")
        self.assertIn("couldn't DM", result.followup.send.await_args.args[0])
        self.assertIsNone(self.row())
        self.applicant.send.side_effect = None
        self.owner.send.side_effect = forbidden
        with self.assertRaises(app_commands.CheckFailure):
            await self.command("reviewer", self.applicant, "IA", self.applicant)
        await self.command("apply", self.applicant, "IA")
        for _ in QUESTIONS["IA"]:
            await self.reply("Example")
        await self.reply("submit")
        self.assertEqual(self.row()["status"], "pending")
        inbox = await self.command("inbox", self.owner, "IA")
        application_id = self.row()["id"]
        self.assertIn(f"#{application_id}", inbox.response.send_message.await_args.args[0])
        self.applicant.send.side_effect = forbidden
        await self.command("decide", self.owner, application_id, "declined")
        self.assertEqual(self.row()["status"], "declined")
