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


def make_quiz_record(user_id, topic, level, correct, total, details=None) -> dict:
    return {
        "user_id": str(user_id),
        "topic": (topic or "").strip(),
        "level": level,
        "correct": correct,
        "total": total,
        "percent": round(100 * correct / total) if total else 0,
        "details": details or [],
        "created_at": _now(),
    }


def make_chat_record(user_id, session_id, role, content, mode=None) -> dict:
    return {
        "user_id": str(user_id),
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
        db.chats.create_index([("user_id", 1), ("created_at", -1)])
        db.quiz_results.create_index([("user_id", 1), ("created_at", -1)])
        return client
    except Exception as e:  # noqa: BLE001
        print(f"[db] MongoDB se connect nahi ho paya: {e}")
        return None


def get_db():
    client = _client()
    return client[DB_NAME] if client is not None else None


def save_quiz_result(user_id, topic, level, correct, total, details=None) -> bool:
    db = get_db()
    if db is None:
        return False
    try:
        db.quiz_results.insert_one(make_quiz_record(user_id, topic, level, correct, total, details))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz result save nahi hua: {e}")
        return False


def get_quiz_history(user_id, limit=20) -> list:
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.quiz_results.find({"user_id": str(user_id)}, {"_id": 0, "details": 0})
            .sort("created_at", -1)
            .limit(limit)
        )
        return list(cur)
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz history nahi mili: {e}")
        return []


def save_chat_turn(user_id, session_id, user_text, reply_text, mode=None) -> bool:
    db = get_db()
    if db is None:
        return False
    try:
        db.chats.insert_many(
            [
                make_chat_record(user_id, session_id, "user", user_text, mode),
                make_chat_record(user_id, session_id, "assistant", clean_for_storage(reply_text), mode),
            ]
        )
        return True
    except Exception as e:  # noqa: BLE001
        print(f"[db] chat save nahi hui: {e}")
        return False


def get_last_session_messages(user_id, limit=60) -> list:
    """User ki sab se aakhri chat session ke messages, purane se naye."""
    db = get_db()
    if db is None:
        return []
    try:
        u = str(user_id)
        last = db.chats.find_one({"user_id": u}, sort=[("created_at", -1)])
        if not last:
            return []
        cur = (
            db.chats.find({"user_id": u, "session_id": last["session_id"]}, {"_id": 0})
            .sort("created_at", 1)
            .limit(limit)
        )
        return [{"role": m["role"], "content": m["content"]} for m in cur]
    except Exception as e:  # noqa: BLE001
        print(f"[db] chat history nahi mili: {e}")
        return []


def get_all_quiz_results(user_id, limit=200) -> list:
    """Analysis ke liye saare quiz results (details ke baghair)."""
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.quiz_results.find({"user_id": str(user_id)}, {"_id": 0, "details": 0})
            .sort("created_at", -1)
            .limit(limit)
        )
        return list(cur)
    except Exception as e:  # noqa: BLE001
        print(f"[db] quiz results nahi mile: {e}")
        return []


def get_recent_questions(user_id, limit=5) -> list:
    """Student ke haal ke sawal (tutor ko context dene ke liye)."""
    from pipeline.context import pick_recent_questions

    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.chats.find({"user_id": str(user_id), "role": "user"}, {"_id": 0, "content": 1})
            .sort("created_at", -1)
            .limit(limit * 4)
        )
        return pick_recent_questions([c["content"] for c in cur], limit)
    except Exception as e:  # noqa: BLE001
        print(f"[db] recent questions nahi mile: {e}")
        return []


def make_session_title(text, limit=50) -> str:
    line = re.sub(r"\s+", " ", text or "").strip()
    if not line:
        return "Nayi baat-cheet"
    return line if len(line) <= limit else line[: limit - 3] + "..."


def get_sessions(user_id, limit=10) -> list:
    """Student ki purani baat-cheet ki list (nayi pehle)."""
    db = get_db()
    if db is None:
        return []
    try:
        rows = db.chats.aggregate(
            [
                {"$match": {"user_id": str(user_id)}},
                {"$sort": {"created_at": 1}},
                {
                    "$group": {
                        "_id": "$session_id",
                        "first": {"$first": "$content"},
                        "last_at": {"$max": "$created_at"},
                        "count": {"$sum": 1},
                    }
                },
                {"$sort": {"last_at": -1}},
                {"$limit": limit},
            ]
        )
        return [
            {
                "session_id": r["_id"],
                "title": make_session_title(r["first"]),
                "last_at": r["last_at"],
                "messages": r["count"],
            }
            for r in rows
            if r["_id"]
        ]
    except Exception as e:  # noqa: BLE001
        print(f"[db] sessions nahi mili: {e}")
        return []


def get_session_messages(user_id, session_id, limit=100) -> list:
    db = get_db()
    if db is None:
        return []
    try:
        cur = (
            db.chats.find({"user_id": str(user_id), "session_id": session_id}, {"_id": 0})
            .sort("created_at", 1)
            .limit(limit)
        )
        return [{"role": m["role"], "content": m["content"]} for m in cur]
    except Exception as e:  # noqa: BLE001
        print(f"[db] session messages nahi mile: {e}")
        return []


def get_activity_dates(user_id, limit=1000) -> list:
    """Un dinon ke waqt jab student ne sawal poochha ya quiz diya (streak ke liye)."""
    db = get_db()
    if db is None:
        return []
    try:
        u = str(user_id)
        chats = db.chats.find({"user_id": u, "role": "user"}, {"_id": 0, "created_at": 1}).limit(limit)
        quizzes = db.quiz_results.find({"user_id": u}, {"_id": 0, "created_at": 1}).limit(limit)
        return [d["created_at"] for d in list(chats) + list(quizzes) if d.get("created_at")]
    except Exception as e:  # noqa: BLE001
        print(f"[db] activity dates nahi mile: {e}")
        return []