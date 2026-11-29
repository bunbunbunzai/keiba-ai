"""ライブ集計（scraper/live.py）の再採点のきっかけと、失敗時の扱いの検査（点検 P1・P14）。

- 払戻のある件数が同じでも、着順・払戻が訂正されたら採点し直す
- 採点や保存に失敗したら比較の基準を進めず、次の周回でやり直す
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import live  # noqa: E402

DATE = "20991231"


def write(tmp, rid, rows, payouts):
    d = tmp / "results" / DATE
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{rid}.json").write_text(json.dumps({"race_id": rid, "rows": rows, "payouts": payouts}, ensure_ascii=False))


PAY = {"単勝": [{"combo": "3", "yen": 300}]}
TOP5 = [{"number": n, "finish": str(i + 1)} for i, n in enumerate([3, 1, 5, 7, 2])]
FULL = TOP5 + [{"number": n, "finish": str(i + 6)} for i, n in enumerate([4, 6, 8])]


class Calls:
    def __init__(self, score_rc=0, push_ok=True):
        self.cmds, self.pushes, self.score_rc, self.push_ok = [], 0, score_rc, push_ok

    def sh(self, *cmd, check=False):
        self.cmds.append(cmd)
        rc = self.score_rc if "scraper/score.py" in cmd else 0
        return subprocess.CompletedProcess(cmd, rc, "", "")

    def push(self, date, n):
        self.pushes += 1
        return self.push_ok


def patch(monkeypatch, tmp_path, calls):
    monkeypatch.setattr(live, "DATA_DIR", tmp_path)
    monkeypatch.setattr(live, "sh", calls.sh)
    monkeypatch.setattr(live, "push", calls.push)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def scored(calls):
    return sum("scraper/score.py" in c for c in calls.cmds)


def test_rescored_when_finish_order_is_corrected_without_new_payouts(monkeypatch, tmp_path):
    calls = Calls()
    patch(monkeypatch, tmp_path, calls)
    empty = live.state(DATE)
    write(tmp_path, "jra_1", TOP5, PAY)
    base = live.flush(DATE, empty)
    write(tmp_path, "jra_1", FULL, PAY)  # 速報（上位5頭）→全着順。払戻のある件数は1のまま
    live.flush(DATE, base)
    assert scored(calls) == 2


def test_not_rescored_when_nothing_changed(monkeypatch, tmp_path):
    calls = Calls()
    patch(monkeypatch, tmp_path, calls)
    empty = live.state(DATE)
    write(tmp_path, "jra_1", FULL, PAY)
    base = live.flush(DATE, empty)
    live.flush(DATE, base)
    assert scored(calls) == 1


def test_base_not_advanced_when_scoring_fails(monkeypatch, tmp_path):
    calls = Calls(score_rc=1)
    patch(monkeypatch, tmp_path, calls)
    before = live.state(DATE)
    write(tmp_path, "jra_1", FULL, PAY)
    after = live.flush(DATE, before)
    assert after == before
    assert calls.pushes == 0


def test_base_not_advanced_when_push_fails(monkeypatch, tmp_path):
    calls = Calls(push_ok=False)
    patch(monkeypatch, tmp_path, calls)
    before = live.state(DATE)
    write(tmp_path, "jra_1", FULL, PAY)
    assert live.flush(DATE, before) == before


def test_confirmed_counts_races_with_payouts(monkeypatch, tmp_path):
    monkeypatch.setattr(live, "DATA_DIR", tmp_path)
    write(tmp_path, "jra_1", FULL, PAY)
    write(tmp_path, "jra_2", TOP5, {})
    assert live.confirmed(DATE) == 1


def test_successor_needed_when_time_remains():
    from datetime import datetime
    t = datetime(2026, 11, 29, 15, 0, tzinfo=live.JST)
    assert live.successor_needed(t, t.replace(hour=21, minute=25))
    assert not live.successor_needed(t.replace(hour=21, minute=20), t.replace(hour=21, minute=25))
