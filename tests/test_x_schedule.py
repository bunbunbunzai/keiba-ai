"""決めた時刻の X 投稿（scraper/x_schedule.py）の検算。

1. 予定表 social/schedule/*.json：id の重複なし、時刻の書式、本文は280字以内（URL込み）
2. 出す順番：時刻を過ぎたものを古い順に1件、3時間を過ぎたものは飛ばす、出したものは出さない
3. 鍵が無いときは何も記録しない（dry）

実行: python tests/test_x_schedule.py
"""
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import json  # noqa: E402

import x_schedule as XS  # noqa: E402


def test_plans_valid():
    for f in sorted((ROOT / "social" / "schedule").glob("*.json")):
        if f.name.endswith(".status.json"):
            continue
        plan = json.loads(f.read_text(encoding="utf-8"))
        posts = plan["posts"]
        assert posts, f
        assert XS.check(posts, plan.get("cards")) == [], (f, XS.check(posts, plan.get("cards")))


def test_due_order_and_late():
    posts = [
        {"id": "a", "at": "2026-12-21 07:30", "text": "a"},
        {"id": "b", "at": "2026-12-21 12:10", "text": "b"},
        {"id": "c", "at": "2026-12-21 12:40", "text": "c"},
        {"id": "d", "at": "2026-12-21 17:30", "text": "d"},
    ]
    now = XS.parse_at("2026-12-21 12:45")
    send, late = XS.due(posts, {}, now)
    assert [p["id"] for p in send] == ["b"]          # 1回に1件、古い順
    assert [p["id"] for p in late] == ["a"]          # 3時間超は飛ばす
    send, late = XS.due(posts, {"a": {}, "b": {}}, now)
    assert [p["id"] for p in send] == ["c"] and late == []
    send, late = XS.due(posts, {}, XS.parse_at("2026-12-21 07:29"))
    assert send == [] and late == []


def test_url_and_length():
    p = {"id": "x", "at": "2026-12-21 07:30", "text": "あ" * 128, "url": "/column/a/"}
    assert XS.full_text(p).endswith("https://www.ai-keiba-log.com/column/a/")
    assert XS.x_len(XS.full_text(p)) == 256 + 1 + 23
    assert XS.check([p]) == []
    p["text"] += "あ"
    assert XS.check([p]) and "280" in XS.check([p])[0]


def test_dry_without_keys(tmp=None):
    import os
    import tempfile
    for k in XS.X_KEYS:
        os.environ.pop(k, None)
    with tempfile.TemporaryDirectory() as d:
        old = XS.DIR
        XS.DIR = Path(d)
        try:
            (XS.DIR / "t.json").write_text(json.dumps({"posts": [{"id": "a", "at": "2026-12-21 07:30", "text": "a"}]}), encoding="utf-8")
            out = XS.run("t", XS.parse_at("2026-12-21 07:31"), dry=False)
            assert out["dry"] and out["posted"] == [] and out["left"] == 1
            assert not (XS.DIR / "t.status.json").exists()
        finally:
            XS.DIR = old


def test_next_wait():
    import tempfile
    d = Path(tempfile.mkdtemp())
    old = XS.DIR
    XS.DIR = d
    try:
        (d / "t.json").write_text(json.dumps({"posts": [
            {"id": "a", "at": "2026-12-22 07:30", "text": "a"},
            {"id": "b", "at": "2026-12-22 12:10", "text": "b"}]}), encoding="utf-8")
        assert XS.next_wait(["t"], XS.parse_at("2026-12-22 07:00")) == 1800
        assert XS.next_wait(["t"], XS.parse_at("2026-12-22 08:00")) == 0  # 時刻を過ぎた a が残っている
        (d / "t.status.json").write_text(json.dumps({"a": {"x_id": "1"}}), encoding="utf-8")
        assert XS.next_wait(["t"], XS.parse_at("2026-12-22 08:00")) == 4 * 3600 + 600
        (d / "t.status.json").write_text(json.dumps({"a": {"x_id": "1"}, "b": {"skipped": "late"}}), encoding="utf-8")
        assert XS.next_wait(["t"], XS.parse_at("2026-12-22 08:00")) == -1
    finally:
        XS.DIR = old


