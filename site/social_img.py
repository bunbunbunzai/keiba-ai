"""SNS投稿用の画像（1080x1350、Instagramの縦長4:5。Xでもそのまま使える）。

card = {"label": "的中", "kind": "hit|grade_pre|grade_res|summary", "date": "11/1",
        "head": "門別11R エーデルワイス賞", "sub": "19:55発走・ダ1200m",
        "lines": [("◎", "9 セルアウトクラウド"), ...], "rows": ["馬連 6-9  1,590円", ...],
        "big": "236.7%", "big_label": "回収率", "foot": "投資900円 → 払戻2,130円"}
背景は site/assets/sns-<kind>.png（Codexで作った絵）。無ければ og-base を上部に敷いた無地。
"""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw

import og

HERE = Path(__file__).resolve().parent
W, H = 1080, 1350
GOLD = (196, 150, 40)
ACC = {"hit": GOLD, "grade_pre": og.GREEN, "grade_res": og.GREEN, "summary": og.GREEN}


def background(kind: str) -> Image.Image:
    for name in (f"sns-{kind}.jpg", f"sns-{kind}.png", "sns-base.jpg", "sns-base.png"):
        f = HERE / "assets" / name
        if f.exists():
            im = Image.open(f).convert("RGB")
            r = max(W / im.width, H / im.height)
            im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
            x, y = (im.width - W) // 2, (im.height - H) // 2
            return im.crop((x, y, x + W, y + H))
    im = Image.new("RGB", (W, H), og.CREAM)
    base = HERE / "assets" / "og-base.png"
    if base.exists():
        b = Image.open(base).convert("RGB")
        r = max(W / b.width, 420 / b.height)
        b = b.resize((round(b.width * r), round(b.height * r)), Image.LANCZOS)
        x = b.width - W  # 右寄せ（馬が右側にいる絵のため）
        im.paste(b.crop((x, 0, x + W, 420)), (0, 0))
    return im


