import re
import html
import asyncio
from telethon import TelegramClient, events, types, utils
from telethon.extensions import html as telegram_html

# =================== TELEGRAM API ===================
api_id = 39524864
api_hash = 'a662de3b974b00a0d10861bdc138aaba'

# =================== TELEGRAM CLIENT ===================
client = TelegramClient(
    "taxi_session",          # session nomi
    api_id,
    api_hash,
    device_model="PC 64bit",
    system_version="Windows 10",
    app_version="Telegram 9.12.1"
)

# =================== SKIP CHAT ID ===================
SKIP_CHAT_IDS = [
    -1004421086204
]

# =================== TARGET CHAT ID ===================
TARGET_CHAT_IDS = [
    -1004421086204
]

# =================== KALIT SO'ZLAR ===================
KEYWORDS = [
    # odam bor
    'odam bor','odambor','odam bor ekan','odam bor edi','odam borakan',
    'bitta odam bor','ikkita odam bor','uchta odam bor',"to'rtta odam bor",'tortta odam bor',
    'komplek odam bor','komplekt odam bor','kompilek odam bor','kampilek odam bor',
    '1ta odam bor','2ta odam bor','3ta odam bor','4ta odam bor',
    'odam bor 1','odam bor 2','odam bor 3','odam bor 4',
    'rishtonga odam bor','toshkentga odam bor',"toshkendan farg'onaga odam bor",
    'тўрта одам бор','одам бор','комплект одам бор','компилект odam бор','кампилек одам бор',
    'towga 1kishi', 'toshkentga 1kishi', "farg'onaga 1kishi", 'rishtonga 1kishi', '1kishi bor',
    'towga 2kishi', 'toshkentga 2kishi', "farg'onaga 2kishi", 'rishtonga 2kishi', '2kishi bor',
    'towga 3kishi', 'toshkentga 3kishi', "farg'onaga 3kishi", 'rishtonga 3kishi', '3kishi bor',
    'towga 4kishi', 'toshkentga 4kishi', "farg'onaga 4kishi", 'rishtonga 4kishi', '4kishi bor',
    'машина бор','одам бор эди','одам бор экан','одам бор 1','одам бор 2','одам бор 3','одам бор 4',
    'битта одам бор','иккита одам бор','учта одам бор','комплек одам бор','1та одам бор','2та одам бор',
    '3та одам бор','4та одам бор', 'toshkentdan bir kishi', 'rishtonga bir kishi', '1 ta qiz bor', 'ayol kishi bor mashina sorashyabdi',
    'Chirchiqdan 1 kishi', 'Yangiyuldan 1 kishi', 'Zangiotadan 1 kishi', 'Qibraydan 1 kishi', '1 kishi bor',
    '2-ta odam bor', '2-kishi bor', '3-ta odam bor', '3-kishi bor', '4-ta odam bor', '4-kishi bor',
    '2-ta kishi bor', '3-ta kishi bor', '4-ta kishi bor', '2-ta ayolkishi bor', '3-ta ayolkishi bor', '4-ta ayolkishi bor', "odam.bor", 
    
    # mashina kerak
    'mashina kerak','mashina kere','mashina kerek','mashina kera','mashina keraa',
    'bagajli mashina kerak','bosh mashina kerak','bosh mashina bormi','boshi bormi',
    'mashina izlayapman','mashina topaman','mashina kerak edi',
    'машина керак','багажли машина керак','бош машина керак','машина кере','машina кераа',

    # pochta bor
    'pochta bor','pochta kerak','pochta ketadi','pochta olib ketadi','pochta bormi',
    'почта бор','почта кетади','почта керак','почта олиб кетади',
    'тошкентга почта бор','тошкентдан почта бор','риштонга почта бор','риштондан почта бор',

    # ketadi
    'ketadi','ketvotti','ketishi kerak',
    'кетяпт','кетвотди','кетади','кетишади','кетиши керак', "1kishi ekan", "2kishi ekan", "3kishi ekan", "4kishi ekan",
    "2 kishi ekan", "3 kishi ekan", "1 kishi ekan", "toshketga 1kishi", "toshkenda odam bor",

    # dostavka
    'dastavka bor','dostavka bor','dastafka','dastafka bor',
    'доставкa бор','даставка бор','доставка бор','доставкa керак',
    "Toshkentdan Rishtonga 1odam bor", '1odam bor', '1ta kamla', 'bitta kamlarga', '1ta kamlarga',
    '1 ta kamlarga', '2kiwimiz', "bagajga yuk bor", '2kishimiz', "2 kiwimiz", "2 kishimiz", "2kiwimiz", 
    "3kiwimiz", "3 kiwimiz", "3 kishimiz", "3kishimiz", "4kishimiz", "4kiwimiz", "4 kishimiz", "4 kiwimiz",
    "Toshkentga 1kishi", "Toshkenga 1kishi", "Rishtonga 1kishi", "Rishotondan 1kiwi", "poshta  bor", "moshina kerak",
    "ayollar bor mashina kerak", "ayollar bor moshina kerak", "Toshkentga 1ta odam bor", "1 ta qiz bola bor", "qiz bola bor",
    "1ta qiz bor", "1ta qiz bola bor", 'одам бор',
    'одам бор экан','одам бор эди','битта одам бор','иккита одам бор','учта одам бор','тўртта одам бор','1та одам бор','2та одам бор','3та одам бор','4та одам бор','одам бор 1','одам бор 2','одам бор 3','одам бор 4',

    'комплек одам бор','комплект одам бор','компилек одам бор','кампилек одам бор',

    'риштонга одам бор','тошкентга одам бор','тошкентдан фарғонага одам бор','тошкентга 1 киши','риштонга 1 киши','фарғонага 1 киши','1 киши бор','2 киши бор','3 киши бор','4 киши бор',
    'чирчиқдан 1 киши', 'янгийўлдан 1 киши', 'зангиотадан 1 киши', 'қибрайдан 1 киши',

    '1 та қиз бор', '1 та қиз бола бор', 'қиз бола бор', 'аёл киши бор машина сўрашяпти', 'аёллар бор машина керак',

    # mashina
    'машина керак', 'машина кере', 'машина керeк', 'багажли машина керак', 'машина излаяпман', 'мошина керак',

    'ОДАМ БОР','ОДАМБОР','ОДАМ БОР ЭКАН','ОДАМ БОР ЭДИ','ОДАМ БОРАКАН',

    'БИТТА ОДАМ БОР','ИККИТА ОДАМ БОР','УЧТА ОДАМ БОР',"ТО'РТТА ОДАМ БОР",'ТОРТТА ОДАМ БОР',

    'КОМПЛЕК ОДАМ БОР','КОМПЛЕКТ ОДАМ БОР','КОМПИЛЕК ОДАМ БОР','КАМПИЛЕК ОДАМ БОР',

    '1ТА ОДАМ БОР','2ТА ОДАМ БОР','3ТА ОДАМ БОР','4ТА ОДАМ БОР',

    'ОДАМ БОР 1','ОДАМ БОР 2','ОДАМ БОР 3','ОДАМ БОР 4',

    'РИШТОНГА ОДАМ БОР','ТОШКЕНТГА ОДАМ БОР',"ТОШКЕНДАН ФАРҒОНАГА ОДАМ БОР",

    'ТЎРТА ОДАМ БОР','ОДАМ БОР','КОМПЛЕКТ ОДАМ БОР','КОМПИЛЕКТ ОДАМ БОР','КАМПИЛЕК ОДАМ БОР',

    'TOWГА 1КИШИ','ТОШКЕНТГА 1КИШИ',"ФАРҒОНАГА 1КИШИ",'РИШТОНГА 1КИШИ','1КИШИ БОР',

    'TOWГА 2КИШИ','ТОШКЕНТГА 2КИШИ',"ФАРҒОНАГА 2КИШИ",'РИШТОНГА 2КИШИ','2КИШИ БОР',

    'TOWГА 3КИШИ','ТОШКЕНТГА 3КИШИ',"ФАРҒОНАГА 3КИШИ",'РИШТОНГА 3КИШИ','3КИШИ БОР',
    "moshina kere", "yetboradigan mashina bormi", "мошина кере", "moshina kere", "Assalomu alaykum shopir kk",
    "акалар срочно тошкенга мошина кере тел кворилар!!!", "Farg‘onaga Toshkenttan moshina kk", "Farg‘onaga Toshkentdan moshina kerak",
    "Toshkentdan Farg‘onaga mashina kerak", "Toshkentdan Fargonaga moshina kere", "Toshkentdan Farg‘onaga mashina kerek",
    "Фарғонага Тошкенттан мошина кк", "Фарғонага Тошкентдан мошина керак", "Тошкентдан Фарғонага машина керак", "Тошкентдан Фаргонага мошина кере",
    "Тошкентдан Фарғонага машина керек",

    'TOWГА 4КИШИ','ТОШКЕНТГА 4КИШИ',"ФАРҒОНАГА 4КИШИ",'РИШТОНГА 4КИШИ','4КИШИ БОР',
    "Farg'ona pochta bor", 'pochta bor', 'Rishtoni Uyratiga bita odam bor', "bita odam bor", 'toshkendan margilonga qanchekan', "Chimyondan toshkentga 1 ta odam bor"
]

