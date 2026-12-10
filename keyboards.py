"""Все клавиатуры: reply + inline."""
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup,
)
from config import ADMIN_IDS
from locales import t


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_get_mail", lang)),
             KeyboardButton(text="✅ Мои почты")],
            [KeyboardButton(text=t("btn_delete", lang))],
        ],
        resize_keyboard=True,
    )


def admin_menu(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📤 Рассылка")],
            [KeyboardButton(text="🚫 Бан"), KeyboardButton(text="🏠 В меню")],
        ],
        resize_keyboard=True,
    )


def language_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="set_lang:ru")],
        [InlineKeyboardButton(text="🇬🇧 English", callback_data="set_lang:en")],
    ])


def mailboxes_list_kb(mailboxes: list[dict], lang: str, counts: list[int] = None, action: str = "sel_mailbox") -> InlineKeyboardMarkup:
    rows = []
    for i, box in enumerate(mailboxes):
        c = counts[i] if counts and i < len(counts) else 0
        rows.append([InlineKeyboardButton(
            text=f"📧 {box['email']} ({c})",
            callback_data=f"{action}:{i}"
        )])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def inbox_kb(messages: list[dict], page: int, lang: str) -> InlineKeyboardMarkup:
    rows = []
    for m in messages:
        mid = m.get("id", "")
        subj = m.get("subject") or "Без темы"
        label = f"📧 {subj[:30]}" if len(subj) <= 30 else f"📧 {subj[:29]}…"
        rows.append([InlineKeyboardButton(
            text=label, callback_data=f"view:{mid}:{page}"
        )])
    
    nav = []
    nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"page:{page-1}" if page > 1 else "page:noop"))
    nav.append(InlineKeyboardButton(text=f"[{page}]", callback_data="page:noop"))
    nav.append(InlineKeyboardButton(text="➡️", callback_data=f"page:{page+1}"))
    
    rows.append(nav)
    rows.append([
        InlineKeyboardButton(text="🔄 Обновить", callback_data=f"refresh:{page}"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="menu_back")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def message_view_kb(page: int, lang: str, code: str = None, link: str = None) -> InlineKeyboardMarkup:
    rows = []
    if code:
        rows.append([InlineKeyboardButton(
            text="Скопировать код",
            copy_text={"text": code}
        )])
    if link:
        rows.append([InlineKeyboardButton(text="🔗 Перейти по ссылке", url=link)])
    
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page:{page}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def delete_confirm_kb(box_idx: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Да", callback_data=f"del_yes:{box_idx}"),
            InlineKeyboardButton(text="Нет", callback_data="menu_back"),
        ]
    ])