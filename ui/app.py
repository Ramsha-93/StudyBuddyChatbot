import io
import base64
import inspect
import json
import math
import os
import re
import struct
import time
import uuid
import wave
from datetime import date

import requests
import streamlit as st
import extra_streamlit_components as stx
from dotenv import load_dotenv

load_dotenv()

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
try:
    CHAT_INPUT_PARAMS = inspect.signature(st.chat_input).parameters
except (TypeError, ValueError):
    CHAT_INPUT_PARAMS = {}

MODES = {
    "🧠 Samjhao": "samjhao",
    "🍵 Desi misaal": "desi",
    "📝 Quiz": "quiz",
    "⚡ Mukhtasar": "mukhtasar",
}
LEVELS = ["Beginner", "Intermediate", "Advanced"]
PERSONALITIES = {
    "😊 Friendly Teacher": "friendly",
    "🧐 Strict Teacher": "strict",
    "😂 Funny Teacher": "funny",
    "⚡ Short & Simple": "short",
}
LANGUAGES = {"Roman Urdu": "roman_urdu", "English": "english"}

EXAMPLES = [
    "Photosynthesis kya hota hai?",
    "Newton ke teen laws samjhao",
    "Python mein loop kaise kaam karta hai?",
    "Inflation kya hota hai?",
]

TIPS = [
    "25 minute padho, 5 minute break lo (Pomodoro).",
    "Jo padha hai usay apne alfaaz mein kisi ko samjhao, yaad ho jayega.",
    "Raat ko neend poori lo, yaad dasht neend mein pakki hoti hai.",
    "Sirf parhne ke bajaye khud se sawal banao aur jawab do.",
    "Mushkil topic subah ke waqt parho jab dimagh fresh ho.",
    "Aik waqt mein aik hi topic par focus karo, phone door rakho.",
    "Hafte ke end par purane topics ka dobara revision karo.",
]

BUBBLES = {
    "hello": ["Assalam o alaikum! Aaj kya parhein? 👋"],
    "think": ["Hmm, soch raha hoon... 🤔"],
    "answer": ["Achha sawal! 🎓", "Lo, samjha diya! ✨", "Aur poochho, main yahin hoon! 😄"],
    "correct": ["Bilkul sahi! 🎉", "Shabash! Aap genius ho! 🌟", "Wah wah! Sahi jawab! 👏"],
    "wrong": ["Oho! Koi baat nahi, dobara try karo 💪", "Thoda aur ghaur karo, ho jayega 🥺", "Ghalat, magar seekhna isi ko kehte hain 📖"],
    "error": ["Oh no, kuch masla ho gaya 😢"],
    "reteach": ["Koi baat nahi! Ek naye tareeqe se samjhata hoon 🔄", "Chalo dobara, is baar aasan karke! 💡"],
}

AV_USER, AV_BOT = "🧑‍🎓", "🎓"


# ---------------------------------------------------------------- Parrot (front view, har mood ka alag SVG)
def parrot_svg(mood):
    tail = (
        "<path d='M58 140 Q48 166 60 178 Q70 166 72 142Z' fill='#6366f1'/>"
        "<path d='M70 142 Q76 168 90 178 Q92 158 82 138Z' fill='#ef4444'/>"
    )
    perch = "<rect x='8' y='154' width='124' height='9' rx='4.5' fill='#8b6b4a'/>"
    feet = "<path d='M60 144v12M80 144v12' stroke='#f59e0b' stroke-width='4' stroke-linecap='round'/>"
    body = (
        "<ellipse cx='70' cy='112' rx='33' ry='35' fill='#22c55e'/>"
        "<ellipse cx='70' cy='120' rx='19' ry='24' fill='#bef264'/>"
    )
    wings = (
        "<g class='wing wl'><path d='M40 92 Q20 120 40 142 Q48 118 46 96Z' fill='#15803d'/></g>"
        "<g class='wing wr'><path d='M100 92 Q120 120 100 142 Q92 118 94 96Z' fill='#15803d'/></g>"
    )
    head = "<circle cx='70' cy='62' r='31' fill='#22c55e'/>"
    beak = (
        "<path d='M60 68 Q70 59 80 68 Q80 78 70 80 Q60 78 60 68Z' fill='#f59e0b'/>"
        "<path d='M62 72 Q70 76 78 72' stroke='#b45309' stroke-width='1.2' fill='none'/>"
    )
    cap = (
        "<g class='cap'><polygon points='30,28 70,13 110,28 70,43' fill='#3b0764'/>"
        "<path d='M50 34 V46 Q70 54 90 46 V34' fill='#581c87'/>"
        "<path d='M104 30 V50' stroke='#fbbf24' stroke-width='2.5'/>"
        "<circle cx='104' cy='52' r='3.5' fill='#fbbf24'/></g>"
    )

    def eyes(dx=0, dy=0, r=8):
        return (
            f"<circle cx='58' cy='60' r='{r}' fill='#fff'/><circle cx='82' cy='60' r='{r}' fill='#fff'/>"
            f"<circle cx='{58 + dx}' cy='{60 + dy}' r='4.2' fill='#111'/><circle cx='{82 + dx}' cy='{60 + dy}' r='4.2' fill='#111'/>"
            f"<circle cx='{59.5 + dx}' cy='{58.5 + dy}' r='1.4' fill='#fff'/><circle cx='{83.5 + dx}' cy='{58.5 + dy}' r='1.4' fill='#fff'/>"
        )

    extras = ""
    if mood == "happy":
        face = (
            "<path d='M50 62 Q58 51 66 62' stroke='#111' stroke-width='3.5' fill='none' stroke-linecap='round'/>"
            "<path d='M74 62 Q82 51 90 62' stroke='#111' stroke-width='3.5' fill='none' stroke-linecap='round'/>"
            "<circle cx='45' cy='74' r='6' fill='#fb7185' opacity='.75'/><circle cx='95' cy='74' r='6' fill='#fb7185' opacity='.75'/>"
            + beak
            + "<path d='M60 82 Q70 97 80 82Z' fill='#7f1d1d'/><ellipse cx='70' cy='87' rx='5' ry='3' fill='#fb7185'/>"
        )
        extras = (
            "<text class='star' x='4' y='42' font-size='18'>⭐</text>"
            "<text class='star s2' x='112' y='38' font-size='16'>✨</text>"
            "<text class='star s3' x='108' y='96' font-size='14'>🎉</text>"
        )
    elif mood == "sad":
        face = (
            "<circle cx='58' cy='60' r='9' fill='#fff'/><circle cx='82' cy='60' r='9' fill='#fff'/>"
            "<circle cx='58' cy='63' r='5.5' fill='#111'/><circle cx='82' cy='63' r='5.5' fill='#111'/>"
            "<circle cx='56' cy='61' r='2' fill='#fff'/><circle cx='80' cy='61' r='2' fill='#fff'/>"
            "<path class='tear t1' d='M52 72 q-3 7 0 10 q3 -3 0 -10z' fill='#60a5fa'/>"
            "<path class='tear t2' d='M88 72 q-3 7 0 10 q3 -3 0 -10z' fill='#60a5fa'/>"
            + beak
            + "<path d='M61 91 Q70 83 79 91' stroke='#14532d' stroke-width='3' fill='none' stroke-linecap='round'/>"
        )
        extras = (
            "<g class='cloud'><ellipse cx='112' cy='24' rx='14' ry='8' fill='#9ca3af'/>"
            "<ellipse cx='102' cy='28' rx='9' ry='6' fill='#9ca3af'/><ellipse cx='122' cy='28' rx='9' ry='6' fill='#9ca3af'/>"
            "<path class='rain' d='M106 37 l-2 6 M114 37 l-2 6 M122 37 l-2 6' stroke='#60a5fa' stroke-width='2' stroke-linecap='round'/></g>"
        )
    elif mood == "thinking":
        face = (
            eyes(dx=2, dy=-2) + beak
            + "<ellipse cx='70' cy='86' rx='3' ry='4' fill='#14532d'/>"
        )
        extras = "<text class='qmark' x='108' y='40' font-size='24' font-weight='700' fill='#a78bfa'>?</text>"
    else:  # idle
        face = (
            eyes() + beak
            + "<path d='M62 84 Q70 90 78 84' stroke='#14532d' stroke-width='3' fill='none' stroke-linecap='round'/>"
        )

    return (
        "<svg viewBox='0 0 140 182' width='118' height='153' xmlns='http://www.w3.org/2000/svg'>"
        + tail + perch + feet + body + wings
        + "<g class='head'>" + head + face + cap + "</g>"
        + extras + "</svg>"
    )


