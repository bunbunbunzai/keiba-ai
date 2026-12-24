"""X の投稿の表示回数の集計（scripts/x_metrics.py）。実行: python tests/test_x_metrics.py"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import x_metrics as M  # noqa: E402


def tw(i, v, **k):
    return {"id": str(i), "text": "t", "public_metrics": {"impression_count": v}, **k}


def test_summarize_by_shape_without_replies():
    s = M.summarize([tw(1, 10, attachments={"media_keys": ["a"]}, entities={"urls": [{}]}), tw(2, 50, attachments={"media_keys": ["a"]}),
                     tw(3, 9, entities={"urls": [{}]}), tw(4, 999, referenced_tweets=[{"type": "replied_to", "id": "1"}])])
    assert s["by_shape"]["image"]["n"] == 2 and s["by_shape"]["image"]["views_median"] == 30
    assert s["by_shape"]["link"]["n"] == 1 and "text" not in s["by_shape"]
    assert [p["id"] for p in s["posts"]] == ["2", "1", "3"]
    assert "画像 2件" in M.line(s, 0)


def test_last_week():
    a, b = M.last_week(datetime(2026, 12, 28, 13, 30, tzinfo=M.JST))
    assert (a.strftime("%m%d"), b.strftime("%m%d")) == ("1221", "1228")


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
