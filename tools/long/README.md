# 長尺動画の作り方（2本目から）

1. `v/<番号>/script.json`：章ごとの字幕（1行1文。読みを変えるときは「字幕|読み」）。`draw.js`：章ごとの絵（部品は kit/lib.js、挿絵は site/assets）。`data.json` は任意
2. 点検：`mkdir /tmp/run; ffmpeg -i kit/run3d.mp4 -q:v 3 /tmp/run/p%05d.jpg` のあと `node kit/shoot.js still v/<番号> <出力先>`（字幕ごとに1枚）
3. `thumb.html` → `node kit/thumb.js v/<番号>`、`post.json`（題名・説明・publish_at はUTC）
4. `go.txt` に `voice`（章だけなら `voice 3 5`）と書いて push → 声が `out/` に戻る。`out/heard.json` で読み違いを探す
5. `go.txt` に `film` と書いて push → 映像にして YouTube に非公開で上げ、publish_at があれば公開を予約。結果は `posted.json`

Actions の待ちは1件だけなので、前の go が動き始めてから次を push する。
