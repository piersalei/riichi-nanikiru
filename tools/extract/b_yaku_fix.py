"""work/yaku.draft.txt + yaku.h.json -> books/yaku.ja.txt and work/yaku.q.json. The tables below are corrections made by eye."""
import json
import re

from course import tiles
from scan import ROOT

H = json.load(open(ROOT / "work" / "yaku.h.json"))
L = (ROOT / "work" / "yaku.draft.txt").read_text().split("\n")
H[256]["label"] = "ee"

TITLES = {12: "リーチ（立直）", 16: "ヤクハイ（役牌）", 22: "タンヤオ（断幺九）", 26: "ツモ（門前清自摸和）", 30: "ピンフ（平和）", 34: "イーペーコー（一盃口）", 40: "イッパツ（一発）", 44: "ハイテイ・ホウテイ（海底撈月・河底撈魚）", 48: "リンシャンカイホウ・チャンカン（嶺上開花・搶槓）", 52: "ドラ", 58: "トイトイ（対々和）", 62: "チャンタ・ジュンチャン（混全帯幺九・純全帯幺九）", 66: "サンショク（三色同順）", 70: "イッツー（一気通貫）", 74: "サンアンコウ（三暗刻）", 78: "サンショクドウコウ（三色同刻）", 80: "サンカンツ（三槓子）", 84: "チートイツ（七対子）", 88: "ホンロウトウ（混老頭）", 90: "ダブルリーチ（両立直）", 94: "ショウサンゲン（小三元）", 98: "ホンイツ（混一色）", 104: "リャンペーコー（二盃口）", 108: "チンイツ（清一色）", 118: "スーアンコウ（四暗刻）", 122: "コクシムソウ（国士無双）", 126: "ダイサンゲン（大三元）", 129: "テンホウ・チーホウ（天和・地和）", 130: "スーシーホウ（大四喜・小四喜）", 131: "ツーイーソー（字一色）", 132: "リューイーソー（緑一色）", 134: "チューレンポートウ（九蓮宝燈）", 136: "チンロウトウ（清老頭）", 138: "スーカンツ（四槓子）"}
CHAPTERS = [(12, "一番の役"), (57, "二番の役"), (97, "三番以上の役"), (117, "役満"), (142, "麻雀用語")]
GLOSS = [(142, "麻雀用語 あ行"), (149, "麻雀用語 か行"), (154, "麻雀用語 さ行"), (160, "麻雀用語 た行"), (162, "麻雀用語 な行・は行"), (173, "麻雀用語 ま行")]

# Discards the text names in a form the rule below cannot read: hand number -> discard/second discard.
EXTRA = "8:3z 11:1m 12:5z 19:6z 28:9m 29:9m 30:1m 31:2s 32:4p/8p 33:3m 36:8p 38:5s 40:2s 41:2s 42:8p 43:5m 46:5p 49:3m 51:3m 57:8p 60:2m 61:8p 62:8p 75:3m 87:5m 91:0p 96:9m 98:7z 100:9m 108:5z/6z 128:2m 129:4p/6p 131:3p 151:7m 161:1s/3s 162:2p 163:1s 165:9m 208:7m 209:4m 210:8m 211:1p 212:4m/3m 213:7m/9m 233:5z 234:3z 241:8s 242:8s 243:6z 244:6z/7z 245:3z 247:2m 249:3z 256:2s 257:4s 259:5s 300:4s 320:1m/1s/9s 322:8s 329:7z 330:7z 331:9p 332:3z 333:6s 347:1s 348:7s"
KAN = {95: "9m", 99: "9m", 101: "7z"}
NOT = set()