def parrot_html(mood, kind, n):
    texts = BUBBLES[kind]
    text = texts[n % len(texts)]
    p = "pa" if n % 2 == 0 else "pb"
    return (
        f"<div class='parrot-wrap'><div class='bubble {mood} {p}'>{text}</div>"
        f"<div class='parrot {mood} {p}'>{parrot_svg(mood)}</div></div>"
    )


# ---------------------------------------------------------------- Sounds (code se banayi hui awaaz)
@st.cache_data
def make_wav(kind):
    SR = 22050

    def tone(f0, f1, dur, vib=0.0, vib_hz=0.0, vol=0.5):
        n = int(SR * dur)
        out, phase = [], 0.0
        for i in range(n):
            t = i / n
            f = f0 + (f1 - f0) * t + vib * math.sin(2 * math.pi * vib_hz * i / SR)
            phase += 2 * math.pi * f / SR
            env = min(1.0, t * 12) * min(1.0, (1 - t) * 8)
            s = (math.sin(phase) + 0.3 * math.sin(2 * phase)) / 1.3
            out.append(s * env * vol)
        return out

    def gap(d):
        return [0.0] * int(SR * d)

    if kind == "happy":
        s = tone(900, 1500, .11) + gap(.04) + tone(1100, 1800, .11) + gap(.04) + tone(1300, 2300, .2, 60, 25)
    elif kind == "sad":
        s = tone(700, 520, .35, 15, 6) + gap(.06) + tone(560, 320, .65, 20, 6)
    else:  # chirp
        s = tone(1000, 1700, .14, 40, 20)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x)) * 32767 * 0.8)) for x in s))
    return buf.getvalue()


def queue_parrot_sound(kind):
    st.session_state.sound_seq += 1
    st.session_state.sound = {
        "kind": kind,
        "seq": st.session_state.sound_seq,
    }


st.set_page_config(page_title="Study Buddy Bot", page_icon="📚", layout="centered")

# ---------------------------------------------------------------- State
st.session_state.setdefault("messages", [])
st.session_state.setdefault("followups", [])
st.session_state.setdefault("pending", None)
st.session_state.setdefault("last_mode", "🧠 Samjhao")
st.session_state.setdefault("parrot", {"mood": "idle", "kind": "hello", "n": 0})
st.session_state.setdefault("score", {"correct": 0, "wrong": 0})
st.session_state.setdefault("reteach", 0)
st.session_state.setdefault("quiz", None)
st.session_state.setdefault("quiz_result", None)
st.session_state.setdefault("quiz_id", 0)
st.session_state.setdefault("session_id", uuid.uuid4().hex)
st.session_state.setdefault("loaded_for", None)
st.session_state.setdefault("img_n", 0)
st.session_state.setdefault("welcome_done", False)
st.session_state.setdefault("view", "chat")
st.session_state.setdefault("mode_pick", "🧠 Samjhao")
st.session_state.setdefault("mic_n", 0)
st.session_state.setdefault("auth_user", None)
st.session_state.setdefault("access_token", None)
st.session_state.setdefault("refresh_token", None)
st.session_state.setdefault("auth_expires_at", 0)
st.session_state.setdefault("auth_mode", "Login")
st.session_state.setdefault("auth_error", None)
st.session_state.setdefault("auth_notice", None)
st.session_state.setdefault("auth_name", "")
st.session_state.setdefault("sound_seq", 0)


cookie_manager = stx.CookieManager()
AUTH_COOKIE = "study_buddy_auth"


# ---------------------------------------------------------------- API client
class SupabaseAuthError(Exception):
    pass


def supabase_auth_request(endpoint, payload=None, access_token=None):
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    if not supabase_url or not anon_key:
        raise SupabaseAuthError("SUPABASE_URL aur SUPABASE_ANON_KEY .env mein set karo.")

    headers = {"apikey": anon_key}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    response = requests.post(
        f"{supabase_url}/auth/v1/{endpoint}",
        headers=headers,
        json=payload or {},
        timeout=15,
    )
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not response.ok:
        message = (
            data.get("msg") or data.get("message") or data.get("error_description")
            if isinstance(data, dict) else None
        )
        raise SupabaseAuthError(message or "Supabase authentication request failed.")
    return data


def store_auth_session(data):
    user = data.get("user") or {}
    access_token = data.get("access_token")
    if not access_token or not user.get("id"):
        raise SupabaseAuthError("Login session nahi mili. Email verify karke dobara login karo.")
    metadata = user.get("user_metadata") or {}
    name = str(metadata.get("full_name") or metadata.get("name") or "").strip()
    st.session_state.auth_user = {
        "id": str(user["id"]),
        "email": user.get("email", ""),
        "name": name,
    }
    st.session_state.access_token = access_token
    st.session_state.refresh_token = data.get("refresh_token")
    st.session_state.auth_expires_at = time.time() + int(data.get("expires_in", 3600))
    st.session_state.auth_error = None
    st.session_state.auth_notice = None
    cookie_manager.set(
        AUTH_COOKIE,
        json.dumps({
            "access_token": access_token,
            "refresh_token": data.get("refresh_token"),
            "expires_at": st.session_state.auth_expires_at,
            "user": st.session_state.auth_user,
        }),
        key="store-auth-cookie",
    )


def clear_auth_session():
    st.session_state.auth_user = None
    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.auth_expires_at = 0
    cookie_manager.delete(AUTH_COOKIE, key="clear-auth-cookie")


def refresh_auth_session():
    access_token = st.session_state.get("access_token")
    if not access_token or st.session_state.get("auth_expires_at", 0) > time.time() + 60:
        return
    refresh_token = st.session_state.get("refresh_token")
    if not refresh_token:
        clear_auth_session()
        st.session_state.auth_error = "Login session expire ho gayi. Dobara login karo."
        return
    try:
        data = supabase_auth_request(
            "token?grant_type=refresh_token", {"refresh_token": refresh_token}
        )
        store_auth_session(data)
    except SupabaseAuthError:
        clear_auth_session()
        st.session_state.auth_error = "Login session expire ho gayi. Dobara login karo."
    except requests.RequestException:
        if st.session_state.get("auth_expires_at", 0) <= time.time():
            clear_auth_session()
            st.session_state.auth_error = "Login session refresh nahi ho saki. Dobara login karo."


def submit_auth_form():
    email = (st.session_state.get("auth_email") or "").strip()
    password = st.session_state.get("auth_password") or ""
    name = (st.session_state.get("auth_name") or "").strip()
    mode = st.session_state.get("auth_mode", "Login")
    st.session_state.auth_error = None
    st.session_state.auth_notice = None
    if not email or not password:
        st.session_state.auth_error = "Email aur password dono likho."
    elif mode == "Sign up" and not name:
        st.session_state.auth_error = "Account banane ke liye apna naam likho."
    else:
        endpoint = "signup" if mode == "Sign up" else "token?grant_type=password"
        payload = {"email": email, "password": password}
        if mode == "Sign up":
            payload["data"] = {"full_name": name}
        try:
            data = supabase_auth_request(endpoint, payload)
            if mode == "Sign up":
                clear_auth_session()
                st.session_state.auth_mode = "Login"
                st.session_state.auth_notice = "Account ban gaya. Ab apni email aur password se login karo."
                if not data.get("access_token"):
                    st.session_state.auth_notice = "Account ban gaya. Email verify karo, phir login karo."
            elif data.get("access_token"):
                store_auth_session(data)
            else:
                st.session_state.auth_error = "Login session nahi mili. Email verify karke dobara try karo."
        except SupabaseAuthError as exc:
            st.session_state.auth_error = str(exc)
        except requests.RequestException:
            st.session_state.auth_error = "Supabase se connect nahi ho paya. Dobara try karo."
    st.session_state.auth_password = ""


def sign_out():
    access_token = st.session_state.get("access_token")
    if access_token:
        try:
            supabase_auth_request("logout", access_token=access_token)
        except (SupabaseAuthError, requests.RequestException):
            st.session_state.auth_notice = "Local session sign out ho gayi."
    clear_auth_session()
    st.session_state.messages = []
    st.session_state.followups = []
    st.session_state.quiz = None
    st.session_state.quiz_result = None
    st.session_state.auth_mode = "Login"


def api_headers():
    token = st.session_state.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def ask_api(message, history, mode, level, personality, language, reteach_round=0,
            session_id=None):
    """FastAPI backend ko call karta hai. Gemini aur prompt backend mein hain."""
    payload = {
        "message": message,
        "history": history,
        "language": LANGUAGES[language],
        "level": level,
        "mode": MODES[mode],
        "personality": PERSONALITIES[personality],
        "reteach_round": reteach_round,
        "session_id": session_id,
    }
    r = requests.post(f"{API_URL}/chat", json=payload, headers=api_headers(), timeout=90)
    r.raise_for_status()
    return r.json()["reply"]


