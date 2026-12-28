import re
import time
import asyncio
from telethon import TelegramClient, events
from html import escape
from telethon.extensions import html as telegram_html
from telethon.tl.types import (
    Channel, Chat, User, InputUser, InputUserFromMessage, InputPeerUser,
    InputPeerUserFromMessage, InputMessageEntityMentionName, MessageEntityTextUrl,
)

# =================== TELEGRAM API ===================
api_id = 39524864
api_hash = 'a662de3b974b00a0d10861bdc138aaba'

# sequential_updates=False -> Telethon bir nechta kelgan xabarni ketma-ket emas,
# balki bir vaqtda (parallel) qayta ishlaydi. Bu botni sezilarli tezlashtiradi,
# chunki guruhlar ko'p bo'lganda xabarlar navbatda kutib turmaydi.
client = TelegramClient(
    'taxi_session',
    api_id,
    api_hash,
    sequential_updates=False,
)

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
    'тошкентдан 4 киwи беринг деганга', "Taxi kerak Farg'ona ga", "Taxi kerak Farg'ona ga 1 kishi", "Taxi kerak Farg'ona ga 2 kishi",   
    "Taxi kerak Farg'ona ga 3 kishi", "Taxi kerak Farg'ona ga 4 kishi", "Taxi kerak Farg'ona ga 5 kishi", "Taxi kerak Farg'ona ga 6 kishi", "Taxi kerak Farg'ona ga 7 kishi", "Taxi kerak Farg'ona ga 8 kishi", 
    "Odam borl",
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

KEYWORDS_RE = re.compile("|".join(re.escape(k) for k in KEYWORDS), re.IGNORECASE)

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
    """Faqat faol username orqali profil havolasini tuzamiz."""
    primary = (getattr(user, 'username', None) or '').strip().lstrip('@')
    aliases = getattr(user, 'usernames', None) or ()
    if primary and not any(u.username == primary and not getattr(u, 'active', True) for u in aliases):
        return primary
    return next((u.username for u in aliases if getattr(u, 'active', True) and u.username), None)


# =================== KESH (TEZLIK UCHUN) ===================
# Har bir xabar uchun guruh va yuboruvchi ma'lumotini qaytadan so'rab
# o'tirmaslik uchun keshlab qo'yamiz - bu botni sezilarli tezlashtiradi.
CHAT_CACHE = {}
CHAT_CACHE_TIME = {}
SENDER_CACHE = {}
SENDER_CACHE_TIME = {}
CACHE_TTL = 1800  # 30 daqiqa - shundan keyin ma'lumot qayta yangilanadi
MAX_SENDER_CACHE = 8000  # xotira shishib ketmasligi uchun chegara


async def get_chat_info(event):
    chat_id = event.chat_id
    now = time.time()
    cached = CHAT_CACHE.get(chat_id)
    if cached and now - CHAT_CACHE_TIME.get(chat_id, 0) < CACHE_TTL:
        return cached

    chat = await event.get_chat()
    info = {
        'title': getattr(chat, 'title', 'Номаълум гуруҳ'),
        'username': getattr(chat, 'username', None),
    }
    CHAT_CACHE[chat_id] = info
    CHAT_CACHE_TIME[chat_id] = now
    return info


async def get_sender_info(event):
    sender_id = event.sender_id
    sender = getattr(event, 'sender', None)
    if sender_id is None:
        if not isinstance(sender, User):
            return None
        sender_id = sender.id

    now = time.time()
    cached = SENDER_CACHE.get(sender_id)
    if cached and now - SENDER_CACHE_TIME.get(sender_id, 0) < CACHE_TTL:
        # Yangi xabarda username o'zgarsa yoki olib tashlansa, eski havolani ishlatmaymiz.
        if not isinstance(sender, User) or sender.min or get_username(sender) == cached['username']:
            return cached

    if sender is None or getattr(sender, 'min', False):
        sender = await event.get_sender() or sender
    if sender is None:
        if sender_id > 0:
            return {'id': sender_id, 'is_user': True}
        return None

    if len(SENDER_CACHE) > MAX_SENDER_CACHE:
        SENDER_CACHE.clear()
        SENDER_CACHE_TIME.clear()

    info = {
        'id': sender_id,
        'is_user': isinstance(sender, User),
        'username': get_username(sender),
        'phone': getattr(sender, 'phone', None),
        # Hozirgi e'lon ko'rinishi uchun ism va profil havolasi.
        'display_name': ' '.join(part for part in (
            getattr(sender, 'first_name', None), getattr(sender, 'last_name', None),
        ) if part).strip() or getattr(sender, 'title', None) or 'Фойдаланувчи',
        'input_user': InputUser(sender_id, sender.access_hash)
        if isinstance(sender, User) and sender.access_hash and not sender.min else None,
    }
    SENDER_CACHE[sender_id] = info
    SENDER_CACHE_TIME[sender_id] = now
    return info


