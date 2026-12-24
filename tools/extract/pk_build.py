"""books/pk.ja.txt + books/pk.zh.txt + work/pk.pages.json → books/pk.json (course: lessons with inline examples)."""
import json
import re

CHAPTERS = [("块", 1), ("雀头", 10), ("搭子", 24), ("复合形", 35), ("数有效牌、找听牌", 63), ("技巧", 73), ("鸣牌效率", 80)]
ALT = {"8A": "3p", "18B": "7p", "24A": "1s", "24B": "8s", "27A": "9p", "29B": "6s", "36A": "6m", "40C": "1s", "50A": "7m", "51C": "4p", "57B": "8s"}
NO_ANSWER = {5, 6, 7}  # the book leaves this hand open on purpose
CHI = {"83A": ["7p", "6p", "8p"]}  # sideways called tile first, as printed
WAITS = {"63A": "4m36789p56789s", "63B": "1234p1234s", "63C": "3456789m3456789p", "69A": "34567s", "69B": "789p", "70A": "35678s", "70B": "36789p", "71A": "4578s", "71B": "7m", "71C": "78p",
         "72A": "2369s", "72B": "456789m"}
SEATS = {"4A": ("西", 2), "17B": ("西", 1), "53A": ("东", 11), "62A": ("", 4), "77A": ("", 5)}
NOTE1 = """[3456m3445p3345s44z]
四连形、中膨、亚两面的靠张表（有单独雀头的形状）
|  | 全部有效牌 | 两面 | 坎张 | 对碰
| [3456m] 四连形 | 1m~8m | 2m4m5m7m | 1m8m | 3m6m
| [3445p] 中膨 | 2p~6p | 2p3p5p6p | － | 4p
| [3345s] 亚两面 | 1s~6s | 2s4s | 1s5s | 3s6s
（中膨正中间的牌摸成对子算不算“靠张”，要看定义，这里算作靠张。亚两面摸3s是变则三面听。）
四连形、中膨、亚两面的合拍表（凭个人偏见）
|  | 单纯的宽度 | 好形率 | 固定雀头 | 雀头不稳定
| 四连形 | ◎ | ○ | ○ | ◎
| 中膨 | △ | ◎ | ◎ | △
| 亚两面 | ○ | △ | △ | ○
（只是比较这3种形状，标△也不一定是坏形。）
!! 四连形：非常强，几乎无条件留下，还有三面听的可能。不过靠边的四连形不好用。
!! 中膨：绝对不会变成坎张听，所以和平和、固定雀头都很合拍。“有2个中膨就固定雀头”很重要。
!! 亚两面：整体评价低。“犹豫时切亚两面”很好用。"""
NOTE3 = """找清一色听牌的诀窍
①找出关键牌。关键牌主要是雀头候补。
②从两端抽出面子。
③找出7张形。7张形请尽量背下来。
④把一杯口或类似的形状一口气抽掉试试。
⑤确认同筋的牌，看听牌有没有延伸。
听牌会延伸的条件
[3455678p]（5p是关键牌）
[3455p]+[678p]：和亚两面听的5p“相连”
[345p]+[5678p]：和延单骑听的5p“重叠”
（虽然是三面听，其实听的牌只有9枚。）
下面5手牌，各听什么？
<1>
<2>
<3>
<4>
<5>"""
CUT8 = [("23345677s", "3s", "147s"), ("66778999m", "6m", "578m"), ("23445777p", "4p", "256p"), ("34566778s", "7s", "369s"), ("34456667m", "4m", "2578m"), ("45556677p", "4p", "5678p"),
        ("23457779s", "9s", "256s"), ("33355677m", "7m", "458m"), ("22333445p", "4p", "236p"), ("33345668s", "6s", "78s"), ("57778999m", "5m", "6789m"), ("12223334p", "1p", "2345p")]
HOMEWORK = ["4578m", "235689p", "367s", "179m", "145p"]


def tiles(s):
    out = []
    for d, k in re.findall(r"([0-9□]+)([mpsz]?)", s):
        out += ["back" if c == "□" else c + k for c in d]
    return out


def segs(t):
    t = t.replace("‹", "").replace("›", "").replace("~", "～")
    out = []
    for part in re.split(r"(\[[0-9mpsz□]+\]|[0-9][mps]|[1-7]z)", t):
        if not part: continue
        if part[0] == "[" and re.fullmatch(r"\[[0-9mpsz□]+\]", part): out.append({"hand": tiles(part[1:-1])})
        elif re.fullmatch(r"[0-9][mps]|[1-7]z", part): out.append({"tile": part})
        elif out and "text" in out[-1]: out[-1]["text"] += part
        else: out.append({"text": part})
    return out


