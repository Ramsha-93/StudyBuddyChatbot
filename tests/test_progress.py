from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

import api.main as main
import pipeline.db as db
import pipeline.progress as progress

client = TestClient(main.app)
NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)


def rec(topic, correct, total, days_ago):
    return {"topic": topic, "correct": correct, "total": total,
            "created_at": NOW - timedelta(days=days_ago)}


def test_topic_stats_groups_and_labels():
    stats = progress.topic_stats(
        [rec("Functions", 2, 5, 1), rec("functions", 2, 5, 3), rec("Loops", 5, 5, 1)]
    )
    by = {s["topic"].lower(): s for s in stats}
    assert by["functions"]["percent"] == 40
    assert by["functions"]["status"] == "weak" and by["functions"]["attempts"] == 2
    assert by["loops"]["status"] == "strong"
    assert stats[0]["topic"].lower() == "functions"  # kamzor sab se pehle


def test_no_results_gives_empty():
    assert progress.topic_stats([]) == []


def test_revision_plan_orders_weak_first():
    stats = progress.topic_stats([rec("Loops", 5, 5, 10), rec("Functions", 1, 5, 1)])
    plan = progress.revision_plan(stats, now=NOW)
    assert plan[0]["topic"] == "Functions" and "Aaj" in plan[0]["action"]
    assert plan[1]["topic"] == "Loops"  # strong lekin 10 din purana


def test_revision_plan_skips_fresh_strong():
    stats = progress.topic_stats([rec("Loops", 5, 5, 1)])
    assert progress.revision_plan(stats, now=NOW) == []


def test_days_since_handles_naive_datetime():
    naive = datetime(2026, 12, 1)  # MongoDB aisa deta hai
    assert progress.days_since(naive, now=NOW) == 7


def test_summary_endpoint(monkeypatch):
    monkeypatch.setattr(
        db, "get_all_quiz_results",
        lambda user, limit=200: [rec("Functions", 1, 5, 0), rec("Loops", 5, 5, 0)],
    )
    monkeypatch.setattr(db, "get_activity_dates", lambda user: [])
    r = client.get("/progress/summary")
    body = r.json()
    assert r.status_code == 200 and body["user_id"] == "test-user"
    assert [t["topic"] for t in body["weak"]] == ["Functions"]
    assert body["plan"][0]["topic"] == "Functions"
    assert [quiz["topic"] for quiz in body["recent"]] == ["Functions", "Loops"]


def test_overall_adds_up_all_topics():
    stats = progress.topic_stats([rec("Functions", 2, 5, 1), rec("Loops", 3, 5, 1)])
    assert progress.overall(stats) == {"correct": 5, "wrong": 5, "total": 10, "percent": 50}


def test_overall_with_no_quizzes():
    assert progress.overall([]) == {"correct": 0, "wrong": 0, "total": 0, "percent": 0}


def test_summary_includes_overall_per_user(monkeypatch):
    from api.auth import get_current_user_id

    data = {
        "ali": [rec("Loops", 5, 5, 0)],
        "sara": [rec("Loops", 1, 5, 0)],
    }
    monkeypatch.setattr(db, "get_all_quiz_results", lambda user, limit=200: data[user])
    main.app.dependency_overrides[get_current_user_id] = lambda: "ali"
    assert client.get("/progress/summary").json()["overall"]["percent"] == 100
    main.app.dependency_overrides[get_current_user_id] = lambda: "sara"
    assert client.get("/progress/summary").json()["overall"]["percent"] == 20