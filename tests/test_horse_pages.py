"""馬のページを作る馬の決め方（site/horses.py）と、消えたページの検索エンジンへの知らせ（site/indexnow.py）のテスト。

2026-12-04：AdSense の審査で「有用性の低いコンテンツ」と判定された。サイトの約8割が、ほぼ同じ作りの薄い馬のページ
（約1万2千ページ。うち約1万1千は Google に載せない設定）だったので、ページを作る馬を絞る。

実行: python -m pytest tests/test_horse_pages.py -q
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))

import horses  # noqa: E402
import indexnow  # noqa: E402
from extra import short_id  # noqa: E402


def pred(race_name, names, grade=None):
    race = {"race_name": race_name, "horses": [{"number": i, "name": n} for i, n in enumerate(names, 1)]}
    if grade:
        race["grade"] = grade
    return {"race_name": race_name, "_race": race, "horses": [{"number": i, "name": n} for i, n in enumerate(names, 1)]}


ORDINARY = pred("3歳以上1勝クラス", ["フツウノウマ", "マイニチハシル"])
G1 = pred("ジャパンカップ", ["ダイヒョウバ", "フツウノウマ"], grade="G1")
LOCAL_ONLY = pred("金沢ヤングチャンピオン", ["チホウジュウショ"], grade="重賞")
JPN1 = pred("チャンピオンズカップ", ["ダートノオウ"], grade="G1")
BY_DATE = {"20261129": [ORDINARY, G1, LOCAL_ONLY], "20261206": [JPN1], "20261201": [ORDINARY], "20261202": [ORDINARY]}


# ---- ページを作る馬 ----
def test_page_names_keeps_horses_that_ran_in_a_major_graded_race():
    got = horses.page_names(BY_DATE, hist=set(), visited=set())
    assert {"ダイヒョウバ", "フツウノウマ", "ダートノオウ"} <= got


def test_page_names_drops_horses_seen_only_in_ordinary_races_even_if_evaluated_many_times():
    got = horses.page_names(BY_DATE, hist=set(), visited=set())
    assert "マイニチハシル" not in got  # 3回評価しても、重賞に関わらなければ作らない（11/20〜の「2回以上評価」はやめる）


def test_page_names_drops_horses_seen_only_in_local_only_graded_races():
    assert "チホウジュウショ" not in horses.page_names(BY_DATE, hist=set(), visited=set())


def test_page_names_keeps_horses_with_jra_graded_history():
    assert "マイニチハシル" in horses.page_names(BY_DATE, hist={"マイニチハシル"}, visited=set())


def test_page_names_keeps_pages_that_readers_landed_on():
    assert "マイニチハシル" in horses.page_names(BY_DATE, hist=set(), visited={short_id("マイニチハシル")})


def test_page_names_normalizes_spaces_and_width():
    p = pred("天皇賞（秋）", ["ゼンカク　ウマ"], grade="G1")
    assert "ゼンカクウマ" in horses.page_names({"20261101": [p]}, hist=set(), visited=set())


def test_page_names_falls_back_to_the_race_card_name():
    p = pred("ジャパンカップ", ["デバヒョウノウマ"], grade="G1")
    p["horses"] = [{"number": 1}]  # 予想の側に名前が無い（出馬表の名前を使う。ページを作る側と同じ決め方）
    assert "デバヒョウノウマ" in horses.page_names({"20261129": [p]}, hist=set(), visited=set())


# ---- 読者が入ってきたページの一覧（data/horse_keep.json） ----
def test_visited_ids_reads_the_keep_file(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "horse_keep.json").write_text(json.dumps({"ids": {"7200a29d99": 6, "224795ce59": 4}}), encoding="utf-8")
    assert horses.visited_ids(tmp_path) == {"7200a29d99", "224795ce59"}


def test_visited_ids_is_empty_without_the_file(tmp_path):
    assert horses.visited_ids(tmp_path) == set()


def test_the_keep_file_in_the_repository_is_readable():
    ids = horses.visited_ids(ROOT)
    assert len(ids) >= 40 and all(len(i) == 10 for i in ids)


# ---- 消えたページも Bing などに知らせる ----
def test_changed_paths_includes_removed_pages():
    cur = {"/a/": "1", "/c/": "2"}
    prev = {"/a/": "1", "/b/": "1", "/c/": "1"}
    assert sorted(indexnow.changed_paths(cur, prev)) == ["/b/", "/c/"]


def test_changed_paths_without_a_record_sends_only_current_pages():
    assert sorted(indexnow.changed_paths({"/a/": "1"}, None)) == ["/a/"]


# ---- 公開前の点検：サイト内のリンク切れ（tests/site_smoke.py） ----
def _site(tmp_path, pages: dict) -> Path:
    for rel, body in pages.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    return tmp_path


def test_internal_link_check_finds_a_link_to_a_removed_page(tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    import site_smoke  # noqa: PLC0415
    site = _site(tmp_path, {"index.html": "<a href='/horse/abc/'>A</a><a href=\"/horse/gone/\">B</a>",
                            "horse/abc/index.html": "<p>ok</p>"})
    problems = site_smoke.check_internal_links(site)
    assert len(problems) == 1 and "/horse/gone/" in problems[0]


def test_internal_link_check_ignores_anchors_queries_files_and_other_sites(tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    import site_smoke  # noqa: PLC0415
    site = _site(tmp_path, {"index.html": "<a href='/a/#top'>1</a><a href='/a/?x=1'>2</a><a href='/feed.xml'>3</a>"
                                          "<a href='https://example.com/x/'>4</a><a href='//cdn.example.com/y.js'>5</a><a href='#faq'>6</a>",
                            "a/index.html": "<p>ok</p>", "feed.xml": "<rss/>"})
    assert site_smoke.check_internal_links(site) == []


def test_internal_link_check_counts_each_missing_target_once(tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    import site_smoke  # noqa: PLC0415
    site = _site(tmp_path, {"index.html": "<a href='/x/'>1</a>", "b/index.html": "<a href='/x/'>1</a>"})
    problems = site_smoke.check_internal_links(site)
    assert len(problems) == 1 and "2ページ" in problems[0]
