"""1日5回のデータ取得（daily.yml）の後ろに続けて起動する処理の決め方（scripts/daily_chain.sh）と、その起動のしかたの検査。

GitHubの時刻指定（schedule）は半日ほど遅れるので、枠順・登録馬・重賞の更新は、時刻どおりに動く daily の後ろに続けて起動する（2026-12-03）。

実行: python -m pytest tests/test_daily_chain.py -q
"""
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "daily_chain.sh"
WF = ROOT / ".github" / "workflows"
PHASES = ("morn", "noon", "mid", "eve", "night")


def chain(phase):
    r = subprocess.run(["bash", str(SCRIPT), phase], capture_output=True, text=True)
    return r.returncode, [l for l in r.stdout.splitlines() if l.strip()]


def workflow(name):
    doc = yaml.safe_load((WF / name).read_text(encoding="utf-8"))
    doc["on"] = doc.get("on") or doc.get(True)  # YAML は on を真偽値として読む
    return doc


def test_morning_starts_nothing():
    assert chain("morn") == (0, [])


def test_noon_and_evening_check_the_draw():
    assert chain("noon") == (0, ["waku.yml"])
    assert chain("eve") == (0, ["waku.yml"])


def test_afternoon_also_fetches_entries():
    assert chain("mid") == (0, ["waku.yml", "entries.yml"])


def test_night_also_updates_graded():
    assert chain("night") == (0, ["waku.yml", "graded.yml mode=all", "short.yml mode=auto"])


def test_unknown_phase_fails():
    assert chain("nite")[0] != 0
    assert chain("")[0] != 0


def test_every_chained_workflow_can_be_started_by_hand():
    seen = 0
    for ph in PHASES:
        for line in chain(ph)[1]:
            name, *args = line.split()
            assert (WF / name).exists(), f"{name} が無い"
            on = workflow(name)["on"]
            assert "workflow_dispatch" in on, f"{name} は手で起動できない"
            inputs = (on["workflow_dispatch"] or {}).get("inputs") or {}
            for a in args:
                key, _, val = a.partition("=")
                assert key in inputs and val, f"{name} に入力 {key} が無い"
            seen += 1
    assert seen >= 6


def test_chain_runs_only_for_punctual_starts():
    job = workflow("daily.yml")["jobs"]["chain"]
    cond = str(job["if"])
    assert "github.event_name == 'workflow_dispatch'" in cond  # 予備の回（schedule）では起動しない
    assert "inputs.date == ''" in cond                         # 日付を手で入れた取り直しでは起動しない
    needs = job["needs"] if isinstance(job["needs"], list) else [job["needs"]]
    assert needs == ["plan"]                                    # データ取得の終わりを待たない
    runs = " ".join(s.get("run", "") for s in job["steps"])
    assert "scripts/daily_chain.sh" in runs and "gh workflow run" in runs
    assert workflow("daily.yml")["permissions"]["actions"] == "write"


def test_draw_fetch_has_its_own_queue():
    # 同じ concurrency グループは待ちを1つしか持てず、3つ重なると待っていた1つが消える
    assert workflow("waku.yml")["concurrency"]["group"] != workflow("entries.yml")["concurrency"]["group"]


if __name__ == "__main__":
    import sys

    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
