import os

from dotenv import load_dotenv

load_dotenv()  # подхватывает .env при локальном запуске

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./santa.db")
JWT_SECRET = os.getenv("JWT_SECRET", "")
TOKEN_HOURS = int(os.getenv("TOKEN_HOURS", "72"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# смещение от UTC в минутах, чтобы даты жеребьёвки/вручения считались по местному времени (UTC+5 = 300)
UTC_OFFSET_MINUTES = int(os.getenv("UTC_OFFSET_MINUTES", "300"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_WEBAPP_URL = os.getenv("TELEGRAM_WEBAPP_URL", "")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)

# ключ Claude API для подсказок подарков (без него эндпоинт отвечает 503)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "claude-opus-5-5")
