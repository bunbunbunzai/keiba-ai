"""重賞のデータ記事（scraper/graded_cols.py）：どのレース・どの年の記事を書くか。

1〜3月の重賞38レースのうちG1は2つ。検索からの入口になっているのは「過去の結果」のページ（ステイヤーズS・鳴尾記念でも入口になった）なのに、
自動で作るのはG1だけで、年をまたぐレース（1/4の金杯）は年が明けるまで作れなかった（2026-12-08）。
- G1（J・G1を含む）はこれまでどおり全部の種類。ほかの重賞は「過去の結果」の1本だけ
- 今年と来年の重賞の一覧から、今日〜35日先のレースを拾う
- 「過去の結果」だけを書いたレースのページは、無いページへリンクしない

リポジトリの重賞の全着順（data/graded_hist）を読む。日付は引数で固定する。

実行: python -m pytest tests/test_gdata_kekka_only.py -q
"""
import contextlib
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import graded_cols as G  # noqa: E402

_C = {}


def ALL_():
    """重賞の全着順を一度だけ読む（{年: [レース]}）。"""
    if "all" not in _C:
        with contextlib.redirect_stdout(io.StringIO()):
            _C["all"] = G.load_all()
            G._init_names()
            _C["K"] = G.keyed(_C["all"])
            G.build_prior(_C["K"])
    return _C["all"]


def K():
    ALL_()
    return _C["K"]


def strip_date(t: str) -> str:
    return re.sub(r"(?m)^date: .*\n", "", t, count=1)


ALL = tuple(G.KINDS)


def test_window_g1_all_kinds_others_only_kekka():
    got = {s: (y, k) for s, y, k in G.targets(K(), "20261208", 35)}
    for s in ("hanshin-juvenile-fillies", "asahi-hai-fs", "hopeful-stakes", "nakayama-daishogai", "arima-kinen"):
        assert got[s] == (2026, ALL), s
    for s in ("chunichi-shimbun-hai", "capella-stakes", "turquoise-stakes", "hanshin-cup"):
        assert got[s] == (2026, G.ONLY), s
    for s in ("kyoto-kimpai", "nakayama-kimpai", "fairy-stakes", "shinzan-kinen"):
        assert got[s] == (2027, G.ONLY), s
    for s in ("keisei-hai", "nikkei-shinshun-hai", "japan-cup", "february-stakes"):
        assert s not in got, s
    assert len(got) == 13


def test_order_is_by_race_date():
    t = G.targets(K(), "20261208", 35)
    dates = [K()[s][y]["date"] for s, y, _ in t]
    assert dates == sorted(dates)


def test_window_just_after_new_year():
    got = {s: (y, k) for s, y, k in G.targets(K(), "20270102", 35)}
    assert got["nakayama-kimpai"] == (2027, G.ONLY) and got["negishi-stakes"] == (2027, G.ONLY)
    assert all(y == 2027 for y, _ in got.values())
    assert "arima-kinen" not in got and "hanshin-cup" not in got


def test_slug_mode_is_unchanged():
    assert G.targets(K(), "20261208", 35, slugs=["fukushima-kinen"]) == [("fukushima-kinen", 2026, ALL)]
    assert G.targets(K(), "20261208", 35, slugs=["nakayama-kimpai"], year=2027) == [("nakayama-kimpai", 2027, ALL)]
    assert G.targets(K(), "20261208", 35, slugs=["no-such-race"]) == []


def test_next_year_race_counts_this_years_run_as_past():
    rc = G.Race("nakayama-kimpai", K()["nakayama-kimpai"], 2027)
    assert rc.now["date"] == "20270104" and rc.ys[0] == 2026 and rc.n == 20 and rc.span == "2007〜2026年"


