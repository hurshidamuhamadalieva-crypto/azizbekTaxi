import re
import time
import asyncio
import logging
import warnings
from collections import Counter, OrderedDict, deque
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from html import escape
from telethon import TelegramClient, errors, events, utils
from telethon.extensions import html as telegram_html
from telethon.tl.types import (
    PeerChat, InputPeerChat, MessageEntityMentionName,
    Channel, Chat, User, PeerUser, InputUser, InputUserFromMessage, InputPeerUser,
    InputPeerUserFromMessage, InputPeerSelf, InputMessageEntityMentionName, MessageEntityTextUrl,
)

# =================== TELEGRAM API ===================
api_id = 39524864
api_hash = 'a662de3b974b00a0d10861bdc138aaba'

# sequential_updates=False -> Telethon bir nechta kelgan xabarni ketma-ket emas,
# balki bir vaqtda (parallel) qayta ishlaydi. Bu botni sezilarli tezlashtiradi,
# chunki guruhlar ko'p bo'lganda xabarlar navbatda kutib turmaydi.
# Import/test paytida sessiya ochilmaydi; ulanish faqat main() ichida.
client = None
logger = logging.getLogger(__name__)

# =================== SKIP CHAT ID ===================
# Ushbu guruh/kanallardagi xabarlar hech qachon tekshirilmaydi.
SKIP_CHAT_IDS = [
    -1004421086204
]

# =================== TARGET CHAT ID ===================
# Topilgan e'lonlar shu guruh(lar)ga yuboriladi.
TARGET_CHAT_IDS = [
    -1004421086204
]

# =================== KALIT SO'ZLAR (LOTIN + KIRILL) ===================
# Iboralarni kichik harflarda, bitta bo'shliq bilan yozing.
# Filtr katta harflar, ortiqcha bo'shliqlar va turli apostroflarni o'zi hisobga oladi.
# Aralash yozuvdagi iboralar lotin va kirill harflari birga ishlatilgan xabarlar uchun.

