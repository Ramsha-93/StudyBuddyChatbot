import json
import re

from pydantic import BaseModel, Field, ValidationError


class MCQ(BaseModel):
    question: str = Field(min_length=3)
    options: list[str] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = ""


class Quiz(BaseModel):
    topic: str
    questions: list[MCQ]


def build_quiz_prompt(topic: str, level: str = "Beginner", n: int = 5,
                      language: str = "roman_urdu") -> str:
    lang = (
        "Sawal, options aur explanation Roman Urdu mein likho (English technical terms theek hain)."
        if language == "roman_urdu"
        else "Write the questions, options and explanations in simple English."
    )
    return (
        f"Tum ek quiz maker ho. Topic '{topic}' par {n} MCQs banao, level: {level}. {lang} "
        "Har sawal ke bilkul 4 options hon aur sirf ek option durust ho. "
        "Durust option ki jagah har sawal mein badalti rahe. "
        "Sirf JSON wapas do, koi aur text ya markdown nahi, is format mein: "
        '{"questions": [{"question": "...", "options": ["A", "B", "C", "D"], '
        '"answer_index": 0, "explanation": "..."}]} '
        "answer_index 0 se 3 tak ka number hai (0 = pehla option)."
    )


def parse_quiz(text: str, topic: str) -> Quiz:
    """LLM ke jawab se Quiz banao. Ghalat format par ValueError."""
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("JSON nahi mila")
    try:
        data = json.loads(cleaned[start:end + 1])
        items = data["questions"]
        questions = [MCQ(**q) for q in items]
    except (json.JSONDecodeError, KeyError, TypeError, ValidationError) as e:
        raise ValueError(f"Quiz ka format theek nahi: {e}") from e
    if not questions:
        raise ValueError("Koi sawal nahi mila")
    return Quiz(topic=topic, questions=questions)