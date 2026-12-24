"""pytest の間は、サイトの出力先と画像の作り置きを、リポジトリの外の一時フォルダへ向ける（監査 M11）。

ページや共有画像を実際に作るテストがあり、そのままだとリポジトリの中に _site/ と .imgcache/ ができる。
site/build.py（SITE_OUT）と site/imgutil.py（IMG_CACHE）は import のときに環境変数を読むので、テストを読み込む前のここで決める。
すでに指定されていれば、そのまま使う。
"""
import atexit
import os
import shutil
import tempfile

if not (os.environ.get("SITE_OUT") and os.environ.get("IMG_CACHE")):
    _tmp = tempfile.mkdtemp(prefix="keiba-ai-tests-")
    atexit.register(shutil.rmtree, _tmp, ignore_errors=True)
    os.environ.setdefault("SITE_OUT", os.path.join(_tmp, "_site"))
    os.environ.setdefault("IMG_CACHE", os.path.join(_tmp, "imgcache"))
