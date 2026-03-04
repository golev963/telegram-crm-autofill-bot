import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Telegram ──────────────────────────────────────────────
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

# ── CRM ───────────────────────────────────────────────────
CRM_URL: str = os.getenv("CRM_URL", "https://example-crm.com/leads/new")

# ── Playwright ────────────────────────────────────────────
HEADLESS: bool = os.getenv("HEADLESS", "false").lower() == "true"
USER_DATA_DIR: str = os.getenv("USER_DATA_DIR", "user_data")

# ── Режим ручного логина ──────────────────────────────────
# Если true — браузер откроется, бот подождёт Enter в консоли,
# затем сохранит скриншот и вернёт ok=True.
# Используйте один раз, чтобы войти в CRM и сохранить сессию.
LOGIN_MODE: bool = os.getenv("LOGIN_MODE", "false").lower() == "true"

# ── Paths ─────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR: Path = BASE_DIR / os.getenv("ARTIFACTS_DIR", "artifacts")
DB_PATH: str = str(BASE_DIR / "leads.db")

# ── Startup validation ────────────────────────────────────
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is not set in .env")