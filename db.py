"""SQLite-хранилище. Асинхронно, без race, без файлового I/O в loop."""
import asyncio
import time
from typing import Any, Optional

import aiosqlite

from config import config


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        self._conn: Optional[aiosqlite.Connection] = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._conn.execute("PRAGMA synchronous=NORMAL")
        await self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                email       TEXT,
                password    TEXT,
                token       TEXT,
                account_id  TEXT,
                lang        TEXT NOT NULL DEFAULT 'ru',
                banned      INTEGER NOT NULL DEFAULT 0,
                created_at  INTEGER NOT NULL,
                updated_at  INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS broadcasts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id    INTEGER NOT NULL,
                text        TEXT NOT NULL,
                sent        INTEGER NOT NULL DEFAULT 0,
                failed      INTEGER NOT NULL DEFAULT 0,
                created_at  INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_users_banned ON users(banned);
        """)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    # ---------- users ----------
    async def get_user(self, user_id: int) -> Optional[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
        return dict(row) if row else None

    async def ensure_user(self, user_id: int) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, created_at, updated_at) "
                "VALUES (?, ?, ?) ON CONFLICT(user_id) DO NOTHING",
                (user_id, now, now),
            )
            await self._conn.commit()

    async def update_email_data(
        self, user_id: int, *, email: str, password: str, token: str, account_id: str
    ) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "UPDATE users SET email=?, password=?, token=?, account_id=?, "
                "updated_at=? WHERE user_id=?",
                (email, password, token, account_id, now, user_id),
            )
            await self._conn.commit()

    async def clear_email_data(self, user_id: int) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "UPDATE users SET email=NULL, password=NULL, token=NULL, "
                "account_id=NULL, updated_at=? WHERE user_id=?",
                (now, user_id),
            )
            await self._conn.commit()

    async def get_all_user_ids(self) -> list[int]:
        async with self._lock:
            async with self._conn.execute("SELECT user_id FROM users") as cur:
                rows = await cur.fetchall()
        return [r["user_id"] for r in rows]

    # ---------- lang ----------
    async def get_lang(self, user_id: int) -> str:
        async with self._lock:
            async with self._conn.execute(
                "SELECT lang FROM users WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
        return row["lang"] if row else config.default_lang

    async def set_lang(self, user_id: int, lang: str) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, lang, created_at, updated_at) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang, updated_at=excluded.updated_at",
                (user_id, lang, now, now),
            )
            await self._conn.commit()

    # ---------- ban ----------
    async def is_banned(self, user_id: int) -> bool:
        async with self._lock:
            async with self._conn.execute(
                "SELECT banned FROM users WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
        return bool(row and row["banned"])

    async def set_banned(self, user_id: int, value: bool) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, banned, created_at, updated_at) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET banned=excluded.banned, updated_at=excluded.updated_at",
                (user_id, 1 if value else 0, now, now),
            )
            await self._conn.commit()

    # ---------- stats ----------
    async def stats(self) -> dict[str, int]:
        async with self._lock:
            async with self._conn.execute("SELECT COUNT(*) c FROM users") as cur:
                total = (await cur.fetchone())["c"]
            async with self._conn.execute(
                "SELECT COUNT(*) c FROM users WHERE email IS NOT NULL"
            ) as cur:
                active = (await cur.fetchone())["c"]
            async with self._conn.execute(
                "SELECT COUNT(*) c FROM users WHERE banned=1"
            ) as cur:
                banned = (await cur.fetchone())["c"]
            async with self._conn.execute(
                "SELECT COUNT(*) c FROM broadcasts"
            ) as cur:
                broadcasts = (await cur.fetchone())["c"]
        return {
            "total": total,
            "active": active,
            "banned": banned,
            "broadcasts": broadcasts,
        }

    async def log_broadcast(self, admin_id: int, text: str, sent: int, failed: int) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO broadcasts (admin_id, text, sent, failed, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (admin_id, text, sent, failed, now),
            )
            await self._conn.commit()


db = Database(config.db_path)