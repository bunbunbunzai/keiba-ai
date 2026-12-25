"""重賞ショート（tools/short/）：対象の選び方・台本・投稿文・投稿の前の点検・印が変わったときの扱い。ネットにはつながない。

実行: python -m pytest tests/test_short_core.py -q
"""
import copy
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "short"))
import core  # noqa: E402
import run  # noqa: E402
import youtube  # noqa: E402

NAMES = ["アカツキ", "イナズマボーイ", "ウミカゼ", "エトワール", "オオゾラ", "カゼノコ"]
CFG = {"enabled": True, "privacy": "private", "days_ahead": 3, "from_date": "20270104", "max_per_run": 4, "min_sec": 20, "max_sec": 58, "category_id": "17"}


def race(**kw):
    p = {"race_id": "jra_20270104_中山_11", "venue": "中山", "race_no": 11, "_name": "中山金杯", "_date": "20270104", "_grade": "G3",
         "marks": {"◎": 2, "〇": 1, "▲": 4, "△": [3, 5]}, "pace": "逃げ候補は3ウミカゼ。平均ペースとみる。",
         "horses": [{"number": i + 1, "name": n, "comment": "前走を勝った。騎手も良い。"} for i, n in enumerate(NAMES)],
         "_race": {"venue": "中山", "surface": "芝", "distance": 2000, "post_time": "15:45", "horses": [{"number": i + 1, "name": n, "odds": 3.0 + i} for i, n in enumerate(NAMES)]}}
    p.update(kw)
    return p


TRACE = {"calls": [[0.03, "ゲートが開いて、6頭がいっせいにスタート！"], [2.7, "先頭は3番ウミカゼ。2番手に1番アカツキ、3番手5番オオゾラ。"],
                   [12.0, "3〜4コーナー。先頭は3番ウミカゼ、AIの◎2番は4番手。"], [16.0, "最後の直線！3番ウミカゼが先頭、1番アカツキが追う！"],
                   [19.0, "2番イナズマボーイが先頭に立った！"], [22.0, "2番イナズマボーイ、1着でゴール！"], [26.0, "2着は1番アカツキ、3着は3番ウミカゼ。AIの◎2番は1着でした。"]],
         "order": {"top": [2, 1, 3], "honmei": 1}, "end": 27.0}


def by_kind(p=None, trace=None):
    return {x["kind"]: x for x in core.script(p or race(), trace or TRACE)}


# ---- 台本 ----
def test_script_says_only_what_happened():
    k = by_kind()
    assert k["form"]["text"][0] == "先頭は3番ウミカゼ。2番手に1番アカツキ。"   # 「2番手」の2を馬番と取り違えない
    assert "本命の2番は4番手" in k["mid"]["text"][0]
    assert k["win"]["text"][0] == "2番イナズマボーイ、1着でゴール！"
    assert k["tail"]["text"][0] == "2着は1番アカツキ、3着は3番ウミカゼ。AIの本命が勝ちました。"
    lost = copy.deepcopy(TRACE)
    lost["order"] = {"top": [1, 3, 5], "honmei": 6}
    assert by_kind(trace=lost)["tail"]["text"][0].endswith("本命の2番は6着でした。")
    lost["order"] = {"top": [1, 2, 5], "honmei": 2}
    assert by_kind(trace=lost)["tail"]["text"][0] == "2着は本命の2番イナズマボーイ、3着は5番オオゾラ。"


def test_lines_do_not_overlap_and_pace_fills_the_gap():
    s = core.script(race(), TRACE)
    assert [x["kind"] for x in s] == ["start", "form", "pace", "mid", "home", "lead", "win", "tail"]
    assert all(a["until"] <= b["at"] + 1e-9 for a, b in zip(s, s[1:]))
    assert s[2]["text"][1] == "逃げ候補は3番ウミカゼ。"


def test_pick_chooses_the_longest_that_fits():
    x = {"at": 0, "until": 1.0, "text": ["とても長い文なので一秒ではとても読み切れない文です。", "短い。"]}
    assert core.pick(x) == 1
    assert core.pick(x | {"until": 30}) == 0


@pytest.mark.parametrize("text", ["楽天の指数で1位。", "確実に勝てる。", "13・6・15も前につける。", "あ" * 80 + "。", "", "途中で切れた文"])
def test_unsafe_sentences_are_not_used(text):
    assert core.first_sentence(text, 60) == ""


def test_yomi():
    assert core.yomi("◎は中山金杯とデイリー杯2歳Sを勝った") == "本命はなかやまきんぱいとデイリー杯2歳ステークスを勝った"


