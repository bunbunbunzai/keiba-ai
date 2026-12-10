# Google に見せるページを絞る・消したページの一覧 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Google にだけ見せるページを 2,092 → 600 前後に絞り、12/4 に消したページの一覧（/sitemap-removed.xml）を出す。Bing への知らせは 1 文字も変えない。

**Architecture:** 各ページの組み立て側で「Google に見せるか」を決め、見せないページは `page(noindex="google", hidden=<変えた日>)` と `B.BING_ONLY`（IndexNow 用）へ。サイトマップは今までどおり `fixed`＋`lastmod` から作り、IndexNow の一覧は `fixed`＋`lastmod`＋`BING_ONLY`＋`column.BING_EXTRA` から作る。消したページは `data/removed_urls.json` から `sitekit.removed_sitemap()` で書く。

**Tech Stack:** Python 3.12（標準ライブラリだけ）、pytest、tests/site_smoke.py

**Spec:** docs/superpowers/specs/2026-12-11-google-shibori-design.md

## Global Constraints

- Google に載せない設定へ変えた日：`sitekit.GOOGLE_OFF_SINCE = "2026-12-11"`
- 消した日：`2026-12-04`。一覧に載せる期間：消した日から `sitekit.NOINDEX_SITEMAP_DAYS`（90）日
- `robots.txt` には `sitemap-removed.xml` も `sitemap-noindex.xml` も書かない
- 変更前と変更後を同じ `KEIBA_NOW` で組み立てたとき、`_site/indexnow-state.json` が同一

## Review Focus

- 重賞のレースページが Google から消えること（地方重賞・ダートグレードを含め、`race_hidden` は重賞では必ず False）→ Task 2 のテスト
- いま Google でクリックがあるページ（特集まとめ・過去の結果・ジンクス・全頭診断・`/graded/hyogo-junior-gp/` など）が外れること → Task 4 の確認
- 一覧に、今のサイトに戻ってきたページ（また作られた馬のページ）が入ること → Task 1 のテスト
- Bing への知らせが増える・減ること（一般戦のレースを全日付ぶん BING_ONLY に入れてしまう等）→ Task 4 の state 比較
- 日付をまたいだ組み立てで、未来の日付が noindex サイトマップに入ること → 既存の site_smoke の範囲点検

---

### Task 1: 消したページの一覧と /sitemap-removed.xml

**Files:**
- Create: `scripts/removed_urls.py`（1 回だけ使う。古い版の _site と今の _site を比べて JSON を書く）
- Create: `data/removed_urls.json`（`{"about": str, "removed": {"2026-12-04": ["/horse/<id>/", ...]}}`）
- Modify: `site/sitekit.py`（`GOOGLE_OFF_SINCE`、`removed_sitemap()`）
- Modify: `site/build.py`（組み立ての最後で `/sitemap-removed.xml` を書く）
- Test: `tests/test_google_shibori.py`

**Interfaces:**
- Produces: `sitekit.removed_sitemap(removed: dict[str, list[str]], exists: Callable[[str], bool], base_url: str, today_iso: str, days: int = NOINDEX_SITEMAP_DAYS) -> str`

- [ ] **Step 1: Write the failing tests** — `test_removed_sitemap_lists_missing_pages_with_the_removal_date`（lastmod=2026-12-04）、`test_removed_sitemap_skips_pages_that_exist_again`、`test_removed_sitemap_drops_old_removals`（today=2027-03-10 で空）
- [ ] **Step 2: Run** `python -m pytest tests/test_google_shibori.py -q` → FAIL（関数が無い）
- [ ] **Step 3: Implement** `removed_sitemap`（パスの重複を除き、並べ替えて `<url><loc>…</loc><lastmod>…</lastmod></url>`）と build.py の書き出し（`exists` は `OUT/<path>/index.html` があるか）
- [ ] **Step 4: Run** tests → PASS
- [ ] **Step 5: Make the list** 12/3 の版（52b5766b2）を `KEIBA_NOW=2026-12-03T23:30` で組み立てた _site と今の _site を `scripts/removed_urls.py` で比べ、`data/removed_urls.json` を書く。Search Console の見本の 422 件がどれだけ入っているかを確かめる
- [ ] **Step 6: Commit**

### Task 2: レース・日付ページ

**Files:** Modify `site/build.py`（`race_hidden`・`race_hidden_since`・レースの一覧ループ・日付ページ、`BING_ONLY`、IndexNow の一覧）; Test `tests/test_google_shibori.py`

**Interfaces:**
- Produces: `B.BING_ONLY: dict[str, str]`、`B.old_race_hidden(date, p) -> bool`（今までの決まり。Bing に知らせる期間）、`B.day_hidden(d: str) -> bool`、`B.day_hidden_since(d: str) -> str`

- [ ] **Step 1: Tests** — `test_ordinary_race_is_hidden_from_google_from_the_start`、`test_graded_race_stays_visible`、`test_race_hidden_since_keeps_old_date_for_races_hidden_before`（11/20 の地方→"2026-11-23" ではなく今までの日）、`test_race_hidden_since_is_policy_day_for_races_visible_until_now`（12/10 の中央→"2026-12-11"）、`test_race_hidden_since_is_empty_for_new_races`（12/13 →""）、`test_day_page_visible_within_7_days`
- [ ] **Step 2–4:** 失敗を確かめ、実装し、通す
- [ ] **Step 5: Commit**

### Task 3: 馬・用語集・コース・重賞ページ・名馬・コラム

**Files:** Modify `site/horses.py`、`site/build.py`（用語集・名馬）、`site/extra.py`（コース・重賞ページ）、`site/column.py`（`_hidden_template`、hidden の日付）; Test `tests/test_google_shibori.py`

**Interfaces:**
- Produces: `horses.google_visible(name: str) -> bool`（これからの重賞に出走予定・特別登録）、`column._hidden_template(c: dict) -> bool`、`extra.graded_google_visible(root: Path, slug: str) -> bool`

- [ ] **Step 1: Tests** — `test_horse_visible_only_with_upcoming_graded_entry`、`test_template_rule_hides_g1_split_data_articles`（nenrei-kishu・ninki-waku・zenso → True、kako-kekka・jinx → False）、`test_template_rule_hides_fan_vote_articles_only`（arima2026-oshi-pog → True、arima2026-guide・arima2026-fan-vote → False）、`test_template_rule_keeps_feature_articles`（series jc2026 の jc-zensou → False）、`test_graded_visible_needs_a_race_guide`
- [ ] **Step 2–4:** 失敗を確かめ、実装し、通す。外すページは今までの `lastmod` の値のまま `BING_ONLY`（コラムは `BING_EXTRA`）へ
- [ ] **Step 5: Commit**

### Task 4: 組み立てて確かめる・点検を足す

**Files:** Modify `tests/site_smoke.py`（`check_google_scope`・`check_removed_sitemap`）

- [ ] **Step 1:** 同じ `KEIBA_NOW` で main と変更後を組み立て、`cmp` で `indexnow-state.json` が同一なことを確かめる
- [ ] **Step 2:** サイトマップの件数（600 前後）と種類ごとの内訳、`sitemap-noindex.xml`・`sitemap-removed.xml` の件数を確かめる。Search Console でクリックのあったページがサイトマップに残っていること
- [ ] **Step 3:** 点検を足し、`python tests/site_smoke.py _site` と `python -m pytest tests -q`（もともと失敗している league の件は除く）を通す
- [ ] **Step 4: Commit・push**（`git pull --rebase` のあと）。公開（pages）の成功と、本番の `sitemap.xml`・`sitemap-removed.xml`・馬のページの meta を確かめる
