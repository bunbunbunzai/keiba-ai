# 買い目をワイド◎-〇の1点に：実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 12/12 のレースから、買い目を「ワイド◎-〇の1点（AIと人気の見立てが割れたレースは買わない）」にし、サイト・SNS・全頭くん・週次の見直しの説明をそろえる。

**Architecture:** 決まりは `scraper/bets.py` の `build()` 1か所に置き、日付で新旧を選ぶ（`rule_for(date)`）。ほかの所（`validate.py`・`live.py`・`site/strategy.py`・`site/build.py` の厳選の参考）は `build()` を呼ぶだけなので、既定値を新しい決まりにすればそろう。読者向けの文は下の「決まった言い方」に合わせて書き換える。

**Tech Stack:** Python 3（scraper・site）、pytest、`tests/site_smoke.py`、Cloudflare Workers（worker の文だけ）。

**Spec:** `docs/superpowers/specs/2026-12-11-wide-kaime-design.md`

## Global Constraints

- 切り替えの日：`WIDE_FROM = "20261212"`（`scraper/bets.py`）。それより前の日付のレースは前の決まり（◎の単複1点）で組む。
- 「割れた」＝オッズ込みの計算（`blend.kind == "オッズ込み"` かつ `odds_ready`）で、`blend.ai_marks["◎"]` が `marks["◎"]` と違い、しかもAIの◎が出走している（単勝オッズがある）とき。
- 相手：〇 → 〇が無い・取消（オッズがそろっているのにオッズが無い）なら▲ → どちらも無ければ買わない。
- 決まった言い方（読者向け。ほかの言い回しを作らない）：
  - 短く：「ワイド◎-〇の1点（AIと人気の見立てが割れたレースは買わない）」＝ `bets.RULE_SHORT`
  - 買わないときの理由：「AIと人気の見立てが割れたため、買い目なし（印だけ）」＝ `bets.SPLIT_NOTE`
  - 更新履歴：「オッズの変化でAIと人気の見立てが割れたため、買い目を外した」「オッズの変化でAIと人気の見立てがそろったため、ワイドを入れた」「買い目の決まりを12月12日から変えたため、ワイドに組み直した」
  - なぜ（1〜2文）：「◎の複勝は当たっても100〜110円のことが多く、1番人気の複勝を買うだけでも同じくらい戻る。予想の力が数字に出るワイドにした。」
- 内部の言葉（ブートストラップ・係数・ファイル名など）を読者向けの文に書かない。
- `predictions/`・`data/results/`・`results_ledger.csv` と、`auto: true` のコラムは触らない。

## Review Focus

1. `blend` の無い予想ファイル（古いもの・手で書いたもの）→ 割れた扱いにせず、ワイド◎-〇。→ Task 1 のテスト `test_no_blend_is_not_split`
2. 印が配列（`"〇": [7]`）で書かれている → 相手として読める。→ Task 1 `test_partner_from_list_mark`
3. オッズが一部しか無い（`odds_ready` が偽）→ オッズ無しと同じ扱い（割れた判断をしない）。→ Task 1 `test_partial_odds_no_split_check`
4. 切り替えの日の境目（12/11 と 12/12）→ 12/11 は単複、12/12 はワイド。→ Task 1 `test_rule_for_boundary`
5. 12/12 の予想が切り替えの前に単複で書かれていた → `apply` が組み直し、更新履歴に「買い目の決まりを12月12日から変えたため、ワイドに組み直した」（「単勝と複勝を切り替えた」と書かない）。→ Task 1 `test_apply_rewrites_old_rule_with_note`

---

### Task 1: 買い目の決まり（bets.py）と点検

**Files:**
- Modify: `scraper/bets.py`（docstring・定数・`build`・`apply` の更新履歴の文）
- Modify: `scraper/validate.py:77-91`（`check_bets` に日付の決まりを渡す。docstring）
- Modify: `scraper/live.py:181`（コメントの「単勝か複勝か」→「買い目」）
- Create: `tests/test_bets_wide.py`

**Interfaces:**
- Produces:
  - `WIDE_FROM: str = "20261212"`、`RULE_SHORT: str`、`SPLIT_NOTE: str`
  - `rule_for(date: str) -> str`：`"wide"`（date >= WIDE_FROM）か `"tanpuku"`
  - `is_split(pred: dict, race: dict) -> bool`
  - `wide_partner(pred: dict, race: dict) -> int | None`
  - `build(pred, race, trio=None, with_trio=False, rule="wide") -> tuple[list[dict], str]`：`rule="tanpuku"` は今の◎の単複1点、`with_trio=True` は今までどおり 11/10 の型（`rule` は見ない）。ワイドは `{"type": "ワイド", "combo": "<小さい番号>-<大きい番号>"}`
  - `apply(date, ...)`：`build(..., rule=rule_for(date))`