# =================== E'LON KO'RINISHI ===================
MAX_BODY_UNITS = 1800


def shorten(text, max_units):
    """Emoji va boshqa UTF-16 juftliklarini buzmasdan qisqartiradi."""
    encoded = text.encode('utf-16-le')
    if len(encoded) <= max_units * 2:
        return text
    return encoded[:(max_units - 1) * 2].decode('utf-16-le', errors='ignore').rstrip() + '…'


def display_user_id(user_id):
    if not user_id:
        return 'Мавжуд эмас'
    # Ko'rinmas ajratgich uzun ID ni telefon raqami sifatida tanishdan saqlaydi.
    digits = str(user_id)
    return '\u2060'.join(digits[i:i + 4] for i in range(0, len(digits), 4))


def format_announcement(text, chat_id, chat_info, sender_info, post_author=None):
    body = '\n'.join(line.strip() for line in text.splitlines()).strip()
    body = re.sub(r'\n{3,}', '\n\n', body)

    phone = normalize_profile_phone(sender_info.get('phone')) if sender_info else None
    if not phone:
        for match in PHONE_RE.finditer(text):
            phone = normalize_phone(match.group())
            if phone:
                break

    is_group_sender = not (sender_info and sender_info.get('is_user'))
    user_id = None if is_group_sender else sender_info.get('id')
    profile_url = None
    if sender_info:
        username = sender_info.get('username')
        fallback_name = 'Гуруҳ/канал' if is_group_sender else 'Фойдаланувчи'
        if sender_info.get('id') == chat_id:
            fallback_name = chat_info.get('title') or fallback_name
        owner_display = escape(shorten(sender_info.get('display_name') or fallback_name, 100))
        if username:
            profile_url = f'https://t.me/{username}'
        elif user_id:
            profile_url = f'tg://user?id={user_id}'
    else:
        owner_display = escape(shorten(post_author or chat_info.get('title') or 'Аноним', 100))
    if profile_url:
        owner_display = f'<a href="{escape(profile_url, quote=True)}">{owner_display}</a>'
    if is_group_sender:
        owner_display += ' (гуруҳ номидан)'

    lines = [
        '🚕 <b>ЯНГИ • ЗАКАЗ</b>',
        '',
        '📝 <b>Матн:</b>',
        '<b>' + escape(shorten(body, MAX_BODY_UNITS)) + '</b>',
        '',
        '╭─────────────────',
        f'│ 👤 {owner_display}',
        '│',
        '│ 📞 ' + (escape(phone) if phone else 'Беркитилган'),
        '│',
        f'│ 🆔 Мижоз ИД: {display_user_id(user_id)}',
        '╰─────────────────',
    ]
    if profile_url:
        lines.extend(['', f'💬 <a href="{escape(profile_url, quote=True)}">Профилга ўтиш</a>'])
    return '\n'.join(lines)


