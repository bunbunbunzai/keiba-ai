"""live.kick_social：昼の窓で昼の投稿がまだ無いときだけ social を起動する（2026-12-07）。"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))
import live  # noqa: E402


def _t(hm):
    h, m = map(int, hm.split(":"))
    return datetime(2026, 12, 6, h, m, tzinfo=live.JST)


def test_kick_social(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setenv("GH_TOKEN", "x")
    monkeypatch.setattr(live, "ROOT", tmp_path)
    monkeypatch.setattr(live, "_SOCIAL_KICKED", {})
    monkeypatch.setattr(live, "sh", lambda *a, **k: calls.append(a) or type("R", (), {"returncode": 0, "stderr": ""})())
    d = "20261206"
    assert not live.kick_social(d, _t("11:00"))          # 窓の前
    assert live.kick_social(d, _t("12:30"))              # 投稿なし → 起動
    assert not live.kick_social(d, _t("12:40"))          # 25分以内は起動しない
    assert live.kick_social(d, _t("12:56"))
    (tmp_path / "social" / d).mkdir(parents=True)
    (tmp_path / "social" / d / "posts.json").write_text(json.dumps({"posts": {f"picks-{d}": {}}}))
    assert not live.kick_social(d, _t("13:30"))          # もう出ている
    assert not live.kick_social("20261207", _t("13:30"))  # 別の日
    assert len(calls) == 2 and "social.yml" in calls[0]
