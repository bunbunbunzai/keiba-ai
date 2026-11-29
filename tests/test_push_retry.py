"""scripts/push_retry.sh：保存（push）を再試行し、使い切ったら失敗で終わることの検査。

以前のワークフローは `for i in 1 2 3; do pull && push && break; sleep 5; done` の形で、
3回とも保存できなくても最後の sleep の終了値（0）で成功扱いになっていた（点検 P1）。
"""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "push_retry.sh"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def setup(tmp_path):
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(remote), str(work))
    for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
        git(work, "config", k, v)
    (work / "a.txt").write_text("1\n")
    git(work, "add", "a.txt")
    git(work, "commit", "-q", "-m", "init")
    git(work, "push", "-q", "origin", "HEAD:main")
    git(work, "branch", "-q", "--set-upstream-to=origin/main")
    return remote, work


def run(work, *args):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["bash", str(SCRIPT), "-s", "0", *args], cwd=work, capture_output=True, text=True, env=env)


def test_pushes_a_new_commit(tmp_path):
    remote, work = setup(tmp_path)
    (work / "a.txt").write_text("2\n")
    git(work, "commit", "-q", "-am", "change")
    r = run(work)
    assert r.returncode == 0, r.stderr
    assert git(remote, "log", "-1", "--format=%s", "main").strip() == "change"


def test_fails_when_every_push_is_rejected(tmp_path):
    remote, work = setup(tmp_path)
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho rejected >&2\nexit 1\n")
    hook.chmod(0o755)
    (work / "a.txt").write_text("2\n")
    git(work, "commit", "-q", "-am", "change")
    r = run(work, "-n", "2")
    assert r.returncode != 0
    assert "::error::" in r.stdout + r.stderr


def test_rebases_over_a_concurrent_commit(tmp_path):
    remote, work = setup(tmp_path)
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(remote), str(other))
    for k, v in (("user.name", "o"), ("user.email", "o@example.com")):
        git(other, "config", k, v)
    (other / "b.txt").write_text("x\n")
    git(other, "add", "b.txt")
    git(other, "commit", "-q", "-m", "other")
    git(other, "push", "-q", "origin", "HEAD:main")
    (work / "a.txt").write_text("2\n")
    git(work, "commit", "-q", "-am", "mine")
    r = run(work, "-X", "theirs")
    assert r.returncode == 0, r.stderr
    log = git(remote, "log", "--format=%s", "main").split()
    assert log[:2] == ["mine", "other"]


def test_leaves_no_rebase_in_progress_after_a_failed_try(tmp_path):
    remote, work = setup(tmp_path)
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    (work / "a.txt").write_text("2\n")
    git(work, "commit", "-q", "-am", "change")
    run(work, "-n", "1")
    assert not (work / ".git" / "rebase-merge").exists()
    assert not (work / ".git" / "rebase-apply").exists()
