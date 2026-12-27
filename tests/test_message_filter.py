import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import botTaxi as bot


SCREENSHOTS = (
    'olib ketolidiganlar bolsa\naloqaga chiqinglar,\nmaksimum 200ming',
    'Фаргона тошкен почта\nбор',
    'Akalar yo‘lkira narxi\nqancha bo‘lyapti',
)


class MessageFilterTests(unittest.TestCase):
    def test_customer_requests(self):
        for text in (*SCREENSHOTS,
                     'Олиб кетоладиганлар бўлса ёзинг',
                     'Йўлкира нархи қанча бўляпти?',
                     'Toshkentdan Quvaga 2 kishi',
                     'Oltiariqqa 1 odam',
                     'Тошкентдан Фарғонага 1 та жой керак',
                     'Toshkentga 2 ta joy bormi?',
                     'Yuk bor, kim olib ketadi?',
                     'Toshkentga ketadi, odam bor',
                     'Bita odamim blr aka sal kechroqqa'):
            with self.subTest(text=text):
                self.assertTrue(bot.is_customer_request(text))

    def test_driver_offers_and_unrelated_messages(self):
        for text in ('Toshkentga ketadi, 2 ta joy bor',
                     'Тошкентга кетаман, 3 та бўш жойим бор',
                     'Фаргона тошкен почта оламиз',
                     'Toshkentdan 2 kishi olaman',
                     '1 ta odam bor, yana 3 ta joy bor',
                     'Taksi kerak bo‘lsa yozing',
                     'Yo‘lkira 180 ming, joy qoldi',
                     'Moshina kerakmas',
                     'Akalar narxi qancha bo‘lyapti?',
                     'Maksimum 200ming',
                     'Bola maktabga ketadi', '', None):
            with self.subTest(text=text):
                self.assertFalse(bot.is_customer_request(text))

    def test_similar_words_change_meaning_in_context(self):
        pairs = (
            ('Ayol kishi bor edi', 'Mashinada ayol kishi bor, 2 ta odam kam'),
            ('Шу ерга кетади', 'Шу ерга кетади, 1 та одам кам'),
            ('Shu yerda odam bor', 'Mashinada 1ta odam bor'),
            ('Kim olib ketadi?', 'Toshkentga odam bor, olib ketaman'),
            ('Pochta bor, kim oladi?', 'Pochta ham olaman, 1ta odam bor'),
            ('Kimda 2 ta joy bor?', 'Toshkentga 2 ta joy bor'),
            ('Toshkentga 1 ta joy kerak', 'Toshkentga 1 ta odam kerak'),
            ('1 ta kamlarga bitta odam bor', 'Bitta odam bor, 1 ta kam'),
            ('1 ta odam kam bo‘lsa men boraman', '1 ta odam kam, ayol bor'),
            ('Mashinada ayol kishi bormi?', 'Mashinada ayol kishi bor'),
            ('Ayol kishi bor mashina kerak', '1 ta ayol bor, 2 ta bo‘sh joy tel 901234567'),
            ('Shu yerga bitta odam ketadi', 'Bola maktabga ketadi'),
            ('Qumtepaga ikki nafar ayol', 'Qumtepaga ikki nafar ayol olaman'),
            ('2 ta odam bor, pulim kam', '2 ta odam bor, bitta kam'),
        )
        for request, offer in pairs:
            with self.subTest(request=request, offer=offer):
                self.assertTrue(bot.is_customer_request(request))
                self.assertFalse(bot.is_customer_request(offer))

    def test_driver_signals_across_the_whole_message(self):
        for customer in ('odam bor', '1 ta ayol kishi bor', 'ПОЧТА БОР'):
            for driver in ('1 ta ka', '2takam', '2️⃣ ta odam kam', '2 та одам кам',
                           'ikkita kishi kam', '1 ta yo‘lovchi olinadi', 'odam olaman',
                           'Toshkentga yuraman', '2 ta odam olamz', '2 kishi yetmayapti'):
                with self.subTest(customer=customer, driver=driver):
                    self.assertTrue(bot.is_customer_request(customer))
                    self.assertFalse(bot.is_customer_request(f'{customer}\n{driver}'))
                    self.assertFalse(bot.is_customer_request(f'{driver}, {customer}'))

    def test_phone_is_not_enough_to_identify_a_driver(self):
        for phone in ('90 123 45 67', '+998 (90) 123-45-67', '901234567'):
            for text in ('4 ta odam bor brat sz yozvoring bordi keldi ga tolemiz',
                         'shetdan shetga odam bor', 'Toshkentga 2 kichimiz',
                         '3 та кишимиз', '1 ayol bor', 'Pochta bor',
                         'Toshkentga 2 odam bor 180 mingdan beramiz',
                         'Toshkentga Cobalt kerak', 'ketishimiz kk'):
                with self.subTest(text=text, phone=phone):
                    self.assertTrue(bot.is_customer_request(f'{text} {phone}'))
            for text in ('Toshkentga ketaman 180 mingdan', 'Тошкентга кетаман кобальт',
                         'Odam bor yana olamiz', '1 ayol bor 2 ta kam', 'Odam bor, olaman',
                         'Шетдан одам бор, 1 та кам', 'Toshkentga yuraman'):
                with self.subTest(text=text, phone=phone):
                    self.assertFalse(bot.is_customer_request(f'{text} {phone}'))

    def test_informal_passenger_phrases(self):
        for text in ('Шетдан шетга одам бор', 'shetga ketadi', 'shetdan 1 kishi',
                     '2 kichimiz', '3 kishimiz', 'Ikki kishimiz', 'Biz 3 tamiz',
                     'ketishimiz kerak', 'Тошкентга кетишимиз керак'):
            with self.subTest(text=text):
                self.assertTrue(bot.is_customer_request(text))


class HandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_edited_request_and_original_text(self):
        client = SimpleNamespace(send_message=AsyncMock())
        event = SimpleNamespace(
            id=1, chat_id=-1001234567890, is_group=True, is_channel=False,
            chat=SimpleNamespace(title='Taxi'), sender_id=42,
            sender=bot.User(id=42, first_name='Ali', username='test_user'),
            message=SimpleNamespace(post_author=None),
            raw_text='Mashinada ayol kishi bor, 2 ta odam kam',
        )
        with patch.multiple(bot, client=client, TARGET_ENTITIES={1: 'target'},
                            RECENT_MESSAGES=bot.TTLCache(10), SENT_TO=bot.TTLCache(10)):
            await bot.handler(event)
            client.send_message.assert_not_awaited()

            requests = ('Shu yerga ketadi', *SCREENSHOTS)
            for event.id, event.raw_text in enumerate(requests, 1):
                await bot.handler(event)
                await bot.handler(event)
            self.assertEqual(client.send_message.await_count, len(requests))
            for text, call in zip(requests, client.send_message.await_args_list):
                self.assertIn(text, call.args[1])
                self.assertIn('Мижоз личкаси', call.args[1])
