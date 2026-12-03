from fastapi.testclient import TestClient
from api.main import app
from pipeline.prompts import build_system_prompt

client = TestClient(app)

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_prompt_roman_urdu():
    assert "Roman Urdu" in build_system_prompt("roman_urdu")

def test_prompt_english_level():
    assert "English" in build_system_prompt("english", "Advanced")



from api.main import extract_text

def test_extract_text_from_blocks():
    blocks = [{"type": "text", "text": "Salam "}, {"type": "text", "text": "dost"}]
    assert extract_text(blocks) == "Salam dost"

def test_extract_text_from_string():
    assert extract_text("hello") == "hello"