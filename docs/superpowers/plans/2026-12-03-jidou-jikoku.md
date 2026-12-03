# 自動処理を時刻どおりに動かす（改善8件の1） Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 遅れている3つの処理（枠順 waku・登録馬 entries・重賞の更新 graded）を、時刻どおりに動く1日5回のデータ取得の後ろに続けて起動し、サイトの「枠順はいつ・予想はいつ」の案内をJRAの発表の型に合わせる。

**Architecture:** `scripts/daily_chain.sh <phase>` が「この回のあとに起動するワークフロー」を1行ずつ出し、daily.yml の新しいジョブ `chain` が `gh workflow run` で起動する。案内の言い方は site/weekly.py の `_waku_kind` を1か所の決まりにして、`_waku_when`・`_hub_days`・`publish_when` がそれを使う。

**Tech Stack:** bash、GitHub Actions、Python 3（標準ライブラリ＋PyYAML はテストだけ）、pytest。

**Spec:** docs/superpowers/specs/2026-12-03-kaizen-8-design.md（「設計 1. 自動処理の時刻」）

## Global Constraints
- GitHubの時刻指定（schedule）は消さない（予備）。
- 続けて起動するのは `github.event_name == 'workflow_dispatch'` かつ `inputs.date == ''` のときだけ。
- JRAの案内（https://www.jra.go.jp/faq/pop02/2_2.html、2026-12-03確認）にあるレースだけ、時刻を言い切る。
- 読者に見える文は、専門用語を使わない日本語。
- `publish_when(d)`（slug なし）の結果は今と変えない。

## Review Focus
- 祝日・年末年始の変則日程（火曜のホープフルS 2027 など）：`_waku_kind` は土日以外のレースで空を返し、言い切らない → Task 2 のテスト `test_weekday_race_says_nothing`
- 木曜を過ぎても予想が無いとき：`publish_when`・`_hub_days` は「今日の昼〜」に寄せる → Task 2 `test_thursday_passed_falls_back_to_today`
- 起動先のファイル名・入力名の書き間違い：存在と入力名をテストで確かめる → Task 1 `test_every_chained_workflow_can_be_started_by_hand`
- 予備の回（schedule）で二重に起動しない → Task 1 `test_chain_runs_only_for_punctual_starts`
- 待ちの取り合い（同じ concurrency グループに3つ）→ Task 1 `test_draw_fetch_has_its_own_queue`

---

### Task 1: 続けて起動する仕組み（daily_chain.sh と daily.yml の chain）

**Files:**
- Create: `scripts/daily_chain.sh`
- Create: `tests/test_daily_chain.py`
- Modify: `.github/workflows/daily.yml`（ジョブ `chain` を足す。冒頭のコメント）
- Modify: `.github/workflows/waku.yml`（concurrency を `waku` に。冒頭のコメント）
- Modify: `.github/workflows/entries.yml`・`.github/workflows/graded.yml`（冒頭のコメントだけ）

**Interfaces:**
- Produces: `bash scripts/daily_chain.sh <phase>` → 標準出力に1行1件 `<workflow file>[ key=value ...]`。
  morn: なし／noon: `waku.yml`／mid: `waku.yml`・`entries.yml`／eve: `waku.yml`／night: `waku.yml`・`graded.yml mode=all`。
  5種類以外は終了コード1。

- [ ] **Step 1: 失敗するテストを書く**（`tests/test_daily_chain.py`）

```python
def chain(phase): ...  # subprocess で scripts/daily_chain.sh を呼び (returncode, [行])
def test_morning_starts_nothing():            assert chain("morn") == (0, [])
def test_noon_and_evening_check_the_draw():   assert chain("noon")[1] == ["waku.yml"] and chain("eve")[1] == ["waku.yml"]
def test_afternoon_also_fetches_entries():    assert chain("mid")[1] == ["waku.yml", "entries.yml"]
def test_night_also_updates_graded():         assert chain("night")[1] == ["waku.yml", "graded.yml mode=all"]
def test_unknown_phase_fails():               assert chain("nite")[0] != 0 and chain("")[0] != 0
def test_every_chained_workflow_can_be_started_by_hand():
    # 5つの phase が出す各行について：.github/workflows/<file> があり、on に workflow_dispatch があり、key=value の key がその inputs にある
def test_chain_runs_only_for_punctual_starts():
    # daily.yml の jobs.chain.if に "github.event_name == 'workflow_dispatch'" と "inputs.date == ''" があり、needs が plan だけで、
    # steps のどれかの run に "scripts/daily_chain.sh" と "gh workflow run" がある
def test_draw_fetch_has_its_own_queue():
    # waku.yml と entries.yml の concurrency.group が違う
```
YAML は `yaml.safe_load`（`on:` は True というキーで読まれるので `doc.get("on") or doc.get(True)`）。

