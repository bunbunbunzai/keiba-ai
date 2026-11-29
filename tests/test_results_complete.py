"""地方の確定結果の取得完了条件と、取り直しの失敗で前の値を消さないことの検査（点検 P12）。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import common  # noqa: E402
import results  # noqa: E402

PAY = {"単勝": [{"combo": "8", "yen": 300}]}
ROWS_NO_POS4 = [{"finish": "1", "number": 8, "pos4": None}, {"finish": "2", "number": 4, "pos4": None}]
ROWS_POS4 = [{"finish": "1", "number": 8, "pos4": 2}, {"finish": "2", "number": 4, "pos4": 1}]
BANEI = "202611290304170501"   # 帯広（ばんえい）。4コーナーがない
KANAZAWA = "202611032218130404"


def put(tmp, rid, **d):
    f = tmp / f"{rid}.json"
    f.write_text(json.dumps({"race_id": rid, **d}, ensure_ascii=False), encoding="utf-8")
    return f


def test_banei_is_complete_without_corner_positions(tmp_path):
    assert results.has_full_result(put(tmp_path, BANEI, payouts=PAY, rows=ROWS_NO_POS4, tries=1))


def test_flat_race_waits_for_corner_positions_on_early_tries(tmp_path):
    assert not results.has_full_result(put(tmp_path, KANAZAWA, payouts=PAY, rows=ROWS_NO_POS4, tries=1))


def test_flat_race_accepts_missing_corners_after_a_few_tries(tmp_path):
    assert results.has_full_result(put(tmp_path, KANAZAWA, payouts=PAY, rows=ROWS_NO_POS4, tries=3))


def test_flat_race_with_corners_is_complete(tmp_path):
    assert results.has_full_result(put(tmp_path, KANAZAWA, payouts=PAY, rows=ROWS_POS4, tries=1))


def test_payouts_without_rows_is_not_complete(tmp_path):
    assert not results.has_full_result(put(tmp_path, BANEI, payouts=PAY, rows=[], tries=5))


class Boom:
    def get(self, url):
        raise ConnectionError("timeout")


def test_failed_refetch_keeps_previous_payouts_and_rows(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(results, "DATA_DIR", tmp_path)
    date = "20261103"
    prev = {"source": "rakuten", "date": date, "race_id": KANAZAWA, "tries": 2, "payouts": PAY, "rows": ROWS_NO_POS4}
    out = results.fetch_one(Boom(), date, KANAZAWA, prev)
    saved = json.loads((tmp_path / "results" / date / f"{KANAZAWA}.json").read_text(encoding="utf-8"))
    assert saved["payouts"] == PAY and saved["rows"] == ROWS_NO_POS4
    assert saved["tries"] == 3 and "timeout" in saved["last_error"]
    assert results.has_payouts(tmp_path / "results" / date / f"{KANAZAWA}.json")
    assert out == saved
