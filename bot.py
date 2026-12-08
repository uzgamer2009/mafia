import asyncio
import random
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from config import BOT_TOKEN, SHOP_ITEMS, NEWS_CHANNEL
import database as db

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Guruhlardagi faol o'yinlar holati: {chat_id: {"players": {user_id: name}, "phase": str, "roles": {user_id: role}, "night_actions": {}}}
games = {}

# --- KEYBOARDS ---
def profile_keyboard(u: dict):
    def dot(k):
        return "🟢" if u.get(f"use_{k}", 1) else "🔴"

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"🛡 {dot('himoya')}", callback_data="toggle:himoya"),
            InlineKeyboardButton(text=f"📁 {dot('hujjat')}", callback_data="toggle:hujjat"),
            InlineKeyboardButton(text=f"⚖️ {dot('ovoz_himoya')}", callback_data="toggle:ovoz_himoya"),
        ],
        [
            InlineKeyboardButton(text=f"💊 {dot('dori_himoya')}", callback_data="toggle:dori_himoya"),
            InlineKeyboardButton(text=f"🎭 {dot('maska')}", callback_data="toggle:maska"),
            InlineKeyboardButton(text=f"⛑ {dot('qotil_himoya')}", callback_data="toggle:qotil_himoya"),
        ],
        [
            InlineKeyboardButton(text=f"📦 {dot('sirpanish_himoya')}", callback_data="toggle:sirpanish_himoya"),
            InlineKeyboardButton(text=f"🔰 {dot('geroy_himoya')}", callback_data="toggle:geroy_himoya"),
        ],
        [InlineKeyboardButton(text="Do'kon", callback_data="open_shop")],
        [
            InlineKeyboardButton(text="💎 Xarid qilish", callback_data="buy_diamonds"),
            InlineKeyboardButton(text="💵 Xarid qilish", callback_data="buy_dollars"),
        ],
        [
            InlineKeyboardButton(text="🥷 Geroyim", callback_data="my_hero"),
            InlineKeyboardButton(text="🎁 Giftlarim", callback_data="my_gifts"),
        ],
        [InlineKeyboardButton(text="🎲 Premium guruhlar", callback_data="premium_groups")],
        [InlineKeyboardButton(text="⭐ VIP guruhlar", callback_data="vip_groups")],
        [InlineKeyboardButton(text="Yangiliklar", url=f"https://t.me/{NEWS_CHANNEL.lstrip('@')}")],
    ])

