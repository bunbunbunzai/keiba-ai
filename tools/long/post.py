"""長尺動画を YouTube（@zentou_log）に「非公開」で上げて、サムネをつける。GitHub Actions（long-post.yml）の中で動かす。

- 公開範囲はここでは必ず private。公開は、見てもらってOKが出たあとに別に行う
- 同じ題名の動画がもうあれば止める（二重に上げない）
- 説明文のリンクのうち、まだ開けないもの（下書きの記事など）は、見出しごと外す
使い方：python tools/long/post.py <動画>
"""
import json
import sys
from pathlib import Path

import requests

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "short"))
import youtube  # noqa: E402

P = json.loads((HERE / "post.json").read_text("utf-8"))
CFG = {"privacy": "private", "category_id": "17"}


def description() -> str:
    d, i = P["description"], 0
    out = []
    while i < len(d):
        if i + 1 < len(d) and d[i + 1].startswith("https://"):
            code = requests.get(d[i + 1], timeout=30).status_code
            print("リンク", code, d[i + 1])
            if code >= 400:
                i += 3  # 見出し・リンク・空行
                continue
        out.append(d[i])
        i += 1
    return "\n".join(out)


def main() -> None:
    s, video = youtube.session(), Path(sys.argv[1])
    if P["title"] in youtube.recent_titles(s):
        raise SystemExit("同じ題名の動画がもうある")
    vid = youtube.upload(s, video, P["title"], description(), CFG)
    print("上げた:", f"https://youtu.be/{vid}", flush=True)
    r = s.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": vid, "uploadType": "media"},
               data=(HERE / "thumbnail.jpg").read_bytes(), headers={"Content-Type": "image/jpeg"}, timeout=120)
    print("サムネ:", r.status_code, "" if r.ok else r.text[:300])
    v = s.get(f"{youtube.API}/videos", params={"part": "snippet,status", "id": vid}, timeout=60).json()["items"][0]
    print("確認:", v["status"], v["snippet"]["title"])
    print(v["snippet"]["description"])


if __name__ == "__main__":
    main()
