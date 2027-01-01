"""できた長尺を YouTube に非公開で上げ、サムネをつけ、publish_at があれば公開を予約する。GitHub Actions の中で動かす。

python tools/long/kit/post.py <動画の置き場> <動画.mp4>
post.json：{title, lead:[説明文の先頭], about:[説明], publish_at:"2027-01-02T09:00:00Z"か無し, campaign}。章の時刻は info.json から自動で入れる。
公開範囲は必ず private で上げる。同じ題名があれば止める。結果は <置き場>/posted.json。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent / "short"))
import youtube  # noqa: E402


def description(p: dict, info: dict) -> str:
    url = f"https://www.ai-keiba-log.com/results/?utm_source=youtube&utm_medium=video&utm_campaign={p['campaign']}"
    ch = [f"{int(a) // 60}:{int(a) % 60:02d} {t}" for t, a in info["ch"]]
    return "\n".join(["▼1円でも増やす挑戦のいまの成績（無料・外れも公開）", url, "", *p["about"], "", *ch, "",
                      "・馬が走る映像はAIのシミュレーション、挿絵はAIで作った絵で、実際のレース映像ではありません。", "・的中や利益を保証するものではありません。",
                      "・馬券は20歳になってから。", "", p["tags"]])


def main() -> None:
    d, mp4 = Path(sys.argv[1]), Path(sys.argv[2])
    p, info = json.loads((d / "post.json").read_text("utf-8")), json.loads((d / "out" / "info.json").read_text())
    s = youtube.session()
    if p["title"] in youtube.recent_titles(s):
        raise SystemExit("同じ題名の動画がもうある")
    vid = youtube.upload(s, mp4, p["title"], description(p, info), {"privacy": "private", "category_id": "17"})
    print("上げた:", f"https://youtu.be/{vid}", flush=True)
    (d / "posted.json").write_text(json.dumps({"id": vid, "title": p["title"], "publish_at": p.get("publish_at")}, ensure_ascii=False), "utf-8")
    r = s.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": vid, "uploadType": "media"},
               data=(d / "thumb.jpg").read_bytes(), headers={"Content-Type": "image/jpeg"}, timeout=120)
    print("サムネ:", r.status_code, "" if r.ok else r.text[:300])
    if p.get("publish_at"):
        youtube._ok(s.put(f"{youtube.API}/videos", params={"part": "status"}, timeout=60, json={"id": vid, "status": {
            "privacyStatus": "private", "publishAt": p["publish_at"], "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
            "embeddable": True, "license": "youtube", "publicStatsViewable": True}}), "予約できない")
    v = s.get(f"{youtube.API}/videos", params={"part": "status", "id": vid}, timeout=60).json()["items"][0]
    print("確認:", v["status"])


if __name__ == "__main__":
    main()