def shop_keyboard():
    rows = []
    for key, (name, price, cur, _) in SHOP_ITEMS.items():
        icon = "💵" if cur == "dollar" else "💎"
        rows.append([InlineKeyboardButton(text=f"{name} - {price}{icon}", callback_data=f"buy:{key}")])
    rows.append([
        InlineKeyboardButton(text="🎭 Auksion", callback_data="info:Auksion tez kunda!"),
        InlineKeyboardButton(text="🪙 Oltin", callback_data="info:Oltin bo'limi!"),
    ])
    rows.append([
        InlineKeyboardButton(text="🗃 Sandiqlar", callback_data="info:Sandiqlar bo'limi!"),
        InlineKeyboardButton(text="🃏 Faol rol", callback_data="info:Faol rol tanlash!"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def format_profile_text(u: dict):
    return (
        f"💲 <b>{u['full_name']}</b>\n\n"
        f"💵 Dollar: {u['dollar']}\n"
        f"💎 Olmos: {u['diamond']}\n"
        f"🪙 Oltin: {u['gold']}\n\n"
        f"🛡 Himoya: {u['himoya']}\n"
        f"📁 Hujjat: {u['hujjat']}\n"
        f"⚖️ Osishdan himoya qilish: {u['ovoz_himoya']}\n"
        f"⛑ Qotildan himoya: {u['qotil_himoya']}\n"
        f"🔫 Miltiq: {u['miltiq']}\n"
        f"💊 Doridan himoya: {u['dori_himoya']}\n"
        f"🎭 Maska: {u['maska']}\n"
        f"📦 Sirpanishdan himoya: {u['sirpanish_himoya']}\n"
        f"🔰 Geroydan himoya: {u['geroy_himoya']}\n\n"
        f"🎯 G‘alaba: {u['wins']}\n"
        f"🎲 Barcha o‘yinlar: {u['games']}\n\n"
        f"🃏 Faol rollar: <i>{u['active_role']}</i>\n\n"
        f"{NEWS_CHANNEL} kanalga obuna bo‘lsangiz sizga 2x mukofot beriladi!"
    )

# --- SHAXSIY CHAT BUYRUQLARI ---
@dp.message(Command("start"))
async def cmd_start(message: Message):
    u = await db.get_or_create_user(message.from_user.id, message.from_user.full_name)
    args = message.text.split()
    # Guruhdan "Qo'shilish" tugmasi bosilganda deep-link orqali keladi: /start join_<chat_id>
    if len(args) > 1 and args[1].startswith("join_"):
        chat_id = int(args[1].replace("join_", ""))
        game = games.get(chat_id)
        if not game or game["phase"] != "reg":
            return await message.answer("❌ Ro'yxatdan o'tish yakunlangan yoki o'yin topilmadi.")
        game["players"][message.from_user.id] = message.from_user.full_name
        await update_reg_message(chat_id)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Guruhga o'tish", url=game["invite_link"])]
        ])
        return await message.answer("Siz o'yinga muvaffaqiyatli qo'shildingiz!", reply_markup=kb)

    await message.answer(
        format_profile_text(u),
        parse_mode="HTML",
        reply_markup=profile_keyboard(u)
    )

@dp.message(Command("profile"))
async def cmd_profile(message: Message):
    u = await db.get_or_create_user(message.from_user.id, message.from_user.full_name)
    await message.answer(
        format_profile_text(u),
        parse_mode="HTML",
        reply_markup=profile_keyboard(u)
    )

# --- CALLBACKLAR (DO'KON VA HIMOYALARNI YOQISH/O'CHIRISH) ---
@dp.callback_query(F.data.startswith("toggle:"))
async def cb_toggle(call: CallbackQuery):
    key = call.data.split(":")[1]
    await db.toggle_item(call.from_user.id, key)
    u = await db.get_or_create_user(call.from_user.id, call.from_user.full_name)
    await call.message.edit_reply_markup(reply_markup=profile_keyboard(u))
    await call.answer("Holat o'zgartirildi!")

@dp.callback_query(F.data == "open_shop")
async def cb_shop(call: CallbackQuery):
    lines = ["<b>Nima sotib olamiz?</b>\n"]
    for name, _, _, desc in SHOP_ITEMS.values():
        lines.append(f"<b>{name}</b>\n{desc}\n")
    await call.message.edit_text("\n".join(lines), parse_mode="HTML", reply_markup=shop_keyboard())

@dp.callback_query(F.data.startswith("buy:"))
async def cb_buy(call: CallbackQuery):
    key = call.data.split(":")[1]
    name, price, cur, _ = SHOP_ITEMS[key]
    await db.get_or_create_user(call.from_user.id, call.from_user.full_name)
    ok, msg = await db.buy_item(call.from_user.id, key, price, cur)
    await call.answer(f"{name}: {msg}", show_alert=True)

@dp.callback_query(F.data == "back_profile")
async def cb_back(call: CallbackQuery):
    u = await db.get_or_create_user(call.from_user.id, call.from_user.full_name)
    await call.message.edit_text(
        format_profile_text(u),
        parse_mode="HTML",
        reply_markup=profile_keyboard(u)
    )

@dp.callback_query(F.data.startswith("info:"))
async def cb_info(call: CallbackQuery):
    await call.answer(call.data.split(":", 1)[1], show_alert=True)

# --- VALYUTA O'TKAZMALARI VA JUFTLIK (/give, /money, /para, /dpara) ---
@dp.message(Command("give"))
async def cmd_give(message: Message):
    if not message.reply_to_message:
        return await message.reply("Olmos yuborish uchun foydalanuvchi xabariga reply qilib `/give 10` yozing.")
    try:
        amount = int(message.text.split()[1])
    except (IndexError, ValueError):
        return await message.reply("Miqdorni kiriting. Masalan: `/give 5`")
    await db.get_or_create_user(message.from_user.id, message.from_user.full_name)
    await db.get_or_create_user(message.reply_to_message.from_user.id, message.reply_to_message.from_user.full_name)
    ok, msg = await db.transfer_currency(message.from_user.id, message.reply_to_message.from_user.id, amount, "diamond")
    await message.reply(f"💎 {msg}")

@dp.message(Command("money"))
async def cmd_money(message: Message):
    if not message.reply_to_message:
        return await message.reply("Dollar yuborish uchun foydalanuvchi xabariga reply qilib `/money 100` yozing.")
    try:
        amount = int(message.text.split()[1])
    except (IndexError, ValueError):
        return await message.reply("Miqdorni kiriting. Masalan: `/money 100`")
    await db.get_or_create_user(message.from_user.id, message.from_user.full_name)
    await db.get_or_create_user(message.reply_to_message.from_user.id, message.reply_to_message.from_user.full_name)
    ok, msg = await db.transfer_currency(message.from_user.id, message.reply_to_message.from_user.id, amount, "dollar")
    await message.reply(f"💵 {msg}")

@dp.message(Command("para"))
async def cmd_para(message: Message):
    if not message.reply_to_message:
        return await message.reply("Juftlik taklifi uchun reply qilib `/para` yozing.")
    target = message.reply_to_message.from_user
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="❤️ Qabul qilish", callback_data=f"para_ok:{message.from_user.id}:{target.id}"),
        InlineKeyboardButton(text="💔 Rad etish", callback_data=f"para_no:{target.id}")
    ]])
    await message.reply(f"💍 {target.full_name}, {message.from_user.full_name} sizga juftlik taklif qildi!", reply_markup=kb)

