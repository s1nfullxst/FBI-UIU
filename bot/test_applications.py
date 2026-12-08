import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
from discord import app_commands
from applications import IAReview, QUESTIONS, create_tables, deliver_ia
from bot import Records, UIUBot, install_commands, staff_check, case_check
from server_assistant import AI_CHANNEL, IA_CHANNEL, MANAGER_ROLES, answer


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
        self.ia_channel = Mock(spec=discord.TextChannel, id=IA_CHANNEL, guild=self.guild)
        self.ia_channel.send = AsyncMock(side_effect=lambda **kw: SimpleNamespace(id=kw["nonce"] + 1000))
        self.ia_channel.get_partial_message.side_effect = lambda mid: SimpleNamespace(edit=self.edit_card(mid))
        self.bot.get_channel = Mock(return_value=self.ia_channel)
        self.channel = Mock(spec=discord.DMChannel)
        self.channel.send = AsyncMock()
        self.seq = 100

    def edit_card(self, message_id):
        self.last_edit = AsyncMock(return_value=SimpleNamespace(id=message_id))
        return self.last_edit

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
            recipient = self.ia_channel if track == "IA" else self.owner
            self.assertEqual(len(recipient.send.await_args.kwargs["embed"].fields), 4)
            self.ia_channel.send.assert_awaited_once()
            self.reviewer.send.assert_not_awaited()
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

    async def test_persistent_retry(self):
        self.ia_channel.send.side_effect = discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), "channel")
        await self.command("apply", self.applicant, "IA")
        for _ in QUESTIONS["IA"]:
            await self.reply("example")
        await self.reply("submit")
        self.assertIn("delayed", self.channel.send.await_args.args[0])
        first_nonce = self.ia_channel.send.await_args.kwargs["nonce"]
        self.records.db.close()
        self.records = Records(self.path)
        self.bot.records = self.records
        self.ia_channel.send.side_effect = None
        self.ia_channel.send.return_value = SimpleNamespace(id=500)
        await deliver_ia(self.bot)
        await deliver_ia(self.bot)
        self.assertEqual(self.ia_channel.send.await_count, 2)
        self.assertEqual(self.ia_channel.send.await_args.kwargs["nonce"], first_nonce)
        self.bot.get_channel.assert_called_with(IA_CHANNEL)

    async def test_pre_channel_submissions_get_one_private_review_notice(self):
        db = self.records.db
        with db:
            db.execute("DROP TABLE ia_delivery_queue")
            db.execute("CREATE TABLE ia_delivery_queue(application_id INTEGER PRIMARY KEY)")
            for index, (track, status, message) in enumerate((
                ("IA", "pending", IA_CHANNEL - 10), ("IA", "accepted", IA_CHANNEL - 9),
                ("Moderator", "pending", IA_CHANNEL - 8), ("IA", "draft", IA_CHANNEL - 7),
                ("IA", "pending", IA_CHANNEL + 1), ("IA", "pending", IA_CHANNEL + 2),
            ), 1):
                db.execute("INSERT INTO staff_applications(id,member_id,track,status,last_message,answers) "
                           "VALUES(?,?,?,?,?,?)", (index, str(index), track, status, message, '["Private answer"]'))
            db.execute("INSERT INTO ia_delivery_queue VALUES(6)")
        create_tables(db)
        await deliver_ia(self.bot)
        create_tables(db)
        await deliver_ia(self.bot)
        calls = self.ia_channel.send.await_args_list
        self.assertEqual(len(calls), 3)
        for case_id, call in zip((1, 2), calls[:2]):
            embed = call.kwargs["embed"]
            self.assertEqual(embed.title, f"Internal Affairs application #{case_id}")
            self.assertIn("View application", embed.description)
            labels = ["View application", "Accept", "Deny"] + (["Suggest follow-up"] if case_id == 1 else [])
            self.assertEqual([b.label for b in call.kwargs["view"].children], labels)
            self.assertEqual(len(embed.fields), 0)
            self.assertNotIn("<@", embed.description)
        self.assertEqual(calls[2].kwargs["embed"].fields[0].value, "Private answer")

    async def test_buttons_restore_check_reviewer_and_only_decide_once(self):
        await self.command("apply", self.applicant, "IA")
        for n in range(4):
            await self.reply(f"Answer {n}")
        await self.reply("submit")
        row = self.row()
        self.assertEqual([b.label for b in self.ia_channel.send.await_args.kwargs["view"].children], ["Accept", "Deny", "Suggest follow-up"])
        view = next(v for v in self.bot.persistent_views if isinstance(v, IAReview))
        def click(user):
            i = self.interaction(user)
            i.channel_id, i.message = IA_CHANNEL, SimpleNamespace(id=row["ia_message_id"])
            return i
        denied = click(self.reviewer)
        await view.accept.callback(denied)
        self.assertTrue(denied.response.send_message.await_args.kwargs["ephemeral"])
        self.applicant.roles = [SimpleNamespace(id=next(iter(MANAGER_ROLES)))]
        await view.deny.callback(click(self.applicant))
        self.assertEqual(self.row()["status"], "pending")
        detail = click(self.owner)
        await view.read.callback(detail)
        self.assertTrue(detail.response.send_message.await_args.kwargs["ephemeral"])
        self.assertEqual(len(detail.response.send_message.await_args.kwargs["embed"].fields), 4)
        await view.deny.callback(click(self.owner))
        await view.accept.callback(click(self.owner))
        self.assertEqual(self.row()["status"], "declined")
        self.assertEqual(self.applicant.send.await_count, 2)  # start DM and one decision
        self.assertEqual(self.last_edit.await_args.kwargs["embed"].footer.text, "Denied")
        self.assertTrue(all(b.disabled for b in self.last_edit.await_args.kwargs["view"].children))

    async def test_migration_edits_existing_card_and_only_applicant_can_share(self):
        db = self.records.db
        with db:
            db.execute("INSERT INTO staff_applications(member_id,track,status,answers,last_message,ia_message_id,ia_private_answers) "
                       "VALUES(?,'IA','pending',?,10,0,1)", (str(self.applicant.id), '["A","B","C","D"]'))
            db.execute("INSERT INTO ia_delivery_queue VALUES(1,1)")
        async def history(**kwargs):
            yield SimpleNamespace(author=SimpleNamespace(id=400), id=321, embeds=[discord.Embed(title="Internal Affairs application #1")])
        self.bot._connection.user = SimpleNamespace(id=400)
        self.ia_channel.history = history
        await deliver_ia(self.bot)
        self.ia_channel.send.assert_not_awaited()
        self.assertEqual(self.row()["ia_message_id"], 321)
        self.assertEqual(len(self.last_edit.await_args.kwargs["embed"].fields), 0)
        await self.command("share", self.owner, 1, True)
        await self.command("share", self.applicant, 1, False)
        self.assertEqual(self.row()["ia_private_answers"], 1)
        await self.command("share", self.applicant, 1, True)
        self.assertEqual(len(self.last_edit.await_args.kwargs["embed"].fields), 4)
        self.assertEqual(self.row()["ia_private_answers"], 0)
        await self.command("decide", self.owner, 1, "accepted")
        self.assertEqual(self.last_edit.await_args.kwargs["embed"].footer.text, "Accepted")
        self.assertEqual(len(self.last_edit.await_args.kwargs["embed"].fields), 4)

    async def test_followup_requires_reviewer_send_and_keeps_reply_private(self):
        await self.command("apply", self.applicant, "IA")
        for answer in ["Fairness", "I would gather evidence", "Recuse", "Summarize"]:
            await self.reply(answer)
        await self.reply("submit")
        app = self.row()
        def click(user):
            i = self.interaction(user)
            i.channel_id, i.message = IA_CHANNEL, SimpleNamespace(id=app["ia_message_id"])
            return i
        view = IAReview(self.bot)
        i = click(self.owner)
        await view.followup.callback(i)
        self.assertIn("witness", i.response.send_message.await_args.args[0])
        draft = i.response.send_message.await_args.kwargs["view"]
        await draft.send_question.callback(click(self.reviewer))
        self.assertEqual(self.applicant.send.await_count, 1)
        await draft.send_question.callback(click(self.owner))
        await draft.send_question.callback(click(self.owner))
        self.assertEqual(self.applicant.send.await_count, 2)
        await self.reply(f"followup {app['id']} Compare both accounts")
        i = click(self.owner)
        await view.followup.callback(i)
        self.assertIn("Compare both accounts", i.response.send_message.await_args.args[0])
        self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
        self.ia_channel.send.assert_awaited_once()

    async def test_manager_roles(self):
        user = SimpleNamespace(id=500, guild_permissions=SimpleNamespace(manage_guild=False))
        interaction = self.interaction(user)
        interaction.client = self.bot
        self.guild.fetch_member = AsyncMock(return_value=user)
        for role_id in MANAGER_ROLES:
            user.roles = [SimpleNamespace(id=role_id)]
            self.assertTrue(await staff_check(interaction))
            self.assertTrue(await case_check(interaction))
            await self.command("inbox", user, "IA")
            await self.command("inbox", user, "Moderator")
            with self.assertRaises(app_commands.CheckFailure):
                await self.command("reviewer", user, "IA", self.reviewer)
        user.roles = []
        with self.assertRaises(app_commands.CheckFailure):
            await self.command("inbox", user, "IA")

    async def test_ai_boundaries_and_server_answers(self):
        channel = SimpleNamespace(id=AI_CHANNEL, send=AsyncMock())
        msg = SimpleNamespace(channel=channel, guild=self.guild, author=self.applicant, webhook_id=None,
                              content="How do I apply for IA?")
        await self.bot.on_message(msg)
        self.assertIn("/apply", channel.send.await_args.args[0])
        for changed in ({"guild": SimpleNamespace(id=99)}, {"webhook_id": 1}, {"author": SimpleNamespace(bot=True)}):
            await self.bot.on_message(SimpleNamespace(**(vars(msg) | changed)))
        channel.id = IA_CHANNEL
        await self.bot.on_message(msg)
        channel.send.assert_awaited_once()
        cmd = self.bot.tree.get_command("ask")
        interaction = self.interaction(self.applicant)
        interaction.guild_id, interaction.channel_id = self.guild.id, IA_CHANNEL
        await cmd.callback(interaction, "What is ADV?")
        self.assertTrue(interaction.response.send_message.await_args.kwargs["ephemeral"])
        interaction.channel_id = AI_CHANNEL
        await cmd.callback(interaction, "What is ADV?")
        self.assertIn("Vermont", interaction.response.send_message.await_args.args[0])
        self.assertIn("/operation list", answer("when is the next operation", self.bot))
