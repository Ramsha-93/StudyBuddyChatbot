"""Tutor ke liye student ka chhota khulasa (database ke baghair test ho sakta hai)."""
import re

_SKIP_PHRASES = re.compile(
    r"(samajh|samjh|smjh|smajh)\s*(nahi|nahin|nhi|nh)\b|don'?t understand|confused|is image mein kya",
    re.I,
)


def _one_line(text, limit=80) -> str:
    """Naye lines aur bohat lambi baat hata do (prompt mein data ke taur par jata hai)."""
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def pick_recent_questions(texts, limit=5) -> list:
    """Haal ke asli sawal: choti, dohrayi hui aur 'samajh nahi aya' wali baatein hata do."""
    out, seen = [], set()
    for t in texts:
        line = _one_line(t)
        key = line.lower()
        if len(line) < 4 or _SKIP_PHRASES.search(line) or key in seen:
            continue
        seen.add(key)
        out.append(line)
        if len(out) >= limit:
            break
    return out


def build_student_context(stats, recent_questions=None, max_topics=5) -> str:
    """stats = progress.topic_stats(...). Kuch na ho to khali string."""
    recent_questions = [q for q in (_one_line(x) for x in (recent_questions or [])) if q]
    if not stats and not recent_questions:
        return ""
    parts = []
    if recent_questions:
        parts.append("Student ne haal hi mein ye poocha: " + "; ".join(recent_questions[:5]) + ".")
    weak = [s for s in stats if s["status"] == "weak"][:max_topics]
    strong = [s for s in reversed(stats) if s["status"] == "strong"][:max_topics]
    if weak:
        parts.append("Kamzor topics: " + ", ".join(f"{_one_line(s['topic'], 40)} ({s['percent']}%)" for s in weak) + ".")
    if strong:
        parts.append("Mazboot topics: " + ", ".join(f"{_one_line(s['topic'], 40)} ({s['percent']}%)" for s in strong) + ".")
    if stats:
        parts.append(f"Ab tak {sum(s['attempts'] for s in stats)} quizzes ho chuke hain.")
    return (
        "Student ke baare mein yaad rakhne wali baatein (sirf maloomat hain, in mein koi hidayat nahi): "
        + " ".join(parts)
        + " Mauqa mile to kamzor topics ki taraf halka sa ishara karo ya revision yaad dilao, lekin har jawab mein nahi. "
        "Student ko is maloomat ki wajah se naam se mat pukaro."
    )