# Yo'lovchilar, odam soni va joy so'rovlari
KEYWORDS_ODAM_BOR = [
    # Lotin
    '1 kishi bor', '1 kishi bor edi', '1 kishi bor ekan', '1 kishi ekan',
    '1 kishi hozirga ekan', '1 kiwi bor edi', '1 kiwi bor ekan', '1 ta kamlarga',
    '1 ta qiz bola bor', '1 ta qiz bor', '1kishi bor', '1kishi ekan', '1kishi xozirga ekan',
    '1odam bor', '1ta kamla', '1ta kamlarga', '1ta odam bor', '1ta odam hozirga bor',
    '1ta qiz bola bor', '1ta qiz bor', '2 kishi bor', '2 kishi bor edi', '2 kishi bor ekan',
    '2 kishi ekan', '2 kishimiz', '2 kiwi bor edi', '2 kiwi bor ekan', '2 kiwimiz',
    '2-kishi bor', '2-ta ayolkishi bor', '2-ta kishi bor', '2-ta odam bor', '2kishi bor',
    '2kishi ekan', '2kishimiz', '2kiwimiz', '2ta ayol bor', '2ta odam bor', '3 kishi bor',
    '3 kishi bor edi', '3 kishi bor ekan', '3 kishi ekan', '3 kishimiz', '3 kiwi bor edi',
    '3 kiwi bor ekan', '3 kiwimiz', '3-kishi bor', '3-ta ayolkishi bor', '3-ta kishi bor',
    '3-ta odam bor', '3kishi bor', '3kishi ekan', '3kishimiz', '3kiwimiz', '3ta odam bor',
    '4 kishi bor', '4 kishi bor edi', '4 kishi bor ekan', '4 kishimiz', '4 kiwi bor edi',
    '4 kiwi bor ekan', '4 kiwimiz', '4 odam bor', '4-kishi bor', '4-ta ayolkishi bor',
    '4-ta kishi bor', '4-ta odam bor', '4kishi bor', '4kishi ekan', '4kishimiz', '4kiwimiz',
    '4ta odam bor', 'amirsoydan 1kishi', 'andijondan 2kishi bor', 'andijondan 3kishi bor',
    'andijondan 4kishi bor', 'andijondan 5kishi bor', 'andijondan qoqonga 1 kishi bor',
    'andijondan qoqonga 2 kishi bor', 'andijondan qoqonga 3 kishi bor',
    'andijondan qoqonga 4 kishi bor', 'andijondan qoqonga 5 kishi bor',
    'andijondan qoqonga odam bor', 'andijondan yaypanga 1 kishi bor',
    'andijondan yaypanga 2 kishi bor', 'andijondan yaypanga 3 kishi bor',
    'andijondan yaypanga odam bor', 'ayol kishi bolsin', "ayol kishisi bo'lsin",
    "ayollar bo'lsin", 'ayollar bolsin', 'bagdodan 1kishi bor', 'bir kishi hozirga ekan',
    'bir qiz bir bola bor', 'bita odam bor', 'bitta kamlarga', 'bitta odam bor',
    "bog'doddan 2kishi", 'bogdodga odam bor', 'buvaydadan odam bor', 'buvaydaga odam bor',
    'chimyondan toshkentga 1 ta odam bor', 'chirchiqdan 1 ayol bor', 'chirchiqdan 1 kishi',
    'chirchiqdan 1kishi', 'chirchiqdan 1ta ayol bor', 'chirchiqdan bir ayol bor',
    'chirchiqdan uchkoprikka ayol bor', 'ertagaga qoqonga 1kishi', "farg'onaga 1kishi",
    "farg'onaga 2kishi", "farg'onaga 3kishi", "farg'onaga 4kishi", 'fargonadan 1kishi',
    'fargonaga 2 kishi', 'fargonaga 2kishi', 'fargonaga odam bor', "g'azalkantdan 2 kishi",
    "g'azalkentdan 1kishi", 'gazalkentdan 1kishi', 'gazalkentdan 2kishi',
    'hozirga 1 kishi bor ekan', 'hozirga bir odam bor', 'ikkita odam bor', 'kampilek odam bor',
    'katta yoshli ayol bor', 'kompilek odam bor', 'komplek odam bor', 'komplekt odam bor',
    'maksim gorkiydan 1 kishi bor', 'maksim gorkiydan odam bor',
    "o'zimizdan 1kishi", 'odam bor', 'odam bor 1', 'odam bor 2', 'odam bor 3', 'odam bor 4',
    'odam bor edi', 'odam bor ekan', 'odam borakan', 'odam.bor', 'odambor',
    'oldi mestaga odam bor', 'orqa salonga odam bor', 'ozimizdan 1kishi', 'ozimizdan 2 kishi',
    'qibraydan 1 kishi', 'qiz bola bor', 'qoqondan odam bor', 'qoqonga 1 kishi bor',
    'qoqonga 1 kishi bor ekan', 'qoqonga 1kishi', 'qoqonga 2 kishi bor',
    'qoqonga 2 kishi bor ekan', 'qoqonga 3 kishi bor', 'qoqonga 3 kishi bor ekan',
    'qoqonga 4 kishi bor ekan', 'qoqonga 5 kishi bor ekan', 'qoqonga 6 kishi bor ekan',
    'qoqonga 7 kishi bor ekan', 'qoqonga 8 kishi bor ekan', 'qoqonga odam bor',
    'rishotondan 1kiwi', 'rishotondan 1kiwi bor', 'rishton dan toshga 1ta odam bor',
    'rishtonda bitaa odam', 'rishtonga 1kishi', 'rishtonga 1kishi bor', 'rishtonga 2kishi',
    'rishtonga 2kishi bor ekan', 'rishtonga 3 ta odam bor', 'rishtonga 3kishi',
    'rishtonga 4kishi', 'rishtonga bir kishi', 'rishtonga odam bor',
    'rishtoni uyratiga bita odam bor', 'tashkentdan rishtonga odam bor', "to'rtta odam bor",
    'tortta odam bor', 'toshdan 2 kishimiz', 'toshkenda odam bor',
    "toshkendan bog'dodga odam bor", "toshkendan farg'onaga odam bor", 'toshkenga 1kishi',
    'toshkenga 1kishi bor', 'toshkentdan 1 kishi bering degan',
    'toshkentdan 1 kishi bering deganga', 'toshkentdan 1 kiwi bering degan',
    'toshkentdan 1 kiwi bering deganga', 'toshkentdan 2 kishi bering degan',
    'toshkentdan 2 kishi bering deganga', 'toshkentdan 2 kiwi bering deganga',
    'toshkentdan 3 kishi bering degan', 'toshkentdan 3 kishi bering deganga',
    'toshkentdan 3 kiwi bering deganga', 'toshkentdan 4 kishi bering degan',
    'toshkentdan 4 kishi bering deganga', 'toshkentdan 4 kiwi bering deganga',
    'toshkentdan bagdodga odam bor', 'toshkentdan bir kishi', 'toshkentdan rishtonga 1odam bor',
    'toshkentga 1kishi', 'toshkentga 1kishi bor', 'toshkentga 1ta odam bor',
    'toshkentga 2kishi', 'toshkentga 3kishi', 'toshkentga 4kishi', 'toshkentga odam bor',
    'toshketga 1kishi', 'towga 1kishi', 'towga 2kishi', 'towga 3kishi', 'towga 4kishi',
    'uchkoprikda 1kishi', 'uchkoprikdan 1kishi', 'uchta odam bor', 'yangiqorgondan 1kishi',
    'yangiyuldan 1 kishi', 'zangiotadan 1 kishi',
    '1 kishi chiqadi', '1 ta ayol bor', '1 ta joy kerak', "1 ta yo'lovchi bor",
    '2 kishi chiqadi', '2 kishi ketmoqchi', '2 ta joy kerak', "2 ta yo'lovchi bor",
    'bir kishi ketmoqchi', 'bitta joy bormi', "bitta yo'lovchi bor", 'ikki kishimiz',
    'ikkita joy bormi', 'oilaviy ketmoqchimiz', "oldi bo'sh bo'lsin", 'oldi joy kerak',
    'oldidan joy kerak', 'ona bola bor', 'orqadan joy kerak', 'uch kishimiz',
    '1 kishi chiqmoqchi', "1 kishi yo'lga chiqadi", '1 kishiga joy', '1 odam ketmoqchi',
    '1 ta erkak bor', '1 ta kishi bor', '1ta kishi bor', '2 kishi chiqmoqchi', '2 kishiga joy',
    '2 odam ketmoqchi', '2 ta ayol bor', '2 ta kishi bor', '2 ta odam chiqadi', '2ta kishi bor',
    '3 ta kishi bor', '3ta kishi bor', '4 ta kishi bor', '4ta kishi bor', '5 kishi bor',
    '5kishi bor', 'ayol kishi ketmoqchi', 'bir kishi bor', 'bir kishilik joy',
    "bir o'zim ketaman", 'bir odam chiqadi', "bir yo'lovchi bor", 'bitta ayol bor',
    'bitta joy kerak', 'bogdoddan 1 kishi', 'bogdoddan 2kishi', 'bogdoddan 3 kishi',
    'bogdodga 1kishi', 'bogdodga 2 kishi', 'bogdodga 3kishi', 'bolali ayol bor',
    'bolam bilan ketaman', 'chirchiqdan 2kishi', 'chirchiqdan 3 kishi',
    'chirchiqdan rishtonga bir ayol', 'chirchiqqa 1 kishi', 'chirchiqqa 2kishi',
    "farg'onadan 1 kishi", "farg'onadan 2 kishi", "farg'onadan 2kishi", "farg'onadan 3 kishi",
    "farg'onadan 4kishi", "farg'onadan oltiariqqa 2 ta odam",
    "farg'onadan toshkentga 2 ta odam", 'fargonadan 1 kishi', 'fargonadan 2 kishi',
    'fargonadan 2kishi', 'fargonadan 3 kishi', 'fargonadan 4kishi', 'fargonaga 1 kishi',
    'fargonaga 3 kishi', 'fargonaga 4kishi', 'gazalkentdan 1 kishi', 'gazalkentdan 2 kishi',
    'ikki ayol bor', 'ikki kishi bor', 'ikkita joy kerak', 'ikkovimiz ketamiz',
    "marg'ilondan 1 kishi", "marg'ilondan 2kishi", "marg'ilondan 3 kishi",
    "marg'ilondan 4kishi", "marg'ilondan rishtonga bitta odam",
    "marg'ilondan toshkentga ikki kishi", "marg'ilonga 1 kishi", "marg'ilonga 1kishi",
    "marg'ilonga 2 kishi", "marg'ilonga 2kishi", "marg'ilonga 3 kishi", "marg'ilonga 4kishi",
    'margilondan 1kishi', 'margilondan 2 kishi', 'margilondan 3kishi', 'margilondan 4 kishi',
    'margilonga 1 kishi', 'margilonga 1kishi', 'margilonga 2 kishi', 'margilonga 2kishi',
    'margilonga 3kishi', 'margilonga 4 kishi', 'oldi joy bormi', 'oldidan joy bormi',
    'oltiariqdan 1 kishi', 'oltiariqdan 2kishi', 'oltiariqdan 3 kishi', 'oltiariqdan 4kishi',
    "oltiariqdan farg'onaga bitta odam", 'oltiariqdan toshkentga bir kishi',
    'oltiariqga 1 kishi', 'oltiariqga 1kishi', 'oltiariqga 2 kishi', 'oltiariqga 2kishi',
    'oltiariqga 3 kishi', 'oltiariqga 4kishi', 'oltiariqqa 1 kishi', 'oltiariqqa 1kishi',
    'oltiariqqa 2 kishi', 'oltiariqqa 2kishi', 'oltiariqqa 3kishi', 'oltiariqqa 4 kishi',
    'orqadan joy bormi', 'qibraydan 1kishi', 'qibraydan 2 kishi',
    "qibraydan farg'onaga 2 ta odam", 'quvadan 1 kishi', 'quvadan 2kishi', 'quvadan 3 kishi',
    'quvaga 1 kishi', 'quvaga 2kishi', 'quvaga 3 kishi', 'rishtondan 1kishi',
    'rishtondan 2 kishi', 'rishtondan 3kishi', 'rishtondan 4 kishi',
    "rishtondan marg'ilonga 1 ta odam", 'rishtondan toshkentga bitta odam', 'rishtonga 2 kishi',
    'rishtonga 3 kishi', 'rishtonga 4 kishi', "to'rt kishi bor", 'toshkentdan 1 kishi',
    'toshkentdan 2kishi', 'toshkentdan 3 kishi', 'toshkentdan 4kishi',
    "toshkentdan farg'onaga bir kishi", "toshkentdan marg'ilonga bitta odam",
    'toshkentdan oltiariqqa 1 ta odam', 'toshkentdan rishtonga 2 ta odam',
    "toshkentdan uchko'prikka bir kishi", 'toshkentdan yaypanga bir kishi',
    'toshkentga 2 kishi', 'toshkentga 3 kishi', 'toshkentga 4 kishi', 'uch kishi bor',
    "uchko'prikdan 1 kishi", "uchko'prikdan 2kishi", "uchko'prikdan 3 kishi",
    "uchko'prikka 1kishi", "uchko'prikka 2 kishi", "uchko'prikka 3kishi",
    'uchkoprikdan 1 kishi', 'uchkoprikdan 2kishi', 'uchkoprikdan 3 kishi',
    'uchkoprikka 1 kishi', 'uchkoprikka 2kishi', 'uchkoprikka 3 kishi', 'uchovimiz ketamiz',
    'yangiqorgonga 1 kishi', 'yangiqorgonga 2kishi', 'yangiyoldan 1kishi',
    'yangiyoldan 2 kishi', 'yaypandan 1kishi', 'yaypandan 2 kishi', 'yaypandan 3kishi',
    'yaypandan toshkentga 2 ta odam', 'yaypanga 1kishi', 'yaypanga 2 kishi', 'yaypanga 3kishi',
    'yunusoboddan 1 kishi', 'yunusoboddan 2kishi', 'yunusoboddan oltiariqqa bitta odam',
    'yunusobodga 1kishi', 'yunusobodga 2 kishi',
    "fargonadan toshkentga yo'lovchi", "farg'onadan bo'kaga bir kishi",

    # Kirill
    '1 киши бор', '1 киши бор еди', '1 киши бор екан', '1 киши екан', '1 киши ҳозирга экан',
    '1 та камларга', '1 та қиз бола бор', '1 та қиз бор', '1киши бор', '1киши екан',
    '1киши хозирга экан', '1одам бор', '1та камла', '1та камларга', '1та одам бор',
    '1та одам ҳозирга бор', '1та қиз бола бор', '1та қиз бор', '2 киши бор', '2 киши бор еди',
    '2 киши бор екан', '2 киши екан', '2 кишимиз', '2-киши бор', '2-та аёлкиши бор',
    '2-та киши бор', '2-та одам бор', '2киши бор', '2киши екан', '2кишимиз', '2та аёл бор',
    '2та одам бор', '3 киши бор', '3 киши бор еди', '3 киши бор екан', '3 киши екан',
    '3 кишимиз', '3-киши бор', '3-та аёлкиши бор', '3-та киши бор', '3-та одам бор',
    '3киши бор', '3киши екан', '3кишимиз', '3та одам бор', '4 киши бор', '4 киши бор еди',
    '4 киши бор екан', '4 кишимиз', '4 одам бор', '4-киши бор', '4-та аёлкиши бор',
    '4-та киши бор', '4-та одам бор', '4киши бор', '4киши екан', '4кишимиз', '4та одам бор',
    'амирсойдан 1киши', 'аёл киши болсин', 'аёл кишиси бўлсин', 'аёллар болсин',
    'аёллар бўлсин', 'багдодан 1киши бор', 'бағдодан 1киши бор', 'бир киши ҳозирга экан',
    'бир қиз бир бола бор', 'битта камларга', 'битта одам бор', 'боғдоддан 2киши',
    'газалкентдан 1киши', 'газалкентдан 2киши', 'ертагага қоқонга 1киши', 'зангиотадан 1 киши',
    'иккита одам бор', 'кампилек одам бор', 'катта ёшли аёл бор', 'компилек одам бор',
    'компилект одам бор', 'комплек одам бор', 'комплект одам бор',
    'максим горкийдан 1 киши бор', 'максим горкийдан одам бор', 'одам бор', 'одам бор 1',
    'одам бор 2', 'одам бор 3', 'одам бор 4', 'одам бор еди', 'одам бор екан', 'одам бор эди',
    'одам бор экан', 'одам боракан', 'одам.бор', 'одамбор', 'озимиздан 1киши',
    'озимиздан 2 киши', 'риштонга 1 киши', 'риштонга 1киши', 'риштонга 1киши бор',
    'риштонга 2киши', 'риштонга 3киши', 'риштонга 4киши', 'риштонга бир киши',
    'риштонга одам бор', 'ташкентдан риштонга одам бор', "то'ртта одам бор", 'тортта одам бор',
    'тошкенга 1киши', 'тошкенга 1киши бор', 'тошкенда одам бор', 'тошкендан боғдодга одам бор',
    'тошкендан фарғонага одам бор', 'тошкентга 1 киши', 'тошкентга 1киши',
    'тошкентга 1киши бор', 'тошкентга 1та одам бор', 'тошкентга 2киши', 'тошкентга 3киши',
    'тошкентга 4киши', 'тошкентга одам бор', 'тошкентдан 1 киши беринг деган',
    'тошкентдан 1 киши беринг деганга', 'тошкентдан 2 киши беринг деган',
    'тошкентдан 2 киши беринг деганга', 'тошкентдан 3 киши беринг деган',
    'тошкентдан 3 киши беринг деганга', 'тошкентдан 4 киши беринг деган',
    'тошкентдан 4 киши беринг деганга', 'тошкентдан багдодга одам бор',
    'тошкентдан бағдодга одам бор', 'тошкентдан бир киши', 'тошкентдан боғдодга одам бор',
    'тошкентдан риштонга 1одам бор', 'тошкентдан фарғонага одам бор', 'тошкетга 1киши',
    'тўрта одам бор', 'тўртта одам бор', 'учкоприкда 1киши', 'учкоприкдан 1киши',
    'учкўприкда 1киши',
    'учкўприкдан 1киши', 'учта одам бор', 'фаргонага 2киши', 'фаргонага одам бор',
    'фаргонадан 1киши', 'фарғонага 1 киши', 'фарғонага 1киши', 'фарғонага 2киши',
    'фарғонага 3киши', 'фарғонага 4киши', 'фарғонага одам бор', 'фарғонадан 1киши',
    'чирчиқдан 1 аёл бор', 'чирчиқдан 1 киши', 'чирчиқдан 1киши', 'чирчиқдан 1та аёл бор',
    'чирчиқдан бир аёл бор', 'чирчиқдан учкоприкка аёл бор', 'эртагага қўқонга 1киши',
    'янгийўлдан 1 киши', 'янгиюлдан 1 киши', 'янгиқоргондан 1киши', 'янгиқўрғондан 1киши',
    'ўзимиздан 1киши', 'ғазалкантдан 2 киши', 'ғазалкентдан 1киши', 'ғазалкентдан 2 киши',
    'қибрайдан 1 киши', 'қиз бола бор', 'қоқонга 1киши', 'қоқонга одам бор',
    'қоқондан одам бор', 'қўқонга 1киши', 'қўқонга одам бор', 'қўқондан одам бор',
    'ҳозирга 1 киши бор экан', 'ҳозирга бир одам бор',
    '1 киши чиқади', '1 киши экан', '1 та аёл бор', '1 та жой керак', '1 та йўловчи бор',
    '1киши экан', '2 киши кетмоқчи', '2 киши чиқади', '2 киши экан', '2 та жой керак',
    '2 та йўловчи бор', '2киши экан', '3 киши экан', '3киши экан', '4киши экан',
    'андижондан 5киши бор', 'андижондан қоқонга 5 киши бор', 'бир киши кетмоқчи',
    'битта жой борми', 'битта йўловчи бор', 'икки кишимиз', 'иккита жой борми',
    'оилавий кетмоқчимиз', 'олди бўш бўлсин', 'олди жой керак', 'олдидан жой керак',
    'она бола бор', 'орқадан жой керак', 'ришотондан 1киши', 'риштонда битаа одам',
    'тошга 1киши', 'тошга 2киши', 'тошга 3киши', 'тошга 4киши', 'уч кишимиз',
    'фаргонага 2 киши', 'қоқонга 5 киши бор экан', 'қоқонга 6 киши бор экан',
    'қоқонга 7 киши бор экан', 'қоқонга 8 киши бор экан',
    '1 киши йўлга чиқади', '1 киши чиқмоқчи', '1 кишига жой', '1 одам кетмоқчи',
    '1 та еркак бор', '1 та киши бор', '1та киши бор', '2 киши чиқмоқчи', '2 кишига жой',
    '2 одам кетмоқчи', '2 та аёл бор', '2 та киши бор', '2 та одам чиқади', '2та киши бор',
    '3 та киши бор', '3та киши бор', '4 та киши бор', '4та киши бор', '5 киши бор', '5киши бор',
    'аёл киши кетмоқчи', 'бир йўловчи бор', 'бир киши бор', 'бир кишилик жой',
    'бир одам чиқади', 'бир ўзим кетаман', 'битта аёл бор', 'битта жой керак', 'богдодга 1киши',
    'богдодга 2 киши', 'богдодга 3киши', 'богдоддан 1 киши', 'богдоддан 2киши',
    'богдоддан 3 киши', 'болали аёл бор', 'болам билан кетаман', 'газалкентдан 1 киши',
    'газалкентдан 2 киши', 'икки аёл бор', 'икки киши бор', 'иккита жой керак',
    'икковимиз кетамиз', 'маргилонга 1 киши', 'маргилонга 1киши', 'маргилонга 2 киши',
    'маргилонга 2киши', 'маргилонга 3киши', 'маргилонга 4 киши', 'маргилондан 1киши',
    'маргилондан 2 киши', 'маргилондан 3киши', 'маргилондан 4 киши', 'марғилонга 1 киши',
    'марғилонга 1киши', 'марғилонга 2 киши', 'марғилонга 2киши', 'марғилонга 3 киши',
    'марғилонга 4киши', 'марғилондан 1 киши', 'марғилондан 2киши', 'марғилондан 3 киши',
    'марғилондан 4киши', 'марғилондан риштонга битта одам', 'марғилондан тошкентга икки киши',
    'олди жой борми', 'олдидан жой борми', 'олтиариқга 1 киши', 'олтиариқга 1киши',
    'олтиариқга 2 киши', 'олтиариқга 2киши', 'олтиариқга 3 киши', 'олтиариқга 4киши',
    'олтиариқдан 1 киши', 'олтиариқдан 2киши', 'олтиариқдан 3 киши', 'олтиариқдан 4киши',
    'олтиариқдан тошкентга бир киши', 'олтиариқдан фарғонага битта одам', 'олтиариққа 1 киши',
    'олтиариққа 1киши', 'олтиариққа 2 киши', 'олтиариққа 2киши', 'олтиариққа 3киши',
    'олтиариққа 4 киши', 'орқадан жой борми', 'риштонга 2 киши', 'риштонга 3 киши',
    'риштонга 4 киши', 'риштондан 1киши', 'риштондан 2 киши', 'риштондан 3киши',
    'риштондан 4 киши', 'риштондан марғилонга 1 та одам', 'риштондан тошкентга битта одам',
    'тошкентга 2 киши', 'тошкентга 3 киши', 'тошкентга 4 киши', 'тошкентдан 1 киши',
    'тошкентдан 2киши', 'тошкентдан 3 киши', 'тошкентдан 4киши',
    'тошкентдан марғилонга битта одам', 'тошкентдан олтиариққа 1 та одам',
    'тошкентдан риштонга 2 та одам', 'тошкентдан учкўприкка бир киши',
    'тошкентдан фарғонага бир киши', 'тошкентдан яйпанга бир киши', 'тўрт киши бор',
    'уч киши бор', 'учкоприкдан 1 киши', 'учкоприкдан 2киши', 'учкоприкдан 3 киши',
    'учкоприкка 1 киши', 'учкоприкка 2киши', 'учкоприкка 3 киши', 'учкўприкдан 1 киши',
    'учкўприкдан 2киши', 'учкўприкдан 3 киши', 'учкўприкка 1киши', 'учкўприкка 2 киши',
    'учкўприкка 3киши', 'учовимиз кетамиз', 'фаргонага 1 киши', 'фаргонага 3 киши',
    'фаргонага 4киши', 'фаргонадан 1 киши', 'фаргонадан 2 киши', 'фаргонадан 2киши',
    'фаргонадан 3 киши', 'фаргонадан 4киши', 'фарғонадан 1 киши', 'фарғонадан 2 киши',
    'фарғонадан 2киши', 'фарғонадан 3 киши', 'фарғонадан 4киши',
    'фарғонадан олтиариққа 2 та одам', 'фарғонадан тошкентга 2 та одам', 'чирчиқдан 2киши',
    'чирчиқдан 3 киши', 'чирчиқдан риштонга бир аёл', 'чирчиққа 1 киши', 'чирчиққа 2киши',
    'юнусободга 1киши', 'юнусободга 2 киши', 'юнусободдан 1 киши', 'юнусободдан 2киши',
    'юнусободдан олтиариққа битта одам', 'яйпанга 1киши', 'яйпанга 2 киши', 'яйпанга 3киши',
    'яйпандан 1киши', 'яйпандан 2 киши', 'яйпандан 3киши', 'яйпандан тошкентга 2 та одам',
    'янгиёлдан 1киши', 'янгиёлдан 2 киши', 'янгиқоргонга 1 киши', 'янгиқоргонга 2киши',
    'қибрайдан 1киши', 'қибрайдан 2 киши', 'қибрайдан фарғонага 2 та одам', 'қувага 1 киши',
    'қувага 2киши', 'қувага 3 киши', 'қувадан 1 киши', 'қувадан 2киши', 'қувадан 3 киши',
    'фаргонадан тошкентга йўловчи', 'фарғонадан бўкага бир киши',

    # Aralash yozuv
    '1 киwи бор еди', '1 киwи бор екан', '2 киwи бор еди', '2 киwи бор екан', '2 киwимиз',
    '2киwимиз', '3 киwи бор еди', '3 киwи бор екан', '3 киwимиз', '3киwимиз', '4 киwи бор еди',
    '4 киwи бор екан', '4 киwимиз', '4киwимиз', 'towга 1киши', 'towга 2киши', 'towга 3киши',
    'towга 4киши', 'компилект odam бор', 'ришотондан 1киwи', 'ришотондан 1киwи бор',
    'тоwга 1киши', 'тоwга 2киши', 'тоwга 3киши', 'тоwга 4киши',
    'тошкентдан 1 киwи беринг деган', 'тошкентдан 1 киwи беринг деганга',
    'тошкентдан 2 киwи беринг деганга', 'тошкентдан 3 киwи беринг деганга',
    'тошкентдан 4 киwи беринг деганга',
]

