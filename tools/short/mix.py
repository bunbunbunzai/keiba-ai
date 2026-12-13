import subprocess
# (start, end, tempo, at) : 音声の切り出し → 動画の時刻に置く
segs=[(0.00,2.90,1.0,0.10),(4.19,7.00,1.0,3.00),(7.43,12.47,1.0,5.80),(13.43,18.24,1.30,11.60),
      (19.26,20.22,1.35,15.30),(20.64,23.49,1.35,16.05),(24.23,26.50,1.15,18.20),(26.56,29.45,1.0,20.70),
      (30.64,34.05,1.0,23.70),(34.76,36.94,1.0,27.25),(38.01,40.23,1.0,29.60)]
f=[];labs=[]
for i,(s,e,t,at) in enumerate(segs):
    f.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,atempo={t},adelay={int(at*1000)}:all=1[a{i}]"); labs.append(f"[a{i}]")
f.append("".join(labs)+f"amix=inputs={len(segs)}:normalize=0:dropout_transition=0,aresample=48000,apad=whole_dur=32.1,loudnorm=I=-15:TP=-1.5:LRA=11[out]")
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','in/call.wav','-filter_complex',";".join(f),'-map','[out]','-t','32.1','-c:a','pcm_s16le','narr.wav'],check=True)
for i,(s,e,t,at) in enumerate(segs): print(i, at, round(at+(e-s)/t,2))
