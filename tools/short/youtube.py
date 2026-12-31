"""YouTube への投稿・説明文の書き直し・非公開への切り替え（YouTube Data API v3）。

鍵は GitHub Secrets の YT_CLIENT_ID・YT_CLIENT_SECRET・YT_REFRESH_TOKEN。許可の範囲は youtube.force-ssl（投稿・説明文の変更・動画の一覧）。
"""
from __future__ import annotations

import os
from pathlib import Path

import requests

import core

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
CHANNEL = "UCNdjDLYnweFLYWrVFZAzo5Q"  # @zentou_log
KEYS = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")


class YouTubeError(RuntimeError):
    pass


def ready() -> bool:
    return all(os.environ.get(k) for k in KEYS)


def _ok(r: requests.Response, what: str) -> requests.Response:
    if not r.ok:
        try:
            e = r.json().get("error")
            msg = e.get("message") if isinstance(e, dict) else f"{e} {r.json().get('error_description', '')}"
        except ValueError:
            msg = ""
        raise YouTubeError(f"{what} {r.status_code}: {str(msg)[:300]}")
    return r


def session() -> requests.Session:
    """投稿の許可（refresh token）から、1時間だけ使える鍵をもらう。違うチャンネルの許可なら止める。"""
    r = _ok(requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}), "許可の更新に失敗")
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    me = _ok(s.get(f"{API}/channels", params={"part": "id", "mine": "true"}, timeout=60), "チャンネルを読めない").json().get("items") or []
    if [x["id"] for x in me] != [CHANNEL]:
        raise YouTubeError("許可したアカウントが @zentou_log のチャンネルではない")
    return s


def recent_titles(s: requests.Session) -> list[str]:
    """チャンネルに上げた新しい50本の題名（非公開も含む）。"""
    r = s.get(f"{API}/playlistItems", params={"part": "snippet", "playlistId": "UU" + CHANNEL[2:], "maxResults": 50}, timeout=60)
    return [x["snippet"]["title"] for x in _ok(r, "動画の一覧を読めない").json().get("items") or []]


def body(title: str, description: str, cfg: dict) -> dict:
    """公開範囲は必ず書く（書かないと公開になる）。AIで作った映像の申告は「はい」、子ども向けは「いいえ」。"""
    if cfg["privacy"] not in ("private", "unlisted", "public"):
        raise YouTubeError(f"公開範囲の指定が正しくない: {cfg['privacy']}")
    return {"snippet": {"title": title, "description": description, "categoryId": cfg["category_id"], "defaultLanguage": "ja", "defaultAudioLanguage": "ja"},
            "status": {"privacyStatus": cfg["privacy"], "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}


def upload(s: requests.Session, video: Path, title: str, description: str, cfg: dict) -> str:
    if len(title) > 100 or len(description.encode()) > 5000:
        raise YouTubeError("題名か説明文が長すぎる")
    r = _ok(s.post(UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"}, json=body(title, description, cfg), timeout=60,
                   headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)}), "投稿を始められない")
    with video.open("rb") as f:
        r = _ok(s.put(r.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600), "動画を送れない")
    return r.json()["id"]


def rewrite(s: requests.Session, vid: str, description: str) -> None:
    """説明文だけを書き直す（ほかの項目は今の値を送り返す。送らないと消える）。"""
    it = _ok(s.get(f"{API}/videos", params={"part": "snippet", "id": vid}, timeout=60), "動画を読めない").json().get("items") or []
    if not it:
        raise YouTubeError(f"動画が見つからない: {vid}")
    old = it[0]["snippet"]
    sn = {k: old[k] for k in ("title", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in old}
    _ok(s.put(f"{API}/videos", params={"part": "snippet"}, json={"id": vid, "snippet": {**sn, "description": description}}, timeout=60), "説明文を書き直せない")


def hide(s: requests.Session, vid: str) -> None:
    """非公開に戻す。"""
    _ok(s.put(f"{API}/videos", params={"part": "status"}, timeout=60, json={"id": vid, "status": {
        "privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}), "非公開にできない")