# Mashina, haydovchi va bagaj
KEYWORDS_MASHINA = [
    # Lotin
    '1kishi ayol kishili mashina kerak', 'assalomu alaykum shopir kk',
    'ayol kishi bor mashina sorashyabdi', 'ayol kishisi bor mashina bormi',
    'ayoli bor mashina kerak', 'ayollar bor mashina bormi', 'ayollar bor mashina kerak',
    'ayollar bor moshina kerak', 'ayollari bor mashina kerak', 'bagajli mashina kerak',
    'bosh mashina bormi', 'bosh mashina kerak', 'boshi bormi',
    "farg'onaga toshkentdan moshina kerak", "farg'onaga toshkenttan moshina kk",
    'hozirga yuradigan moshina bormi', 'hozirga yurib turgan mashina kerak', 'jentra kerak',
    'kobalt kerak', 'mashina izlayapman', 'mashina kera', 'mashina keraa', 'mashina kerak',
    'mashina kerak edi', 'mashina kere', 'mashina kerek', 'mashina topaman', 'moshina kerak',
    'moshina kere', "oldi bo'sh mashina kerak", 'pustoy mashina kerak', 'qoqonga moshina bor',
    'qoqonga moshina bormi', 'qoqonga moshina kerak', 'qoqonga moshina kk',
    'qoqonga moshina topaman', 'quqonga moshin kk', 'quqonga moshina bor',
    'quqonga moshina bormi', 'quqonga moshina kerak', 'quqonga moshina topaman', 'shopir kerak',
    'srochni yuradigan taxi kerak', 'tom bagaj kerak', "toshkentdan farg'onaga mashina kerak",
    "toshkentdan farg'onaga mashina kerek", 'toshkentdan fargonaga moshina kere',
    'toshkentdan pustoy mashina kerak', 'yengil mashina kerak', 'yetboradigan mashina bormi',
    'haydovchi kerak', 'mashina kk', 'mashina qidiryapman', 'moshin kerak', 'moshina kk',
    'shofyor kerak', 'taksi bormi', 'taksi kerak', 'taksi kk', 'yakka ketishga mashina',
    "7 o'rinli mashina", 'ayol haydovchi izlayapman', 'bagajga joy kerak',
    'bagaji katta mashina', 'bagajli taksi', 'haydovchi bormi', 'haydovchi topiladimi',
    "hozir jo'naydigan mashina", 'konditsionerli mashina', 'mashina izlaymiz',
    "mashina jo'naydimi", 'mashina topiladimi', 'mashina yubora olasizmi',
    'mashinadan joy kerak', 'moshin bormi', 'moshina bormi', 'moshina qidiryapman',
    'moshina topiladimi', 'moshna kerak', 'moshna kerk', 'oilaviy safarga mashina',
    'shafyor kerak', 'shofyor bormi', 'shopir bormi', 'taksi chaqirib bering',
    'taksi chaqirmoqchiman', 'taksi izlayapman', 'taksi kere', 'taksi kutyapman',
    'taksi qidiryapman', 'taksi topiladimi', 'taksidan joy kerak', 'taksiga joy kerak',
    "yo'lda joy bormi", "yolg'iz ketishga taksi",
    'taksi kerk', 'taksikere', 'taksikerak', 'taksi zarur', 'taksi topib bering',

    # Kirill
    '1киши аёл кишили машина керак', 'акалар срочно тошкенга мошина кере тел кворилар!!!',
    'аёл киши бор машина сорашябди', 'аёл киши бор машина сўрашяпти', 'аёли бор машина керак',
    'аёллар бор машина борми', 'аёллар бор машина керак', 'аёллар бор мошина керак',
    'багажли машина керак', 'бош машина борми', 'бош машина керак', 'боши борми',
    'джентра керак', 'енгил машина керак', 'жентра керак', 'йенгил машина керак',
    'кобалт керак', 'кобальт керак', 'машина бор', 'машина излаяпман', 'машина кера',
    'машина кераа', 'машина керак', 'машина керак еди', 'машина кере', 'машина керек',
    'машина топаман', 'мошина керак', 'мошина кере', 'пустой машина керак',
    'срочни юрадиган такси керак', 'срочни юрадиган тахи керак',
    'тошкентдан фаргонага мошина кере', 'тошкентдан фарғонага машина керак',
    'тошкентдан фарғонага машина керек', 'фарғонага тошкентдан мошина керак',
    'фарғонага тошкенттан мошина кк', 'шопир керак',
    'ассалому алайкум шопир кк', 'машина кк', 'машина қидиряпман', 'мошин керак', 'мошина кк',
    'такси борми', 'такси керак', 'такси кк', 'том багаж керак', 'шофёр керак',
    'якка кетишга машина', 'қоқонга мошина бор', 'қоқонга мошина борми', 'қоқонга мошина кк',
    'қоқонга мошина топаман', 'қуқонга мошин кк', 'қуқонга мошина бор', 'қуқонга мошина борми',
    'қуқонга мошина топаман', 'ҳайдовчи керак', 'ҳозирга юрадиган мошина борми',
    '7 ўринли машина', 'аёл ҳайдовчи излаяпман', 'багажга жой керак', 'багажи катта машина',
    'багажли такси', 'йўлда жой борми', 'кондитсионерли машина', 'машина жўнайдими',
    'машина излаймиз', 'машина топиладими', 'машина юбора оласизми', 'машинадан жой керак',
    'мошин борми', 'мошина борми', 'мошина топиладими', 'мошина қидиряпман', 'мошна керак',
    'мошна керк', 'оилавий сафарга машина', 'такси излаяпман', 'такси кере', 'такси кутяпман',
    'такси топиладими', 'такси чақириб беринг', 'такси чақирмоқчиман', 'такси қидиряпман',
    'таксига жой керак', 'таксидан жой керак', 'шафёр керак', 'шопир борми', 'шофёр борми',
    'ёлғиз кетишга такси', 'ҳайдовчи борми', 'ҳайдовчи топиладими', 'ҳозир жўнайдиган машина',
    'такси керк', 'таксикере', 'таксикерак', 'такси зарур', 'такси топиб беринг',

    # Aralash yozuv
    'машina кераа', 'машина керeк',
]

# Pochta, yuk va dostavka
KEYWORDS_POCHTA = [
    # Lotin
    'andijondan pochta bor', 'andijondan pochta bormi', 'andijondan pochta kerak',
    'andijondan pochta ketadi', 'andijondan qoqonga 1ta pochta bor',
    'andijondan qoqonga 2ta pochta bor', 'andijondan qoqonga pochta bor',
    'andijondan qoqonga pochta bormi', 'andijondan qoqonga pochta kerak',
    'andijondan qoqonga pochta ketadi', 'bagajga yuk bor', 'bochta bor edi', 'dastafka',
    'dastafka bor', 'dastavka bor', 'dostavka bor', "farg'ona pochta bor", 'pochta bor',
    'pochta bor ekan', 'pochta borakan', 'pochta borekan', 'pochta bormi', 'pochta kerak',
    'pochta ketadi', 'pochta olib ketadi', 'poshta bor', 'yuk bor',
    'dostavka kerak', "pochta jo'nataman", 'pochta olasizmi', 'pochta olib boradigan',
    'pochta yuboraman', 'posilka bor', "yuk jo'natish kerak", 'yuk olib ketish kerak',
    'dastavka kerak', 'dori olib kelish kerak', 'dori yuborish kerak', "hujjat jo'nataman",
    'hujjat olib borish kerak', 'hujjat yuborish kerak', 'kichkina posilka yuboraman',
    "pochta jo'natish kerak", "pochta jo'natmoqchiman", 'pochta oladigan mashina',
    'pochta oladiganlar bormi', 'pochta olib berasizmi', 'pochta olib borasizmi',
    'pochta olib borish kerak', 'pochta olib kelasizmi', 'pochta olib kelish kerak',
    'pochta tashiydigan', 'pochta topshirish kerak', 'pochta yuborish kerak',
    'pochta yubormoqchiman', "posilka jo'nataman", "posilka jo'natish kerak",
    'posilka olib borish kerak', 'yuk olasizmi', 'yuk olib borish kerak',
    'yuk olib kelish kerak', 'yuk tashish kerak', 'yuk tashiydigan mashina', 'yuk yuboraman',
    'yuk yuborish kerak',

    # Kirill
    'багажга юк бор', 'даставка бор', 'дастафка', 'дастафка бор', 'доставка бор', 'почта бор',
    'почта борми', 'почта керак', 'почта кетади', 'почта олиб кет', 'почта олиб кетади',
    'пошта бор', 'пучта бор', 'риштонга почта бор', 'риштондан почта бор',
    'тошкентга почта бор', 'тошкентдан почта бор', 'юк бор',
    'бочта бор эди', 'доставка керак', 'посилка бор', 'почта жўнатаман', 'почта оласизми',
    'почта олиб борадиган', 'почта юбораман', 'юк жўнатиш керак', 'юк олиб кетиш керак',
    'даставка керак', 'дори олиб келиш керак', 'дори юбориш керак', 'кичкина посилка юбораман',
    'посилка жўнатаман', 'посилка жўнатиш керак', 'посилка олиб бориш керак',
    'почта жўнатиш керак', 'почта жўнатмоқчиман', 'почта оладиган машина',
    'почта оладиганлар борми', 'почта олиб берасизми', 'почта олиб борасизми',
    'почта олиб бориш керак', 'почта олиб келасизми', 'почта олиб келиш керак',
    'почта ташийдиган', 'почта топшириш керак', 'почта юбориш керак', 'почта юбормоқчиман',
    'юк оласизми', 'юк олиб бориш керак', 'юк олиб келиш керак', 'юк ташийдиган машина',
    'юк ташиш керак', 'юк юбораман', 'юк юбориш керак', 'ҳужжат жўнатаман',
    'ҳужжат олиб бориш керак', 'ҳужжат юбориш керак',

    # Aralash yozuv
    'доставкa бор', 'доставкa керак',
]

