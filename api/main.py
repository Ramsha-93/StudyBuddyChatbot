import base64
import binascii
import os
from datetime import datetime

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from api.auth import get_current_user_id
import pipeline.db as dbmod
import pipeline.notes as notesmod
import pipeline.progress as progress
import pipeline.voice as voicemod
from pipeline.context import build_student_context
from pipeline.prompts import VISION_RULES, build_system_prompt, language_reminder
from pipeline.quiz import Quiz, build_quiz_prompt, parse_quiz

load_dotenv()
app = FastAPI(title="Study Buddy AI API")


class Turn(BaseModel):
    role: str  # "user" ya "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[Turn] = []
    language: str = "roman_urdu"
    level: str = "Beginner"
    mode: str = "samjhao"
    personality: str = "friendly"
    reteach_round: int = Field(default=0, ge=0, le=10)
    session_id: str | None = None


class ChatResponse(BaseModel):
    reply: str


ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
MAX_IMAGE_B64 = 7_000_000  # taqreeban 5 MB ki image


class ImageChatRequest(BaseModel):
    message: str = "Is image mein kya hai? Mujhe samjhao."
    image_base64: str = Field(min_length=4)
    mime_type: str = "image/png"
    language: str = "roman_urdu"
    level: str = "Beginner"
    personality: str = "friendly"
    session_id: str | None = None


class TranscribeRequest(BaseModel):
    audio_base64: str = Field(min_length=4)
    mime_type: str = "audio/wav"


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1)
    language: str = "roman_urdu"


class NotesRequest(BaseModel):
    topic: str | None = None
    chat: list[Turn] = []
    language: str = "roman_urdu"
    level: str = "Beginner"


class QuizRequest(BaseModel):
    topic: str = Field(min_length=2)
    level: str = "Beginner"
    n: int = Field(default=5, ge=1, le=10)
    language: str = "roman_urdu"


class QuizResultIn(BaseModel):
    topic: str = Field(min_length=1)
    level: str = "Beginner"
    correct: int = Field(ge=0)
    total: int = Field(ge=1)
    details: list[dict] = []


def student_context(user_id: str) -> str:
    """Authenticated student ka khulasa (kamzor topics, haal ke sawal)."""
    stats = progress.topic_stats(dbmod.get_all_quiz_results(user_id))
    return build_student_context(stats, dbmod.get_recent_questions(user_id))


def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        timeout=30,
        max_retries=2,
    )


def extract_text(content) -> str:
    """Gemini kabhi string deta hai, kabhi blocks ki list. Dono se text nikalo."""
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db/health")
def db_health():
    return {"connected": dbmod.get_db() is not None}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, user_id: str = Depends(get_current_user_id)):
    msgs = [
        SystemMessage(
            build_system_prompt(
                req.language, req.level, req.mode,
                personality=req.personality, reteach_round=req.reteach_round,
                student_context=student_context(user_id),
            )
        )
    ]
    for t in req.history:
        if not t.content.strip():
            continue  # khali turns Gemini ko ghalat lagte hain
        msgs.append(HumanMessage(t.content) if t.role == "user" else AIMessage(t.content))
    msgs.append(HumanMessage(f"{req.message}\n\n{language_reminder(req.language)}"))
    reply = extract_text(get_llm().invoke(msgs).content)
    dbmod.save_chat_turn(user_id, req.session_id, req.message, reply, req.mode)
    return ChatResponse(reply=reply)


@app.post("/chat/image", response_model=ChatResponse)
def chat_image(req: ImageChatRequest, user_id: str = Depends(get_current_user_id)):
    if req.mime_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=422, detail="Sirf PNG, JPEG ya WEBP image chalegi")
    if len(req.image_base64) > MAX_IMAGE_B64:
        raise HTTPException(status_code=413, detail="Image bohat bari hai (5 MB se kam rakho)")
    system = build_system_prompt(
        req.language, req.level, "samjhao", personality=req.personality,
        student_context=student_context(user_id),
    )
    system += " " + VISION_RULES
    content = [
        {"type": "text", "text": f"{req.message}\n\n{language_reminder(req.language)}"},
        {"type": "image_url", "image_url": f"data:{req.mime_type};base64,{req.image_base64}"},
    ]
    msgs = [SystemMessage(system), HumanMessage(content=content)]
    reply = extract_text(get_llm().invoke(msgs).content)
    dbmod.save_chat_turn(user_id, req.session_id, f"🖼️ {req.message}", reply, "image")
    return ChatResponse(reply=reply)


@app.get("/chat/sessions")
def chat_sessions(limit: int = 10, user_id: str = Depends(get_current_user_id)):
    return {"sessions": dbmod.get_sessions(user_id, min(max(limit, 1), 30))}


@app.get("/chat/session")
def chat_session(session_id: str, user_id: str = Depends(get_current_user_id)):
    return {"messages": dbmod.get_session_messages(user_id, session_id)}


