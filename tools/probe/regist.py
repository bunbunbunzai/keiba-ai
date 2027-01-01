import sys; sys.path.insert(0,"scraper")
from pathlib import Path
import yahoo_jra as Y
s=Y.session(); o=Path("tools/probe/out"); o.mkdir(parents=True,exist_ok=True)
ids=sorted(Y.meetings(s,"20270104")); print(ids)
for m in ids:
    for k in("regist","denma"):
        for p in (f"/race/{k}/{m}11",):
            h=Y.try_get(s,p); print(p,len(h or ""))
            if h: (o/(p.strip("/").replace("/","_")+".html")).write_text(h,encoding="utf-8")