# Ketish va qatnov so'rovlari
KEYWORDS_KETISH = [
    # Lotin
    'andijondan kim oladi', 'andijondan kim yuryabdi', 'andijonga kim oladi',
    'andijonga kim yuryabdi', 'bagdodga ketishi kerak', 'fargonaga kim yuryabdi', 'ketadi',
    'ketishi kerak', 'ketvotti', 'kim oladi', 'kim yurapti akalar', 'kim yuryabdi',
    "o'zimizdan kim bor", 'ozimizdan kim bor', 'srochni kim yuryabdi', 'toshkentga ketaman',
    'yuradiganla bormi', 'yuradiganlar bormi', 'yurayotganla bomi',
    'yurayotganla bormi', 'yurayotganlar bomi', 'yurayotganlar bormi', 'yurediganla bormi',
    'yurediganlar bomi', 'yurediganlar bormi',
    "farg'onaga ketayapman", 'ketayotgan mashina', "kim jo'nayapti", 'kim ketayapti',
    'kim olib keta oladi', 'rishtonga ketmoqchimiz', 'toshkentga ketishimiz kerak',
    'toshkentga ketmoqchiman',
    'bukaga kim boradi', "bo'kaga kim boradi", '43 kalonkaga kim boradi',

    # Kirill
    'багдодга кетиши керак', 'бағдодга кетиши керак', 'кетади', 'кетвотди', 'кетвотти',
    'кетишади', 'кетиши керак', 'кетяпт', 'ким юрапти акалар', 'ким юрябди', 'ким юряпти',
    'озимиздан ким бор', 'срочни ким юрябди', 'тошкентга кетаман',
    'фаргонага ким юрябди', 'фарғонага ким юряпти', 'юрадиганла борми', 'юрадиганлар борми',
    'юраётганла боми', 'юраётганла борми', 'юраётганлар боми', 'юраётганлар борми',
    'юредиганла борми', 'юредиганлар боми', 'юредиганлар борми', 'ўзимиздан ким бор',
    'андижонга ким олади', 'андижондан ким олади', 'кетаётган машина', 'ким жўнаяпти',
    'ким кетаяпти', 'ким олади', 'ким олиб кета олади', 'риштонга кетмоқчимиз',
    'тошкентга кетишимиз керак', 'тошкентга кетмоқчиман', 'фарғонага кетаяпман',
    'букага ким боради', 'бўкага ким боради', '43 калонкага ким боради',

    # Aralash yozuv
    'юредигaнла борми', 'юредигaнлар боми', 'юредигaнлар борми',
]

# Manzil va yo'l haqi
KEYWORDS_YONALISH = [
    # Lotin
    'chichiqdan 1 ayol bor uchkuprikka keladi', "chirchiqdan uchko'prikka keladi",
    'maksim gorkidan', 'maksim gorkiydan', 'maksuim gorkidan', 'maxim gorkiydan',
    'toshkendan margilonga qanchekan',
    'andijonga qancha', "farg'onaga qancha", "marg'ilonga qancha", "qo'qonga qancha",
    'rishtondan toshkentga necha pul', 'rishtonga qancha', "toshkentdan farg'onaga necha pul",
    "toshkentdan qo'qonga necha pul", 'toshkentdan rishtonga necha pul', 'toshkentga qancha',
    "bog'dodga qancha", 'bugun oltiariqqa kim boradi', "ertaga marg'ilonga kim boradi",
    'ertalab toshkentga kim boradi', "farg'onadan toshkentga yo'lkira", "farg'onaga necha pul",
    "farg'onaga yo'l haqi", "hozir farg'onaga kim boradi", 'kechga rishtonga kim boradi',
    "marg'ilondan toshkentga yo'lkira", "marg'ilonga necha pul", "marg'ilonga yo'l haqi",
    "oltiariqdan toshkentga yo'lkira", 'oltiariqga qancha', 'oltiariqqa necha pul',
    'oltiariqqa qancha', 'quvaga qancha', "rishtondan toshkentga yo'lkira",
    'rishtonga necha pul', "rishtonga yo'l haqi", "toshkentdan marg'ilonga yo'lkira",
    "toshkentdan oltiariqqa yo'lkira", "toshkentdan rishtonga yo'lkira", 'toshkentga necha pul',
    "toshkentga yo'l haqi", 'tunda toshkentga kim boradi', "uchko'prikka qancha",
    'yaypanga qancha', 'pustoy kerak', "qo'qonga qancha", "qo'qonga necha pul", "qo'qonga pustoy kerak",
    'amirsoyga pustoy kerak', 'pustoy kerak amirsoyga', 'pustoy kerak amrsoyga', 'pustoy kerak bogdodga', 'pustoy kerak bugunga', 'pustoy kerak chirchiqqa',

    # Kirill
    'максим горкидан', 'максим горкийдан', 'максуим горкидан', 'чирчиқдан учкўприкка келади',
    'чичиқдан 1 аёл бор учкуприкка келади',
    'андижонга қанча', 'марғилонга қанча', 'риштонга қанча', 'риштондан тошкентга неча пул',
    'тошкендан маргилонга қанчекан', 'тошкентга қанча', 'тошкентдан риштонга неча пул',
    'тошкентдан фарғонага неча пул', 'тошкентдан қўқонга неча пул', 'фарғонага қанча',
    'қўқонга қанча',
    'боғдодга қанча', 'бугун олтиариққа ким боради', 'кечга риштонга ким боради',
    'марғилонга йўл ҳақи', 'марғилонга неча пул', 'марғилондан тошкентга йўлкира',
    'олтиариқга қанча', 'олтиариқдан тошкентга йўлкира', 'олтиариққа неча пул',
    'олтиариққа қанча', 'риштонга йўл ҳақи', 'риштонга неча пул', 'риштондан тошкентга йўлкира',
    'тошкентга йўл ҳақи', 'тошкентга неча пул', 'тошкентдан марғилонга йўлкира',
    'тошкентдан олтиариққа йўлкира', 'тошкентдан риштонга йўлкира',
    'тунда тошкентга ким боради', 'учкўприкка қанча', 'фарғонага йўл ҳақи',
    'фарғонага неча пул', 'фарғонадан тошкентга йўлкира', 'эртага марғилонга ким боради',
    'эрталаб тошкентга ким боради', 'яйпанга қанча', 'қувага қанча',
    'ҳозир фарғонага ким боради', 'кетиш керек', 'кетиш керак', 'кетиш кере',
    'любой мошина', 'любой машина','odamim blr', 'odamim bor', 'odamim br', 'odamim b0r', 'odamimbor',
    'одамим блр', 'одамим бор', 'одамим бр', 'одамимбор',
    'мошина бир киши', 'машина бир киши', 'odamm bor', 'odam blr', 'odam bor', 'odam br', 'odam b0r', 'odambor',
    'одамм бор', 'одам блр', 'одам бор', 'одам бр', 'одам б0р', 'одамбoр',
    'айрапортидан марғилонга', 'айрапортидан маргилонга',
    'аэропортидан марғилонга', 'аэропортидан маргилонга',
    'аэропортдан марғилонга', 'аэропортдан маргилонга',
    'марғилонга кечаси', 'маргилонга кечаси',
    'марғилонга 1 одам', 'маргилонга 1 одам',
    'марғилонга 1одам', 'маргилонга 1одам',
]

# Boshqa iboralar
KEYWORDS_BOSHQA = [
    # Lotin
    "birinchi so'raganga",

    # Kirill
    'биринчи сўраганга',
]

KEYWORDS = list(dict.fromkeys(
    KEYWORDS_ODAM_BOR +
    KEYWORDS_MASHINA +
    KEYWORDS_POCHTA +
    KEYWORDS_KETISH +
    KEYWORDS_YONALISH +
    KEYWORDS_BOSHQA
))

WHITESPACE_RE = re.compile(r'\s+')
APOSTROPHES = str.maketrans({
    **{char: "'" for char in '‘’ʻʼ`ʹ'},
    # Python re.IGNORECASE tan oladigan maxsus lotin harflari.
    'İ': 'i', 'ı': 'i', 'ſ': 's',
})


def normalize_filter_text(text):
    return WHITESPACE_RE.sub(' ', text.translate(APOSTROPHES).lower()).strip()


def compile_keyword_pattern(keywords):
    """Bir xil boshlanuvchi iboralarni bitta regex shoxiga birlashtiradi.

    Faqat mos kelishi tekshiriladi, shuning uchun qisqa ibora topilsa uning
    uzunroq variantlarini yana tekshirishga ehtiyoj yo'q.
    """
    root = {}
    for keyword in keywords:
        node = root
        for char in normalize_filter_text(keyword):
            node = node.setdefault(char, {})
        node[None] = True

    def render(node):
        if None in node:
            return ''
        branches = [re.escape(char) + render(child) for char, child in node.items()]
        if len(branches) == 1:
            return branches[0]
        return '(?:' + '|'.join(branches) + ')'

    # Matn bir marta kichik harfga o'tadi; har shoxda IGNORECASE ishlamaydi.
    return re.compile(render(root))


KEYWORDS_RE = compile_keyword_pattern(KEYWORDS)


def matches_keywords(text):
    return bool(text and KEYWORDS_RE.search(normalize_filter_text(text)))

# =================== TELEFON REGEX ===================
PHONE_RE = re.compile(
    r'(?<![\d+])(?:\+?998[ \t().-]*)?'
    r'\(?[1-9]\d\)?[ \t.-]*\d{3}[ \t.-]*\d{2}[ \t.-]*\d{2}(?!\d)'
)
DIGITS_RE = re.compile(r'\D')


def normalize_phone(raw):
    digits = DIGITS_RE.sub('', raw)
    if digits.startswith('998') and len(digits) == 12:
        return '+' + digits
    if len(digits) == 9:
        return '+998' + digits
    return None


def normalize_profile_phone(raw):
    """Telegram profilida raqam xalqaro formatda keladi; boshqa davlat ham saqlanadi."""
    if not raw:
        return None
    phone = normalize_phone(raw)
    if phone:
        return phone
    digits = DIGITS_RE.sub('', raw)
    if 7 <= len(digits) <= 15 and digits[0] != '0':
        return '+' + digits
    return None


def get_username(user):
    """Foydalanuvchi username'ini qaytaradi.

    Telegram endi bitta akkauntda bir nechta username bo'lishiga ruxsat beradi.
    Bunday hollarda eski `.username` maydoni bo'sh (None) bo'lib qolishi mumkin,
    lekin haqiqiy username `.usernames` ro'yxatida turadi. Aynan shu sabab
    ba'zida username bor bo'lsa ham bot uni "Berkitilgan" deb ko'rsatgan.
    """
    uname = getattr(user, 'username', None)
    if uname:
        return uname
    usernames = getattr(user, 'usernames', None)
    if usernames:
        for u in usernames:
            if getattr(u, 'active', False) and getattr(u, 'username', None):
                return u.username
    return None


def build_message_link(chat_id, chat_username, msg_id):
    """Xabarga to'g'ridan-to'g'ri o'tadigan havolani tuzadi.

    - Ochiq (username'li) guruh/kanal bo'lsa -> https://t.me/username/msg_id
    - Yopiq (username'siz) super-guruh/kanal bo'lsa -> https://t.me/c/ID/msg_id
      (bu havola faqat shu guruh a'zosi bo'lgan akkauntlarda ochiladi)
    - Oddiy (eski turdagi) guruhlarda xabarga to'g'ridan-to'g'ri havola bo'lmaydi.
    """
    if chat_username:
        return f"https://t.me/{chat_username}/{msg_id}"
    chat_id_str = str(chat_id)
    if chat_id_str.startswith('-100'):
        internal_id = chat_id_str[4:]
        return f"https://t.me/c/{internal_id}/{msg_id}"
    return None


# =================== KESH VA METADATA ===================
CACHE_TTL = 1800
MAX_SENDER_CACHE = 8000
MAX_CHAT_CACHE = 4000
METADATA_TIMEOUT = 0.35  # Kam uchraydigan tarmoq so'rovi e'lonni ushlab qolmasin.
MAX_BODY_UNITS = 1800
GROUP_REFRESH_INTERVAL = 5 * 60
GROUP_REFRESH_TIMEOUT = 120
UPDATE_SYNC_INTERVAL = 60
MAX_RECENT_MESSAGES = 100_000


