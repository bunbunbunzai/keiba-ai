"""コマの列と章ごとの声を1本にする。python mix.py <コマの置き場> <声の置き場(out/)> <info.json> <出力.mp4>
声は章ごとに音量をそろえてから（-15 LUFS）、章の始まり＋LEAD秒に置く。"""
import json, re, subprocess, sys
from pathlib import Path
fr, vo, info, out = sys.argv[1:]
I, LEAD = json.load(open(info)), .5
VO = json.load(open(vo + "/voice.json"))
AT = I.get("at")  # 章の始まり（秒）。章の途中に間（tail）があってもずれない
cmd, f, t = ["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", fr + "/f%05d.jpg"], [], 0
for i, v in enumerate(VO):
    e = subprocess.run(["ffmpeg", "-i", f"{vo}/{i}.mp3", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    g = -15 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])
    cmd += ["-i", f"{vo}/{i}.mp3"]
    t = AT[i] if AT else t
    f.append(f"[{i+1}:a]aresample=48000,volume={g:.2f}dB,alimiter=limit=0.84:level=0:attack=3:release=60,afade=t=in:d=0.02,adelay={round((t+LEAD)*1000)}:all=1[a{i}]")
    t += LEAD + v["sec"] + .7
SE = I.get("se") or []  # 効果音（kit/se/*.mp3）
for j, (x, k) in enumerate(SE):
    cmd += ["-i", str(Path(__file__).parent/f"se/{k}.mp3")]
    f.append(f"[{len(VO)+1+j}:a]aresample=48000,volume={-8 if k == 'pin' else -12}dB,adelay={round(x*1000)}:all=1[s{j}]")
f.append("".join(f"[a{i}]" for i in range(len(VO))) + "".join(f"[s{j}]" for j in range(len(SE))) + f"amix=inputs={len(VO)+len(SE)}:normalize=0,apad=whole_dur={I['DUR']}[a]")
f.append("[0:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p[v]")
subprocess.run(cmd + ["-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-t", str(I["DUR"]), "-movflags", "+faststart", out], check=True)