# ---------------------------------------------------------------- Helpers
TAG = "FOLLOWUPS"
MARK_RE = re.compile(r"^\s*\[(SAHI|GHALAT)\]\s*", re.I)


def strip_marker(text):
    m = MARK_RE.match(text)
    if m:
        return m.group(1).upper(), text[m.end():]
    return None, text


def split_followups(text):
    i = text.find(TAG)
    if i == -1:
        return text.strip(), []
    body = text[:i].rstrip("* \n")
    rest = text[i + len(TAG):].lstrip(":* ").strip()
    items = [x.strip(" *-•\n") for x in rest.split("|")]
    return body, [x for x in items if x][:3]


def current_user():
    user = st.session_state.get("auth_user") or {}
    return user.get("id")


def current_email():
    user = st.session_state.get("auth_user") or {}
    return user.get("email", "")


def current_name():
    user = st.session_state.get("auth_user") or {}
    return user.get("name") or user.get("email", "").split("@")[0]


def restore_auth_session():
    if st.session_state.get("auth_user"):
        return
    cookies = cookie_manager.get_all()
    if not cookies or AUTH_COOKIE not in cookies:
        return
    try:
        saved = json.loads(cookies[AUTH_COOKIE])
        access_token = saved.get("access_token")
        refresh_token = saved.get("refresh_token")
        user = saved.get("user") or {}
        if access_token and user.get("id"):
            st.session_state.auth_user = user
            st.session_state.access_token = access_token
            st.session_state.refresh_token = refresh_token
            st.session_state.auth_expires_at = float(saved.get("expires_at") or 0)
    except (json.JSONDecodeError, TypeError, ValueError):
        cookie_manager.delete(AUTH_COOKIE, key="remove-invalid-auth-cookie")


restore_auth_session()
refresh_auth_session()


@st.cache_data(ttl=15)
def fetch_quiz_history(user_id):
    try:
        r = requests.get(
            f"{API_URL}/quiz/history", params={"limit": 8},
            headers=api_headers(), timeout=10,
        )
        r.raise_for_status()
        return r.json()["results"]
    except Exception:
        return []


@st.cache_data(ttl=15)
def fetch_progress(user_id):
    try:
        r = requests.get(
            f"{API_URL}/progress/summary", headers=api_headers(), timeout=10
        )
        r.raise_for_status()
        return r.json()
    except Exception:
        return {"topics": [], "weak": [], "plan": []}


@st.cache_data(ttl=10)
def fetch_sessions(user_id):
    try:
        r = requests.get(
            f"{API_URL}/chat/sessions", params={"limit": 8},
            headers=api_headers(), timeout=10,
        )
        r.raise_for_status()
        return r.json()["sessions"]
    except Exception:
        return []


def load_session(session_id):
    """Purani baat-cheet kholo aur usi mein aage barho."""
    try:
        r = requests.get(
            f"{API_URL}/chat/session",
            params={"session_id": session_id}, headers=api_headers(), timeout=10,
        )
        r.raise_for_status()
        msgs = r.json()["messages"]
    except Exception:
        msgs = []
    st.session_state.messages = [{"role": m["role"], "content": m["content"]} for m in msgs]
    st.session_state.session_id = session_id
    st.session_state.followups = []
    st.session_state.reteach = 0
    st.session_state.quiz = None
    st.session_state.quiz_result = None
    st.session_state.welcome_done = True
    st.session_state.view = "chat"
    st.session_state.mode_pick = "🧠 Samjhao"


def revise_topic(topic, how="explain"):
    """Kamzor topic: dobara samjhao ya quiz do."""
    st.session_state.welcome_done = True
    st.session_state.view = "chat"
    if how == "quiz":
        st.session_state.mode_pick = "📝 Quiz"
        st.session_state.pending = topic
    else:
        st.session_state.mode_pick = "🧠 Samjhao"
        st.session_state.pending = f"{topic} dobara samjhao. Mujhe is mein dikkat hoti hai."


def skip_welcome():
    st.session_state.welcome_done = True


def set_view(view):
    st.session_state.view = view


