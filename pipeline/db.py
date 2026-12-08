"""MongoDB helpers. Agar MONGODB_URI na ho ya connect na ho to sab functions
khamoshi se kuch nahi karte (app chalti rehti hai, bas save nahi hota)."""
import os
import re
from datetime import datetime, timezone
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("MONGODB_DB", "study_buddy")


def normalize_user(name) -> str:
    name = (name or "").strip().lower()
    name = "".join(ch for ch in name if ch.isalnum() or ch in "-_")
    return name[:30] or "guest"


def clean_for_storage(text: str) -> str:
    """[SAHI]/[GHALAT] marker aur FOLLOWUPS wali line hata do."""
    text = re.sub(r"^\s*\[(SAHI|GHALAT)\]\s*", "", text, flags=re.I)
    i = text.find("FOLLOWUPS")
    if i != -1:
        text = text[:i]
    return text.rstrip("* \n")


def _now():
    return datetime.now(timezone.utc)


def make_quiz_record(user, topic, level, correct, total, details=None) -> dict:
    return {
        "user": normalize_user(user),
        "topic": (topic or "").strip(),
        "level": level,
        "correct": correct,
        "total": total,
        "percent": round(100 * correct / total) if total else 0,
        "details": details or [],
        "created_at": _now(),
    }


def make_chat_record(user, session_id, role, content, mode=None) -> dict:
    return {
        "user": normalize_user(user),
        "session_id": session_id or "default",
        "role": role,
        "content": content,
        "mode": mode,
        "created_at": _now(),
    }


@lru_cache(maxsize=1)
def _client():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        return None
    try:
        from pymongo import MongoClient

        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        db = client[DB_NAME]
        db.chats.create_index([("user", 1), ("created_at", -1)])
        db.quiz_results.create_index([("user", 1), ("created_at", -1)])
        return client
    except Exception as e:  # noqa: BLE001
        print(f"[db] MongoDB se connect nahi ho paya: {e}")
        return None


def get_db():
    client = _client()
    return client[DB_NAME] if client is not None else None


def save_quiz_result(user, topic, level, correct, total, details=None) -> bool:
    db = get_db()
    if db is None:
        return False
    try:
        db.quiz_results.insert_one(make_quiz_record(user, topic, level, correct, total, details))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz result save nahi hua: {e}")
        return False


def get_quiz_history(user, limit=20) -> list:
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.quiz_results.find({"user": normalize_user(user)}, {"_id": 0, "details": 0})
            .sort("created_at", -1)
            .limit(limit)
        )
        return list(cur)
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz history nahi mili: {e}")
        return []


def save_chat_turn(user, session_id, user_text, reply_text, mode=None) -> bool:
    db = get_db()
    if db is None:
        return False
    try:
        db.chats.insert_many(
            [
                make_chat_record(user, session_id, "user", user_text, mode),
                make_chat_record(user, session_id, "assistant", clean_for_storage(reply_text), mode),
            ]
        )
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[db] chat save nahi hui: {e}")
        return False


def get_last_session_messages(user, limit=60) -> list:
    """User ki sab se aakhri chat session ke messages, purane se naye."""
    db = get_db()
    if db is None:
        return []
    try:
        u = normalize_user(user)
        last = db.chats.find_one({"user": u}, sort=[("created_at", -1)])
        if not last:
            return []
        cur = (
            db.chats.find({"user": u, "session_id": last["session_id"]}, {"_id": 0})
            .sort("created_at", 1)
            .limit(limit)
        )
        return [{"role": m["role"], "content": m["content"]} for m in cur]
    except Exception as e:  # noqa: BLE001
        print(f"[db] chat history nahi mili: {e}")
        return []


def get_recent_questions(user, limit=8) -> list:
    """User ke aakhri sawalon ke texts (sab sessions se), naye se purane.
    Tutor ke context ke liye: student ne haal mein kya parha."""
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.chats.find(
                {"user": normalize_user(user), "role": "user"},
                {"_id": 0, "content": 1},
            )
            .sort("created_at", -1)
            .limit(limit)
        )
        return [m["content"] for m in cur if m.get("content")]
    except Exception as e:  # noqa: BLE001
        print(f"[db] recent questions nahi mile: {e}")
        return []


def get_all_quiz_results(user, limit=200) -> list:
    """Analysis ke liye saare quiz results (details ke baghair)."""
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.quiz_results.find({"user": normalize_user(user)}, {"_id": 0, "details": 0})
            .sort("created_at", -1)
            .limit(limit)
        )
        return list(cur)
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz results nahi mile: {e}")
        return []