- [ ] **Step 1: テストを書く**（`tests/test_bets_wide.py`。予想と出馬表は辞書で組む。出馬表の `horses` に `number`・`odds`）

```python
def test_agree_buys_wide_hon_tai(): # AIの◎=◎ → [ワイド 3-7]、note ""
def test_split_skips_with_note(): # ai_marks◎=7、marks◎=3、7は出走 → ([], SPLIT_NOTE)
def test_ai_hon_scratched_is_not_split(): # ai◎=7 にオッズ無し（取消）、〇=7 → 相手は▲ → [ワイド 3-5]
def test_tai_scratched_uses_sanankaku(): # 〇=7 にオッズ無し → ▲=5 → [ワイド 3-5]
def test_no_partner_no_bet(): # 〇も▲も無い → []
def test_no_odds_no_split_check(): # blend.kind="評価点のみ"、ai◎≠◎ でも [ワイド ◎-〇]
def test_partial_odds_no_split_check(): # 3頭立て以上でオッズが2頭分だけ → 割れた判断をしない
def test_no_blend_is_not_split(): # blend キー無し → [ワイド ◎-〇]
def test_partner_from_list_mark(): # "〇": [7] → [ワイド 3-7]
def test_long_odds_hon_still_buys(): # ◎の単勝 15.0 倍 → [ワイド ◎-〇]（10倍で買わない決まりは無い）
def test_rule_for_boundary(): # rule_for("20261211") == "tanpuku"、rule_for("20261212") == "wide"
def test_tanpuku_rule_unchanged(): # build(..., rule="tanpuku") は ◎2.5倍 → [複勝 3]
def test_apply_rewrites_old_rule_with_note(monkeypatch, tmp_path): # 20261212 の予想に bets=[複勝 3] → apply(write=True) で [ワイド 3-7]、updates の最後の text が「買い目の決まりを12月12日から変えたため、ワイドに組み直した」
def test_apply_split_change_note(monkeypatch, tmp_path): # 前の bets=[ワイド 3-7]、今は割れた → bets=[]、text「オッズの変化でAIと人気の見立てが割れたため、買い目を外した」
```

- [ ] **Step 2: 失敗を確かめる**
Run: `cd /home/claude/keiba-ai && python -m pytest tests/test_bets_wide.py -q`
Expected: FAIL（`rule_for` などが無い）

- [ ] **Step 3: `bets.py` を実装する**
  - `build(..., rule="wide")`：見送り・◎無しは今どおり `([], "")`。`with_trio=True` は今のコードのまま。`rule == "tanpuku"` は今の `with_trio=False` の分岐のまま。`rule == "wide"`：`is_split` → `([], SPLIT_NOTE)`、`wide_partner` が None → `([], "")`、それ以外 → `[ワイド]`、note `""`。
  - `is_split`：`odds_ready` が真で `blend.kind == "オッズ込み"`、`ai_marks["◎"]` が出走（`win_odds` にある）かつ `marks["◎"]` と違う。
  - `apply`：`rule_for(date)` を `build` に渡す。更新履歴の文は、前の bets に単勝・複勝があって新しい bets がワイド → 「買い目の決まりを12月12日から変えたため、ワイドに組み直した」。前がワイドで今が空で note が SPLIT_NOTE → 割れた文。前が空で今がワイド（前の note が SPLIT_NOTE）→ そろった文。◎が替わったときは今どおり blend の履歴に任せる。
  - docstring の先頭に 12/12 からの決まりと根拠（1,421 レースで 81.0%・割れたレース 27%）を足す。

- [ ] **Step 4: 通るのを確かめる**
Run: `python -m pytest tests/test_bets_wide.py tests/test_bets_freeze.py -q`
Expected: PASS

- [ ] **Step 5: `validate.check_bets` を `BT.build(..., rule=BT.rule_for(date))` にし、`live.py` のコメントを直す。**
Run: `cd scraper && python validate.py --date 20261211`（今日の予想が単複のまま通る）
Expected: `... 0 with errors`（発走20分前を過ぎたものは見ないので、エラーがあれば前からのもの）

- [ ] **Step 6: Commit** `git commit -m "買い目：12/12からワイド◎-〇の1点（AIと人気の見立てが割れたら買わない）"`

### Task 2: 比べる型と比べる基準

**Files:**
- Modify: `site/strategy.py`（`TANPUKU_TMPL` の名前、新しい型の行、`NOW_KEYS`・`_now_rule`・`GROUPS` の説明、`_order`）
- Modify: `site/sitekit.py:102-125`（`favorite_baseline`）
- Modify: `site/build.py`（`baseline_section`）
- Modify: `tests/test_sitekit.py`、`tests/site_smoke.py:291-298`