def lessons(path):
    out = {}
    for part in re.split(r"(?m)^(?=## \d+ )", open(path).read()):
        m = re.match(r"## (\d+) (.*)\n", part)
        if m: out[int(m[1])] = (m[2].strip(), part[m.end():])
    return out


def blocks(text, key, ids):
    """Blocks of one lesson; ids maps an example letter to its problem number (or to an open hand)."""
    out = []
    for l in text.split("\n"):
        l = l.strip()
        if not l or l.startswith(("%%", "== ")): continue
        m = re.match(r"<(?:例題)?([A-E1-9]|1[0-2]):?>", l)
        if m: out.append(ids[m[1]])
        elif l.startswith("| ") or l.startswith("|  |"): 
            row = [segs(c.strip()) for c in l[1:].split("|")]
            if out and out[-1].get("table") is not None: out[-1]["table"].append(row)
            else: out.append({"table": [row]})
        elif l.startswith("!! "): out.append({"point": segs(l[3:])})
        else: out.append({"p": segs(l)})
    return out


def main():
    ja, zh = lessons("books/pk.ja.txt"), lessons("books/pk.zh.txt"); P = json.load(open("work/pk.pages.json"))
    ex = {}; ans = {}; th = 0
    for p in P:
        th += p["theme"]
        for k, v in p["items"]:
            if k == "ex" and p["page"] != 164: ex.setdefault(th, []).append(v)
            if k == "ex" and p["page"] == 164: ex.setdefault("hw", []).append(v)
            if k == "answer" and p["page"] < 196:
                got = [g["tiles"][0] for g in v["segs"] if "tiles" in g]
                if got: ans.setdefault(th, got)
    problems, course = [], []
    def add(**k):
        problems.append(dict(no=len(problems) + 1, round="", seat="", turn=0, dora=[], draw="", melds=[], action="discard", accepts=[], explanation=[], **k)); return problems[-1]
    def lesson(no, title, zt, zb, jb=None):
        ch = [i for i, (_, a) in enumerate(CHAPTERS) if a <= (no if no <= 85 else {86: 48, 87: 56, 88: 72}[no])][-1]
        course.append(dict(no=no, chapter=ch, title=title, zh=zb, **({"ja": dict(title=zt, blocks=jb)} if jb else {})))
    for n in range(1, 86):
        ids = {}; letters = "ABCDE"; es = ex.get(n, []); got = list(ans.get(n, []))
        for i, v in enumerate(es):
            L = letters[i]; key = f"{n}{L}"
            if n in NO_ANSWER: ids[L] = {"open": v["hand"], "dora": v["dora"]}; continue
            q = add(label=f"主题 {n} 例题 {L}", lesson=n, hand=v["hand"], answer="")
            q["dora"] = v["dora"]
            if key in SEATS: q["seat"], q["turn"] = SEATS[key]
            if len(v["hand"]) == 11: q["melds"] = [CHI.get(key, ["7z", "7z", "7z"])]
            if key in WAITS: q["ask"], q["tiles"] = ("accept" if n == 63 else "wait"), tiles(WAITS[key])
            else:
                q["answer"] = got.pop(0)
                if key in ALT: assert got.pop(0) == ALT[key], key; q["alt"] = [ALT[key]]
            ids[L] = {"q": q["no"]}
        assert not got or any(f"{n}{c}" in WAITS for c in letters), (n, got)
        lesson(n, zh[n][0], ja[n][0], blocks(zh[n][1], n, ids), blocks(ja[n][1], n, ids))
        if n == 48: lesson(86, "学习笔记：四连形、中膨、亚两面", "", blocks(NOTE1, 86, {}))
        if n == 56:
            ids = {}
            for i, (h, a, w) in enumerate(CUT8, 1):
                q = add(label=f"学习笔记 7张形 {i}", lesson=87, hand=tiles(h), answer=a); q["melds"] = [[], []]; q["waits"] = tiles(w); ids[str(i)] = {"q": q["no"]}
            lesson(87, "学习笔记：做出最宽的7张形", "", blocks("从8张手牌里切1张，做出听得最宽的7张形。\n" + "\n".join(f"<{i}>" for i in range(1, 13)), 87, ids))
        if n == 72:
            ids = {}
            for i, (v, w) in enumerate(zip(ex["hw"], HOMEWORK), 1):
                q = add(label=f"学习笔记 清一色 {i}", lesson=88, hand=v["hand"], answer=""); q["ask"], q["tiles"] = "wait", tiles(w); ids[str(i)] = {"q": q["no"]}
            lesson(88, "学习笔记：清一色找听牌", "", blocks(NOTE3, 88, ids))
    json.dump(dict(id="pk", title="牌効率", lang="ja", kind="course", chapters=[c for c, _ in CHAPTERS], lessons=course, problems=problems), open("books/pk.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("主题", len(course), "例题", len(problems))


main()
