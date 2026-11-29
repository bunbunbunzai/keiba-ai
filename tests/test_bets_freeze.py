"""発走時刻が読めない・結果が出たレースの予想を書き換えないことの検査（点検 P15）。"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import bets  # noqa: E402

D = "20991231"
NOW = datetime(2099, 12, 31, 12, 0, tzinfo=bets.JST)


def res(tmp, rid, payouts):
    f = tmp / "results" / D / f"{rid}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"payouts": payouts}), encoding="utf-8")


def test_open_before_cutoff(monkeypatch, tmp_path):
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path)
    assert not bets.frozen(D, "r1", {"post_time": "15:00"}, {"bet_note": ""}, NOW, "bet_note")


def test_locked_after_cutoff(monkeypatch, tmp_path):
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path)
    assert bets.frozen(D, "r1", {"post_time": "12:10"}, {}, NOW, "bet_note")


def test_unknown_time_freezes_an_already_published_prediction(monkeypatch, tmp_path):
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path)
    assert bets.frozen(D, "r1", {"post_time": ""}, {"bet_note": ""}, NOW, "bet_note")


def test_unknown_time_still_allows_the_first_write(monkeypatch, tmp_path):
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path)
    assert not bets.frozen(D, "r1", {"post_time": None}, {}, NOW, "bet_note")


def test_result_received_freezes_even_with_future_time(monkeypatch, tmp_path):
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path)
    res(tmp_path, "r1", {"単勝": [{"combo": "1", "yen": 200}]})
    assert bets.frozen(D, "r1", {"post_time": "23:00"}, {}, NOW, "bet_note")
