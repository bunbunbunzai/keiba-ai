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


# ---- JS のテスト（サイトのJS・全頭くんの worker・league）と、worker の配備（監査 H3） ----

def _runs(doc, job=None):
    jobs = [doc["jobs"][job]] if job else doc["jobs"].values()
    return "\n".join(str(s.get("run", "")) for j in jobs for s in j["steps"])


def test_runs_the_js_tests_on_push_and_pull_request():
    """push と pull_request で、サイトのJS・worker・league の node のテストも流す。"""
    doc = load("tests.yml")
    assert {"push", "pull_request"} <= set(doc["on"])
    runs = _runs(doc)
    for f in ("tests/keisan.test.js", "tests/racesim.test.js", "tests/racesim3d-quality.test.mjs"):
        assert f in runs, f
    assert "cd worker && node --no-warnings --test test/*.test.mjs" in runs
    assert "cd league && node --no-warnings --test test/*.test.mjs" in runs


def test_js_tests_use_a_node_that_has_sqlite():
    """worker と league のテストは node:sqlite を使う（Node 22.5 以上）。"""
    doc = load("tests.yml")
    for name, j in doc["jobs"].items():
        if "node --no-warnings --test" in _runs(doc, name):
            vers = [str((s.get("with") or {}).get("node-version")) for s in j["steps"] if "setup-node" in str(s.get("uses", ""))]
            assert vers == ["22"], name


def test_worker_is_deployed_only_after_its_tests_pass():
    doc = load("worker.yml")
    deploy = doc["jobs"]["deploy"]
    needs = deploy.get("needs")
    needs = [needs] if isinstance(needs, str) else list(needs or [])
    assert needs, "deploy がテストを待たずに走る"
    for n in needs:
        assert "secrets." not in str(doc["jobs"][n]), "テストのジョブで秘密情報を使わない"
    assert any("cd worker && node --no-warnings --test test/*.test.mjs" in _runs(doc, n) for n in needs)
    # 配備そのものは今までどおり（main への push で worker/ が変わったとき、または手動）
    assert doc["on"]["push"]["branches"] == ["main"]
    assert "wrangler-action" in str(deploy["steps"])
