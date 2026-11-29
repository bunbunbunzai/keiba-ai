# 「予想」を探す人の入口（競馬場ページ・G1の事前評価・WIN5）実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** いまある予想を「〇〇競馬 予想」「{G1} 予想」「WIN5 予想」で探す人の入口に載せる（競馬場ページ・重賞ページの事前評価・/win5/）。

**Architecture:** 判定と文字列づくりは、ほかを読み込まない `site/sitekit.py` の関数に寄せてテストする。ページの組み立ては `site/build.py`（競馬場・WIN5）と `site/weekly.py`・`site/extra.py`（事前評価）に足す。新しいデータは `scraper/pre_eval.py`（Anthropic API）と `scraper/jra_win5.py`（JRAの1ページ）が `entries.yml`（毎日12:17）で作る。

**Tech Stack:** Python 3.12・標準ライブラリ＋requests／BeautifulSoup（すでに requirements.txt にある）。テストは pytest。

**Spec:** `docs/superpowers/specs/2026-11-28-yosou-entrances-design.md`

## Global Constraints

- 評価の決まり・買い目・成績の計算は変えない。事前評価とWIN5の記録は `results_ledger.csv` に数えない。`python tests/test_scoring.py` が「OK」のまま。
- 新しいURLは `/win5/` の1つだけ。
- サイトの文は読む人向けのやさしい「である」調。内部の用語（digest・slug・noindex など）を出さない。
- 固定の文に「今日」「明日」を書かない（日付を書く）。題名の「今日・次回開催」だけは仕様どおり入れる。
- データに無い数字を書かない。AIの短評に、渡した材料に無い数字があれば、その短評を落とす。
- 予想がまだ無いレースにはリンクを付けず、「予想は〇〇ごろ公開」と書く。
- JRAのサイトは `PoliteSession(min_interval=5.0, encoding="shift_jis")` で1ページだけ読む。読めなければ前のデータを残す。
- `ANTHROPIC_API_KEY` が無い・呼び出しが失敗したときは何も書かずに終わる（終了コード0）。
- 1ページに同じPRを2つ出さない（競馬場ページの楽天競馬PRは、いまと同じ1つ）。
- main への取り込みは持ち主の了承のあと。定期タスクの文面は持ち主の了承のあとで直す（このブランチでは直さない）。

## Review Focus

1. **次の開催日が替わる境目**（最終レースの発走後・日付が変わった直後・出馬表だけあって予想が0件）：終わった開催を「これから」と書かない。→ Task 1 のテスト `test_next_meeting_*`。
2. **予想が1件も無い競馬場**（12/5開幕の中山・阪神・中京。いまは「競馬場ガイド」だけのページ）：出馬表が出たら次の開催日の一覧を出す。→ Task 1 `test_next_meeting_without_any_prediction` と組み立ての確認。
3. **AIの返事が壊れている**（馬が足りない・点が範囲外・勝率の合計が100超・印が一覧に無い馬・材料に無い数字）：保存しない／その短評だけ落とす。→ Task 2 `test_check_*`。
4. **事前評価のあとに出走馬が確定・確定版の予想が公開**：題名を「枠順確定」に譲る、表をやめて1行にする。→ Task 2 `test_pre_eval_mode`。
5. **WIN5の表の形が変わる・年をまたぐ・祝日の月曜**：5レースそろわない行は捨てる。12月に読んだ「1月5日」は翌年。→ Task 3 `test_parse_*`。

---

### Task 1: 競馬場ページを「今日・次回開催のAI予想」の入口にする

**Files:**
- Modify: `site/sitekit.py`（末尾に追加）
- Modify: `site/build.py`（`venue_pages`、`day_list`、`CSS` の `.races` まわり、`INDEXNOW_SUFFIX` の利用）
- Test: `tests/test_venue_today.py`（新規）

