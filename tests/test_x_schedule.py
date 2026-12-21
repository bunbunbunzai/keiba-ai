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
        posts = json.loads(f.read_text(encoding="utf-8"))["posts"]
        assert posts, f
        assert XS.check(posts) == [], (f, XS.check(posts))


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
