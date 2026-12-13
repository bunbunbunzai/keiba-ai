# ショート動画の試作（2026-12-14）

レースページのシミュレーション（3D 中継）を、縦長 1080x1920 の動画にする道具。試作の段階で、公開の手順からは呼ばれない。

- `film.py <レースページのパス> <題> <出力.mp4 | --stills> [seed]`：手元で組み立てた `_site` を開き、時計をコマ送りにしてシミュレーションを撮る（Playwright と Chrome が要る）。`--stills` は確認用の静止画だけ。
- `scene1.py <出力.mp4 | --stills>`：冒頭 3 秒。`in/gate.png`（Gemini で作ったスタートの画像）にゆっくり寄って、題を重ねる。題の文字はファイルの中に直接書いてある。
- つなぎ方：`ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4`（2 本とも 1080x1920・30fps・libx264 crf18）。
- パスは作業用のまま（`/home/claude/keiba-ai/_site`、`in/gate.png`）。使うときに直す。