**Interfaces:**
- Consumes: Task 1 の `build(..., rule=...)`、`is_split`
- Produces: `favorite_baseline(rows)` の各区分に `"wide": float`（1・2番人気のワイドの回収率%）を足す。`stake` が 0 の行は数えない。rows の `pop` から2番人気も読む。

- [ ] **Step 1: テストを書く**：`tests/test_sitekit.py` に
  - `test_favorite_baseline_wide_and_bought_only`：pop {1:1, 2:2, 3:3}、ワイド "1-2" 230円 の行（stake 100）と、stake 0 の行 → `b["all"]["n"] == 1` かつ `b["all"]["wide"] == 230.0`
  - 今の3つのテストに `"wide"` を足す（ワイドの払戻が無ければ 0.0）
- [ ] **Step 2: 失敗を確かめる** Run: `python -m pytest tests/test_sitekit.py -q -k favorite` Expected: FAIL
- [ ] **Step 3: 実装**
  - `favorite_baseline`：`stake` 0 の行を飛ばし、`pop` が2の馬番とのワイドの払戻を足す。
  - `strategy.py`：「基本の買い方」の先頭を `WIDE_TMPL = "基本の買い方（12/12から）：ワイド◎-〇の1点（AIと人気の見立てが割れたレースは買わない）"`（`build(q, race)` の既定）にし、`TANPUKU_TMPL` は「前の買い方（11/11〜12/11）：◎の単複1点」として `rule="tanpuku"` で計算。`NOW_KEYS` の先頭を「今の型：ワイド◎-〇（割れたら買わない）」、足す行は「全レースでワイド◎-〇」「割れたレースだけのワイド◎-〇（買っていない）」「前の型：◎の単複（人気で切替）」。
  - `baseline_section`：題「比べる基準：人気どおりに買うなら」、表に「1・2番人気のワイド」の列（このサイトの買い目の右）。判定の文は、3つの基準のうち最も高いものと比べる。注記に「ワイドは売上の2割強が差し引かれる」旨（ワイド・馬連は単勝・複勝より差し引きが大きい）を1文。
  - `site_smoke.check_strategy_baseline`：見る語に「1・2番人気のワイド」を足す。
- [ ] **Step 4: 通るのを確かめる** Run: `python -m pytest tests/test_sitekit.py -q` Expected: PASS
- [ ] **Step 5: Commit** `git commit -m "買い方別：新しい型と、1・2番人気のワイドとの比較"`

### Task 3: サイトの説明文

**Files:**
- Modify: `site/build.py`：`GENSEN_FROM` を `strategy._BT.WIDE_FROM` に（`RULE_FROM` はこれに従う）。`GLOSSARY` の gensen・tanpuku と新しい語 `("wareta", "AIと人気が割れたレース", …)`。`gensen_stats`・`gensen_day` の説明、成績ページの「今のルール」と厳選の説明、`ABOUT`（印・自信度・買い目）、`pre_odds_notice`、AI向けの説明文（「このサイトの買い目は、2026年11月11日から…」）、`ref_combos`、`SITE_CHANGES` に 2026-12-11 の1件。
- Modify: `site/glossdata.py:741, 1301-1304`、`site/monthly.py:100`、`site/keisan.py:440`
- Modify: `tests/site_smoke.py`：`check_kaime_rule` を足して `CHECKS` に入れる

**Interfaces:**
- Consumes: `bets.RULE_SHORT`・`bets.SPLIT_NOTE`・`bets.WIDE_FROM`・`bets.is_split`（`site/build.py` では `strategy._BT`）

- [ ] **Step 1: 点検を書く**：`check_kaime_rule(site)`
  - `about/index.html`（予想の方法）と `glossary/index.html` に「ワイド◎-〇」がある
  - `about/`・`results/`・`strategy/`・`index.html`・`llms.txt` に「買い目は◎の単勝か複勝」「◎の単勝か複勝の1点」「◎の単勝か複勝1点」が、「11月11日」「12月11日」を含む文の外で出てこない
- [ ] **Step 2: 書き換える前に失敗を確かめる** Run: `cd site && python build.py >/dev/null && cd .. && python tests/site_smoke.py _site | tail -3` Expected: `check_kaime_rule` の NG が出る
- [ ] **Step 3: 文を書き換える**（決まった言い方を使い、11/11〜12/11 は「◎の単勝か複勝の1点だった」と経緯として書く。`ref_combos` は設計の 11 のとおり：買い目と同じ組み合わせは出さない、割れたレースではワイド◎-〇も出す、注記は「このサイトの買い目ではなく、成績にも数えない」）
- [ ] **Step 4: 通るのを確かめる** Run: 同じ組み立てと点検 Expected: NG 0（ほかの点検も今までどおり）
- [ ] **Step 5: Commit** `git commit -m "サイトの説明：買い目はワイド◎-〇の1点（12/12から）"`

