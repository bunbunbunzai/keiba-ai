"""daily の対象日・フェーズの決め方（scripts/daily_plan.sh）の検査（点検 P4・P11）。"""
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "daily_plan.sh"
JST = timezone(timedelta(hours=9))


def plan(phase="", date="", schedule="", now="2026-11-29 22:17"):
    t = int(datetime.strptime(now, "%Y-%m-%d %H:%M").replace(tzinfo=JST).timestamp())
    r = subprocess.run(["bash", str(SCRIPT), phase, date, schedule], capture_output=True, text=True,
                       env={**os.environ, "NOW_EPOCH": str(t)})
    out = dict(l.split("=", 1) for l in r.stdout.split() if "=" in l)
    return r.returncode, out


def test_night_on_time():
    assert plan(schedule="17 13 * * *") == (0, {"phase": "night", "date": "20261129"})


def test_night_started_after_midnight_scores_the_previous_day():
    assert plan(schedule="17 13 * * *", now="2026-11-30 00:40")[1]["date"] == "20261129"


def test_eve_targets_tomorrow():
    assert plan(schedule="41 9 * * *", now="2026-11-29 18:41")[1] == {"phase": "eve", "date": "20261130"}


def test_eve_delayed_past_midnight_still_targets_the_same_race_day():
    assert plan(schedule="41 9 * * *", now="2026-11-30 00:10")[1]["date"] == "20261130"


def test_morning():
    assert plan(schedule="51 22 * * *", now="2026-11-30 07:51")[1] == {"phase": "morn", "date": "20261130"}


def test_manual_with_date_is_kept():
    assert plan("night", "20261128", now="2026-11-30 00:40")[1] == {"phase": "night", "date": "20261128"}


def test_unknown_phase_fails():
    assert plan("nite")[0] != 0


def test_bad_date_fails():
    assert plan("night", "2026-11-28")[0] != 0
    assert plan("night", "20261131")[0] != 0
