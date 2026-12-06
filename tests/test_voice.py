import base64

from fastapi.testclient import TestClient

import api.main as main
import pipeline.voice as voice

client = TestClient(main.app)


def test_clean_for_speech_removes_markdown_code_and_emoji():
    text = "**Loop** kya hai? 🎉\n- pehla point\n```python\nfor i in x: pass\n```\nDekho `range` function."
    out = voice.clean_for_speech(text)
    assert "*" not in out and "```" not in out and "🎉" not in out
    assert "for i in x" not in out and "range" in out


def test_clean_for_speech_respects_limit():
    out = voice.clean_for_speech("Yeh ek jumla hai. " * 200, limit=100)
    assert len(out) <= 100


def test_pick_voice_by_language():
    assert voice.pick_voice("english") != voice.pick_voice("roman_urdu")


def test_transcribe_endpoint(monkeypatch):
    monkeypatch.setattr(voice, "transcribe_audio", lambda audio, mime: "Python loops kya hain")
    b64 = base64.b64encode(b"fake-wav-bytes").decode()
    r = client.post("/voice/transcribe", json={"audio_base64": b64, "mime_type": "audio/wav"})
    assert r.status_code == 200 and r.json() == {"text": "Python loops kya hain"}


def test_transcribe_rejects_bad_base64():
    r = client.post("/voice/transcribe", json={"audio_base64": "!!!notbase64!!!"})
    assert r.status_code == 422


def test_transcribe_empty_result_is_422(monkeypatch):
    monkeypatch.setattr(voice, "transcribe_audio", lambda audio, mime: "")
    b64 = base64.b64encode(b"x").decode()
    assert client.post("/voice/transcribe", json={"audio_base64": b64}).status_code == 422


def test_speak_endpoint(monkeypatch):
    async def fake_synth(text, voice_name):
        return b"MP3DATA"

    monkeypatch.setattr(voice, "synthesize", fake_synth)
    r = client.post("/voice/speak", json={"text": "Salam dost!", "language": "english"})
    body = r.json()
    assert r.status_code == 200 and base64.b64decode(body["audio_base64"]) == b"MP3DATA"
    assert body["mime_type"] == "audio/mpeg"


def test_speak_rejects_text_with_nothing_to_say():
    r = client.post("/voice/speak", json={"text": "🎉🎉 ***"})
    assert r.status_code == 422