"""site/build.py は import しただけではファイルを書かない（監査 M11）。

以前は ABOUT・CONTACT・OPERATOR の文字列を組み立てる時点で banner() が動き、_site/assets/ と .imgcache/ に
画像を書いていた。pytest を流すだけでリポジトリに _site/ ができていた。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PROBE = r"""
import json, os, sys
root = sys.argv[1]
wrote = []
def hook(event, args):
    if event == "open":
        path, mode, flags = args
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                  (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
        if writing and isinstance(path, (str, bytes, os.PathLike)):
            wrote.append(os.fspath(path) if not isinstance(path, bytes) else path.decode())
    elif event in ("os.mkdir", "os.rename", "os.remove", "shutil.copyfile", "shutil.rmtree"):
        wrote.append(str(args[1] if event in ("os.rename", "shutil.copyfile") else args[0]))
sys.addaudithook(hook)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "site"))
import build
inside = sorted({os.path.relpath(os.path.abspath(p), root) for p in wrote
                 if os.path.abspath(p).startswith(root + os.sep) and "__pycache__" not in p})
print("\n" + json.dumps(inside))
"""


def test_importing_build_writes_nothing_into_the_repository():
    r = subprocess.run([sys.executable, "-c", PROBE, str(ROOT)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-2000:]
    wrote = json.loads(r.stdout.strip().splitlines()[-1])
    assert wrote == [], f"import build が書いた: {wrote[:10]}（計{len(wrote)}件）"


def _out_dirs(env_out):
    code = ("import sys, os, json; sys.dont_write_bytecode = True; sys.path.insert(0, 'site')\n"
            "import build, indexnow\n"
            "print('\\n' + json.dumps([str(build.OUT), str(indexnow.STATE)]))")
    env = {**__import__("os").environ}
    env.pop("SITE_OUT", None)
    if env_out:
        env["SITE_OUT"] = env_out
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, env=env)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_output_directory_is_site_by_default():
    """何も指定しなければ、今までどおりリポジトリ直下の _site/ に作る（公開のワークフローはこの場所を使う）。"""
    assert _out_dirs("") == [str(ROOT / "_site"), str(ROOT / "_site" / "indexnow-state.json")]


def test_output_directory_can_be_moved_with_site_out(tmp_path):
    """SITE_OUT を指定すると、サイトの出力先と、そこを読む indexnow の場所が一緒に変わる。"""
    assert _out_dirs(str(tmp_path / "o")) == [str(tmp_path / "o"), str(tmp_path / "o" / "indexnow-state.json")]


def test_column_pages_use_the_same_output_directory():
    """コラムの見出し画像だけ _site を直に書いていた。build.OUT と同じ場所に出す。"""
    src = (ROOT / "site" / "column.py").read_text(encoding="utf-8")
    assert 'ROOT / "_site"' not in src


def test_pytest_does_not_build_into_the_repository():
    """pytest の間は、ページを作るテストの出力と画像の作り置きを、リポジトリの外の一時フォルダへ向ける（tests/conftest.py）。"""
    sys.path.insert(0, str(ROOT / "site"))
    import build
    import imgutil
    for p in (build.OUT, imgutil.CACHE):
        assert ROOT not in Path(p).resolve().parents and Path(p).resolve() != ROOT, p
