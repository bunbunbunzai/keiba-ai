# 東京大賞典「過去10年の結果と配当」ページ 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 東京大賞典（12/29・大井）の過去10年（2016〜2025年）の1〜3着・人気・配当を1ページにまとめ、表をスマホの最初の画面に出す。

**Architecture:** 記事は手で書いた Markdown（`columns/tokyo-daishoten-kako-kekka.md`）。JRAの重賞データ記事（series: gdata）には入れず、東京大賞典の特集（series: tdt2026）の中に置く。
「過去の結果」の並べ方（表→前文→画像→目次）と、レース後に今年の結果を冒頭へ出す仕組み（PR #13）を、特集の中の `kind: kako-kekka` の記事にも使えるようにする。

**Tech Stack:** Python（site/column.py）、pytest、tests/site_smoke.py。

**Spec:** docs/superpowers/specs/2026-12-03-kaizen-8-design.md（やること6・設計「5〜7」の6）

## Global Constraints

- 載せる数字は、公式（地方競馬全国協会の特設サイト）の表か、公開されている成績ページ2つ以上で一致したものだけ。合わせられなかった項目は載せない（作らない）。
- gdata の記事の出力は1文字も変えない（JRAの「過去の結果」18本）。
- 文は専門用語を避け、「〜である／〜だ」調（ほかの記事と同じ）。馬券は20歳から、の注意を入れる。

## Review Focus

- 特集の記事で `race:` が特集のレースと違うとき（書きまちがい）：並べ方を変えない・結果の箱を出さない。
- 本文の箇条書きの数（1番人気4頭など）と表が食い違う：記事の検査で落とす。
- レース後：題名・説明文・冒頭の箱が東京大賞典2026の結果になる（地方のレースは、このサイトの予想の結果から引く）。
- 「〇年に向けて」の節が手書きの文でも、レース後は「行われた」「結果と払戻は、このページの冒頭に」になる。
- 重賞ページ・記事一覧の「過去20年」「JRA公式」という見出しの下に、この記事が並ばない。

---

### Task 1: 特集の中の「過去の結果」の記事にも、表を先に出す並べ方とレース後の書き換えを使う

**Files:**
- Modify: `site/column.py`（`kekka_after`、`build` の2か所。新しい `is_kekka`）
- Test: `tests/test_kekka_page.py`

**Interfaces:**
- Produces: `column.is_kekka(c: dict) -> bool` — `kind: kako-kekka` で `race:` があり、series が `gdata` か、`weekly.FEATURE_RACE[series] == race` のとき True。
- Produces: `column.kekka_after(body_md, year)` — 「で行われた（…）。」の文のすぐあとに「結果と払戻は、このページの冒頭に載せている。」を入れる（gdata の記事の出力は今までと同じ）。

- [ ] Step 1: `tests/test_kekka_page.py` に失敗するテストを足す：`test_is_kekka_feature_article`（tdt2026＋race 一致→True／race 不一致→False／kind なし→False／gdata→True）、`test_kekka_after_handwritten_section`（「出走馬の発表とAI予想は…」という手書きの文でも、レース後の言い方と案内の文が入る）、`test_kekka_after_same_output_for_gdata`（今までの MD の出力が変わらない）。
- [ ] Step 2: `python3 -m pytest tests/test_kekka_page.py -q` → Expected: 新しいテストが FAIL（`is_kekka` が無い／案内の文が入らない）。
- [ ] Step 3: `is_kekka` を書き、`build` の「レース後の題名」のループと `kekka =` の行で使う。`kekka_after` を直す。
- [ ] Step 4: `python3 -m pytest tests/test_kekka_page.py tests/test_hub_faq.py tests/test_hub_top_order.py -q` → Expected: PASS。
- [ ] Step 5: Commit。

### Task 2: 記事と入口

**Files:**
- Create: `columns/tokyo-daishoten-kako-kekka.md`
- Modify: `columns/tokyo-daishoten2026-guide.md`（表の下と「特集の記事」に入口）、`columns/nenmatsu-nenshi-keiba2026.md`（東京大賞典の行に入口）
- Test: `tests/test_tdt_kako.py`、`tests/site_smoke.py`（`check_kekka_pages` に1ページ足す）

- [ ] Step 1: `tests/test_tdt_kako.py` を書く：3つの表がどれも2016〜2025年の10行／1つめの表の1着と「勝ち馬の詳細」の勝ち馬が同じ／箇条書きの人気の数（1番人気4頭・2番人気2頭・3番人気2頭・5番人気1頭・7番人気1頭）が表と合う／3連単の最高・最低・真ん中の値の文が表と合う／頭書き（series: tdt2026・kind: kako-kekka・race: tokyo-daishoten・year: 2026・race_date: 20261229）。
- [ ] Step 2: `python3 -m pytest tests/test_tdt_kako.py -q` → Expected: FAIL（記事が無い）。
- [ ] Step 3: 記事を書く（確かめた数字だけ）。特集まとめと年末年始の記事に入口を足す。
- [ ] Step 4: `python3 -m pytest tests/test_tdt_kako.py -q` → PASS。
- [ ] Step 5: サイトを組み立て、`tests/site_smoke.py` に足した検査（表が前文より先・目次と画像は最初の節のあと・重賞ページの「過去20年のデータ」の箱に入っていない・特集まとめから届く）→ PASS。スマホ幅の画面で、表の始まりが最初の画面に入ることを確かめる。
- [ ] Step 6: Commit。

### Task 3: 全体の確認

- [ ] `python3 -m pytest -q`、`python3 tests/site_smoke.py _site`、`python3 tests/site_smoke_js.py --chrome /usr/bin/google-chrome` → すべて PASS。
- [ ] 変更前（main）と全ページを見比べ、変わったページが意図どおりか確かめる（gdata の18本は変わらない）。
- [ ] `KEIBA_NOW=2026-12-30T09:00:00+09:00` で組み立てても壊れない（結果がまだ無いので、箱は出ない）。