P = lambda who, t, r=-1: dict(label=who, river=tiles(t), riichiAt=r)
B = lambda who, n, *m, dora="": dict(label=who, hand=["back"] * n, melds=[tiles(x) for x in m], doraTile=dora)
PONDS = iter([P("東家", "34z1s5z9m5s3z9p7z", 5), P("南家", "34z1m9s1s3m", 5), P("南家", "34z1m9s1s3m", 5), P("北家", "34z1p7s6m", 4), P("北家", "34z1p7s6m", 4), P("北家", "34z1m7s6m", 4), P("北家", "34z1m7s6m", 4), P("北家", "34z1m7s6m", 4),
              P("相手", "64s45m3z2p7m"), P("東家", "3z1m9m3m7m3m4z"), P("東家", "8s31m2s7m34z"), P("東家", "57s66p13s2p"), P("自家", "57s66m13s2m4z"), P("相手", "6s45m"), P("相手", "3z1m9s"), P("A", "235z9p19m47s2p6m3z1p"), P("相手", "3z11p")])
# Lines of the draft that stand for a picture: what to put there instead.
PIC = {"新新MOM)": [], "[135m899p111679s5z]": [dict(label="B", hand=tiles("135m899p111679s5z"), draw="9p", tag="出", info="親（上家）が暗カン・リーチ、残り山4枚")],
       "D111IO91 96E": [P("D", "9m7s54m52p7p1s"), P("E", "7s2p54m57p9m1s")],
       "理": [P("南家", "8m1p4s", 0)], "播地市社": [P("①", "34z9p2z1p8m3z", 5), P("②", "7z9p31m6s3p3z", 5)],
       "L正9m": [P("L", "3z1m9p7s42s1m2p") | dict(doraTile="9m")],
       "Giliラ9p": [B("G", 7, "111m", "789p", dora="9p")], "I2": [B("I", 10, "789s")], "J108 W1": [B("J", 7, "222p", "789s", dora="2p")],
       "I 2s": [B("I", 7, "789p", "666z", dora="2s")], "J2s": [B("J", 7, "789p", "666z", dora="2s")], "K北北ドラ6p": [B("K", 7, "444z", "555z", dora="6p")],
       "FF": [B("F", 7, "555z", "666z", dora="8p")], "GG": [B("G", 7, "555z", "666z", dora="8p")], "B 市": [B("B", 7, "555z", "999m")],
       "A西北人博": [P("A", "34z8m", 2)], "B音武局": [P("B", "34z31p3m7p3z8m", 7)], "A1人武礼 5m": [B("A", 4, "888m", "555z", "222m", dora="5m")],
       "G出O局": [P("G", "86s603m68p3z")]}
JUNK = """咨界O局 K 此 5s0 9m M。 西北二 西北谷 親 ハ イ 所 局 家局 與王 西 通 置置武界 界 7 I 甬胃 1音 ı チ 政西 F D C 東家自分 四 国一典 四相 四喜 电玉量 最一色 色同值 ウトウ混老頭 一コー（二盃口 ウトウ（清老頭 8
1DT DLI|第 2 章2|第 3 章 3|第 4 章役|第 5 章 麻雀用語|①回待ち|②iE待ち|练|北家 8000|练|家事O局|班开班丑班册|新 水配交第尔 解北C名I|此""".replace("|", "\n")
JUNK = {"面[36m4578p2688s233z]1z"} | {x for l in JUNK.split("\n")[1:] for x in [l]} | set(JUNK.split("\n")[0].split()) | {"I", "行2s", "ラ2s", "回康安武簡I9"}
SWAP = {"東家 10000": "オーラス。東家10000点、南家23000点、西家（自分）46000点、北家21000点。", "2025": "", "西家 自分 46000": "", "西家 16200": "南2局。東家（自分）49000点、南家15300点、西家16200点、北家19500点。", "東家 自分 49000": "", "sosWh": "", "TOO": "", "LLL": "", "ガ……1.40": "", "南家 自分 42000": "オーラス。東家44500点、南家（自分）42000点、西家5500点、北家8000点。西家がリーチ。", "対面": "", "B": "", "練習問題答え": ""}
TI = r"([0-9][mps]|[1-7]z)"
COND = re.compile(rf"^({TI}(が1枚切れ|が2枚見え|は2枚切れ|を切っている|は安全牌)|親が5zと6zをポンしている|ダントツトップ目・オーラス|トップの西家と3000点差)$")


