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
            ('Odam bor, kimda bir kishi kam?', 'Odam bor, bir kishi kam'),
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

    def test_rider_counts_parcels_and_car_requests(self):
        for request in ('5 nafar yo‘lovchi chiqmoqchi', '8ta bolaga joy',
                        'Еттита киши йўлга чиқади', 'Bitta yo‘lovchim bor',
                        'Qumtepadan Quvaga 5 nafar kishiga joy',
                        'Kimda 1 joy bo‘sh?', 'Kimni mashinasida joy bor?',
                        'Posilka olib kelasizmi?', 'Hujjat olib berasizmi',
                        'Taxi chaqirmoqchiman', 'Farg‘onaga kim yurvotti?',
                        'Olib ketadiganlar yozinglar', 'Menga taksi kerak'):
            with self.subTest(request=request):
                self.assertTrue(bot.is_customer_request(request))

    def test_driver_language_overrides_passenger_keywords(self):
        for offer in ('Kimga taksi kerak?', 'Тошкентга кимга машина керак',
                      'Farg‘onaga moshina kerakmi?', 'Taksi kerak kimga?',
                      'Toshkentga ketaman, yo‘lovchilar kerak', '2 ta joy qopti',
                      'Yana 2 kishi olamn', 'Mijoz qidiryapmiz', 'Bo‘sh o‘rinlar mavjud',
                      'Toshkentga ketadiganlar telefon qilsin', '1ta odam kam'):
            with self.subTest(offer=offer):
                self.assertFalse(bot.is_customer_request(f'{offer}\n1 ta ayol bor'))
                self.assertFalse(bot.is_customer_request(f'Odam bor, {offer}'))

    def test_membership_notifications_are_not_trips(self):
        for text in (
            "⚠️ Diyor, yozish uchun guruhga 5 ta odam qo'shing\n\n📊 Qo'shdingiz: 0/5",
            'Диёр, ёзиш учун гуруҳга 5 та одам қўшинг. Қўшдингиз: 0/5',
            'Guruhimizga 5ta odam', 'Gruppaga 3 kishi', 'Kanalga 5 odam',
            'Yozish uchun 4 ta odam qo‘shing. Qo‘shdingiz 1/4',
            'Guruhga 5 odam qo‘shib keyin yozing. Toshkentga 5 ta odam bor',
            'Siz guruhga 2 ta odam qo‘shdingiz. Yana 3 ta odam qo‘shing.',
            'Guruhga 5️⃣ ta odam qo‘shsangiz yozishingiz mumkin',
            'Toshkentga odam bor. Guruhga 5 ta odam taklif qiling',
            'Xabar yozish uchun avval kanalimizga a’zo bo‘ling! Odam bor',
        ):
            with self.subTest(text=text):
                self.assertFalse(bot.is_customer_request(text))

    def test_advertising_overrides_trip_keywords(self):
        for ad in ('Botga start bosing', 'Kanalga obuna bo‘ling', 'Гуруҳга қўшилинг',
                   'Подпишитесь на канал', 'Reklama joylashtirish uchun @admin',
                   'Kanalimizni kuzatib boring', 'Bizga buyurtma bering',
                   'Ilovani yuklab oling', 'Ishga taklif qilamiz', 'Promokod TAXI2026',
                   'Sovrinli tanlovda ishtirok eting', 'Havolani bosing', 'Oson pul toping'):
            with self.subTest(ad=ad):
                self.assertFalse(bot.is_customer_request(f'{ad}\nToshkentga 2 ta odam bor'))
                self.assertFalse(bot.is_customer_request(f'Taksi kerak? {ad}'))

    def test_genuine_group_requests_still_pass(self):
        for text in ('Toshkentga 5 ta odam', 'Шу гуруҳдан 5 киши Тошкентга кетади',
                     'Guruhga yozdim, 5ta odam bor', 'Guruhdan Qo‘shtepaga 5 kishi',
                     'Kanalga a’zo emasman, 5 kishimiz', 'Taksi kerak, chatga yozing',
                     '5 ta odam bor, manzil https://maps.app.goo.gl/demo',
                     'Guruhga yozdim, mashinaga 1 odam qo‘shing, Toshkentga ketamiz',
                     'Toshkentga 1 odam bor, menga taksi buyurtma bering',
                     'Reklama emas, 1 ta odam bor', 'Guruhdan 2 odam bor, qo‘shib ketasizmi?',
                     'Mashinaga yana 1 ta odam qo‘shing 3 kishimiz',
                     '5 ta odam bor 901234567', 'Pochta bor, guruhga ham yozdim'):
            with self.subTest(text=text):
                self.assertTrue(bot.is_customer_request(text))

    def test_informal_passenger_phrases(self):
        for text in ('Шетдан шетга одам бор', 'shetga ketadi', 'shetdan 1 kishi',
                     '2 kichimiz', '3 kishimiz', 'Ikki kishimiz', 'Biz 3 tamiz',
                     'ketishimiz kerak', 'Тошкентга кетишимиз керак'):
            with self.subTest(text=text):
                self.assertTrue(bot.is_customer_request(text))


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
