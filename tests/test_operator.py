import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _operator_html() -> str:
    src = (ROOT / "site" / "build.py").read_text(encoding="utf-8")
    start = src.index('OPERATOR = f"""')
    end = src.index('"""', start + len('OPERATOR = f"""'))
    return src[start:end]


def test_operator_shows_handle_and_intro():
    html = _operator_html()
    assert "全頭ログの中の人" in html
    assert "<h2>運営者について</h2>" in html
    assert "回収率まで記録" in html
    assert "運営者（個人）" not in html
