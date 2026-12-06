from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import api.main as main
import pipeline.db as db

client = TestClient(main.app)


class FakeLLM:
    def __init__(self):
        self.seen = None

    def invoke(self, msgs):
        self.seen = msgs
        return AIMessage(content="Ye ek code ki image hai.")


def test_chat_image_sends_image_part(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(main, "get_llm", lambda: fake)
    monkeypatch.setattr(db, "get_db", lambda: None)
    r = client.post("/chat/image", json={"image_base64": "aGVsbG8=", "mime_type": "image/png"})
    assert r.status_code == 200 and "code" in r.json()["reply"]
    parts = fake.seen[-1].content
    assert any(
        p["type"] == "image_url" and p["image_url"].startswith("data:image/png;base64,")
        for p in parts
    )
    assert "image" in fake.seen[0].content.lower()


def test_chat_image_rejects_unknown_type():
    r = client.post("/chat/image", json={"image_base64": "aGVsbG8=", "mime_type": "image/gif"})
    assert r.status_code == 422


def test_chat_image_rejects_huge_image():
    r = client.post(
        "/chat/image", json={"image_base64": "a" * 7_000_001, "mime_type": "image/png"}
    )
    assert r.status_code == 413