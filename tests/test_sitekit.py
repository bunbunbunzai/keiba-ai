"""site/sitekit.py（サイトの組み立てで使う小さな関数）のテスト。

実行: python -m pytest tests/test_sitekit.py -q
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import sitekit  # noqa: E402

BASE = "https://example.com"


# ---- レース名の整形 ----
def test_tidy_race_name_drops_repeated_word():
    assert sitekit.tidy_race_name("Ｃ２二 Ｃ２二 ３歳以上") == "C2二 3歳以上"


def test_tidy_race_name_drops_bare_jusho_word():
    assert sitekit.tidy_race_name("兵庫ジュニアグランプリ（Ｊｐｎ２） 重賞 ２歳登録馬") == "兵庫ジュニアグランプリ(Jpn2)"
    assert sitekit.tidy_race_name("ローレル賞（Ｓ２）【地方交流】（東京２歳 ２歳 牝馬オープン") == "ローレル賞(S2)"


def test_tidy_race_name_keeps_single_word():
    assert sitekit.tidy_race_name("重賞") == "重賞"


def test_tidy_race_name_keeps_numbered_jusho():
    # 「楠賞 重賞1」は重賞名を取り出す側（extra.clean_name）が扱うので、ここでは触らない
    assert sitekit.tidy_race_name("楠賞 重賞1") == "楠賞 重賞1"


def test_tidy_race_name_keeps_non_adjacent_repeat():
    assert sitekit.tidy_race_name("A B A") == "A B A"


def test_tidy_race_name_empty():
    assert sitekit.tidy_race_name("") == ""
    assert sitekit.tidy_race_name(None) == ""


# ---- Google にだけ載せないページのサイトマップ ----
TODAY = "2026-11-26"


def _urls(xml: str) -> list[tuple[str, str]]:
    return [(u[0].text, u[1].text) for u in ET.fromstring(xml)]


def test_hidden_since_is_race_date_plus_days():
    # 地方：レースの日から3日たった日に、Google に載せない設定へ変わる
    assert sitekit.hidden_since("20261125", 3, "2026-11-20") == "2026-11-28"


def test_hidden_since_not_before_policy_start():
    # 決まりを入れる前に終わっていたレースは、決まりを入れた日に変わった
    assert sitekit.hidden_since("20261030", 3, "2026-11-20") == "2026-11-20"


def test_hidden_since_crosses_month_end():
    assert sitekit.hidden_since("20261129", 7, "2026-11-23") == "2026-12-06"


def test_noindex_sitemap_lists_page_with_the_day_it_changed():
    xml = sitekit.noindex_sitemap({"/jockey/abc/": "2026-11-23"}, BASE, TODAY)
    assert "<url><loc>https://example.com/jockey/abc/</loc><lastmod>2026-11-23</lastmod></url>" in xml


def test_noindex_sitemap_skips_page_that_was_never_indexable():
    # 生まれたときから載せない設定のページは Google に載っていないので、見直しを頼まない
    assert _urls(sitekit.noindex_sitemap({"/horse/new/": ""}, BASE, TODAY)) == []


def test_noindex_sitemap_drops_page_after_window():
    xml = sitekit.noindex_sitemap({"/old/": "2026-08-27", "/edge/": "2026-08-28"}, BASE, TODAY, days=90)
    assert _urls(xml) == [("https://example.com/edge/", "2026-08-28")]


def test_noindex_sitemap_empty_is_valid_xml():
    root = ET.fromstring(sitekit.noindex_sitemap({}, BASE, TODAY))
    assert root.tag.endswith("urlset") and len(root) == 0


def test_noindex_sitemap_escapes_and_sorts():
    xml = sitekit.noindex_sitemap({"/b/?x=1&y=2": "2026-11-23", "/a/": "2026-11-24"}, BASE, TODAY)
    assert _urls(xml) == [("https://example.com/a/", "2026-11-24"), ("https://example.com/b/?x=1&y=2", "2026-11-23")]


# ---- レース結果の一言 ----
def test_result_badge_miss():
    assert sitekit.result_badge(100, 0, "0.0%") == ("miss", "不的中 −100円")


def test_result_badge_torigami():
    assert sitekit.result_badge(300, 190, "63.3%") == ("tg", "的中 -110円（トリガミ）")


def test_result_badge_even_keeps_hit_class():
    # 当日の自動更新は .res.hit / .res.miss / .res.tg を「結果が出た」印に使うので、hit を残す
    assert sitekit.result_badge(100, 100, "100.0%") == ("hit even", "的中・元返し ±0円")


def test_result_badge_refund_only_is_miss():
    # 取消・除外の返還だけで購入額が戻ったレースは「元返し」ではなく不的中
    assert sitekit.result_badge(100, 100, "100.0%", hit=False) == ("miss", "不的中・返還あり ±0円")
    assert sitekit.result_badge(300, 100, "33.3%", hit=False) == ("miss", "不的中・返還あり −200円")
    assert sitekit.result_badge(100, 100, "100.0%", hit=True) == ("hit even", "的中・元返し ±0円")


def test_result_badge_hit():
    assert sitekit.result_badge(100, 190, "190.0%") == ("hit", "的中 +90円・190.0%")


# ---- コラムを RSS に載せる ----
def _col(slug, date, updated="", draft=False):
    return {"slug": slug, "title": slug.upper(), "date": date, "updated": updated, "draft": draft}


def test_column_feed_newest_first_skips_drafts_and_undated():
    cols = [_col("a", "2026-11-01"), _col("b", "2026-11-10", "2026-11-20"), _col("c", "2026-11-25", draft=True), _col("d", "")]
    assert sitekit.column_feed(cols) == [("/column/b/", "B", "2026-11-20"), ("/column/a/", "A", "2026-11-01")]


def test_column_feed_limit():
    cols = [_col(f"s{i}", f"2026-11-{i:02d}") for i in range(1, 21)]
    out = sitekit.column_feed(cols, limit=5)
    assert [p for p, _, _ in out] == ["/column/s20/", "/column/s19/", "/column/s18/", "/column/s17/", "/column/s16/"]


# ---- 公開サイトの大きさ ----
def test_dir_stats_counts_bytes_and_files(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.txt").write_bytes(b"12345")
    (tmp_path / "y.txt").write_bytes(b"1")
    assert sitekit.dir_stats(tmp_path) == {"bytes": 6, "files": 2}


# ---- 1番人気を買うだけの場合との比較 ----
def _row(pop, fuku, tan, stake, ret, honmei, jra=False, wide=None):
    return {"pop": pop, "stake": stake, "ret": ret, "honmei": honmei, "jra": jra,
            "payouts": {"複勝": [{"combo": k, "yen": v} for k, v in fuku.items()],
                        "単勝": [{"combo": k, "yen": v} for k, v in tan.items()],
                        "ワイド": [{"combo": k, "yen": v} for k, v in (wide or {}).items()]}}


def test_favorite_baseline_totals_and_split():
    rows = [_row({"1": 1, "2": 2}, {"1": 110, "2": 150}, {"1": 180}, 100, 110, "1"),
            _row({"3": 1, "4": 2}, {"4": 300}, {"4": 900}, 100, 0, "4", jra=True)]
    b = sitekit.favorite_baseline(rows)
    assert b["all"] == {"n": 2, "fuku": 55.0, "tan": 90.0, "wide": 0.0, "mirror": 0.0, "site": 55.0, "same": 1}
    assert b["nar"] == {"n": 1, "fuku": 110.0, "tan": 180.0, "wide": 0.0, "mirror": 0.0, "site": 110.0, "same": 1}
    assert b["jra"] == {"n": 1, "fuku": 0.0, "tan": 0.0, "wide": 0.0, "mirror": 0.0, "site": 0.0, "same": 0}


def test_favorite_baseline_accepts_numeric_keys():
    rows = [{"pop": {1: 1, 2: 2}, "stake": 100, "ret": 0, "honmei": 2, "jra": False,
             "payouts": {"複勝": [{"combo": 1, "yen": 120}], "単勝": [{"combo": "1", "yen": 250}]}}]
    assert sitekit.favorite_baseline(rows)["all"] == {"n": 1, "fuku": 120.0, "tan": 250.0, "wide": 0.0, "mirror": 0.0, "site": 0.0, "same": 0}


def test_favorite_baseline_wide_and_bought_only():
    # 12/12から：1・2番人気のワイドも基準に。サイトが買わなかった（購入額0円）レースは基準からも外す
    rows = [_row({"1": 1, "2": 2, "3": 3}, {"1": 110}, {"1": 180}, 100, 230, "1", wide={"1-2": 230, "1-3": 150}),
            _row({"1": 1, "2": 2, "3": 3}, {"1": 120}, {"1": 200}, 0, 0, "3", wide={"1-2": 300})]
    b = sitekit.favorite_baseline(rows)
    assert b["all"]["n"] == 1
    assert b["all"]["wide"] == 230.0


def test_favorite_baseline_mirror_uses_same_ticket():
    # 12/26から：3連複を買ったレースは人気順の3連複（1→2・3→2〜5番人気の5点）、ワイドのレースは1・2番人気のワイド
    pop = {str(n): n for n in range(1, 7)}
    trio = _row(pop, {"1": 110}, {"1": 180}, 500, 0, "1", wide={"1-2": 230})
    trio["trio"], trio["payouts"]["3連複"] = True, [{"combo": "5-1-3", "yen": 1200}]
    out = _row(pop, {"1": 110}, {"1": 180}, 500, 0, "1")
    out["trio"], out["payouts"]["3連複"] = True, [{"combo": "1-4-5", "yen": 9000}]
    b = sitekit.favorite_baseline([trio, out, _row(pop, {"1": 110}, {"1": 180}, 100, 0, "1", wide={"1-2": 230})])
    assert b["all"]["mirror"] == round((1200 + 230) / 1100 * 100, 1)


def test_favorite_baseline_skips_rows_without_popularity_or_payout():
    rows = [_row({}, {"1": 110}, {"1": 180}, 100, 110, "1"),
            {"pop": {"1": 1}, "stake": 100, "ret": 0, "honmei": "1", "jra": False, "payouts": {}}]
    assert sitekit.favorite_baseline(rows) == {}


# ---- レースの取りやめ（2026-12-06 の高知・佐賀：楽天競馬の結果は全頭の着順が「-」・着差の欄が「取止」・払戻なし） ----
def _void_res():
    return {"payouts": {"_refund": []},
            "rows": [{"finish": "-", "number": n, "margin": "取止", "time": "-"} for n in (1, 2, 3)]}


def test_race_cancelled_rakuten_shape():
    assert sitekit.race_cancelled(_void_res()) is True


def test_race_cancelled_with_a_horse_scratched_beforehand():
    # 取りやめの前に出走取消になっていた馬は、着差の欄が「取消」のまま残る（12/6 の高知9R・佐賀10R）
    res = _void_res()
    res["rows"][1] = {"finish": "-", "number": 2, "margin": "取消", "time": "-"}
    assert sitekit.race_cancelled(res) is True


def test_race_with_only_scratched_horses_is_not_cancelled():
    res = {"payouts": {}, "rows": [{"finish": "-", "number": n, "margin": "取消"} for n in (1, 2)]}
    assert sitekit.race_cancelled(res) is False   # 「取止」の馬が1頭もいなければ、取りやめとは言えない


def test_race_cancelled_by_flag_or_status():
    assert sitekit.race_cancelled({"cancelled": True}) is True
    assert sitekit.race_cancelled({"status": "取止"}) is True
    assert sitekit.race_cancelled({"rows": [{"finish": "取止", "number": 1}, {"finish": "取止", "number": 2}]}) is True


def test_race_cancelled_false_cases():
    assert sitekit.race_cancelled(None) is False
    assert sitekit.race_cancelled({}) is False
    assert sitekit.race_cancelled({"rows": [], "payouts": {}}) is False          # 結果がまだ無い
    done = {"rows": [{"finish": "1", "number": 3, "margin": ""}, {"finish": "取消", "number": 5, "margin": ""}],
            "payouts": {"単勝": [{"combo": "3", "yen": 160}]}}
    assert sitekit.race_cancelled(done) is False                                 # 1頭の取消は取りやめではない
    half = _void_res()
    half["rows"][0] = {"finish": "1", "number": 1, "margin": ""}
    assert sitekit.race_cancelled(half) is False                                 # 全頭が取止のときだけ


# ---- 古いURL（results.html・about.html）に、本物のページと同じ中身を置く ----
def test_copy_page_writes_the_same_html(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "index.html").write_text("<title>成績</title>本文", encoding="utf-8")
    assert sitekit.copy_page(tmp_path, "/results/", "results.html") is True
    assert (tmp_path / "results.html").read_text(encoding="utf-8") == "<title>成績</title>本文"


def test_copy_page_missing_source(tmp_path):
    assert sitekit.copy_page(tmp_path, "/results/", "results.html") is False
    assert not (tmp_path / "results.html").exists()


# ---- 中央の予想を出せなかった日（2026-12-13）----
def _touch(p):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}", encoding="utf-8")


def test_days_with_central_results_but_no_forecast(tmp_path):
    # 12/12：JRAに出馬表の取得を断られ、中央36レースの予想を出せなかった。結果だけが後から入っている
    for i in range(1, 4):
        _touch(tmp_path / "data" / "results" / "20261212" / f"jra_06_{i:02d}.json")
    _touch(tmp_path / "data" / "results" / "20261212" / "rakuten_x.json")
    _touch(tmp_path / "data" / "results" / "20261206" / "jra_06_01.json")
    _touch(tmp_path / "predictions" / "20261206" / "jra_20261206_中山_01.json")
    _touch(tmp_path / "predictions" / "20261212" / "202612120304180401.json")
    assert sitekit.no_forecast_days(tmp_path) == [("20261212", 3)]


def test_no_forecast_note_names_the_day_and_says_it_is_not_counted():
    s = sitekit.no_forecast_note([("20261212", 36)])
    assert "12月12日（土）" in s and "36レース" in s and "成績には入っていない" in s
    assert sitekit.no_forecast_note([]) == ""
