"""SQLite-хранилище. Поддержка до 5 почт (слотов) на пользователя, сохранение писем."""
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
                lang        TEXT NOT NULL DEFAULT 'ru',
                banned      INTEGER NOT NULL DEFAULT 0,
                created_at  INTEGER NOT NULL,
                updated_at  INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS mailboxes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                email       TEXT NOT NULL,
                password    TEXT NOT NULL,
                token       TEXT NOT NULL,
                account_id  TEXT NOT NULL,
                is_active   INTEGER NOT NULL DEFAULT 0,
                created_at  INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS saved_messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                mailbox_id  INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                mail_id     TEXT NOT NULL,
                sender      TEXT,
                subject     TEXT,
                body        TEXT,
                created_at  TEXT,
                FOREIGN KEY (mailbox_id) REFERENCES mailboxes(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS broadcasts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id    INTEGER NOT NULL,
                text        TEXT NOT NULL,
                sent        INTEGER NOT NULL DEFAULT 0,
                failed      INTEGER NOT NULL DEFAULT 0,
                created_at  INTEGER NOT NULL
            );
        """)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    # ---------- users ----------
    async def get_user(self, user_id: int) -> Optional[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
        return dict(row) if row else None

    async def ensure_user(self, user_id: int) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, created_at, updated_at) VALUES (?, ?, ?) ON CONFLICT(user_id) DO NOTHING",
                (user_id, now, now),
            )
            await self._conn.commit()

    async def get_lang(self, user_id: int) -> str:
        async with self._lock:
            async with self._conn.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
        return row["lang"] if row else config.default_lang

    async def set_lang(self, user_id: int, lang: str) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, lang, created_at, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang, updated_at=excluded.updated_at",
                (user_id, lang, now, now),
            )
            await self._conn.commit()

    async def is_banned(self, user_id: int) -> bool:
        async with self._lock:
            async with self._conn.execute("SELECT banned FROM users WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
        return bool(row and row["banned"])

    async def set_banned(self, user_id: int, value: bool) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO users (user_id, banned, created_at, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET banned=excluded.banned, updated_at=excluded.updated_at",
                (user_id, 1 if value else 0, now, now),
            )
            await self._conn.commit()

    # ---------- mailboxes ----------
    async def get_mailboxes(self, user_id: int) -> list[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute(
                "SELECT * FROM mailboxes WHERE user_id = ? ORDER BY id ASC", (user_id,)
            ) as cur:
                rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def get_mailbox_by_index(self, user_id: int, index: int) -> Optional[dict[str, Any]]:
        boxes = await self.get_mailboxes(user_id)
        if 0 <= index < len(boxes):
            return boxes[index]
        return None

    async def add_mailbox(self, user_id: int, email: str, password: str, token: str, account_id: str) -> int:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute("UPDATE mailboxes SET is_active=0 WHERE user_id=?", (user_id,))
            cur = await self._conn.execute(
                "INSERT INTO mailboxes (user_id, email, password, token, account_id, is_active, created_at) "
                "VALUES (?, ?, ?, ?, ?, 1, ?)",
                (user_id, email, password, token, account_id, now),
            )
            await self._conn.commit()
            return cur.lastrowid

    async def set_active_mailbox(self, user_id: int, mailbox_id: int) -> None:
        async with self._lock:
            await self._conn.execute("UPDATE mailboxes SET is_active=0 WHERE user_id=?", (user_id,))
            await self._conn.execute(
                "UPDATE mailboxes SET is_active=1 WHERE id=? AND user_id=?", (mailbox_id, user_id)
            )
            await self._conn.commit()

    async def get_active_mailbox(self, user_id: int) -> Optional[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute(
                "SELECT * FROM mailboxes WHERE user_id = ? AND is_active = 1", (user_id,)
            ) as cur:
                row = await cur.fetchone()
        return dict(row) if row else None
        
    async def get_all_active_mailboxes(self) -> list[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute("SELECT * FROM mailboxes WHERE is_active = 1") as cur:
                rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def delete_mailbox(self, mailbox_id: int) -> None:
        async with self._lock:
            await self._conn.execute("DELETE FROM mailboxes WHERE id = ?", (mailbox_id,))
            await self._conn.commit()

    async def count_mailboxes(self, user_id: int) -> int:
        async with self._lock:
            async with self._conn.execute(
                "SELECT COUNT(*) c FROM mailboxes WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
        return row["c"]

    # ---------- saved messages ----------
    async def save_message(self, mailbox_id: int, user_id: int, mail_id: str,
                           sender: str, subject: str, body: str, created_at: str) -> bool:
        async with self._lock:
            async with self._conn.execute(
                "SELECT 1 FROM saved_messages WHERE mailbox_id=? AND mail_id=?", (mailbox_id, mail_id)
            ) as cur:
                if await cur.fetchone():
                    return False
            await self._conn.execute(
                "INSERT INTO saved_messages (mailbox_id, user_id, mail_id, sender, subject, body, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (mailbox_id, user_id, mail_id, sender, subject, body, created_at),
            )
            await self._conn.commit()
        return True

    async def get_saved_messages(self, mailbox_id: int) -> list[dict[str, Any]]:
        async with self._lock:
            async with self._conn.execute(
                "SELECT * FROM saved_messages WHERE mailbox_id = ? ORDER BY id DESC", (mailbox_id,)
            ) as cur:
                rows = await cur.fetchall()
        return [dict(r) for r in rows]
        
    async def count_saved_messages(self, mailbox_id: int) -> int:
        async with self._lock:
            async with self._conn.execute(
                "SELECT COUNT(*) c FROM saved_messages WHERE mailbox_id = ?", (mailbox_id,)
            ) as cur:
                row = await cur.fetchone()
        return row["c"]

    async def delete_saved_messages(self, mailbox_id: int) -> None:
        async with self._lock:
            await self._conn.execute("DELETE FROM saved_messages WHERE mailbox_id = ?", (mailbox_id,))
            await self._conn.commit()

    # ---------- stats & admin ----------
    async def stats(self) -> dict[str, int]:
        async with self._lock:
            async with self._conn.execute("SELECT COUNT(*) c FROM users") as cur:
                total = (await cur.fetchone())["c"]
            async with self._conn.execute("SELECT COUNT(*) c FROM mailboxes") as cur:
                active = (await cur.fetchone())["c"]
            async with self._conn.execute("SELECT COUNT(*) c FROM users WHERE banned=1") as cur:
                banned = (await cur.fetchone())["c"]
            async with self._conn.execute("SELECT COUNT(*) c FROM broadcasts") as cur:
                broadcasts = (await cur.fetchone())["c"]
        return {"total": total, "active": active, "banned": banned, "broadcasts": broadcasts}

    async def log_broadcast(self, admin_id: int, text: str, sent: int, failed: int) -> None:
        now = int(time.time())
        async with self._lock:
            await self._conn.execute(
                "INSERT INTO broadcasts (admin_id, text, sent, failed, created_at) VALUES (?, ?, ?, ?, ?)",
                (admin_id, text, sent, failed, now),
            )
            await self._conn.commit()

    async def get_all_user_ids(self) -> list[int]:
        async with self._lock:
            async with self._conn.execute("SELECT user_id FROM users") as cur:
                rows = await cur.fetchall()
        return [r["user_id"] for r in rows]

db = Database(config.db_path)