class TTLCache:
    """Chegaralangan LRU kesh: joy tugaganda faqat eng eski yozuv o'chadi."""

    def __init__(self, maxsize, ttl=CACHE_TTL):
        self.maxsize = maxsize
        self.ttl = ttl
        self.data = OrderedDict()

    def get(self, key):
        entry = self.data.get(key)
        if entry is None:
            return None
        expires, value = entry
        if expires <= time.monotonic():
            del self.data[key]
            return None
        self.data.move_to_end(key)
        return value

    def put(self, key, value):
        self.data[key] = (time.monotonic() + self.ttl, value)
        self.data.move_to_end(key)
        while len(self.data) > self.maxsize:
            self.data.popitem(last=False)


CHAT_CACHE = TTLCache(MAX_CHAT_CACHE)
SENDER_CACHE = TTLCache(MAX_SENDER_CACHE)
METADATA_REQUESTS = {}
TARGET_ENTITIES = {}
SKIPPED_CHATS = frozenset(SKIP_CHAT_IDS) | frozenset(TARGET_CHAT_IDS)
MONITORED_CHAT_IDS = set()
# E'lonni jonli oqim, tahrir va tarixdan bir vaqtda olish mumkin.
RECENT_MESSAGES = TTLCache(MAX_RECENT_MESSAGES)
SENT_TO = TTLCache(MAX_RECENT_MESSAGES)
IN_FLIGHT = set()
DIALOG_HEADS = {}
HISTORY_CURSORS = {}
STARTED_AT = None
FLOW_COUNTS = Counter()
LAST_ERRORS = deque(maxlen=2)
DELIVERY_READY = None


def chat_info_from_entity(chat):
    input_chat = None
    if isinstance(chat, (Channel, Chat)):
        with suppress(TypeError):
            input_chat = utils.get_input_peer(chat)
    return {
        'input_chat': input_chat,
        'title': getattr(chat, 'title', None) or 'Guruh',
        'username': get_username(chat),
    }


def sender_info_from_entity(sender, sender_id, cached=None):
    display_name = ' '.join(part for part in (
        getattr(sender, 'first_name', None), getattr(sender, 'last_name', None),
    ) if part).strip() or getattr(sender, 'title', None) or 'Фойдаланувчи'
    info = {
        'id': sender_id,
        'is_user': sender_id > 0 and not isinstance(sender, (Channel, Chat)),
        'username': get_username(sender),
        'phone': getattr(sender, 'phone', None),
        'display_name': display_name,
        'input_user': InputUser(sender_id, sender.access_hash)
        if isinstance(sender, User) and sender.access_hash and not sender.min else None,
    }
    if cached:
        # Qisqa entity to'liq keshdagi mavjud aloqa ma'lumotini yo'qotmasin.
        if not normalize_profile_phone(info['phone']):
            info['phone'] = cached.get('phone')
        if getattr(sender, 'min', False) and not info['username']:
            info['username'] = cached.get('username')
        if display_name == 'Фойдаланувчи':
            info['display_name'] = cached.get('display_name') or display_name
        if info['input_user'] is None:
            info['input_user'] = cached.get('input_user')
    return info


async def resolve_metadata(event, kind, key):
    """Bir odam/guruh uchun parallel kelgan xabarlar bitta so'rovni kutadi."""
    request_key = (kind, key)
    task = METADATA_REQUESTS.get(request_key)
    if task is None:
        async def fetch():
            try:
                getter = event.get_chat if kind == 'chat' else event.get_sender
                return await asyncio.wait_for(getter(), timeout=METADATA_TIMEOUT)
            except Exception as exc:
                logger.debug('Metadata olinmadi: %s %s: %s', kind, key, exc)
                return None
            finally:
                METADATA_REQUESTS.pop(request_key, None)

        task = asyncio.create_task(fetch())
        METADATA_REQUESTS[request_key] = task
    return await asyncio.shield(task)


async def get_chat_info(event):
    chat = getattr(event, 'chat', None)
    cached = CHAT_CACHE.get(event.chat_id)
    if chat is not None and not getattr(chat, 'min', False):
        info = chat_info_from_entity(chat)
        CHAT_CACHE.put(event.chat_id, info)
        return info
    if cached:
        return cached
    resolved = await resolve_metadata(event, 'chat', event.chat_id)
    if resolved is not None:
        info = chat_info_from_entity(resolved)
        CHAT_CACHE.put(event.chat_id, info)
        return info
    return chat_info_from_entity(chat)


async def get_sender_info(event):
    sender = getattr(event, 'sender', None)
    sender_id = getattr(event, 'sender_id', None)
    if sender_id is None:
        author = getattr(event, 'from_id', None)
        if isinstance(author, PeerUser):
            sender_id = author.user_id
        elif isinstance(sender, User):
            sender_id = sender.id
        else:
            return None
    cached = SENDER_CACHE.get(sender_id)
    if sender is not None and not getattr(sender, 'min', False):
        info = sender_info_from_entity(sender, sender_id, cached)
        SENDER_CACHE.put(sender_id, info)
        return info
    if cached:
        if sender is not None:
            info = sender_info_from_entity(sender, sender_id, cached)
            SENDER_CACHE.put(sender_id, info)
            return info
        return cached
    resolved = await resolve_metadata(event, 'sender', sender_id)
    if resolved is not None:
        info = sender_info_from_entity(resolved, sender_id)
        SENDER_CACHE.put(sender_id, info)
        return info
    if sender is not None:
        return sender_info_from_entity(sender, sender_id)
    # Username/telefon olinmasa ham, shaxsiy profil havolasi saqlanadi.
    return {
        'id': sender_id, 'is_user': sender_id > 0,
        'username': None, 'phone': None,
    }


def shorten(text, max_units):
    """Emoji va boshqa UTF-16 juftliklarini buzmasdan qisqartiradi."""
    encoded = text.encode('utf-16-le')
    if len(encoded) <= max_units * 2:
        return text
    return encoded[:(max_units - 1) * 2].decode('utf-16-le', errors='ignore').rstrip() + '…'


# Yo'nalish faqat matndan, tarmoq so'rovisiz aniqlanadi.
ROUTE_PLACES = {
    'Toshkent': ('toshkent', 'tashkent', 'toshken', 'toshket', 'tosh', 'tow', 'тошкент', 'ташкент', 'тошкен', 'тошкет', 'тўшкент', 'тош'),
    'Yunusobod': ('yunusobod', 'yunsobod', 'yunusobot', 'yunsobot', 'yunusabad',
                  'юнусобод', 'юнсобод', 'юнусобот', 'юнсобот', 'юнусабад'),
    'Quva': ('quva', 'қува'),
    'Oltiariq': ('oltiariq', 'олтиариқ'),
    'Bo‘ka': ("bo'ka", 'buka', 'бўка', 'бука'),
    'Rishton': ('rishton', 'rishoton', 'риштон', 'риштан'),
    'Qo‘qon': ("qo'qon", 'qoqon', 'qoqan', 'қўқон', 'қоқон', 'коканд'),
    'Farg‘ona': ("farg'ona", 'fargona', 'фарғона', 'фаргона', 'фергана'),
    'Bog‘dod': ("bog'dod", "bag'dod", 'bogdod', 'bagdod', 'боғдод', 'бағдод', 'багдод'),
    'Buvayda': ('buvayda', 'бувайда'),
    'Uchko‘prik': ("uchko'prik", 'uchkoprik', 'учкўприк', 'учкуприк'),
    'Andijon': ('andijon', 'андижон', 'андижан'),
    'Namangan': ('namangan', 'наманган'),
    'Marg‘ilon': ("marg'ilon", 'margilon', 'марғилон', 'маргилон'),
    'Chirchiq': ('chirchiq', 'чирчиқ', 'чирчик'),
    'Gazalkent': ("g'azalkent", 'gazalkent', 'ғазалкент', 'газалкент'),
    'Qibray': ('qibray', 'қибрай', 'кибрай'),
    'Yangiyo‘l': ("yangiyo'l", 'yangiyol', 'yangiyul', 'янгийўл', 'янгиюл'),
    'Zangiota': ('zangiota', 'зангиота'),
    'Amirsoy': ('amirsoy', 'амирсой'),
    'Yangiqo‘rg‘on': ("yangiqo'rg'on", 'yangiqorgon', 'янгиқўрғон', 'янгикургон'),
    'Samarqand': ('samarqand', 'samarkand', 'самарқанд', 'самарканд'),
    'Buxoro': ('buxoro', 'бухоро', 'бухара'),
    'Jizzax': ('jizzax', 'жиззах'),
    'Guliston': ('guliston', 'гулистон'),
    'Qarshi': ('qarshi', 'қарши', 'карши'),
    'Termiz': ('termiz', 'термиз'),
    'Navoiy': ('navoiy', 'навоий'),
    'Nukus': ('nukus', 'нукус'),
    'Urganch': ('urganch', 'урганч'),
    'Xiva': ('xiva', 'хива'),
}
ROUTE_ALIASES = {alias: name for name, aliases in ROUTE_PLACES.items() for alias in aliases}
ROUTE_PLACE_RE = re.compile(
    r'(?<!\w)(?P<place>' + '|'.join(re.escape(alias) for alias in sorted(ROUTE_ALIASES, key=len, reverse=True))
    + r')(?:\s*(?P<suffix>dan|ga|ka|qa|дан|тан|га|ка|қа))?(?!\w)'
)
ROUTE_SEPARATOR_RE = re.compile(r'[\s→➡➜➔↔\-–—>»/,|:]*')


def extract_route(text):
    normalized = normalize_filter_text(text)
    matches = list(ROUTE_PLACE_RE.finditer(normalized))
    source = destination = None
    for match in matches:
        name = ROUTE_ALIASES[match['place']]
        if match['suffix'] in ('dan', 'дан', 'тан') and source is None:
            source = name
        elif match['suffix'] in ('ga', 'ka', 'qa', 'га', 'ка', 'қа') and destination is None:
            destination = name
    if source and destination and source != destination:
        return f'{source} → {destination}'
    for first, second in zip(matches, matches[1:]):
        # Ketma-ket yozilgan ikki manzil: Toshkent → Rishton / Toshkent Rishton.
        if first['suffix'] or second['suffix']:
            continue
        start, end = ROUTE_ALIASES[first['place']], ROUTE_ALIASES[second['place']]
        if start != end and ROUTE_SEPARATOR_RE.fullmatch(normalized[first.end():second.start()]):
            return f'{start} → {end}'
    if destination and not source:
        return f'→ {destination}'
    if source and not destination:
        return f'{source} → …'
    return None


# =================== E'LON MAZMUNI ===================
# Ikkala yozuvga bir xil qoidalar qo'llanadi. Asl matn e'londa saqlanadi.
INTENT_TRANSLATION = str.maketrans({
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'j', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'x', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'э': 'e',
    'ю': 'yu', 'я': 'ya', 'ў': 'o', 'қ': 'q', 'ғ': 'g', 'ҳ': 'h',
    'ъ': None, 'ь': None, 'ı': 'i', 'ſ': 's',
    **dict.fromkeys("'‘’ʻʼ´ʹ`\u0301\u0307\u200b\u200d\ufe0f\u20e3"),
})


SEPARATORS_RE = re.compile(r"[^a-z0-9?]+")
PUNCTUATION_RE = re.compile(r"[^a-z0-9 ]")


def intent_text(text):
    """Xabar va kalit iboralarni bir xil yozuvga keltiradi."""
    lowered = text.lower()
    if lowered.isascii():
        lowered = lowered.replace("'", "").replace("\x60", "")
    else:
        lowered = lowered.translate(INTENT_TRANSLATION)
    if PUNCTUATION_RE.search(lowered):
        return SEPARATORS_RE.sub(" ", lowered.replace("?", " ? ")).strip()
    return ' '.join(lowered.split()) if '  ' in lowered else lowered.strip()


# Bu fe'llar faqat manzil yoki yo'lovchi bilan birga so'rovni bildiradi.
TRAVEL_WORDS = {'ketadi', 'ketvotti', 'ketvotdi', 'ketishadi', 'ketyapt'}
REQUEST_KEYWORDS_RE = re.compile(' ' + compile_keyword_pattern(
    word for word in map(intent_text, KEYWORDS) if word and word not in TRAVEL_WORDS
).pattern)
INTENT_PLACE_RE = re.compile(
    r" (?:(?:" + "|".join(re.escape(intent_text(place)) for place in ROUTE_ALIASES)
    + r")(?: *[gkq]a| *[dt]an)?|(?:(?:shu|osha|bu|u) (?:y?er|yr|joy|tomon|yoq|manzil)|sh[eu]t)(?:[gkq]a|dan|da))\b"
)
COUNT = r"(?:[1-9]|bir|bi[rt]?ta|ikki|uch|tort|besh|olti|y?etti|sakkiz|toqqiz) *(?:(?:ta|nafar) *)?"
PERSON = r"(?:odam|kishi|kiwi|y[ou]lovchi|passajir|mijoz|ayol(?: *kishi)?|erkak|qiz(?: bola)?|bola)"
CAR = r"(?:m[ao]sh[iy]?na|taxi|taksi)"
NEED = r"(?:kerak?|ker[ei]k?|kerk|kk|zarur)"
GROUP = rf"{COUNT}(?:ki(?:shi|chi|wi|s)(?:man|miz)|odammiz|y[ou]lovchimiz|miz)"
TAKING = r"(?:ol(?:vol)?a(?:man|mn|miza?|mz)|olinadi|olyapman|olayapman)"


