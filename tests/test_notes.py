import base64
import json

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import api.main as main
from pipeline.notes import Notes, filename_for, parse_notes, render_notes_pdf, safe

client = TestClient(main.app)

GOOD = {
    "title": "Photosynthesis",
    "summary": "Paudhe roshni se khana banate hain.",
    "sections": [{"heading": "Process", "points": ["Chlorophyll roshni leta hai", "CO2 & paani istemal hote hain"]}],
    "definitions": [{"term": "Chlorophyll", "meaning": "Hara rang jo roshni jazb karta hai"}],
    "key_points": ["Oxygen nikalti hai"],
    "practice_questions": ["Photosynthesis kahan hota hai?"],
}


def test_parse_notes_plain_and_fenced():
    assert parse_notes(json.dumps(GOOD)).title == "Photosynthesis"
    assert len(parse_notes("```json\n" + json.dumps(GOOD) + "\n```").sections) == 1


def test_parse_notes_rejects_bad_input():
    import pytest

    with pytest.raises(ValueError):
        parse_notes("sorry, no json")
    with pytest.raises(ValueError):
        parse_notes(json.dumps({"title": "x", "sections": []}))


def test_safe_removes_emoji_and_escapes_markup():
    out = safe("Hello 🎉 **bold** <b> & more")
    assert "🎉" not in out and "**" not in out and "&lt;b&gt;" in out and "&amp;" in out


def test_render_pdf_is_valid_pdf():
    notes = Notes(**{**GOOD, "title": "Loops 🔁 & 'quotes'"})
    pdf = render_notes_pdf(notes, date_text="08 December 2026")
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_filename_is_safe():
    assert filename_for(Notes(**{**GOOD, "title": "Python Loops!"})) == "study_notes_python_loops.pdf"


class FakeLLM:
    def invoke(self, msgs):
        self.seen = msgs
        return AIMessage(content=json.dumps(GOOD))


def test_notes_endpoint_returns_pdf(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(main, "get_llm", lambda: fake)
    r = client.post("/notes/generate", json={"topic": "Photosynthesis"})
    body = r.json()
    assert r.status_code == 200 and body["notes"]["title"] == "Photosynthesis"
    assert base64.b64decode(body["pdf_base64"]).startswith(b"%PDF")
    assert body["filename"].endswith(".pdf")
    assert "Photosynthesis" in fake.seen[-1].content


def test_notes_endpoint_uses_chat(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(main, "get_llm", lambda: fake)
    chat = [{"role": "user", "content": "Loop kya hai?"}, {"role": "assistant", "content": "Loop dohrane wala code hai."}]
    assert client.post("/notes/generate", json={"chat": chat}).status_code == 200
    assert "Loop dohrane" in fake.seen[-1].content


def test_notes_endpoint_needs_topic_or_chat():
    assert client.post("/notes/generate", json={}).status_code == 422