def test_kekka_only_page_links_nothing_that_is_not_written():
    rc = G.Race("nakayama-kimpai", K()["nakayama-kimpai"], 2027)
    rc.kinds = set(G.ONLY)
    md = G.kako10(rc)
    assert "year: 2027" in md and "race_date: 20270104" in md and "kind: kako-kekka" in md
    assert "## 2027年に向けて" in md
    assert "2027年の中山金杯（G3）は1月4日（月）、中山競馬場の芝2000mで行われる（4歳以上）。" in md
    for k in ("ninki-waku", "nenrei-kishu", "jinx", "zenso"):
        assert f"/column/nakayama-kimpai-{k}/" not in md, k
    assert "次の記事にまとめている" not in md


def test_next_year_page_does_not_say_this_year(monkeypatch):
    # 12月に書く1月のレース：「今年は2027年1月4日…」と書かない。年が明けてから書くときは「今年」
    rc = G.Race("nakayama-kimpai", K()["nakayama-kimpai"], 2027)
    monkeypatch.setattr(G, "TODAY", "20261208")
    desc = next(ln for ln in G.kako10(rc).splitlines() if ln.startswith("description:"))
    assert desc.endswith("次回は2027年1月4日（月）に中山で行われる。") and "今年は" not in desc
    monkeypatch.setattr(G, "TODAY", "20270102")
    desc = next(ln for ln in G.kako10(rc).splitlines() if ln.startswith("description:"))
    assert desc.endswith("今年は2027年1月4日（月）に中山で行われる。")


def test_kekka_only_keeps_links_to_pages_on_disk(tmp_path):
    assert G.kinds_on_disk("keihan-hai", 2026) >= {"kako-kekka", "ninki-waku", "nenrei-kishu"}
    assert G.kinds_on_disk("keihan-hai", 2025) == set() and G.kinds_on_disk("nakayama-kimpai", 2027, tmp_path) == set()
    rc = G.Race("keihan-hai", K()["keihan-hai"], 2026)
    rc.kinds = set(G.ONLY) | G.kinds_on_disk("keihan-hai", 2026)
    md = G.kako10(rc)
    assert "/column/keihan-hai-ninki-waku/" in md and "次の記事にまとめている" in md


def test_legacy_output_is_unchanged():
    # いまの決まりで書いたファイルと、同じ年で作り直したもの（kinds は既定の None）が、日付の行を除いて同じ
    for slug in ("hanshin-juvenile-fillies", "capella-stakes"):
        f = G.COLS / f"{slug}-kako-kekka.md"
        if G.front_year(f) != 2026:
            continue
        assert strip_date(G.kako10(G.Race(slug, K()[slug], 2026))) == strip_date(f.read_text(encoding="utf-8")), slug


def test_main_dry_run(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["graded_cols.py", "--days", "35", "--today", "20261208", "--dry"])
    G.main()
    out = capsys.readouterr().out
    for s in ("nakayama-kimpai", "kyoto-kimpai", "fairy-stakes", "shinzan-kinen", "capella-stakes"):
        assert f"would write {s}-kako-kekka.md" in out, s
        assert f"would write {s}-ninki-waku.md" not in out and f"would write {s}-jinx.md" not in out, s
    assert "would write arima-kinen-kako-kekka.md" in out and "would write arima-kinen-ninki-waku.md" in out


def test_short_history_is_skipped(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["graded_cols.py", "--days", "35", "--today", "20261220", "--dry"])
    G.main()
    out = capsys.readouterr().out
    assert "would write kokura-himba-stakes" not in out and "would write keisei-hai-kako-kekka.md" in out


def test_rewrites_when_grade_changed(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["graded_cols.py", "--days", "35", "--today", "20270102"])
    G.main()
    f = tmp_path / "negishi-stakes-kako-kekka.md"
    assert "（G3）" in f.read_text(encoding="utf-8")
    capsys.readouterr()
    G.main()                                   # 同じ格のままなら書き直さない
    assert "wrote negishi-stakes-kako-kekka.md" not in capsys.readouterr().out
    monkeypatch.setitem(K()["negishi-stakes"][2027], "grade", "G2")
    monkeypatch.setattr(G, "load_all", lambda: ALL_())   # main が同じ一覧（格を書き換えたもの）を読むように
    G.main()
    t = f.read_text(encoding="utf-8")
    assert "（G2）" in t and "（G3）" not in t
