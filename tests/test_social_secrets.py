"""SNS投稿（scraper/social.py）：通信エラーの文に混ざったアクセストークンを、保存・出力の前に伏せる（監査 M5）。

requests は接続に失敗すると、例外の文に URL 全体（クエリの access_token=... を含む）を入れる。
それを posts.json・status.json（リポジトリに保存し、/social/ ページにも出る）やログに書いていた。
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import social  # noqa: E402

TOKEN = "IGQWRtesttoken0123456789abcdefSECRET"


def real_error(params):
    """誰も待ち受けていない手元のポートへ実際に送り、requests が作る本物の例外を得る。"""
    try:
        _REAL_GET("http://127.0.0.1:9/v23.0/me", params=params, timeout=3)
    except requests.RequestException as ex:
        return ex
    raise AssertionError("接続できてしまった")


_REAL_GET = requests.get


def test_requests_error_really_contains_the_token():
    """前提の確認：伏せる前の例外文には、トークンがそのまま入っている。"""
    assert TOKEN in str(real_error({"fields": "user_id", "access_token": TOKEN}))


def test_safe_err_hides_token_in_query_string():
    msg = social.safe_err(real_error({"fields": "user_id", "access_token": TOKEN}))
    assert TOKEN not in msg and "SECRET" not in msg
    assert "access_token=***" in msg
    assert "/v23.0/me" in msg and "fields=user_id" in msg   # 原因を調べる手がかりは残す


def test_safe_err_hides_other_secret_parameters_and_bearer():
    msg = social.safe_err("GET /x?client_secret=abc123XYZ&fb_exchange_token=qqq999&appsecret_proof=deadbeef&fields=id "
                          "Authorization: Bearer AAAAzzzz1111 oauth_token=tttt oauth_signature=ssss%3D")
    for leaked in ("abc123XYZ", "qqq999", "deadbeef", "AAAAzzzz1111", "tttt", "ssss"):
        assert leaked not in msg, msg
    assert "fields=id" in msg


def test_safe_err_hides_the_configured_secrets_wherever_they_appear(monkeypatch):
    """クエリの形でなくても、環境変数に入っている鍵そのものが文中にあれば伏せる。"""
    monkeypatch.setenv("THREADS_ACCESS_TOKEN", "THsecretvalue1234567890")
    monkeypatch.setenv("X_ACCESS_SECRET", "xsecret/with+chars==")
    msg = social.safe_err("failed: token THsecretvalue1234567890 rejected; sig xsecret%2Fwith%2Bchars%3D%3D and xsecret/with+chars==")
    assert "THsecretvalue" not in msg and "xsecret" not in msg


def test_safe_err_keeps_ordinary_messages():
    assert social.safe_err(RuntimeError("media 400: {'message': 'Invalid image', 'fbtrace_id': 'AbC'}")) == \
        "media 400: {'message': 'Invalid image', 'fbtrace_id': 'AbC'}"


def test_safe_err_hides_before_cutting(monkeypatch):
    """先に切ってから伏せると、途中で切れたトークンが残る。伏せてから切る。"""
    msg = social.safe_err("x" * 280 + "?access_token=" + TOKEN, 300)
    assert len(msg) <= 300 and TOKEN[:6] not in msg


@pytest.fixture
def ig_post(tmp_path, monkeypatch):
    monkeypatch.setattr(social, "SOCIAL", tmp_path)
    monkeypatch.setenv("IG_ACCESS_TOKEN", TOKEN)
    monkeypatch.setenv("IG_USER_ID", "17841400000000000")
    for k in ("X_API_KEY", "THREADS_ACCESS_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(social, "live", lambda url: True)
    monkeypatch.setattr(social.time, "sleep", lambda s: None)
    date = "20261224"
    created = datetime.now(social.JST).strftime("%Y-%m-%d %H:%M")
    (tmp_path / date).mkdir()
    (tmp_path / date / "posts.json").write_text(json.dumps({"date": date, "posts": {"p1": {
        "kind": "summary", "created": created, "image": "/social/20261224/p1.png", "ig_caption": "本日の結果",
        "x": "off", "threads": "off", "instagram": "pending"}}}), encoding="utf-8")

    class Created:
        ok, content = True, b"{}"
        def json(self):
            return {"id": "999"}
    # 画像の登録（POST）は通り、取り込みの確認（GET。URLにトークンが付く）で接続に失敗する
    monkeypatch.setattr(requests, "post", lambda *a, **k: Created())
    monkeypatch.setattr(requests, "get", lambda url, **k: (_ for _ in ()).throw(real_error(k.get("params"))))
    return tmp_path / date / "posts.json"


def test_publish_does_not_store_the_token_in_posts_json(ig_post):
    social.publish("20261224")
    text = ig_post.read_text(encoding="utf-8")
    err = json.loads(text)["posts"]["p1"]["instagram_error"]
    assert "Max retries exceeded" in err or "Connection" in err   # 失敗の理由は残る
    assert TOKEN not in text and TOKEN[:10] not in text


def test_publish_does_not_print_the_token(ig_post, capsys):
    social.publish("20261224")
    out = capsys.readouterr()
    assert "p1 instagram error" in out.out
    assert TOKEN not in out.out + out.err and TOKEN[:10] not in out.out


def test_threads_refresh_failure_does_not_expose_the_token(tmp_path, monkeypatch):
    """鍵の延長（GET の URL にトークンが付く）が接続に失敗しても、例外文（ログに出る）にトークンを残さない。"""
    monkeypatch.setenv("THREADS_ACCESS_TOKEN", "THQWtesttoken0123456789SECRET")
    monkeypatch.setattr(requests, "get", lambda url, **k: (_ for _ in ()).throw(real_error(k.get("params"))))
    with pytest.raises(Exception) as info:
        social.threads_refresh(tmp_path / "new")
    shown = "".join(__import__("traceback").format_exception(info.value))
    assert "THQWtesttoken" not in shown
    assert not (tmp_path / "new").exists()


def test_every_stored_exception_text_goes_through_safe_err():
    """例外の文を str(ex) のまま保存・出力している箇所を残さない（__main__ の status.json への記録を含む）。"""
    src = (ROOT / "scraper" / "social.py").read_text(encoding="utf-8")
    assert not re.findall(r"str\(ex2?\)\[", src)
    assert not re.findall(r"error: \{ex\}", src)
    assert src.count("safe_err(ex") >= 4
