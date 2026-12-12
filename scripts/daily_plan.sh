#!/usr/bin/env bash
# daily のフェーズと対象日を決める。使い方: bash scripts/daily_plan.sh <phase> <date> <schedule>
# - phase が空なら schedule（cron の文字列）から決める。手入力の phase は5種類以外なら失敗にする（点検 P11）
# - date が空なら日本時間で決める。夜（night）が0時を過ぎてから始まったときは前日、
#   夕方（eve）が0時を過ぎてから始まったときは当日（＝前日夕方から見た「明日」）にする（点検 P4）
# - NOW_EPOCH（UNIX時刻）があれば、その時刻を今として扱う（テスト用）
set -eu
PHASE="${1:-}"; D="${2:-}"; SCHED="${3:-}"
now() { if [ -n "${NOW_EPOCH:-}" ]; then TZ=Asia/Tokyo date -d "@$NOW_EPOCH" "$@"; else TZ=Asia/Tokyo date "$@"; fi; }
nowu() { if [ -n "${NOW_EPOCH:-}" ]; then date -u -d "@$NOW_EPOCH" "$@"; else date -u "$@"; fi; }
if [ -z "$PHASE" ]; then
  case "$SCHED" in
    "7 8 * * *"|"41 9 * * *") PHASE=eve ;;
    "51 22 * * *") PHASE=morn ;;
    "13 1 * * *"|"47 1 * * *") PHASE=noon ;;
    "7 7 * * *") PHASE=mid ;;
    *) PHASE=night ;;
  esac
fi
case "$PHASE" in
  eve|morn|noon|mid|night) ;;
  *) echo "::error::phase は eve / morn / noon / mid / night のどれか（指定: $PHASE）" >&2; exit 1 ;;
esac
if [ -z "$D" ]; then
  H=$(now +%-H); TODAY=$(now +%Y%m%d)
  case "$PHASE" in
    eve)   if [ "$H" -lt 6 ]; then D=$TODAY; else D=$(TZ=Asia/Tokyo date -d "$TODAY +1 day" +%Y%m%d); fi ;;
    night) if [ "$H" -lt 6 ]; then D=$(TZ=Asia/Tokyo date -d "$TODAY -1 day" +%Y%m%d); else D=$TODAY; fi ;;
    *)     D=$TODAY ;;
  esac
fi
if ! [[ "$D" =~ ^[0-9]{8}$ ]] || [ "$(date -d "$D" +%Y%m%d 2>/dev/null)" != "$D" ]; then
  echo "::error::日付は YYYYMMDD の実在する日（指定: $D）" >&2; exit 1
fi
# 予備の回（schedule）が指定の時刻から5時間（夕方・夜の回は翌朝6時ごろ）より遅れて始まったら stale=1 を出す（daily.yml は何もせずに終わる）。
# GitHub の時刻指定が13〜17時間遅れ、朝の予備が夜に、昼の予備が翌日の未明に「その日の回」として動いていた（2026-12-12）
if [ -z "${1:-}" ] && [[ "$SCHED" =~ ^([0-9]+)\ ([0-9]+)\  ]]; then
  NOWM=$(( 10#$(nowu +%H) * 60 + 10#$(nowu +%M) ))
  LATE=$(( (NOWM - (BASH_REMATCH[2] * 60 + BASH_REMATCH[1]) + 1440) % 1440 ))
  # 夕方・夜の回は、0時を過ぎても朝6時までは本来の開催日として動かせる（上の対象日の決め方）ので、そこまでは待つ
  case "$PHASE" in eve) LIMIT=660 ;; night) LIMIT=450 ;; *) LIMIT=300 ;; esac
  if [ "$LATE" -gt "$LIMIT" ]; then echo "stale=1"; fi
fi
echo "phase=$PHASE"
echo "date=$D"
