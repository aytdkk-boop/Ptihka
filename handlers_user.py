"""Пользовательские хендлеры с поддержкой слотов, парсинга писем и фонового опроса."""
import asyncio
import html
import logging
import re
import quopri
import base64

from aiogram.exceptions import TelegramBadRequest
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton

from db import db
from filters import has_mail, no_mail
from keyboards import (
    language_kb, main_menu, mailboxes_list_kb, inbox_kb, 
    message_view_kb, delete_confirm_kb
)
from locales import t
from mail_client import MailAuthError, MailError, mail_client

router = Router()
logger = logging.getLogger(__name__)

URL_REGEX = re.compile(r'https?://[^\s<>"]+')
CODE_REGEX = re.compile(r'\b\d{3}[- ]?\d{3}\b|\b\d{4,8}\b')

# Словарь фоновых задач: user_id -> asyncio.Task
_polling_tasks: dict[int, asyncio.Task] = {}


def _parse_body_for_ui(m: dict) -> tuple[str, str | None, str | None]:
    """Возвращает (очищенный_текст, найденный_код, найденная_ссылка)"""
    html_content = m.get("html")
    raw_text = m.get("text") or m.get("intro") or ""
    
    if html_content:
        if isinstance(html_content, list):
            html_content = " ".join(str(x) for x in html_content)
        body_clean = re.sub(r'<[^>]+>', ' ', str(html_content))
        body_clean = html.unescape(body_clean)
    else:
        if isinstance(raw_text, list):
            raw_text = " ".join(str(x) for x in raw_text)
        body_clean = str(raw_text)
        
        if "=" in body_clean:
            try:
                decoded_bytes = quopri.decodestring(body_clean.encode('utf-8', errors='ignore'))
                body_clean = decoded_bytes.decode('utf-8', errors='replace')
            except Exception as e:
                logger.warning(f"QP decode failed: {e}")
        elif len(body_clean) > 100 and " " not in body_clean:
            try:
                body_clean = base64.b64decode(body_clean).decode('utf-8', errors='replace')
            except Exception:
                pass

    body_clean = re.sub(r'\s+', ' ', body_clean).strip()
    
    found_link = None
    match = URL_REGEX.search(body_clean)
    if match:
        found_link = match.group(0).rstrip('.,;)')
        if len(found_link) > 200:
            found_link = None

    found_code = None
    match_code = CODE_REGEX.search(body_clean)
    if match_code:
        found_code = match_code.group(0)
        
    return body_clean, found_code, found_link


# ---------- /start, /help, /language ----------
@router.message(Command("start"))
async def cmd_start(message: Message, lang: str) -> None:
    if not message.from_user: return
    await db.ensure_user(message.from_user.id)
    await message.answer(t("start", lang), reply_markup=main_menu(lang))


@router.message(Command("help"))
async def cmd_help(message: Message, lang: str) -> None:
    await message.answer(t("help", lang))


@router.message(Command("language"))
async def cmd_language(message: Message, lang: str) -> None:
    await message.answer(t("choose_lang", lang), reply_markup=language_kb())