def prepare_profile_mention(message_text, sender_info, event):
    """Username yo'q bo'lsa, nik havolasi uchun tayyor InputUser ishlatiladi.

    Oddiy HTML parser ID'ni keshdan topolmasa havolani o'chirishi mumkin.
    Manba xabari/profilidagi ma'lumotdan foydalanish qo'shimcha RPC talab qilmaydi.
    """
    if not sender_info or not sender_info.get('is_user') or sender_info.get('username'):
        return message_text, {'parse_mode': 'html'}
    user_id = sender_info['id']
    input_user = sender_info.get('input_user')
    if input_user is not None and input_user.user_id != user_id:
        input_user = None
    if input_user is None:
        input_sender = getattr(event, 'input_sender', None)
        if (isinstance(input_sender, InputPeerUser) and input_sender.user_id == user_id
                and input_sender.access_hash):
            input_user = InputUser(input_sender.user_id, input_sender.access_hash)
        elif isinstance(input_sender, InputPeerUserFromMessage) and input_sender.user_id == user_id:
            input_user = InputUserFromMessage(input_sender.peer, input_sender.msg_id, input_sender.user_id)
    if input_user is None:
        input_chat = getattr(event, 'input_chat', None)
        if input_chat is not None:
            input_user = InputUserFromMessage(input_chat, event.id, user_id)
    if input_user is None:
        # Sessiyadagi odatiy ID yechimi qoladi; taxminiy access_hash ishlatilmaydi.
        return message_text, {'parse_mode': 'html'}
    plain, entities = telegram_html.parse(message_text)
    profile_url = f'tg://user?id={user_id}'
    for index, entity in enumerate(entities):
        if isinstance(entity, MessageEntityTextUrl) and entity.url == profile_url:
            entities[index] = InputMessageEntityMentionName(entity.offset, entity.length, input_user)
    return plain, {'parse_mode': None, 'formatting_entities': entities}


# =================== HANDLER ===================
@client.on(events.NewMessage(incoming=True))
async def handler(event):
    try:
        # 🔥 ULANGAN SESSIYA A'ZO BO'LGAN BARCHA GURUH VA KANALLAR TEKSHIRILADI
        # (shaxsiy chatlar bundan mustasno)
        if not (event.is_group or event.is_channel):
            return

        chat_id = event.chat_id
        if chat_id in SKIP_CHAT_IDS:
            return

        text = event.raw_text
        if not text or not KEYWORDS_RE.search(text):
            return

        chat_info, sender_info = await asyncio.gather(
            get_chat_info(event),
            get_sender_info(event),
        )

        message_text = format_announcement(
            text, chat_id, chat_info, sender_info,
            getattr(event.message, 'post_author', None),
        )
        message_text, formatting = prepare_profile_mention(message_text, sender_info, event)

        await asyncio.gather(*(
            client.send_message(target_id, message_text, **formatting, link_preview=False)
            for target_id in TARGET_CHAT_IDS
        ))
        print(f"📨 Yuborildi -> {len(TARGET_CHAT_IDS)} ta manzil")

    except Exception as e:
        print("❌ Xatolik:", e)


# =================== KESHNI ISHGA TUSHIRISHDA TO'LDIRISH ===================
async def warm_up_cache():
    """Sessiya a'zo bo'lgan barcha guruh/kanallarni oldindan keshga oladi.

    Shu tufayli birinchi mos xabar kelganda ham guruh nomini/username'ini
    qayta so'rab o'tirmay, darhol javob beradi - bu tezlikni oshiradi va
    ayni paytda barcha ulangan guruh/kanallar nazoratda ekanini kafolatlaydi.
    """
    count = 0
    async for dialog in client.iter_dialogs():
        entity = dialog.entity
        if isinstance(entity, (Channel, Chat)):
            CHAT_CACHE[dialog.id] = {
                'title': getattr(entity, 'title', 'Номаълум гуруҳ'),
                'username': getattr(entity, 'username', None),
            }
            CHAT_CACHE_TIME[dialog.id] = time.time()
            count += 1
    return count


async def cache_refresher():
    """Guruh nomi/username o'zgarishi yoki yangi guruhga qo'shilish holatlarini
    hisobga olish uchun keshni har 15 daqiqada yangilab turadi."""
    while True:
        await asyncio.sleep(900)
        try:
            count = await warm_up_cache()
            print(f"🔄 Kesh yangilandi: {count} ta guruh/kanal")
        except Exception as e:
            print("⚠️ Kesh yangilashda xatolik:", e)


# =================== START ===================
async def main():
    await client.start()
    count = await warm_up_cache()
    print(f"🚕 Taxi bot ishga tushdi... {count} ta guruh/kanal nazoratga olindi.")
    asyncio.create_task(cache_refresher())
    await client.run_until_disconnected()


client.loop.run_until_complete(main())
