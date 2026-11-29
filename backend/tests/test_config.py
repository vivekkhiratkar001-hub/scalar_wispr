from pathlib import Path
from app.main import app
from fastapi.testclient import TestClient

def test_health():
    assert TestClient(app).get("/api/health").json() == {"status":"ok"}

def test_config():
    data = TestClient(app).get("/api/config").json()
    assert data["llm_fallback"] == "key_not_set"

def test_env_example_has_settings():
    candidates = [Path("/app/.env.example"), Path("/app/backend/.env.example"), Path(__file__).parents[2].joinpath(".env.example")]
    text = next((p.read_text() for p in candidates if p.exists()), "")
    for name in ("APP_PORT","POSTGRES_USER","POSTGRES_PASSWORD","POSTGRES_DB","DATABASE_URL","DEFAULT_LANGUAGE","TTS_RATE","STALE_STATUS_HOURS","ALLOW_BROWSER_STT","LLM_API_KEY","LLM_MODEL","SARVAM_API_KEY","TELEPHONY_PROVIDER","TELEPHONY_AUTH_TOKEN"):
        assert name + "=" in text