def test_seed_depends_only_on_the_race():
    assert core.seed_of("jra_20270104_中山_11") == core.seed_of("jra_20270104_中山_11") != core.seed_of("jra_20270104_京都_11")


def test_choose_takes_the_first_run_with_the_pick_in_the_top_two():
    import page
    p = core.load_race("20261220", "jra_20261220_阪神_11")
    a = page.choose(p)
    assert a == page.choose(p) and core.marks_of(p)["◎"][0] in a["top"]
    assert a["seed"] == (core.seed_of(p["race_id"]) + a["tries"] - 1) % 2**32
    assert "3回目" in core.how(3) and len(core.how(12)) <= 29


# ---- 投稿文 ----
def test_post_text():
    p = race()
    assert core.title(p) == "中山金杯2027をAIに走らせてみた【3Dシミュレーション】"
    d = core.description(p, 2)
    assert "中山金杯2027（1月4日・中山芝2000m）を" in d and "AIの本命◎はイナズマボーイ、対抗〇はアカツキ、単穴▲はエトワールです。" in d
    assert "◎が2着以内に入るまで走らせ、最初に入った回（2回目）を3Dにしました。" in d and "1回走らせ" not in d
    assert "全6頭の評価" in d and "https://www.ai-keiba-log.com/2027/01/04/nakayama/11r/" in d
    assert "馬券は20歳になってから" in d and d.endswith("#中山金杯 #競馬 #競馬予想 #AI予想 #Shorts")


