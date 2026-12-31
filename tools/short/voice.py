"""実況の音声（Gemini API）と、映像への置き方。

- 1文ずつ別々に音声にするので、無音を探して切る作業は要らない。置く時刻は台本（core.script）の at
- 枠に入らないときは 1.25倍まで早回しし、だめなら短い言い方で作り直し、それでもだめなら（欠かせない文でなければ）読まない
- GEMINI_API_KEY が要る。engine="dummy" は鍵なしで長さだけを確かめるための音（投稿には使えない：点検で止まる）
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import time
import wave
from pathlib import Path

import requests

import core

API = "https://generativelanguage.googleapis.com/v1beta"
BASE_STYLE = "日本の競馬中継の実況アナウンサー。張りのある声で、早口でテンポよく、はっきり発音する。"
STYLE = {"title": "落ち着いて、番組の始まりのように。", "honmei": "落ち着いて、解説するように。", "pace": "落ち着いて、解説するように。",
         "start": "勢いよく。", "home": "興奮して声を張る。", "lead": "興奮して声を張る。", "win": "いちばん興奮して叫ぶ。", "tail": "少し落ち着いて、まとめるように。"}


class VoiceError(RuntimeError):
    pass


def _post(path: str, body: dict, tries: int = 3) -> dict:
    """鍵はヘッダーで渡す（エラーの文やURLに出さない）。混み合い・一時的なエラーは少し待ってやり直す。"""
    for i in range(tries):
        r = requests.post(f"{API}/{path}", json=body, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=120)
        if r.ok:
            return r.json()
        if r.status_code not in (429, 500, 502, 503, 504) or i == tries - 1:
            raise VoiceError(f"Gemini API {r.status_code}: {r.text[:300]}")
        time.sleep(15 * (i + 1))
    raise VoiceError("Gemini API")


def find_voice(name: str) -> str:
    """声の名前から、APIに渡すIDを引く（標準の30種類に無い「Fola」のような声も、声の一覧から探せる）。無ければ止める。"""
    r = requests.get(f"{API}/voices", params={"search": name, "page_size": 50}, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=60)
    if not r.ok:
        raise VoiceError(f"声の一覧を読めない {r.status_code}: {r.text[:200]}")
    for v in r.json().get("voices") or []:
        if name.lower() in (str(v.get("id") or "").lower(), str(v.get("display_name") or "").lower()):
            return v["id"]
    raise VoiceError(f"声「{name}」がAPIの一覧に無い")


def speak(text: str, kind: str, out: Path, cfg: dict, voice: str, engine: str) -> None:
    if engine == "dummy":
        sec = core.est_sec(text)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=f=220:r=24000:d={sec:.2f}", str(out)], check=True)
        return
    j = _post(f"models/{cfg['tts_model']}:generateContent", {
        "contents": [{"role": "user", "parts": [{"text": core.yomi(text), "speech_metadata": {"style": BASE_STYLE + STYLE.get(kind, "")}}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}})
    try:
        d = j["candidates"][0]["content"]["parts"][0]["inlineData"]
    except (KeyError, IndexError) as e:
        raise VoiceError("音声が返ってこない") from e
    raw = base64.b64decode(d["data"])
    if raw[:4] == b"RIFF":
        out.write_bytes(raw)
    else:  # ヘッダーなしの16bit PCM
        rate = int((re.search(r"rate=(\d+)", d.get("mimeType") or "") or [0, 24000])[1])
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate), w.writeframes(raw)


def _trim(src: Path, dst: Path) -> float:
    """前後の無音を落として、長さ（秒）を返す。"""
    cut = "silenceremove=start_periods=1:start_threshold=-45dB"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"{cut},areverse,{cut},areverse,aresample=48000", "-ac", "1", str(dst)], check=True)
    with wave.open(str(dst)) as w:
        return w.getnframes() / w.getframerate()


def narrate(p: dict, trace: dict, work: Path, cfg: dict, engine: str = "gemini") -> dict:
    """全部の文を音声にして、置く時刻を決める。返すのは {pre, total, lines:[{kind, at, said, file, tempo, sec, must}]}（at は動画の時刻）。"""
    voice = "" if engine == "dummy" else find_voice(cfg["voice"])
    work.mkdir(parents=True, exist_ok=True)
    lines, t = [], 0.3

    def make(i: int, x: dict, k: int) -> float:
        speak(x["text"][k], x["kind"], work / f"{i}_{k}_raw.wav", cfg, voice, engine)
        x["file"], x["said"] = str(work / f"{i}_{k}.wav"), x["text"][k]
        return _trim(work / f"{i}_{k}_raw.wav", work / f"{i}_{k}.wav")

    head = core.intro(p)
    for i, x in enumerate(head):
        x["sec"], x["tempo"], x["at"] = make(i, x, 0), 1.0, t
        t += x["sec"] + 0.3
        lines.append(x)
    pre = round(t + 0.2, 2)
    body = core.script(p, trace)
    for i, x in enumerate(body, len(head)):
        room, k = x["until"] - x["at"] - 0.05, core.pick(x)
        while True:
            sec = make(i, x, k)
            if sec / core.MAX_TEMPO <= room or k == len(x["text"]) - 1:
                break
            k += 1
        x["tempo"] = max(1.0, min(core.MAX_TEMPO, sec / room))
        x["sec"] = sec / x["tempo"]
        if x["sec"] > room + 0.02:
            x.pop("file")
        x["at"] += pre
        lines.append(x)
    last = lines[-1]
    return {"pre": pre, "total": round(max(last["at"] + last["sec"] + 1.2, pre + trace["end"] + 1.5), 2), "lines": lines}


def mix(n: dict, film: Path, out: Path) -> None:
    """映像に音声を重ねて、音量をそろえる。"""
    use = [x for x in n["lines"] if x.get("file")]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(film)]
    for x in use:
        cmd += ["-i", x["file"]]
    f = [f"[{i}:a]afade=t=in:d=0.02,atempo={x['tempo']:.3f},adelay={int(x['at'] * 1000)}:all=1[a{i}]" for i, x in enumerate(use, 1)]
    f.append("".join(f"[a{i}]" for i in range(1, len(use) + 1)) + f"amix=inputs={len(use)}:normalize=0:dropout_transition=0,"
             f"apad=whole_dur={n['total']},loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[out]")
    subprocess.run([*cmd, "-filter_complex", ";".join(f), "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-t", str(n["total"]), "-movflags", "+faststart", str(out)], check=True)


def probe(video: Path) -> dict:
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(video)],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    out = {"sec": round(float(j["format"]["duration"]), 1), "size": [v["width"], v["height"]], "audio": any(s["codec_type"] == "audio" for s in j["streams"])}
    if out["audio"]:
        e = subprocess.run(["ffmpeg", "-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        m = re.search(r"mean_volume: (-?[\d.]+) dB", e)
        out["audio_mean_db"] = float(m.group(1)) if m else -99.0
    return out


def hear(video: Path, work: Path, cfg: dict) -> str:
    """できた動画の音声を文字に戻す（台本との照合用。台本は渡さない）。"""
    a = work / "heard.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "24000", "-b:a", "64k", str(a)], check=True)
    j = _post(f"models/{cfg['stt_model']}:generateContent", {"contents": [{"role": "user", "parts": [
        {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(a.read_bytes()).decode()}},
        {"text": "この日本語の競馬の実況を、聞こえたとおりに書き起こしてください。馬の名前はカタカナで書き、書き起こした文だけを返してください。"}]}]})
    return "".join(x.get("text") or "" for x in j["candidates"][0]["content"]["parts"])
