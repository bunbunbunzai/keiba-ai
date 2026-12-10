# 年末〜3月の入口を広げる Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** G1以外の重賞にも「過去の結果」を 1 本だけ自動で作り、年の一覧を 2 種類足し、有馬記念の週の表示を先に通しで確かめる。

**Architecture:** 記事を作る 2 つのプログラム（`scraper/graded_cols.py`・`scraper/year_cols.py`）に「どのレース・どの年を書くか」を決める小さな関数を足し、日付は引数で渡して確かめられるようにする。
Google に載せない指定は、記事の頭書きの `google: off` を `site/column.py` が読む（いまの「Googleにだけ載せない」の仕組みに 1 つ足すだけ）。
有馬記念の週は `KEIBA_NOW` で日付を進めて組み立て、`tests/site_smoke.py` と目視で確かめる。

**Tech Stack:** Python 3（標準ライブラリ）、pytest。

**Spec:** `docs/superpowers/specs/2026-12-08-fuyu-iriguchi-design.md`

## Global Constraints

- 予想・買い目・採点・集計のルール、`data/`・`predictions/`・`results_ledger.csv` は変えない。
- いまある G1 の記事と、12月の G2・G3 の記事（11/16 に書いた分）の出力は 1 文字も変えない（`--slug` で作り直したときも同じ）。
- 新しく足すページは Google には載せない（`googlebot` の noindex・サイトマップ外）。Bing への通知（`column.BING_EXTRA`）には入れる。
- いま入口になっている `year2026-g1-kekka` は Google に載せたまま。変えてよいのは「あわせて読みたい」に足す行だけ。
- 数字はすべて `data/graded_hist` の集計から作る。無い数字は作らない。
- 記事の文は、いまの記事と同じ「である」調。仕組みの言葉を使わない。
- `python tests/test_scoring.py` と `python tests/site_smoke.py _site` が通らないと公開されない。どちらも通す。
- 手元の確認：`python -m pytest tests -q`、`KEIBA_NOW=2026-12-08T03:00:00 python site/build.py`、`python tests/site_smoke.py _site`。
- main に入れる（公開する）のは、運営者の確認のあと。

## Review Focus

1. 年が明けた直後（1/2）：去年の12月のレースを拾わない・金杯を 2027 年の 1 本として扱う・再来年の一覧が無くても落ちない → Task 1 `test_window_just_after_new_year`
2. 過去の開催が 6 回未満のレース（小倉牝馬S。2025年にできた）：窓に入っても書かない → Task 1 `test_short_history_is_skipped`
3. 格付けが後から変わるレース（根岸S・オーシャンS は 2027 年の G2 昇格を申請中）：書いたあとに格が変わったら、古い「（G3）」を残さず書き直す → Task 1 `test_rewrites_when_grade_changed`
4. 同着のレース（1 着が 2 頭・払戻が複数）：年の一覧の表が崩れず、2 頭とも載る → Task 2 `test_juusho_dead_heat`
5. `google: off` のページがサイトマップに入らず、もとからある `year2026-g1-kekka` は隠れない → Task 3 `check_new_lists`（`tests/site_smoke.py`）

---

### Task 1: G1以外は「過去の結果」だけを書く・年をまたぐレースを拾う（graded_cols）

**Files:**
- Modify: `scraper/graded_cols.py`（`Race`・`links`・`kako10`・`main`、関数を 2 つ追加）
- Test: `tests/test_gdata_kekka_only.py`（新規）