def test_upload_body_always_states_privacy_and_ai():
    b = youtube.body("t", "d", CFG)
    assert b["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    with pytest.raises(youtube.YouTubeError):
        youtube.body("t", "d", CFG | {"privacy": ""})


# ---- 点検 ----
def ok_args(p):
    lines = [{"kind": "start", "must": True, "file": "a.wav", "said": "6頭、いっせいにスタート！"},
             {"kind": "win", "must": True, "file": "b.wav", "said": "2番イナズマボーイ、1着でゴール！"}]
    m = core.marks_of(p)
    return dict(used_marks=m, live=m, lines=lines, heard="六頭いっせいにスタート、2番イナズマボーイ、一着でゴール", video={"sec": 33.0, "audio": True, "audio_mean_db": -18.0},
                cfg=CFG, state=None, uploaded_titles=[], tries=2, top=[2, 1, 3])


def test_check_passes_when_all_is_well():
    p = race()
    assert core.check(p, **ok_args(p)) == []


@pytest.mark.parametrize("change,word", [
    ({"live": {"◎": [1]}}, "サイトと違う"), ({"live": None}, "読めない"), ({"used_marks": {"◎": [3]}}, "予想の印が変わった"),
    ({"video": {"sec": 33.0, "audio": False}}, "音声が入っていない"), ({"video": {"sec": 33.0, "audio": True, "audio_mean_db": -60.0}}, "音声が入っていない"),
    ({"video": {"sec": 75.0, "audio": True, "audio_mean_db": -18.0}}, "長さが範囲の外"), ({"heard": None}, "聞き取りの確認"),
    ({"heard": "六頭いっせいにスタート、2番オオゾラ、一着でゴール"}, "イナズマボーイ"), ({"heard": "はい"}, "長さが台本と合わない"),
    ({"top": [1, 3, 2]}, "◎が入っていない"), ({"state": {"status": "sending"}}, "記録がすでにある"), ({"uploaded_titles": ["中山金杯2027をAIに走らせてみた【3Dシミュレーション】"]}, "同じ題名"),
])
def test_check_stops(change, word):
    p = race()
    assert any(word in x for x in core.check(p, **(ok_args(p) | change))), core.check(p, **(ok_args(p) | change))


def test_check_stops_when_a_main_line_has_no_voice():
    p, a = race(), ok_args(race())
    a["lines"][1].pop("file")
    assert any("枠に入らない" in x for x in core.check(p, **a))


def test_scratched_main_horse_stops():
    gone = race()
    gone["_race"]["horses"] = [h for h in gone["_race"]["horses"] if h["number"] != 1]      # 出馬表から消えた
    assert core.scratched(gone) == {1}
    noodds = race()
    noodds["_race"]["horses"][3]["odds"] = None                                              # オッズがそろったのに無い
    assert core.scratched(noodds) == {4}
    assert any("▲4番" in x for x in core.check(noodds, **ok_args(noodds)))
    early = race()
    for h in early["_race"]["horses"]:
        h["odds"] = None                                                                     # 発売前はまだ分からない
    assert core.scratched(early) == set()


def test_live_marks_reads_the_published_page():
    import racesim
    from build import frame_of
    p = race()
    p["_race"]["course_text"] = "芝・右 2000m"
    html = "<body>" + racesim.section(p, frame_of, "1") + "</body>"
    assert core.live_marks(html) == core.marks_of(p)
    assert core.live_marks("<body></body>") is None


# ---- 対象 ----
def test_real_races_in_and_out_of_scope():
    assert core.load_race("20261220", "jra_20261220_阪神_11")["_name"].startswith("朝日杯")
    with pytest.raises(ValueError):
        core.load_race("20261226", "jra_20261226_中山_10")   # 中山大障害
    with pytest.raises(ValueError):
        core.load_race("20261220", "jra_20261220_中山_11")   # 重賞ではない


def test_nothing_before_the_first_target_day():
    now = datetime(2026, 12, 25, 21, 40, tzinfo=core.JST)
    assert core.targets(now, core.config()) == []            # 有馬記念・12/26の重賞には触らない


def test_auto_does_nothing_while_off(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "make", lambda *a, **k: pytest.fail("オフなのに作っている"))
    monkeypatch.setattr(youtube, "session", lambda: pytest.fail("オフなのにつないでいる"))
    assert run.auto(tmp_path, CFG | {"enabled": False}) == 0


# ---- 本番の流れ（YouTube と Git は差し替える） ----
@pytest.fixture
def flow(monkeypatch, tmp_path):
    log, p = [], race()
    a = ok_args(p)
    monkeypatch.setattr(core, "STATE", tmp_path)
    monkeypatch.setattr(core, "targets", lambda now, cfg: [("20270104", p["race_id"])])
    monkeypatch.setattr(core, "load_race", lambda d, r: p)
    monkeypatch.setattr(run, "make", lambda *x, **k: {"p": p, "marks": a["used_marks"], "lines": a["lines"], "heard": a["heard"], "video": a["video"], "file": tmp_path / "v.mp4", "tries": 2, "top": [2, 1, 3]})
    monkeypatch.setattr(run, "sync", lambda: None)
    monkeypatch.setattr(run, "live", lambda q, want: a["live"])

    def save(rid, st, what):
        log.append(("save", st["status"]))
        core.state_path(rid).write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(run, "save", save)
    monkeypatch.setattr(youtube, "session", lambda: "yt")
    monkeypatch.setattr(youtube, "recent_titles", lambda s: [])
    monkeypatch.setattr(youtube, "upload", lambda *x: log.append(("upload",)) or "VID")
    monkeypatch.setattr(youtube, "rewrite", lambda s, v, d: log.append(("rewrite", d)))
    monkeypatch.setattr(youtube, "hide", lambda s, v: log.append(("hide", v)))
    return p, a, log


def test_auto_records_before_sending(flow, tmp_path):
    p, a, log = flow
    assert run.auto(tmp_path, CFG) == 0
    assert log == [("save", "sending"), ("upload",), ("save", "posted")]
    log.clear()
    assert run.auto(tmp_path, CFG) == 1 and log == []        # もう一度動いても、二重には投稿しない


def test_auto_does_not_send_when_marks_differ(flow, tmp_path, capsys):
    p, a, log = flow
    a["live"] = {"◎": [5]}
    assert run.auto(tmp_path, CFG) == 1 and log == []
    assert "::error::" in capsys.readouterr().out


class _Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2027, 1, 3, 21, 0, tzinfo=tz)


def test_watch_notes_a_change_once_and_hides_when_scratched(flow, tmp_path, monkeypatch):
    p, a, log = flow
    monkeypatch.setattr(run, "datetime", _Clock)
    run.auto(tmp_path, CFG)
    log.clear()
    assert run.watch(CFG) == 0 and log == []                 # 変わっていなければ触らない
    p["marks"] = {"◎": 1, "〇": 2, "▲": 4, "△": [3, 5]}
    assert run.watch(CFG) == 0
    d = log[0][1]
    assert log[0][0] == "rewrite" and d.startswith("※1/3 21:00の見直しで印が変わりました。いまの印は◎1番アカツキ、〇2番イナズマボーイ、▲4番エトワールです。")
    assert "AIの本命◎はイナズマボーイ" in d                      # 本文の印は動画のまま
    log.clear()
    assert run.watch(CFG) == 0 and log == []                 # 同じ変更を何度も書かない
    p["_race"]["horses"][1]["odds"] = None                   # 動画の◎（2番）が取消
    assert run.watch(CFG) == 1 and log[0] == ("hide", "VID")


def test_stuck_sending_is_reported(flow, tmp_path):
    core.state_path("jra_20270104_中山_11").write_text(json.dumps({"date": "20270104", "status": "sending"}), encoding="utf-8")
    assert run.watch(CFG) == 1
