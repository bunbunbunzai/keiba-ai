#!/usr/bin/env bash
# daily（1日5回のデータ取得）の後ろに続けて起動するワークフローを、1行に1つ出す。
# 使い方: bash scripts/daily_chain.sh <phase>   出力: <ワークフローのファイル>[ 入力名=値 ...]
#
# GitHubの時刻指定（schedule）は半日ほど遅れる（2026-12-03に確認：重賞の更新 2:23→23:30、登録馬 12:17→翌6:26、枠順 木16:40→金2:53）。
# daily は Claude の定期タスクが時刻どおりに起動しているので、その後ろに続けて起動する。各ワークフローの schedule は予備として残す。
# - 枠順 waku.yml：昼・午後・夕方・夜。3日以内に重賞が無い日はJRAに取りに行かずに終わるので、曜日では分けない
#   （JRAの発表は木曜14時すぎ・16時すぎ、金曜9時すぎ・10時すぎ、有馬記念は木曜の夜の公開抽選。祝日や年末年始は日がずれる）
# - 登録馬・事前評価・WIN5 entries.yml：午後（JRAのプレレーティングは月曜11時ごろ）
# - 重賞の更新 graded.yml：夜（その日の結果がJRAの重賞一覧に載ったあと）
# - 重賞ショートの動画 short.yml：夜（枠順と前日夜の予想が出たあと）。tools/short/config.json の enabled が false なら何もせずに終わる
set -eu
case "${1:-}" in
  morn)  ;;
  noon)  echo "waku.yml" ;;
  mid)   echo "waku.yml"; echo "entries.yml" ;;
  eve)   echo "waku.yml" ;;
  night) echo "waku.yml"; echo "graded.yml mode=all"; echo "short.yml mode=auto" ;;
  *) echo "::error::phase は eve / morn / noon / mid / night のどれか（指定: ${1:-}）" >&2; exit 1 ;;
esac