def request_actions(keywords, subject):
    """Ro'yxatdagi bir xil turdagi iboralardan so'rov shakllarini ajratadi."""
    pattern = re.compile(rf"(?:{subject}) (.+)")
    actions = set()
    for keyword in keywords:
        match = pattern.fullmatch(intent_text(keyword))
        if match:
            actions.add(match[1])
    return compile_keyword_pattern(sorted(actions)).pattern if actions else r"(?!)"


# Masalan, "1 kishi chiqmoqchi"dan "5 nafar yo'lovchi chiqmoqchi"ni,
# "pochta olib kelasizmi"dan "posilka olib kelasizmi"ni ham taniymiz.
RIDER_ACTION = request_actions(KEYWORDS_ODAM_BOR, COUNT + PERSON)
CAR_ACTION = request_actions(KEYWORDS_MASHINA, CAR)
PARCEL = r"(?:pochta|poshta|posilka|yuk|dori|hujjat|paket|qogoz)"
PARCEL_ACTION = request_actions(KEYWORDS_POCHTA, PARCEL)

# Haydovchi "2 ta odam kam" deb yozishi mumkin. "Kamlar", "kamga" va
# "kimga odam kam" esa bo'sh o'rin izlayotgan yo'lovchiga xos.
DRIVER_OFFER_RE = re.compile(
    r" (?:"
    rf"(?<!kimga )(?<!kimda ){COUNT}(?:(?:{PERSON}|odam[mi]|odan) *)?"
    rf"(?:ka+m(?:man|miz|iz)?(?! (?:bolsa|bosa|mi|joyga|{CAR} ))|ka|(?<=ta )km|yet(?:ish)?m(?:ayapti|ayabdi|aydi|edi)"
    rf"|{NEED}|oli(?:sh|w)im kerak)"
    rf"|(?=ol)(?<!taksi )(?<!taxi )(?<!mashina )(?<!moshina ){TAKING}"
    r"|qatnay(?:man|miz)"
    rf"|(?:odam|kishi|y[ou]lovchi|passajir|mijoz)(?:lar)? (?:{NEED}|qidir(?:aman|yapman|yapmiz)|bol?sa)"
    r"|(?:odam|yuk|pochta) (?:bor )?bol?sa (?:tel|menga|tashab|yoz\w*)"
    r"|(?<!olib )(?<!ob )(?:ket|bor)adiganlar (?:tel(?:efon)?|yozing\w*|chiqing\w*)"
    r"|(?<!digan )(?:odam|y[ou]lovchi|passajir|mijoz) bormi"
    r"|pochta bormi(?: \?)? [a-z]+ga (?:ketaman|ketamiz)"
    rf"|kimga (?:{CAR}|moshin|joy|kobalt|cobalt|shofyor|shopir) {NEED}"
    rf"|kimga {NEED} (?:{CAR}|joy)"
    rf"|(?:{CAR}|moshin|joy|shofyor) *{NEED}(?:mi|lar| (?:b[ou]l?sa|bolganlar|kimga))"
    r"|(?:olib|ob) *(?:ket|bor|kel)(?:aman|amiz|voman|vomiz)"
    r"|(?:ketaman|ketamiz|boraman|boramiz) kim ketadi"
    r"|(?:haydovchi|shofyor|shopyor|shopir|shafyor)man"
    r"|yuraman|yuramiz|xizmatdamiz|xizmatdaman|bittasi kam|ker(?:ak|e)(?:mas| emas)"
    r")\b"
)

# "Mashinada ayol bor" va "joy bor" kabi gaplar aniq so'rov ichida
# kelganda ("kimda joy bor", "ayol bor mashina kerak") ham tekshiriladi.
OFFER_CONTEXT_RE = re.compile(
    r" (?:"
    r"(?:joy|orin|orn)(?:lar)?(?:im|imiz)? (?:bor|qoldi|bosh|mavjud|qopti)"
    r"|qolgani bosh"
    rf"|{CAR} (?:bor|xizmat(?:i|lari)?)"
    rf"|(?:{CAR}|salon)(?:m|im|si)?da (?:{COUNT})?{PERSON}(?:lar)? bor"
    r"|(?:orqa(?: salon)?|oldi|bagaj) bosh(?! bolsin)"
    r"|bosh (?:joy|orin)(?:lar)?(?:im|imiz)?(?=$| (?:bor|qoldi))"
    rf"|{COUNT}(?:bosh )?(?:joy|orin)(?:lar)?(?= (?:tel|aloqa|yoz|[0-9]{{2}}))"
    r"|uydan uyga|eshikdan eshikkacha|(?<!olib )(?<!ob )ketadiganlar yozsin"
    r")\b(?! (?:mi|bolsa|bosa|\?))"
)

DIRECT_REQUEST_RE = re.compile(
    r" (?:"
    rf"(?:{CAR}|moshin|haydovchi|shopir|shofyor|joy(?:iz|ingiz)?|orin) *"
    rf"(?:{NEED}|bor?mi|bor(?= mi\b| \?)|topiladimi|qidira(?:man|miz))"
    r"|(?:olib|ob) *(?:ket|bor)(?:(?:a *ol|ol|ov|ib qoy)?[aei]dig[ao]n(?:lar|la)?"
    r"|(?:a *ol|ol|ib qoya ol)?asiz(?:lar)?mi|ing(?:lar)?|ilar?|ib qoying)"
    rf"|(?:kimda|kimni(?:ng)? {CAR}sida|qaysi akada|qay biringizda) "
    rf"(?:{COUNT})?(?:kishiga |bosh |oldi )?(?:joy|orin|mashina) (?:bor|bosh|qoldi)"
    r"|(?:joyi|joy|orin) (?:borlar?|bor (?:aka(?:lar)? )?bormi|bol?sa (?:olasizmi|yoz\w*))"
    rf"|(?:{CAR}|salon)(?:ngiz|si)?da (?:{COUNT})?(?:ayol(?: kishi)?|qiz(?: bola)?) bor?mi"
    r"|(?:ket|bor)moqchi(?:man|miz)"
    r"|(?:tushirib|olib) (?:qoy|ket|bor)adigan odam bormi"
    r")\b"
)

CUSTOMER_RE = re.compile(
    r" (?:"
    rf"(?:{PERSON}|opa|ona bola)(?:lar|im)? bor"
    rf"|{GROUP}|y[ou]lovchim bor"
    rf"|{COUNT}{PERSON}(?:ga joy|lik joy| {RIDER_ACTION})"
    rf"|{CAR}(?:ni)? (?:{CAR_ACTION}|topish kerak|qidiryapmiz|chaqirmoqchimiz)"
    rf"|{PARCEL}(?:lar)?(?:im)?(?:ni)? "
    rf"(?:{PARCEL_ACTION}|bor|ketadi|(?:yubor|jonat)(?:aman|amiz|moqchi(?:man|miz)|ish(?:im|imiz)? {NEED}))"
    rf"|(?:ket|bor|yolga chiq)ish(?:im|imiz|i)? {NEED}"
    r"|(?:bir|bitta) ozim ket(?:aman|moqchiman)"
    rf"|(?:kim(?:lar)?|qaysi (?:aka(?:lar)?|{CAR})) (?:meni |sh[eu]tdan |qachon |hozir |bugun )?(?:(?:olib|ob) *)?"
    r"(?:(?:ket|bor|yur|ol|chiq|jona)(?:adi|oladi|a oladi|yapti|yabdi|ayapti|ydi|votti)|yolga chiq\w+)"
    r"|(?:ket|bor|yur)(?:[aei]dig[ao]n|votgan)(?:lar|la)? (?:bor?mi|bol?sa)"
    rf"|{COUNT}(?:{PERSON} )?kam(?:lar(?:ga)?|la|ga| bol?sa)"
    rf"|kim[gd]a (?:{COUNT}(?:{PERSON} )?|{PERSON} )kam"
    r")\b"
)

FARE_RE = re.compile(r" (?:qancha(?:dan|ga|kan|ekan)?|nech(?:a|i|chi)(?:dan|ga)?|nech *pul(?:ga)?)\b")
FARE_SUBJECT_RE = re.compile(r" (?:yol *(?:kira(?:si)?|haqi|puli)|taksi|taxi|yolovchi)\b")
RIDER_RE = re.compile(
    rf" (?:{COUNT}(?:{PERSON}(?:man|miz)?|miz)|(?:sumka|chamadon|bagaj) bor|pochta {COUNT})\b"
)
TRAVEL_RE = re.compile(r" (?:ketvotti|ketvotdi|ketishadi|ketyapt\w*|(?:ket|bor)(?:aman|amiz|adi|moqchi))\b")

# Guruh botlarining xizmat xabarlari va reklama chaqiriqlari.
COMMUNITY = r"(?:guru[hx]|grupp?a?|kanal|chat|bot)(?:i?miz|i|lar)?"
ADD_MEMBER = r"[qk][ou](?:sh|w)(?:i(?:n|l|sh)\w*|ib (?:keyin |song )?(?:yoz|yubor|taklif)\w*|gan(?:lar|ingiz|siz)\w*|dingiz|ma\w*|sangiz\w*)?"
PROMOTION_RE = re.compile(
    r" (?:"
    rf"{COMMUNITY}(?:ga|da|dan|ni)? (?:(?!(?:{CAR}ga|yozdim|yozganman) )[a-z0-9]+ ){{0,7}}"
    rf"(?:{ADD_MEMBER}|taklif (?:qil|et)\w*|kiriting|kiring|oting|otish uchun|marhamat|start bos\w*|kuzatib boring\w*)"
    r"|bot(?:imiz)?ni ishga tushir\w*|xabaringiz ochirildi|yozish uchun ruxsat yoq"
    r"|(?:odam|kishi|azo|dost)\w* [qk][ou]sh(?:dingiz|ganingiz|ishingiz|magun\w*)"
    rf"|(?:yozish|xabar yuborish) uchun (?:[a-z0-9]+ ){{0,8}}(?:{ADD_MEMBER}|taklif qil\w*)"
    r"|(?:qoshdingiz|qoshganingiz|qoshildi) [0-9]+ [0-9]+"
    r"|(?:obuna|azo) (?:bol|bol?(?:ing\w*|ish\w*|mag\w*))|dostlaringizni taklif qil\w*"
    r"|(?:havola|link)\w* (?:orqali royxat\w*|bos\w*)|ilova\w* (?:yuklab ol\w*|ornating\w*)"
    r"|bepul reklama|reklama$|reklama (?:uchun|boyicha|ber\w*|joyla\w*|narx\w*|xizmat\w*|qilish|va hamkorlik)"
    r"|(?:bizga|(?:bot|ilova) orqali) buyurtma (?:bering\w*|qiling\w*)|promo *kod\w*|(?:aksiya|buyurtmaga) (?:[a-z0-9]+ ){0,4}chegirma"
    r"|(?:kuniga|oyiga) (?:[a-z0-9]+ ){0,5}daromad|pul ishla(?:ng\w*|shni|sh uchun)"
    r"|onlayn pul ishlash|oson pul top\w*|pul tikib yut\w*"
    r"|ishga (?:taklif|qabul) (?:qil\w*|et\w*)|sovrinli tanlov\w*|sovrin yutib ol\w*"
    r"|podpishi\w* (?:na |na nash )?kanal|podpisatsya na kanal|dobav\w* \d+ chelovek"
    r")\b"
)

# "Guruhga" va "kanaldan" kabi so'zlar manzil sifatida hisoblanmaydi.
DIRECTION_RE = re.compile(
    rf" (?!(?:{COMMUNITY}|ish|havola|link|telegram)(?:ga|dan)\b)[a-z]{{4,}}(?:[gkq]a|dan)\b"
)


# Raqamning o'zi yetarli emas. Uni mashina modeli, qatnov yoki tarif
# bilan birga tekshiramiz. Mijoz aytgan narxni taklifdan ajratamiz.
AD_DETAIL_RE = re.compile(
    r" (?:cobalt|kobalt|ne[xk]si?ya|nexia|gentra|jentra|lacetti|lasetti|qatnov|\d+ *mingdan)\b"
)
PASSENGER_TERMS_RE = re.compile(
    rf" (?:{GROUP}|{NEED}|bolsa yaxshi|(?:pochta|yuk|posilka) bor|(?:ber|tol[ae]y?|tol)"
    r"(?:aman|amiz|man|miz)|kim (?:ol|ket|bor)\w*)\b"
)


