"""声を作る共通の部品（1本目の speak.py と同じ話し方）。"""
import base64
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path

import requests

HERE = Path(__file__).parent.parent
sys.path.insert(0, str(HERE.parent / "short"))
import voice  # noqa: E402  ショートと同じ部品（鍵の渡し方・声の探し方）

CFG = json.loads((HERE.parent / "short" / "config.json").read_text("utf-8"))
STYLE = "落ち着いた語り口の、解説動画のナレーター。聞き取りやすくはっきり、少しテンポよく話す。視聴者に語りかけるように、数字は丁寧に読む。叫ばない。"


def norm(s: str) -> str:
    return re.sub(r"[^\w%]", "", unicodedata.normalize("NFKC", s))


def post(path: str, body: dict) -> dict:
    """1分ごとの上限なら待ってやり直す。1日の上限（日本時間17時に戻る）なら、すぐ止めて上限の名前を出す。"""
    for i in range(6):
        r = requests.post(f"{voice.API}/{path}", json=body, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=180)
        if r.ok:
            return r.json()
        q = re.findall(r'"quota(?:Id|Value)":\s*"([^"]+)"', r.text)
        print("Gemini API", r.status_code, q, flush=True)
        if r.status_code not in (429, 500, 502, 503, 504) or any("PerDay" in x for x in q) or i == 5:
            raise voice.VoiceError(f"Gemini API {r.status_code} {q}: {r.text[:300]}")
        time.sleep(20 * (i + 1))
    raise voice.VoiceError("Gemini API")


def speak(vid: str, say: list[str], dst: Path) -> None:
    text = "".join(x if x.endswith("、") else x + "\n" for x in say)
    j = post(f"models/{CFG['tts_model']}:generateContent", {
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
