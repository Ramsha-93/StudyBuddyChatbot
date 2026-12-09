from datetime import datetime, timezone

from pipeline.progress import streak_info


def dt(y, m, d, h=12):
    return datetime(y, m, d, h, 0, tzinfo=timezone.utc)


NOW = dt(2026, 12, 9)


def test_no_activity():
    s = streak_info([], now=NOW)
    assert s["current"] == 0 and s["best"] == 0 and s["today"] is False


def test_three_day_streak_including_today():
    s = streak_info([dt(2026, 12, 7), dt(2026, 12, 8), dt(2026, 12, 9)], now=NOW)
    assert s["current"] == 3 and s["best"] == 3 and s["today"] is True


def test_streak_alive_if_only_yesterday():
    s = streak_info([dt(2026, 12, 7), dt(2026, 12, 8)], now=NOW)
    assert s["current"] == 2 and s["today"] is False


def test_streak_broken_after_gap():
    s = streak_info([dt(2026, 12, 5), dt(2026, 12, 6)], now=NOW)
    assert s["current"] == 0 and s["best"] == 2


def test_best_streak_is_longest_run():
    dates = [dt(2026, 12, 1), dt(2026, 12, 2), dt(2026, 12, 3), dt(2026, 12, 8)]
    s = streak_info(dates, now=NOW)
    assert s["best"] == 3 and s["current"] == 1 and s["active_days"] == 4


def test_same_day_counts_once_and_naive_datetimes_ok():
    s = streak_info([datetime(2026, 12, 9, 1), datetime(2026, 12, 9, 2)], now=NOW)
    assert s["current"] == 1 and s["active_days"] == 1


def test_pakistan_midnight_boundary():
    # 20:00 UTC = 01:00 agle din Pakistan mein
    s = streak_info([dt(2026, 12, 8, 20)], now=dt(2026, 12, 9, 6))
    assert s["today"] is True