# ページの直し（改善8件の2・3・4・8） Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 着いたページの最初の画面に答えが出るようにする：過去の結果ページ（今年の結果の箱・表を上へ）、特集まとめ（前文を上へ・ファン投票の順位）、トップ（日付が変わったらその場で今日に切り替え）、使われていない帯を外して1問アンケート。

**Architecture:** どれもサイトを組み立てる側（site/column.py・site/weekly.py・site/build.py）の変更で、記事（columns/*.md）は特集まとめの頭書き1行（`vote:`）だけ直す。文字を作る小さな関数（純粋な関数）を足してテストし、ページへの差し込みは column.build と build.main で行う。ブラウザで動く部分（切り替え・アンケート）は app.js に入れ、tests/site_smoke_js.py（時計を止めた本物のブラウザ）で確かめる。

**Tech Stack:** Python 3、素の JavaScript（app.js）、pytest、Playwright（手元の確認だけ）。

**Spec:** docs/superpowers/specs/2026-12-03-kaizen-8-design.md（「2〜8」。細部はこの計画で決めた。設計メモにも書き足す）

## Global Constraints
- 読者に見える文は、専門用語を使わない日本語。数字はデータにあるものだけ。
- 終わっていないレースに結果の箱を出さない。別の年の結果を出さない（`race_date` と結果の日付が同じときだけ）。
- 切り替え先（翌日の予想）が無ければ、トップは何も変えない。翌日より先の日付には切り替えない。
- 帯を外しても、ページ下の「全頭くんのサイト案内」のボタンと案内そのものは残す。
- アンケートは1問・1回だけ。答えは GA4 のイベント名（`survey_<答え>`）で数える。個人の情報は取らない。
- Googleに載せない設定（noindex）の決まりは変えない。

## Review Focus
- 過去の結果の記事で、結果がまだ無い・3頭未満・別の年の結果しか無い → 箱も題名の変更も無し（Task 1 `test_kekka_head_needs_this_years_result`）
- 「〇年に向けて」の節が無い・形が違う記事 → 本文を変えない（Task 1 `test_kekka_after_leaves_other_text`）
- ファン投票の記事に表が無い・見出しの形が違う → ボタンを出さない（Task 2 `test_vote_top_none`）
- 端末の日付が翌日ではない（同じ日・2日以上先・時計が前の日）→ 切り替えない（Task 3 ブラウザの検査）
- アンケートに答えた・閉じた人には二度と出さない。localStorage が使えない端末では出さない（Task 4 ブラウザの検査）

---

### Task 1: 過去の結果ページ（今年の結果の箱・題名・表を上へ）

**Files:**
- Modify: `site/column.py`（`add_toc`、新しい `kekka_after`・`kekka_head`、`build` の差し込み、見出し画像の位置）
- Modify: `site/weekly.py`（`result_box(slug, year, full=False)`）
- Create: `tests/test_kekka_page.py`
- Modify: `tests/site_smoke.py`（並び順の点検を1つ）

**Interfaces:**
- `column.add_toc(body_html: str, after: int = 0) -> str`：目次を `after+1` 番めの見出しの前に入れる（0＝今までどおり最初の見出しの前）。見出しが `after+1` 個に足りなければ最初の見出しの前。
- `column.kekka_after(body_md: str, year: str) -> str`：見出し `## {year}年に向けて` → `## {year}年のレース`、その節の最初の `で行われる（` → `で行われた（`、`人気や枠、年齢ごとの成績は` の前に `結果と払戻は、このページの冒頭に載せている。` を足す。形が違えば元のまま。
- `column.kekka_head(title: str, desc: str, res: dict, year: str) -> tuple[str, str]`：`("{name}{year}の結果と払戻｜{元の題名の｜より前}", "{name}{year}は{1着}（n番人気）が勝った。2着{…}、3着{…}。単勝{…}、3連単{…}。{元の説明文の最初の1文}")`。res は `weekly._result_of` の形。
- `weekly.result_box(slug, year, full=False)`：full のとき払戻を 単勝・複勝・枠連・馬連・ワイド・馬単・3連複・3連単 の順に全部（無い種類は出さない）。

- [ ] **Step 1: 失敗するテストを書く**（`tests/test_kekka_page.py`）

```python
RES = {"date": "20261129", "name": "ジャパンカップ", "venue": "東京", "course": "芝2400m", "p": None,
       "rows": [{"fin": 1, "num": 5, "frame": 3, "name": "アオ", "pop": 2, "jockey": "甲"}, {"fin": 2, "num": 1, "frame": 1, "name": "アカ", "pop": 1, "jockey": "乙"},
                {"fin": 3, "num": 9, "frame": 5, "name": "キ", "pop": 7, "jockey": "丙"}],
       "pay": {"単勝": [("5", 450, 2)], "複勝": [("5", 160, 2), ("1", 120, 1), ("9", 380, 7)], "馬連": [("1-5", 620, 1)], "3連単": [("5-1-9", 23450, 61)]}}
def test_toc_after_first_section():       # 見出し5つ・after=1 → 目次は s2 の直前、s1 の前には無い
def test_toc_default_is_unchanged():      # after を渡さなければ s1 の直前
def test_toc_after_falls_back_when_short():  # TOC_MIN 未満は目次なし（今までどおり）
def test_kekka_after_rewrites_the_pre_race_section():
    md = "## 配当\n\nx\n\n## 2026年に向けて\n\n2026年のジャパンカップ（G1）は11月29日（日）、東京競馬場の芝2400mで行われる（3歳以上）。人気や枠、年齢ごとの成績は次の記事にまとめている。\n\n- a\n\n## 出典\n"
    out = column.kekka_after(md, "2026")
    assert "## 2026年のレース" in out and "に向けて" not in out
    assert "芝2400mで行われた（3歳以上）。結果と払戻は、このページの冒頭に載せている。人気や枠、年齢ごとの成績は次の記事にまとめている。" in out
def test_kekka_after_leaves_other_text():  # 節が無い・年が違う → 元のまま。ほかの節の「行われる」は変えない
def test_kekka_head():
    t, d = column.kekka_head("ジャパンカップ過去20年の結果一覧（2006〜2025年）｜勝ち馬・人気・枠・配当", "ジャパンカップ（G1）2006〜2025年の勝ち馬…一覧にした。勝ち馬は…", RES, "2026")
    assert t == "ジャパンカップ2026の結果と払戻｜ジャパンカップ過去20年の結果一覧（2006〜2025年）"
    assert d.startswith("ジャパンカップ2026はアオ（2番人気）が勝った。2着アカ（1番人気）、3着キ（7番人気）。単勝450円、3連単23,450円。")
    assert d.endswith("ジャパンカップ（G1）2006〜2025年の勝ち馬…一覧にした。")
def test_kekka_head_needs_this_years_result():  # res が None → (title, desc) をそのまま返す
def test_result_box_full_lists_every_bet_type():  # weekly の状態を入れ替えて result_box(full=True) → 「複勝 160円・120円・380円」が入る。full=False は今までどおり4種類
```

- [ ] **Step 2: 失敗を見る** Run: `python3 -m pytest tests/test_kekka_page.py -q` Expected: FAIL（`kekka_after` が無い など）
- [ ] **Step 3: column.py・weekly.py に関数を書く**
- [ ] **Step 4: column.build に差し込む**：`series == "gdata" and kind == "kako-kekka"` の記事で、`res = weekly._result_of(race, year)` があり `res["date"] == race_date` のとき、題名・説明文（`kekka_head`。`_since` は結果の日）、本文（`kekka_after`）、冒頭の箱（`result_box(full=True)`）。結果の有無にかかわらず、目次は `after=1`、見出し画像は2つめの見出しの前（`loading='lazy'`。`fetchpriority` は付けない）。
- [ ] **Step 5: site_smoke.py に点検を足す**：`column/*-kako-kekka/` のページで、最初の `<table` が目次（`class='toc'`）と見出し画像（`class='hero'`）より前。`id='result'` があれば最初の `<h2 id='s1'` より前。
- [ ] **Step 6: 通るのを見る** Run: `python3 -m pytest tests/test_kekka_page.py tests/test_hub_faq.py -q` Expected: PASS
- [ ] **Step 7: コミット**

### Task 2: 特集まとめの冒頭（前文を上へ・ファン投票の順位・案内を後ろへ）

**Files:**
- Modify: `site/column.py`（`vote_top`、`build` の差し込み）
- Modify: `site/weekly.py`（`hub_top` から案内を外す、`hub_after` を足す、CSS）
- Modify: `columns/arima2026-guide.md`（頭書きに `vote: arima2026-fan-vote`）
- Create: `tests/test_hub_top_order.py`
- Modify: `tests/site_smoke.py`

**Interfaces:**
- `column.vote_top(body_md: str) -> dict | None`：最初の「中間発表」か「最終結果」を含む `## ` 見出しと、そのあと最初の「| 順位 | 馬名 |…」の表から `{"label": "第1回中間発表（11月26日）", "top": ["ダノンデサイル", "ロブチェン", "クロワデュノール"]}`。3頭読めなければ None。
- `weekly.hub_top(slug, year, anchors, post_hint, meta)`：`meta["vote"] = {"label", "top", "href"}` があり、レース前（結果なし）のとき、ボタン「ファン投票の最新の順位」（小さい字：`{label}：1位{a}、2位{b}、3位{c}`）を入れる。カレンダー登録・X（`remind`）と「今週末の競馬まとめ」「今日のAI予想」は入れない。「AI予想は〇〇に公開予定」の箱は残す。
- `weekly.hub_after(slug, year, meta=None) -> str`：予想の公開前（予想も結果も無い）だけ、`<div class='hubafter'>…remind…今週末・今日のボタン…</div>`。それ以外は空。
- column.build：特集まとめ（`hub_top` が出るページ）は、見出し画像を前文（`<p class='answer'>`）のあとに置き、そのあとに `hub_after`。前文が無いとき（結果の段階）は今までの位置。

- [ ] **Step 1: 失敗するテストを書く**（`tests/test_hub_top_order.py`。tests/test_hub_faq.py の `weekly_state` を借りる）

```python
def test_vote_top_reads_the_newest_table():   # 第2回が第1回の上にある本文 → label は第2回、top はその上位3頭
def test_vote_top_final_result():             # 「## 最終結果（12月10日発表）」
def test_vote_top_none():                     # 表が無い／見出しが無い／2頭しか無い → None
def test_hub_top_keeps_publish_note_but_not_reminders():
    # レース前：hub_top に「に公開予定」があり、「Googleカレンダーに登録」「今週末の競馬まとめ」が無い
def test_hub_after_has_reminders_before_prediction_only():
    # レース前：hub_after に「Googleカレンダーに登録」「今週末の競馬まとめ」「今日のAI予想」。予想を公開済み・結果ありでは空
def test_vote_button_only_before_the_race():
    # meta["vote"] あり・レース前 → 「ファン投票の最新の順位」と「1位ア、2位イ、3位ウ」。結果ありでは出ない。meta に無ければ出ない
```

- [ ] **Step 2: 失敗を見る** Run: `python3 -m pytest tests/test_hub_top_order.py -q` Expected: FAIL
- [ ] **Step 3: 実装**（weekly.py・column.py・arima2026-guide.md）
- [ ] **Step 4: site_smoke.py**：`class='hubtop'` があるコラムで、`class='answer'` があればそれが `class='hero'` より前、`hubremind` があれば `class='answer'` より後。
- [ ] **Step 5: 通るのを見る** Run: `python3 -m pytest tests/test_hub_top_order.py tests/test_hub_faq.py tests/test_hub_auto.py -q` Expected: PASS
- [ ] **Step 6: コミット**

### Task 3: トップの「今日」を、日付が変わったらその場で切り替える

**Files:**
- Modify: `site/build.py`（`now_jst`・`as_today`・`rollover_template`、トップの組み立て、app.js の先頭に `ROLL_JS`）
- Create: `tests/test_top_rollover.py`
- Modify: `tests/site_smoke.py`・`tests/site_smoke_js.py`

**Interfaces:**
- `build.now_jst() -> datetime`：環境変数 `KEIBA_NOW`（ISO形式。手元の確認とテスト用）があればその時刻、無ければ今の日本時間。build.py の `datetime.now(JST)` 7か所をこれに替える。
- `build.as_today(d: str)`：with の間だけ `build.TODAY = d`。
- `build.rollover_template(nxt: str, n: int, inner: str) -> str`：`<template id='today-next' data-date='{nxt}' data-label='{fmt_date(nxt)}' data-n='{n}'><section class='today' id='today' data-date='{nxt}'>{inner}</section></template>`
- トップ：`<h1 id='top-h1'>`、`<section class='today' id='today' data-date='{main_d}'>`。翌日の予想があるとき（`main_d == today` かつ翌日が `by_date` にある）だけ template と、過去の予想の先頭に `<li id='past-prev' hidden>`（今日の分）を入れる。
- `ROLL_JS`（app.js の先頭）：template があり、端末の日本時間の日付が `data-date` と同じとき、`#today` を template の中身に替え、h1 の日付・タイルの小さい字を直し、`#past-prev` を出し、`body.dataset.rolled='1'`。

- [ ] **Step 1: 失敗するテストを書く**（`tests/test_top_rollover.py`）

```python
def test_now_jst_uses_keiba_now(monkeypatch):   # KEIBA_NOW=2026-12-02T23:30:00+09:00 → その時刻。無ければ今（±1分）
def test_as_today_restores():                    # with の中だけ TODAY が変わり、例外でも戻る
def test_rollover_template_shape():              # <template id='today-next' data-date='20261203' …> の中に section#today[data-date=20261203]
```
ブラウザの検査（`tests/site_smoke_js.py` に `check_rollover`）：トップに template があるとき、(1) 時計が `data-date` の日の0:10 → `#today` の `data-date` が翌日、h1 の小さい字が `data-label`、`#past-prev` が見える、`body.dataset.rolled==='1'`、ページのエラー無し (2) 時計が前の日の23:50 → `#today` は元の日、`#past-prev` は隠れたまま (3) 時計が2日後 → 切り替えない。template が無ければ「対象なし」と出して飛ばす。

- [ ] **Step 2: 失敗を見る** Run: `python3 -m pytest tests/test_top_rollover.py -q` Expected: FAIL
- [ ] **Step 3: 実装**
- [ ] **Step 4: 手元で確かめる** Run: `KEIBA_NOW=2026-12-02T23:30:00+09:00 python3 site/build.py`（出力先は _site）→ `python3 tests/site_smoke_js.py _site` Expected: check_rollover の3つが通る
- [ ] **Step 5: site_smoke.py**：トップに `id='today-next'` があれば、その `data-date` が `#today` の `data-date` の翌日。
- [ ] **Step 6: コミット**

### Task 4: 「はじめての方へ」の帯を外し、1問アンケートを置く

**Files:**
- Modify: `site/build.py`（JS の帯の部分を消す、`.zkbar` の CSS を消す、アンケートの JS と CSS）
- Modify: `tests/site_smoke.py`・`tests/site_smoke_js.py`

**Interfaces（app.js）:**
- 質問「何を調べに来ましたか？」、答え（キー）：`yosou` 今日・週末の予想／`kekka` 結果・配当／`nittei` 日程・出走馬／`data` 過去のデータ／`other` そのほか。
- 出す条件：ページを開いて10秒後。localStorage の `zksurvey` が空で、`zksurvey_n` が2未満。`/privacy/`・`/contact/`・`/operator/`・`/search/`・`/vs/` では出さない。bot・webdriver では出さない（テストは `?survey=1` で強制）。全頭くんの質問の窓・案内が開いているときは出さない。
- イベント：`survey_shown`、`survey_<キー>`（`{page: location.pathname}`）、`survey_close`。答えたら「ありがとうございます。」と、答えに合うリンクを1つ出し、8秒後に消える。
- 見た目：画面下の帯（`.zksv`）。幅390pxで高さ140px以下。

- [ ] **Step 1: 失敗する点検を書く**（site_smoke.py：app.js に「サイトの見方を1分で案内します」が無い・「何を調べに来ましたか」がある・「全頭くんのサイト案内」がある。site_smoke_js.py `check_survey`：コラムのページを `?survey=1` で開き、時計を11秒進める → `.zksv` が見え、ボタンが5つ。「結果・配当」を押す → `window._ev` に `survey_kekka`、`localStorage.zksurvey==='kekka'`。開き直して11秒 → 出ない）
- [ ] **Step 2: 失敗を見る** Run: `python3 tests/site_smoke.py _site` Expected: 新しい点検が FAIL
- [ ] **Step 3: 実装**
- [ ] **Step 4: 通るのを見る**（作り直してから）Run: `python3 tests/site_smoke.py _site && python3 tests/site_smoke_js.py _site` Expected: PASS
- [ ] **Step 5: コミット**

### Task 5: 設計メモに細部を書き足し、全体を確かめる

- [ ] 設計メモの「2〜8」を、この計画で決めた形に書き直す。
- [ ] 全テスト：`python3 tests/test_scoring.py && python3 tests/test_social_threads.py && python3 -m pytest -q && node tests/racesim.test.js && python3 tests/test_sitekit.py`
- [ ] 変更前（origin/main）と変更後で全ページを組み立てて見比べ、スマホ幅（390px）で 過去の結果（ジャパンカップ・チャンピオンズC）・特集まとめ（有馬記念・チャンピオンズC）・トップ（切り替え）・アンケート を目で見る。
- [ ] コミット
