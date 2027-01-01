"""長尺の読み上げ（Gemini API の Fola）。GitHub Actions（long-make.yml）の中で動かす。

python tools/long/kit/speak.py <動画の置き場> [章の番号…]
章ごとに1回で読ませ、Whisper で文字と時刻に戻す。台本から離れていたら1回だけ作り直し、近いほうを残す。
最後に Gemini に台本を見せずにひらがなで書き起こさせる（out/heard.json。読み違いを人とClaudeが見つけるため）。
"""
import base64
import difflib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent / "short")]
import voice  # noqa: E402
from speak_core import CFG, norm, pcm, speak  # noqa: E402
from yomi import yomi  # noqa: E402

ASK = "この日本語の音声を、聞こえた音のとおりに、数字も含めてすべてひらがなで書き起こしてください。推測で直さず、書き起こした文だけを返してください。"


def main() -> None:
    from faster_whisper import WhisperModel
    d = Path(sys.argv[1])
    script, out = json.loads((d / "script.json").read_text("utf-8")), d / "out"
    out.mkdir(exist_ok=True)
    hp = out / "heard.json"
    heard = json.loads(hp.read_text("utf-8")) if hp.exists() else {}
    vid, ear = voice.find_voice(CFG["voice"]), WhisperModel("medium", device="cpu", compute_type="int8")
    for i in [int(a) for a in sys.argv[2:]] or range(len(script)):
        show, say, best = [x.split("|")[0] for x in script[i]["lines"]], [yomi(x) for x in script[i]["lines"]], None
        for k in range(2):
            wav = Path(f"/tmp/{i}_{k}.wav")
            speak(vid, say, wav)
            seg, _ = ear.transcribe(pcm(wav), language="ja", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
            words = [[round(w.start, 2), round(w.end, 2), w.word] for s in seg for w in s.words]
            near = difflib.SequenceMatcher(None, norm("".join(show)), norm("".join(w[2] for w in words)), autojunk=False).ratio()
            if len(norm("".join(w[2] for w in words))) > 1.2 * len(norm("".join(show))):  # 同じ所を2回読んだ
                near -= 0.3
            print(i, k, script[i]["title"], round(near, 3), "".join(w[2] for w in words), flush=True)
            if best is None or near > best[0]:
                best = (near, wav, words)
            if near >= 0.82:
                break
            time.sleep(10)
        near, wav, words = best
        mp3 = out / f"{i}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "128k", str(mp3)], check=True)
        (out / f"{i}.json").write_text(json.dumps({"near": round(near, 3), "words": words}, ensure_ascii=False), "utf-8")
        try:
            j = voice._post(f"models/{CFG['stt_model']}:generateContent", {"contents": [{"role": "user", "parts": [
                {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(mp3.read_bytes()).decode()}}, {"text": ASK}]}]})
            heard[str(i)] = "".join(x.get("text") or "" for x in j["candidates"][0]["content"]["parts"]).strip()
        except Exception as e:  # 書き起こしは点検用。失敗しても声は残す
            print("書き起こし失敗", i, type(e).__name__)
        hp.write_text(json.dumps(heard, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