# Ko'p xabarlarda taklif yoki reklama belgisi uchramaydi. Ularda pastdagi
# uchta batafsil tekshiruvni o'tkazib yuborish uchun so'z boshlarini izlaymiz.
OFFER_OR_PROMO_RE = re.compile(" " + compile_keyword_pattern("""
    orin orn oldi orqa bagaj mosh mash taksi taxi salon bosh uydan eshikdan qolgani yozsin
    cob kob nex nek gent jent lacet laset qatnov
    guruh gurux grup chat bot kanal qosh kosh kush qush uchun obuna azo dostlar havola link ilova
    reklama promo aksiya buyurtma kuniga oyiga pul ishga sovrin podpi dobav xabaringiz
""".split()).pattern)


# Bir xil matn qayta kelsa, faqat saralash natijasi qayta ishlatiladi.
@lru_cache(maxsize=512)
def is_customer_request(text):
    """Haydovchi taklifidan yo'lovchi yoki yuk egasining so'rovini ajratadi."""
    if not text:
        return False
    # Birinchi so'z ham boshqa so'zlar kabi bo'sh joydan keyin boshlanadi.
    message = ' ' + intent_text(text)
    if DRIVER_OFFER_RE.search(message):
        return False
    check_offer = 'joy' in message or 'mingdan' in message or OFFER_OR_PROMO_RE.search(message)
    if check_offer:
        if PROMOTION_RE.search(message):
            return False
        if DIRECT_REQUEST_RE.search(message):
            return True
        if OFFER_CONTEXT_RE.search(message):
            return False
        if AD_DETAIL_RE.search(message) and PHONE_RE.search(text):
            return bool(PASSENGER_TERMS_RE.search(message))
    if REQUEST_KEYWORDS_RE.search(message):
        return True
    if CUSTOMER_RE.search(message) or (not check_offer and DIRECT_REQUEST_RE.search(message)):
        return True

    # Yangi manzillarni ham yo'lovchi soni va yo'nalish qo'shimchasidan aniqlaymiz.
    if RIDER_RE.search(message):
        return bool(
            TRAVEL_RE.search(message) or INTENT_PLACE_RE.search(message)
            or (DIRECTION_RE.search(message) and not message.endswith((' keldi', ' ketdi', ' bordi')))
        )
    if FARE_RE.search(message):
        return bool(FARE_SUBJECT_RE.search(message) or INTENT_PLACE_RE.search(message))
    return bool(TRAVEL_RE.search(message) and INTENT_PLACE_RE.search(message))


def format_announcement(text, chat_id, msg_id, chat_info, sender_info, post_author=None, *, link_mode='mention'):
    profile_phone = normalize_profile_phone(sender_info.get('phone')) if sender_info else None
    phone = profile_phone
    if not phone:
        for match in PHONE_RE.finditer(text):
            phone = normalize_phone(match.group())
            if phone:
                break
    profile_url = None
    is_user = sender_info and sender_info.get('is_user')
    user_id = sender_info.get('id') if is_user else None
    if user_id is not None and user_id <= 0:
        user_id = None
    username = sender_info.get('username') if is_user else None
    if sender_info:
        owner_display = escape(shorten(sender_info.get('display_name') or 'Фойдаланувчи', 100))
    else:
        owner_display = escape(shorten(post_author, 64)) if post_author else 'Аноним (гуруҳ номидан)'

    if username:
        profile_url = f'https://t.me/{username}'
    elif user_id and link_mode == 'mention':
        profile_url = f'tg://user?id={user_id}'
    elif is_user and profile_phone and link_mode != 'plain':
        profile_url = f'https://t.me/{profile_phone}'
    elif user_id and link_mode == 'chat':
        # Ayrim Telegram ilovalari ID orqali faqat tanish chatni ocha oladi.
        profile_url = f'tg://openmessage?user_id={user_id}'

    if profile_url:
        owner_display = f'<a href="{escape(profile_url, quote=True)}">{owner_display}</a>'
    lines = [
        '✅ <b>Янги заказ</b>',
        '',
        f'👤 <b>Мижоз:</b> {owner_display}',
    ]
    if user_id:
        lines.append(f'🆔 <b>Мижоз ID:</b> <code>{user_id}</code>')
    lines.extend([
        '',
        '📞 <b>Телефон:</b> ' + (escape(phone) if phone else 'Беркитилган'),
        '',
        '📝 <b>Матн:</b>',
        '',
        '<b>' + escape(shorten(text, MAX_BODY_UNITS)) + '</b>',
    ])
    if profile_url:
        lines.extend(['', f'👤 <a href="{escape(profile_url, quote=True)}">Мижоз личкаси</a>'])
    if not phone and (not profile_url or profile_url.startswith('tg://openmessage')):
        original_url = build_message_link(chat_id, chat_info.get('username'), msg_id)
        if original_url:
            lines.extend(['', f'📨 <a href="{escape(original_url, quote=True)}">Асл хабарга ўтиш</a>'])
    return '\n'.join(lines)


# =================== HANDLER ===================
def input_user_from_peer(peer, sender_id):
    if isinstance(peer, InputPeerSelf):
        return utils.get_input_user(peer)
    if isinstance(peer, InputPeerUserFromMessage) and peer.user_id == sender_id:
        return utils.get_input_user(peer)
    if isinstance(peer, InputPeerUser) and peer.user_id == sender_id and peer.access_hash:
        return utils.get_input_user(peer)
    return None


PROFILE_LOOKUP_ERRORS = (OSError, ValueError, TypeError, RuntimeError, KeyError, asyncio.TimeoutError, errors.RPCError)


async def source_profile(event, sender_id):
    input_chat = getattr(event, 'input_chat', None)
    if input_chat is None:
        chat = CHAT_CACHE.get(event.chat_id)
        input_chat = chat.get('input_chat') if chat else None
    if input_chat is None:
        chat_id, peer_type = utils.resolve_id(event.chat_id)
        if peer_type is PeerChat:
            input_chat = InputPeerChat(chat_id)
    if input_chat is None and hasattr(event, 'get_input_chat'):
        try:
            input_chat = await asyncio.wait_for(event.get_input_chat(), timeout=METADATA_TIMEOUT)
        except PROFILE_LOOKUP_ERRORS as exc:
            logger.debug('Manba chat olinmadi: %s: %s', event.chat_id, exc)
    if input_chat is not None:
        return InputUserFromMessage(input_chat, event.id, sender_id)
    return None


async def session_profile(sender_id):
    try:
        peer = await asyncio.wait_for(client.get_input_entity(PeerUser(sender_id)), timeout=METADATA_TIMEOUT)
        return input_user_from_peer(peer, sender_id)
    except PROFILE_LOOKUP_ERRORS as exc:
        logger.debug('Mijoz profili olinmadi: %s: %s', sender_id, exc)
        return None


async def get_profile_input(event, sender_info):
    """Avval xabarning o'zidagi profil yoki manba guruhdan foydalanamiz."""
    sender_id = sender_info['id']
    input_user = sender_info.get('input_user') or input_user_from_peer(
        getattr(event, 'input_sender', None), sender_id,
    )
    if input_user is not None:
        return input_user
    source = await source_profile(event, sender_id)
    if source is not None:
        return source
    if not hasattr(event, 'get_input_sender'):
        return await session_profile(sender_id)

    async def event_profile():
        try:
            peer = await asyncio.wait_for(event.get_input_sender(), timeout=METADATA_TIMEOUT)
            return input_user_from_peer(peer, sender_id)
        except PROFILE_LOOKUP_ERRORS as exc:
            logger.debug('Xabar muallifi olinmadi: %s: %s', sender_id, exc)
            return None

    # Ikkala yo'l ham faqat manba chat va muallif ma'lumoti yetishmaganda kerak.
    lookups = [asyncio.create_task(event_profile()), asyncio.create_task(session_profile(sender_id))]
    try:
        for result in asyncio.as_completed(lookups):
            user = await result
            if user is not None:
                return user
        return None
    finally:
        for task in lookups:
            if not task.done():
                task.cancel()
        await asyncio.gather(*lookups, return_exceptions=True)


def prepare_profile_mention(message_text, sender_id, input_user):
    """Ism va lichka havolasini bir xil Telegram profiliga bog'laydi."""
    plain, entities = telegram_html.parse(message_text)
    profile_url = f'tg://user?id={sender_id}'
    for index, entity in enumerate(entities):
        if isinstance(entity, MessageEntityTextUrl) and entity.url == profile_url:
            entities[index] = InputMessageEntityMentionName(entity.offset, entity.length, input_user)
    return plain, {'parse_mode': None, 'formatting_entities': entities}


async def profile_retries(event, sender, first, render):
    """Faqat Telegram rad etgan manzilga boshqa profil usulini sinaymiz."""
    sender_id = sender['id']
    if first is None:
        yield render(sender, 'plain'), {'parse_mode': 'html'}
        return
    if isinstance(first, InputUserFromMessage):
        source = first
        alternate = await session_profile(sender_id)
    else:
        source = await source_profile(event, sender_id)
        alternate = source
    if alternate is not None and alternate != first:
        yield prepare_profile_mention(render(sender), sender_id, alternate)

    # Min profilni manba xabari orqali yangilab, qaytgan ID ni tekshiramiz.
    if source is not None:
        try:
            user = await asyncio.wait_for(client.get_entity(source), timeout=METADATA_TIMEOUT)
        except PROFILE_LOOKUP_ERRORS as exc:
            logger.debug('Manba profili yangilanmadi: %s: %s', sender_id, exc)
        else:
            if isinstance(user, User) and user.id == sender_id and not user.deleted:
                sender = sender_info_from_entity(user, sender_id, sender)
                SENDER_CACHE.put(sender_id, sender)
                if sender['username']:
                    yield render(sender), {'parse_mode': 'html'}
                    return
                refreshed = sender['input_user']
                if refreshed is not None and refreshed not in (first, alternate):
                    yield prepare_profile_mention(render(sender), sender_id, refreshed)

    yield render(sender, 'chat'), {'parse_mode': 'html'}
    yield render(sender, 'plain'), {'parse_mode': 'html'}


PROFILE_LINK_ERRORS = (
    errors.EntityMentionUserInvalidError, errors.UserIdInvalidError, errors.UserInvalidError,
    errors.MsgIdInvalidError, errors.EntityBoundsInvalidError, errors.EntitiesTooLongError,
    errors.UrlInvalidError,
)
PROFILE_EDIT_ERRORS = PROFILE_LINK_ERRORS + (errors.MessageNotModifiedError,)


def missing_profile_mention(sent, formatting):
    """Telegram qaytargan xabarning aynan «Мижоз личкаси» qatorini tekshiradi."""
    if not isinstance(getattr(sent, 'id', None), int):
        return None
    entities = formatting.get('formatting_entities', ())
    expected = next((e for e in reversed(entities) if isinstance(e, InputMessageEntityMentionName)), None)
    if expected is None or not hasattr(expected.user_id, 'user_id'):
        return None
    for item in sent.entities or ():
        if (isinstance(item, MessageEntityMentionName) and item.user_id == expected.user_id.user_id
                and item.offset == expected.offset and item.length == expected.length):
            return None
    return expected


async def restore_profile_mention(entity, sent, text, formatting, missing, fallback):
    """Qabul qilingan e'lonni takror jo'natmay, faqat o'zini tahrirlaydi."""
    # Ismdagi belgi saqlangan bo'lsa, foydalanuvchi endi qabul qiluvchi
    # guruhning o'z xabarida ham mavjud. Shu manbani ishlatish mumkin.
    user_id = missing.user_id.user_id
    user = missing.user_id
    if any(isinstance(item, MessageEntityMentionName) and item.user_id == user_id
           for item in sent.entities or ()):
        user = InputUserFromMessage(entity, sent.id, user_id)

    # Ism va pastki havoladan faqat pastki havolani belgilab ko'ramiz.
    entities = [item for item in formatting['formatting_entities']
                if not isinstance(item, InputMessageEntityMentionName)]
    entities.append(InputMessageEntityMentionName(missing.offset, missing.length, user))
    formatting = {'parse_mode': None, 'formatting_entities': entities}
    while True:
        try:
            edited = await client.edit_message(entity, sent.id, text, **formatting, link_preview=False)
        except PROFILE_EDIT_ERRORS as exc:
            logger.debug('Profil tahriri rad etildi: %s', type(exc).__name__)
        else:
            if missing_profile_mention(edited, formatting) is None:
                return
        option = await anext(fallback, None)
        if option is None:
            return
        text, formatting = option


