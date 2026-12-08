"""Quiz ke natijon se kamzor topics aur revision plan (database ke baghair test ho sakta hai)."""
from datetime import datetime, timezone

WEAK_BELOW = 60     # is se kam percent = weak
STRONG_FROM = 80    # is se zyada = strong


def topic_stats(results: list) -> list:
    """Quiz results ko topic ke hisaab se jama karo. Sab se kamzor topic pehle."""
    groups = {}
    for r in results:
        name = (r.get("topic") or "").strip()
        if not name:
            continue
        g = groups.setdefault(
            name.lower(),
            {"topic": name, "correct": 0, "total": 0, "attempts": 0, "last_at": None},
        )
        g["correct"] += r.get("correct", 0)
        g["total"] += r.get("total", 0)
        g["attempts"] += 1
        at = r.get("created_at")
        if at is not None and (g["last_at"] is None or at > g["last_at"]):
            g["last_at"] = at
    out = []
    for g in groups.values():
        pct = round(100 * g["correct"] / g["total"]) if g["total"] else 0
        status = "weak" if pct < WEAK_BELOW else ("strong" if pct >= STRONG_FROM else "okay")
        out.append({**g, "percent": pct, "status": status})
    return sorted(out, key=lambda x: x["percent"])


def days_since(at, now=None):
    if at is None:
        return None
    now = now or datetime.now(timezone.utc)
    if at.tzinfo is None:  # MongoDB naive UTC deta hai
        at = at.replace(tzinfo=timezone.utc)
    return max((now - at).days, 0)


def revision_plan(stats: list, now=None) -> list:
    """Kis topic ko kab revise karna hai (Roman Urdu mein)."""
    plan = []
    for s in stats:
        days = days_since(s.get("last_at"), now)
        topic, pct = s["topic"], s["percent"]
        if s["status"] == "weak":
            action = f"Aaj {topic} revise karo"
            reason = f"Quizzes mein sirf {pct}% sahi the. Pehle Teach Me Again se samjho, phir dobara quiz do."
        elif s["status"] == "okay" and days is not None and days >= 3:
            action = f"{topic} ka dobara quiz do"
            reason = f"{pct}% sahi the aur {days} din ho gaye."
        elif s["status"] == "strong" and days is not None and days >= 7:
            action = f"{topic} ka halka revision karo"
            reason = f"{pct}% sahi the, lekin {days} din ho gaye, bhoolne se pehle dohra lo."
        else:
            continue
        plan.append({"topic": topic, "percent": pct, "status": s["status"],
                     "action": action, "reason": reason})
    order = {"weak": 0, "okay": 1, "strong": 2}
    return sorted(plan, key=lambda p: (order[p["status"]], p["percent"]))


def overall(stats: list) -> dict:
    """User ke sab quizzes ka kul hisaab."""
    correct = sum(s["correct"] for s in stats)
    total = sum(s["total"] for s in stats)
    return {
        "correct": correct,
        "wrong": total - correct,
        "total": total,
        "percent": round(100 * correct / total) if total else 0,
    }