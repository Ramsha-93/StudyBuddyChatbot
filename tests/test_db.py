from fastapi.testclient import TestClient

import pipeline.db as db
from api.main import app

client = TestClient(app)


def test_normalize_user():
    assert db.normalize_user("  Ayesha Khan! ") == "ayeshakhan"
    assert db.normalize_user("") == "guest"
    assert db.normalize_user(None) == "guest"


def test_quiz_record_has_percent():
    r = db.make_quiz_record("Ali", "Python", "Beginner", 4, 5)
    assert r["user"] == "ali" and r["percent"] == 80


def test_clean_for_storage_removes_markers():
    text = "[SAHI] Bilkul sahi!\nFOLLOWUPS: a | b | c"
    assert db.clean_for_storage(text) == "Bilkul sahi!"


def test_without_db_nothing_is_saved(monkeypatch):
    monkeypatch.setattr(db, "get_db", lambda: None)
    assert db.save_quiz_result("x", "t", "Beginner", 1, 2) is False
    assert db.save_chat_turn("x", "s1", "sawal", "jawab") is False
    assert db.get_quiz_history("x") == []
    assert db.get_last_session_messages("x") == []


def test_quiz_result_endpoint_without_db(monkeypatch):
    monkeypatch.setattr(db, "get_db", lambda: None)
    r = client.post("/quiz/result", json={"user": "x", "topic": "t", "correct": 1, "total": 2})
    assert r.status_code == 200 and r.json() == {"saved": False}


def test_quiz_result_rejects_correct_above_total():
    r = client.post("/quiz/result", json={"user": "x", "topic": "t", "correct": 3, "total": 2})
    assert r.status_code == 422


def test_db_health_reports_disconnected(monkeypatch):
    monkeypatch.setattr(db, "get_db", lambda: None)
    assert client.get("/db/health").json() == {"connected": False}