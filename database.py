import aiosqlite

DB_NAME = "mafia_bot.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                dollar INTEGER DEFAULT 500,
                diamond INTEGER DEFAULT 10,
                gold INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                games INTEGER DEFAULT 0,
                partner_id INTEGER DEFAULT NULL,
                active_role TEXT DEFAULT 'Yo‘q',
                himoya INTEGER DEFAULT 0,
                hujjat INTEGER DEFAULT 0,
                ovoz_himoya INTEGER DEFAULT 0,
                qotil_himoya INTEGER DEFAULT 0,
                miltiq INTEGER DEFAULT 0,
                dori_himoya INTEGER DEFAULT 0,
                maska INTEGER DEFAULT 0,
                sirpanish_himoya INTEGER DEFAULT 0,
                geroy_himoya INTEGER DEFAULT 0,
                geroy INTEGER DEFAULT 0,
                use_himoya INTEGER DEFAULT 1,
                use_hujjat INTEGER DEFAULT 1,
                use_ovoz_himoya INTEGER DEFAULT 1,
                use_dori_himoya INTEGER DEFAULT 1,
                use_maska INTEGER DEFAULT 1,
                use_qotil_himoya INTEGER DEFAULT 1,
                use_sirpanish_himoya INTEGER DEFAULT 1,
                use_geroy_himoya INTEGER DEFAULT 1
            )
        """)
        await db.commit()

async def get_or_create_user(user_id: int, full_name: str):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()
        if not row:
            await db.execute(
                "INSERT INTO users (user_id, full_name) VALUES (?, ?)",
                (user_id, full_name)
            )
            await db.commit()
            cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = await cur.fetchone()
        else:
            await db.execute("UPDATE users SET full_name = ? WHERE user_id = ?", (full_name, user_id))
            await db.commit()
        return dict(row)

async def buy_item(user_id: int, item_key: str, price: int, currency: str):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = dict(await cur.fetchone())
        if user[currency] < price:
            return False, "Mablag' yetarli emas!"
        await db.execute(
            f"UPDATE users SET {currency} = {currency} - ?, {item_key} = {item_key} + 1 WHERE user_id = ?",
            (price, user_id)
        )
        await db.commit()
        return True, "Muvaffaqiyatli sotib olindi!"

async def toggle_item(user_id: int, item_key: str):
    col = f"use_{item_key}"
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(f"UPDATE users SET {col} = 1 - {col} WHERE user_id = ?", (user_id,))
        await db.commit()

async def transfer_currency(sender_id: int, receiver_id: int, amount: int, currency: str):
    if amount <= 0 or sender_id == receiver_id:
        return False, "Noto'g'ri miqdor yoki foydalanuvchi!"
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id = ?", (sender_id,))
        sender = await cur.fetchone()
        if not sender or sender[currency] < amount:
            return False, "Balansingizda yetarli mablag' yo'q!"
        await db.execute(f"UPDATE users SET {currency} = {currency} - ? WHERE user_id = ?", (amount, sender_id))
        await db.execute(f"UPDATE users SET {currency} = {currency} + ? WHERE user_id = ?", (amount, receiver_id))
        await db.commit()
        return True, "O'tkazma muvaffaqiyatli amalga oshirildi!"