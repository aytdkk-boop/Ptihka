"""Все middleware в одном файле: троттлинг, язык, бан."""
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import config
from db import db
from locales import t


class ThrottlingMiddleware(BaseMiddleware):
    """Работает и на message, и на callback_query. Лимит на пользователя."""

    def __init__(self, rate: float) -> None:
        self.rate = rate
        self._last: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        u = getattr(event, "from_user", None)
        if not u:
            return await handler(event, data)
        now = time.monotonic()
        last = self._last.get(u.id, 0.0)
        if now - last < self.rate:
            wait = self.rate - (now - last)
            lang = data.get("lang", config.default_lang)
            msg = t("throttled", lang, sec=wait)
            if isinstance(event, Message):
                await event.answer(msg)
            elif isinstance(event, CallbackQuery):
                await event.answer(msg, show_alert=False)
            return
        self._last[u.id] = now
        if len(self._last) > 5000:
            cutoff = now - 3600
            self._last = {k: v for k, v in self._last.items() if v > cutoff}
        return await handler(event, data)


class LanguageMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u:
            data["lang"] = await db.get_lang(u.id)
        else:
            data["lang"] = config.default_lang
        return await handler(event, data)


class BanMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if not u:
            return await handler(event, data)
        if u.id in config.admin_ids:
            return await handler(event, data)
        if await db.is_banned(u.id):
            lang = data.get("lang", config.default_lang)
            msg = t("banned", lang)
            if isinstance(event, Message):
                await event.answer(msg)
            elif isinstance(event, CallbackQuery):
                await event.answer(msg, show_alert=True)
            return
        return await handler(event, data)