def render_dashboard():
    user_name = current_email().split("@")[0]
    prog = fetch_progress(current_user())
    topics = prog.get("topics") or []
    overall = prog.get("overall") or {"correct": 0, "wrong": 0, "total": 0, "percent": 0}
    chart_color = "#a78bfa" if dark else "#7c3aed"
    if not topics:
        st.markdown(
            f"<div class='hero compact'><h1>📊 {user_name} ki progress</h1></div>",
            unsafe_allow_html=True,
        )
        st.info("Abhi koi quiz nahi diya. Quiz mode mein quiz do, phir yahan progress nazar aayegi.")
        st.button("💬 Chat par wapas", key="dashboard_back_empty",
                  on_click=set_view, args=("chat",))
        return

    streak = prog.get("streak") or {}
    streak_days = streak.get("current", 0) if isinstance(streak, dict) else 0
    st.markdown(
        f"<div class='hero compact'><h1>📊 {user_name} ki progress</h1></div>",
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall accuracy", f"{overall['percent']}%")
    c2.metric("Quizzes", sum(topic.get("attempts", 0) for topic in topics))
    c3.metric("Sawal hal kiye", overall["total"])
    c4.metric("🔥 Study streak", f"{streak_days} din")

    st.markdown("<div class='section-label'>Topic ke hisaab se score (%)</div>",
                unsafe_allow_html=True)
    st.bar_chart(
        {"Score %": {topic["topic"]: topic["percent"] for topic in topics}},
        color=chart_color,
    )

    recent = prog.get("recent") or []
    if len(recent) >= 2:
        st.markdown("<div class='section-label'>Pichle quizzes ka score (%)</div>",
                    unsafe_allow_html=True)
        st.line_chart(
            {"Score %": [result["percent"] for result in reversed(recent)]},
            color=chart_color,
        )

    weak_topics = prog.get("weak") or []
    st.markdown("<div class='section-label'>🔴 Kamzor topics</div>",
                unsafe_allow_html=True)
    if not weak_topics:
        st.success("Koi kamzor topic nahi. Shabash!")
    for i, topic in enumerate(weak_topics):
        col_topic, col_explain, col_quiz = st.columns([3, 1.4, 1.4])
        col_topic.markdown(f"**{topic['topic']}**: {topic['percent']}%")
        col_explain.button(
            "🔁 Samjhao", key=f"dashboard_explain_{i}",
            on_click=revise_topic, args=(topic["topic"], "explain"),
        )
        col_quiz.button(
            "📝 Quiz do", key=f"dashboard_quiz_{i}",
            on_click=revise_topic, args=(topic["topic"], "quiz"),
        )

    plan = prog.get("plan") or []
    if plan:
        st.markdown("<div class='section-label'>📅 Revision plan</div>",
                    unsafe_allow_html=True)
        for item in plan:
            st.markdown(f"- **{item['action']}.** {item['reason']}")
    st.button("💬 Chat par wapas", key="dashboard_back",
              on_click=set_view, args=("chat",))


def load_saved_chat():
    """Authenticated user ki latest saved chat load karo."""
    try:
        r = requests.get(
            f"{API_URL}/chat/history", headers=api_headers(), timeout=10
        )
        r.raise_for_status()
        return r.json()["messages"]
    except Exception:
        return []


def transcribe(audio_bytes, mime):
    r = requests.post(
        f"{API_URL}/voice/transcribe",
        json={"audio_base64": base64.b64encode(audio_bytes).decode("ascii"), "mime_type": mime},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["text"]


def speak(text, language):
    r = requests.post(
        f"{API_URL}/voice/speak",
        json={"text": text, "language": LANGUAGES[language]},
        timeout=60,
    )
    r.raise_for_status()
    return base64.b64decode(r.json()["audio_base64"])


IMAGE_DEFAULT_TEXT = "Is image mein kya hai? Mujhe samjhao."


def ask_image(message, image_bytes, mime, level, personality, language, session_id=None):
    payload = {
        "message": message,
        "image_base64": base64.b64encode(image_bytes).decode("ascii"),
        "mime_type": mime or "image/png",
        "language": LANGUAGES[language],
        "level": level,
        "personality": PERSONALITIES[personality],
        "session_id": session_id,
    }
    r = requests.post(
        f"{API_URL}/chat/image", json=payload, headers=api_headers(), timeout=120
    )
    r.raise_for_status()
    return r.json()["reply"]


def ask_notes(topic, turns, level, language):
    payload = {"topic": topic, "chat": turns, "level": level,
               "language": LANGUAGES[language]}
    r = requests.post(
        f"{API_URL}/notes/generate", json=payload, headers=api_headers(), timeout=120
    )
    r.raise_for_status()
    d = r.json()
    return {"bytes": base64.b64decode(d["pdf_base64"]), "filename": d["filename"], "title": d["notes"]["title"]}


def ask_quiz(topic, level, language, n=5):
    """Backend se MCQs mangta hai: {"topic", "questions": [...]}"""
    payload = {"topic": topic, "level": level, "language": LANGUAGES[language], "n": n}
    r = requests.post(f"{API_URL}/quiz/generate", json=payload, timeout=120)
    r.raise_for_status()
    return r.json()


def react_to_quiz_answer(question_index):
    quiz = st.session_state.quiz
    question = quiz["questions"][question_index]
    selected = st.session_state.get(f"qz{quiz['id']}_{question_index}")
    if selected not in question["options"]:
        return
    correct = question["options"].index(selected) == question["answer_index"]
    st.session_state.parrot = {
        "mood": "happy" if correct else "sad",
        "kind": "correct" if correct else "wrong",
        "n": st.session_state.parrot["n"] + 1,
    }
    queue_parrot_sound("happy" if correct else "sad")


def submit_quiz():
    quiz = st.session_state.quiz
    chosen, correct = [], 0
    for i, q in enumerate(quiz["questions"]):
        pick = st.session_state.get(f"qz{quiz['id']}_{i}")
        idx = q["options"].index(pick) if pick in q["options"] else None
        chosen.append(idx)
        if idx == q["answer_index"]:
            correct += 1
    total = len(quiz["questions"])
    st.session_state.quiz_result = {"chosen": chosen, "correct": correct, "total": total}
    st.session_state.score["correct"] += correct
    st.session_state.score["wrong"] += total - correct
    saved = False
    user = current_user()
    if user:
        try:
            details = [
                {"question": q["question"], "chosen": chosen[i], "answer_index": q["answer_index"]}
                for i, q in enumerate(quiz["questions"])
            ]
            r = requests.post(
                f"{API_URL}/quiz/result",
                json={"topic": quiz["topic"], "level": quiz.get("level", "Beginner"),
                      "correct": correct, "total": total, "details": details},
                headers=api_headers(),
                timeout=10,
            )
            saved = bool(r.ok and r.json().get("saved"))
            fetch_quiz_history.clear()
            fetch_progress.clear()
        except Exception:
            saved = False
    st.session_state.quiz_result["saved"] = saved
    good = correct / total >= 0.6
    st.session_state.parrot = {
        "mood": "happy" if good else "sad",
        "kind": "correct" if good else "wrong",
        "n": st.session_state.parrot["n"] + 1,
    }
    queue_parrot_sound("happy" if good else "sad")


def reset_quiz():
    st.session_state.quiz = None
    st.session_state.quiz_result = None


def render_quiz():
    quiz = st.session_state.quiz
    res = st.session_state.quiz_result
    st.markdown(f"<div class='section-label'>📝 Quiz: {quiz['topic']}</div>", unsafe_allow_html=True)
    for i, q in enumerate(quiz["questions"]):
        with st.container(border=True):
            st.markdown(f"**Sawal {i + 1}.** {q['question']}")
            if res is None:
                st.radio(
                    "Jawab chuno", q["options"], index=None,
                    key=f"qz{quiz['id']}_{i}", label_visibility="collapsed",
                    on_change=react_to_quiz_answer, args=(i,),
                )
            else:
                chosen = res["chosen"][i]
                for j, opt in enumerate(q["options"]):
                    mark = "✅" if j == q["answer_index"] else ("❌" if j == chosen else "▫️")
                    st.markdown(f"{mark} {opt}")
                if chosen is None:
                    st.caption("Is sawal ka jawab nahi diya gaya.")
                if q.get("explanation"):
                    st.info(q["explanation"])
    if res is None:
        st.button("✅ Jawab submit karo", key="qz_submit", on_click=submit_quiz)
    else:
        pct = round(100 * res["correct"] / res["total"])
        st.markdown(
            f"<div class='scorecard'><div class='srow'><span>Is quiz ka score</span>"
            f"<b>{res['correct']}/{res['total']} ({pct}%)</b></div>"
            f"<div class='bar'><div class='fill' style='width:{pct}%'></div></div></div>",
            unsafe_allow_html=True,
        )
        if res.get("saved"):
            st.caption("💾 Ye result save ho gaya.")
        else:
            st.caption("ℹ️ Result save karne ke liye sidebar mein apna naam likho.")
        st.button("🔄 Naya quiz", key="qz_new", on_click=reset_quiz)


CONFUSED_RE = re.compile(
    r"(samajh|samjh|smjh|smajh)\s*(nahi|nahin|nhi|nh)\b|don'?t understand|confused", re.I
)
RETEACH_TEXT = "Mujhe samajh nahi aya, dobara samjhao."


def set_pending(text):
    st.session_state.pending = text


def test_sound():
    queue_parrot_sound("happy")


def clear_chat():
    st.session_state.messages = []
    st.session_state.followups = []
    st.session_state.pending = None
    st.session_state.score = {"correct": 0, "wrong": 0}
    st.session_state.reteach = 0
    st.session_state.session_id = uuid.uuid4().hex
    st.session_state.loaded_for = current_user()
    st.session_state.welcome_done = True
    st.session_state.quiz = None
    st.session_state.quiz_result = None
    st.session_state.parrot = {"mood": "idle", "kind": "hello", "n": st.session_state.parrot["n"] + 1}


def transcript():
    lines = ["# Study Buddy Notes", f"_{date.today():%d %B %Y}_", ""]
    for m in st.session_state.messages:
        who = "Aap" if m["role"] == "user" else "Study Buddy"
        lines += [f"## {who}", m["content"], ""]
    return "\n".join(lines)


_user = current_user()
if st.session_state.loaded_for != _user:
    if st.session_state.loaded_for is not None:  # naam badla: pichle user ka kuch na dikhe
        st.session_state.messages = []
        st.session_state.followups = []
        st.session_state.quiz = None
        st.session_state.quiz_result = None
        st.session_state.score = {"correct": 0, "wrong": 0}
        st.session_state.reteach = 0
        st.session_state.session_id = uuid.uuid4().hex
    st.session_state.welcome_done = False
st.session_state.loaded_for = _user

n_questions = sum(1 for m in st.session_state.messages if m["role"] == "user")
score = st.session_state.score
graded = score["correct"] + score["wrong"]
accuracy = round(100 * score["correct"] / graded) if graded else 0

# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.markdown(
        "<div class='brand'><div class='logo'>📚</div>"
        "<div class='brand-copy'><b>Study Buddy</b><span>Your learning space</span></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='section-label'>Theme & awaaz</div>", unsafe_allow_html=True)
    dark = st.toggle("🌙 Night mode", key="dark")
    sound_on = st.toggle("🔊 Parrot ki awaaz", value=True, key="sound_on")
    st.button("🔔 Awaaz test karo", on_click=test_sound)
    voice_reply = st.toggle("🔈 Jawab awaaz mein sunao", value=False, key="voice_reply")

    st.markdown("<div class='section-label'>👤 Account</div>", unsafe_allow_html=True)
    if current_user():
        st.caption(f"{current_name()} ({current_email()})")
        st.button("Log out", key="logout_button", on_click=sign_out)
    else:
        st.caption("Chat aur progress save karne ke liye login karo.")

    st.markdown("<div class='section-label'>Tumhara level</div>", unsafe_allow_html=True)
    level = st.selectbox("Level", LEVELS, label_visibility="collapsed")

    st.markdown("<div class='section-label'>Teacher ka style</div>", unsafe_allow_html=True)
    personality = st.selectbox("Teacher", list(PERSONALITIES.keys()), label_visibility="collapsed")

    st.markdown("<div class='section-label'>Zubaan</div>", unsafe_allow_html=True)
    language = st.selectbox("Language", list(LANGUAGES.keys()), label_visibility="collapsed")

    st.markdown("<div class='section-label'>💬 Chat (sab modes)</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.markdown(
        f"<div class='stat'><div class='n'>{n_questions}</div><div class='l'>Sawal</div></div>",
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"<div class='stat'><div class='n'>{len(st.session_state.messages) - n_questions}</div>"
        "<div class='l'>Jawab</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='section-label'>📝 Quiz accuracy</div>", unsafe_allow_html=True)
    shown = None
    if current_user():
        ov = fetch_progress(current_user()).get("overall")
        if ov and ov["total"]:
            shown = (ov["percent"], ov["correct"], ov["wrong"], ov["total"])
            st.caption(f"👤 {current_email()} ke sab saved quizzes")
    elif graded:
        shown = (accuracy, score["correct"], score["wrong"], graded)
        st.caption("Is session ka score (naam likho to save hoga)")
    if shown:
        pct, ok, bad, tot = shown
        st.markdown(
            f"<div class='scorecard'><div class='srow'><span>Accuracy</span><b>{pct}%</b></div>"
            f"<div class='bar'><div class='fill' style='width:{pct}%'></div></div>"
            f"<div class='srow small'><span>✅ Sahi: {ok}</span>"
            f"<span>❌ Ghalat: {bad}</span><span>Total: {tot}</span></div></div>",
            unsafe_allow_html=True,
        )
    else:
        st.caption("Abhi koi quiz jawab nahi diya. Upar '📝 Quiz' mode chuno aur MCQ ka jawab do.")

    if current_user():
        sk = fetch_progress(current_user()).get("streak") or {}
        if sk.get("active_days"):
            st.markdown("<div class='section-label'>🔥 Streak</div>", unsafe_allow_html=True)
            s1, s2 = st.columns(2)
            s1.markdown(
                f"<div class='stat streak-stat'><div class='n'>{sk['current']}</div><div class='l'>Din ki streak</div></div>",
                unsafe_allow_html=True,
            )
            s2.markdown(
                f"<div class='stat streak-stat'><div class='n'>{sk['best']}</div><div class='l'>Best streak</div></div>",
                unsafe_allow_html=True,
            )

    if current_user():
        with st.expander("📈 Pichle quiz results"):
            rows = fetch_quiz_history(current_user())
            if rows:
                for row in rows:
                    st.caption(f"{row['topic']}: {row['correct']}/{row['total']} ({row['percent']}%)")
            else:
                st.caption("Abhi koi saved quiz nahi.")

    if current_user():
        with st.expander("🎯 Kamzor topics aur revision", expanded=False):
            prog = fetch_progress(current_user())
            if not prog["topics"]:
                st.caption("Quiz do, phir yahan kamzor topics nazar aayenge.")
            for t in prog["topics"]:
                icon = {"weak": "🔴", "okay": "🟡", "strong": "🟢"}[t["status"]]
                st.caption(f"{icon} {t['topic']}: {t['percent']}% ({t['attempts']} quiz)")
                st.progress(min(t["percent"], 100) / 100)
            if prog["plan"]:
                st.markdown("**📅 Revision plan**")
                for i, p in enumerate(prog["plan"]):
                    st.markdown(f"- **{p['action']}.** {p['reason']}")
                    st.button("🔁 Abhi revise karo", key=f"rev_{i}", on_click=revise_topic, args=(p["topic"], "explain"))

    if current_user():
        with st.expander("🕘 Meri purani baat-cheet"):
            sess = fetch_sessions(current_user())
            if not sess:
                st.caption("Abhi koi saved chat nahi.")
            for i, s in enumerate(sess):
                st.button(f"{s['title']} ({str(s['last_at'])[:10]})", key=f"sess_{i}",
                          on_click=load_session, args=(s["session_id"],))

    st.markdown("<div class='section-label'>Actions</div>", unsafe_allow_html=True)
    st.button(
        "💬 Chat par wapas" if st.session_state.view == "dashboard" else "📊 Meri progress",
        key="view_button", on_click=set_view,
        args=("chat" if st.session_state.view == "dashboard" else "dashboard",),
        type="primary",
    )
    st.text_input("Notes kis topic par?", key="notes_topic", placeholder="Topic likho, ya khali chhodo")
    st.caption("Khali chhodo to is chat ke notes banenge.")
    if st.button("📄 Study notes (PDF) banao", key="notes_make"):
        topic = (st.session_state.get("notes_topic") or "").strip()
        turns = [] if topic else [
            {"role": m["role"], "content": m["content"]} for m in st.session_state.messages[-12:]
        ]
        if not topic and not turns:
            st.warning("Pehle chat karo ya upar topic likho.")
        else:
            try:
                with st.spinner("Notes ban rahe hain..."):
                    st.session_state.notes_pdf = ask_notes(topic or None, turns, level, language)
            except requests.exceptions.ConnectionError:
                st.error("API se connect nahi ho paya.")
            except Exception as e:
                st.error(f"Notes nahi ban sake: {e}")
    if st.session_state.get("notes_pdf"):
        pdf = st.session_state.notes_pdf
        st.download_button(
            f"⬇️ PDF download karo: {pdf['title'][:28]}",
            data=pdf["bytes"], file_name=pdf["filename"], mime="application/pdf", key="notes_dl",
        )
    
    st.button("🗑️ Nayi baat shuru karo", on_click=clear_chat)

    tip = TIPS[date.today().toordinal() % len(TIPS)]
    st.markdown(f"<div class='tip'>💡 <b>Aaj ka tip</b><br>{tip}</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- Styling (purple + grey, day/night)
if dark:
    VARS = (
        "color-scheme:dark;--bg:#16141b;--sidebar:#1d1a24;--card:#252230;--text:#ece9f3;"
        "--muted:#a29cb0;--primary:#a78bfa;--primary-soft:rgba(167,139,250,.16);"
        "--border:rgba(167,139,250,.22);--grey:#2f2c3a;--glow1:rgba(167,139,250,.16);--glow2:rgba(90,86,110,.30);"
    )
else:
    VARS = (
        "color-scheme:light;--bg:#f4f3f7;--sidebar:#eceaf2;--card:#ffffff;--text:#2b2733;"
        "--muted:#6b6676;--primary:#7c3aed;--primary-soft:rgba(124,58,237,.10);"
        "--border:rgba(108,99,130,.28);--grey:#e4e2ea;--glow1:rgba(124,58,237,.14);--glow2:rgba(142,138,163,.22);"
    )

STATIC_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
.stApp, .stMarkdown, p, h1, h2, h3, button, textarea, input, label {font-family:'Poppins', system-ui, sans-serif;}
#MainMenu, footer, .stDeployButton {visibility:hidden;}
header[data-testid="stHeader"] {background:transparent;}
.stApp {
    background:radial-gradient(900px 500px at 88% -8%, var(--glow1), transparent 60%),
               radial-gradient(700px 450px at -8% 22%, var(--glow2), transparent 55%), var(--bg);
    background-attachment:fixed;
}
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3 {color:var(--text);}
.block-container {max-width:860px; padding-top:2.2rem; padding-bottom:7rem;}
::-webkit-scrollbar {width:8px;} ::-webkit-scrollbar-thumb {background:var(--border); border-radius:8px;}

section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {background:var(--sidebar);}
section[data-testid="stSidebar"] {border-right:1px solid var(--border);}
section[data-testid="stSidebar"] .block-container {padding:1.5rem 1rem 2rem;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.65rem;}
section[data-testid="stSidebar"] .section-label {
    color:var(--primary); font-size:.68rem; letter-spacing:.1em;
    margin:16px 0 3px; padding:2px 0 2px 8px; border-left:2px solid var(--primary);
}
section[data-testid="stSidebar"] .brand {
    padding:13px; margin:0 0 5px; border:1px solid var(--border);
    border-radius:18px; background:linear-gradient(135deg,var(--card),var(--primary-soft));
    box-shadow:0 8px 22px rgba(36,20,70,.08);
}
section[data-testid="stSidebar"] .brand .logo {
    width:44px; height:44px; border-radius:14px;
    box-shadow:0 5px 14px rgba(76,29,149,.22);
}
section[data-testid="stSidebar"] .brand-copy {display:flex; flex-direction:column; gap:2px;}
section[data-testid="stSidebar"] .brand-copy b {font-size:1.08rem; line-height:1.2;}
section[data-testid="stSidebar"] .brand-copy span {font-size:.7rem; color:var(--muted);}
section[data-testid="stSidebar"] [data-testid="stTextInput"] input {
    border-radius:12px; border-color:var(--border); background:var(--card); color:var(--text);
}
section[data-testid="stSidebar"] [data-testid="stTextInput"] input:focus {
    border-color:var(--primary); box-shadow:0 0 0 2px var(--primary-soft);
}
section[data-testid="stSidebar"] [data-baseweb="select"] > div {
    border-radius:12px; min-height:42px;
}
section[data-testid="stSidebar"] .stat {
    border-radius:16px; padding:12px 8px;
    background:linear-gradient(145deg,var(--card),var(--primary-soft));
    box-shadow:0 5px 14px rgba(36,20,70,.05);
}
section[data-testid="stSidebar"] .stat.streak-stat {border:1px solid var(--border); margin-bottom:10px;}
section[data-testid="stSidebar"] .scorecard {
    border-radius:16px; box-shadow:0 5px 14px rgba(36,20,70,.05);
}
section[data-testid="stSidebar"] details {
    border:1px solid var(--border); border-radius:14px;
    background:var(--card); padding:2px 10px;
}
section[data-testid="stSidebar"] details summary {font-weight:500;}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color:var(--muted); font-size:.74rem; line-height:1.45;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    color:#fff; border:0; background:linear-gradient(135deg,#6d28d9,var(--primary));
    box-shadow:0 6px 16px rgba(109,40,217,.2);
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    border:0; box-shadow:0 8px 20px rgba(109,40,217,.3);
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover p {color:#fff;}

/* Audio chhupao (sirf awaaz chale) */
[data-testid="stElementContainer"]:has([data-testid="stAudio"]), [data-testid="stAudio"] {
    position:fixed; left:-9999px; width:1px; height:1px; opacity:0; pointer-events:none;
}

/* Tutor ki awaaz (chat message ke andar) nazar aaye */
[data-testid="stChatMessage"] [data-testid="stElementContainer"]:has([data-testid="stAudio"]),
[data-testid="stChatMessage"] [data-testid="stAudio"] {
    position:static; left:auto; width:100%; height:auto; opacity:1; pointer-events:auto;
}

/* Hero: purple -> grey */
.stApp .hero, .stApp .hero * {color:#fff;}
.hero {
    position:relative; overflow:hidden;
    background:linear-gradient(135deg,#4c1d95 0%,#7c3aed 55%,#8e8aa3 120%);
    border-radius:24px; padding:30px 32px; box-shadow:0 12px 32px rgba(124,58,237,.30); margin-bottom:18px;
}
.hero::before {content:''; position:absolute; right:-50px; top:-60px; width:210px; height:210px;
    border-radius:50%; background:rgba(255,255,255,.12);}
.hero::after {content:''; position:absolute; right:70px; bottom:-70px; width:140px; height:140px;
    border-radius:50%; background:rgba(255,255,255,.08);}
.hero > * {position:relative; z-index:1;}
.hero h1 {margin:0; font-size:2.1rem; font-weight:700; padding:0;}
.hero p {margin:8px 0 14px; opacity:.93; font-size:1.02rem;}
.hero .tag {display:inline-block; background:rgba(255,255,255,.18); border-radius:999px;
    padding:4px 12px; margin:0 6px 6px 0; font-size:.8rem; font-weight:500;}
.hero.compact {padding:18px 24px; margin-bottom:12px;}
.hero.compact h1 {font-size:1.45rem;}
.hero.compact p {margin:4px 0 0; font-size:.9rem;}

.fcard {border:1px solid var(--border); border-radius:18px; padding:18px 16px 16px;
    background:var(--card); height:100%; transition:all .2s ease;}
.fcard:hover {transform:translateY(-3px); border-color:var(--primary); box-shadow:0 10px 24px rgba(124,58,237,.16);}
.fcard .ic {font-size:1.7rem;}
.fcard b {display:block; margin:6px 0 2px; font-weight:600;}
.stApp .fcard span {font-size:.85rem; color:var(--muted);}

.stApp .section-label {font-size:.75rem; letter-spacing:.08em; text-transform:uppercase;
    color:var(--muted); font-weight:600; margin:18px 0 8px;}

/* Buttons */
.stButton > button, .stDownloadButton > button {
    width:100%; border-radius:12px; border:1px solid var(--border); background:var(--card);
    padding:.55rem .9rem; font-weight:500; transition:all .15s ease; white-space:normal; line-height:1.3;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color:var(--primary); transform:translateY(-1px); box-shadow:0 4px 12px rgba(124,58,237,.2);
}
.stApp .stButton > button:hover p, .stApp .stDownloadButton > button:hover p {color:var(--primary);}

/* Pills / select */
.stApp button[data-testid="stBaseButton-pills"] {background:var(--card); border:1px solid var(--border); border-radius:999px;}
.stApp button[data-testid="stBaseButton-pillsActive"] {background:var(--primary); border:1px solid var(--primary); border-radius:999px;}
.stApp button[data-testid="stBaseButton-pillsActive"] p {color:#fff;}
div[data-baseweb="select"] > div {background:var(--card); border-color:var(--border);}
div[data-baseweb="popover"] ul {background:var(--card);}

/* Chat */
@keyframes rise {from{opacity:0; transform:translateY(8px)} to{opacity:1; transform:none}}
[data-testid="stChatMessage"] {border:1px solid var(--border); border-left:4px solid var(--primary);
    border-radius:18px; padding:14px 18px; margin-bottom:10px; background:var(--card); animation:rise .35s ease;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background:var(--primary-soft); border-left:1px solid var(--primary); border-color:var(--primary);}
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {background:var(--bg) !important;}
[data-testid="stChatInput"] {background:var(--card); border:1px solid var(--border); border-radius:16px; transition:all .2s;}
[data-testid="stChatInput"]:focus-within {border-color:var(--primary); box-shadow:0 0 0 3px var(--primary-soft);}
[data-testid="stChatInput"] textarea {color:var(--text); background:transparent;}
.stApp pre, .stApp code {background:var(--primary-soft);}
.vbadge {display:inline-block; padding:3px 12px; border-radius:999px; font-size:.75rem; font-weight:600; margin-bottom:8px;}
.stApp .vbadge.ok {background:rgba(34,197,94,.15); color:#16a34a;}
.stApp .vbadge.bad {background:rgba(239,68,68,.15); color:#dc2626;}
.stApp .vbadge.re {background:var(--primary-soft); color:var(--primary);}

/* Sidebar bits */
.brand {display:flex; align-items:center; gap:10px; margin-bottom:6px;}
.brand .logo {width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
    background:linear-gradient(135deg,#6d28d9,#8e8aa3); font-size:1.3rem;}
.brand b {font-size:1.05rem; font-weight:600;}
.stat {border:1px solid var(--border); border-radius:14px; padding:10px 12px; text-align:center; background:var(--card);}
.stApp .stat .n {font-size:1.5rem; font-weight:700; color:var(--primary); line-height:1.1;}
.stApp .stat .l {font-size:.72rem; color:var(--muted);}
.scorecard {border:1px solid var(--border); border-radius:14px; padding:12px; background:var(--card); margin-top:10px;}
.scorecard .srow {display:flex; justify-content:space-between; font-size:.85rem;}
.scorecard .srow.small {font-size:.75rem; margin-top:6px;}
.scorecard .bar {height:8px; border-radius:8px; background:var(--grey); margin-top:8px; overflow:hidden;}
.scorecard .fill {height:100%; background:linear-gradient(90deg,#7c3aed,#a78bfa); border-radius:8px; transition:width .5s;}
.tip {border-left:4px solid var(--primary); border-radius:10px; padding:10px 12px;
    background:var(--primary-soft); font-size:.85rem; margin-top:8px;}

/* ---------- Parrot ---------- */
.parrot-wrap {position:fixed; right:24px; bottom:96px; z-index:999; display:flex;
    flex-direction:column; align-items:flex-end; pointer-events:none;}
.bubble {background:var(--card); border:1px solid var(--primary); border-radius:14px;
    padding:6px 12px; font-size:.8rem; max-width:210px; margin-bottom:8px; position:relative;
    box-shadow:0 6px 18px rgba(0,0,0,.15);}
.stApp .bubble {color:var(--text);}
.bubble::after {content:''; position:absolute; right:40px; bottom:-6px; width:10px; height:10px;
    background:var(--card); border-right:1px solid var(--primary); border-bottom:1px solid var(--primary);
    transform:rotate(45deg);}
.bubble.pa {animation:popA 7s forwards;}
.bubble.pb {animation:popB 7s forwards;}
.bubble.thinking.pa, .bubble.thinking.pb {animation:none; opacity:1;}
.parrot {width:118px; animation:bob 3s ease-in-out infinite;}
.parrot.happy {filter:drop-shadow(0 0 14px rgba(34,197,94,.55));}
.parrot.sad {filter:drop-shadow(0 0 14px rgba(96,165,250,.55)) saturate(.8);}
.parrot svg {display:block; overflow:visible;}
.parrot .head, .parrot .wing, .parrot .tear, .parrot .star, .parrot .rain, .parrot .qmark {transform-box:fill-box;}
.parrot .head {transform-origin:50% 100%; transition:transform .4s;}
.parrot .wing {transform-origin:50% 0;}
.parrot.sad .head {transform:translateY(6px) rotate(-4deg);}
.parrot.thinking .head {animation:think 1.3s ease-in-out infinite;}
.parrot.happy .wl {animation:flapL .3s ease-in-out 8;}
.parrot.happy .wr {animation:flapR .3s ease-in-out 8;}
.parrot.happy.pa {animation:jumpA .55s ease-in-out 5, bob 3s ease-in-out 2.75s infinite;}
.parrot.happy.pb {animation:jumpB .55s ease-in-out 5, bob 3s ease-in-out 2.75s infinite;}
.parrot.sad.pa {animation:swayA 2.4s ease-in-out 3, bob 3.5s ease-in-out 7.2s infinite;}
.parrot.sad.pb {animation:swayB 2.4s ease-in-out 3, bob 3.5s ease-in-out 7.2s infinite;}
.parrot .tear {animation:tear 1.5s ease-in infinite;}
.parrot .t2 {animation-delay:.6s;}
.parrot .rain {animation:rain 1s linear infinite;}
.parrot .star {animation:twinkle 1s ease-in-out infinite; transform-origin:center;}
.parrot .s2 {animation-delay:.3s;} .parrot .s3 {animation-delay:.6s;}
.parrot .qmark {animation:twinkle 1.2s ease-in-out infinite; transform-origin:center;}
@keyframes bob {0%,100%{transform:translateY(0)} 50%{transform:translateY(-4px)}}
@keyframes jumpA {0%,100%{transform:translateY(0) rotate(0)} 30%{transform:translateY(-26px) rotate(-5deg)} 60%{transform:translateY(-8px) rotate(4deg)}}
@keyframes jumpB {0%,100%{transform:translateY(0) rotate(0)} 30%{transform:translateY(-26px) rotate(-5deg)} 60%{transform:translateY(-8px) rotate(4deg)}}
@keyframes swayA {0%,100%{transform:rotate(0)} 50%{transform:rotate(-3deg) translateY(3px)}}
@keyframes swayB {0%,100%{transform:rotate(0)} 50%{transform:rotate(-3deg) translateY(3px)}}
@keyframes think {0%,100%{transform:rotate(-8deg)} 50%{transform:rotate(8deg)}}
@keyframes flapL {0%,100%{transform:rotate(0)} 50%{transform:rotate(30deg)}}
@keyframes flapR {0%,100%{transform:rotate(0)} 50%{transform:rotate(-30deg)}}
@keyframes tear {0%{transform:translateY(0); opacity:0} 25%{opacity:1} 100%{transform:translateY(16px); opacity:0}}
@keyframes rain {0%{transform:translateY(-3px); opacity:0} 40%{opacity:1} 100%{transform:translateY(5px); opacity:0}}
@keyframes twinkle {0%,100%{opacity:.3; transform:scale(.8)} 50%{opacity:1; transform:scale(1.2)}}
@keyframes popA {0%{opacity:0; transform:translateY(6px) scale(.9)} 8%{opacity:1; transform:none} 85%{opacity:1} 100%{opacity:0}}
@keyframes popB {0%{opacity:0; transform:translateY(6px) scale(.9)} 8%{opacity:1; transform:none} 85%{opacity:1} 100%{opacity:0}}
"""

st.markdown(f"<style>:root{{{VARS}}}{STATIC_CSS}</style>", unsafe_allow_html=True)

# ---------------------------------------------------------------- Login / signup gate
if not current_user():
    st.markdown(
        "<div class='hero'><h1>📚 Study Buddy</h1>"
        "<p>Apne account mein login karo ya naya account banao, phir parhai shuru karo.</p></div>",
        unsafe_allow_html=True,
    )
    if st.session_state.auth_error:
        st.error(st.session_state.auth_error)
    if st.session_state.auth_notice:
        st.info(st.session_state.auth_notice)
    auth_mode = st.radio(
        "Account action", ["Login", "Sign up"], horizontal=True,
        key="auth_mode", label_visibility="collapsed",
    )
    with st.form("auth_form"):
        if auth_mode == "Sign up":
            st.text_input("Naam", key="auth_name", placeholder="Aapka naam")
        st.text_input("Email", key="auth_email", placeholder="you@example.com")
        st.text_input("Password", key="auth_password", type="password")
        st.form_submit_button(
            "🔐 Login" if auth_mode == "Login" else "✨ Account banao",
            type="primary", on_click=submit_auth_form,
        )
    st.caption("Sign up ke baad Supabase ki verification email check karo.")
    st.stop()

# ---------------------------------------------------------------- Dashboard
if st.session_state.view == "dashboard":
    render_dashboard()
    st.stop()

# ---------------------------------------------------------------- Input first (pinned bottom)
selected_mode = st.session_state.get("mode_pick") or st.session_state.get("last_mode")
media_allowed = MODES.get(selected_mode) != "quiz"
chat_input_options = {"key": "chat_composer"}
if media_allowed and "accept_file" in CHAT_INPUT_PARAMS:
    chat_input_options.update({
        "accept_file": True,
        "file_type": ["png", "jpg", "jpeg", "webp"],
    })
if media_allowed and "accept_audio" in CHAT_INPUT_PARAMS:
    chat_input_options["accept_audio"] = True

submission = st.chat_input("Apna sawal ya topic likho...", **chat_input_options)
prompt = None
attached = None
if submission is not None:
    if hasattr(submission, "text"):
        prompt = submission.text.strip() or None
        files = getattr(submission, "files", ())
        attached = files[0] if files else None
        recording = getattr(submission, "audio", None)
        if recording is not None:
            try:
                spoken_text = transcribe(recording.getvalue(), recording.type or "audio/wav")
                prompt = "\n".join(text for text in (prompt, spoken_text.strip()) if text)
            except requests.exceptions.ConnectionError:
                st.error("API se connect nahi ho paya.")
            except Exception as e:
                st.error(f"Awaaz samajh nahi aayi, dobara bolo. ({e})")
        if attached is not None and not prompt:
            prompt = IMAGE_DEFAULT_TEXT
    else:
        prompt = submission
if st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None

# ---------------------------------------------------------------- Parrot + sound
pst = st.session_state.parrot
parrot_slot = st.empty()
parrot_slot.markdown(parrot_html(pst["mood"], pst["kind"], pst["n"]), unsafe_allow_html=True)

snd = st.session_state.pop("sound", None)
if snd and sound_on:
    snd_kind = snd.get("kind") if isinstance(snd, dict) else snd
    snd_seq = snd.get("seq", st.session_state.sound_seq) if isinstance(snd, dict) else st.session_state.sound_seq
    try:
        try:
            st.audio(
                make_wav(snd_kind),
                format="audio/wav",
                autoplay=True,
                key=f"parrot_sound_{snd_seq}",
            )
        except TypeError:
            st.audio(make_wav(snd_kind), format="audio/wav", autoplay=True)
    except TypeError:
        pass  # purana Streamlit: autoplay support nahi

# ---------------------------------------------------------------- Header
if st.session_state.messages or prompt:
    st.markdown(
        "<div class='hero compact'><h1>📚 Study Buddy Bot</h1>"
        "<p>Mushkil topics, aasan Roman Urdu mein</p></div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        "<div class='hero'><h1>📚 Study Buddy Bot</h1>"
        "<p>Assalam o alaikum! Koi bhi topic likho, main usay aasan Roman Urdu aur "
        "desi misalon se samjha deta hoon.</p>"
        "<span class='tag'>Roman Urdu</span><span class='tag'>4 modes</span>"
        "<span class='tag'>Beginner se Advanced tak</span></div>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------- Mode picker
st.markdown("<div class='section-label'>Mode chuno</div>", unsafe_allow_html=True)
options = list(MODES.keys())
if hasattr(st, "pills"):
    picked = st.pills("Mode", options, key="mode_pick", label_visibility="collapsed")
else:
    picked = st.radio("Mode", options, horizontal=True, key="mode_pick", label_visibility="collapsed")
mode = picked or st.session_state.last_mode
st.session_state.last_mode = mode
is_quiz = MODES[mode] == "quiz"

# Quiz mode: chat input ka text topic ban jata hai
if is_quiz and prompt:
    quiz_topic, prompt = prompt, None
    parrot_slot.markdown(parrot_html("thinking", "think", pst["n"] + 1), unsafe_allow_html=True)
    try:
        with st.spinner("Quiz ban raha hai..."):
            new_quiz = ask_quiz(quiz_topic, level, language)
    except requests.exceptions.ConnectionError:
        st.error("API se connect nahi ho paya. Kya `uvicorn api.main:app --reload` chal raha hai?")
    except Exception as e:
        st.error(f"Quiz nahi ban saka: {e}")
    else:
        st.session_state.quiz_id += 1
        new_quiz["id"] = st.session_state.quiz_id
        new_quiz["level"] = level
        st.session_state.quiz = new_quiz
        st.session_state.quiz_result = None
        st.rerun()

# ---------------------------------------------------------------- Screenshot upload
if not is_quiz and "accept_file" not in CHAT_INPUT_PARAMS:
    with st.expander("📷 Screenshot ya photo se poocho"):
        attached = st.file_uploader(
            "Code, diagram ya sawal ki image",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"img_{st.session_state.img_n}",
            label_visibility="collapsed",
        )
        if attached is not None:
            st.image(attached, width=260)
            st.button("🔍 Is image ko samjhao", key="img_go", on_click=set_pending, args=(IMAGE_DEFAULT_TEXT,))
            st.caption("Ya neeche apna sawal likho, image us ke saath chali jayegi.")

# ---------------------------------------------------------------- Voice input
if not is_quiz and "accept_audio" not in CHAT_INPUT_PARAMS:
    with st.expander("🎤 Bol kar poocho"):
        mic = st.audio_input("Mic dabao aur apna sawal bolo", key=f"mic_{st.session_state.mic_n}")
        if mic is not None and st.button("🗣️ Ye sawal bhejo", key="mic_go"):
            heard = None
            try:
                with st.spinner("Awaaz sun raha hoon..."):
                    heard = transcribe(mic.getvalue(), mic.type or "audio/wav")
            except requests.exceptions.ConnectionError:
                st.error("API se connect nahi ho paya.")
            except Exception as e:
                st.error(f"Awaaz samajh nahi aayi, dobara bolo. ({e})")
            if heard:
                st.session_state.mic_n += 1
                st.session_state.pending = heard
                st.rerun()

# ---------------------------------------------------------------- Welcome back
show_welcome = False
if (current_user() and not is_quiz and not st.session_state.messages
        and not prompt and not st.session_state.welcome_done):
    _sessions = fetch_sessions(current_user())
    _prog = fetch_progress(current_user())
    _weak = _prog.get("weak") or []
    if _sessions or _prog.get("topics"):
        show_welcome = True
        with st.container(border=True):
            st.markdown(f"### 👋 Wapas khush aamdeed, {current_email().split('@')[0]}!")
            if _sessions:
                st.markdown(f"**Aakhri baat:** {_sessions[0]['title']}")
            if _weak:
                st.markdown(f"**Kamzor topic:** {_weak[0]['topic']} ({_weak[0]['percent']}%)")
            c1, c2, c3 = st.columns(3)
            if _sessions:
                c1.button("▶️ Wahin se continue karo", key="wb_cont",
                          on_click=load_session, args=(_sessions[0]["session_id"],))
            if _weak:
                c2.button(f"🔁 {_weak[0]['topic'][:18]} samjhao", key="wb_rev",
                          on_click=revise_topic, args=(_weak[0]["topic"], "explain"))
                c2.button("📝 Is ka quiz do", key="wb_quiz",
                          on_click=revise_topic, args=(_weak[0]["topic"], "quiz"))
            c3.button("➕ Naya topic", key="wb_new", on_click=skip_welcome)

# ---------------------------------------------------------------- Empty state
if not is_quiz and not show_welcome and not st.session_state.messages and not prompt:
    cols = st.columns(3)
    cards = [
        ("🧠", "Step by step", "Mushkil concepts asaan tukron mein"),
        ("🍵", "Desi misalein", "Chai, cricket aur rickshaw se samjho"),
        ("📝", "Quiz & revision", "Khud ko test karo, parrot ke saath"),
    ]
    for col, (ic, t, d) in zip(cols, cards):
        col.markdown(
            f"<div class='fcard'><div class='ic'>{ic}</div><b>{t}</b><span>{d}</span></div>",
            unsafe_allow_html=True,
        )
    st.markdown("<div class='section-label'>Try karo</div>", unsafe_allow_html=True)
    grid = st.columns(2) + st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        grid[i].button(ex, key=f"ex{i}", on_click=set_pending, args=(ex,))

# ---------------------------------------------------------------- History
for m in ([] if is_quiz else st.session_state.messages):
    with st.chat_message(m["role"], avatar=AV_USER if m["role"] == "user" else AV_BOT):
        v = m.get("verdict")
        if v == "SAHI":
            st.markdown("<div class='vbadge ok'>✅ Sahi jawab</div>", unsafe_allow_html=True)
        elif v == "GHALAT":
            st.markdown("<div class='vbadge bad'>❌ Ghalat jawab</div>", unsafe_allow_html=True)
        if m.get("reteach"):
            st.markdown(
                f"<div class='vbadge re'>🔄 Teach Me Again #{m['reteach']}</div>",
                unsafe_allow_html=True,
            )
        if m.get("image"):
            st.image(m["image"], width=260)
        st.markdown(m["content"])
        if m.get("audio"):
            st.audio(m["audio"], format="audio/mp3", autoplay=bool(m.pop("autoplay", False)))

if (
    st.session_state.messages
    and st.session_state.messages[-1]["role"] == "assistant"
    and not prompt
    and not is_quiz
):
    st.button(
        "😕 Samajh nahi aya? Dobara samjhao",
        key="reteach_btn",
        on_click=set_pending,
        args=(RETEACH_TEXT,),
    )

if st.session_state.followups and not prompt and not is_quiz:
    st.markdown("<div class='section-label'>Aage kya poochna chahoge?</div>", unsafe_allow_html=True)
    fcols = st.columns(len(st.session_state.followups))
    for i, (col, f) in enumerate(zip(fcols, st.session_state.followups)):
        col.button(f, key=f"fu{i}", on_click=set_pending, args=(f,))

# ---------------------------------------------------------------- Quiz panel
if is_quiz:
    if st.session_state.quiz:
        render_quiz()
    else:
        st.info("📝 Quiz mode: neeche apna topic likho (jaise 'Python loops' ya 'Photosynthesis'), "
                "5 MCQs ka quiz ban jayega.")

# ---------------------------------------------------------------- Handle prompt
if prompt:
    st.session_state.followups = []
    has_answer = any(m["role"] == "assistant" for m in st.session_state.messages)
    if has_answer and CONFUSED_RE.search(prompt):
        st.session_state.reteach += 1
    else:
        st.session_state.reteach = 0
    round_no = st.session_state.reteach
    # history = pichli baat-cheet (naya sawal alag `message` ke taur par jata hai)
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages
    ]
    img_bytes = attached.getvalue() if attached is not None else None
    img_mime = attached.type if attached is not None else None
    user_msg = {"role": "user", "content": prompt}
    if img_bytes:
        user_msg["image"] = img_bytes
    st.session_state.messages.append(user_msg)
    with st.chat_message("user", avatar=AV_USER):
        if img_bytes:
            st.image(img_bytes, width=260)
        st.markdown(prompt)

    parrot_slot.markdown(parrot_html("thinking", "think", pst["n"] + 1), unsafe_allow_html=True)

    with st.chat_message("assistant", avatar=AV_BOT):
        placeholder = st.empty()
        try:
            with st.spinner("Study Buddy soch raha hai..."):
                if img_bytes:
                    full = ask_image(prompt, img_bytes, img_mime, level, personality, language,
                                     st.session_state.session_id)
                    st.session_state.img_n += 1  # uploader khali ho jaye
                else:
                    full = ask_api(prompt, history, mode, level, personality, language, round_no,
                                   st.session_state.session_id)
            verdict, body = strip_marker(full)
            if MODES[mode] != "quiz":
                verdict = None  # score sirf Quiz mode mein count hoga
            clean, followups = split_followups(body)
            placeholder.markdown(clean)
            audio = None
            if voice_reply:
                try:
                    with st.spinner("Awaaz bana raha hoon..."):
                        audio = speak(clean, language)
                except Exception:
                    audio = None  # awaaz na bane to bhi text jawab dikhta rahe
            st.session_state.messages.append(
                {"role": "assistant", "content": clean, "verdict": verdict, "reteach": round_no,
                 "audio": audio, "autoplay": bool(audio)}
            )
            st.session_state.followups = followups

            if verdict == "SAHI":
                mood, kind, sound = "happy", "correct", "happy"
                st.session_state.score["correct"] += 1
            elif verdict == "GHALAT":
                mood, kind, sound = "sad", "wrong", "sad"
                st.session_state.score["wrong"] += 1
            else:
                mood, kind, sound = "happy", ("reteach" if round_no else "answer"), "chirp"
            st.session_state.parrot = {"mood": mood, "kind": kind, "n": pst["n"] + 1}
            queue_parrot_sound(sound)
        except Exception as e:
            if isinstance(e, requests.exceptions.ConnectionError):
                st.error("API se connect nahi ho paya. Kya `uvicorn api.main:app --reload` chal raha hai?")
            else:
                st.error(f"Kuch masla ho gaya: {e}")
            st.session_state.messages.pop()
            st.session_state.parrot = {"mood": "sad", "kind": "error", "n": pst["n"] + 1}
            queue_parrot_sound("sad")
            parrot_slot.markdown(parrot_html("sad", "error", pst["n"] + 1), unsafe_allow_html=True)
            st.stop()
    st.rerun()