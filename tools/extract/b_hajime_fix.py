"""work/hajime.draft.txt + corrections → books/hajime.ja.txt and the final work/hajime.q.json."""
import json
import re

from scan import ROOT

TITLES = ["5ブロック理論", "スジ8枚損", "麻雀はツモるゲーム", "2ヘッド理論", "満貫を狙って打て", "安全牌の考え方", "打点意識", "配牌からの構想"]
THEORY = {
    1: "麻雀のアガリ形は、3枚組のメンツが4つ、2枚組の雀頭が1つの「4メンツ1雀頭」。これを5つのブロックと考えます。ブロックは多くても少なくてもダメ。\nアガリというゴールを意識して、強い5つのブロックを作るように進行させる。これが『5ブロック理論』の考え方であり、早くアガるコツになります。\n%% 「ヘッド」は雀頭のこと。5ブロックを超えるものを「メンツオーバー」と呼びます。",
    2: "孤立牌の1pと4pがあるとします。この2牌を両方とも残すと受け入れで少し損をします。\nこれは間にある2pと3pの受け入れがカブっているため。このカブり枚数が8枚です。\n%% 「スジって何?」って人は、電話のキーを思い浮かべて。1-4-7、2-5-8、3-6-9の縦のラインがスジです。",
    5: "1000点のピンフをリーチすると2000点に。2000点のタンピンをリーチすると3900点に。3900点のタンピンドラ1をリーチすると7700点に。麻雀の得点計算は、満貫までは倍々ゲーム。\n打点上昇率が大きい効率的なアガリを目指すのがコツ。満貫を狙って打てば、自然と効率的になりますよ。\n%% 満貫（8000点）にするルールもあります。",
}
SUBS = [("えー", "えー"), ("16000点才一ル", "16000点オール"), ("は・・・・。", "は[1z4z5z6z7z]。"), ("何值低", "価値低")]


def main():
    L = (ROOT / "work" / "hajime.draft.txt").read_text().split("\n")
    P = json.load(open(ROOT / "work" / "hajime.q.json"))
    out, les = ["# 正篇"], 0
    first = False
    for l in L:
        for a, b in SUBS:
            l = l.replace(a, b)
        if re.fullmatch(r"OT|[A-Za-z•·>\]\[.]{0,3}", l) and l:
            continue
        m = re.match(r"## (\d+) (.*)", l)
        if m:
            les, first = int(m[1]), True
            if les == 9:
                out.append("# 練習篇")
            out.append(f"## {les} {m[2]}" + (f" {TITLES[les - 1]}" if les < 9 else ""))
            continue
        if first and les < 9:
            first = False
            t = THEORY.get(les) or re.sub(r"(CO|0O|16|1|二三：)$|^二三：", "", l)
            t = t.replace("[□□□]+[□□□]+[□□□]+[□□□]+[□□]", "[□□□]+[□□□]+[□□□]+[□□□]+[□□]\n")
            out += ["!! " + t.split("\n")[0]] + t.split("\n")[1:] if les in (3,) else t.split("\n")
            continue
        if l.startswith("▶"):
            l = "== " + l[1:]
        if l.startswith("?? "):
            l = "?? " + re.sub(r"(?<=[ぁ-んァ-ヶ一-龥、]) (?=[ぁ-んァ-ヶ一-龥0-9])", "", l[3:])
        out.append(l)
    t = "\n".join(out).replace("でチ一、打7s", "== [46s][5s]でチー、打7s")
    qs = {int(m[1]): m[2] for m in re.finditer(r"<q:(\d+)>((?:\n(?!<q|#).*)*)", t)}
    for i, p in enumerate(P, 1):
        p["riichi"] = p.pop("stick")
        p["melds"] = [[]] if len(p["hand"]) == 10 else []
        tag, act = p["tag"], p.pop("act")
        p["tag"] = {"ロン": "和", "ツモ": "摸", "出る": "出"}.get(tag, "")
        if act == "リーチ":
            p["action"] = "riichi"
        if not p["answer"]:
            p["open"] = True
            assert "== " in qs[i], (i, p["label"], qs[i][:80])
    (ROOT / "books" / "hajime.ja.txt").write_text(t)
    json.dump(P, open(ROOT / "work" / "hajime.q.json", "w"), ensure_ascii=False, indent=0)
    print(len(P), sum(1 for p in P if p.get("open")), [(p["label"], p["answer"], p["tag"]) for p in P if p["answer"] and p["answer"] not in p["hand"] + [p["draw"]]])


main()