### Task 4: SNS・全頭くん・記事を作る側

**Files:**
- Modify: `scraper/social.py:416, 502`（厳選の投稿と画像の小見出し：`RULE_SHORT` を使う）
- Modify: `worker/src/index.js:142`（「買い目は◎の1点だけで…」の文 → 新しい決まりと、12/11 までは単複だった旨）
- Modify: `scraper/article_gen.py:187`（`date >= bets.WIDE_FROM` の分岐を先頭に足す）
- Modify: `scraper/graded_cols.py:494`（`use` の最初の文を新しい決まりに。リンクは `/column/umaren-umatan-wide/`）

- [ ] **Step 1:** 文を書き換える
- [ ] **Step 2: 確かめる** Run: `python -m pytest tests -q -k "social or graded or article" ; node --check worker/src/index.js` Expected: PASS・構文エラーなし
- [ ] **Step 3: Commit** `git commit -m "SNS・全頭くん・記事の買い目の説明をワイドに"`

### Task 5: コラム

**Files:**
- Modify: `columns/` の12本（ai-keiba-yosou-ataru・baken-tensu-keisan・banei-yosou・jishindo・kitaichi-kai・nibanninki・sanrenpuku-formation・torigami・umaren-umatan-wide・tansho-fukusho・yosou-ataranai・yosou-page-mikata）
- Modify: `series:` のある記事のうち、今の買い方として「◎の単勝か複勝」を書いている文（gdata の定型文、aki-g1-2026・aki-g1-areru-hikaku・mile-ninki-waku など）。jbc2026-ai・jc2026-ai-yosou は直さない。

- [ ] **Step 1:** 12本の「このサイトの買い目」の文を新しい決まりにし、経緯（11/11〜12/11 は◎の単複）を残す。各ファイルの `updated:` を 2026-12-11 にする。
- [ ] **Step 2:** `series:` 記事の定型文を置き換える（`grep -l "1レースにつき◎の単勝か複勝を1点だけ買う"` などで対象を出し、その文だけ置き換える）。
- [ ] **Step 3: 確かめる** Run: `grep -rln "1レースにつき◎の単勝か複勝を1点だけ買う\|このサイトの買い目は◎の単勝か複勝" columns/ | xargs -r grep -L "^auto: true"` Expected: jbc2026-ai・jc2026-ai-yosou 以外は出ない。組み立てと点検が通る。
- [ ] **Step 4: Commit** `git commit -m "コラム：このサイトの買い目の説明をワイドに"`

### Task 6: PREDICT.md と更新履歴

**Files:**
- Modify: `PREDICT.md:55-57`（買い目の決まり）、「使わない」の券種、調整履歴に 2026-12-11 の1段落（設計の数字）
- Modify: `data/rule_changes.json`（2026-12-11 の1件。決まった言い方と「なぜ」を、初めての人に分かる2〜3文で）

- [ ] **Step 1:** 書く
- [ ] **Step 2: 確かめる** Run: `python -c "import json;json.load(open('data/rule_changes.json'))"` Expected: エラーなし
- [ ] **Step 3: Commit** `git commit -m "PREDICT.md と更新履歴：買い目をワイド◎-〇の1点に"`

### Task 7: 通しの確認・公開・定期タスク

- [ ] **Step 1:** `python -m pytest tests -q` → 全部 PASS（前から失敗している league のテストは対象外）
- [ ] **Step 2:** `cd site && python build.py && cd .. && python tests/site_smoke.py _site` → NG 0
- [ ] **Step 3:** `/strategy/`・`/about/`・レースページ（12/10 の割れたレースと割れていないレースを1つずつ）を組み立てた HTML で目で確かめる
- [ ] **Step 4:** 最新の main に載せ直し（`git fetch --depth=50 origin main` → rebase）、PR を作ってマージ。公開の処理（pages・worker）が成功したことと、本番の `/about/`・`/strategy/` に新しい文が出ていることを確かめる
- [ ] **Step 5:** 定期タスク「競馬AI：週次の成績振り返りと予想ルールの見直し」（trig_01NsSw2EHYbfgmKrKDJgnE6U）の指示を、設計の「週次の見直し」のとおりに書き換える
- [ ] **Step 6:** プロジェクトの資料 `claude/site-kaizen-log.md` に公開の記録を1件足す