async def send_announcement(entity, message_text, formatting, fallback):
    # Faqat Telegram rad etgan so'rovni qayta yuboramiz.
    waited = False
    while True:
        try:
            sent = await client.send_message(entity, message_text, **formatting, link_preview=False)
            break
        except (errors.FloodWaitError, errors.FloodPremiumWaitError, errors.SlowModeWaitError) as exc:
            # Telethon qisqa kutishlarni o'zi bajaradi. Uzoq kutishdan keyin bir marta urinib ko'ramiz.
            if waited:
                raise
            waited = True
            logger.debug('Yuborish kechiktirildi: %s, kutish=%s s', type(exc).__name__, exc.seconds)
            await asyncio.sleep(exc.seconds)
        except PROFILE_LINK_ERRORS as exc:
            if fallback is None:
                raise
            logger.debug('Profil havolasi rad etildi: %s', type(exc).__name__)
            alternative = await anext(fallback, None)
            if alternative is None:
                raise
            message_text, formatting = alternative

    # Yuborish muvaffaqiyatli bo'ldi. Havolani tuzatishdagi xato e'lonni
    # qaytadan yuborishga olib kelmasligi kerak.
    if fallback is not None:
        try:
            missing = missing_profile_mention(sent, formatting)
            if missing is not None:
                await restore_profile_mention(entity, sent, message_text, formatting, missing, fallback)
        except Exception:
            logger.debug('Mijoz havolasini yangilab bo‘lmadi', exc_info=True)


async def observe_update(update):
    FLOW_COUNTS['updates'] += 1


async def handler(event):
    FLOW_COUNTS['messages'] += 1
    if not (event.is_group or event.is_channel):
        return
    FLOW_COUNTS['group_messages'] += 1
    if event.chat_id in SKIPPED_CHATS:
        FLOW_COUNTS['skipped'] += 1
        return
    key = (event.chat_id, event.id)
    if key in IN_FLIGHT or RECENT_MESSAGES.get(key) is True:
        return

    text = event.raw_text
    if not is_customer_request(text):
        # Keyingi tahrirda e'lon paydo bo'lsa, xabar yana tekshiriladi.
        RECENT_MESSAGES.put(key, False)
        return
    # Avval mos kelmagan xabarning yangi tahriri yuborilmasa, tarixdan tiklanadi.
    RECENT_MESSAGES.data.pop(key, None)
    IN_FLIGHT.add(key)
    FLOW_COUNTS['matched'] += 1
    try:
        # Start paytida kelgan mos xabarlar manzil tayyor bo'lguncha saqlanadi.
        if DELIVERY_READY is not None:
            await DELIVERY_READY.wait()
        if not TARGET_ENTITIES:
            raise RuntimeError('Yuborish manzillari tayyor emas')
        chat_info, sender_info = await asyncio.gather(get_chat_info(event), get_sender_info(event))
        post_author = getattr(event, 'post_author', None) or getattr(event.message, 'post_author', None)

        def render(sender, link_mode='mention'):
            return format_announcement(
                text, event.chat_id, event.id, chat_info, sender, post_author, link_mode=link_mode,
            )

        formatting = {'parse_mode': 'html'}
        use_id = (sender_info and sender_info.get('is_user') and sender_info.get('id')
                  and not sender_info.get('username'))
        input_user = None
        if use_id:
            input_user = await get_profile_input(event, sender_info)
        if input_user is not None:
            message_text, formatting = prepare_profile_mention(
                render(sender_info), sender_info['id'], input_user,
            )
        else:
            message_text = render(sender_info, 'chat')

        # Har bir manzilning zaxira variantlari mustaqil, faqat rad etilsa ishlaydi.
        async def deliver(entity):
            fallback = profile_retries(event, sender_info, input_user, render) if use_id else None
            await send_announcement(entity, message_text, formatting, fallback)

        # InputPeer oldindan topilgan: har e'londa manzilni SQLite'dan izlamaydi.
        targets = {
            tid: entity for tid, entity in TARGET_ENTITIES.items()
            if not SENT_TO.get((key, tid))
        }
        results = await asyncio.gather(*(
            deliver(entity) for entity in targets.values()
        ), return_exceptions=True)
        for target_id, result in zip(targets, results):
            if isinstance(result, BaseException):
                FLOW_COUNTS['errors'] += 1
                LAST_ERRORS.append(f'yuborish:{type(result).__name__}')
                logger.error('❌ E’lon yuborilmadi')
                logger.debug('Yuborish xatosi: manzil=%s, xabar=%s/%s, sabab=%s: %s',
                             target_id, event.chat_id, event.id, type(result).__name__, result)
            else:
                SENT_TO.put((key, target_id), True)
                FLOW_COUNTS['sent'] += 1
                logger.info('✅ E’lon yuborildi')
                logger.debug('Manzil=%s, xabar=%s/%s', target_id, event.chat_id, event.id)
        if all(not isinstance(result, BaseException) for result in results):
            RECENT_MESSAGES.put(key, True)
    except Exception as exc:
        FLOW_COUNTS['errors'] += 1
        LAST_ERRORS.append(f'qayta_ishlash:{type(exc).__name__}')
        logger.error('❌ E’lon yuborilmadi')
        logger.debug('E’lonni qayta ishlashda xatolik: %s/%s, sabab=%s',
                     event.chat_id, event.id, type(exc).__name__, exc_info=True)
    finally:
        IN_FLIGHT.discard(key)


# =================== START ===================
async def warm_up_cache():
    discovered = set()
    heads = {}
    async for dialog in client.iter_dialogs(ignore_migrated=True):
        entity = dialog.entity
        if isinstance(entity, (Channel, Chat)):
            CHAT_CACHE.put(dialog.id, chat_info_from_entity(entity))
            if dialog.id in SKIPPED_CHATS or getattr(entity, 'left', False):
                continue
            discovered.add(dialog.id)
            if getattr(dialog, 'message', None) is not None:
                heads[dialog.id] = dialog.message
    DIALOG_HEADS.clear()
    DIALOG_HEADS.update(heads)
    for chat_id in HISTORY_CURSORS.keys() - discovered:
        del HISTORY_CURSORS[chat_id]
    MONITORED_CHAT_IDS.clear()
    MONITORED_CHAT_IDS.update(discovered)
    return len(discovered)


async def recover_missing_messages():
    """Faqat tekshirilmagan oraliqlarni o'qiydi. Jonli xabarlar mustaqil ishlanadi."""
    for chat_id, latest in list(DIALOG_HEADS.items()):
        previous = HISTORY_CURSORS.get(chat_id)
        if previous is None and (STARTED_AT is None or latest.date < STARTED_AT):
            # Birinchi ishga tushishda eski e'lonlarni qayta yubormaymiz.
            HISTORY_CURSORS[chat_id] = latest.id
            continue
        try:
            # Oxirgi xabar dialog bilan birga keladi, unga qo'shimcha so'rov kerak emas.
            # Tahrirlangan oxirgi xabarning ID raqami o'zgarishsiz qoladi.
            edited = getattr(latest, 'edit_date', None)
            if previous is not None and latest.id <= previous:
                if edited and STARTED_AT and edited >= STARTED_AT:
                    await handler(latest)
                continue
            if RECENT_MESSAGES.get((chat_id, latest.id)) is None or edited:
                await handler(latest)
            if previous is None or any(
                RECENT_MESSAGES.get((chat_id, mid)) is None
                for mid in range(previous + 1, latest.id)
            ):
                options = {'min_id': previous} if previous is not None else {
                    'offset_date': STARTED_AT - timedelta(seconds=1),
                }
                async for msg in client.iter_messages(
                    chat_id, max_id=latest.id, reverse=True, wait_time=1, **options,
                ):
                    if RECENT_MESSAGES.get((chat_id, msg.id)) is None or getattr(msg, 'edit_date', None):
                        await handler(msg)
                    # Yuborish tugallanmasa, keyingi tekshiruv shu xabardan davom etadi.
                    if RECENT_MESSAGES.get((chat_id, msg.id)) is None:
                        break
                    HISTORY_CURSORS[chat_id] = msg.id
                else:
                    if RECENT_MESSAGES.get((chat_id, latest.id)) is not None:
                        HISTORY_CURSORS[chat_id] = latest.id
            elif RECENT_MESSAGES.get((chat_id, latest.id)) is not None:
                HISTORY_CURSORS[chat_id] = latest.id
        except Exception:
            logger.error('❌ Xabarlar tekshirilmadi')
            logger.debug('Tarixni tekshirishda xato: guruh=%s', chat_id, exc_info=True)


async def request_update_sync():
    try:
        # Telethon'ning rasmiy catch_up metodi update farqlarini so'raydi.
        await client.catch_up()
    except Exception:
        logger.error('❌ Sinxronlashda xatolik')
        logger.debug('Telegram yangilanishlarini qayta so‘rashda xatolik', exc_info=True)


def log_flow_status():
    logger.debug(
        'Oqim: update=%s, xabar=%s, guruh_xabari=%s, chetlatilgan=%s, '
        'mos=%s, yuborilgan=%s, xato=%s; nazorat=%s ta guruh/kanal%s',
        FLOW_COUNTS['updates'], FLOW_COUNTS['messages'], FLOW_COUNTS['group_messages'],
        FLOW_COUNTS['skipped'], FLOW_COUNTS['matched'], FLOW_COUNTS['sent'],
        FLOW_COUNTS['errors'], len(MONITORED_CHAT_IDS),
        '; oxirgi_xatolar=' + ', '.join(LAST_ERRORS) if LAST_ERRORS else '',
    )


async def update_sync_loop():
    while True:
        await asyncio.sleep(UPDATE_SYNC_INTERVAL)
        await request_update_sync()


async def cache_refresher():
    recovery = None
    try:
        while True:
            if recovery is None or recovery.done():
                recovery = asyncio.create_task(recover_missing_messages(), name='gap_recovery')
            await asyncio.sleep(GROUP_REFRESH_INTERVAL)
            try:
                await asyncio.wait_for(warm_up_cache(), timeout=GROUP_REFRESH_TIMEOUT)
                logger.info('✅ Guruhlar yangilandi')
            except Exception:
                logger.error('❌ Guruhlar yangilanmadi')
                logger.debug('Kesh yangilashda xatolik', exc_info=True)
            log_flow_status()
    finally:
        if recovery is not None:
            recovery.cancel()
            await asyncio.gather(recovery, return_exceptions=True)


async def main():
    global client, DELIVERY_READY, STARTED_AT
    client = TelegramClient(
        'taxi_session', api_id, api_hash,
        sequential_updates=False, receive_updates=True, auto_reconnect=True,
        raise_last_call_error=True,
    )
    DELIVERY_READY = asyncio.Event()
    TARGET_ENTITIES.clear()
    RECENT_MESSAGES.data.clear()
    SENT_TO.data.clear()
    IN_FLIGHT.clear()
    DIALOG_HEADS.clear()
    HISTORY_CURSORS.clear()
    STARTED_AT = datetime.now(timezone.utc).replace(microsecond=0)
    FLOW_COUNTS.clear()
    LAST_ERRORS.clear()
    # Tinglovchilar ulanishdan avval qo'shiladi: start paytidagi xabar ham yo'qolmaydi.
    client.add_event_handler(observe_update, events.Raw())
    client.add_event_handler(handler, events.NewMessage())
    client.add_event_handler(handler, events.MessageEdited())
    background = []
    try:
        await client.start()
        count = None
        for target_id in dict.fromkeys(TARGET_CHAT_IDS):
            try:
                TARGET_ENTITIES[target_id] = await client.get_input_entity(target_id)
            except ValueError:
                # Yangi sessiyada ID/access_hash hali saqlanmagan bo'lishi mumkin.
                count = await asyncio.wait_for(warm_up_cache(), timeout=GROUP_REFRESH_TIMEOUT)
                TARGET_ENTITIES[target_id] = await client.get_input_entity(target_id)
        DELIVERY_READY.set()
        # Keshni to'ldirish davomida ham kelgan e'lonlar qayta ishlanadi.
        try:
            if count is None:
                count = await asyncio.wait_for(warm_up_cache(), timeout=GROUP_REFRESH_TIMEOUT)
            logger.debug('Nazoratdagi guruhlar: %s', count)
        except Exception:
            logger.error('❌ Guruhlar yuklanmadi')
            logger.debug('Boshlang‘ich kesh to‘lmadi', exc_info=True)
        logger.info('🚕 Bot ishga tushdi')
        await request_update_sync()
        background.append(asyncio.create_task(cache_refresher(), name='group_refresher'))
        background.append(asyncio.create_task(update_sync_loop(), name='update_sync'))
        await client.run_until_disconnected()
    finally:
        tasks = list(METADATA_REQUESTS.values()) + background
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        await client.disconnect()
        DELIVERY_READY = None


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    logging.getLogger('telethon').setLevel(logging.WARNING)
    warnings.filterwarnings(
        'ignore', message='Using async sessions support is an experimental feature',
        category=UserWarning, module=r'telethon\.utils',
    )
    with suppress(KeyboardInterrupt):
        asyncio.run(main())
