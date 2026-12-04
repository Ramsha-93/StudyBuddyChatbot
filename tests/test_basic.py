from fastapi.testclient import TestClient
from api.main import app
from pipeline.prompts import build_system_prompt

from pipeline.prompts import build_system_prompt, language_reminder

def test_language_reminder_english():
    assert "English" in language_reminder("english")

def test_language_reminder_roman_urdu():
    assert "Roman Urdu" in language_reminder("roman_urdu")

client = TestClient(app)

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_prompt_roman_urdu():
    assert "Roman Urdu" in build_system_prompt("roman_urdu")

def test_prompt_english_level():
    assert "English" in build_system_prompt("english", "Advanced")

def test_prompt_personality():
    assert "sakht" in build_system_prompt(personality="strict")

from api.main import extract_text

def test_extract_text_from_blocks():
    blocks = [{"type": "text", "text": "Salam "}, {"type": "text", "text": "dost"}]
    assert extract_text(blocks) == "Salam dost"

def test_extract_text_from_string():
    assert extract_text("hello") == "hello"


def test_prompt_quiz_mode_has_markers():
    p = build_system_prompt("roman_urdu", "Beginner", "quiz")
    assert "[SAHI]" in p and "FOLLOWUPS" not in p

def test_prompt_does_not_invent_student_name():
    assert "naam" in build_system_prompt()

def test_reteach_prompt_changes_with_round():
    p1 = build_system_prompt(reteach_round=1).lower()
    p3 = build_system_prompt(reteach_round=3).lower()
    assert "teach me again" in p1 and "repeat mat karo" in p1
    assert p1 != p3 and "diagram" in p3

def test_no_reteach_by_default():
    assert "teach me again" not in build_system_prompt().lower()