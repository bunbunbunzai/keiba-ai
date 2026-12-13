# ショート動画の試作（2026-12-14）

レースページのシミュレーション（3D 中継）を、縦長 1080x1920 の動画にする道具。試作の段階で、公開の手順からは呼ばれない。

- `film.py <レースページのパス> <題> <出力.mp4 | --stills> [seed]`：手元で組み立てた `_site` を開き、時計をコマ送りにしてシミュレーションを撮る（Playwright と Chrome が要る）。`--stills` は確認用の静止画だけ。
- `scene1.py <出力.mp4 | --stills>`：冒頭 3 秒。`in/gate.png`（Gemini で作ったスタートの画像）にゆっくり寄って、題を重ねる。題の文字はファイルの中に直接書いてある。
- つなぎ方：`ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4`（2 本とも 1080x1920・30fps・libx264 crf18）。
- パスは作業用のまま（`/home/claude/keiba-ai/_site`、`in/gate.png`）。使うときに直す。

## 音声（2026-12-14 追記）

- 読み上げは Google AI Studio の「Generate speech」（aistudio.google.com/generate-speech）。1 つのブロックに実況の文を空行で区切って入れ、Style に「日本の競馬中継の実況アナウンサー。早口で…文と文のあいだは必ず1秒黙る」と書いて 1 回で作る。できた wav（24kHz・モノラル）を `in/call.wav` に置く。
- `film.py` は実況の文が画面に出たコマを `calls.json` に書き出す。
- `mix.py`：wav を無音の位置で文ごとに切り、動画の時刻に置いて `narr.wav` を作る。切る位置・速さ・置く時刻はファイルの中の表に直接書いてある（レースごとに `ffmpeg -af silencedetect` の結果を見て書き直す）。
- 文が長いと枠に入らず早回しが要る（阪神JF の試作では 3〜4コーナーと直線の文を 1.3〜1.35 倍）。次からは、1 文を枠の秒数に合わせて短く書く。