**Interfaces（Produces）:**
- `sitekit.md_wd(date: str) -> str` … `"20261130"` → `"11月30日（月）"`
- `sitekit.post_key(date: str, post_time) -> str` … `"202611301350"`。時刻が `H:MM`/`HH:MM` でなければ `""`
- `sitekit.next_meeting(cards_by_date: dict[str, list[dict]], now_key: str) -> tuple[str, list[dict]] | None` … `now_key`（YYYYMMDDHHMM）より後に発走するレースがある、いちばん近い日と、その日の出馬表（発走時刻・レース番号の順）。無ければ `now_key` の日の開催。それも無ければ `None`。時刻が読めないレースは、日付が先の日なら「これから」に数える。
- `sitekit.publish_note(date: str, post_time, early: bool, now_key: str) -> str` … 13:00より前の発走か `early`（重賞・WIN5）なら「予想は前日の21時ごろ公開」、それ以外は「予想は当日の12時30分ごろ公開」。その目安の時刻を過ぎていたら「予想は準備中」。
- `sitekit.venue_heads(name: str, date: str, n: int, site: str, banei: bool = False) -> tuple[str, str]` … 題名 `"{場}競馬 予想｜{M月D日}（{曜}）全{n}レースのAI予想【今日・次回開催】｜{site}"`、見出し `"{場}競馬のAI予想（{M月D日}・全{n}レース）"`。`banei=True` のとき「{場}競馬」の代わりに「ばんえい競馬（帯広）」。
- `sitekit.meeting_lead(name: str, date: str, cards: list[dict], n_pred: int) -> str` … `"{M月D日}（{曜}）の{場}競馬は全{n}レース。第1レースは{HH:MM}、最終レースは{HH:MM}の発走。AI予想は{k}レースを公開している。"`（k=0 のときは「AI予想はまだ公開していない。」）
- `sitekit.venue_faq(name: str, date: str, cards: list[dict], t: dict, jra: bool) -> list[tuple[str, str]]` … 4問（何時から／AI予想はいつ出る／成績／馬券はどこで買える）。成績は `t["n"] == 0` なら省く。買い方の答えは `site/hubfaq.py` の確かめ済みの文だけ。
- `sitekit.faq_html(items, heading="よくある質問") -> str`、`sitekit.faq_ld(items) -> dict`（schema.org FAQPage）
- `sitekit.meeting_mark(date: str, n: int, n_pred: int) -> str` … 検索エンジンへの知らせ用の印 `"|{date}"` + `""`（0件）/`"a"`（一部）/`"b"`（全部）。1開催日につき最大3回しか変わらない。

- [ ] **Step 1:** `tests/test_venue_today.py` を書く。主な確認：
  - `next_meeting({"20261129": [13:00, 20:30の2レース], "20261130": [13:50]}, "202611291500")` → `("20261129", …)`（まだ20:30が残る）／`"202611292100"` → `("20261130", …)`／`"202611302300"` → `("20261130", …)`（今日の開催・終了）／`"202612011000"` → `None`
  - `test_next_meeting_without_any_prediction`：出馬表だけで決まる（予想の有無を見ない）
  - `publish_note("20261130", "10:05", False, "202611291500") == "予想は前日の21時ごろ公開"`、`("20261130", "15:10", False, …) == "予想は当日の12時30分ごろ公開"`、`early=True` で前日、目安を過ぎたら `"予想は準備中"`
  - `venue_heads("高知", "20261129", 12, "競馬全頭ログ")[0] == "高知競馬 予想｜11月29日（日）全12レースのAI予想【今日・次回開催】｜競馬全頭ログ"`、ばんえいは「ばんえい競馬（帯広）予想｜…」
  - `meeting_lead` に日付・レース数・第1/最終の発走時刻・公開数が入り、「今日」「明日」が入らない
  - `venue_faq` は中央4問・地方4問、`t["n"] == 0` で3問。`faq_ld` の `mainEntity` の数が同じ
  - `meeting_mark` が 0件/一部/全部で3通り
- [ ] **Step 2:** `python3 -m pytest tests/test_venue_today.py -q` → 失敗（関数が無い）
- [ ] **Step 3:** `site/sitekit.py` に上の関数を足す → テストが通る
- [ ] **Step 4:** `site/build.py` を直す：
  - `venue_pages`：`data/races/<今日以降>/` の出馬表を場ごとに集め、予想のある場と合わせて回す（予想が0件の場も、次の開催日があればこの形で作る）。並びは仕様の順（パンくず→見出し→冒頭→次の開催日の全レース→成績の数字→楽天PR→よくある質問→競馬場ガイド→最近の予想→バイアス→過去の開催日）。予想のあるレースは `race_item`、無いレースはリンクなしの行（`li.soon`）。題名・説明文・FAQPage。次の開催日があるページの更新日は作った日、`INDEXNOW_SUFFIX[path] = sitekit.meeting_mark(...)`。次の開催日が無いときは、いまの題名・並びのまま。
  - `/venue/` の一覧：次の開催日がある場を上（日付の近い順）にして「{M月D日}（{曜}）・{n}レース」を添える。
  - `day_list`（今日の一覧）：絞り込みの下に、その日の各場のページへのリンクを1行。