@dp.callback_query(F.data.startswith("para_ok:"))
async def cb_para_ok(call: CallbackQuery):
    _, u1, u2 = call.data.split(":")
    if call.from_user.id != int(u2):
        return await call.answer("Bu taklif sizga emas!", show_alert=True)
    await call.message.edit_text("🎉 Tabriklaymiz! Yangi juftlik yaratildi!")

@dp.callback_query(F.data.startswith("para_no:"))
async def cb_para_no(call: CallbackQuery):
    if call.from_user.id != int(call.data.split(":")[1]):
        return await call.answer("Bu taklif sizga emas!", show_alert=True)
    await call.message.edit_text("💔 Taklif rad etildi.")

@dp.message(Command("dpara"))
async def cmd_dpara(message: Message):
    await message.reply("💔 Juftligingiz o'chirildi.")

# --- GURUHDA O'YINNI BOSHLASH VA RO'YXATDAN O'TISH ---
async def update_reg_message(chat_id: int):
    game = games.get(chat_id)
    if not game:
        return
    players_list = ", ".join(
        f"<a href='tg://user?id={uid}'>{name}</a>" for uid, name in game["players"].items()
    ) or "Hozircha yo'q"
    text = (
        f"<b>Ro'yxatdan o'tish davom etmoqda!</b>\n"
        f"Ro'yxatdan o'tganlar:\n\n"
        f"{players_list}\n\n"
        f"Jami: {len(game['players'])} ta"
    )
    bot_info = await bot.get_me()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤵 Qo'shilish", url=f"https://t.me/{bot_info.username}?start=join_{chat_id}")]
    ])
    await bot.edit_message_text(text, chat_id=chat_id, message_id=game["reg_msg_id"], parse_mode="HTML", reply_markup=kb)

@dp.message(Command("game"))
async def cmd_game(message: Message):
    if message.chat.type == "private":
        return await message.answer("Bu buyruq faqat guruhlarda ishlaydi!")
    chat_id = message.chat.id
    if chat_id in games:
        return await message.answer("Guruhda allaqachon o'yin ketmoqda!")

    bot_info = await bot.get_me()
    invite = f"https://t.me/{message.chat.username}" if message.chat.username else "https://t.me/"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤵 Qo'shilish", url=f"https://t.me/{bot_info.username}?start=join_{chat_id}")]
    ])
    msg = await message.answer(
        "<b>Ro'yxatdan o'tish davom etmoqda!</b>\nRo'yxatdan o'tganlar:\n\nHozircha yo'q\n\nJami: 0 ta",
        parse_mode="HTML",
        reply_markup=kb
    )
    try:
        await bot.pin_chat_message(chat_id, msg.message_id)
    except Exception:
        pass

    games[chat_id] = {
        "players": {},
        "phase": "reg",
        "reg_msg_id": msg.message_id,
        "invite_link": invite,
        "roles": {},
        "alive": set(),
    }

@dp.message(Command("start_game"))
async def cmd_start_game(message: Message):
    chat_id = message.chat.id
    game = games.get(chat_id)
    if not game or game["phase"] != "reg":
        return
    if len(game["players"]) < 4:
        return await message.answer("❌ O'yin boshlash uchun kamida 4 ta o'yinchi kerak!")

    player_ids = list(game["players"].keys())
    random.shuffle(player_ids)

    # Rollar taqsimoti
    roles_pool = ["🕵️‍♂️ Komissar", "🤵🏻 Don", "👨‍⚕️ Doktor"] + ["👨🏼 Tinch aholi"] * (len(player_ids) - 3)
    for uid, role in zip(player_ids, roles_pool):
        game["roles"][uid] = role
        game["alive"].add(uid)
        try:
            await bot.send_message(uid, f"🎭 O'yin boshlandi! Sizning rolingiz: <b>{role}</b>", parse_mode="HTML")
        except Exception:
            pass

    game["phase"] = "night"
    await message.answer("🌃 <b>Tun tushdi!</b> Shahar uyquga ketdi. Faol rollar bot lichkasida harakatini tanlasin.", parse_mode="HTML")

@dp.message(Command("stop"))
async def cmd_stop(message: Message):
    if message.chat.id in games:
        del games[message.chat.id]
        await message.answer("🛑 O'yin to'xtatildi.")

async def main():
    await db.init_db()
    print("Mafia bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())