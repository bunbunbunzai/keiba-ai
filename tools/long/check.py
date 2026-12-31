"""読み上げの聞き直し：数字の入った文を Whisper large-v3 で、章の全体を Gemini で、台本を見せずに書き起こす。

check.txt の1行＝「章 始まりの秒 終わりの秒」（章だけの行は、章の全体の書き起こしだけ）。結果は out/check.json。
"""
import base64
import json
import subprocess
from pathlib import Path

from speak import CFG, HERE, OUT, pcm, voice


def main() -> None:
    from faster_whisper import WhisperModel
    ear, res = WhisperModel("large-v3", device="cpu", compute_type="int8"), []
    for ln in (HERE / "check.txt").read_text().splitlines():
        if len(ln.split()) < 3:
            continue
        i, a, b = ln.split()
        clip = Path(f"/tmp/c_{i}_{a}.mp3")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", a, "-to", b, "-i", str(OUT / f"{i}.mp3"), str(clip)], check=True)
        w = "".join(s.text for s in ear.transcribe(pcm(clip), language="ja", beam_size=5)[0])
        res.append({"ch": i, "a": a, "b": b, "whisper": w})
        print(i, a, b, "|", w, flush=True)
    for i in sorted({ln.split()[0] for ln in (HERE / "check.txt").read_text().splitlines() if ln.strip()}):
        j = voice._post(f"models/{CFG['stt_model']}:generateContent", {"contents": [{"role": "user", "parts": [
            {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode((OUT / f"{i}.mp3").read_bytes()).decode()}},
            {"text": "この日本語の音声を、聞こえた音のとおりに、数字も含めてすべてひらがなで書き起こしてください。推測で直さず、書き起こした文だけを返してください。"}]}]})
        res.append({"ch": i, "gemini": "".join(x.get("text") or "" for x in j["candidates"][0]["content"]["parts"]).strip()})
        print(i, "|", res[-1]["gemini"].replace("\n", " "), flush=True)
    (OUT / "check.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
