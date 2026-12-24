"""出馬表の取得が空・一部失敗のときに成功扱いにしないことの検査（点検 P2・P13）。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import common  # noqa: E402
import jra_cards  # noqa: E402
import parse_rakuten  # noqa: E402
import rakuten  # noqa: E402


# --- 中央 ---
def test_jra_ok_on_a_normal_day():
    assert jra_cards.verdict(expected=36, pages=3, written=36, empty=0) is None


def test_jra_ok_on_a_day_without_racing():
    assert jra_cards.verdict(expected=0, pages=0, written=0, empty=0) is None


def test_jra_fails_when_meetings_found_but_nothing_written():
    assert jra_cards.verdict(expected=0, pages=2, written=0, empty=0)


def test_jra_fails_when_yesterdays_cards_exist_but_today_finds_nothing():
    assert jra_cards.verdict(expected=24, pages=0, written=0, empty=0)


def test_jra_fails_when_a_race_has_no_horses():
    assert jra_cards.verdict(expected=24, pages=2, written=23, empty=1)


# --- 地方 ---
def test_rakuten_failed_pages_lists_errors():
    log = {"venues": [{"venue_rid": "v", "races": ["a", "b"]}],
           "pages": [{"kind": "card", "rid": "a"}, {"kind": "card", "rid": "b", "error": "timeout"}]}
    assert rakuten.failed_pages(log) == ["card b: timeout"]


def test_rakuten_venue_without_races_is_a_failure():
    log = {"venues": [{"venue_rid": "v", "races": []}], "pages": []}
    assert rakuten.failed_pages(log) == ["venue v: レースIDが0件"]


def test_parse_keeps_previous_card_when_new_html_has_no_horses(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(parse_rakuten, "DATA_DIR", tmp_path)
    date, rid = "20991231", "202912310000000101"
    raw = tmp_path / "raw" / date / "rakuten_card"
    raw.mkdir(parents=True)
    (raw / f"{rid}.html").write_text("<html><body>メンテナンス中</body></html>", encoding="utf-8")
    cur = tmp_path / "races" / date / f"{rid}.json"
    cur.parent.mkdir(parents=True)
    cur.write_text(json.dumps({"race_id": rid, "horses": [{"number": 1}], "field": 1}), encoding="utf-8")
    n, empty = parse_rakuten.run(date)
    assert empty == [rid]
    assert json.loads(cur.read_text(encoding="utf-8"))["horses"] == [{"number": 1}]


# --- 地方：一覧そのものが開けない（監査 H1） ---
class _Down:
    """楽天が全部落ちている（403・接続不可）ときのセッション。"""

    def get(self, url, **kw):
        raise RuntimeError("403 Client Error: Forbidden")


class _NoLinks:
    """ページは開けるが、開催場へのリンクが1つも無い（リンクの形が変わった・開催なし）。"""

    def get(self, url, **kw):
        return type("R", (), {"text": "<html><body>メンテナンス中</body></html>"})()


def _discover(monkeypatch, tmp_path, sess):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(rakuten, "PoliteSession", lambda **kw: sess)
    return rakuten.discover("20991231", ["card"])


def test_rakuten_total_outage_is_a_failure(monkeypatch, tmp_path):
    bad = rakuten.failed_pages(_discover(monkeypatch, tmp_path, _Down()))
    assert len(bad) == 1 and "開催場が0件" in bad[0] and "403" in bad[0]


def test_rakuten_no_venue_links_is_a_failure(monkeypatch, tmp_path):
    bad = rakuten.failed_pages(_discover(monkeypatch, tmp_path, _NoLinks()))
    assert len(bad) == 1 and "開催場が0件" in bad[0]


def test_rakuten_top_page_error_is_ignored_when_the_dated_index_works(monkeypatch, tmp_path):
    rid = "209912313601130201"

    class TopDown:
        def get(self, url, **kw):
            if url.rstrip("/") == rakuten.BASE:
                raise RuntimeError("503")
            return type("R", (), {"text": f'<a href="/race_card/list/RACEID/{rid}">1R</a>'})()

    assert rakuten.failed_pages(_discover(monkeypatch, tmp_path, TopDown())) == []


# --- 中央（スポーツナビ）：取れなかったレースがあれば異常（監査 H2） ---
def test_yahoo_check_fails_when_some_races_could_not_be_fetched():
    assert "2件" in jra_cards.yahoo_check("20261213", scheduled=3, written=34, failed=["2609050405", "2609050406"])


def test_yahoo_check_ok_when_nothing_failed():
    assert jra_cards.yahoo_check("20261213", scheduled=3, written=36, failed=[]) is None


def test_rakuten_stops_asking_after_three_page_errors_in_a_row(monkeypatch, tmp_path):
    """楽天が途中で落ちたら、残りのページは取りに行かずに失敗に数える（再試行つきで全ページに当たり続けない。監査 M1）。"""
    venue = "209912313601130200"
    rids = [f"2099123136011302{n:02d}" for n in range(1, 11)]
    asked, sides = [], []

    class DownAfterTwo:
        def get(self, url, **kw):
            rid = url.rstrip("/").split("/")[-1]
            if rid in (venue, "") or url.rstrip("/") == rakuten.BASE or rid.endswith("0000000000"):
                return type("R", (), {"text": "".join(f'<a href="/race_card/list/RACEID/{r}">R</a>' for r in rids)})()
            asked.append(rid)
            if len(asked) > 2:
                raise RuntimeError("503 Server Error")
            return type("R", (), {"text": "<html></html>"})()

    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(rakuten, "PoliteSession", lambda **kw: DownAfterTwo())
    log = rakuten.discover("20991231", ["card"], side=lambda sess: sides.append(1))
    assert asked == rids[:5]                      # 2件は取れ、3件続けて失敗したところでやめる
    assert len(sides) == 5                        # 合間の結果取得も、やめたあとは行わない
    assert len(rakuten.failed_pages(log)) == 8    # 取りに行かなかった5件も失敗に数える
