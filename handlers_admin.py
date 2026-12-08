"""Админские хендлеры."""
import asyncio
import html
import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.types import Message

from config import ADMIN_IDS, config
from db import db
from filters import is_admin
from keyboards import admin_menu, main_menu
from locales import t

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("admin"), is_admin)
async def cmd_admin(message: Message, lang: str) -> None:
    await message.answer(t("admin_panel", lang), reply_markup=admin_menu(lang))


@router.message(Command("stats"), is_admin)
async def cmd_stats(message: Message, lang: str) -> None:
    s = await db.stats()
    await message.answer(t(
        "admin_stats", lang,
        total=s["total"], active=s["active"], banned=s["banned"],
        broadcasts=s["broadcasts"], now=datetime.now().strftime("%d.%m.%Y %H:%M"),
    ))


@router.message(Command("broadcast"), is_admin)
async def cmd_broadcast(message: Message, lang: str) -> None:
    if not message.text:
        await message.answer(t("admin_broadcast_usage", lang))
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(t("admin_broadcast_usage", lang))
        return
    text = parts[1]
    uids = await db.get_all_user_ids()
    if not uids:
        await message.answer(t("admin_broadcast_done", lang, sent=0, failed=0))
        return
    await message.answer(t("admin_broadcast_start", lang, count=len(uids)))
    sent = failed = 0
    for uid in uids:
        try:
            await message.bot.send_message(uid, text)
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after)
            try:
                await message.bot.send_message(uid, text)
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
        except Exception as e:
            logger.warning(f"broadcast to {uid} failed: {e}")
            failed += 1
        await asyncio.sleep(0.05)
    await db.log_broadcast(message.from_user.id, text, sent, failed)
    await message.answer(t("admin_broadcast_done", lang, sent=sent, failed=failed))


@router.message(Command("ban"), is_admin)
async def cmd_ban(message: Message, lang: str) -> None:
    uid = _parse_uid(message, lang)
    if uid is None:
        return
    if uid in ADMIN_IDS:
        await message.answer(t("admin_cant_ban_admin", lang))
        return
    if await db.is_banned(uid):
        await message.answer(t("admin_already_banned", lang, uid=uid))
        return
    await db.set_banned(uid, True)
    await message.answer(t("admin_banned", lang, uid=uid))


@router.message(Command("unban"), is_admin)
async def cmd_unban(message: Message, lang: str) -> None:
    uid = _parse_uid(message, lang)
    if uid is None:
        return
    if not await db.is_banned(uid):
        await message.answer(t("admin_not_banned", lang, uid=uid))
        return
    await db.set_banned(uid, False)
    await message.answer(t("admin_unbanned", lang, uid=uid))


def _parse_uid(message: Message, lang: str) -> int | None:
    if not message.text:
        return None
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return None
    try:
        return int(parts[1].strip())
    except ValueError:
        return None


# кнопки админ-меню
@router.message(F.text == "📊 Статистика", is_admin)
async def btn_stats(message: Message, lang: str) -> None:
    await cmd_stats(message, lang)


@router.message(F.text == "📤 Рассылка", is_admin)
async def btn_broadcast(message: Message, lang: str) -> None:
    await message.answer(t("admin_broadcast_usage", lang))


@router.message(F.text == "🚫 Бан", is_admin)
async def btn_ban(message: Message, lang: str) -> None:
    await message.answer(t("admin_ban_usage", lang))


@router.message(F.text == "🏠 В меню", is_admin)
async def btn_back(message: Message, lang: str) -> None:
    await message.answer(t("admin_back", lang), reply_markup=main_menu(lang))