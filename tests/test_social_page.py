"""SNS投稿の確認ページ（/social/）：日付でないフォルダを日数に数えず、画像の無い投稿でも作れる（監査 M6 のうち小さな不具合）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build


def make(tmp_path, monkeypatch, days, extra=None):
    root, out, pages = tmp_path / "repo", tmp_path / "out", {}
    for i, d in enumerate(days):
        (root / "social" / d).mkdir(parents=True)
        post = {"kind": "summary", "created": f"{d[:4]}-{d[4:6]}-{d[6:]} 21:00", "image": f"/social/{d}/p.png",
                "x": "posted", "instagram": "off", "x_text": f"文面{d}", "ig_caption": ""}
        (root / "social" / d / "posts.json").write_text(json.dumps({"date": d, "posts": {"p": {**post, **(extra or {}).get(d, {})}}}), encoding="utf-8")
    monkeypatch.setattr(build, "ROOT", root)
    monkeypatch.setattr(build, "OUT", out)
    monkeypatch.setattr(build, "write", lambda path, html, *a, **k: pages.__setitem__(path, html))
    monkeypatch.setattr(build, "page", lambda title, body, *a, **k: body)
    return root, pages


DAYS = ["20261217", "20261218", "20261219", "20261220", "20261221", "20261222", "20261223", "20261224"]


def test_shows_the_latest_seven_days_even_with_a_non_date_folder(tmp_path, monkeypatch):
    """social/schedule/（予約投稿の置き場）が「直近7日」の1枠を取り、実際は6日分しか出ていなかった。"""
    root, pages = make(tmp_path, monkeypatch, DAYS)
    (root / "social" / "schedule").mkdir()
    (root / "social" / "schedule" / "x.json").write_text("{}", encoding="utf-8")
    build.social_page()
    html = pages["/social/"]
    shown = [d for d in DAYS if f"文面{d}" in html]
    assert shown == DAYS[1:], shown


def test_post_without_an_image_does_not_stop_the_build(tmp_path, monkeypatch):
    """画像の無い投稿が1件あると KeyError でサイトの生成全体が止まっていた。"""
    days = DAYS[-2:]
    root, pages = make(tmp_path, monkeypatch, days)
    p = root / "social" / days[-1] / "posts.json"
    st = json.loads(p.read_text(encoding="utf-8"))
    del st["posts"]["p"]["image"]
    p.write_text(json.dumps(st), encoding="utf-8")
    build.social_page()
    html = pages["/social/"]
    assert f"文面{days[-1]}" in html and f"文面{days[0]}" in html
    assert "<img src=''" not in html and html.count("<img ") == 1


def test_post_with_an_image_is_rendered_as_before(tmp_path, monkeypatch):
    _, pages = make(tmp_path, monkeypatch, DAYS[-1:])
    build.social_page()
    assert "<section class='card sp'><img src='/social/20261224/p.png' alt='' loading='lazy' width='270' height='338'><div>" in pages["/social/"]
