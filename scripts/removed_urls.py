"""消したページの一覧（data/removed_urls.json）を作る。1回だけ使う道具（2026-12-11）。

12/4 に馬のページ（約1万1千）と騎手のページを消したが、Google はほとんど読み直しに来ていない
（Search Console の登録済みの見本 1,000 件のうち、馬のページの 9 割が消したページだった）。
その URL を /sitemap-removed.xml に載せて、Google に 404 を見てもらうための元の一覧。

使い方（それぞれの版を組み立てた _site を渡す）：
  python scripts/removed_urls.py <消す前の _site> <今の _site> 2026-12-04
例：12/3 の版（52b5766b2）を KEIBA_NOW=2026-12-03T23:30:00 で組み立てた _site と、今の版の _site を比べる。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "removed_urls.json"
FOLDERS = ("horse", "jockey")  # 12/4 に消した種類


def pages(site: Path) -> set[str]:
    """フォルダ直下の個別ページ（/horse/<id>/ など）のパス。一覧のページ（/horse/）は入れない。"""
    return {f"/{d}/{f.parent.name}/" for d in FOLDERS for f in (site / d).glob("*/index.html")}


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 1
    old, cur, day = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    gone = sorted(pages(old) - pages(cur))
    d = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    d["about"] = ("消したページの URL（消した日 → パスの一覧）。site/build.py が /sitemap-removed.xml を書き、"
                  "Search Console から送って Google に早く 404 を見てもらう。今のサイトにまたできたページは build.py が外す。"
                  "作り方は scripts/removed_urls.py。")
    d.setdefault("removed", {})[day] = gone
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    by = {f: sum(1 for p in gone if p.startswith(f"/{f}/")) for f in FOLDERS}
    print(f"{day}: {len(gone)}ページ {by}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
