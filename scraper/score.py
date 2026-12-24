"""予想と結果を照合して回収率を出す（各点100円の均等買い）。

予想ファイル predictions/<date>/<race_id>.json の形式:
{
  "race_id": "...", "results_key": "jra_08_11" または楽天のRACEID,
  "marks": {"◎": 9, "〇": 8, "▲": 6, "△": [1, 2], "☆": [14]},
  "confidence": "B",            # A/B/C/見送り
  "bets": [{"type": "3連複", "combo": "6-8-9"}, {"type": "ワイド", "combo": "6-9"}, {"type": "複勝", "combo": "6"}]
}
出力: results/<date>/score.json と ledger.csv（全期間の1レース1行の記録）
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from common import DATA_DIR

ROOT = DATA_DIR.parent
UNORDERED = {"複勝", "枠連", "ワイド", "馬連", "3連複"}
EXIT_BAD_PREDICTION = 2  # 採点と保存は済んだが、読めない予想ファイルがあった（live.py と daily.yml は保存を続けたうえで失敗にする）


def norm(kind: str, combo: str) -> str:
    parts = [str(int(x)) for x in str(combo).replace("－", "-").split("-") if x.strip()]
    return "-".join(sorted(parts, key=int) if kind in UNORDERED else parts)


def first(rows, pos):
    return next((r["number"] for r in rows if str(r.get("finish")) == str(pos)), None)


SCRATCH = ("取消", "除外")  # 発走前に取り消し・除外された馬（その馬を含む馬番号の買い目は返還）。中止・失格は発走しているので返還しない
HORSE_NO_TYPES = {"単勝", "複勝", "ワイド", "馬連", "馬単", "3連複", "3連単"}  # 馬番号で買う券種（枠連は枠番号なので馬番から返還を決められない）


def scratched(rows) -> set[str]:
    """着順・着差の欄に取消・除外と書かれた馬番。中央は着順欄、地方は着差欄に出る。"""
    out = set()
    for r in rows:
        if r.get("number") is None:
            continue
        if any(w in str(r.get("finish") or "") or w in str(r.get("margin") or "") for w in SCRATCH):
            out.add(str(int(r["number"])))
    return out


def placings(rows) -> list[list[int]]:
    """3着以内の全頭を正式な順位のまま [順位, 馬番] で返す（同着は同じ順位で複数頭）。"""
    out = []
    for r in rows:
        f = str(r.get("finish") or "")
        if f.isdigit() and 1 <= int(f) <= 3 and r.get("number") is not None:
            out.append([int(f), int(r["number"])])
    return sorted(out)


def is_hit(sc: dict) -> bool:
    """当たり券が1点以上あるか（返還だけのレースは的中ではない）。hit_count の無い古い採点は払戻の有無で見る。"""
    if sc.get("hit_count") is not None:
        return int(sc["hit_count"]) > 0
    return (sc.get("return") or 0) > 0


def score_race(pred: dict, res: dict) -> dict:
    payouts = res.get("payouts", {})
    pay = {k: {norm(k, p["combo"]): p["yen"] for p in v} for k, v in payouts.items() if not k.startswith("_")}
    rows = res.get("rows", [])
    # 返還の対象：払戻表の返還の注記＋着順・着差の欄の取消・除外（払戻表に注記が無いことがあるため両方を見る）
    refund = {str(int(x)) for x in payouts.get("_refund", [])} | scratched(rows)
    bets = pred.get("bets", [])
    stake = 100 * len(bets)
    hit_ret = ref_ret = hit_n = 0
    hits = []
    for b in bets:
        if b["type"] in HORSE_NO_TYPES and refund & set(norm(b["type"], b["combo"]).split("-")):
            ref_ret += 100
            hits.append(f'{b["type"]} {b["combo"]} 返還100円')
            continue
        y = pay.get(b["type"], {}).get(norm(b["type"], b["combo"]))
        if y:
            hit_ret += y
            hit_n += 1
            hits.append(f'{b["type"]} {b["combo"]} {y}円')
    ret = hit_ret + ref_ret
    fin = {r["number"]: r.get("finish") for r in rows if r.get("number") is not None}
    hon = pred.get("marks", {}).get("◎")
    pl = placings(rows)
    top3 = [n for _, n in pl]
    # 払戻はあるのに、買った券種の行が払戻表に無い（発売なし、または読み落とし）。金額は外れのまま数えるが、気づけるように残す（監査 M6）
    missing = sorted({b["type"] for b in bets if pay and b["type"] not in pay
                      and not (b["type"] in HORSE_NO_TYPES and refund & set(norm(b["type"], b["combo"]).split("-")))})
    out = {
        "race_id": pred["race_id"],
        "confidence": pred.get("confidence"),
        "honmei": hon,
        "honmei_finish": fin.get(hon),
        "top3": top3,
        "stake": stake,
        "return": ret,
        "hit_return": hit_ret,  # 当たり券の払戻
        "refund": ref_ret,  # 取消・除外による返還
        "hit_count": hit_n,  # 当たり券の数（返還は含めない）。「的中」はこれが1以上のレース
        "placings": pl,
        "roi": round(100 * ret / stake, 1) if stake else None,
        "hits": hits,
        "voided": not res.get("payouts") or all(k.startswith("_") for k in res.get("payouts", {})),
    }
    if missing:
        out["missing_types"] = missing
    return out


def run(date: str) -> dict:
    pdir = ROOT / "predictions" / date
    rdir = DATA_DIR / "results" / date
    races = []
    bad = []  # 読めない・形のおかしい予想ファイル。1件のためにその日の採点を全部止めない（監査 H4）
    for pf in sorted(pdir.glob("*.json")):
        try:
            pred = json.loads(pf.read_text(encoding="utf-8"))
            rf = rdir / f'{pred.get("results_key", pred["race_id"])}.json'
            if not rf.exists():
                races.append({"race_id": pred["race_id"], "status": "結果未取得"})
                continue
            races.append(score_race(pred, json.loads(rf.read_text(encoding="utf-8"))))
        except Exception as e:  # noqa: BLE001
            print(f"::warning::予想ファイルの異常（採点からとばす）: {pf.name}: {type(e).__name__}: {e}")
            races.append({"race_id": pf.stem, "status": f"予想ファイルの異常: {type(e).__name__}: {e}"})
            bad.append(pf.name)
    done = [r for r in races if "stake" in r and not r["voided"]]
    for r in done:
        if r.get("missing_types"):
            print(f"::warning::{r['race_id']}: 払戻表に {'・'.join(r['missing_types'])} の行が無い（その買い目は外れとして数えた。発売なしか読み落としかを確認）")
    stake = sum(r["stake"] for r in done)
    ret = sum(r["return"] for r in done)
    from datetime import datetime, timedelta, timezone
    summary = {
        "date": date,
        "updated": datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M"),
        "races_total": len(races),
        "races_scored": len(done),
        "stake": stake,
        "return": ret,
        "roi": round(100 * ret / stake, 1) if stake else None,
        "hit_races": sum(1 for r in done if r["hit_count"] > 0),
        "honmei_win": sum(1 for r in done if str(r["honmei_finish"]) == "1"),
        "honmei_top3": sum(1 for r in done if str(r["honmei_finish"]) in ("1", "2", "3")),
        "bad_predictions": bad,
        "races": races,
    }
    (rdir).mkdir(parents=True, exist_ok=True)
    (rdir / "score.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    ledger = ROOT / "results_ledger.csv"
    old = []
    if ledger.exists():
        with ledger.open(encoding="utf-8") as f:
            old = [r for r in csv.DictReader(f) if r["date"] != date]
    new = [{"date": date, "race_id": r["race_id"], "confidence": r["confidence"], "honmei": r["honmei"],
            "honmei_finish": r["honmei_finish"], "stake": r["stake"], "return": r["return"],
            "hits": " / ".join(r["hits"]), "hit_n": r["hit_count"], "refund": r["refund"]} for r in done]
    with ledger.open("w", encoding="utf-8", newline="") as f:
        # hit_n（当たり券の数）と refund（返還額）は後から足した列。古い行は空のまま（読む側は return から判断する）
        w = csv.DictWriter(f, fieldnames=["date", "race_id", "confidence", "honmei", "honmei_finish", "stake", "return", "hits", "hit_n", "refund"], restval="")
        w.writeheader()
        w.writerows(old + new)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    s = run(ap.parse_args().date)
    print({k: v for k, v in s.items() if k != "races"})
    if s["bad_predictions"]:  # ほかのレースの採点・保存は済んでいる
        print(f"::error::採点できない予想ファイルが{len(s['bad_predictions'])}件:", " ".join(s["bad_predictions"][:20]))
        raise SystemExit(EXIT_BAD_PREDICTION)
