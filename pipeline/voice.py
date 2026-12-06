"""Voice AI: awaaz se text (Gemini) aur text se awaaz (Edge-TTS)."""
import os
import re

TRANSCRIBE_PROMPT = (
    "Is audio mein student ne jo bola hai wo bilkul waisa likho. "
    "Agar Urdu bola gaya hai to Roman Urdu (Latin harf) mein likho, English ho to English mein. "
    "Sirf transcript do, koi aur text, tareef ya wazahat nahi."
)

# Roman Urdu ke liye Indian English voice behtar parhti hai (Urdu script nahi hoti)
VOICES = {
    "roman_urdu": os.getenv("TTS_VOICE_URDU", "en-IN-NeerjaNeural"),
    "english": os.getenv("TTS_VOICE_EN", "en-US-JennyNeural"),
}


def pick_voice(language: str) -> str:
    return VOICES.get(language, VOICES["roman_urdu"])


def clean_for_speech(text: str, limit: int = 900) -> str:
    """Markdown, code aur emoji hata do taake TTS saaf bole."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.M)
    text = re.sub(r"[*_#>|~]+", " ", text)
    text = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\u2190-\u21ff\ufe0f]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        cut = text[:limit]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        text = cut[: end + 1] if end > limit // 2 else cut
    return text


def transcribe_audio(audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    resp = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=[types.Part.from_bytes(data=audio_bytes, mime_type=mime_type), TRANSCRIBE_PROMPT],
    )
    return (resp.text or "").strip()


async def synthesize(text: str, voice: str) -> bytes:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)