def waits(h):
    from collections import Counter
    c0 = Counter(h)
    k = h[0][1]

    def sets(c):
        t = min((x for x in c if c[x]), default=None)
        if t is None:
            return True
        n = int(t[0])
        if c[t] >= 3 and sets(c - Counter([t] * 3)):
            return True
        s = [f"{n + i}{k}" for i in range(3)]
        return all(c[x] for x in s) and sets(c - Counter(s))
    out = []
    for n in range(1, 10):
        t = f"{n}{k}"
        c = c0 + Counter([t])
        if c[t] > 4:
            continue
        if any(c[p] >= 2 and sets(c - Counter([p] * 2)) for p in list(c)):
            out.append(t)
    return out


def hand(k):
    """Hand k as shown or asked: seat, turn and dora from its side notes, the tile on the right as the draw."""
    h = H[k - 1]
    gs, info = h["groups"], h["info"].replace("·", "・").replace(" ", "")
    d = dict(label=h["label"], hand=gs[0], melds=[c[0] for c in h["calls"]])
    names = [(x, t) for x, t in h["tags"]]
    if len(gs) == 2 and len(gs[1]) == 1:
        d["draw"] = gs[1][0]
        near = [t for x, t in names if abs(x - h["xs"][1][0]) < 40]
        d["tag"] = "出" if "出る" in near else "摸"
    elif len(gs) > 1:
        d["groups"] = gs
    dora = [t for x, t in names if t in ("ドラ", "曰", "一", "小")]
    if "ドラ" in dora:
        x = next(x for x, t in names if t == "ドラ")
        d["doraTile"] = min(((abs(q - x), t) for g, xs in zip(gs, h["xs"]) for t, q in zip(g, xs)))[1].replace("0", "5")
    m = re.search(rf"ドラ{TI}", info)
    if m:
        d["doraTile"] = m[1]
    m = re.search(r"東(\d)局", info)
    if m:
        d["round"] = f"东{m[1]}局"
    m = re.search(r"([東南西北])家", info)
    if m:
        d["seat"] = m[1].replace("東", "东")
    m = re.search(r"(\d+)巡", info)
    if m:
        d["turn"] = int(m[1])
    d["cond"] = "".join(re.findall(r"アガリトップ|" + TI + r"が1枚切れ", info) and [re.search(r"アガリトップ|" + TI + r"が1枚切れ", info)[0]])
    if "配牌" in info:
        d["cond"] = "配牌"
    return d


