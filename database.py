import aiosqlite
from config import DB_PATH

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                grade INTEGER DEFAULT 8
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                task TEXT,
                answer TEXT,
                method TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def get_grade(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT grade FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else 8

async def set_grade(user_id: int, grade: int):
    if grade not in (7, 8, 9):
        raise ValueError("Класс должен быть 7, 8 или 9")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users (user_id, grade) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET grade = excluded.grade
        """, (user_id, grade))
        await db.commit()

async def save_history(user_id: int, task: str, answer: str, method: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO history (user_id, task, answer, method) "
            "VALUES (?, ?, ?, ?)",
            (user_id, task, answer, method),
        )
        await db.commit()

async def get_history(user_id: int, limit: int = 10):
    limit = max(1, min(int(limit), 50))
    async with aiosqlite.connect(DB_PATH) as db:
        # Тут мы забираем created_at (дату)
        async with db.execute(
            "SELECT task, answer, method, created_at FROM history "
            "WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ) as cur:
            return await cur.fetchall()
