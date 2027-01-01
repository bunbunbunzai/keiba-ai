"""字幕の文から、声に渡す読みを作る。「字幕|読み」と書いた行は、書いた読みをそのまま使う。"""
import re

D1 = ["", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"]


def four(n: int) -> str:
    s = ""
    for k, u, odd in ((1000, "せん", {1: "せん", 3: "さんぜん", 8: "はっせん"}), (100, "ひゃく", {1: "ひゃく", 3: "さんびゃく", 6: "ろっぴゃく", 8: "はっぴゃく"}), (10, "じゅう", {1: "じゅう"})):
        d, n = divmod(n, k)
        s += odd.get(d, D1[d] + u) if d else ""
    return s + D1[n]


def kana(n: int) -> str:
    o, n = divmod(n, 10**8)
    m, n = divmod(n, 10**4)
    p = [four(o) + "おく"] if o else []
    if m:
        p.append(("いっせん" + four(m - 1000) if 1000 <= m < 2000 else four(m)) + "まん")
    if n:
        p.append(four(n))
    return "、".join(p).replace("いっせん、", "いっせん")


FIX = [("3連単", "さんれんたん"), ("3連複", "さんれんぷく"), ("馬連", "うまれん"), ("馬単", "うまたん"), ("枠連", "わくれん"), ("AI", "エーアイ"), ("本命", "ほんめい"), ("発走", "はっそう"),
       ("競馬全頭ログ", "けいば ぜんとうログ"), ("%", "パーセント"), ("JRA", "ジェイアールエー"), ("金杯", "きんぱい"), ("小倉", "こくら"), ("門別", "もんべつ"), ("水沢", "みずさわ"), ("園田", "そのだ"), ("中京", "ちゅうきょう"), ("中山", "なかやま"), ("浦和", "うらわ"), ("笠松", "かさまつ"), ("元返し", "もとがえし"), ("重賞", "じゅうしょう"), ("G1", "ジーワン"), ("G2", "ジーツー"), ("G3", "ジースリー"), ("数え切れ", "かぞえきれ")]
CNT = {"着": {1: "いっちゃく", 2: "にちゃく", 3: "さんちゃく"}, "点": {1: "いってん"}, "票": {1: "いっぴょう", 2: "にひょう"}, "頭": {1: "いっとう", 2: "にとう", 3: "さんとう", 4: "よんとう", 5: "ごとう", 8: "はっとう"}}


def yomi(s: str) -> str:
    if "|" in s:
        return s.split("|")[1]
    def money(m):
        o, n, r = (int((x or "0").replace(",", "")) for x in m.groups())
        v = o * 10**8 + n * 10**4 + r
        return kana(v) + "えん" if (r and (o or n)) or (o and n) else m.group(0)
    s = re.sub(r"(?:([\d,]+)億)?(?:([\d,]+)万)?([\d,]+)?円", money, s)
    s = re.sub(r"([\d,]+)億([\d,]+)万", lambda m: kana(int(m[1].replace(",", "")) * 10**8 + int(m[2].replace(",", "")) * 10**4), s)
    for a, b in FIX:
        s = s.replace(a, b)
    s = re.sub(r"\d{2,3},\d{3}(?![\d,])", lambda m: kana(int(m[0].replace(",", ""))).replace("、", ""), s)  # 1万をこえる数は読み違えやすい
    s = re.sub(r"(\d+)番人気", lambda m: kana(int(m[1])) + "ばん人気", s)
    s = re.sub(r"(?<![\d,.])(\d+)(着|点|票|頭)", lambda m: CNT[m[2]].get(int(m[1]), (kana(int(m[1]) // 10 * 10) + CNT["頭"][int(m[1]) % 10]) if m[2] == "頭" and int(m[1]) % 10 in CNT["頭"] else m[0]), s)
    return s.replace(",", "")


if __name__ == "__main__":
    import json, sys
    for h in json.load(open(sys.argv[1])):
        for x in h["lines"]:
            if re.search(r"\d|AI", x):
                print(yomi(x))
