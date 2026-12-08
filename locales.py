"""Локализация: словари прямо в коде. Без внешних файлов."""
from typing import Any

LOCALES: dict[str, dict[str, str]] = {
    "ru": {
        "start": "🎉 <b>Добро пожаловать в бот временной почты!</b>\n\n"
                 "📧 Я создам временный email для регистрации на сайтах.\n\n"
                 "Используй кнопки ниже.",
        "help": "📖 <b>Помощь</b>\n\n"
                "🔹 <b>Получить почту</b> — новый временный email\n"
                "🔹 <b>Посмотреть письма</b> — входящие\n"
                "🔹 <b>Удалить</b> — удалить текущий email\n\n"
                "<b>Команды:</b>\n/start /help /newmail /inbox /delete /language",
        "choose_lang": "🌐 <b>Выберите язык / Choose language</b>",
        "lang_changed": "✅ Язык изменён на русский.",
        "mail_creating": "🔄 Создаю временную почту...",
        "mail_created": "✅ <b>Почта создана!</b>\n\n📧 <code>{email}</code>\n\n"
                        "Проверить входящие — /inbox",
        "mail_exists": "📧 У тебя уже есть почта: <code>{email}</code>\n\n"
                       "⚠️ Удалить её и создать новую? Все письма пропадут.",
        "mail_deleted": "✅ Почта <code>{email}</code> удалена.",
        "mail_delete_confirm": "📧 Удалить почту <code>{email}</code>?\n\n"
                               "⚠️ Все письма пропадут безвозвратно.",
        "no_mail": "❌ У тебя нет активной почты.\n\nСоздай через /newmail",
        "no_mail_delete": "❌ Нечего удалять — активной почты нет.",
        "inbox_checking": "🔄 Проверяю входящие...",
        "inbox_empty": "📭 <b>Входящие для {email}</b>\n\nПисем пока нет.",
        "inbox_list": "📬 <b>Входящие для {email}</b>\n\nПисем: {count}. Выбери:",
        "inbox_more": "📬 <b>Входящие для {email}</b> (стр. {page})\n\nПисем: {count}",
        "mail_view": "📧 <b>Письмо</b>\n\n<b>От:</b> {sender}\n<b>Тема:</b> {subject}\n"
                     "<b>Дата:</b> {date}\n\n📄 <b>Текст:</b>\n<pre>{body}</pre>",
        "mail_view_no_body": "📧 <b>Письмо</b>\n\n<b>От:</b> {sender}\n<b>Тема:</b> {subject}\n"
                             "<b>Дата:</b> {date}\n\n<i>Текст недоступен</i>",
        "btn_get_mail": "📧 Получить почту",
        "btn_view_mails": "📬 Посмотреть письма",
        "btn_delete": "🗑️ Удалить",
        "btn_yes": "✅ Да",
        "btn_no": "❌ Нет",
        "btn_refresh": "🔄 Обновить",
        "btn_back": "◀️ Назад",
        "btn_prev": "⬅️ Назад",
        "btn_next": "Вперёд ➡️",
        "btn_lang_ru": "🇷🇺 Русский",
        "btn_lang_en": "🇬🇧 English",
        "cancel": "✅ Отменено.",
        "error": "❌ Ошибка. Попробуй позже.",
        "error_user": "❌ Не удалось определить пользователя.",
        "error_connection": "❌ Сервер почты недоступен. Попробуй позже.",
        "error_create": "❌ Не удалось создать почту. Попробуй позже.",
        "error_auth": "❌ Ошибка авторизации. Создай почту заново.",
        "error_delete": "❌ Не удалось удалить почту на сервере. Локально очищено.",
        "error_messages": "❌ Не удалось получить письма. Попробуй позже.",
        "throttled": "⏳ Слишком часто. Подожди {sec:.1f} с.",
        "banned": "🚫 Ты заблокирован и не можешь использовать бота.",
        "admin_only": "🔐 Только для администраторов.",
        "admin_panel": "🔐 <b>Админ-панель</b>\n\nВыбери действие:",
        "admin_stats": "📊 <b>Статистика</b>\n\n"
                       "👥 Всего пользователей: {total}\n"
                       "📧 Активных почт: {active}\n"
                       "🚫 Забанено: {banned}\n"
                       "📤 Рассылок: {broadcasts}\n\n"
                       "📅 {now}",
        "admin_broadcast_usage": "📤 <b>Рассылка</b>\n\n"
                                 "Используй: <code>/broadcast текст</code>",
        "admin_ban_usage": "🚫 <b>Бан</b>\n\nИспользуй: <code>/ban user_id</code>",
        "admin_banned": "🚫 Пользователь {uid} забанен.",
        "admin_unbanned": "✅ Пользователь {uid} разбанен.",
        "admin_already_banned": "⚠️ {uid} уже забанен.",
        "admin_not_banned": "⚠️ {uid} не забанен.",
        "admin_cant_ban_admin": "❌ Нельзя банить администратора.",
        "admin_bad_uid": "❌ Неверный ID. Должно быть число.",
        "admin_broadcast_start": "📤 Рассылка для {count} пользователей...",
        "admin_broadcast_done": "✅ <b>Рассылка завершена</b>\n\n"
                                "📤 Отправлено: {sent}\n❌ Не дошло: {failed}",
        "admin_back": "🏠 Главное меню.",
        "unknown": "🤔 Не понимаю. Используй /help.",
    },
    "en": {
        "start": "🎉 <b>Welcome to the temp-mail bot!</b>\n\n"
                 "📧 I create temporary emails for website signups.\n\n"
                 "Use the buttons below.",
        "help": "📖 <b>Help</b>\n\n"
                "🔹 <b>Get email</b> — create a new temp email\n"
                "🔹 <b>View messages</b> — inbox\n"
                "🔹 <b>Delete</b> — remove current email\n\n"
                "<b>Commands:</b>\n/start /help /newmail /inbox /delete /language",
        "choose_lang": "🌐 <b>Choose language / Выберите язык</b>",
        "lang_changed": "✅ Language changed to English.",
        "mail_creating": "🔄 Creating temp email...",
        "mail_created": "✅ <b>Email created!</b>\n\n📧 <code>{email}</code>\n\n"
                        "Check inbox — /inbox",
        "mail_exists": "📧 You already have: <code>{email}</code>\n\n"
                       "⚠️ Delete it and create a new one? All mail will be lost.",
        "mail_deleted": "✅ Email <code>{email}</code> deleted.",
        "mail_delete_confirm": "📧 Delete <code>{email}</code>?\n\n"
                               "⚠️ All mail will be lost forever.",
        "no_mail": "❌ No active email.\n\nCreate one via /newmail",
        "no_mail_delete": "❌ Nothing to delete — no active email.",
        "inbox_checking": "🔄 Checking inbox...",
        "inbox_empty": "📭 <b>Inbox for {email}</b>\n\nNo messages yet.",
        "inbox_list": "📬 <b>Inbox for {email}</b>\n\nMessages: {count}. Pick one:",
        "inbox_more": "📬 <b>Inbox for {email}</b> (page {page})\n\nMessages: {count}",
        "mail_view": "📧 <b>Message</b>\n\n<b>From:</b> {sender}\n<b>Subject:</b> {subject}\n"
                     "<b>Date:</b> {date}\n\n📄 <b>Body:</b>\n<pre>{body}</pre>",
        "mail_view_no_body": "📧 <b>Message</b>\n\n<b>From:</b> {sender}\n<b>Subject:</b> {subject}\n"
                             "<b>Date:</b> {date}\n\n<i>Body unavailable</i>",
        "btn_get_mail": "📧 Get email",
        "btn_view_mails": "📬 View messages",
        "btn_delete": "🗑️ Delete",
        "btn_yes": "✅ Yes",
        "btn_no": "❌ No",
        "btn_refresh": "🔄 Refresh",
        "btn_back": "◀️ Back",
        "btn_prev": "⬅️ Prev",
        "btn_next": "Next ➡️",
        "btn_lang_ru": "🇷🇺 Русский",
        "btn_lang_en": "🇬🇧 English",
        "cancel": "✅ Cancelled.",
        "error": "❌ Error. Try again later.",
        "error_user": "❌ Cannot identify user.",
        "error_connection": "❌ Mail server unreachable. Try later.",
        "error_create": "❌ Failed to create email. Try later.",
        "error_auth": "❌ Auth failed. Create email again.",
        "error_delete": "❌ Server delete failed. Local data cleared.",
        "error_messages": "❌ Failed to fetch messages. Try later.",
        "throttled": "⏳ Too fast. Wait {sec:.1f}s.",
        "banned": "🚫 You are banned from this bot.",
        "admin_only": "🔐 Admins only.",
        "admin_panel": "🔐 <b>Admin panel</b>\n\nChoose an action:",
        "admin_stats": "📊 <b>Stats</b>\n\n"
                       "👥 Total users: {total}\n"
                       "📧 Active emails: {active}\n"
                       "🚫 Banned: {banned}\n"
                       "📤 Broadcasts: {broadcasts}\n\n"
                       "📅 {now}",
        "admin_broadcast_usage": "📤 <b>Broadcast</b>\n\n"
                                 "Use: <code>/broadcast text</code>",
        "admin_ban_usage": "🚫 <b>Ban</b>\n\nUse: <code>/ban user_id</code>",
        "admin_banned": "🚫 User {uid} banned.",
        "admin_unbanned": "✅ User {uid} unbanned.",
        "admin_already_banned": "⚠️ {uid} already banned.",
        "admin_not_banned": "⚠️ {uid} not banned.",
        "admin_cant_ban_admin": "❌ Cannot ban an admin.",
        "admin_bad_uid": "❌ Invalid ID. Must be a number.",
        "admin_broadcast_start": "📤 Broadcasting to {count} users...",
        "admin_broadcast_done": "✅ <b>Broadcast finished</b>\n\n"
                                "📤 Sent: {sent}\n❌ Failed: {failed}",
        "admin_back": "🏠 Main menu.",
        "unknown": "🤔 Don't understand. Use /help.",
    },
}


def t(key: str, lang: str = "ru", **kwargs: Any) -> str:
    lang_dict = LOCALES.get(lang) or LOCALES["ru"]
    template = lang_dict.get(key) or LOCALES["ru"].get(key, key)
    try:
        return template.format(**kwargs)
    except (KeyError, ValueError):
        return template


def available_languages() -> dict[str, str]:
    return {"ru": "🇷🇺 Русский", "en": "🇬🇧 English"}