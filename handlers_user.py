"""Пользовательские хендлеры."""
import html
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from db import db
from filters import has_mail, no_mail
from keyboards import (
    confirm_kb, inbox_kb, language_kb, main_menu, message_kb,
)
from locales import t
from mail_client import MailAuthError, MailError, mail_client

router = Router()
logger = logging.getLogger(__name__)


async def _require_user(message: Message) -> int | None:
    if not message.from_user:
        await message.answer(t("error_user", "ru"))
        return None
    return message.from_user.id


# ---------- /start, /help, /language ----------
@router.message(Command("start"))
async def cmd_start(message: Message, lang: str) -> None:
    uid = await _require_user(message)
    if uid is None:
        return
    await db.ensure_user(uid)
    await message.answer(t("start", lang), reply_markup=main_menu(lang))


@router.message(Command("help"))
async def cmd_help(message: Message, lang: str) -> None:
    await message.answer(t("help", lang))


@router.message(Command("language"))
async def cmd_language(message: Message, lang: str) -> None:
    await message.answer(t("choose_lang", lang), reply_markup=language_kb())


@router.callback_query(F.data.startswith("set_lang:"))
async def cb_set_lang(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data:
        await callback.answer(t("error_user", "ru"))
        return
    new_lang = callback.data.split(":", 1)[1]
    if new_lang not in ("ru", "en"):
        await callback.answer(t("error", "ru"))
        return
    await db.set_lang(callback.from_user.id, new_lang)
    if callback.message:
        await callback.message.edit_text(t("choose_lang", new_lang), reply_markup=language_kb())
        await callback.message.answer(t("lang_changed", new_lang), reply_markup=main_menu(new_lang))
    await callback.answer()


# ---------- /newmail ----------
@router.message(Command("newmail"))
@router.message(F.text.in_(["📧 Получить почту", "📧 Get email"]))
async def cmd_newmail(message: Message, lang: str) -> None:
    uid = await _require_user(message)
    if uid is None:
        return
    user = await db.get_user(uid)
    if user and user.get("email"):
        await message.answer(
            t("mail_exists", lang, email=html.escape(user["email"])),
            reply_markup=confirm_kb("new", lang),
        )
        return
    await _do_create(message, uid, lang)


async def _do_create(message: Message, uid: int, lang: str) -> None:
    await message.answer(t("mail_creating", lang))
    try:
        email, password, token, account_id = await mail_client.provision()
    except MailError as e:
        logger.warning(f"provision failed for {uid}: {e}")
        await message.answer(t("error_create", lang))
        return
    await db.ensure_user(uid)
    await db.update_email_data(
        uid, email=email, password=password, token=token, account_id=account_id
    )
    await message.answer(
        t("mail_created", lang, email=html.escape(email)), reply_markup=main_menu(lang)
    )


@router.callback_query(F.data == "confirm:new")
async def cb_confirm_new(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    await callback.message.edit_reply_markup(reply_markup=None)
    await db.clear_email_data(callback.from_user.id)
    await _do_create(callback.message, callback.from_user.id, lang)
    await callback.answer()


@router.callback_query(F.data == "confirm:cancel")
async def cb_cancel(callback: CallbackQuery, lang: str) -> None:
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(t("cancel", lang))
    await callback.answer()


# ---------- /inbox ----------
@router.message(Command("inbox"))
@router.message(F.text.in_(["📬 Посмотреть письма", "📬 View messages"]))
@router.message(has_mail)
async def cmd_inbox(message: Message, lang: str) -> None:
    await _show_inbox(message, lang, page=1)


async def _show_inbox(message: Message, lang: str, page: int) -> None:
    if not message.from_user:
        return
    user = await db.get_user(message.from_user.id)
    if not user or not user.get("email"):
        await message.answer(t("no_mail", lang))
        return
    await message.answer(t("inbox_checking", lang))
    try:
        msgs = await mail_client.get_messages(user["token"], page=page)
    except MailAuthError:
        await message.answer(t("error_auth", lang))
        return
    except MailError:
        await message.answer(t("error_messages", lang))
        return
    if not msgs:
        await message.answer(
            t("inbox_empty", lang, email=html.escape(user["email"]))
            if page == 1 else t("error_messages", lang)
        )
        return
    text = (
        t("inbox_list", lang, email=html.escape(user["email"]), count=len(msgs))
        if page == 1
        else t("inbox_more", lang, email=html.escape(user["email"]), page=page, count=len(msgs))
    )
    await message.answer(text, reply_markup=inbox_kb(msgs, page, lang))


@router.callback_query(F.data.startswith("page:"))
async def cb_page(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        await callback.answer()
        return
    page = int(callback.data.split(":", 1)[1])
    user = await db.get_user(callback.from_user.id)
    if not user or not user.get("email"):
        await callback.answer(t("no_mail", lang), show_alert=True)
        return
    try:
        msgs = await mail_client.get_messages(user["token"], page=page)
    except MailError:
        await callback.answer(t("error_messages", lang), show_alert=True)
        return
    if not msgs:
        if page == 1:
            await callback.message.edit_text(
                t("inbox_empty", lang, email=html.escape(user["email"]))
            )
        else:
            await callback.answer(t("error_messages", lang), show_alert=True)
        return
    text = (
        t("inbox_list", lang, email=html.escape(user["email"]), count=len(msgs))
        if page == 1
        else t("inbox_more", lang, email=html.escape(user["email"]), page=page, count=len(msgs))
    )
    await callback.message.edit_text(text, reply_markup=inbox_kb(msgs, page, lang))
    await callback.answer()


@router.callback_query(F.data.startswith("view:"))
async def cb_view(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.data or not callback.message:
        await callback.answer()
        return
    _, mid, page_s = callback.data.split(":", 2)
    page = int(page_s)
    user = await db.get_user(callback.from_user.id)
    if not user or not user.get("email"):
        await callback.answer(t("no_mail", lang), show_alert=True)
        return
    try:
        m = await mail_client.get_message(mid, user["token"])
    except MailError:
        await callback.answer(t("error_messages", lang), show_alert=True)
        return
    subject = html.escape(m.get("subject") or "—")
    sender = html.escape(m.get("from", {}).get("address") or "—")
    date = html.escape(m.get("createdAt") or "—")
    body_raw = m.get("text") or m.get("intro") or ""
    body = html.escape(body_raw[:3500]) + ("…" if len(body_raw) > 3500 else "")
    if body:
        text = t("mail_view", lang, sender=sender, subject=subject, date=date, body=body)
    else:
        text = t("mail_view_no_body", lang, sender=sender, subject=subject, date=date)
    await callback.message.edit_text(text, reply_markup=message_kb(page, lang))
    await callback.answer()


# ---------- /delete ----------
@router.message(Command("delete"))
@router.message(F.text.in_(["🗑️ Удалить", "🗑️ Delete"]))
@router.message(has_mail)
async def cmd_delete(message: Message, lang: str) -> None:
    if not message.from_user:
        return
    user = await db.get_user(message.from_user.id)
    if not user or not user.get("email"):
        await message.answer(t("no_mail_delete", lang))
        return
    await message.answer(
        t("mail_delete_confirm", lang, email=html.escape(user["email"])),
        reply_markup=confirm_kb("delete", lang),
    )


@router.callback_query(F.data == "confirm:delete")
async def cb_confirm_delete(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    user = await db.get_user(callback.from_user.id)
    if not user or not user.get("email"):
        await callback.answer(t("no_mail_delete", lang), show_alert=True)
        return
    ok = await mail_client.delete_account(user.get("account_id") or "", user["token"])
    await db.clear_email_data(callback.from_user.id)
    await callback.message.edit_reply_markup(reply_markup=None)
    if ok:
        await callback.message.answer(t("mail_deleted", lang, email=html.escape(user["email"])))
    else:
        await callback.message.answer(t("error_delete", lang))
    await callback.answer()


# ---------- no-mail fallbacks ----------
@router.message(Command("inbox"), no_mail)
async def inbox_no_mail(message: Message, lang: str) -> None:
    await message.answer(t("no_mail", lang))


@router.message(Command("delete"), no_mail)
async def delete_no_mail(message: Message, lang: str) -> None:
    await message.answer(t("no_mail_delete", lang))


# ---------- fallback ----------
@router.message(F.text & ~F.text.startswith("/"))
async def unknown_text(message: Message, lang: str) -> None:
    await message.answer(t("unknown", lang), reply_markup=main_menu(lang))