- [ ] **Step 5:** `python3 -m pytest tests -q`、`python3 tests/test_scoring.py`、`python3 site/build.py`。`_site/venue/kochi/`（今日の開催）・`ooi`（次の開催・予想なし）・`sonoda`（開催なし）の題名と中身を確かめる。
- [ ] **Step 6:** コミット「競馬場ページ：次の開催日の全レースと『〇〇競馬 予想』の題名」

### Task 2: G1の事前評価

**Files:**
- Create: `scraper/pre_eval.py`、`tests/test_pre_eval.py`、`tests/fixtures/pre_eval_champions.json`（表示確認用の見本。本番データではない）
- Modify: `site/sitekit.py`（表示の出し分け）、`site/weekly.py`（読み込み・節・特集まとめのボタン）、`site/extra.py`（題名・差し込み・更新日）、`site/hubfaq.py`（「AI予想はいつ出る？」に1文）、`.github/workflows/entries.yml`（手順と保存先）

**Interfaces:**
- `pre_eval.AXES = (("ability", "能力", 4), ("human", "人的", 2), ("aptitude", "条件適性", 1), ("pace", "展開利", 1), ("condition", "状態", 1))`
- `pre_eval.targets(today: str, days: int = 14) -> list[dict]` … `[{slug, date, name, grade, venue, course}]`（JRAのG1・J・G1。その日の予想 `predictions/<date>/` にそのレースがあれば外す）
- `pre_eval.horse_list(slug: str, date: str) -> dict | None` … `{"kind": "entries"|"nominations", "horses": [{name, rating?, rating_race?, sex?, age?, trainer?}]}`（entries を優先）
- `pre_eval.material(horses: list[dict], info: dict[str, dict]) -> list[dict]` … 馬ごとの `{name, sex_age, trainer, rating, rating_race, record, runs（直近5走）, thin}`。`thin` は成績が無い馬。
- `pre_eval.material_hash(race: dict, mat: list[dict]) -> str`
- `pre_eval.needs_run(prev: dict | None, h: str, today_iso: str) -> bool` … 前の版が無い、または（材料の印が違い、かつ前の版を作ったのが今日でない）とき真
- `pre_eval.check(race: dict, mat: list[dict], j: dict) -> tuple[dict | None, list[str]]` … 検算して整えた保存用の中身と、落とした理由。馬の一覧が違う・点が1〜5でない・勝率の合計が100超・印が一覧に無い → `None`。短評の数字が材料に無い → その短評だけ空にして理由に足す。`thin` の馬は軸を全部3、短評を「国内での成績が無く材料が少ない」に置き換える。評価点は `Σ 点×重み`。
- `pre_eval.run(today: str, ask=ai.ask) -> int`（書いたファイルの数）
- 保存：`data/pre_eval/<slug>-<date>.json` = `{slug, date, name, grade, venue, course, kind, n, asof(YYYY-MM-DD), generated, hash, summary, marks: {"◎": 馬名, "〇": 馬名, "▲": 馬名, "△": [馬名…]}, horses: [{name, axes{5}, score, win_pct|null, comment}]}`
- `sitekit.pre_eval_mode(pe_date: str, today: str, has_pred: bool, phase: str | None) -> str` … `"table"`（これからのレースで予想がまだ）／`"line"`（そのレースの予想が出た・終わった）。`phase` が `runners`/`waku`（出走馬・枠順の確定後）でも表は出すが、題名は譲る（`sitekit.pre_eval_owns_title(mode, phase) -> bool`）。
- `sitekit.pre_eval_rows(pe: dict) -> list[dict]` … 評価点の高い順（同点は想定勝率→名前）に `{mark, name, score, win_pct, comment}`
- `weekly.pre_eval_section(slug: str) -> str`、`weekly.pre_eval_head(slug: str) -> dict | None`（`{n, kind, top: [3頭], asof}`。題名を持つときだけ）、`weekly.pre_eval_date(slug: str) -> str`（YYYY-MM-DD。無ければ空）

