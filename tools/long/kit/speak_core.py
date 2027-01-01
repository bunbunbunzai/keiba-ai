"""声を作る共通の部品（1本目の speak.py と同じ話し方）。"""
import base64
import json
import re
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

HERE = Path(__file__).parent.parent
sys.path.insert(0, str(HERE.parent / "short"))
import voice  # noqa: E402  ショートと同じ部品（鍵の渡し方・声の探し方）

CFG = json.loads((HERE.parent / "short" / "config.json").read_text("utf-8"))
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
