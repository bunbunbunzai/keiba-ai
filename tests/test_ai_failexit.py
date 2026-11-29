"""AIの呼び出しが続けて失敗して打ち切ったら、スクリプトが失敗で終わること（点検 P7）。"""
import subprocess
import sys
from pathlib import Path

SCRAPER = Path(__file__).resolve().parents[1] / "scraper"


def run(code):
    return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(SCRAPER)!r}); import ai; {code}"],
                          capture_output=True, text=True)


def test_exit_code_is_failure_after_repeated_api_errors():
    r = run("ai.FAILS[0] = 3; print('made 0')")
    assert r.returncode == 1
    assert "made 0" in r.stdout


def test_normal_exit_is_success():
    assert run("ai.FAILS[0] = 0").returncode == 0


def test_explicit_exit_code_is_kept():
    assert run("ai.FAILS[0] = 0; sys.exit(3)").returncode == 3
