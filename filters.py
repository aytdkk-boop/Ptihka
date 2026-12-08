"""Фильтры aiogram 3."""
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import ADMIN_IDS
from db import db


class IsAdmin(BaseFilter):
    async def __call__(self, event: TelegramObject) -> bool:
        u = getattr(event, "from_user", None)
        return bool(u and u.id in ADMIN_IDS)


class HasMail(BaseFilter):
    async def __call__(self, event: TelegramObject) -> bool:
        u = getattr(event, "from_user", None)
        if not u:
            return False
        user = await db.get_user(u.id)
        return bool(user and user.get("email") and user.get("token"))


class NoMail(BaseFilter):
    async def __call__(self, event: TelegramObject) -> bool:
        u = getattr(event, "from_user", None)
        if not u:
            return False
        user = await db.get_user(u.id)
        return not (user and user.get("email") and user.get("token"))


is_admin = IsAdmin()
has_mail = HasMail()
no_mail = NoMail()