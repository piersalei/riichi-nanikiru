"""work/gundo.draft.txt + gundo.q.json -> books/gundo.ja.txt and work/gundo.q2.json (course.py reads gundo.q.json after renaming)."""
import json
import re
from collections import Counter

from b_yaku_fix import waits
from course import tiles
from scan import ROOT

L = (ROOT / "work" / "gundo.draft.txt").read_text().split("\n")
Q = json.load(open(ROOT / "work" / "gundo.raw.json"))
CH = {1: "基本を覚えよう", 2: "ブロック分けに慣れよう", 3: "早くテンパイするまでの形を覚えよう", 4: "もう迷わない、受け入れを一番広くしよう", 5: "役を絡めて考えよう", 6: "鳴く？リーチする？"}
START = {7: 1, 33: 2, 63: 3, 91: 4, 121: 5, 147: 6}
PRACT = {28: ("2m", "何を切ってリーチしますか？"), 58: ("3z", "何を切りますか？"), 84: ("2m", "何を切りますか？"), 116: ("2m", "何を切りますか？"), 144: ("2m", "何を切りますか？"), 174: ("2m", "何を切りますか？")}
COL = {29: "コラム 多井隆晴①", 59: "コラム 多井隆晴②", 85: "コラム 郡道美玲①", 117: "コラム 郡道美玲②"}
HEADS = ["ほめられてハマリました", "上達のコツはたくさんある", "一日ひとつだけ覚えよう", "10円玉が生んだ麻雀との出会い", "普及は女流プロにお任せしたい", "郡道さんが無名のボクとコラボしてくれた", "郡道さんは毎日強くなっています", "選択の自由を楽しもう！", "チャンタとジュンチャンの違いって？", "斎藤治さんに憧れて", "麻雀のイメージを変えてくれた多井プロ", "初心者が勝てるのが良いところ", "負けが続いたらソッコーやめましょう", "多井プロは親戚のおじちゃん", "たかちゃんは私より配信者向き", "楽しんでるところを見て欲しい"]
RULES = ["まずは字牌から切っていこう", "3〜7の牌はすごく使える牌", "リャンメンになる形を作って幸せになろう", "5ブロックを意識しよう", "2トイツは残そう", "[3445m]は良い形", "アンコは最後までとっとこう", "アタマがない時は連続している形を残そう", "マンガンあったら鳴いてOK！", "チートイツは待ちを選んでリーチ"]
YESNO = {"ポン": ("碰", "不碰"), "チー": ("吃", "不吃"), "カン": ("杠", "不杠"), "リーチ": ("立直", "不立直")}
SUB = [("^2ブロックが多い", "ブロックが多い"), ("さらに上達：+", "さらに上達："), ("^・アンコの牌を抜", "①アンコの牌を抜"), ("^・トイツの牌を抜", "②トイツの牌を抜"), ("^・1メンツ抜", "③1メンツ抜"), ("^([123])で", lambda m: "①②③"[int(m[1]) - 1] + "で"), ("プ口", "プロ"), ("え一つと", "えーっと"), ("しましよう", "しましょう"), ("しまいましよう", "しまいましょう"), ("みましよう", "みましょう"), ("チ一", "チー"), ("ベんる", "べる"), ("選ベ", "選べ"), ("なるベ", "なるべ"), ("モチべ一", "モチベー"), ("ヘGO", "へGO"), ("ドラの国でアガっても", "ドラの2mでアガっても"), ("シャンポン待ちにしましょう。でアガって", "シャンポン待ちにしましょう。5zでアガって"), ("見えるのでを切り", "見えるので5pを切り"), ("よしの国を切り", "よしの5zを切り"), ("切つ", "切っ"), ("ツモつ", "ツモっ"), ("減つて", "減って"), ("カードン", "カン"), ("『ブロック」", "『ブロック』"), ("O?Ｋ", "OK"), ("OOK", "OK"), ("待ち一アガリ", "待ち。アガリ"), ("カンチャン待ちアガリ", "カンチャン待ち。アガリ"), ("リャンメンチームにして", "リャンメンにして")]
DROP = re.compile(r"正元在上|插事在有|^[\d ①②③]+$|^全 |^到 |^周致|第2章")
BULLET = ("アンコの牌を抜いてみる", "トイツの牌を抜いてみる", "メンツ抜いてみる", "役牌があるかどうか", "ポンしやすいトイツが多いかどうか")
GLOSS_OK = {6, 43, 59, 65, 195, 207, 412}
FIX = {23: "メンツ＝[123m]や[234p]のシュンツ、[555z]のコーツのような3枚1組のこと。", 50: "コーツ＝[555z]や[666z]、[333p]のような同じ牌3枚のメンツのこと。", 103: "タンヤオ＝1・9・字牌を使わずに真ん中の牌だけでアガるとつく役。", 109: "受け入れ・受け＝メンツやアタマを作るのに有効な牌。", 159: "アガリ形は５つのブロックとなるため、基本は「５ブロックを意識して打とう！」ということになります。", 243: "メンツ手＝4つのメンツと、1つのアタマを使った組み合わせのアガリ形になる手牌のこと。"}


