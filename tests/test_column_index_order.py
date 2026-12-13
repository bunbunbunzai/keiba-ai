"""コラムの一覧（/column/）の並びの検査（2026-12-13）。

終わったレースの特集（11月のエリザベス女王杯など）が一覧のいちばん上に残り、古い順に見えていた。
- 特集の見出し：これからのレース（近い順）→ レースの日が無い特集（記事の新しい順）→ 終わったレース（新しい順）
- まとめて出す特集まとめ（2027年・G2/G3）：終わったレースは新しい順
- 「初心者向け・データ分析」：公開日の新しい順

実行: python -m pytest tests/test_column_index_order.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import column  # noqa: E402
import weekly  # noqa: E402


def col(slug, series, date, order=1, race_date=""):
    return {"slug": slug, "series": series, "date": date, "order": order, "race_date": race_date}


def test_sections_newest_first(monkeypatch):
    monkeypatch.setattr(column, "FEATURE_SERIES", [("old2026", "終わったレース", ""), ("older2026", "もっと前のレース", ""),
                                                   ("kiroku", "記録集", ""), ("matome", "年のまとめ", ""),
                                                   ("far2026", "先のレース", ""), ("near2026", "近いレース", ""), ("grp", "まとめて出す", "")])
    monkeypatch.setattr(column, "FEATURE_GROUP", {"grp": ("a2026", "b2026", "c2026", "d2026")})
    monkeypatch.setattr(column, "FEATURE_DAY", {})
    pub = [col("old", "old2026", "2026-11-13", race_date="20261206"), col("older", "older2026", "2026-11-13", race_date="20261115"),
           col("kiroku", "kiroku", "2026-11-20"), col("matome", "matome", "2026-12-11"),
           col("far", "far2026", "2026-11-20", race_date="20261227"), col("near", "near2026", "2026-11-20", race_date="20261213"),
           col("a", "a2026", "2026-11-26", race_date="20261128"), col("b", "b2026", "2026-11-26", race_date="20261205"),
           col("c", "c2026", "2026-12-01", race_date="20270110"), col("d", "d2026", "2026-12-01", race_date="20261219")]
    got = column.index_sections(pub, "20261213")
    assert [sid for sid, _, _, _ in got] == ["near2026", "far2026", "matome", "grp", "kiroku", "old2026", "older2026"]
    grp = next(feats for sid, _, _, feats in got if sid == "grp")
    assert [c["slug"] for c in grp] == ["d", "c", "b", "a"], "これからのレースは近い順、終わったレースは新しい順"


def test_feature_articles_keep_order(monkeypatch):
    monkeypatch.setattr(column, "FEATURE_SERIES", [("x2026", "特集", "")])
    monkeypatch.setattr(column, "FEATURE_GROUP", {})
    pub = [col("x-data", "x2026", "2026-12-10", order=2), col("x-guide", "x2026", "2026-11-13", order=1)]
    assert [c["slug"] for c in column.index_sections(pub, "20261213")[0][3]] == ["x-guide", "x-data"], "特集の中は入口の記事（order 1）が先"


def test_data_columns_newest_first():
    pub = [col("first", "", "2026-11-01", order=1), col("second", "", "2026-11-03", order=5), col("third", "", "2026-11-03", order=25)]
    assert [c["slug"] for c in column.newest_first(pub)] == ["third", "second", "first"]


def test_real_page_today():
    """いまの記事で：今日より前に終わったレースの特集が、これからのレースの特集より上に来ない。"""
    saved = dict(fr=dict(weekly.FEATURE_RACE), ids=column.FEATURE_IDS, grp=dict(column.FEATURE_GROUP), auto=set(weekly.AUTO_HUBS), k=weekly._K)
    try:
        weekly._schedule(ROOT, "20261213")  # 重賞の日程（特集のレースの日）を読む
        column.register_auto_hubs()
        pub = [c for c in column.columns() if not c["draft"]]
        ids = [sid for sid, _, _, feats in column.index_sections(pub, "20261213") if feats]
    finally:
        weekly.FEATURE_RACE.clear()
        weekly.FEATURE_RACE.update(saved["fr"])
        weekly.AUTO_HUBS.clear()
        weekly.AUTO_HUBS.update(saved["auto"])
        column.FEATURE_IDS = saved["ids"]
        column.FEATURE_GROUP.clear()
        column.FEATURE_GROUP.update(saved["grp"])
        weekly._K = saved["k"]
    assert ids.index("arima2026") < ids.index("year2026") < ids.index("jcd2026") < ids.index("eliza2026") < ids.index("jbc2026")
    assert ids.index("hjf2026") < ids.index("afs2026") < ids.index("arima2026")
