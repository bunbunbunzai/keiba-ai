"""上げた長尺動画の公開の予約と、公開後の案内コメント。GitHub Actions（long-after.yml）の中で動かす。

after.json は1件の {…} か、何件かの [{…},…]。do が "schedule" なら publish_at（UTC）に公開を予約、"unschedule" なら予約をやめて非公開に戻す（消さない）、"comment" なら公開済みを確かめてコメントを1つ書く、"check" なら今の状態を見るだけ。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "short"))
import youtube  # noqa: E402

J = json.loads((HERE / "after.json").read_text("utf-8"))


def look(s, A) -> dict:
    v = youtube._ok(s.get(f"{youtube.API}/videos", params={"part": "status,processingDetails,contentDetails", "id": A["id"]}, timeout=60), "動画を読めない").json()["items"][0]
    print("状態:", v["status"], v.get("processingDetails", {}).get("processingStatus"), v["contentDetails"].get("duration"), v["contentDetails"].get("contentRating"))
    return v["status"]


def run(s, A) -> None:
    st = look(s, A)
    if A["do"] in ("schedule", "unschedule"):
        if st["privacyStatus"] != "private":
            raise SystemExit("もう非公開ではないので、さわらない")
        # 送らない項目は初期値に戻るので、今の値も送り返す。publishAt を送らなければ予約が消えて非公開のまま
        keep = {k: st[k] for k in ("embeddable", "license", "publicStatsViewable") if k in st}
        when = {"publishAt": A["publish_at"]} if A["do"] == "schedule" else {}
        youtube._ok(s.put(f"{youtube.API}/videos", params={"part": "status"}, timeout=60, json={"id": A["id"], "status": {
            **keep, **when, "privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}), "予約を変えられない")
        look(s, A)
    elif A["do"] == "comment":
        if st["privacyStatus"] != "public":
            raise SystemExit("まだ公開されていない")
        q = {"part": "snippet", "videoId": A["id"], "maxResults": 100}
        old = youtube._ok(s.get(f"{youtube.API}/commentThreads", params=q, timeout=60), "コメントを読めない").json().get("items") or []
        if any(x["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value") == youtube.CHANNEL for x in old):
            raise SystemExit("チャンネルのコメントがもうある")
        r = youtube._ok(s.post(f"{youtube.API}/commentThreads", params={"part": "snippet"}, timeout=60, json={"snippet": {
            "videoId": A["id"], "topLevelComment": {"snippet": {"textOriginal": "\n".join(A["comment"])}}}}), "コメントを書けない")
        print("コメント:", r.json()["id"])


def main() -> None:
    s, bad = youtube.session(), 0
    for A in J if isinstance(J, list) else [J]:
        print("----", A["do"], A["id"])
        try:
            run(s, A)
        except SystemExit as e:  # 1件がだめでも、残りは続ける
            print("だめ:", e)
            bad = 1
    raise SystemExit(bad)


if __name__ == "__main__":
    main()