@router.callback_query(F.data.startswith("set_lang:"))
async def cb_set_lang(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.data or not callback.message: return
    new_lang = callback.data.split(":", 1)[1]
    if new_lang not in ("ru", "en"): return
    await db.set_lang(callback.from_user.id, new_lang)
    await callback.message.edit_text(t("choose_lang", new_lang), reply_markup=language_kb())
    await callback.message.answer(t("lang_changed", new_lang), reply_markup=main_menu(new_lang))
    await callback.answer()


# ---------- /newmail ----------
@router.message(Command("newmail"))
@router.message(F.text.in_(["📧 Получить почту", "📧 Get email"]))
async def cmd_newmail(message: Message, lang: str) -> None:
    if not message.from_user: return
    uid = message.from_user.id
    
    count = await db.count_mailboxes(uid)
    if count >= 5:
        await message.answer("❌ Достигнут лимит в 5 почт. Удалите одну из старых через кнопку «Удалить».")
        return
    
    msg = await message.answer("<b>⌛ Подождите пожалуйста, создаю почту...</b>")
    
    try:
        email, password, token, account_id = await mail_client.provision()
        await db.ensure_user(uid)
        await db.add_mailbox(uid, email, password, token, account_id)
    except MailError as e:
        logger.warning(f"provision failed for {uid}: {e}")
        await msg.edit_text(t("error_create", lang))
        return
        
    await asyncio.sleep(3.0)
    
    await msg.edit_text(
        f"<b>✅ Почта успешно создана!</b>\n\n"
        f"<b>✅ Почта доступна в разделе \"✅ Мои почты\"</b>"
    )
    _start_polling(uid, message.bot)


# ---------- /inbox ----------
@router.message(Command("inbox"))
@router.message(F.text.in_(["✅ Мои почты", "📬 Посмотреть письма", "📬 View messages"]))
async def cmd_inbox(message: Message, lang: str) -> None:
    if not message.from_user: return
    boxes = await db.get_mailboxes(message.from_user.id)
    if not boxes:
        await message.answer(t("no_mail", lang))
        return
        
    counts = []
    for b in boxes:
        c = await db.count_saved_messages(b["id"])
        counts.append(c)

    total_boxes = len(boxes)

    await message.answer(
        f"<b>Выберите почту</b>\n\n<b>🕒 Всего почт:</b> {total_boxes}",
        reply_markup=mailboxes_list_kb(boxes, lang, counts=counts)
    )


@router.callback_query(F.data == "menu_back")
async def cb_menu_back(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.message: return
    await callback.message.edit_text(t("start", lang), reply_markup=None)
    await callback.answer()


@router.callback_query(F.data.startswith("sel_mailbox:"))
async def cb_select_mailbox(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.data or not callback.message: return
    idx = int(callback.data.split(":")[1])
    boxes = await db.get_mailboxes(callback.from_user.id)
    if idx >= len(boxes):
        await callback.answer("Почта не найдена", show_alert=True)
        return
    
    box = boxes[idx]
    await db.set_active_mailbox(callback.from_user.id, box["id"])
    await _show_inbox_page(callback, box, page=1, lang=lang)


async def _show_inbox_page(callback: CallbackQuery, box: dict, page: int, lang: str) -> None:
    try:
        msgs = await mail_client.get_messages(box["token"], page=page)
        for m in msgs:
            await db.save_message(
                box["id"], box["user_id"], m.get("id"), 
                m.get("from", {}).get("address", "?"), 
                m.get("subject", "—"), 
                str(m.get("text") or m.get("intro") or ""), 
                m.get("createdAt", "—")
            )
    except MailError:
        msgs = []
        
    if not msgs:
        try:
            await callback.message.edit_text(
                f"<b>📬 Входящие для :</b> {box['email']}\n\n<b>Писем :</b> 0",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh:1")],
                    [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu_back")]
                ])
            )
        except Exception:
            pass # Игнорируем ошибку "message is not modified"
        return

    text = f"<b>📬 Входящие для :</b> {box['email']}\n\n<b>Писем :</b> {len(msgs)}"
    try:
        await callback.message.edit_text(text, reply_markup=inbox_kb(msgs, page, lang))
    except Exception:
        pass # Игнорируем ошибку "message is not modified"
    await callback.answer()


# ---------- Просмотр письма ----------
@router.callback_query(F.data.startswith("view:"))
async def cb_view(callback: CallbackQuery, lang: str) -> None:
    if not callback.from_user or not callback.data or not callback.message: return
    _, mid, page_s = callback.data.split(":", 2)
    page = int(page_s)
    
    box = await db.get_active_mailbox(callback.from_user.id)
    if not box:
        await callback.answer("Почта не активна", show_alert=True)
        return
        
    try:
        m = await mail_client.get_message(mid, box["token"])
    except MailError:
        await callback.answer(t("error_messages", lang), show_alert=True)
        return
        
    body_clean, code, link = _parse_body_for_ui(m)
    
    subject = html.escape(m.get("subject") or "—")
    sender = html.escape(m.get("from", {}).get("address") or "—")
    date_raw = m.get("createdAt", "01.01.2000")
    date = date_raw.split("T")[0] if "T" in date_raw else date_raw
    
    text = (
        f"<b>📧 Письмо</b>\n\n"
        f"<b>От :</b> {sender}\n"
        f"<b>Тема :</b> {subject}\n"
        f"<b>Дата :</b> {date}\n\n"
    )
    
    if link:
        text += f"<b>Ссылка для подтверждения регистрации :</b> <a href='{link}'>Ссылка</a>\n\n"
    if code:
        text += f"<b>Ваш код подтверждения :</b> <code>{code}</code>\n\n"
        
    if not code and not link:
        safe_body = html.escape(body_clean[:3500]) + ("…" if len(body_clean) > 3500 else "")
        text += f"<b>Текст письма:</b>\n<pre>{safe_body}</pre>"
        
    await callback.message.edit_text(
        text, 
        reply_markup=message_view_kb(page, lang, code=code, link=link),
        disable_web_page_preview=True
    )
    await callback.answer()


# ---------- Навигация и обновление ----------
@router.callback_query(F.data.startswith("page:"))
async def cb_page_nav(callback: CallbackQuery, lang: str):
    if not callback.from_user or not callback.data or not callback.message: return
    arg = callback.data.split(":")[1]
    
    if arg == "noop":
        await callback.answer()
        return
        
    if arg == "back_to_main":
        await callback.message.edit_text("Главное меню", reply_markup=None)
        await callback.answer()
        return
        
    page = int(arg)
    box = await db.get_active_mailbox(callback.from_user.id)
    if box:
        await _show_inbox_page(callback, box, page, lang)


@router.callback_query(F.data.startswith("refresh:"))
async def cb_refresh(callback: CallbackQuery, lang: str):
    if not callback.from_user or not callback.data or not callback.message: return
    page = int(callback.data.split(":")[1])
    box = await db.get_active_mailbox(callback.from_user.id)
    if box:
        await _show_inbox_page(callback, box, page, lang)
    else:
        await callback.answer("Нет активной почты", show_alert=True)


# ---------- Удаление ----------
@router.message(Command("delete"))
@router.message(F.text.in_(["🗑️ Удалить", "🗑️ Delete"]))
async def cmd_delete(message: Message, lang: str) -> None:
    if not message.from_user: return
    boxes = await db.get_mailboxes(message.from_user.id)
    if not boxes:
        await message.answer(t("no_mail_delete", lang))
        return
        
    counts = []
    for b in boxes:
        c = await db.count_saved_messages(b["id"])
        counts.append(c)

    await message.answer(
        "<b>Выберите почту</b>",
        reply_markup=mailboxes_list_kb(boxes, lang, counts=counts, action="del_ask")
    )


@router.callback_query(F.data.startswith("del_ask:"))
async def cb_del_ask(callback: CallbackQuery, lang: str):
    if not callback.from_user or not callback.data or not callback.message: return
    idx = int(callback.data.split(":")[1])
    boxes = await db.get_mailboxes(callback.from_user.id)
    if idx >= len(boxes):
        await callback.answer("Не найдено", show_alert=True)
        return
    
    box = boxes[idx]
    await callback.message.edit_text(
        "<b>Вы действительно хотите удалить эту почту?</b>\n\n"
        "<b>После удаления почты вы навсегда потеряете к этой почте доступ, а также вместе с ней удалятся все письма</b>",
        reply_markup=delete_confirm_kb(idx, lang)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("del_yes:"))
async def cb_del_yes(callback: CallbackQuery, lang: str):
    if not callback.from_user or not callback.data: return
    idx = int(callback.data.split(":")[1])
    box = await db.get_mailbox_by_index(callback.from_user.id, idx)
    if not box:
        await callback.answer("Не найдено", show_alert=True)
        return
        
    await mail_client.delete_account(box["account_id"], box["token"])
    await db.delete_saved_messages(box["id"])
    await db.delete_mailbox(box["id"])
    
    await callback.message.edit_text("✅ Почта удалена.")
    await callback.answer()


# ---------- Фоновый опрос ----------
def _start_polling(user_id: int, bot_instance):
    if user_id in _polling_tasks and not _polling_tasks[user_id].done():
        return
        
    async def _poll_loop():
        while True:
            await asyncio.sleep(15)
            box = await db.get_active_mailbox(user_id)
            if not box:
                break
            
            try:
                msgs = await mail_client.get_messages(box["token"], page=1)
                for m in msgs:
                    is_new = await db.save_message(
                        box["id"], user_id, m.get("id"), 
                        m.get("from", {}).get("address", "?"), 
                        m.get("subject", "—"), 
                        str(m.get("text") or m.get("intro") or ""), 
                        m.get("createdAt", "—")
                    )
                    if is_new:
                        await bot_instance.send_message(
                            user_id,
                            f"📩 <b>Новое письмо!</b>\n\nОт: {m.get('from', {}).get('address', '?')}\nТема: {m.get('subject', '—')}\n\nОткрой /inbox чтобы посмотреть."
                        )
            except Exception as e:
                logger.error(f"Poll error for {user_id}: {e}")
                
    _polling_tasks[user_id] = asyncio.create_task(_poll_loop())