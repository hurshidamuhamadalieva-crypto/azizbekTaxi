import unittest
from collections import Counter
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telethon.tl.types import (
    InputMessageEntityMentionName, InputPeerChannel, InputPeerUser, InputUser,
    InputUserFromMessage, PeerUser, User,
)

import botTaxi as bot


class ProfileTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.uid = 8000000042
        self.event = SimpleNamespace(
            id=127, chat_id=-1001234567890, is_group=True, is_channel=True,
            input_chat=InputPeerChannel(1234567890, 300),
            chat=SimpleNamespace(title='Taxi'), sender_id=self.uid,
            sender=User(id=self.uid, first_name='😎', access_hash=123),
            message=SimpleNamespace(post_author=None),
            raw_text='4 ta odam bor brat sz yozvoring bordi keldi ga tolemiz',
        )
        self.client = SimpleNamespace(
            send_message=AsyncMock(), get_entity=AsyncMock(return_value=None),
            get_input_entity=AsyncMock(side_effect=ValueError('missing')),
        )
        state = patch.multiple(
            bot, client=self.client, TARGET_ENTITIES={1: 'target'},
            RECENT_MESSAGES=bot.TTLCache(10), SENT_TO=bot.TTLCache(10),
            CHAT_CACHE=bot.TTLCache(10), SENDER_CACHE=bot.TTLCache(10),
            FLOW_COUNTS=Counter(),
        )
        state.start()
        self.addCleanup(state.stop)

    def check_mentions(self, call, user):
        text = call.args[1]
        self.assertIn(self.event.raw_text, text)
        self.assertLess(text.index('Мижоз:'), text.index(str(self.uid)))
        self.assertLess(text.index(str(self.uid)), text.index('Телефон:'))
        self.assertNotIn('Асл хабарга ўтиш', text)
        encoded = text.encode('utf-16-le')
        names = []
        for entity in call.kwargs['formatting_entities']:
            if isinstance(entity, InputMessageEntityMentionName):
                self.assertEqual(entity.user_id, user)
                self.assertTrue(bytes(entity))
                names.append(encoded[entity.offset * 2:(entity.offset + entity.length) * 2].decode('utf-16-le'))
        self.assertEqual(names, ['😎', 'Мижоз личкаси'])

    async def test_direct_id_and_emoji_name_need_no_lookup(self):
        await bot.handler(self.event)
        self.client.send_message.assert_awaited_once()
        self.check_mentions(self.client.send_message.await_args, InputUser(self.uid, 123))
        self.client.get_entity.assert_not_awaited()
        self.client.get_input_entity.assert_not_awaited()

    async def test_username_and_missing_sender_id(self):
        self.event.sender_id = None
        self.event.sender.username = 'test_customer'
        await bot.handler(self.event)
        text = self.client.send_message.await_args.args[1]
        self.assertIn(f'<code>{self.uid}</code>', text)
        self.assertEqual(text.count('https://t.me/test_customer'), 2)
        self.assertNotIn('Асл хабарга ўтиш', text)

    async def test_only_rejected_target_uses_source(self):
        async def reject_hash(entity, text, **kwargs):
            for item in kwargs['formatting_entities']:
                if (entity == 'target' and isinstance(item, InputMessageEntityMentionName)
                        and isinstance(item.user_id, InputUser)):
                    raise bot.errors.EntityMentionUserInvalidError(None)

        self.client.send_message.side_effect = reject_hash
        bot.TARGET_ENTITIES[2] = 'other'
        await bot.handler(self.event)
        await bot.handler(self.event)
        calls = self.client.send_message.await_args_list
        self.assertEqual(Counter(c.args[0] for c in calls), {'target': 2, 'other': 1})
        retry = [c for c in calls if c.args[0] == 'target'][-1]
        self.check_mentions(retry, InputUserFromMessage(self.event.input_chat, self.event.id, self.uid))
        self.assertEqual(bot.FLOW_COUNTS['sent'], 2)
        self.client.get_entity.assert_not_awaited()

    async def test_rejected_source_retries_session_profile(self):
        self.event.sender.access_hash = None
        self.client.get_input_entity.side_effect = None
        self.client.get_input_entity.return_value = InputPeerUser(self.uid, 456)
        self.client.send_message.side_effect = [bot.errors.UserIdInvalidError(None), None]
        await bot.handler(self.event)
        self.client.get_input_entity.assert_awaited_once_with(PeerUser(self.uid))
        self.check_mentions(self.client.send_message.await_args, InputUser(self.uid, 456))

    async def test_refresh_by_source_message(self):
        self.event.sender.access_hash = None
        self.client.send_message.side_effect = [bot.errors.UserIdInvalidError(None), None]
        self.client.get_entity.return_value = User(id=self.uid, first_name='😎', access_hash=789)
        await bot.handler(self.event)
        self.client.get_entity.assert_awaited_once_with(
            InputUserFromMessage(self.event.input_chat, self.event.id, self.uid)
        )
        self.check_mentions(self.client.send_message.await_args, InputUser(self.uid, 789))

    async def test_unavailable_profile_keeps_id_and_original_link(self):
        self.event.sender.access_hash = None
        self.client.send_message.side_effect = [bot.errors.UserIdInvalidError(None), None]
        self.client.get_entity.return_value = User(id=42, username='wrong_user')
        await bot.handler(self.event)
        text = self.client.send_message.await_args.args[1]
        self.assertNotIn('wrong_user', text)
        self.assertIn(f'<code>{self.uid}</code>', text)
        self.assertIn(f'tg://openmessage?user_id={self.uid}', text)
        self.assertIn('Мижоз личкаси', text)
        self.assertIn('Асл хабарга ўтиш', text)

    async def test_rejected_chat_link_still_delivers_id(self):
        self.event.input_chat = None
        self.event.sender.access_hash = None
        self.client.send_message.side_effect = [bot.errors.UrlInvalidError(None), None]
        await bot.handler(self.event)
        text = self.client.send_message.await_args.args[1]
        self.assertIn(f'<code>{self.uid}</code>', text)
        self.assertNotIn('tg://', text)
        self.assertIn('Асл хабарга ўтиш', text)

    async def test_profile_phone_fallback(self):
        self.event.input_chat = None
        self.event.sender.phone = '998901234567'
        self.client.send_message.side_effect = [bot.errors.UserIdInvalidError(None), None]
        await bot.handler(self.event)
        text = self.client.send_message.await_args.args[1]
        self.assertIn(f'<code>{self.uid}</code>', text)
        self.assertIn('https://t.me/+998901234567', text)
        self.assertNotIn('Асл хабарга ўтиш', text)

    async def test_anonymous_post_has_no_customer_id(self):
        self.event.sender_id = None
        self.event.sender = None
        self.event.post_author = 'Taxi'
        await bot.handler(self.event)
        text = self.client.send_message.await_args.args[1]
        self.assertNotIn('Мижоз ID', text)
        self.assertNotIn('Мижоз личкаси', text)
        self.assertIn('Асл хабарга ўтиш', text)
