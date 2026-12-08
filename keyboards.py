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
             KeyboardButton(text=t("btn_view_mails", lang))],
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


def confirm_kb(action: str, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("btn_yes", lang), callback_data=f"confirm:{action}"),
        InlineKeyboardButton(text=t("btn_no", lang), callback_data="confirm:cancel"),
    ]])


def inbox_kb(messages: list[dict], page: int, lang: str) -> InlineKeyboardMarkup:
    rows = []
    for m in messages:
        mid = m.get("id", "")
        subj = m.get("subject") or t("inbox_empty", lang).split(".")[0]
        sender = m.get("from", {}).get("address", "?")
        label = f"📧 {subj[:28]}" if len(subj) <= 28 else f"📧 {subj[:27]}…"
        rows.append([InlineKeyboardButton(
            text=label, callback_data=f"view:{mid}:{page}"
        )])
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text=t("btn_prev", lang), callback_data=f"page:{page-1}"))
    nav.append(InlineKeyboardButton(text=t("btn_refresh", lang), callback_data=f"page:{page}"))
    nav.append(InlineKeyboardButton(text=t("btn_next", lang), callback_data=f"page:{page+1}"))
    rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def message_kb(page: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("btn_back", lang), callback_data=f"page:{page}"),
    ]])