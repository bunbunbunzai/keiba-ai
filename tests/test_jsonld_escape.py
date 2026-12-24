"""JSON-LD の中身で <script> が途中で閉じないようにする（監査 M4）。

レース名・馬名・AIが書いた要約など、外から来る文字列をそのまま <script> に入れている。
値に </script> や <!-- があると、そこでスクリプトが終わり、後ろが HTML として解釈される。
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build


def body(html):
    m = re.fullmatch(r'<script type="application/ld\+json">(.*)</script>', html, re.S)
    assert m, html
    return m.group(1)


def test_script_closing_tag_in_a_value_does_not_end_the_script():
    out = build.jsonld({"name": "テスト</script><script>alert(1)</script>記念"})
    assert out.count("</script>") == 1 and out.endswith("</script>")
    assert "</" not in body(out)


def test_html_comment_opener_is_escaped():
    assert "<!--" not in body(build.jsonld({"name": "<!--<script>"}))


def test_escaped_output_still_parses_to_the_same_data():
    obj = {"@type": "Article", "headline": "A</script>B <!-- C & D < E", "n": [1, "</p>"]}
    assert json.loads(body(build.jsonld(obj))) == obj


def test_ordinary_values_are_written_exactly_as_before():
    obj = {"@context": "https://schema.org", "name": "有馬記念（G1）& 中山 2500m", "url": "https://www.ai-keiba-log.com/a/"}
    assert build.jsonld(obj) == f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
