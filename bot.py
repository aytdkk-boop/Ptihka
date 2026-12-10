"""Точка входа. aiogram 3.x, graceful shutdown, порядок middleware/роутеров."""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

import handlers_admin
import handlers_user
from config import ADMIN_IDS, config
from db import db
from mail_client import mail_client
from middlewares import BanMiddleware, LanguageMiddleware, ThrottlingMiddleware


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("bot.log", encoding="utf-8"),
        ],
    )
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiohttp").setLevel(logging.WARNING)


USER_COMMANDS = [
    BotCommand(command="start", description="🚀 Запустить"),
    BotCommand(command="help", description="📖 Помощь"),
    BotCommand(command="newmail", description="📧 Новая почта"),
    BotCommand(command="inbox", description="📬 Письма"),
    BotCommand(command="delete", description="🗑️ Удалить почту"),
    BotCommand(command="language", description="🌐 Язык"),
]

ADMIN_COMMANDS = USER_COMMANDS + [
    BotCommand(command="admin", description="🔐 Админ-панель"),
    BotCommand(command="stats", description="📊 Статистика"),
    BotCommand(command="broadcast", description="📤 Рассылка"),
    BotCommand(command="ban", description="🚫 Бан"),
    BotCommand(command="unban", description="✅ Разбан"),
]


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
    for admin_id in ADMIN_IDS:
        try:
            await bot.set_my_commands(ADMIN_COMMANDS, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception as e:
            logging.warning(f"Cannot set admin commands for {admin_id}: {e}")


async def main() -> None:
    setup_logging()
    log = logging.getLogger("bot")
    if not config.bot_token:
        log.critical("BOT_TOKEN is empty. Put it in .env")
        sys.exit(1)

    await db.connect()
    await mail_client.start()

    bot = Bot(token=config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # порядок: Language -> Ban -> Throttle
    dp.message.middleware(LanguageMiddleware())
    dp.message.middleware(BanMiddleware())
    # dp.message.middleware(ThrottlingMiddleware(rate=config.throttle_rate))

    dp.callback_query.middleware(LanguageMiddleware())
    dp.callback_query.middleware(BanMiddleware())
    # dp.callback_query.middleware(ThrottlingMiddleware(rate=config.throttle_rate))

    dp.include_router(handlers_admin.router)
    dp.include_router(handlers_user.router)

    await set_commands(bot)

    await set_commands(bot)
    
    # Запуск фоновых задач для всех активных почт при старте
    from handlers_user import _start_polling
    active_boxes = await db.get_all_active_mailboxes()
    for box in active_boxes:
        _start_polling(box["user_id"], bot)
        
    log.info("Bot started")
    try:
        await dp.start_polling(bot)
    finally:
        log.info("Shutting down...")
        await mail_client.close()
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot stopped")