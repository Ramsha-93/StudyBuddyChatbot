from fastapi.testclient import TestClient

import api.main as main
import pipeline.db as db

client = TestClient(main.app)


def test_session_title_short_long_and_empty():
    assert db.make_session_title("Loop kya hai?") == "Loop kya hai?"
    assert len(db.make_session_title("x" * 200)) == 50
    assert db.make_session_title("  \n ") == "Nayi baat-cheet"


def test_sessions_without_db(monkeypatch):
    monkeypatch.setattr(db, "get_db", lambda: None)
    assert db.get_sessions("x") == []
    assert db.get_session_messages("x", "s1") == []


def test_sessions_endpoint(monkeypatch):
    rows = [{"session_id": "s1", "title": "Loop kya hai?", "last_at": "2026-12-08", "messages": 4}]
    monkeypatch.setattr(db, "get_sessions", lambda user, limit=10: rows)
    body = client.get("/chat/sessions", params={"user": "Ayesha"}).json()
    assert body["user"] == "ayesha" and body["sessions"] == rows


def test_sessions_limit_is_capped(monkeypatch):
    seen = {}
    monkeypatch.setattr(db, "get_sessions", lambda user, limit=10: seen.setdefault("limit", limit) and [])
    client.get("/chat/sessions", params={"user": "x", "limit": 500})
    assert seen["limit"] == 30


def test_session_messages_endpoint(monkeypatch):
    monkeypatch.setattr(db, "get_session_messages",
                        lambda user, sid, limit=100: [{"role": "user", "content": f"{user}:{sid}"}])
    body = client.get("/chat/session", params={"user": "ali", "session_id": "s9"}).json()
    assert body["messages"] == [{"role": "user", "content": "ali:s9"}]