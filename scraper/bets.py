"""買い目をオッズから組む（PREDICT.md「買い目の型」をプログラムにしたもの）。

印と自信度はAIの評価点とオッズから決め（blend.py）、買い目はこのスクリプトが決める。

2026-12-26から（MIX_FROM、rule="mix"）：自信度A・Bは3連複フォーメーション ◎→〇▲→〇▲△（☆は入れない。5点前後）、
自信度Cはワイド◎-〇の1点。AIと人気の見立てが割れたレースは、どの自信度でも買わない（12/12からの決まりのまま）。
- 取消の馬は外して組む。3連複の組み合わせが作れないとき（〇▲△のうち出走が1頭以下など）はワイドにする。
- トリガミになる組み合わせも外さない（オッズで点数を変えない）。
- 根拠（12/24）：人気どころを当てるより、難しい券種を推奨どおり買って当たるほうが読者に喜ばれる、という運営者の判断。
  11/11〜12/24 に当てはめると、この決まりは回収率 84.4%［95%区間73〜97］、大当たり3件除外 77.7%で、
  ワイドだけ（79.0%［73〜86］・除外 77.5%）と差は偶然の範囲。購入額は1レース平均3.3倍になる。
  10/26〜12/24 の1,994レース（印は補正勝率で付け直し）では 77.1%・除外 71.6%、ワイドだけは 76.7%・除外 75.5%。

2026-12-12〜12-25（WIDE_FROM、rule="wide"）：買い目はワイド◎-〇の1点。AIと人気の見立てが割れたレースは買わない（印だけ）。
- 「割れた」：オッズ込みの補正勝率で、AIが付けた◎（blend.ai_marks）が◎から外れたとき。AIの◎が取消・除外なら数えない。
  オッズがそろう前（前日夜など）は判断しない。
- 相手は〇。〇が無い・取消なら▲。どちらも無ければ買わない。◎の人気で買わない決まりは無い。
- 根拠（設計 docs/superpowers/specs/2026-12-11-wide-kaime-design.md）：11/11〜12/10 の 1,421 レースに当てはめると、
  回収率 81.0%（◎の単複 85.5%）。複勝は当たりの 86% が 150 円未満で「当たって当たり前」に見えるため、運営者が複勝だけの買い目をやめた。
  割れたレース（27%）はワイド◎-〇が 66.3% と弱く、外すと前半・後半とも約4ポイント上がった。
- 切り替えの日より前のレースは、発走前の見直しでも前の決まり（下の◎の単複1点、rule="tanpuku"）で組む。

2026-11-11〜12-11：買い目は◎の単複1点だけ。
- ◎が1〜2番人気または単勝3.9倍以下 → 複勝、3〜5番人気（4.0〜9.9倍）→ 単勝、6番人気以下 → 買わない。
  オッズが無ければ複勝。
- 3連複はやめた。11/1〜11/10の全レースで、3連複フォーメーションの回収率は自信度Aでも約73%で、
  ◎の単複（約83%）を下回った。3連複を足すほど全体の回収率が下がっていた。

11/8〜11/10の型（自信度Aだけ3連複フォーメーション。トリガミの組み合わせを外し、複勝なし）は、
戦略別回収率で比べ続けるため build(..., with_trio=True) で再現できるようにしてある。
- 3連複のオッズは、発表オッズ（data/odds/<日付>/<race_id>.json）があればそれを、無ければ単勝オッズからの推定を使う。
  推定はハーヴィル法（各馬の勝つ確率を単勝オッズから求め、3頭が3着以内に入る確率を順番の全パターンで足す）で、
  過去503レースの実際の3連複配当で較正した（実際の配当は素の推定の約0.59倍。順位の相関0.71）。
  発表オッズを使うときは、締め切りまでの下落を見込んで8割の値で判定する。

  python bets.py --date 20261111                # 結果を表示するだけ
  python bets.py --date 20261111 --write        # 予想ファイルの bets を書き換える（発走20分前を過ぎたレースは触らない）
  python bets.py --date 20261111 --race jra_20261111_東京_11 --write
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from itertools import permutations

from common import DATA_DIR

ROOT = DATA_DIR.parent
JST = timezone(timedelta(hours=9))
PAYOUT = 0.75   # 3連複の払戻率の目安
LAM = 0.9       # 2着・3着の確率をならす係数（人気馬が2・3着に来る確率の過大評価を抑える）
CAL = 0.59      # 較正係数（実際の配当／素の推定の中央値。2026-11-08に過去503レースで推定）
MIN_TRIO = 2    # 3連複は2点以上残ったときだけ買う
PUB_SAFETY = 0.8  # 発表オッズは締め切りまでに人気の組み合わせほど下がるので、判定は8割で行う（予想時→確定で◎の単勝は中央値0.72倍）
LOCK_MIN = 20   # 発走20分前を過ぎたら買い目を変えない
WIDE_FROM = "20261212"  # この日のレースから、買い目はワイド◎-〇の1点（それより前は◎の単複1点）
MIX_FROM = "20261226"   # この日のレースから、自信度A・Bは3連複 ◎→〇▲→〇▲△、Cはワイド◎-〇の1点
RULE_SHORT = "自信度A・Bは3連複◎→〇▲→〇▲△、Cはワイド◎-〇の1点（AIと人気の見立てが割れたレースは買わない）"
SPLIT_NOTE = "AIと人気の見立てが割れたため、買い目なし（印だけ）"
NOTE_SPLIT = "オッズの変化でAIと人気の見立てが割れたため、買い目を外した"
NOTE_AGREE = "オッズの変化でAIと人気の見立てがそろったため、{kind}を入れた"
NOTE_CONF = "オッズの変化で自信度が変わったため、買い目を{old}から{new}に替えた"
NOTE_SWITCH = "買い目の決まりを{md}から変えたため、"


def rule_for(date: str) -> str:
    """その日付のレースの買い目の決まり：'mix'（MIX_FROM 以降）・'wide'（WIDE_FROM〜）・'tanpuku'（◎の単複1点）。"""
    return "mix" if str(date) >= MIX_FROM else "wide" if str(date) >= WIDE_FROM else "tanpuku"


def _int_list(v) -> list[int]:
    out = []
    for x in v if isinstance(v, list) else [v] if v is not None else []:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            pass
    return out


def win_odds(race: dict) -> dict[int, float]:
    """出走馬の単勝オッズ（取消などでオッズが無い馬は入れない）。"""
    od = {}
    for h in race.get("horses") or []:
        try:
            n, o = int(h.get("number")), float(h.get("odds") or 0)
        except (TypeError, ValueError):
            continue
        if o > 0:
            od[n] = o
    return od


def odds_ready(race: dict, od: dict[int, float]) -> bool:
    """単勝オッズがほぼ全頭そろっているか（取消1頭までは許す）。"""
    n = len([h for h in race.get("horses") or [] if h.get("number") is not None])
    return n >= 3 and len(od) >= max(3, n - 1)


def popularity(od: dict[int, float], num: int) -> int | None:
    if num not in od:
        return None
    return sorted(od.values()).index(od[num]) + 1


def _market(od: dict[int, float]) -> dict[int, float]:
    inv = {k: 1 / v for k, v in od.items()}
    s = sum(inv.values())
    return {k: v / s for k, v in inv.items()}


def trio_prob(p: dict[int, float], combo: tuple[int, int, int]) -> float:
    q = {k: v ** LAM for k, v in p.items()}
    s = sum(q.values())
    q = {k: v / s for k, v in q.items()}
    tot = 0.0
    for a, b, c in permutations(combo):
        if q[a] + q[b] >= 1:
            continue
        tot += p[a] * q[b] / (1 - q[a]) * q[c] / (1 - q[a] - q[b])
    return tot


def est_trio(od: dict[int, float], combo: tuple[int, int, int]) -> float | None:
    if any(c not in od for c in combo):
        return None
    pr = trio_prob(_market(od), combo)
    return round(PAYOUT / pr * CAL, 1) if pr > 0 else None


def load_trio(date: str, race_id: str) -> dict | None:
    f = DATA_DIR / "odds" / date / f"{race_id}.json"
    if not f.exists():
        return None
    try:
        j = json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    return j if j.get("3連複") else None


def tanpuku(hon: int, od: dict[int, float]) -> list[dict]:
    o, pop = od.get(hon), popularity(od, hon)
    if not od or o is None:
        return [{"type": "複勝", "combo": str(hon)}]
    if (pop and pop <= 2) or o < 4.0:
        return [{"type": "複勝", "combo": str(hon)}]
    if (pop and pop <= 5) or o < 10.0:
        return [{"type": "単勝", "combo": str(hon), "odds": o}]
    return []


def formation(pred: dict, scratched: set[int], hoshi: bool = True) -> list[tuple[int, int, int]]:
    """3連複フォーメーション ◎→〇▲→印。hoshi=False なら3頭目に☆を入れない（12/26からの型）。"""
    m = pred.get("marks") or {}
    hon = _int_list(m.get("◎"))
    if not hon:
        return []
    hon = hon[0]
    second = [x for x in _int_list(m.get("〇")) + _int_list(m.get("▲")) if x != hon and x not in scratched]
    third = second + [x for x in _int_list(m.get("△")) + (_int_list(m.get("☆")) if hoshi else []) if x != hon and x not in scratched]
    return sorted({tuple(sorted((hon, a, b))) for a in second for b in third if a != b})


def is_split(pred: dict, race: dict) -> bool:
    """AIと人気の見立てが割れたか：オッズ込みの計算で、出走しているAIの◎が◎から外れた。オッズがそろう前は割れたとしない。"""
    b = pred.get("blend") or {}
    if b.get("kind") != "オッズ込み":
        return False
    od = win_odds(race)
    if not odds_ready(race, od):
        return False
    ai = _int_list((b.get("ai_marks") or {}).get("◎"))
    hon = _int_list((pred.get("marks") or {}).get("◎"))
    return bool(ai and hon) and ai[0] != hon[0] and ai[0] in od


def _live_nums(race: dict) -> set[int]:
    """出馬表で馬番のある馬（取消・除外で馬番が消えた馬は入らない）。"""
    return {int(h["number"]) for h in race.get("horses") or [] if h.get("number") is not None}


def wide_partner(pred: dict, race: dict) -> int | None:
    """ワイドの相手：〇。〇が無い・取消（オッズがそろっているのにオッズが無い）なら▲。どちらも無ければ None。"""
    m = pred.get("marks") or {}
    hon = _int_list(m.get("◎"))
    if not hon:
        return None
    od = win_odds(race)
    ready = odds_ready(race, od)
    live = _live_nums(race)
    for k in ("〇", "▲"):
        for x in _int_list(m.get(k)):
            if x != hon[0] and (not ready or x in od) and (not live or x in live):
                return x
    return None


def build(pred: dict, race: dict, trio: dict | None = None, with_trio: bool = False,
          rule: str = "wide") -> tuple[list[dict], str]:
    """(買い目, 読者向けの一言) を返す。rule：'mix'（12/26から）・'wide'（12/12〜12/25）・'tanpuku'（11/11〜12/11の◎の単複1点）。
    with_trio=True は11/8〜11/10の型（比較用。rule は見ない）。"""
    if pred.get("confidence") == "見送り":
        return [], ""
    hon = _int_list((pred.get("marks") or {}).get("◎"))
    if not hon:
        return [], ""
    hon = hon[0]
    if rule in ("wide", "mix") and not with_trio:
        if is_split(pred, race):
            return [], SPLIT_NOTE
        if rule == "mix" and pred.get("confidence") in ("A", "B"):
            od = win_odds(race)
            gone = ({int(h["number"]) for h in race.get("horses") or [] if h.get("number") is not None} - set(od)) if odds_ready(race, od) else set()
            live = _live_nums(race)
            if live:  # 出馬表で馬番が消えた馬（取消・除外）は、オッズが出る前でも外す
                gone |= {int(h["number"]) for h in pred.get("horses") or [] if h.get("number") is not None} - live
            combos = formation(pred, gone, hoshi=False)
            if combos:
                return [{"type": "3連複", "combo": "-".join(map(str, c))} for c in combos], ""
        x = wide_partner(pred, race)
        return ([{"type": "ワイド", "combo": f"{min(hon, x)}-{max(hon, x)}"}], "") if x is not None else ([], "")
    od = win_odds(race)
    ready = odds_ready(race, od)
    tp = tanpuku(hon, od if ready else {})
    if not with_trio:
        if not tp:
            return [], "◎が6番人気以下（単勝10倍以上）のため、買い目なし（印だけ）"
        return tp, ""
    if pred.get("confidence") != "A":
        return tp, ""
    real = (trio or {}).get("3連複") or {}
    if not ready and not real:
        return tp, "3連複はオッズが出てから組む（オッズが出る前は◎の単複だけ）"
    scratched = ({int(h["number"]) for h in race.get("horses") or [] if h.get("number") is not None} - set(od)) if ready else set()
    cands = formation(pred, scratched)
    if not cands:
        return tp, ""
    odds_of = {}
    for c in cands:
        k = "-".join(map(str, c))
        if real.get(k):
            odds_of[c] = (float(real[k]), "発表")
        elif ready:
            e = est_trio(od, c)
            if e:
                odds_of[c] = (e, "推定")
    base = [b for b in tp if b["type"] == "単勝"]  # 3連複を買うときは複勝を買わない
    keep = [c for c in cands if c in odds_of]
    judge = {c: v * (PUB_SAFETY if kind == "発表" else 1.0) for c, (v, kind) in odds_of.items()}
    while keep:
        stake = 100 * (len(base) + len(keep))
        nxt = [c for c in keep if judge[c] * 100 >= stake]
        if len(nxt) == len(keep):
            break
        keep = nxt
    dropped = len(cands) - len(keep)
    if len(keep) < MIN_TRIO:
        return tp, "3連複は、当たっても購入額を下回る組み合わせばかりだったため買わない"
    kinds = {odds_of[c][1] for c in keep}
    src = "発表オッズ" if kinds == {"発表"} else "単勝オッズからの推定" if kinds == {"推定"} else "発表オッズと推定"
    bets = base + [{"type": "3連複", "combo": "-".join(map(str, c)), "odds": odds_of[c][0], "odds_src": odds_of[c][1]}
                   for c in sorted(keep, key=lambda c: odds_of[c][0])]
    note = f"3連複は{src}で、当たれば購入額（{100 * len(bets):,}円）以上になる組み合わせだけ"
    if dropped:
        note += f"（当たっても購入額を下回る{dropped}点を外した）"
    if trio and trio.get("fetched_at"):
        note += f"。オッズは{trio['fetched_at']}時点"
    return bets, note


def _post_dt(date: str, race: dict) -> datetime | None:
    t = str(race.get("post_time") or "")
    try:
        h, m = map(int, t.split(":")[:2])
        return datetime.strptime(date, "%Y%m%d").replace(hour=h, minute=m, tzinfo=JST)
    except ValueError:
        return None


def frozen(date: str, rid: str, race: dict, pred: dict, now: datetime, done_key: str) -> bool:
    """この予想をもう書き換えないか。発走20分前を過ぎた・結果が出た、のどちらかなら書き換えない。
    発走時刻が読めないときは、すでに一度書いた予想（done_key がある）を固定する（点検 P15。以前は時刻が読めないと
    締切がかからず、締切後でも◎・自信度・買い目を書き換え得た）。初めて書くときだけは通す。"""
    rf = DATA_DIR / "results" / date / f"{rid}.json"
    if rf.exists():
        try:
            pay = json.loads(rf.read_text(encoding="utf-8")).get("payouts") or {}
        except Exception:  # noqa: BLE001
            pay = {}
        if any(not k.startswith("_") for k in pay):
            return True
    post = _post_dt(date, race)
    if post is None:
        return done_key in pred
    return now > post - timedelta(minutes=LOCK_MIN)


def _kind(bs: list[dict]) -> str:
    return str(bs[0].get("type")) if bs else ""


def update_text(old: list[dict], old_note: str, bets: list[dict], note: str, rule: str = "wide", old_rule: str = "") -> str:
    """ワイド・3連複の決まりで買い目が変わったときの、レースページの更新履歴の1行（空なら書かない）。
    ◎が替わったときは blend.py が書く更新履歴に任せる。"""
    ok = {"ワイド", "3連複"} if rule == "mix" else {"ワイド"}
    start = MIX_FROM if rule == "mix" else WIDE_FROM
    sw = NOTE_SWITCH.format(md=f"{int(start[4:6])}月{int(start[6:8])}日")
    if {b.get("type") for b in old} - ok:
        return sw + (f"{_kind(bets)}に組み直した" if bets else "買い目を外した（AIと人気の見立てが割れたため）")
    if old and bets and _kind(old) != _kind(bets):
        if old_rule != rule:  # 前の決まりで出してあった予想
            return sw + f"{_kind(bets)}に組み直した"
        return NOTE_CONF.format(old=_kind(old), new=_kind(bets))
    if old and not bets and note == SPLIT_NOTE:
        return NOTE_SPLIT
    if not old and bets and old_note == SPLIT_NOTE:
        return NOTE_AGREE.format(kind=_kind(bets))
    return ""


def _same(a: list[dict], b: list[dict]) -> bool:
    key = lambda x: [(y.get("type"), str(y.get("combo"))) for y in x]  # noqa: E731
    return sorted(key(a)) == sorted(key(b))


def apply(date: str, race_ids: list[str] | None = None, write: bool = False, force: bool = False,
          reason: str = "") -> list[str]:
    """予想ファイルの買い目を作り直す。変えたレースの race_id を返す。"""
    changed = []
    now = datetime.now(JST)
    for f in sorted((ROOT / "predictions" / date).glob("*.json")):
        try:
            pred = json.loads(f.read_text(encoding="utf-8"))
            rid = pred.get("race_id")
            if race_ids and rid not in race_ids:
                continue
            rf = DATA_DIR / "races" / date / f"{rid}.json"
            if not rf.exists():
                continue
            race = json.loads(rf.read_text(encoding="utf-8"))
            locked = frozen(date, rid, race, pred, now, "bet_note")
            rule = rule_for(date)
            bets, note = build(pred, race, load_trio(date, rid), rule=rule)
            old = pred.get("bets") or []
            same = _same(old, bets)
            line = (f"{rid} 自信度{pred.get('confidence')} "
                    + " / ".join(f"{b['type']}{b['combo']}" + (f"({b['odds']}倍)" if b.get("odds") else "") for b in bets)
                    + (f" ／{note}" if note else "") + ("" if same else "  ← 変更" + ("（発走20分前を過ぎた・結果が出た・発走時刻が読めないので変えない）" if locked and not force else "")))
            print(line)
            if not write or (locked and not force):
                continue
            old_rule = pred.get("bet_rule", "")
            if same and pred.get("bet_note", "") == note and (rule != "mix" or old_rule == rule) and all(b.get("odds") == o.get("odds") for b, o in zip(sorted(bets, key=str), sorted(old, key=str))):
                continue
            old_note = pred.get("bet_note", "")
            pred["bets"], pred["bet_note"] = bets, note
            if rule == "mix":  # どの決まりで組んだか。決まりの変更と、オッズによる自信度の変化を見分けるため
                pred["bet_rule"] = rule
            text = ""
            if not same and rule in ("wide", "mix"):
                text = reason or update_text(old, old_note, bets, note, rule, old_rule)
            elif not same and old:
                horses_old = {c for b in old for c in str(b.get("combo")).split("-")}
                hon_changed = bool(bets) and str(bets[0]["combo"]) not in horses_old
                text = reason or ("" if hon_changed else  # ◎が替わったときは blend.py が書いた更新履歴で足りる
                                  "オッズの変化で◎の人気が変わったため、単勝と複勝を切り替えた" if bets
                                  else "◎が6番人気以下になったため、買い目を外した")
            if text:
                pred.setdefault("updates", []).append({"at": now.strftime("%m/%d %H:%M"), "text": text})
            f.write_text(json.dumps(pred, ensure_ascii=False, indent=2), encoding="utf-8")
            if not same:
                changed.append(rid)
        except Exception as e:  # noqa: BLE001
            # 読めない・形のおかしい予想ファイル1件のために、ほかのレースの買い目を止めない（監査 H4。採点の score.py が失敗として知らせる）
            print(f"::warning::予想ファイルの異常（買い目の組み直しからとばす）: {f.name}: {type(e).__name__}: {e}")
    return changed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--race", action="append", default=[])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--force", action="store_true", help="発走20分前を過ぎたレースも書き換える（検証用）")
    ap.add_argument("--reason", default="", help="買い目を変えたときに更新履歴へ書く理由")
    a = ap.parse_args()
    ch = apply(a.date, a.race or None, a.write, a.force, a.reason)
    print(f"bets: {len(ch)} races changed" + (" (written)" if a.write else " (dry run)"))


if __name__ == "__main__":
    main()