def main():
    extra = {int(a): b.split("/") for a, b in (x.split(":") for x in EXTRA.split())}
    out, hands, qs = [], {}, []
    first = next(i for i, l in enumerate(L) if l.startswith("@@") and int(l.split()[1]) >= 142)
    index = next(i for i, l in enumerate(L) if l.startswith("@@") and int(l.split()[1]) >= 140)
    src = L[:index] + L[first:]
    chap, no, box, gloss, i, state = 0, 0, False, 0, 0, None

    def put(l):
        if box and out and box is True and out[-1] and not re.search(r"[。！？!?」]$|^[<#%・!]", out[-1]) and not re.match(r"[<#%・①②③]", l) and len(out[-1]) >= 18:
            out[-1] += l
        else:
            out.append(l)

    def show(d):
        n = len(hands) + 1
        hands[str(n)] = {k: v for k, v in d.items() if v not in ("", [], None) and k != "cond"} | ({"info": d["cond"]} if d.get("cond") else {})
        out.append(f"<h:{n}>")

    def quiz(d, **kw):
        q = {k: v for k, v in d.items() if v not in ("", [], None) and k not in ("cond", "groups", "info")} | kw
        q.setdefault("draw", "")
        q.setdefault("melds", [])
        if d.get("cond") or d.get("info"):
            q["state"] = d.get("cond") or d.get("info")
        qs.append(q)
        out.append(f"<q:{len(qs)}>")

    skip = 0
    while i < len(src):
        l = src[i].strip()
        i += 1
        if l.startswith("@@"):
            _, p, t = l.split(" ", 2)
            p = int(p)
            box = False
            if p == 14:
                out.extend(["%% ドラ0ピンフの局収支（『統計で勝つ麻雀』より）", "ダマ：6巡目543点、8巡目292点、10巡目31点、12巡目-204点、14巡目-275点", "リーチ：6巡目1652点、8巡目1164点、10巡目727点、12巡目385点、14巡目111点"])
                skip = 3
                continue
            if p == 110:
                out.append("### 7枚形全19パターン")
                continue
            if p >= 142:
                while gloss < len(GLOSS) and p >= GLOSS[gloss][0]:
                    if gloss == 0:
                        out.append("# 麻雀用語")
                    no += 1
                    out.append(f"## {no} {GLOSS[gloss][1]}")
                    gloss += 1
                t = re.sub(r"マ$", "", t) if t[:-1] and t[-1] == "マ" and t not in ("オナマ",) else t
                out.append("### " + {"頭八ネ": "頭ハネ", "浮さ牌": "浮き牌", "鳴さ読み": "鳴き読み", "見逃ん": "見逃し", "ケーテンマ": "ケーテン"}.get(t, t).replace("（類義語", "（類義語 ").replace("  ", " "))
                continue
            if p == 129 and out[-1].startswith(("地", "子")) or t.startswith("チ一ホウ"):
                continue
            while chap < 4 and p >= CHAPTERS[chap][0]:
                out.append("# " + CHAPTERS[chap][1])
                chap += 1
            no += 1
            out.append(f"## {no} {TITLES[p]}")
            box = True
            continue
        if skip:
            skip -= 1
            continue
        m = re.match(r"<h:(\d+)>", l)
        if m:
            k = int(m[1])
            d = hand(k)
            n = len(d["hand"]) + 3 * len(d["melds"]) + bool(d.get("draw"))
            cond = []
            while i < len(src) and (src[i].strip() in JUNK or COND.match(src[i].strip()) or src[i].strip().endswith("捨て牌") and len(src[i].strip()) < 8):
                s = src[i].strip()
                if COND.match(s):
                    d["cond"] = "、".join(x for x in (d["cond"], s) if x)
                elif s.endswith("捨て牌"):
                    cond.append(next(PONDS))
                i += 1
            if "groups" in d and 274 <= k <= 292 or k in (267, 270, 271, 272, 273, 303, 305):
                w = waits(d["hand"])
                if k in range(274, 293):
                    pr = sorted(t for g in d["groups"][1:] for t in g)
                    if pr != w:
                        print("waits differ", k, pr, w)
                d.pop("groups", None)
                quiz(d, ask="wait", tiles=w)
                if k in (273, 292):
                    pass
                while i < len(src) and re.fullmatch(r"[\d ]+", src[i].strip()):
                    i += 1
                continue
            if k in (304, 306):
                continue
            body = ""
            for s in src[i:]:
                if s.startswith(("<h", "##", "@@")):
                    break
                body += s
            a = h_answer(k, d, body.split("。")[0], extra)
            for c in cond:
                show(c)
            if k in KAN:
                d["label"] and quiz(d, answer=KAN[k], action="kan")
            elif n == 14 and a and k not in NOT and H[k - 1]["page"] < 140 and not box_head(out):
                allt = [t.replace("0", "5") for t in d["hand"] + [d.get("draw", "")]]
                if a[0].replace("0", "5") not in allt:
                    print("not in hand", k, a)
                exact = [t for t in d["hand"] + [d.get("draw", "")] if t.replace("0", "5") == a[0].replace("0", "5")]
                ans = a[0] if a[0] in exact else (exact or a)[0]
                kw = dict(answer=ans)
                if len(a) > 1:
                    kw["alt"] = a[1:]
                quiz(d, **kw)
                if d.get("tag") == "出":
                    out.append("?? 他家から出た牌を鳴くなら、何を切る？")
            else:
                show(d)
            continue
        if l in PIC:
            for d in PIC[l]:
                show(d)
            continue
        if l == "K" and i < 200:
            show(P("上家の親", "4z1s27m0m1m") | dict(doraTile="5s"))
            quiz(dict(label="K", hand=tiles("36m4578p2688s233z"), draw="1z", doraTile="5s", cond="上家の親が1pをポン"), answer="6m")
            continue
        if l == "[123m11p2367899s3z]":
            quiz(dict(label="C", hand=tiles("123m11p2367899s3z"), draw="4m", tag="出", cond="上家がハイテイ、残り山4枚"), answer="3z")
            out.append("?? 他家から出た牌を鳴くなら、何を切る？")
            continue
        l = SWAP.get(l, l)
        if not l or l in JUNK or re.search("^練習問題 ?何待ちか?？", l):
            continue
        if re.search(r"捨て牌$", l) and len(l) < 9:
            show(next(PONDS))
            continue
        if re.match(r"### (図|\(C|\(D|ı|チ$|算一)", l) or re.match(r"[FG]ドラ8p", l):
            if l[0] in "FG":
                show(PIC[l[0] * 2][0])
            continue
        if l.startswith("### "):
            box = False
            out.append("### " + re.sub(r"^(知る|使う|勝つ|勝っ)[ 　]*", "", l[4:]).strip())
            continue
        m = re.match(r"翻 ?(.*)", l)
        if m and box:
            out.append("%% " + m[1])
            continue
        if l.startswith("出現率") and box:
            if out[-1].startswith("%% "):
                out[-1] += "。" + l
            else:
                out.append("%% " + l)
            continue
        put(l)
    hands["M"] = P("A", "34z4m6p6s", 4)
    out = [l for l in out if not re.fullmatch(r"L|A|1?23(456|45)?|1?2345", l)]
    ja = "\n".join(out).replace("⇔", "↔")
    for a, b in ((r"オ夕風", "オタ風"), ("夕ン", "タン"), ("り一チ", "リーチ"), ("み一にん", "みーにん"), ("暗力ン", "暗カン"), ("加力ン", "加カン"), ("力ン", "カン"), ("テンパネ", "点パネ"), ("チャン夕", "チャンタ"), ("(?m)^上の２2つ", "上の2つ"), ("また筋ぎ|「またぎ牌」「またぎ筋」とも呼ぶ。A西北也省魏", "「またぎ牌」「またぎ筋」とも呼ぶ。\n<h:M>")):
        ja = re.sub(a, b, ja)
    (ROOT / "books" / "yaku.ja.txt").write_text(ja)
    json.dump(dict(hands=hands, problems=qs), open(ROOT / "work" / "yaku.q.json", "w"), ensure_ascii=False)
    from collections import Counter
    print("lessons", no, "quizzes", len(qs), Counter(q.get("ask", q.get("action", "discard")) for q in qs), "shown", len(hands), "ponds left", len(list(PONDS)))
    print("sizes", Counter(len(q["hand"]) + bool(q["draw"]) + 3 * len(q["melds"]) for q in qs), "dora", sum("doraTile" in q for q in qs), "seat", sum("seat" in q for q in qs))


def box_head(out):
    return out and out[-1].startswith("## ")


def h_answer(k, d, first, extra):
    if k in extra:
        return extra[k]
    a = d["label"]
    if not a or not first.startswith(a):
        return None
    m = re.match(rf"({a})?(から)?(は|も)?、?(打|[^。]{{0,14}}?){TI}(\({TI}\)|(?:か|と){TI})?(を切る|を切って|とする|リーチ|が正|を打つ|として|切り)", first)
    return [m[5]] + [x for x in (m[7], m[8]) if x] if m else None


if __name__ == "__main__":
    main()
