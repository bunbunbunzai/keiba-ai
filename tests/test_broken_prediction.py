"""壊れた予想ファイルが1つあっても、ほかのレースの採点・買い目・補正を止めないこと（監査 H4）。"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import bets  # noqa: E402
import blend  # noqa: E402
import live  # noqa: E402
import score  # noqa: E402

D = "20991231"  # ワイドの決まりの日付で、発走前のまま（frozen にならない）
ODDS = {1: 12.0, 2: 30.0, 3: 2.5, 4: 50.0, 5: 6.0, 6: 80.0, 7: 4.0, 8: 20.0}
BROKEN = '{"race_id": "B", "marks": {"◎": 3'   # 書きかけで切れた JSON


def good(rid="A", **kw) -> dict:
    p = {"race_id": rid, "results_key": rid, "confidence": "B", "marks": {"◎": 3, "〇": 7, "▲": 5, "△": [1, 8]},
         "horses": [{"number": n, "score": 40 - n} for n in ODDS], "bets": []}
    p.update(kw)
    return p


@pytest.fixture
def repo(monkeypatch, tmp_path):
    """一時フォルダに data/ と predictions/ を置く。B.json は壊れている。"""
    data = tmp_path / "data"
    for m in (score, bets, blend):
        monkeypatch.setattr(m, "DATA_DIR", data)
        monkeypatch.setattr(m, "ROOT", tmp_path)
    for d in (tmp_path / "predictions" / D, data / "races" / D, data / "results" / D):
        d.mkdir(parents=True)
    for rid in ("A", "B", "C"):
        (data / "races" / D / f"{rid}.json").write_text(json.dumps(
            {"post_time": "15:00", "horses": [{"number": n, "odds": o} for n, o in ODDS.items()]}), encoding="utf-8")
    (tmp_path / "predictions" / D / "B.json").write_text(BROKEN, encoding="utf-8")
    return tmp_path


def put(repo, pred):
    (repo / "predictions" / D / f"{pred['race_id']}.json").write_text(json.dumps(pred, ensure_ascii=False), encoding="utf-8")


def result(repo, rid):
    (repo / "data" / "results" / D / f"{rid}.json").write_text(json.dumps(
        {"payouts": {"ワイド": [{"combo": "3-7", "yen": 300}]}, "rows": [{"finish": "1", "number": 3}]}), encoding="utf-8")


def pred_on_disk(repo, rid):
    return json.loads((repo / "predictions" / D / f"{rid}.json").read_text(encoding="utf-8"))


# --- 採点 ---
def test_score_run_scores_the_other_races_and_reports_the_broken_file(repo):
    for rid in ("A", "C"):
        put(repo, good(rid, bets=[{"type": "ワイド", "combo": "3-7"}]))
        result(repo, rid)
    s = score.run(D)
    assert (s["races_scored"], s["stake"], s["return"]) == (2, 200, 600)
    assert s["bad_predictions"] == ["B.json"]
    assert [r["race_id"] for r in s["races"]] == ["A", "B", "C"] and "異常" in s["races"][1]["status"]
    assert json.loads((repo / "data" / "results" / D / "score.json").read_text(encoding="utf-8"))["races_scored"] == 2
    assert (repo / "results_ledger.csv").read_text(encoding="utf-8").count(D) == 2


@pytest.mark.parametrize("bad_bet", [{"type": "ワイド", "combo": "1-x"}, {"combo": "3-7"}, {"type": "ワイド", "combo": None}])
def test_score_run_survives_a_malformed_bet(repo, bad_bet):
    (repo / "predictions" / D / "B.json").unlink()
    put(repo, good("A", bets=[{"type": "ワイド", "combo": "3-7"}]))
    put(repo, good("C", bets=[bad_bet]))
    result(repo, "A")
    result(repo, "C")
    s = score.run(D)
    assert s["races_scored"] == 1 and s["bad_predictions"] == ["C.json"]


def test_score_run_has_no_bad_predictions_on_a_clean_day(repo):
    (repo / "predictions" / D / "B.json").unlink()
    put(repo, good("A"))
    assert score.run(D)["bad_predictions"] == []


def _score_cli(repo):
    env = dict(os.environ, KEIBA_DATA_DIR=str(repo / "data"))
    return subprocess.run([sys.executable, str(ROOT / "scraper" / "score.py"), "--date", D], env=env, text=True, capture_output=True)


def test_score_cli_saves_then_exits_2_when_a_prediction_is_broken(repo):
    put(repo, good("A", bets=[{"type": "ワイド", "combo": "3-7"}]))
    result(repo, "A")
    r = _score_cli(repo)
    assert r.returncode == score.EXIT_BAD_PREDICTION == 2
    assert "::error::" in r.stdout and "B.json" in r.stdout
    assert (repo / "data" / "results" / D / "score.json").exists()


def test_score_cli_exits_0_on_a_clean_day(repo):
    (repo / "predictions" / D / "B.json").unlink()
    put(repo, good("A"))
    assert _score_cli(repo).returncode == 0


# --- 買い目・補正 ---
def test_bets_apply_skips_the_broken_file_and_writes_the_rest(repo, capsys):
    put(repo, good("A", blend={"kind": "オッズ込み", "ai_marks": {"◎": 3, "〇": 7, "▲": 5, "△": [1, 8]}}))
    put(repo, good("C", blend={"kind": "オッズ込み", "ai_marks": {"◎": 3, "〇": 7, "▲": 5, "△": [1, 8]}}))
    assert bets.apply(D, write=True) == ["A", "C"]
    assert [b["combo"] for b in pred_on_disk(repo, "C")["bets"]] == ["1-3-5", "1-3-7", "3-5-7", "3-5-8", "3-7-8"]  # 自信度Bなので3連複
    assert "::warning::" in capsys.readouterr().out
    assert (repo / "predictions" / D / "B.json").read_text(encoding="utf-8") == BROKEN   # 壊れたファイルには触らない


def test_blend_apply_skips_the_broken_file_and_writes_the_rest(repo, capsys):
    put(repo, good("A"))
    put(repo, good("C"))
    blend.apply(D, write=True)
    assert pred_on_disk(repo, "A").get("blend") and pred_on_disk(repo, "C").get("blend")
    assert "::warning::" in capsys.readouterr().out


# --- ライブ集計 ---
class Calls:
    def __init__(self, score_rc):
        self.score_rc, self.pushes = score_rc, 0

    def sh(self, *cmd, check=False):
        return subprocess.CompletedProcess(cmd, self.score_rc if "scraper/score.py" in cmd else 0, "", "")

    def push(self, date, n):
        self.pushes += 1
        return True


def _flush(monkeypatch, tmp_path, score_rc):
    calls = Calls(score_rc)
    monkeypatch.setattr(live, "DATA_DIR", tmp_path)
    monkeypatch.setattr(live, "sh", calls.sh)
    monkeypatch.setattr(live, "push", calls.push)
    monkeypatch.setattr(live, "SCORE_PROBLEM", "")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    before = live.state(D)
    d = tmp_path / "results" / D
    d.mkdir(parents=True)
    (d / "jra_1.json").write_text(json.dumps({"rows": [], "payouts": {"単勝": [{"combo": "3", "yen": 300}]}}), encoding="utf-8")
    return calls, before, live.flush(D, before)


def test_live_still_publishes_results_when_one_prediction_is_broken(monkeypatch, tmp_path):
    calls, before, after = _flush(monkeypatch, tmp_path, score.EXIT_BAD_PREDICTION)
    assert calls.pushes == 1 and after != before
    assert live.SCORE_PROBLEM   # 終了時に失敗で終える（alert.yml が知らせる）


def test_live_remembers_a_scoring_failure(monkeypatch, tmp_path):
    calls, before, after = _flush(monkeypatch, tmp_path, 1)
    assert calls.pushes == 0 and after == before
    assert live.SCORE_PROBLEM


def test_live_clears_the_problem_after_a_clean_scoring(monkeypatch, tmp_path):
    _flush(monkeypatch, tmp_path, 0)
    assert live.SCORE_PROBLEM == ""


def test_live_main_fails_at_the_end_when_scoring_had_a_problem(monkeypatch):
    monkeypatch.setattr(live, "cycle", lambda date: None)
    monkeypatch.setattr(live, "kick_social", lambda date: None)
    monkeypatch.setattr(live, "SCORE_PROBLEM", "予想ファイルの異常")
    monkeypatch.setattr(live, "PUSH_FAILED", False)
    monkeypatch.setattr(sys, "argv", ["live.py", "--date", "20200101", "--until", "00:01"])
    with pytest.raises(SystemExit) as e:
        live.main()
    assert e.value.code == 1


def test_daily_score_job_saves_before_reporting_a_broken_prediction():
    import yaml
    steps = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8"))["jobs"]["score"]["steps"]
    i = next(n for n, s in enumerate(steps) if "score.py" in str(s.get("run", "")))
    assert steps[i].get("continue-on-error") is True and steps[i].get("id")
    assert any("exit 1" in str(s.get("run", "")) and steps[i]["id"] in str(s.get("if", "")) for s in steps[i + 1:])
    assert any(s.get("name") == "保存" for s in steps[i + 1:])