def render(out: Path, card: dict) -> None:
    kind = card.get("kind", "hit")
    acc = ACC.get(kind, og.GREEN)
    im = background(kind).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((48, 300, W - 48, H - 150), radius=36, fill=og.CREAM + (242,))
    d.rectangle((0, H - 124, W, H), fill=og.GREEN + (255,))
    im = Image.alpha_composite(im, layer)
    d = ImageDraw.Draw(im)
    # 上部：サイト名と日付
    logo = HERE / "assets" / "logo-mark-96.png"
    x0 = 64
    if logo.exists():
        lg = Image.open(logo).convert("RGBA").resize((72, 72), Image.LANCZOS)
        bg = Image.new("RGBA", (88, 88), (255, 255, 255, 230))
        im.alpha_composite(bg, (56, 48))
        im.alpha_composite(lg, (64, 56))
        x0 = 160
    d.rounded_rectangle((x0 - 8, 56, x0 + 330, 128), radius=14, fill=(255, 255, 255, 230))
    d.text((x0 + 8, 92), "競馬全頭ログ", font=og.font(44), fill=og.GREEN, anchor="lm")
    # ラベル
    label = card.get("label", "")
    f = og.font(64)
    tw = d.textlength(label, font=f)
    d.rounded_rectangle((96, 336, 96 + tw + 64, 436), radius=20, fill=acc)
    d.text((128, 386), label, font=f, fill=(255, 255, 255), anchor="lm")
    d.text((W - 96, 386), card.get("date", ""), font=og.font(40, False), fill=og.MUT, anchor="rm")
    y = 456
    head = og.unicodedata.normalize("NFKC", card.get("head", ""))
    hf = og.fit(d, head, 56, W - 192)
    d.text((96, y), head, font=hf, fill=og.INK)
    y += hf.size + 24
    if card.get("sub"):
        d.text((98, y), card["sub"], font=og.fit(d, card["sub"], 32, W - 192, False), fill=og.MUT)
        y += 56
    y += 8
    for m, txt in card.get("lines", [])[:3]:
        d.text((96, y), m, font=og.font(52), fill=og.GREEN)
        d.text((170, y + 4), txt, font=og.fit(d, txt, 48, W - 280), fill=og.INK)
        y += 64
    if card.get("list"):  # 多行の一覧（的中レース一覧など）
        y += 6
        for row in card["list"][:11]:
            if y + 50 > H - 150 - 30:
                break
            d.text((100, y), row, font=og.fit(d, row, 34, W - 200, False), fill=og.INK)
            y += 50
    big_top = H - 150 - 262  # 大きな数字の区画（パネル下端から300px）
    if card.get("rows"):
        y += 12
        for row in card["rows"][:4]:
            if card.get("big") and y + 52 > big_top - 10:
                break
            d.text((100, y), row, font=og.fit(d, row, 36, W - 200, False), fill=og.INK)
            y += 48
    # 大きな数字
    if card.get("big"):
        by = big_top
        d.line((96, by, W - 96, by), fill=(220, 216, 204), width=3)
        d.text((96, by + 28), card.get("big_label", ""), font=og.font(36, False), fill=og.MUT)
        d.text((W - 96, by + 128), card["big"], font=og.font(112), fill=acc, anchor="rm")
        if card.get("foot"):
            d.text((96, by + 196), card["foot"], font=og.fit(d, card["foot"], 36, W - 192), fill=og.INK)
    # 下部
    d.text((W // 2, H - 80), "www.ai-keiba-log.com　外れも含む全成績を公開", font=og.font(34), fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, H - 36), "※予想は情報提供です。馬券は20歳から。", font=og.font(26, False), fill=(220, 236, 226), anchor="mm")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out, "JPEG", quality=88, optimize=True, progressive=True)


# ---------------- 数字の表の画像（時刻指定の連投 scraper/x_schedule.py が使う。2026-12-24） ----------------
TW, TH_ART, T_FOOT = 1200, 230, 84


def table_jpeg(card: dict, art: str = "") -> bytes:
    """数字の表を1枚の画像にする（幅1200、高さは行数しだい。4:5 より縦長にはしない）。

    card = {"title": 見出し, "sub": 期間など, "cols": 列名, "rows": 行の一覧, "hot": 目立たせる行の番号, "note": 出典}
    art は上の帯に敷く絵（site/assets/<art>.jpg）。無ければ緑の無地。
    """
    rows, cols, hot = card["rows"], card["cols"], set(card.get("hot") or [])
    n = len(rows)
    rh = max(56, min(118, 760 // n))
    top = TH_ART + (190 if card.get("sub") else 140)
    h = max(675, top + 62 + rh * n + 24 + (50 if card.get("note") else 0) + T_FOOT)
    im = Image.new("RGB", (TW, h), og.CREAM)
    src = HERE / "assets" / f"{art}.jpg"
    if art and src.exists():
        a = Image.open(src).convert("RGB")
        r = TW / a.width
        a = a.resize((TW, round(a.height * r)), Image.LANCZOS)
        y0 = max(0, min(a.height - TH_ART, round((a.height - TH_ART) * 0.55)))
        im.paste(a.crop((0, y0, TW, y0 + TH_ART)), (0, 0))
    else:
        im.paste(og.GREEN, (0, 0, TW, TH_ART))
    d = ImageDraw.Draw(im)
    d.text((56, TH_ART + 30), card["title"], font=og.fit(d, card["title"], 68, TW - 112), fill=og.GREEN)
    if card.get("sub"):
        d.text((58, TH_ART + 122), card["sub"], font=og.fit(d, card["sub"], 36, TW - 112, False), fill=og.MUT)
    # 列の幅は中身の長さで割り振る。はみ出すときは文字を小さくする
    size = min(48, rh - (26 if rh >= 70 else 18))
    left, right, gap = 72, TW - 72, 36
    while True:
        fb, fh = og.font(size), og.font(max(24, round(size * 0.68)), False)
        w = [max([d.textlength(str(r[i]), font=fb) for r in rows] + [d.textlength(cols[i], font=fh)]) for i in range(len(cols))]
        if sum(w) + gap * (len(cols) - 1) <= right - left or size <= 24:
            break
        size -= 2
    extra = max(0, right - left - sum(w)) / max(1, len(cols) - 1)
    # 1列目は左ぞろえ、最後の列は右ぞろえ、間の列は左ぞろえ
    xs, x = [], left
    for i, wi in enumerate(w):
        xs.append(x)
        x += wi + extra
    last = len(cols) - 1

    def cell(i: int, y: float, txt: str, f, fill) -> None:
        if i == last and i > 0:
            d.text((right, y), txt, font=f, fill=fill, anchor="rm")
        else:
            d.text((xs[i], y), txt, font=f, fill=fill, anchor="lm")

    for i, c in enumerate(cols):
        cell(i, top + 28, c, fh, og.MUT)
    y = top + 62
    for k, r in enumerate(rows):
        if k in hot:
            d.rounded_rectangle((40, y + 3, TW - 40, y + rh - 3), radius=14, fill=(214, 232, 220))
        elif k:
            d.line((56, y, TW - 56, y), fill=(226, 222, 210), width=2)
        for i, v in enumerate(r):
            cell(i, y + rh / 2, str(v), fb, og.GREEN if k in hot else og.INK)
        y += rh
    if card.get("note"):
        d.text((right, y + 34), card["note"], font=og.font(26, False), fill=og.MUT, anchor="rm")
    d.rectangle((0, h - T_FOOT, TW, h), fill=og.GREEN)
    d.text((56, h - T_FOOT / 2), "競馬全頭ログ", font=og.font(38), fill=(255, 255, 255), anchor="lm")
    d.text((TW - 56, h - T_FOOT / 2), "www.ai-keiba-log.com", font=og.font(34, False), fill=(255, 255, 255), anchor="rm")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


# ---------------- 発見を1つだけ大きく見せる画像（2027-01-01。表だけの画像は、一覧で流し見すると何の話か伝わらなかった） ----------------
PW, PH, P_TOP = 1080, 1350, 640
DEEP, PGOLD = (14, 61, 42), (244, 200, 92)
# 枠の色は競馬の帽子の色（1白 2黒 3赤 4青 5黄 6緑 7橙 8桃）
WAKU = [(255, 255, 255), (34, 34, 34), (214, 48, 49), (38, 98, 190), (246, 208, 50), (36, 142, 78), (238, 130, 40), (240, 150, 178)]


def _num(s: str) -> float:
    """「5勝」「33.3%」の数字。"""
    return float("".join(c for c in s if c.isdigit() or c == ".") or 0)


def poster_jpeg(card: dict, art: str = "") -> bytes:
    """上に発見（race・hook・big・cap）、下に根拠の図（kind: waku＝枠の棒、bars＝横棒、無ければ表）。幅1080・高さ1350（4:5）。"""
    im = Image.new("RGB", (PW, PH), DEEP)
    src = HERE / "assets" / f"{art}.jpg"
    if art and src.exists():  # 絵は上に薄く敷き、下へ向かって緑に溶かす
        a = Image.open(src).convert("RGB")
        a = a.resize((PW, round(a.height * PW / a.width)), Image.LANCZOS)
        ah = min(a.height, 460)
        y0 = round((a.height - ah) * 0.55)
        mask = Image.linear_gradient("L").resize((PW, ah)).point(lambda v: round((255 - v) * 0.42))
        im.paste(a.crop((0, y0, PW, y0 + ah)), (0, 0), mask)
    d = ImageDraw.Draw(im)
    f = og.font(40)
    tw = d.textlength(card["race"], font=f)
    d.rounded_rectangle((56, 48, 56 + tw + 48, 116), radius=34, fill=PGOLD)
    d.text((80, 82), card["race"], font=f, fill=DEEP, anchor="lm")
    d.text((PW - 56, 82), card.get("sub", ""), font=og.font(32, False), fill=(255, 255, 255), anchor="rm")
    lines = card["hook"].split("\n")
    size = min(og.fit(d, t, 88, PW - 112).size for t in lines)
    y = 146
    for t in lines:
        d.text((56, y), t, font=og.font(size), fill=(255, 255, 255))
        y += round(size * 1.28)
    bf = og.fit(d, card["big"], 196, 700)
    d.text((52, P_TOP - 52), card["big"], font=bf, fill=PGOLD, anchor="ls")
    x = 52 + d.textlength(card["big"], font=bf) + 32
    cap = card.get("cap", "").split("\n")
    cs = min(og.fit(d, t, 40, max(120, PW - 56 - x)).size for t in cap)
    for k, t in enumerate(reversed(cap)):
        d.text((x, P_TOP - 62 - k * round(cs * 1.35)), t, font=og.font(cs), fill=(255, 255, 255), anchor="ls")

    bottom = PH - T_FOOT
    d.rectangle((0, P_TOP, PW, bottom), fill=og.CREAM)
    rows, hot = card["rows"], set(card.get("hot") or [])
    if card.get("kind") == "waku":
        vals = [_num(r[1]) for r in rows]
        base, top, bw = bottom - 96, P_TOP + 100, 92
        step = (PW - 112) / len(rows)
        for k, v in enumerate(vals):
            cx = 56 + step * (k + 0.5)
            bh = max(6, round((base - top) * v / (max(vals) or 1)))
            d.rectangle((cx - bw / 2, base - bh, cx + bw / 2, base), fill=WAKU[k], outline=(120, 120, 110), width=2)
            d.text((cx, base - bh - 14), rows[k][1], font=og.font(40 if len(rows[k][1]) < 5 else 34), fill=og.INK if v else (190, 40, 40), anchor="ms")
            d.text((cx, base + 48), rows[k][0], font=og.font(38), fill=og.INK, anchor="mm")
    elif card.get("kind") == "bars":
        vals = [_num(r[1]) for r in rows]
        rh = (bottom - P_TOP - 48) / len(rows)
        lw = max(d.textlength(r[0], font=og.font(40)) for r in rows)
        x0, full = 56 + lw + 28, PW - 56 - 18 - max(112, max(d.textlength(r[1], font=og.font(46)) for r in rows))
        for k, v in enumerate(vals):
            cy = P_TOP + 24 + rh * (k + 0.5)
            d.text((56, cy), rows[k][0], font=og.font(40), fill=og.INK, anchor="lm")
            w = max(6, (full - x0) * v / (max(vals) or 1))
            d.rectangle((x0, cy - rh * 0.3, x0 + w, cy + rh * 0.3), fill=og.GREEN if k in hot else (176, 200, 184))
            d.text((x0 + w + 18, cy), rows[k][1], font=og.font(46), fill=og.GREEN if k in hot else og.INK, anchor="lm")
    else:
        cols = card["cols"]
        head = 62 if any(cols) else 12
        rh = min(104, (bottom - P_TOP - head - 16) / len(rows))
        y = P_TOP + head + max(0, (bottom - P_TOP - head - 16 - rh * len(rows)) / 2)
        size, gap = min(46, round(rh * 0.66)), 28
        while True:
            fb = og.font(size)
            w = [max(d.textlength(str(r[i]), font=fb) for r in rows) for i in range(len(cols))]
            if sum(w) + gap * (len(cols) - 1) <= PW - 128 or size <= 24:
                break
            size -= 2
        extra = max(0, PW - 128 - sum(w)) / max(1, len(cols) - 1)
        xs = [64 + sum(w[:i]) + extra * i for i in range(len(cols))]
        for k, r in enumerate([cols] + rows):
            h = k - 1
            cy = y - 26 if k == 0 else y + rh * (h + 0.5)
            if h in hot and k:
                d.rounded_rectangle((36, cy - rh / 2 + 3, PW - 36, cy + rh / 2 - 3), radius=12, fill=(206, 228, 213))
            elif k > 1:
                d.line((56, cy - rh / 2, PW - 56, cy - rh / 2), fill=(226, 222, 210), width=2)
            for i, v in enumerate(r):
                last = i == len(cols) - 1
                d.text((PW - 64 if last else xs[i], cy), str(v), font=fb if k else og.font(26, False),
                       fill=og.MUT if not k else og.GREEN if h in hot else og.INK, anchor="rm" if last else "lm")
    d.rectangle((0, bottom, PW, PH), fill=og.GREEN)
    d.text((56, bottom + T_FOOT / 2), "競馬全頭ログ", font=og.font(38), fill=(255, 255, 255), anchor="lm")
    d.text((PW - 56, bottom + T_FOOT / 2), "数字はJRAの成績から集計", font=og.font(30, False), fill=(255, 255, 255), anchor="rm")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return b.getvalue()
