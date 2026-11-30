import os

def env(name: str, default: str) -> str:
    value = os.getenv(name)
    if not value or value.startswith("your_"):
        return default
    return value

APP_PORT = env("APP_PORT", "8080")
POSTGRES_USER = env("POSTGRES_USER", "phc")
POSTGRES_PASSWORD = env("POSTGRES_PASSWORD", "change_me_dev_only")
POSTGRES_DB = env("POSTGRES_DB", "phc")
DATABASE_URL = env("DATABASE_URL", "postgresql://phc:change_me_dev_only@db:5432/phc")
DEFAULT_LANGUAGE = env("DEFAULT_LANGUAGE", "en")
TTS_RATE = env("TTS_RATE", "0.85")
STALE_STATUS_HOURS = int(env("STALE_STATUS_HOURS", "24"))
ALLOW_BROWSER_STT = env("ALLOW_BROWSER_STT", "false").lower() == "true"
LLM_API_KEY = env("LLM_API_KEY", "")
LLM_MODEL = env("LLM_MODEL", "")
SARVAM_API_KEY = env("SARVAM_API_KEY", "")
TELEPHONY_PROVIDER = env("TELEPHONY_PROVIDER", "none")
TELEPHONY_AUTH_TOKEN = env("TELEPHONY_AUTH_TOKEN", "")
