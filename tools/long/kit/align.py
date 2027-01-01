"""声（whisperの単語の時刻）と台本を突き合わせ、字幕ごとの始まりと終わりを出す。
python align.py v/02 > v/02/out/voice.json   … [{sec, at:[字幕の始まり], end:[字幕の声の終わり]}]"""
import difflib, json, re, subprocess, sys, unicodedata
from pathlib import Path
D = Path(sys.argv[1])  # 動画の置き場（v/02 など）
n = lambda s: re.sub(r"[^\w%]", "", unicodedata.normalize("NFKC", s))
res = []
for i, ch in enumerate(json.loads((D/"script.json").read_text())):
    f, W = D/f"out/{i}.mp3", json.loads((D/f"out/{i}.json").read_text())["words"]
    e = subprocess.run(["ffmpeg","-i",str(f),"-af","silencedetect=n=-38dB:d=0.15","-f","null","-"],capture_output=True,text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e).groups(); sec = int(m)*60+float(s)
    S = list(zip(map(float, re.findall(r"silence_start: ([\d.]+)", e)), map(float, re.findall(r"silence_end: ([\d.]+)", e))))
    hear, T = "", []
    for a, b, w in W:
        w = n(w)
        for k in range(len(w)): T.append(a+(b-a)*k/len(w))
        hear += w
    T.append(W[-1][1])
    say = [n(x) for x in [y.split("|")[0] for y in ch["lines"]]]; full = "".join(say)
    X = [None]*(len(full)+1)
    for a, b, c in difflib.SequenceMatcher(None, full, hear, autojunk=False).get_matching_blocks():
        for k in range(c): X[a+k] = T[b+k]
    X[-1] = T[-1]; X[0] = 0
    known = [k for k, v in enumerate(X) if v is not None]
    for p, q in zip(known, known[1:]):
        for k in range(p+1, q): X[k] = X[p]+(X[q]-X[p])*(k-p)/(q-p)
    at, end, pos = [0.0], [], 0
    for x in say[:-1]:
        pos += len(x); t = X[pos]
        c = [g for g in S if abs((g[0]+g[1])/2-t) < .9 and g[0] > at[-1]+.3]
        g = min(c, key=lambda g: abs((g[0]+g[1])/2-t)-.8*(g[1]-g[0])) if c else None
        if not g: print("間が無い", i, x, t, file=sys.stderr); g = (t, t)
        end.append(round(g[0], 2)); at.append(round(g[1], 2))
    end.append(round(S[-1][0] if sec-S[-1][1] < .1 else sec, 2)); at[0] = round(S[0][1], 2) if S[0][0] < .05 else 0
    res.append({"sec": round(sec, 2), "at": at, "end": end})
print(json.dumps(res))
