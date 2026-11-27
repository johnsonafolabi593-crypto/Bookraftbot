import asyncpg
from config import DATABASE_URL
from models import UserProfile

_pool: asyncpg.Pool | None = None

async def init_pool():
    global _pool
    _pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)

async def close_pool():
    if _pool:
        await _pool.close()

async def create_schema():
    async with _pool.acquire() as c:
        await c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            language TEXT DEFAULT 'en',
            genres TEXT[] DEFAULT '{}',
            purpose TEXT DEFAULT '',
            fiction_pref TEXT DEFAULT 'both',
            experience TEXT DEFAULT 'intermediate',
            length TEXT DEFAULT 'medium',
            authors TEXT[] DEFAULT '{}',
            goal TEXT DEFAULT '',
            book_language TEXT DEFAULT 'english',
            avoid TEXT[] DEFAULT '{}',
            daily_opt_in BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS reading_list (
            id SERIAL PRIMARY KEY,
            user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
            book_id INTEGER NOT NULL,
            added_at TIMESTAMPTZ DEFAULT NOW(),
            UNIQUE(user_id, book_id)
        );
        CREATE TABLE IF NOT EXISTS history (
            id SERIAL PRIMARY KEY,
            user_id BIGINT REFERENCES users(user_id) ON DELETE CASCADE,
            book_id INTEGER NOT NULL,
            shown_at TIMESTAMPTZ DEFAULT NOW()
        );
        CREATE INDEX IF NOT EXISTS idx_history_user ON history(user_id, shown_at DESC);
        """)

async def ensure_user(user_id: int):
    async with _pool.acquire() as c:
        await c.execute(
            "INSERT INTO users(user_id) VALUES($1) ON CONFLICT (user_id) DO NOTHING",
            user_id,
        )

async def get_profile(user_id: int) -> UserProfile:
    async with _pool.acquire() as c:
        row = await c.fetchrow("SELECT * FROM users WHERE user_id=$1", user_id)
    if not row:
        return UserProfile(user_id=user_id)
    return UserProfile(
        user_id=row["user_id"],
        language=row["language"] or "en",
        genres=list(row["genres"] or []),
        purpose=row["purpose"] or "",
        fiction_pref=row["fiction_pref"] or "both",
        experience=row["experience"] or "intermediate",
        length=row["length"] or "medium",
        authors=list(row["authors"] or []),
        goal=row["goal"] or "",
        book_language=row["book_language"] or "english",
        avoid=list(row["avoid"] or []),
        daily_opt_in=row["daily_opt_in"],
    )

async def save_profile(p: UserProfile):
    async with _pool.acquire() as c:
        await c.execute("""
        INSERT INTO users(user_id, language, genres, purpose, fiction_pref, experience,
                          length, authors, goal, book_language, avoid, daily_opt_in)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
        ON CONFLICT(user_id) DO UPDATE SET
            language=EXCLUDED.language, genres=EXCLUDED.genres, purpose=EXCLUDED.purpose,
            fiction_pref=EXCLUDED.fiction_pref, experience=EXCLUDED.experience,
            length=EXCLUDED.length, authors=EXCLUDED.authors, goal=EXCLUDED.goal,
            book_language=EXCLUDED.book_language, avoid=EXCLUDED.avoid,
            daily_opt_in=EXCLUDED.daily_opt_in
        """, p.user_id, p.language, p.genres, p.purpose, p.fiction_pref, p.experience,
             p.length, p.authors, p.goal, p.book_language, p.avoid, p.daily_opt_in)

async def set_language(user_id: int, lang: str):
    async with _pool.acquire() as c:
        await c.execute("UPDATE users SET language=$1 WHERE user_id=$2", lang, user_id)

async def set_daily(user_id: int, enabled: bool):
    async with _pool.acquire() as c:
        await c.execute("UPDATE users SET daily_opt_in=$1 WHERE user_id=$2", enabled, user_id)

async def add_to_list(user_id: int, book_id: int) -> bool:
    async with _pool.acquire() as c:
        try:
            await c.execute(
                "INSERT INTO reading_list(user_id, book_id) VALUES($1,$2)",
                user_id, book_id,
            )
            return True
        except asyncpg.UniqueViolationError:
            return False

async def remove_from_list(user_id: int, book_id: int):
    async with _pool.acquire() as c:
        await c.execute("DELETE FROM reading_list WHERE user_id=$1 AND book_id=$2", user_id, book_id)

async def get_reading_list(user_id: int):
    async with _pool.acquire() as c:
        rows = await c.fetch(
            "SELECT book_id FROM reading_list WHERE user_id=$1 ORDER BY added_at DESC",
            user_id,
        )
    return [r["book_id"] for r in rows]

async def add_history(user_id: int, book_ids: list[int]):
    if not book_ids:
        return
    async with _pool.acquire() as c:
        await c.executemany(
            "INSERT INTO history(user_id, book_id) VALUES($1,$2)",
            [(user_id, b) for b in book_ids],
        )

async def get_history(user_id: int, limit: int = 10):
    async with _pool.acquire() as c:
        rows = await c.fetch(
            "SELECT book_id FROM history WHERE user_id=$1 ORDER BY shown_at DESC LIMIT $2",
            user_id, limit,
        )
    return [r["book_id"] for r in rows]

async def users_with_daily():
    async with _pool.acquire() as c:
        rows = await c.fetch("SELECT user_id FROM users WHERE daily_opt_in=TRUE")
    return [r["user_id"] for r in rows]
