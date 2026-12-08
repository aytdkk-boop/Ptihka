"""Настройки бота. Значения захардкожены для деплоя без .env."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    bot_token: str = "9299460625:AAGpDX82B-at6dLN9l9yvvRb30XqWcUT1sE"      # ← сюда токен от BotFather
    admin_ids: list[int] = field(default_factory=lambda: [7317419505])  # ← твой ID
    db_path: str = "bot.db"
    mail_base_url: str = "https://api.mail.tm"
    throttle_rate: float = 1.5
    default_lang: str = "ru"
    request_timeout: int = 30
    max_messages_per_page: int = 30


config = Config()
ADMIN_IDS: set[int] = set(config.admin_ids)