- [ ] **Step 1:** `tests/test_pre_eval.py`：`material`（直近5走だけ・成績なしは `thin`）、`material_hash`（レーティングが変わると変わる・並び順では変わらない）、`needs_run`、`check` の5通り（正常／馬が1頭足りない／点が6／勝率合計101／印が一覧に無い）と、材料に無い数字（「前走は上がり33.1秒」）の短評だけが落ちること、評価点が重みどおり（5・5・5・5・5 → 45、能力だけ5で他3 → 4×5+2×3+3+3+3=35）、`run` が鍵なし（`ask` が `None`）で0・ファイルを書かない、同じ材料で2回目は呼ばない。表示：`pre_eval_mode`・`pre_eval_owns_title`・`pre_eval_rows`。
- [ ] **Step 2:** 失敗を確かめる → **Step 3:** `scraper/pre_eval.py` と `sitekit` の関数を書く → 通る
- [ ] **Step 4:** `site/weekly.py`（`_load_pre_eval`・節・`hub_top` のボタン「AIの事前評価を見る」）、`site/extra.py`（`_graded_phase` の題名、`_next(slug)` と `live_section` の間に差し込み、更新日）、`site/hubfaq.py`、`entries.yml`（`python -u pre_eval.py` を馬ページのあとに。`ANTHROPIC_API_KEY` を渡し、保存先に `data/pre_eval data/ai_usage.jsonl` を足す）
- [ ] **Step 5:** 見本の事前評価を `data/pre_eval/` に仮に置いて `python3 site/build.py` → `/graded/champions-cup/` と特集まとめを確かめる → 見本は消す（本番データを手で作らない）。テスト一式。
- [ ] **Step 6:** コミット「G1の事前評価：登録馬の段階のAIの評価を重賞ページに出す」

### Task 3: WIN5

**Files:**
- Create: `scraper/jra_win5.py`、`tests/test_win5.py`、`tests/fixtures/win5_racelist.html`
- Modify: `site/sitekit.py`、`site/build.py`（`/win5/`、リンク、レースページの札、競馬場ページの `early`）、`site/weekly.py`（/weekend/ からのリンク）、`scraper/digest.py`（一覧の【WIN5:n】）、`PREDICT.md`（前日夜の回・当日昼の回）、`.github/workflows/entries.yml`、`tests/site_smoke.py`（/win5/ の点検）

**Interfaces:**
- `jra_win5.parse(html: str, today: str) -> dict[str, dict]` … `{"20261206": {"close": "14:40", "legs": [{"venue": "中山", "race_no": 10}, …5つ]}}`。年は見出しの「YYYY年M月D日（曜）までの」と `today` から決める。5レースそろわない行・時刻が読めない行は捨てる。
- `jra_win5.merge(old: dict, new: dict) -> dict`（前の日付を残し、新しい分で上書き）
- `jra_win5.run() -> int`、保存 `data/win5.json` = `{"source": URL, "updated": "YYYY-MM-DD HH:MM", "days": {...}}`
- `sitekit.win5_leg(days: dict, date: str, venue: str, race_no) -> int | None`（1〜5）
- `sitekit.win5_next(days: dict, today: str) -> str | None`、`sitekit.win5_points(k: int) -> int`（k**5）
- `sitekit.win5_hits(legs: list[dict | None]) -> tuple[int, int]` … 5レースのうち（◎が1着だった数, 結果が出ている数）。各要素は `{"honmei": 馬番, "winner": 馬番}` か `None`
- `sitekit.win5_title(date: str, close: str, site: str) -> str` … `"WIN5予想｜{M月D日}（{曜}）の対象5レースをAIが予想【締め切り{HH:MM}】｜{site}"`
- `digest.win5_tag(date: str, venue: str, race_no) -> str` … `"【WIN5:3】"` か `""`

- [ ] **Step 1:** `tests/test_win5.py`：見本のHTML（JRAの表と同じ形）から 12/6 が `close "14:40"`・`[中山10, 中京10, 阪神11, 中山11, 中京11]`、11/23（祝日・月曜）と 11/30（月曜・13:10）も読める、セルが4つの行は捨てる、12月に読んだ1月の行は翌年、`merge`、`win5_leg`、`win5_next`、`win5_points(2) == 32`・`(3) == 243`、`win5_hits`、`win5_title`、`digest.win5_tag`
- [ ] **Step 2〜3:** 失敗 → 実装 → 通る
- [ ] **Step 4:** `/win5/` と各リンク、`PREDICT.md`、`entries.yml`（`python -u jra_win5.py`、保存先に `data/win5.json`）
- [ ] **Step 5:** 見本の `data/win5.json` で組み立てて確かめる（本番の `data/win5.json` は Actions が作る。見本はコミットしない）。テスト一式と `tests/site_smoke.py`。
- [ ] **Step 6:** コミット「WIN5：対象レースの取得と /win5/、前日夜の回で予想」

### Task 4: 全体の検算と公開の準備

- [ ] `python3 -m pytest tests -q`／`python3 tests/test_scoring.py`／`python3 site/build.py`／`python3 tests/site_smoke.py`
- [ ] 組み立てたページを目で確かめる（競馬場3通り・重賞ページ・特集まとめ・/win5/・トップ）
- [ ] ブランチを push し、プルリクエストを出す。公開（main）と、定期タスク2つの文面（【WIN5:…】を足す）は持ち主の了承を待つ。