**Interfaces:**
- Produces:
  - `graded_cols.ONLY: tuple[str, ...] = ("kako-kekka",)`
  - `graded_cols.targets(K: dict, today: str, days: int, slugs: list[str] | None = None, year: int | None = None) -> list[tuple[str, int, tuple[str, ...]]]`
    — `today` は `YYYYMMDD`。返すのは `(slug, 年, 書く記事の種類)` をレースの日付順（同じ日は slug 順）。
    `slugs` が無いとき：`today` の年と翌年の一覧から、`today` 〜 `today + days` 日のレース。G1・J・G1 は `tuple(KINDS)`、ほかは `ONLY`。`abbr:` で始まる slug は入れない。
    `slugs` があるとき（いまの `--slug` と同じ動き）：その slug の `year`（無ければ `today` の年）の分を、`tuple(KINDS)` で。
  - `graded_cols.kinds_on_disk(slug: str, year: int, cols: Path | None = None) -> set[str]` — `cols`（無ければ `COLS`）にある、その年の頭書き（`year:`）を持つ記事の種類。
  - `Race.kinds: set[str] | None` — `None`（既定）はいまと同じ。集合のときは、`links()` がその種類の記事にだけリンクし、`kako10()` はほかの種類が 1 つも無ければ「人気や枠、年齢ごとの成績は次の記事にまとめている。」の文を書かない。
  - `main()` の引数に `--today YYYYMMDD`（既定は今日）と `--year`（`--slug` と一緒に使う）。

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_gdata_kekka_only.py`（`tests/test_hub_auto.py` と同じく、リポジトリの `data/graded_hist` を読み、日付は引数で固定する）：

```python
ALL = tuple(G.KINDS)


def test_window_g1_all_kinds_others_only_kekka():
    got = {s: (y, k) for s, y, k in G.targets(K(), "20261208", 35)}
    for s in ("hanshin-juvenile-fillies", "asahi-hai-fs", "hopeful-stakes", "nakayama-daishogai", "arima-kinen"):
        assert got[s] == (2026, ALL), s
    for s in ("chunichi-shimbun-hai", "capella-stakes", "turquoise-stakes", "hanshin-cup"):
        assert got[s] == (2026, G.ONLY), s
    for s in ("kyoto-kimpai", "nakayama-kimpai", "fairy-stakes", "shinzan-kinen"):
        assert got[s] == (2027, G.ONLY), s
    for s in ("keisei-hai", "nikkei-shinshun-hai", "japan-cup", "february-stakes"):
        assert s not in got, s
    assert len(got) == 13


def test_order_is_by_race_date():
    t = G.targets(K(), "20261208", 35)
    dates = [K()[s][y]["date"] for s, y, _ in t]
    assert dates == sorted(dates)


def test_window_just_after_new_year():
    got = {s: (y, k) for s, y, k in G.targets(K(), "20270102", 35)}
    assert got["nakayama-kimpai"] == (2027, G.ONLY) and got["negishi-stakes"] == (2027, G.ONLY)
    assert all(y == 2027 for y, _ in got.values())
    assert "arima-kinen" not in got and "hanshin-cup" not in got


def test_slug_mode_is_unchanged():
    assert G.targets(K(), "20261208", 35, slugs=["fukushima-kinen"]) == [("fukushima-kinen", 2026, ALL)]
    assert G.targets(K(), "20261208", 35, slugs=["nakayama-kimpai"], year=2027) == [("nakayama-kimpai", 2027, ALL)]
    assert G.targets(K(), "20261208", 35, slugs=["no-such-race"]) == []


def test_next_year_race_counts_this_years_run_as_past():
    rc = G.Race("nakayama-kimpai", K()["nakayama-kimpai"], 2027)
    assert rc.now["date"] == "20270104" and rc.ys[0] == 2026 and rc.n == 20 and rc.span == "2007〜2026年"


def test_kekka_only_page_links_nothing_that_is_not_written():
    rc = G.Race("nakayama-kimpai", K()["nakayama-kimpai"], 2027)
    rc.kinds = set(G.ONLY)
    md = G.kako10(rc)
    assert "year: 2027" in md and "race_date: 20270104" in md and "kind: kako-kekka" in md
    assert "## 2027年に向けて" in md
    assert "2027年の中山金杯（G3）は1月4日（月）、中山競馬場の芝2000mで行われる（4歳以上）。" in md
    for k in ("ninki-waku", "nenrei-kishu", "jinx", "zenso"):
        assert f"/column/nakayama-kimpai-{k}/" not in md, k
    assert "次の記事にまとめている" not in md


