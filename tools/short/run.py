"""重賞ショートの自動投稿の本体（.github/workflows/short.yml から呼ぶ）。

使い方:
  python tools/short/run.py auto                                … 対象の重賞を探し、動画を作り、点検に通れば投稿する（config.json の enabled が true のときだけ）
  python tools/short/run.py watch                               … 投稿済みの動画の印を今の予想と照らし、変わっていれば説明文に書き足す（◎が取消なら非公開に戻す）
  python tools/short/run.py sample --date YYYYMMDD --race ID    … 動画と投稿文を作るだけ（投稿しない）。--dummy-voice で鍵なし
  python tools/short/run.py test-upload --date .. --race ..     … sample を必ず「非公開」で上げてみる（記録は残さない）

点検に落ちたら投稿せずに終了コード1で終わる（alert.yml が知らせる）。
投稿の記録は social/short/<レースID>.json。送る直前に「送信中」と書いて保存するので、途中で止まっても二重には投稿しない。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

import core
import page
import voice
import youtube

HERE = Path(__file__).resolve().parent


def film(work: Path, *args: str) -> None:
    subprocess.run(["node", str(HERE / "film.mjs"), str(work), *args], check=True, timeout=600)


def shoot(work: Path, parts: int = 3) -> None:
    """映像を parts 個に分けて同時に撮り、つなぐ（どの組も同じ種で最初から計算し、受け持ちのコマだけを描く）。"""
    ps = [subprocess.Popen(["node", str(HERE / "film.mjs"), str(work), "--part", f"{i}/{parts}"]) for i in range(1, parts + 1)]
    try:
        rc = [x.wait(timeout=2400) for x in ps]
    finally:
        for x in ps:
            x.kill()
    if any(rc):
        raise RuntimeError(f"撮影に失敗した（{rc}）")
    (work / "parts.txt").write_text("".join(f"file 'part_{i}.mp4'\n" for i in range(1, parts + 1)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(work / "parts.txt"), "-c", "copy", str(work / "film.mp4")], check=True)


def make(date: str, race_id: str, work: Path, cfg: dict, engine: str = "gemini") -> dict:
    """1本作る。返すのは {p, marks, lines, heard, video, file, tries, top}。"""
    p = core.load_race(date, race_id)
    marks = core.marks_of(p)
    if not marks.get("◎"):
        raise ValueError("◎が無い")
    work.mkdir(parents=True, exist_ok=True)
    chosen = page.choose(p)
    page.build(p, work / "page", chosen)
    film(work, "--trace")
    trace = json.loads((work / "trace.json").read_text(encoding="utf-8"))
    if trace["order"]["top"][:2] != chosen["top"]:
        raise RuntimeError(f"選んだ回と下見の着順が違う {chosen} / {trace['order']}")
    n = voice.narrate(p, trace, work / "voice", cfg, engine)
    caps = [{"at": x["at"], "text": x["said"]} for x in n["lines"] if x.get("file")]
    (work / "script.json").write_text(json.dumps({"pre": n["pre"], "total": n["total"], "order": trace["order"], "captions": caps,
                                                  "stills": [2, n["pre"] + 1, n["pre"] + 6, n["pre"] + trace["end"] - 4, n["total"] - 1]},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    shoot(work)
    out = work / f"{race_id}.mp4"
    voice.mix(n, work / "film.mp4", out)
    heard = None if engine == "dummy" else voice.hear(out, work, cfg)
    (work / "post.txt").write_text(core.title(p) + "\n\n" + core.description(p, chosen["tries"]) + "\n", encoding="utf-8")
    (work / "report.json").write_text(json.dumps({"race": race_id, "marks": marks, "chosen": chosen, "order": trace["order"], "video": voice.probe(out), "heard": heard, "lines": [
        {k: x.get(k) for k in ("kind", "at", "sec", "tempo", "said")} | {"voiced": bool(x.get("file"))} for x in n["lines"]]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"p": p, "marks": marks, "lines": n["lines"], "heard": heard, "video": voice.probe(out), "file": out, "tries": chosen["tries"], "top": trace["order"]["top"]}


def live(p: dict, want: dict, tries: int = 6, wait: int = 60) -> dict | None:
    """公開中のページの印。予想の保存から公開までは数分かかるので、合うまで少し待つ。"""
    got = None
    for i in range(tries):
        try:
            r = requests.get(core.page_url(p), params={"t": int(time.time())}, timeout=30, headers={"User-Agent": "Mozilla/5.0 (compatible; zentou-short)"})
            got = core.live_marks(r.content.decode("utf-8", "replace")) if r.ok else None
        except requests.RequestException:
            got = None
        if got == want:
            break
        if i < tries - 1:
            time.sleep(wait)
    return got


def sync() -> None:
    subprocess.run(["git", "pull", "--rebase", "--autostash", "-q"], cwd=core.ROOT, check=True)


def save(race_id: str, st: dict, what: str) -> None:
    """記録を書いて、その場で main に保存する。保存できなければ止まる（記録なしに投稿しない）。"""
    f = core.state_path(race_id)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    subprocess.run(["git", "add", str(f)], cwd=core.ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"short: {what} {race_id}"], cwd=core.ROOT, check=True)
    subprocess.run(["bash", "scripts/push_retry.sh", "-n", "5", "-s", "7"], cwd=core.ROOT, check=True)


def load_state(race_id: str) -> dict | None:
    f = core.state_path(race_id)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def auto(work: Path, cfg: dict) -> int:
    if not cfg["enabled"]:
        print("投稿はオフ（tools/short/config.json の enabled）")
        return 0
    todo = core.targets(datetime.now(core.JST), cfg)
    print("対象:", todo or "なし")
    if not todo:
        return 0
    yt, failed = youtube.session(), []
    for date, rid in todo[:cfg["max_per_run"]]:
        try:
            m = make(date, rid, work / rid, cfg)
            sync()                                   # 作っているあいだに予想が変わっていないか、最新の予想で見る
            p = core.load_race(date, rid)
            bad = core.check(p, used_marks=m["marks"], live=live(p, m["marks"]), lines=m["lines"], heard=m["heard"], video=m["video"], cfg=cfg,
                             state=load_state(rid), uploaded_titles=youtube.recent_titles(yt), tries=m["tries"], top=m["top"])
            if bad:
                raise ValueError("点検に通らないので投稿しない：" + " / ".join(bad))
            st = {"date": date, "status": "sending", "title": core.title(p), "marks": m["marks"], "privacy": cfg["privacy"], "tries": m["tries"], "since": int(time.time())}
            save(rid, st, "送信の前")
            st |= {"id": youtube.upload(yt, m["file"], core.title(p), core.description(p, m["tries"]), cfg), "status": "posted",
                   "at": datetime.now(core.JST).strftime("%Y-%m-%d %H:%M")}
            print(f"投稿した: https://youtu.be/{st['id']}（{cfg['privacy']}）")
            save(rid, st, "投稿")
        except Exception as e:  # noqa: BLE001  1本の失敗でほかのレースを止めない
            failed.append(rid)
            print(f"::error::{rid} {type(e).__name__}: {e}")
    return 1 if failed else 0


def watch(cfg: dict) -> int:
    now, failed, yt = datetime.now(core.JST), 0, None
    for f in sorted(core.STATE.glob("jra_*.json")):
        st = json.loads(f.read_text(encoding="utf-8"))
        if st.get("status") == "sending" and now.timestamp() - st.get("since", 0) < 1800:
            continue                                                 # いま送っている最中（30分以内）
        if st.get("status") == "sending":
            print(f"::error::{f.stem} 送信中のまま止まっている。YouTube Studio で動画があるか確かめる")
            failed = 1
            continue
        if st.get("status") != "posted" or st["date"] < now.strftime("%Y%m%d"):
            continue
        try:
            import social  # noqa: PLC0415
            p = core.load_race(st["date"], f.stem)
            t = social.post_dt(st["date"], p)
            if t and t <= now:
                continue
            new, hon = core.marks_of(p), st["marks"]["◎"][0]
            if hon in core.scratched(p):
                yt = yt or youtube.session()
                youtube.hide(yt, st["id"])
                save(f.stem, st | {"status": "hidden"}, "◎の取消で非公開")
                print(f"::error::{f.stem} ◎{hon}番が取消・除外とみられるので、動画を非公開に戻した")
                failed = 1
                continue
            note = core.change_note(st["marks"], new, p, now.strftime("%-m/%-d %H:%M"))
            shown = st.get("shown", st["marks"])
            if any(shown.get(m) != new.get(m) for m in core.MAIN):   # 前に書いた内容から変わったときだけ（元に戻ったら注記を消す）
                yt = yt or youtube.session()
                q = p | {"marks": st["marks"]}                       # 本文の印は動画のまま。今の印は注記に書く
                youtube.rewrite(yt, st["id"], core.description(q, st["tries"], note))
                save(f.stem, st | {"shown": new}, "印の変更を説明文に反映")
                print(f"{f.stem} 説明文を直した：{note or '元の印に戻った'}")
        except Exception as e:  # noqa: BLE001
            print(f"::error::{f.stem} {type(e).__name__}: {e}")
            failed = 1
    return failed


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["auto", "watch", "sample", "test-upload"])
    a.add_argument("--date")
    a.add_argument("--race")
    a.add_argument("--work", default="_short")
    a.add_argument("--dummy-voice", action="store_true")
    o = a.parse_args()
    cfg, work = core.config(), Path(o.work).resolve()
    if o.mode == "auto":
        return auto(work, cfg)
    if o.mode == "watch":
        return watch(cfg)
    if not o.date or not o.race:
        a.error("--date と --race が要る")
    yt = youtube.session() if o.mode == "test-upload" else None      # 鍵の間違いは、作る前（約10分前）に分かるようにする
    m = make(o.date, o.race, work / o.race, cfg, "dummy" if o.dummy_voice else "gemini")
    print(json.dumps(m["video"], ensure_ascii=False), m["file"])
    bad = core.check(m["p"], used_marks=m["marks"], live=live(m["p"], m["marks"], tries=1), lines=m["lines"], heard=m["heard"], video=m["video"], cfg=cfg,
                     state=None, uploaded_titles=[], tries=m["tries"], top=m["top"])
    print("点検:", " / ".join(bad) or "問題なし")
    if o.mode == "test-upload":
        vid = youtube.upload(yt, m["file"], "【テスト】" + core.title(m["p"]), core.description(m["p"], m["tries"]), cfg | {"privacy": "private"})
        print(f"非公開で上げた: https://studio.youtube.com/video/{vid}/edit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