PLAN = {"art": "g-arima", "cards": {"c": {"title": "題", "sub": "", "cols": ["年", "馬"], "rows": [["2025", "あ"], ["2024", "い"]], "hot": [0]}}}
POST = {"id": "a", "at": "2026-12-25 07:30", "text": "本文", "url": "/column/a/", "card": "c"}


def _fake(monkey: dict, fn):
    old = {k: getattr(XS, k) for k in monkey}
    for k, v in monkey.items():
        setattr(XS, k, v)
    try:
        return fn()
    finally:
        for k, v in old.items():
            setattr(XS, k, v)


def test_card_post_puts_url_in_reply():
    sent = []

    def post(text, media_id="", reply_to=""):
        sent.append((text, media_id, reply_to))
        return str(len(sent))
    st = _fake({"upload_image": lambda b: "m1", "post_text": post}, lambda: XS.send_one(POST, PLAN))
    assert sent[0] == ("本文", "m1", "")                     # 本文にURLを入れない
    assert sent[1][0].endswith("https://www.ai-keiba-log.com/column/a/") and sent[1][2] == "1"
    assert st["x_id"] == "1" and st["reply_id"] == "2" and st["image"]


def test_card_falls_back_to_url_in_text():
    def bad(b):
        raise RuntimeError("media 500")
    sent = []
    st = _fake({"upload_image": bad, "post_text": lambda t, m="", reply_to="": sent.append(t) or "1"}, lambda: XS.send_one(POST, PLAN))
    assert sent == [XS.full_text(POST)] and "media 500" in st["image_error"]


def test_workflow_row_starts_workflow_not_post():
    row = {"id": "w", "at": "2026-12-27 14:05", "workflow": "social.yml"}
    assert XS.check([row]) == []
    ran = []
    st = _fake({"start_workflow": ran.append, "post_text": lambda *a, **k: 1 / 0}, lambda: XS.send_one(row, {}))
    assert ran == ["social.yml"] and "started" in st and "x_id" not in st


def test_reply_failure_keeps_main_post():
    def post(text, media_id="", reply_to=""):
        if reply_to:
            raise RuntimeError("x 403")
        return "1"
    st = _fake({"upload_image": lambda b: "m", "post_text": post}, lambda: XS.send_one(POST, PLAN))
    assert st["x_id"] == "1" and "403" in st["reply_error"]


def test_regist_names():
    import tempfile
    d = Path(tempfile.mkdtemp())
    p = {"id": "r", "at": "2027-01-14 20:30", "text": "ふつう", "regist": {"race": "日経新春杯", "age": [7, 99], "text": "{n}頭：{names}"}}
    assert XS.check([p]) == []

    def go(horses, race="日経新春杯", day="20270117"):
        (d / f"regist_{day}_08.json").write_text(json.dumps({"race": race, "horses": [{"name": n, "sex_age": a} for n, a in horses]}), encoding="utf-8")
        out = _fake({"NOMI": d}, lambda: XS.with_names(p, "20270114")["text"])
        (d / f"regist_{day}_08.json").unlink()
        return out
    assert _fake({"NOMI": d}, lambda: XS.with_names(p, "20270114")) is p                       # 登録がまだ無い
    assert go([("ア", "牡4"), ("イ", "せん8"), ("ウ", "牝7")]) == "2頭：イ、ウ"
    assert go([("ア", "牡4")]) == "ふつう" and go([("イ", "牡8")], race="京成杯") == "ふつう"
    assert go([("イ", "牡8")], day="20270110") == "ふつう"                                      # 終わったレース
    long = go([("ア" * 9, "牡8")] * 18)
    assert long.startswith("18頭：") and long.endswith("など") and XS.x_len(long) <= 280


def test_bad_card_is_an_error():
    assert "cards に無い" in XS.check([POST], {})[0]
    assert XS.check([], {"c": {"cols": ["a"], "rows": [["1", "2"]]}})


def test_card_images_render():
    import io
    from PIL import Image
    for f in sorted((ROOT / "social" / "schedule").glob("*.json")):
        plan = json.loads(f.read_text(encoding="utf-8"))
        for c in (plan.get("cards") or {}).values():
            w, h = Image.open(io.BytesIO(XS.card_jpeg(c, plan["art"]))).size
            assert ((w, h) == (1080, 1350) if c.get("hook") else w == 1200 and 675 <= h <= 1500), (f, c["title"], h)   # 4:5 より縦長だとタイムラインで切れる


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
