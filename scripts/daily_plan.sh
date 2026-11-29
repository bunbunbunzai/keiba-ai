#!/usr/bin/env bash
# daily のフェーズと対象日を決める。使い方: bash scripts/daily_plan.sh <phase> <date> <schedule>
# - phase が空なら schedule（cron の文字列）から決める。手入力の phase は5種類以外なら失敗にする（点検 P11）
# - date が空なら日本時間で決める。夜（night）が0時を過ぎてから始まったときは前日、
#   夕方（eve）が0時を過ぎてから始まったときは当日（＝前日夕方から見た「明日」）にする（点検 P4）
# - NOW_EPOCH（UNIX時刻）があれば、その時刻を今として扱う（テスト用）
set -eu
PHASE="${1:-}"; D="${2:-}"; SCHED="${3:-}"
now() { if [ -n "${NOW_EPOCH:-}" ]; then TZ=Asia/Tokyo date -d "@$NOW_EPOCH" "$@"; else TZ=Asia/Tokyo date "$@"; fi; }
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
echo "phase=$PHASE"
echo "date=$D"
