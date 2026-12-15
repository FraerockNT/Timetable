import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TELEGRAM_USER_ID = int(os.getenv("TELEGRAM_USER_ID", "0") or 0)
WEBAPP_URL = os.getenv("WEBAPP_URL", "http://localhost:8000")
DATA_DIR = os.getenv("DATA_DIR", "/app/data")
os.makedirs(DATA_DIR, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/lifestats.db")
ALLOW_DEV_AUTH = os.getenv("ALLOW_DEV_AUTH", "false").lower() == "true"
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_SHEET_GID = os.getenv("GOOGLE_SHEET_GID", "")
SHEET_SYNC_MINUTES = int(os.getenv("SHEET_SYNC_MINUTES", "10"))
TIMEZONE = os.getenv("TIMEZONE", "Europe/Riga")
