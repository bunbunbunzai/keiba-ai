"""開催日ごとに、daily の全フェーズ・全取得元の完了印（data/runs/<日付>/<phase>-<source>.done）がそろっているかを調べる。

実行そのものが始まらなかったフェーズは失敗の通知（alert.yml の workflow_run）に出ないので、翌日の未明にこれで見張る（点検 P5）。
使い方: python scripts/check_runs.py --date 20261129   … 欠けがあれば一覧を出して 1 で終わる
"""
import argparse
import sys
from pathlib import Path

PHASES = ("eve", "morn", "noon", "mid", "night")
SOURCES = ("jra", "rakuten")


def missing(root: Path, date: str) -> list[str]:
    d = root / "data" / "runs" / date
    return [f"{p}-{s}" for p in PHASES for s in SOURCES if not (d / f"{p}-{s}.done").exists()]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    a = ap.parse_args()
    m = missing(Path(a.root), a.date)
    if m:
        print(f"{a.date} の完了印が無いフェーズ: {' '.join(m)}")
        sys.exit(1)
    print(f"{a.date}: 全フェーズ完了")
