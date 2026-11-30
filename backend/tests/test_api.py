from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)
client.__enter__()

def test_session_and_ready_turn():
    sid=client.post("/api/session").json()["session_id"]
    r=client.post("/api/turn",json={"session_id":sid,"text":"Mera blood test report taiyar hai?","language_hint":"hi","input_method":"wispr_flow"})
    assert r.status_code==200
    r=client.post("/api/turn",json={"session_id":sid,"text":"4,521.","language_hint":"hi","input_method":"wispr_flow"})
    assert r.json()["parsed_digits"]=="4521"
    r=client.post("/api/turn",json={"session_id":sid,"text":"Yes.","language_hint":"hi","input_method":"wispr_flow"})
    assert "रिपोर्ट तैयार" in r.json()["reply_text"] or "ready" in r.json()["reply_text"].lower()

def test_session_greeting_uses_selected_language():
    for language in ("hi", "en"):
        response = client.post(f"/api/session?language_hint={language}").json()
        assert response["reply_lang"] == language
        assert response["reply_text"]

def test_report_answer_uses_selected_language():
    expected_text = {"hi": "आपकी", "en": "Your"}
    for language in expected_text:
        sid = client.post(f"/api/session?language_hint={language}").json()["session_id"]
        client.post("/api/turn", json={"session_id":sid,"text":"4521","language_hint":language})
        response = client.post("/api/turn", json={"session_id":sid,"text":"yes","language_hint":language}).json()
        assert response["reply_lang"] == language
        assert expected_text[language] in response["reply_text"]

def test_optional_integrations():
    assert client.post("/api/voice-note",json={"text":"hello"}).json()=={"status":"key_not_set"}
    assert client.post("/api/telephony/webhook",json={"call_id":"x","text":"4521"}).json()=={"status":"key_not_set"}

def test_samples_and_impact():
    rows=client.get("/api/samples").json()
    assert any(r["token"]=="4521" for r in rows)
    assert "trips_avoided" in client.get("/api/impact").json()