def clean(t):
    t = re.sub(r"^さらに上達", "さらに上達：", t)
    for a, b in SUB:
        t = re.sub(a, b, t)
    return t


def diff(a, b):
    c = Counter(a)
    c.subtract(b)
    return [t for t, n in c.items() if n > 0]


def main():
    out, qs, no, k, i = [], [], 0, 0, 0
    lesson = lambda t: out.append(f"## {no} {t}")
    while i < len(L):
        l = L[i]
        i += 1
        m = re.match(r"<q:(\d+)>  %page (\d+)", l)
        if m:
            r, page = Q[int(m[1]) - 1], int(m[2])
            if page in START:
                k += 1
                out.append(f"# {CH[k]}")
                no += 1
                lesson(CH[k])
            if "after" not in r:
                while not L[i].startswith("@@"):
                    i += 1
                continue
            body = []
            while i < len(L) and not L[i].startswith(("<q", "@@")):
                body.append((i + 1, L[i]))
                i += 1
            head = [b[1][3:].split(" / ") for b in body if b[1].startswith("?? ") and "：" not in b[1]][0]
            info = " ".join(x for x in head if re.search(r"[東南西北]家", x) or "ドラ" in x)
            ask = "".join(x for x in head if x not in info and not re.fullmatch(r".*ドラ[0-9][mpsz]", x))
            p = dict(hand=r["hand"], draw="", melds=[r["extra"]] if r["extra"] else [])
            m = re.search(r"([東南西北])家", info)
            if m:
                p["seat"] = m[1].replace("東", "东")
            m = re.search(r"(\d+)巡", info)
            if m:
                p["turn"] = int(m[1])
            m = re.search(r"ドラ([0-9][mpsz])", info)
            if m:
                p["doraTile"] = m[1]
            act = r["act"] or ""
            word = next((w for w in YESNO if act.startswith(w)), None)
            d = diff(r["after"][0], r["after"][1]) if len(r["after"]) > 1 else []
            if page == 91:
                p.update(ask="wait", tiles=waits_any(r["hand"]))
                ask = "何待ちのテンパイですか？"
            elif word:
                no_ = "しない" in act or "せず" in act
                p.update(choices=list(YESNO[word]), pick=1 if no_ else 0)
                c = re.search(r"([0-9][mpsz])が出ました|([0-9][mpsz])を切りました", ask)
                if c:
                    p["draw"], p["tag"] = c[1] or c[2], "出"
                    if len(p["hand"]) == 14:
                        p["hand"].remove(p["draw"])
                c = re.search(r"([0-9][mps])切り", act)
                if c:
                    p["cut"] = c[1]
            else:
                assert len(d) == 1, (page, d)
                p["answer"] = d[0]
            p["page"] = page
            qs.append(p)
            out.append(f"<q:{len(qs)}>")
            out.append("?? " + ask)
            para = []
            for n, t in body:
                if t.startswith("?? "):
                    if "：" in t:
                        out.append(clean(t))
                    continue
                if t.startswith("%%"):
                    t = FIX.get(n) or (t[3:].lstrip("※-") if n in GLOSS_OK else "")
                    if t:
                        para.append("%% " + t)
                    continue
                if t.startswith("!!"):
                    t = {"!! しょう！": "!! " + "いらない牌は先に切っておきましょう！", "!! ダブルメンツ落としで受け入れ枚数を": "!! ダブルメンツで受け入れ枚数を増やそう"}.get(t, t)
                    if "ソとアタマ" in t:
                        t = "この５つのかたまり、メンツとアタマ、それぞれを分けたひとつひとつを『ブロック』と呼んでいます。"
                    para.append(t)
                    continue
                if DROP.search(t):
                    continue
                t = re.sub(r"(\])[12]$", r"\1", t)
                if any(b in t for b in BULLET) and len(t) < 20:
                    t = "・" + re.sub(r"^1(?=役牌|ア)", "", t)
                if para and re.search(r"[、とがはでをに』]$", para[-1]) and not para[-1].startswith(("!!", "%%")) and not t.startswith("["):
                    para[-1] += t
                else:
                    para.append(t)
            out += [clean(x) for x in para]
            continue
        m = re.match(r"@@ (\d+)", l)
        if m:
            n, body = int(m[1]), []
            while i < len(L) and not L[i].startswith(("<q", "@@")):
                body.append(L[i])
                i += 1
            if n in PRACT:
                dora, ask = PRACT[n]
                no += 1
                lesson(CH[k] + " 実践問題")
                t = "".join(body)
                pairs = list(re.finditer(r"\[([^\]]{16,})\]\[([^\]]+)\]", t))
                assert len(pairs) == 3, (n, len(pairs))
                for a, m in enumerate(pairs):
                    h, h2 = tiles(m[1]), tiles(m[2])
                    d = diff(h, h2)
                    assert len(h) == 14 and len(d) == 1, (n, m[0])
                    qs.append(dict(hand=h, draw="", melds=[], seat="东", turn=7, doraTile=dora, answer=d[0], page=n))
                    say = t[m.end():pairs[a + 1].start() if a < 2 else len(t)]
                    if not re.match(r"[0-9]([mps]|トイツ|ブロック)", say):
                        say = re.sub(r"^[0-9]+?(?=[0-9](?:[mps]|トイツ|ブロック)|[^0-9])", "", say)
                    out += [f"<q:{len(qs)}>", "?? " + ask, clean(re.sub(r"(歌|民的|\d)$", "", say))]
            elif n in COL or n - 1 in COL or n - 2 in COL:
                if n in COL:
                    no += 1
                    lesson(COL[n])
                for t in body:
                    t = re.sub(r"^(生多升性哨①|生罗升性明②|徒部道天节①|徒邮道天巧②)", "", t)
                    for h in HEADS:
                        if t.startswith(h):
                            out.append("### " + h)
                            t = t[len(h):]
                    if re.search(r"^\d+手書き", t):
                        t = t[3:]
                    if out[-1][0] not in "#" and not re.search(r"[。！？!?」）)]$", out[-1]):
                        out[-1] += t
                    elif t:
                        out.append(t)
            elif n == 35:
                qs_ = tiles("2378m23667p123s99s")
                out += ["では、別の問題。", "この手で何を切るか迷った場合", "①[23m] ②[78m] ③[23p] ④[667p] ⑤[123s] ⑥[99s]", "アガリの形にするには１ブロック多いと分かります。こういう時はちょっともったいないかもしれませんが、①②③のどれかを切っていくのです。", body[-3] if "この手牌" in body[-3] else "", "次の問題からは、ブロックも意識して解いてみましょう。", "!! 迷ったらブロックに分ける"]
            elif n == 176:
                no += 1
                out.append("# まとめ")
                lesson("タカハルの教え 重要10箇条")
                out += [f"!! {j}. {t}" for j, t in enumerate(RULES, 1)] + ["あとは実戦あるのみ！"]
    out = [x for x in out if x.strip()]
    (ROOT / "books" / "gundo.ja.txt").write_text("\n".join(clean(x) if x[0] not in "<#" else x for x in out))
    json.dump(dict(hands={}, problems=qs), open(ROOT / "work" / "gundo.q.json", "w"), ensure_ascii=False)
    print("lessons", no, "problems", len(qs), Counter("yesno" if "pick" in q else q.get("ask", "discard") for q in qs), "dora", sum("doraTile" in q for q in qs))
    for q in qs:
        if q.get("answer") and q["answer"] not in q["hand"]:
            print("not in hand", q)
        if len(q["hand"]) + bool(q["draw"]) + 3 * len(q["melds"]) not in (13, 14):
            print("size", q["page"], len(q["hand"]), q["draw"], q["melds"])


def waits_any(h):
    """Waits of a 13-tile hand: each suit in turn holds the open part."""
    def sets(c):
        t = min((x for x in c if c[x]), key=lambda t: (t[1], t[0]), default=None)
        if t is None:
            return True
        if c[t] >= 3 and sets(c - Counter([t] * 3)):
            return True
        s = [f"{int(t[0]) + i}{t[1]}" for i in range(3)]
        return t[1] != "z" and all(c[x] for x in s) and sets(c - Counter(s))
    out = []
    for k in "mpsz":
        for n in range(1, 8 if k == "z" else 10):
            c = Counter(h) + Counter([f"{n}{k}"])
            if c[f"{n}{k}"] < 5 and any(c[p] >= 2 and sets(c - Counter([p] * 2)) for p in list(c)):
                out.append(f"{n}{k}")
    return out


if __name__ == "__main__":
    main()
