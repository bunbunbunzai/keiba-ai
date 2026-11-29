"""G1特集まとめの日程（scraper/g1_hub_cols.py）の回帰テスト。公式の日程があればそれを使い、無ければ曜日の目安で書く。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import g1_hub_cols as H  # noqa: E402


def test_official_schedule_overrides_the_weekday_estimate():
    cfg = {"date": "20261213", "schedule": ["- 特別登録の締め切り：中央馬・地方馬は第1回が11月30日（月）", "- 枠順の発表：12月11日（金）9時すぎ"]}
    lines, hint = H.schedule_lines(cfg)
    assert lines == cfg["schedule"]
    assert hint == ""  # 公式の日程を載せたときは、引用の「（◯日ごろから）」を付けない


def test_estimate_is_used_without_official_schedule():
    lines, hint = H.schedule_lines({"date": "20261213"})
    assert lines[0] == "- 特別登録の締め切り：12月6日（日）（登録した馬はJRAが発表する）"
    assert hint == "（12月6日ごろから）"


def test_hub_configs_with_official_schedule():
    by = {c["guide"]: c for c in H.RACES}
    for g in ("hanshin-jf2026-guide", "asahi-hai-fs2026-guide", "hopeful2026-guide"):
        assert by[g].get("schedule"), g


def test_fillies_sentence_groups_placings_by_horse():
    rows = [("函館2歳S", "フェリチタ", 1), ("函館2歳S", "イモージェン", 2), ("ファンタジーS", "ニクスルーナ", 1), ("ファンタジーS", "フェリチタ", 2)]
    t = H.fillies_sentence(rows, races=11)
    assert t == "表の11レースで3着以内に入った牝馬はフェリチタ（函館2歳S1着、ファンタジーS2着）、イモージェン（函館2歳S2着）、ニクスルーナ（ファンタジーS1着）の3頭。", t


def test_fillies_sentence_counts_horses_not_placings():
    rows = [(f"R{i}", f"馬{i}", 1) for i in range(14)] + [("R0", "馬0", 2)]
    t = H.fillies_sentence(rows, races=14)
    assert t.endswith("など14頭。") and "馬11" in t and "馬12" not in t, t


def test_fillies_sentence_lists_all_eleven():
    rows = [(f"R{i}", f"馬{i}", 1) for i in range(11)]
    t = H.fillies_sentence(rows, races=11)
    assert "など" not in t and t.endswith("の11頭。"), t