- [ ] **Step 2: 失敗を見る** Run: `python3 -m pytest tests/test_daily_chain.py -q` Expected: FAIL（daily_chain.sh が無い）
- [ ] **Step 3: `scripts/daily_chain.sh` を書く**（`set -eu`、case 文だけ）
- [ ] **Step 4: daily.yml に `chain` を足し、waku.yml の concurrency を `waku` にする**

```yaml
  chain:
    # 時刻どおりに動くこの回の後ろに、GitHubの時刻指定では半日遅れる処理を続けて起動する（scripts/daily_chain.sh）
    needs: plan
    if: ${{ github.event_name == 'workflow_dispatch' && inputs.date == '' }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          sparse-checkout: scripts
      - env:
          GH_TOKEN: ${{ github.token }}
          PHASE: ${{ needs.plan.outputs.phase }}
        run: |
          bash scripts/daily_chain.sh "$PHASE" | while read -r wf args; do
            [ -n "$wf" ] || continue
            f=""; for a in $args; do f="$f -f $a"; done
            gh workflow run "$wf" -R "${{ github.repository }}" --ref main $f || echo "::warning::起動できず: $wf"
          done
```

- [ ] **Step 5: 通るのを見る** Run: `python3 -m pytest tests/test_daily_chain.py tests/test_daily_plan.py -q` Expected: PASS
- [ ] **Step 6: コメントを直してコミット**（daily.yml・waku.yml・entries.yml・graded.yml の冒頭に「本番は daily.yml の chain から。下の schedule は予備」）

### Task 2: 「枠順はいつ・予想はいつ」の案内をJRAの発表の型に合わせる

**Files:**
- Modify: `site/weekly.py`（`_waku_day` の近くと `_hub_days`・`publish_when`、呼び出し側）
- Modify: `site/extra.py:347,353`（`publish_when(d, slug)`）
- Create: `tests/test_waku_plan.py`

**Interfaces:**
- Produces（site/weekly.py）:
  - `WAKU_THU: frozenset[str]`（10レース）、`WAKU_THU_ONCE = frozenset({("hopeful-stakes", "2026")})`、`WAKU_FRI9: frozenset[str]`（12レース）、`ARIMA_DRAW = {"2026": "夜（18時30分ごろ）"}`
  - `_thu(d: str) -> str`：その週の木曜
  - `_waku_kind(slug: str, d: str, g1: bool | None = None) -> str`：`"arima"`／`"thu"`／`"fri9"`／`"fri"`／`""`。g1 が None なら日程（`_sched_of`）の格を見る
  - `_waku_when(slug, d) -> str`：`"12月3日（木）の14時すぎ"`／`"12月24日（木）の夜（18時30分ごろ）の公開抽選"`／`"12月23日（木）の公開抽選"`／`"12月11日（金）の朝"`／`""`
  - `_waku_by(slug, d) -> str`：上に助詞を付けたもの。`"…の14時すぎに"`・`"…の朝に"`・`"…の公開抽選で"`・`"枠順の確定で"`
  - `_hub_days(slug, d, g1) -> dict`：表のとおり
  - `publish_when(d: str, slug: str = "") -> str`

- [ ] **Step 1: 失敗するテストを書く**（`tests/test_waku_plan.py`。`weekly.TODAY` と `weekly.SCHED_BY_SLUG` を入れ替えて戻す）

