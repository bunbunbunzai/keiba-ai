"""テストを自動で流すワークフロー（.github/workflows/tests.yml）の形の検査（監査 M9）。"""
from pathlib import Path

import yaml

WF = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def load(name):
    doc = yaml.safe_load((WF / name).read_text(encoding="utf-8"))
    doc["on"] = doc.get("on", doc.get(True))   # YAML は on を真偽値として読む
    return doc


def test_runs_pytest_on_push_and_pull_request():
    doc = load("tests.yml")
    assert {"push", "pull_request"} <= set(doc["on"])
    runs = " ".join(str(s.get("run", "")) for j in doc["jobs"].values() for s in j["steps"])
    assert "pytest tests -q" in runs


def test_covers_the_code_but_not_the_data_commits():
    """取得・採点のコードが変わったら走る。数分おきのデータの保存（data/ predictions/）では走らない。"""
    for ev in ("push", "pull_request"):
        paths = load("tests.yml")["on"][ev]["paths"]
        assert {"scraper/**", "scripts/**", "tests/**", ".github/workflows/**"} <= set(paths)
        assert not any(p.startswith(("data", "predictions")) for p in paths)


def test_uses_no_secrets_and_only_reads_the_repository():
    text = (WF / "tests.yml").read_text(encoding="utf-8")
    assert "secrets." not in text and "GH_TOKEN" not in text
    assert load("tests.yml")["permissions"] == {"contents": "read"}


def test_stays_short():
    doc = load("tests.yml")
    assert all(j.get("timeout-minutes", 999) <= 10 for j in doc["jobs"].values())


def test_does_not_collide_with_the_other_workflows():
    mine = load("tests.yml")
    for f in WF.glob("*.yml"):
        if f.name == "tests.yml":
            continue
        other = load(f.name)
        assert other["name"] != mine["name"]
        groups = [other.get("concurrency")] + [j.get("concurrency") for j in other["jobs"].values()]
        for g in groups:
            g = g.get("group") if isinstance(g, dict) else g
            assert not str(g or "").startswith("tests"), f.name
