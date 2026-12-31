# 重賞ショートの自動投稿

中央の平地の重賞を、サイトのレース再現（AIのシミュレーション）で縦長 1080x1920 の動画にして、YouTube（@zentou_log）に出す。

**投稿はオン**（`config.json` の `enabled: true`、`privacy: public`）。止めるときは `enabled` を false にする。

## 流れ（`run.py auto`。毎晩 21:33 のデータ取得の後ろ）

1. `core.targets`：3日以内の重賞のうち、枠順と予想の印があり、`social/short/` に記録が無いもの。障害と地方は対象外
2. `page.py`＋`film.mjs --trace`：レース再現を描かずに1回走らせ、実況の時刻と着順を調べる。撮る回は `choose.mjs` が決める（◎が2着以内に入るまで走らせて、最初に入った回。何回目かを画面と説明文に書く）。手で選び直す口は無い
3. `core.script`＋`voice.py`：台本を作り、1文ずつ音声にして、時刻に合わせる
4. `film.mjs --part`：同じ種で撮る（3つに分けて同時に）。下見と着順が違えば止まる
5. `core.check`：点検。1つでも当たれば投稿せずに失敗で終わり、alert が知らせる
   - 印が今の予想・公開中のページと違う／◎〇▲の取消／音声が無い・小さい・欠かせない文が入らない／長さが 20〜58 秒の外
   - 音声を文字に戻して、馬名が聞き取れない／投稿の記録か同じ題名の動画がある／出さない言葉（取得元の名前・利益の約束）
6. `youtube.py`：送る前に「送信中」を記録してから投稿。公開範囲・AIの申告・子ども向けでないことを必ず付ける

投稿のあと（`run.py watch`。予想の保存のたび）：◎〇▲が変わったら説明文の先頭に書き足す。◎が取消なら非公開に戻して知らせる。

## 設定（`config.json`）

- `enabled`：true で投稿を始める　- `privacy`：private / unlisted / public　- `from_date`：この日より前のレースには触らない
- `voice`：声の名前（Gemini の声の一覧から探す。無ければ止まる）　- `max_per_run`：1晩の上限

## 鍵（GitHub Secrets）

`GEMINI_API_KEY`、`YT_CLIENT_ID`、`YT_CLIENT_SECRET`、`YT_REFRESH_TOKEN`（許可の範囲は `https://www.googleapis.com/auth/youtube.force-ssl`）

## 手で動かす

- 作るだけ：`python tools/short/run.py sample --date 20261220 --race jra_20261220_阪神_11`（鍵が無いときは `--dummy-voice`。声の代わりに音が鳴る）
- 非公開で上げてみる：GitHub の Actions → short → mode=test-upload
- テスト：`python -m pytest tests/test_short_core.py`

## 守ること

実在の勝負服・騎手の顔・JRAのロゴ・実在の競馬場を出さない。画面に「AIのシミュレーション」と書く。取得元の名前を出さない。利益を約束しない。