```python
def test_thursday_numbered_g1():
    # TODAY=20261201
    assert W._waku_when("champions-cup", "20261206") == "12月3日（木）の14時すぎ"
    assert W._hub_days("champions-cup", "20261206", True) == {"出走馬": ("20261203", "14時すぎ"), "枠順": ("20261203", "14時すぎ"), "AI予想": ("20261203", "夕方から")}
    assert W.publish_when("20261206", "champions-cup") == "12月3日（木）の夕方〜12月5日（土）の夜に公開予定"
def test_friday_morning_g1_is_unchanged():
    # TODAY=20261207、日程に hanshin-juvenile-fillies 20261213 G1
    assert W._waku_when("hanshin-juvenile-fillies", "20261213") == "12月11日（金）の朝"
    assert W._hub_days("hanshin-juvenile-fillies", "20261213", True) == {"出走馬": ("20261210", "午後"), "枠順": ("20261211", "朝"), "AI予想": ("20261211", "昼から")}
    assert W.publish_when("20261213", "hanshin-juvenile-fillies") == "12月11日（金）の昼〜12月12日（土）の夜に公開予定"
def test_arima_2026_draw_time_and_other_years():
    # TODAY=20261220
    assert W._waku_when("arima-kinen", "20261227") == "12月24日（木）の夜（18時30分ごろ）の公開抽選"
    assert W._hub_days("arima-kinen", "20261227", True) == {"出走馬": ("20261224", "午後"), "枠順": ("20261224", "夜の抽選"), "AI予想": ("20261224", "夜から")}
    assert W.publish_when("20261227", "arima-kinen") == "12月24日（木）の夜〜12月26日（土）の夜に公開予定"
    assert W._waku_when("arima-kinen", "20271226") == "12月23日（木）の公開抽選"
    assert W._hub_days("arima-kinen", "20271226", True)["枠順"] == ("20271223", "抽選")
def test_hopeful_2026_only():
    assert W._waku_when("hopeful-stakes", "20261226") == "12月24日（木）の14時すぎ"
def test_weekday_race_says_nothing():
    # ホープフルS 2027 は 12/28（火）
    assert W._waku_when("hopeful-stakes", "20271228") == "" and W._hub_days("hopeful-stakes", "20271228", True) == {}
def test_other_weekend_graded():
    # G3（土）：出走馬は木曜の夕方、枠順は書かない
    assert W._hub_days("naruo-kinen", "20261205", False) == {"出走馬": ("20261203", "夕方"), "AI予想": ("20261204", "昼から")}
    assert W._waku_when("naruo-kinen", "20261205") == ""
def test_jump_g1_keeps_friday_morning():
    assert W._hub_days("nakayama-daishogai", "20261226", True)["枠順"] == ("20261225", "朝") and W._hub_days("nakayama-daishogai", "20261226", True)["出走馬"] == ("20261224", "夕方")
def test_thursday_passed_falls_back_to_today():
    # TODAY=20261204（金）で予想がまだ
    assert W.publish_when("20261206", "champions-cup") == "12月4日（金）の昼〜12月5日（土）の夜に公開予定"
    assert W._hub_days("champions-cup", "20261206", True)["AI予想"] == ("20261204", "昼から")
    # TODAY=20261205（土）
    assert W.publish_when("20261206", "champions-cup") == "12月5日（土）の昼〜夜に公開予定"
def test_without_slug_is_as_before():
    # TODAY=20261201
    assert W.publish_when("20261206") == "12月4日（金）の昼〜12月5日（土）の夜に公開予定"
    assert W.publish_when("20261205") == "12月4日（金）の昼〜夜に公開予定"
def test_particles():
    assert W._waku_by("champions-cup", "20261206") == "12月3日（木）の14時すぎに"
    assert W._waku_by("arima-kinen", "20261227") == "12月24日（木）の夜（18時30分ごろ）の公開抽選で"
    assert W._waku_by("naruo-kinen", "20261205") == "枠順の確定で"
```

- [ ] **Step 2: 失敗を見る** Run: `python3 -m pytest tests/test_waku_plan.py -q` Expected: FAIL（`_waku_by` などが無い・値が違う）
- [ ] **Step 3: weekly.py を直す**（上の Interfaces。`_pre` の377行め・`waku_section` の533行め・`hub_top` の「出走馬が決まりました」の文は `_waku_by` を使う）
- [ ] **Step 4: 呼び出し側に slug を渡す**（weekly.py の 180・280・472・530・534・773・815・990・1066・1098・1099・1147 行め付近、extra.py の 347・353）
- [ ] **Step 5: 通るのを見る** Run: `python3 -m pytest tests/test_waku_plan.py tests/test_hub_faq.py tests/test_hub_auto.py tests/test_g1_hub_schedule.py -q` Expected: PASS
- [ ] **Step 6: コミット**

### Task 3: 手順書とコメント

**Files:**
- Modify: `PREDICT.md`（「重賞の早出しの回」の1行）
- Modify: `scraper/jra_waku.py`（冒頭の説明）

- [ ] **Step 1:** PREDICT.md の「重賞の早出しの回」に、木曜の回（15:18・20:18・22:18。3日後まで。馬番が出ている重賞だけ。2026-12-03から）を書き足す。
- [ ] **Step 2:** jra_waku.py の冒頭の「JRAの発表」を設計メモの型どおりに直し、起動の時刻（毎日の昼・午後・夕方・夜のデータ取得のあと＋木曜14:27）を書く。
- [ ] **Step 3:** 全テスト Run: `python3 tests/test_scoring.py && python3 tests/test_social_threads.py && python3 -m pytest -q && node tests/racesim.test.js` Expected: すべて通る
- [ ] **Step 4:** コミット