def test_kekka_only_keeps_links_to_pages_on_disk(tmp_path):
    assert G.kinds_on_disk("keihan-hai", 2026) >= {"kako-kekka", "ninki-waku", "nenrei-kishu"}
    assert G.kinds_on_disk("keihan-hai", 2025) == set() and G.kinds_on_disk("nakayama-kimpai", 2027, tmp_path) == set()
    rc = G.Race("keihan-hai", K()["keihan-hai"], 2026)
    rc.kinds = set(G.ONLY) | G.kinds_on_disk("keihan-hai", 2026)
    md = G.kako10(rc)
    assert "/column/keihan-hai-ninki-waku/" in md and "次の記事にまとめている" in md


def test_legacy_output_is_unchanged():
    # いまの決まりで書いたファイルと、同じ年で作り直したもの（kinds は既定の None）が、日付の行を除いて同じ
    for slug in ("hanshin-juvenile-fillies", "capella-stakes"):
        f = G.COLS / f"{slug}-kako-kekka.md"
        if G.front_year(f) != 2026:
            continue
        assert strip_date(G.kako10(G.Race(slug, K()[slug], 2026))) == strip_date(f.read_text(encoding="utf-8")), slug


def test_main_dry_run(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["graded_cols.py", "--days", "35", "--today", "20261208", "--dry"])
    G.main()
    out = capsys.readouterr().out
    for s in ("nakayama-kimpai", "kyoto-kimpai", "fairy-stakes", "shinzan-kinen", "capella-stakes"):
        assert f"would write {s}-kako-kekka.md" in out, s
        assert f"would write {s}-ninki-waku.md" not in out and f"would write {s}-jinx.md" not in out, s
    assert "would write arima-kinen-kako-kekka.md" in out and "would write arima-kinen-ninki-waku.md" in out


def test_short_history_is_skipped(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["graded_cols.py", "--days", "35", "--today", "20261220", "--dry"])
    G.main()
    out = capsys.readouterr().out
    assert "would write kokura-himba-stakes" not in out and "would write keisei-hai-kako-kekka.md" in out


