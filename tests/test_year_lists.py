"""年の一覧（scraper/year_cols.py）：重賞の全レース結果一覧と、終わった年のG1の一覧。Googleにだけ載せない指定（google: off）。

検索からの入口で1位は「2026年のJRA G1 全レース結果一覧」だった（11/10〜12/7 に 95 回。2026-12-08）。同じ形の一覧を 2 種類足す。
- その年の重賞（G1・G2・G3）の全レースの結果一覧（毎日の回で更新）
- 終わった年（2025・2024・2023年）のG1の一覧（1回作るだけ）
- 新しく足す一覧は、12月下旬の判断までは Google に載せない（頭書きの google: off を site/column.py が読む）。
  いま入口になっている今年のG1の一覧は、Google に載せたまま

リポジトリの重賞の全着順（data/graded_hist）を読む。

実行: python -m pytest tests/test_year_lists.py -q
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import year_cols as Y  # noqa: E402
import column  # noqa: E402

ROW = re.compile(r"^\| \d{1,2}/\d{1,2} \|", re.M)
SCHED = Y.load(2026)
RS = Y.done(SCHED)


def test_juusho_lists_every_finished_graded_race():
    fm, body = Y.juusho(2026, RS, SCHED)
    assert (fm["series"], fm["order"], fm.get("google")) == ("year2026", 2, "off" if Y.GOOGLE_OFF else None)
    assert fm["title"].startswith("2026年のJRA重賞 全レース結果一覧（G1・G2・G3）｜勝ち馬・人気・騎手・配当")
    assert len(ROW.findall(body)) == len(RS)
    for r in RS:
        assert Y.short(r) in body, Y.short(r)
    assert ("## これから行われる重賞" in body) == (len(RS) < len(SCHED))
    assert ("時点" in fm["title"]) == (len(RS) < len(SCHED))
    assert "## 1月の重賞" in body and "## 障害の重賞" in body and "/column/year2026-g1-kekka/" in body


def test_juusho_dead_heat():
    r = {"date": "20260104", "name": "テスト杯", "abbr": "テスト杯", "grade": "G3", "venue": "中山", "surface": "芝", "distance": 2000,
         "rows": [{"fin": 1, "name": "アオ", "pop": 2, "jockey": "甲"}, {"fin": 1, "name": "アカ", "pop": 5, "jockey": "乙"},
                  {"fin": 3, "name": "キ", "pop": 1, "jockey": "丙"}],
         "pay": {"単勝": [["3", 250, 2], ["7", 610, 5]], "3連単": [["3-7-1", 84350, 300], ["7-3-1", 65720, 250]]}}
    _, body = Y.juusho(2026, [r], [r])
    line = next(ln for ln in body.splitlines() if "テスト杯" in ln)
    assert "アオ（2）・アカ（5）（同着）" in line and "甲・乙" in line
    assert "3→7→1：84,350円／7→3→1：65,720円" in line
    assert line.count("|") == 9          # 8 列のまま


def test_juusho_jump_names_are_short():
    # 障害の重賞は、JRAの成績の名前に付く「障害4歳以上」などを外す（表の見出しで障害と分かる）
    _, body = Y.juusho(2026, RS, SCHED)
    jump = body[body.index("## 障害の重賞"):]
    assert "小倉ジャンプステークス（J・G3）" in jump and "障害4歳以上" not in body and "障害3歳以上" not in body


def test_juusho_upcoming_jump_course():
    done_ = {"date": "20261219", "name": "ターコイズS", "abbr": "ターコイズS", "grade": "G3", "venue": "中山", "surface": "芝", "distance": 1600,
             "rows": [{"fin": 1, "name": "アオ", "pop": 1, "jockey": "甲"}, {"fin": 2, "name": "アカ", "pop": 2, "jockey": "乙"},
                      {"fin": 3, "name": "キ", "pop": 3, "jockey": "丙"}], "pay": {"単勝": [["1", 200, 1]]}}
    up = [{"date": "20261226", "name": "中山大障害", "abbr": "中山大障害", "grade": "J・G1", "venue": "中山", "surface": "障", "distance": 4100},
          {"date": "20261227", "name": "東京大賞典", "abbr": "東京大賞典", "grade": "G1", "venue": "大井", "surface": "ダ", "distance": 2000}]
    _, body = Y.juusho(2026, [done_], [done_] + up)
    assert "| 12月26日（土） | 中山大障害（J・G1） | 中山障害4100m |" in body
    assert "| 12月27日（日） | 東京大賞典（G1） | 大井ダート2000m |" in body


def test_closed_year_g1_page():
    sched = Y.load(2025)
    fm, body = Y.g1(2025, Y.done(sched), sched, closed=True, years=(2026,) + Y.PAST)
    assert fm["title"] == "2025年のJRA G1 全レース結果一覧｜勝ち馬・人気・騎手・配当"
    assert (fm["series"], fm["order"], fm.get("google")) == ("g1nen", 1, "off" if Y.GOOGLE_OFF else None)
    head = fm["title"] + fm["description"] + fm["lead"]
    assert "時点" not in head and "までに" not in head
    assert "これから行われるG1" not in body and "年の途中" not in body
    assert len(ROW.findall(body)) == 26   # G1 24 ＋ 障害のG1 2
    for y in (2026, 2024, 2023):
        assert f"/column/year{y}-g1-kekka/" in body
    for dead in ("/column/year2025-", "arima2026-guide"):
        assert dead not in body, dead


def test_current_year_g1_page_gains_links_only():
    old_fm, old = Y.g1(2026, RS, SCHED)
    fm, body = Y.g1(2026, RS, SCHED, years=(2026,) + Y.PAST)
    assert fm == old_fm and "google" not in fm
    added = [ln for ln in body.splitlines() if ln not in old.splitlines()]
    assert len(added) == 1 and all(f"/column/year{y}-g1-kekka/" in added[0] for y in Y.PAST)
    assert "/column/year2026-juusho-kekka/" in old     # 重賞の全結果へのリンクは、years が無くても付く


def test_write_keeps_google_flag_and_first_date(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "COLS", tmp_path)
    fm = {"title": "t", "description": "d", "lead": "l", "order": 2, "series": "year2026", "hero": "g-turf-winter", "google": "off"}
    assert Y.write(2026, "juusho-kekka", fm, "本文\n", "2026-12-08", first_date="2026-12-08")
    t = (tmp_path / "year2026-juusho-kekka.md").read_text(encoding="utf-8")
    assert "\ngoogle: off\n" in t and "\ndate: 2026-12-08\n" in t and "updated:" not in t


def test_main_closed_writes_only_the_g1_list(monkeypatch, tmp_path):
    monkeypatch.setattr(Y, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["year_cols.py", "--year", "2025", "--closed"])
    Y.main()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["year2025-g1-kekka.md"]
    t = (tmp_path / "year2025-g1-kekka.md").read_text(encoding="utf-8")
    assert "\nseries: g1nen\n" in t and "\norder: 1\n" in t
    assert ("\ngoogle: off\n" in t) == Y.GOOGLE_OFF   # Google に載せるかは GOOGLE_OFF のとおり
    monkeypatch.setattr(sys, "argv", ["year_cols.py", "--year", "2019", "--closed"])   # PAST に無い年は書かない
    Y.main()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["year2025-g1-kekka.md"]


def test_main_daily_run_adds_the_all_graded_list(monkeypatch, tmp_path):
    monkeypatch.setattr(Y, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["year_cols.py", "--year", "2025", "--closed"])
    Y.main()
    monkeypatch.setattr(sys, "argv", ["year_cols.py", "--year", "2026"])
    Y.main()
    names = sorted(p.name for p in tmp_path.iterdir())
    assert len(names) == 11 and "year2026-juusho-kekka.md" in names and "year2026-g1-kekka.md" in names
    g1 = (tmp_path / "year2026-g1-kekka.md").read_text(encoding="utf-8")
    assert "\ngoogle:" not in g1                                    # 今年のG1の一覧は Google に載せたまま
    assert "/column/year2025-g1-kekka/" in g1 and "/column/year2024-g1-kekka/" not in g1   # あるページにだけリンクする
    assert ("\ngoogle: off\n" in (tmp_path / "year2026-juusho-kekka.md").read_text(encoding="utf-8")) == Y.GOOGLE_OFF


def test_hidden_flag():
    assert column._hidden_flag({"google": "off"}) and column._hidden_flag({"google": " OFF "})
    assert not column._hidden_flag({}) and not column._hidden_flag({"google": "on"})
    assert any(sid == "g1nen" for sid, _, _ in column.FEATURE_SERIES)


def test_write_rewrites_when_only_google_flag_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "COLS", tmp_path)
    fm = {"title": "t", "description": "d", "lead": "l", "order": 1, "series": "g1nen", "hero": "g-turf-winter", "google": "off"}
    assert Y.write(2025, "g1-kekka", fm, "本文\n", "2026-12-11", first_date="2026-12-11")
    fm2 = {k: v for k, v in fm.items() if k != "google"}
    assert Y.write(2025, "g1-kekka", fm2, "本文\n", "2026-12-20", first_date="2026-12-11")   # 載せる設定に変えたら書き直す
    t = (tmp_path / "year2025-g1-kekka.md").read_text(encoding="utf-8")
    assert "\ngoogle:" not in t and "updated:" not in t                                        # 本文が同じなら更新日は動かさない
    assert not Y.write(2025, "g1-kekka", fm2, "本文\n", "2026-12-21", first_date="2026-12-11")
