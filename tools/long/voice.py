"""長尺動画の読み上げ（Gemini API）。GitHub Actions（long-voice.yml）の中で動かす。

script.json の章ごとに1回で読ませ（APIの1日の回数を使いすぎないため）、Whisper で文字と時刻に戻す。
聞こえた文が台本と離れていたら、もう一度だけ作り直して、近いほうを残す。
出力（OUT/）：<章>.mp3、<章>.json（単語ごとの時刻と、台本との近さ）
使い方：python tools/long/voice.py 0 1 2 …（章の番号。無ければ全部）
"""
import base64
import difflib
import json
import re
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "short"))
import voice  # noqa: E402  ショートと同じ部品（鍵の渡し方・声の探し方）

CFG = json.loads((HERE.parent / "short" / "config.json").read_text("utf-8"))
OUT = HERE / "out"
STYLE = "落ち着いた語り口の、解説動画のナレーター。聞き取りやすくはっきり、少しテンポよく話す。視聴者に語りかけるように、数字は丁寧に読む。叫ばない。"


def norm(s: str) -> str:
    return re.sub(r"[^\w%]", "", unicodedata.normalize("NFKC", s))


def speak(vid: str, say: list[str], dst: Path) -> None:
    text = "".join(x if x.endswith("、") else x + "\n" for x in say)
    j = voice._post(f"models/{CFG['tts_model']}:generateContent", {
        "contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": STYLE}}]}],
        "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": vid}}}})
    c = j["candidates"][0]
    d = next(p["inlineData"] for p in c["content"]["parts"] if "inlineData" in p)
    raw = base64.b64decode(d["data"])
    if raw[:4] == b"RIFF":
        dst.write_bytes(raw)
    else:
        rate = int((re.search(r"rate=(\d+)", d.get("mimeType") or "") or [0, 24000])[1])
        with wave.open(str(dst), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate), w.writeframes(raw)


def pcm(wav: Path):
    """Whisper に渡す形（16kHz・モノラル）。読み込みは ffmpeg に任せる。"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def main() -> None:
    from faster_whisper import WhisperModel
    script = json.loads((HERE / "script.json").read_text("utf-8"))
    OUT.mkdir(exist_ok=True)
    vid, ear = voice.find_voice(CFG["voice"]), WhisperModel("medium", device="cpu", compute_type="int8")
    for i in [int(a) for a in sys.argv[1:]] or range(len(script)):
        ch, best = script[i], None
        for k in range(2):
            wav = Path(f"/tmp/{i}_{k}.wav")
            speak(vid, ch["say"], wav)
            seg, _ = ear.transcribe(pcm(wav), language="ja", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
            words = [[round(w.start, 2), round(w.end, 2), w.word] for s in seg for w in s.words]
            near = difflib.SequenceMatcher(None, norm("".join(ch["show"])), norm("".join(w[2] for w in words)), autojunk=False).ratio()
            print(i, k, ch["title"], round(near, 3), "".join(w[2] for w in words), flush=True)
            if best is None or near > best[0]:
                best = (near, wav, words)
            if near >= 0.85:
                break
            time.sleep(10)
        near, wav, words = best
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "160k", str(OUT / f"{i}.mp3")], check=True)
        (OUT / f"{i}.json").write_text(json.dumps({"title": ch["title"], "near": round(near, 3), "words": words}, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
