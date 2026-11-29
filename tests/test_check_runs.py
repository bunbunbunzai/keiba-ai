"""開催日ごとの取得の完了印の見張り（scripts/check_runs.py、点検 P5）。"""
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_runs.py"


def run(tmp, date, files):
    d = tmp / "data" / "runs" / date
    d.mkdir(parents=True)
    for f in files:
        (d / f).write_text("x")
    return subprocess.run([sys.executable, str(SCRIPT), "--date", date, "--root", str(tmp)], capture_output=True, text=True)


ALL = [f"{p}-{s}.done" for p in ("eve", "morn", "noon", "mid", "night") for s in ("jra", "rakuten")]


def test_all_present(tmp_path):
    r = run(tmp_path, "20261129", ALL)
    assert r.returncode == 0, r.stdout


def test_missing_phase_is_reported(tmp_path):
    r = run(tmp_path, "20261129", [f for f in ALL if f != "noon-rakuten.done"])
    assert r.returncode == 1
    assert "noon-rakuten" in r.stdout