def test_rewrites_when_grade_changed(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(G, "COLS", tmp_path)
    argv = ["graded_cols.py", "--days", "35", "--today", "20270102"]
    monkeypatch.setattr(sys, "argv", argv)
    G.main()
    f = tmp_path / "negishi-stakes-kako-kekka.md"
    assert "（G3）" in f.read_text(encoding="utf-8")
    capsys.readouterr()
    G.main()                                   # 同じ格のままなら書き直さない
    assert "wrote negishi-stakes-kako-kekka.md" not in capsys.readouterr().out
    monkeypatch.setitem(K()["negishi-stakes"][2027], "grade", "G2")
    monkeypatch.setattr(G, "load_all", lambda: ALL_())   # main が同じ一覧（格を書き換えたもの）を読むように
    G.main()
    t = f.read_text(encoding="utf-8")
    assert "（G2）" in t and "（G3）" not in t
```

ファイルの頭は `test_hub_auto.py` にならう：`ALL_()` は `G.load_all()` を一度だけ読んだもの、`K()` はそれを `G.keyed()` したもの（`G._init_names()`・`G.build_prior()` も一度だけ）。`strip_date(t)` は頭書きの `date:` の行を 1 つ消す。

- [ ] **Step 2: 失敗を確かめる**

Run: `python -m pytest tests/test_gdata_kekka_only.py -q`
Expected: FAIL（`AttributeError: module 'graded_cols' has no attribute 'targets'` など）

- [ ] **Step 3: `ONLY`・`targets()`・`kinds_on_disk()` を足し、`Race.kinds`・`links()`・`kako10()`・`main()` を直す**

- `Race.__init__` の最後に `self.kinds = None`。
- `links(rc, me)`：`rc.kinds` が集合のときは、その中の種類だけを並べる（レースガイドへのリンクはいまのまま）。
- `kako10(rc)`：`rc.kinds` が `None`、または「過去の結果」以外の種類を含むときは、いまと同じ文。含まないときは「人気や枠、年齢ごとの成績は次の記事にまとめている。」を書かず、`links()` が空ならリンクの段落も書かない（「## 〇年に向けて」と `this_year()` の文は残す。レース後の読み替え `column.kekka_after` がこの形を使う）。
- `main()`：`targets()` の順に回す。`ONLY` のレースは `rc.kinds = set(ONLY) | kinds_on_disk(slug, 年)` にしてから書く。
  その年の分がもうあるときは書かない、はいまのまま。ただし `ONLY` のレースは、ファイルの頭書き（`description:`）に `（{rc.grade()}）` が無ければ書き直す（格付けが変わったとき）。
  「skip（G1以外は自動で書かない）」の行は消す。`year not in all_` のときに終わるのはいまのまま（`today` の年で見る）。

- [ ] **Step 4: 通ることを確かめる**

Run: `python -m pytest tests/test_gdata_kekka_only.py tests/test_hub_auto.py tests/test_kekka_page.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scraper/graded_cols.py tests/test_gdata_kekka_only.py
git commit -m "graded_cols: G1以外の重賞は「過去の結果」だけを自動で書く。年をまたぐレースも拾う"
```

---

### Task 2: 年の一覧（重賞の全結果・終わった年のG1）と、Googleに載せない指定

**Files:**
- Modify: `scraper/year_cols.py`（`juusho()` を追加、`g1()`・`write()`・`main()`）
- Modify: `site/column.py`（`_hidden_flag()` を追加、`hide` の式、`FEATURE_SERIES` に 1 行）
- Modify: `site/build.py:3455`（`llms.txt` に載せる series に `g1nen` を足す）
- Test: `tests/test_year_lists.py`（新規）

**Interfaces:**
- Produces:
  - `year_cols.PAST: tuple[int, ...] = (2025, 2024, 2023)` — 終わった年の一覧を作る年。
  - `year_cols.GOOGLE_OFF: bool = True` — 新しく足す一覧（`juusho-kekka` と終わった年の一覧）の頭書きに `google: off` を書くか。Google に載せるときは、ここを False にして作り直す（切り替えはこの 1 か所）。
  - `year_cols.juusho(year: int, rs: list[dict], sched: list[dict]) -> tuple[dict, str]` — 頭書きは `series: year{year}`・`order: 2`・`google: off`。slug は `juusho-kekka`。
    題名は `{year}年のJRA重賞 全レース結果一覧（G1・G2・G3）｜勝ち馬・人気・騎手・配当（{asof}時点）`（その年の重賞が全部終わったら「（…時点）」を付けない）。
    本文：月ごとの見出し（`## 1月の重賞`…）の下に表（日付・レース（格）・勝ち馬（人気）・2着・3着・勝ち馬の騎手・単勝・3連単）。平地だけ。日付は `md()` の形（`1/4`）。続けて `## 障害の重賞`、`## これから行われる重賞`（あれば。日付は `jp()` の形＝`12月13日（日）`、G1 の一覧と同じ 3 列）、`## まとめ`、`## あわせて読みたい`、`## 出典`。
  - `year_cols.g1(year, rs, sched, closed: bool = False, years: tuple[int, ...] = ())` — `closed=True` は終わった年：題名に「（…時点）」を付けない、「これから行われるG1」と「年の途中の集計なので」を書かない、頭書きは `series: g1nen`・`order: {PAST での順番 + 1}`・`google: off`、「あわせて読みたい」は `years` のうち自分以外の年の一覧へのリンクだけ。
    `closed=False`（今年）は、「あわせて読みたい」に `[{year}年の重賞（G1・G2・G3）の全結果](/column/year{year}-juusho-kekka/)` と、`years` の過去の年の一覧へのリンク 1 行を足す。ほかは 1 文字も変えない。頭書きに `google` は付けない。
  - `year_cols.write(year, slug, fm, body, today, first_date: str = FIRST_DATE) -> bool` — 新しいファイルの `date` は `first_date`。頭書きに `google` があれば書く。
  - `main()`：`--closed` を付けると、その年（`PAST` に無ければ何も書かずに終わる）の `year{年}-g1-kekka.md` だけを書く。付けないとき（毎日の回）は、いまの 9 本に `juusho-kekka` を足す。新しいファイルの `date` は今日。
  - `column._hidden_flag(c: dict) -> bool` — 頭書きが `google: off` のとき True。`hide` は `c["draft"] or _hidden_gdata(c) or _hidden_hub(c) or _hidden_flag(c)`。
  - `column.FEATURE_SERIES` に `("g1nen", "年ごとのG1 全レース結果", "終わった年のJRAのG1全レースの結果を、1年1本にまとめている。勝ち馬・2着・3着・人気・騎手・配当。")`（`year2026` の次）。

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_year_lists.py`：

```python
ROW = re.compile(r"^\| \d{1,2}/\d{1,2} \|", re.M)
SCHED = Y.load(2026)
RS = Y.done(SCHED)


def test_juusho_lists_every_finished_graded_race():
    fm, body = Y.juusho(2026, RS, SCHED)
    assert (fm["series"], fm["order"], fm["google"]) == ("year2026", 2, "off")
    assert fm["title"].startswith("2026年のJRA重賞 全レース結果一覧（G1・G2・G3）｜勝ち馬・人気・騎手・配当")
    assert len(ROW.findall(body)) == len(RS)
    for r in RS:
        assert Y.name(r) in body, Y.name(r)
    assert ("## これから行われる重賞" in body) == (len(RS) < len(SCHED))
    assert ("時点" in fm["title"]) == (len(RS) < len(SCHED))
    assert "## 1月の重賞" in body and "## 障害の重賞" in body and "/column/year2026-g1-kekka/" in body


def test_juusho_dead_heat():
    r = {"date": "20260104", "name": "テスト杯", "abbr": "テスト杯", "grade": "G3", "venue": "中山", "surface": "芝", "distance": 2000,
         "rows": [{"fin": 1, "name": "アオ", "pop": 2, "jockey": "甲"}, {"fin": 1, "name": "アカ", "pop": 5, "jockey": "乙"},
                  {"fin": 3, "name": "キ", "pop": 1, "jockey": "丙"}],
         "pay": {"単勝": [["3", 250, 2], ["7", 610, 5]], "3連単": [["3-7-1", 84350, 300], ["7-3-1", 65720, 250]]}}
    _, body = Y.juusho(2026, [r], [r])
    line = next(ln for ln in body.splitlines() if "テスト杯" in ln)
    assert "アオ（2）・アカ（5）（同着）" in line and "甲・乙" in line
    assert "3→7→1：84,350円／7→3→1：65,720円" in line
    assert line.count("|") == 9          # 8 列のまま


def test_closed_year_g1_page():
    sched = Y.load(2025)
    fm, body = Y.g1(2025, Y.done(sched), sched, closed=True, years=(2026,) + Y.PAST)
    assert fm["title"] == "2025年のJRA G1 全レース結果一覧｜勝ち馬・人気・騎手・配当"
    assert (fm["series"], fm["order"], fm["google"]) == ("g1nen", 1, "off")
    head = fm["title"] + fm["description"] + fm["lead"]
    assert "時点" not in head and "までに" not in head
    assert "これから行われるG1" not in body and "年の途中" not in body
    assert len(ROW.findall(body)) == 26   # G1 24 ＋ 障害のG1 2
    for y in (2026, 2024, 2023):
        assert f"/column/year{y}-g1-kekka/" in body
    for dead in ("/column/year2025-", "arima2026-guide"):
        assert dead not in body, dead


def test_current_year_g1_page_gains_links_only():
    old_fm, old = Y.g1(2026, RS, SCHED)
    fm, body = Y.g1(2026, RS, SCHED, years=(2026,) + Y.PAST)
    assert fm == old_fm and "google" not in fm
    added = [ln for ln in body.splitlines() if ln not in old.splitlines()]
    assert len(added) == 1 and all(f"/column/year{y}-g1-kekka/" in added[0] for y in Y.PAST)
    assert "/column/year2026-juusho-kekka/" in old     # 重賞の全結果へのリンクは、years が無くても付く


def test_write_keeps_google_flag_and_first_date(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "COLS", tmp_path)
    fm = {"title": "t", "description": "d", "lead": "l", "order": 2, "series": "year2026", "hero": "g-turf-winter", "google": "off"}
    assert Y.write(2026, "juusho-kekka", fm, "本文\n", "2026-12-08", first_date="2026-12-08")
    t = (tmp_path / "year2026-juusho-kekka.md").read_text(encoding="utf-8")
    assert "\ngoogle: off\n" in t and "\ndate: 2026-12-08\n" in t and "updated:" not in t


def test_hidden_flag():
    assert column._hidden_flag({"google": "off"}) and column._hidden_flag({"google": " OFF "})
    assert not column._hidden_flag({}) and not column._hidden_flag({"google": "on"})
    assert any(sid == "g1nen" for sid, _, _ in column.FEATURE_SERIES)
```

- [ ] **Step 2: 失敗を確かめる**

Run: `python -m pytest tests/test_year_lists.py -q`
Expected: FAIL（`AttributeError: module 'year_cols' has no attribute 'juusho'` など）

- [ ] **Step 3: 上の Interfaces のとおりに実装する**

`juusho()` の「まとめ」は 3 行：終わったレースの数（G1・G2・G3 それぞれ）、1番人気が勝ったレースの数、3連単の最高配当（レース名と金額）。「あわせて読みたい」は G1 の一覧・高配当ランキング・騎手ランキングへのリンク。
`g1()` の `closed=True` の前文は「{year}年のJRAのG1は全{n}レース。1番人気の勝ちは{p1w}レース。」で始め、2勝以上した馬と 3連単の最高配当の文はいまと同じ。注意書きは「> 数字はJRA公式の成績から集計した。馬券は20歳から購入できる。」。

- [ ] **Step 4: 通ることを確かめる**

Run: `python -m pytest tests/test_year_lists.py tests/test_year_cols.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scraper/year_cols.py site/column.py site/build.py tests/test_year_lists.py
git commit -m "年の一覧：重賞の全結果と、終わった年のG1の一覧。google: off の記事はGoogleにだけ載せない"
```

---

### Task 3: 記事を作り、組み立てたサイトで確かめる

**Files:**
- Create（プログラムが書く）: `columns/{nakayama-kimpai,kyoto-kimpai,fairy-stakes,shinzan-kinen}-kako-kekka.md`、`columns/year2026-juusho-kekka.md`、`columns/year{2025,2024,2023}-g1-kekka.md`
- Modify（プログラムが書く）: `columns/year2026-g1-kekka.md`（リンクの行だけ）
- Modify: `tests/site_smoke.py`（`check_new_lists` を追加して `CHECKS` に入れる）

**Interfaces:**
- Consumes: Task 1 の `main()`、Task 2 の `main()`（`--closed`）と `column._hidden_flag`
- Produces: `site_smoke.check_new_lists(site: Path) -> list[str]`

- [ ] **Step 1: 点検を足す（先に失敗させる）**

`check_new_lists`：`column/year2026-juusho-kekka/index.html` と `column/year{2025,2024,2023}-g1-kekka/index.html` があり、`GOOGLE_NOINDEX` を含み、サイトマップに無いこと。
`column/year2026-g1-kekka/index.html` は `GOOGLE_NOINDEX` を含まず、サイトマップにあること。
`column/` の下の `*-kako-kekka/index.html` のうち G1 以外のレースの分（`GOOGLE_NOINDEX` を含むページ）が、同じレースの `-ninki-waku/`・`-nenrei-kishu/`・`-jinx/`・`-zenso/` のうち無いページへリンクしていないこと。

Run: `python tests/site_smoke.py /home/claude/work/site_base`（直す前に組み立てたサイト）
Expected: `check_new_lists` だけが失敗（新しいページが無い）

- [ ] **Step 2: 記事を作る**

```bash
cd scraper
python graded_cols.py --days 35
python year_cols.py
for y in 2025 2024 2023; do python year_cols.py --year $y --closed; done
```
Expected: `wrote` が 4 本（金杯 2 つ・フェアリーS・シンザン記念の `-kako-kekka.md`）、`year2026-juusho-kekka.md`・`year2026-g1-kekka.md`、`year2025〜2023-g1-kekka.md`。ほかのファイルは変わらない（`git status` で確かめる）。

- [ ] **Step 3: 組み立てて点検する**

Run: `KEIBA_NOW=2026-12-08T03:00:00 python site/build.py && python tests/site_smoke.py _site && python -m pytest tests -q`
Expected: 25/25 ok、pytest は全部通る

- [ ] **Step 4: 直す前のサイトと比べる**

`diff -rq /home/claude/work/site_base _site` で、変わったファイルが次のものだけであることを確かめる：新しい 8 ページ、`column/year2026-g1-kekka/`、コラムの一覧と関連記事の並びが変わるページ、`llms.txt`・`feed.xml`・`indexnow-state.json`・`build-stats.json` など一覧のファイル。レースのページ・成績のページが変わっていたら原因を調べる。
新しい 8 ページは本文を読んで、表の数字を `data/graded_hist` と 3 か所ずつ突き合わせる。

- [ ] **Step 5: Commit**

```bash
git add columns tests/site_smoke.py
git commit -m "金杯・フェアリーS・シンザン記念の「過去の結果」と、年の一覧 4 本を追加"
```

---

### Task 4: 有馬記念の週の通し確認

**Files:**
- Create: `docs/superpowers/plans/2026-12-08-arima-week-check.md`（確かめた結果の記録）
- Modify: 見つけた不具合しだい（表示の不具合は直す。予想・採点に関わるものは直さず記録して運営者に報告）

- [ ] **Step 1: 日付を進めて組み立てる**

次の 6 つの時刻それぞれで `KEIBA_NOW=<時刻> python site/build.py` → `python tests/site_smoke.py _site` を実行し、終了コードと失敗した点検を記録する。

`2026-12-24T19:30:00`（枠順の公開抽選のあと）、`2026-12-26T09:00:00`（中山大障害・ホープフルS の朝）、`2026-12-27T09:00:00`（有馬記念の朝）、`2026-12-27T17:00:00`（レースのあと）、`2026-12-28T09:00:00`、`2026-12-29T09:00:00`（東京大賞典の朝）

- [ ] **Step 2: ページを読む**

それぞれの組み立てで、次のページの題名・説明文・最初の画面の文を読み、日付と合っているかを確かめる（まだ無いデータ＝枠順・予想・結果が「無い」と正しく出ていればよい。古い日付の言い方や、終わったレースを「これから」と書いているところを探す）：
`/`、`/column/arima2026-guide/`、`/graded/arima-kinen/`、`/column/arima-kinen-kako-kekka/`、`/column/hopeful2026-guide/`、`/column/nakayama-daishogai2026-guide/`、`/column/tokyo-daishoten2026-guide/`、`/column/tokyo-daishoten-kako-kekka/`、`/win5/`、`/weekend/`、`/column/year2026-g1-kekka/`、`/column/nenmatsu-nenshi-keiba2026/`

- [ ] **Step 3: 記録して、直せるものを直す**

見つけたことを `docs/superpowers/plans/2026-12-08-arima-week-check.md` に「時刻・ページ・見えたもの・期待・直したか」で書く。表示の不具合は、先に失敗するテストを書いてから直す。

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-12-08-arima-week-check.md
git commit -m "有馬記念の週の通し確認の記録"
```

---

### Task 5: まとめて確かめ、プルリクエストにする（main には入れない）

- [ ] **Step 1:** `python -m pytest tests -q`、`python tests/test_scoring.py`、`KEIBA_NOW=2026-12-08T03:00:00 python site/build.py && python tests/site_smoke.py _site` を通す。
- [ ] **Step 2:** `git fetch --depth=50 origin main` して最新の main に載せ直し、もう一度 Step 1。
- [ ] **Step 3:** 枝を push してプルリクエストを作る。本文に、変えたこと・自分で決めたこと・確かめたこと・確かめていないことを書く。**マージしない。** 運営者に報告して確認を待つ。
- [ ] **Step 4:** 公開のあと、設計の「確かめ方」（12/22 と 1/12 に GA4 のランディングページで新しいページの入口の回数を見る）を定期タスクとして入れることを、運営者に提案する。
