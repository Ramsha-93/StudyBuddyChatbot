import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pipeline.prompts import build_system_prompt, language_reminder

from pipeline.prompts import build_system_prompt


from pipeline.quiz import Quiz, build_quiz_prompt, parse_quiz


load_dotenv()
app = FastAPI(title="Study Buddy AI API")

class Turn(BaseModel):
    role: str          # "user" ya "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: list[Turn] = []
    language: str = "roman_urdu"
    level: str = "Beginner"
    mode: str = "samjhao" 
    personality: str = "friendly"
    reteach_round: int = Field(default=0, ge=0, le=10)

class ChatResponse(BaseModel):
    reply: str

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

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    msgs = [SystemMessage(build_system_prompt(req.language, req.level, req.mode, personality=req.personality, reteach_round=req.reteach_round))]
    for t in req.history:
        msgs.append(HumanMessage(t.content) if t.role == "user" else AIMessage(t.content))
    msgs.append(HumanMessage(f"{req.message}\n\n{language_reminder(req.language)}"))
    out = get_llm().invoke(msgs).content
    return ChatResponse(reply=extract_text(out))



class QuizRequest(BaseModel):
    topic: str = Field(min_length=2)
    level: str = "Beginner"
    n: int = Field(default=5, ge=1, le=10)
    language: str = "roman_urdu"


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