@app.get("/chat/history")
def chat_history(user_id: str = Depends(get_current_user_id)):
    return {"messages": dbmod.get_last_session_messages(user_id)}


@app.post("/quiz/generate", response_model=Quiz)
def quiz_generate(req: QuizRequest):
    msgs = [
        SystemMessage(build_quiz_prompt(req.topic, req.level, req.n, req.language)),
        HumanMessage(f"Topic: {req.topic}"),
    ]
    last_error = None
    for _ in range(2):  # ek dafa ghalat format aaye to dobara try
        raw = extract_text(get_llm().invoke(msgs).content)
        try:
            return parse_quiz(raw, req.topic)
        except ValueError as e:
            last_error = e
    raise HTTPException(status_code=502, detail=f"Quiz nahi ban saka: {last_error}")


@app.post("/quiz/result")
def quiz_result(body: QuizResultIn, user_id: str = Depends(get_current_user_id)):
    if body.correct > body.total:
        raise HTTPException(status_code=422, detail="correct, total se zyada nahi ho sakta")
    saved = dbmod.save_quiz_result(
        user_id, body.topic, body.level, body.correct, body.total, body.details
    )
    return {"saved": saved}


@app.get("/quiz/history")
def quiz_history(limit: int = 20, user_id: str = Depends(get_current_user_id)):
    return {"results": dbmod.get_quiz_history(user_id, limit)}


@app.post("/voice/transcribe")
def voice_transcribe(req: TranscribeRequest):
    if len(req.audio_base64) > 10_000_000:
        raise HTTPException(status_code=413, detail="Recording bohat lambi hai")
    try:
        audio = base64.b64decode(req.audio_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=422, detail="Audio ka format theek nahi")
    try:
        text = voicemod.transcribe_audio(audio, req.mime_type)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Awaaz samajh nahi aayi: {e}")
    if not text:
        raise HTTPException(status_code=422, detail="Awaaz saaf nahi thi, dobara bolo")
    return {"text": text}


@app.post("/voice/speak")
async def voice_speak(req: SpeakRequest):
    text = voicemod.clean_for_speech(req.text)
    if not text:
        raise HTTPException(status_code=422, detail="Bolne ke liye text nahi bacha")
    try:
        audio = await voicemod.synthesize(text, voicemod.pick_voice(req.language))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Awaaz nahi ban saki: {e}")
    if not audio:
        raise HTTPException(status_code=502, detail="Awaaz khali aayi")
    return {"audio_base64": base64.b64encode(audio).decode("ascii"), "mime_type": "audio/mpeg"}


@app.get("/progress/summary")
def progress_summary(user_id: str = Depends(get_current_user_id)):
    results = dbmod.get_all_quiz_results(user_id)
    stats = progress.topic_stats(results)
    return {
        "user_id": user_id,
        "overall": progress.overall(stats),
        "topics": stats,
        "weak": [s for s in stats if s["status"] == "weak"],
        "plan": progress.revision_plan(stats),
        "streak": progress.streak_info(dbmod.get_activity_dates(user_id)),
        "recent": [
            {k: r.get(k) for k in ("topic", "percent", "correct", "total", "created_at")}
            for r in results[:20]
        ],
    }


def _notes_source(req: NotesRequest) -> str:
    parts = []
    if req.topic and req.topic.strip():
        parts.append(f"Topic: {req.topic.strip()}")
    turns = [t for t in req.chat[-12:] if t.content.strip()]
    if turns:
        lines = [("Student" if t.role == "user" else "Tutor") + ": " + t.content[:1500] for t in turns]
        parts.append("Baat-cheet:\n" + "\n".join(lines))
    return "\n\n".join(parts)[:8000]


@app.post("/notes/generate")
def notes_generate(req: NotesRequest, user_id: str = Depends(get_current_user_id)):
    source = _notes_source(req)
    if not source:
        raise HTTPException(status_code=422, detail="Topic ya chat chahiye")
    msgs = [
        SystemMessage(
            notesmod.build_notes_prompt(req.language, req.level)
            + " Student ke kamzor topics hon to unhein zyada tafseel se samjhao. "
            + student_context(user_id)
        ),
        HumanMessage(source),
    ]
    last_error = None
    for _ in range(2):  # ghalat format aaye to dobara try
        raw = extract_text(get_llm().invoke(msgs).content)
        try:
            notes = notesmod.parse_notes(raw)
            break
        except ValueError as e:
            last_error = e
    else:
        raise HTTPException(status_code=502, detail=f"Notes nahi ban sake: {last_error}")
    pdf = notesmod.render_notes_pdf(notes, date_text=datetime.now().strftime("%d %B %Y"))
    return {
        "notes": notes,
        "pdf_base64": base64.b64encode(pdf).decode("ascii"),
        "filename": notesmod.filename_for(notes),
    }