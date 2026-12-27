import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import botTaxi as bot


class MessageFilterTests(unittest.TestCase):
    def test_all_configured_keywords_match(self):
        for keyword in bot.KEYWORDS:
            with self.subTest(keyword=keyword):
                self.assertTrue(bot.matches_keywords(keyword))

    def test_case_spacing_and_line_breaks(self):
        for text in ('TAKSI   KERAK', 'ОдаМ\nБОР', 'Фаргона тошкен почта\nбор'):
            with self.subTest(text=text):
                self.assertTrue(bot.matches_keywords(text))

    def test_empty_text_never_matches(self):
        for text in (None, '', '  \n'):
            self.assertFalse(bot.matches_keywords(text))


class HandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_notice_skips_lookups_and_edits_are_rechecked(self):
        notice = "Diyor, yozish uchun guruhga 5 ta odam qo‘shing\nQo‘shdingiz: 0/5"
        client = SimpleNamespace(send_message=AsyncMock())
        event = SimpleNamespace(
            id=1, chat_id=-1001234567890, is_group=True, is_channel=True,
            sender_id=55, sender=bot.User(id=55, first_name='Admin', bot=True),
            chat=SimpleNamespace(title='Taxi'), message=SimpleNamespace(post_author=None),
            raw_text=notice,
        )
        with patch.multiple(bot, client=client, TARGET_ENTITIES={1: 'target'},
                            CHAT_CACHE=bot.TTLCache(10), SENDER_CACHE=bot.TTLCache(10),
                            RECENT_MESSAGES=bot.TTLCache(10), SENT_TO=bot.TTLCache(10)):
            with patch.object(bot, 'get_sender_info', new_callable=AsyncMock) as lookup:
                await bot.handler(event)
                event.id = 2
                event.sender = bot.User(id=56, first_name='Ali', username='test_user')
                event.sender_id = 56
                await bot.handler(event)
                lookup.assert_not_awaited()
                client.send_message.assert_not_awaited()

            event.raw_text = 'Toshkentga 5 ta odam bor'
            await bot.handler(event)
            await bot.handler(event)
            event.id = 3
            event.sender_id = 57
            event.sender = bot.User(id=57, first_name='Bek', username='other_user')
            await bot.handler(event)
            self.assertEqual(client.send_message.await_count, 2)
            self.assertIn('https://t.me/test_user', client.send_message.await_args_list[0].args[1])
            self.assertIn('https://t.me/other_user', client.send_message.await_args_list[1].args[1])

    async def test_only_keyword_matches_are_forwarded(self):
        client = SimpleNamespace(send_message=AsyncMock())
        event = SimpleNamespace(
            id=1, chat_id=-1001234567890, is_group=True, is_channel=False,
            chat=SimpleNamespace(title='Taxi'), sender_id=42,
            sender=bot.User(id=42, first_name='Ali', username='test_user'),
            message=SimpleNamespace(post_author=None),
            raw_text='Qumtepaga ikki nafar ayol',
        )
        with patch.multiple(bot, client=client, TARGET_ENTITIES={1: 'target'},
                            RECENT_MESSAGES=bot.TTLCache(10), SENT_TO=bot.TTLCache(10)):
            await bot.handler(event)
            client.send_message.assert_not_awaited()

            # Haydovchi yoki reklama matnidagi mos kalit ibora ham yetarli.
            requests = ('Kimga taksi kerak?', 'Odam bor, 2 ta kam',
                        'Taksi kerak? Kanalga obuna bo‘ling', 'Фаргона тошкен почта\nбор')
            for event.id, event.raw_text in enumerate(requests, 1):
                await bot.handler(event)
                await bot.handler(event)
            self.assertEqual(client.send_message.await_count, len(requests))
            for text, call in zip(requests, client.send_message.await_args_list):
                self.assertIn(text, call.args[1])
                self.assertIn('Мижоз личкаси', call.args[1])
