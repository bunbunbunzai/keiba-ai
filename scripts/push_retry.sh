#!/usr/bin/env bash
# 作業中のブランチを、最新の main に載せ直しながら保存（push）する。
# 使い方: bash scripts/push_retry.sh [-n 回数] [-s 待ち秒] [-X リベースの方針]
# 回数を使い切っても保存できなければ、エラーを表示して 1 で終わる（以前は成功扱いになっていた）。
set -u
tries=3; wait=5; strategy=""
while getopts "n:s:X:" o; do
  case "$o" in
    n) tries=$OPTARG ;;
    s) wait=$OPTARG ;;
    X) strategy=$OPTARG ;;
    *) echo "usage: $0 [-n tries] [-s sleep] [-X strategy]" >&2; exit 2 ;;
  esac
done
pull=(git pull --rebase -q)
[ -n "$strategy" ] && pull+=(-X "$strategy")
for i in $(seq 1 "$tries"); do
  if "${pull[@]}" && git push -q; then
    echo "保存した（${i}回目）"
    exit 0
  fi
  git rebase --abort 2>/dev/null || true
  [ "$i" -lt "$tries" ] && sleep "$wait"
done
echo "::error::${tries}回試しても保存（push）できなかった"
exit 1
