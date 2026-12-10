from types import SimpleNamespace

from fastapi.testclient import TestClient

import api.auth as auth
import pipeline.db as db
from api.auth import get_current_user_id
from api.main import app

client = TestClient(app)


def test_private_endpoint_rejects_missing_bearer_token():
    app.dependency_overrides.pop(get_current_user_id, None)

    response = client.get("/quiz/history")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_verified_token_identity_scopes_private_data(monkeypatch):
    seen = {}
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")

    def fake_get(url, headers, timeout):
        assert url == "https://example.supabase.co/auth/v1/user"
        assert headers["Authorization"] == "Bearer valid-token"
        return SimpleNamespace(
            status_code=200, ok=True, json=lambda: {"id": "verified-user"}
        )

    def get_quiz_history(user_id, limit=20):
        seen["user_id"] = user_id
        return [{"user_id": user_id}]

    monkeypatch.setattr(auth.requests, "get", fake_get)
    monkeypatch.setattr(db, "get_quiz_history", get_quiz_history)
    app.dependency_overrides.pop(get_current_user_id, None)

    response = client.get(
        "/quiz/history?user=attacker-selected-user",
        headers={"Authorization": "Bearer valid-token"},
    )

    assert response.status_code == 200
    assert seen["user_id"] == "verified-user"
    assert response.json()["results"] == [{"user_id": "verified-user"}]