KEYWORDS_RE = re.compile("|".join(re.escape(k) for k in KEYWORDS), re.IGNORECASE)

# =================== TELEFON REGEX ===================
PHONE_RE = re.compile(r'(\+?998[\d\-\s\(\)]{9,15}|9\d{8})')

def normalize_phone(raw):
    digits = re.sub(r'\D', '', raw)
    if digits.startswith('998') and len(digits) >= 12:
        return '+' + digits[:12]
    if len(digits) == 9:
        return '+998' + digits
    return None

# =================== HANDLER ===================
@client.on(events.NewMessage(incoming=True))
async def handler(event):
    try:
        if not (event.is_group or event.is_channel):
            return

        chat_id = event.chat_id
        if chat_id in SKIP_CHAT_IDS:
            return

        text = event.raw_text
        if not text or not KEYWORDS_RE.search(text):
            return

        sender = await event.get_sender()

        # --- Profil nomi ---
        first = getattr(sender, 'first_name', None) or ''
        last = getattr(sender, 'last_name', None) or ''
        full_name = f"{first} {last}".strip()
        if not full_name:
            full_name = getattr(sender, 'title', None) or "БЕРКИТИЛГАН"
        full_name = html.escape(full_name)

        username = getattr(sender, 'username', None)
        sender_id = getattr(sender, 'id', None)

        # --- Profil: username bo'lsa to'g'ridan-to'g'ri profilni ochish ---
        if username:
            profile_link = f"<a href='https://t.me/{username}?profile'>Клиент личкаси</a>"
            name_link = f"<a href='https://t.me/{username}?profile'>{full_name}</a>"
        elif sender_id and isinstance(sender, types.User):
            profile_link = f"<a href='tg://user?id={sender_id}'>Клиент личкаси</a>"
            name_link = f"<a href='tg://user?id={sender_id}'>{full_name}</a>"
        else:
            profile_link = "Клиент личкаси: ЁПИҚ"
            name_link = full_name

        # --- КЛИЕНТГА ЁЗИШ (chatga o'tish): avval username, bo'lmasa ID, bo'lmasa yopiq ---
        if username:
            write_link = f"<a href='https://t.me/{username}'>Клиентга ёзиш</a>"
        elif sender_id and isinstance(sender, types.User):
            write_link = f"<a href='tg://user?id={sender_id}'>Клиентга ёзиш</a>"
        else:
            write_link = "Клиентга ёзиш: ЁПИҚ"

        message_text = (
            f"👤 <b>{name_link}</b>\n\n"
            f"{html.escape(text)}\n\n"
            f"👤 {profile_link}\n"
            f"✍️ {write_link}"
        )

        # Profil cheklangan bo'lsa, asl xabardan yuboruvchini ochish mumkin.
        chat = event.chat
        chat_username = getattr(chat, 'username', None)
        source_url = None
        if chat_username:
            source_url = f"https://t.me/{chat_username}/{event.id}"
        elif isinstance(chat, types.Channel):
            source_url = f"https://t.me/c/{chat.id}/{event.id}"
        if source_url:
            message_text += f"\n🔗 <a href='{source_url}'>Асл хабар орқали профилга ўтиш</a>"

        # ID havolasini access_hash bilan haqiqiy Telegram mention'iga aylantirish.
        message_text, entities = telegram_html.parse(message_text)
        if isinstance(sender, types.User):
            input_user = utils.get_input_user(sender)
            entities = [
                types.InputMessageEntityMentionName(
                    offset=entity.offset,
                    length=entity.length,
                    user_id=input_user,
                )
                if (
                    isinstance(entity, types.MessageEntityMentionName)
                    and entity.user_id == sender_id
                ) or (
                    isinstance(entity, types.MessageEntityTextUrl)
                    and entity.url == f"tg://user?id={sender_id}"
                ) else entity
                for entity in entities
            ]

        for target_id in TARGET_CHAT_IDS:
            await client.send_message(
                target_id,
                message_text,
                formatting_entities=entities,
                link_preview=False
            )
            print(f"📨 Yuborildi → {target_id}")

    except Exception as e:
        print("❌ Xatolik:", e)

# =================== START ===================
print("🚕 Taxi bot ishga tushdi...")
client.start()
client.run_until_disconnected()
