"""Build weak, menzen and call from books/<id>.study.txt and books/<id>.hands.txt. The pictures come from fourth_pages.py.
Afterwards run attach_pages.py, which adds the translated pages."""
from random import Random
import re

from batch_books import ROOT, save, segs
from course import tiles
from fourth_pages import DRILLS, READ, SOURCES

NAMES = dict(zip("1234567", "东南西北白发中"))
SUIT = {"m": "万", "p": "筒", "s": "索"}
CODE = r"\[[0-9mpsz]+\]|[0-9][mps]|[1-7]z"


def rows(name):
    return [l.split("|") for l in (ROOT / "books" / name).read_text().splitlines() if l and l[0] != "#"]


def hands(key):
    out = {}
    for l in (ROOT / "books" / f"{key}.hands.txt").read_text().splitlines():
        if l and l[0] != "#":
            n, *f = l.split()
            out[int(n)] = [None if x == "-" else x for x in f]
    return out


def say(code):
    """5m -> 五万, [89s] -> 八九索: buttons hold plain text."""
    ts = tiles(code.strip("[]"))
    one = lambda t: NAMES[t[0]] if t[1] == "z" else ("赤五" if t[0] == "0" else "一二三四五六七八九"[int(t[0]) - 1]) + SUIT[t[1]]
    if len(ts) > 1 and len({t[1] for t in ts}) == 1 and ts[0][1] != "z" and all(t[0] != "0" for t in ts):
        return "".join("一二三四五六七八九"[int(t[0]) - 1] for t in ts) + SUIT[ts[0][1]]
    return "".join(one(t) for t in ts)


def plain(t):
    t = re.sub(rf" ?({CODE}) ?", lambda m: say(m[1]), t)
    return t.replace("→", " → ")


def rich(t):
    return segs(re.sub(rf" ?({CODE}) ?", r"\1", t))


def problem(no, lesson, label, prompt):
    return dict(no=no, lesson=lesson, round="", seat="", turn=0, hand=[], draw="", melds=[], dora=[], answer="", action="discard", accepts=[], explanation=[],
                label=f"第 {no} 题 · {plain(label)}", prompt=[rich(prompt)])


def answer(p, spec, note, rng):
    """Fill in how the exercise is answered; returns the comment shown afterwards."""
    kind, _, rest = spec.partition(" ")
    if kind == "选":
        options = [plain(x) for x in rest.split("/")]
        right = options[0]
        assert len(set(options)) == len(options) >= 2, spec
        rng.shuffle(options)
        p.update(choices=options, pick=options.index(right))
        return dict(p=rich(f"选「{right}」。{note}"))
    first, *others = rest.split("/")
    p.update(answer=first, action="riichi" if kind == "立直" else "discard")
    if others:
        p["alt"] = others
    if kind == "守":
        p["safety"] = True
    hand = p["hand"] + ([p["draw"]] if p["draw"] else [])
    assert kind in ("切", "立直", "守") and all(x in hand for x in (first, *others)), (p["no"], spec, hand)
    assert len(hand) + 3 * len(p["melds"]) == 14, p["no"]
    return dict(p=rich(f"{'立直，' if kind == '立直' else ''}切 {first}{'' if not others else '（切 ' + '、'.join(others) + ' 也可以）'}。{note}"))


def scan(key, page, caption, end=None, **more):
    return dict(scan=dict(book=key, page=page, **({"end": end} if end and end > page else {}), caption=caption, **more))


def printed(key, a, b):
    d = SOURCES[key][1]
    return a - d, b - d


# weak: exercises on each pair of pages, in the order of DRILLS
SPREADS = [[3, 3, 3, 3, 2, 2, 3, 3], [2, 3, 2, 3, 3, 3], [2] * 5, [2] * 9, [3] * 6, [1, 2, 2, 1] + [2] * 6, [3, 3, 2, 2, 2], [2, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 1], [1] * 12]
WEAK = [
    ("手组", [
        ("怎么用这本书练习", "作者的主张是分级学习：初级先学会最值钱的判断，中级再加新的条件。手组、弃和、押引、状况判断四类题各自分级，正好看出自己卡在哪里。"),
        ("手组路线图", "先求快，再谈打点。初级只看哪张切掉进张最多，听牌就立直；中级再把手役和宝牌算进来。原书的过关线：初级 22 题对 19 题，中级 16 题对 14 题。"),
        ("初级", 0), ("中级", 1),
        ("手组怎么学", "先练一向听，那里的一次失误可能让听牌机会减半。序盘字牌先切哪张影响很小，可以晚点再研究。")]),
    ("弃和", [
        ("弃和路线图", "核心只有一件事：想切的这张牌，会被哪几种形和到。先排除两面，再数剩下的形。还不熟时，直接背书里的安全度排名。过关线：初级 10 题对 9 题，中级 18 题对 16 题。"),
        ("初级", 2), ("中级", 3),
        ("弃和怎么学", "不要只背“筋”和“宣言牌的筋”这些词，要还原成形。切牌前先找场上见了三四张的牌，它周围的安全度变化最大。")]),
    ("押引", [
        ("押引路线图", "别猜对方听什么，先看自己的手值不值得押。初级只看向听数：听牌就押，两向听以上弃和。中级再加危险度、巡目和庄闲。过关线：初级 18 题对 16 题，中级 18 题对 16 题。"),
        ("初级", 4), ("中级", 5),
        ("押引怎么学", "记住一副刚好能押的基准手，之后的手都和它比：打点、进张、要切的牌、巡目、庄闲，各加减多少。")]),
    ("状况判断", [
        ("状况判断路线图", "状况像天平上的小砝码，手牌本身才是大头。先知道原来偏向哪边，再看这点状况能不能翻过来。真正很重的只有两样：听的牌快断了，以及南四局前后的点况。过关线：初级 12 题对 10 题，中级 21 题对 19 题。"),
        ("初级", 6), ("中级", 7),
        ("状况判断怎么学", "复盘时先问平面上该怎么打，再问状况改变了多少。把常打规则的顺位点换算成简单的比例，押或弃会清楚很多。")]),
    ("综合力", [
        ("综合力路线图", "前面学的是一个个标准，这一章练几个标准冲突时怎么取舍。每题先列出要素，再想哪个更重。"),
        ("综合", 8),
        ("怎么提高综合力", "做错以后先分清：是没看见某个要素，还是看见了但估错轻重。先消灭“没看见”，再慢慢校准轻重。")]),
]


def weak():
    key, rng = "weak", Random("weak")
    study = {int(n): f for n, *f in rows("weak.study.txt")}
    held, reads, no = hands(key), iter(READ[key]), 0
    lessons, problems = [], []
    for c, (_, parts) in enumerate(WEAK):
        for name, x in parts:
            if isinstance(x, str):
                a, b = printed(key, *next(reads))
                lessons.append(dict(no=len(lessons) + 1, chapter=c, title=name, zh=[dict(p=rich(x)), scan(key, a, "原书", b)]))
                continue
            at = 0
            for size in SPREADS[x]:
                l = len(lessons) + 1
                blocks, first = [], study[no + 1][0]
                for i in range(size):
                    no, at = no + 1, at + 1
                    topic, prompt, spec, note = study[no]
                    p = problem(no, l, topic, prompt)
                    if no in held:
                        h, ind, turn, meld, call = held[no]
                        p.update(hand=tiles(h), melds=[tiles(meld)] if meld else [], dora=[ind] if ind else [])
                        if call:
                            p.update(draw=call, tag="出")
                        if turn:
                            p.update(round="东一局", seat="南", turn=int(turn))
                    source = f"{name} {at:03}"
                    p["scan"] = dict(book=key, page=1000 + no, caption=f"原题 · {source}", **({} if no <= 38 else dict(expanded=True)))
                    blocks += [dict(q=no), answer(p, spec, note, rng), scan(key, 2000 + no, f"原书解答 · {source}")]
                    problems.append(p)
                span = f"{at - size + 1}–{at}" if size > 1 else str(at)
                lessons.append(dict(no=l, chapter=c, title=f"{name} {span} · {plain(first)}", zh=blocks))
            assert at == sum(SPREADS[x])
    assert no == len(study) == 147 and next(reads, None) is None
    return dict(id=key, title="麻将弱点克服训练", lang="ja", kind="course", chapters=[c for c, _ in WEAK], lessons=lessons, problems=problems)


MENZEN = [
    ("鸣牌判断", 20, "鸣牌的三个要素", "鸣牌换来速度，付出打点和守备力。每题都比较三件事：碰完还值多少，手里还剩不剩安全牌，离听牌近了多少。"),
    ("中盘战", 20, "看见副露先问什么", "对手副露不会喊听牌，只能自己估。养成习惯，先问他有多少点，再问他有多快，最后才看自己该切什么。"),
    ("押引", 20, "押引的目安", "听牌、一向听、没有安全牌，这三种局面分别能押到什么程度。作者建议，拿不准的时候先押一点，事后再复盘修正。"),
    ("点况判断", 20, "先看点况再选牌", "南三局的目标是给南四局留下好条件。题目以避免末位的网络麻将为准，把四家的分数都看一遍，再想他们各自要什么。"),
    ("应用题", 20, "从全局找出重点", "这一章四家的牌河和分数全部给出。先找出最值得在意的一家，再决定这张牌切给谁最不吃亏。"),
]


def menzen():
    key, rng = "menzen", Random("menzen")
    study = {int(n): f for n, *f in rows("menzen.study.txt")}
    held, reads, no = hands(key), iter(READ[key]), 0
    lessons, problems = [], []
    for c, (_, count, title, guide) in enumerate(MENZEN):
        a, b = printed(key, *next(reads))
        lessons.append(dict(no=len(lessons) + 1, chapter=c, title=title, zh=[dict(p=rich(guide)), scan(key, a, "原书", b)]))
        for _ in range(count):
            no += 1
            topic, prompt, spec, note = study[no]
            p = problem(no, len(lessons) + 1, topic, prompt)
            h, draw, dora = held[no]
            p.update(hand=tiles(h), draw=draw)
            if dora:
                p["doraTile"] = dora
            if re.search("[碰吃]", spec) or no in (17, 18):
                p["tag"] = "出"
            p["scan"] = dict(book=key, page=1000 + no, caption="原题牌桌", expanded=True)
            lessons.append(dict(no=len(lessons) + 1, chapter=c, title=plain(topic), zh=[dict(q=no), answer(p, spec, note, rng), scan(key, 2000 + no, f"第 {no} 题原书解答")]))
            problems.append(p)
    assert no == len(study) == 100
    return dict(id=key, title="制胜门清训练", lang="ja", kind="course", chapters=[c[0] for c in MENZEN], lessons=lessons, problems=problems)


CHAPTERS = [("副露的概念", 4), ("鸣牌基础", 9), ("差距微小的鸣牌", 8), ("状况判断", 5), ("鸣牌小技巧", 6), ("练习 20 题", 20)]


def call():
    """call.study.txt: title | guide (empty for the exercises at the end) | hand + tile called | dora | question | answer | comment"""
    key, rng = "call", Random("call")
    data, reads = rows("call.study.txt"), iter(READ[key])
    assert len(data) == sum(n for _, n in CHAPTERS) == 52
    lessons, problems = [], []
    for no, (title, guide, held, dora, prompt, spec, note) in enumerate(data, 1):
        c = next(i for i in range(6) if sum(n for _, n in CHAPTERS[:i + 1]) >= no)
        p = problem(no, no, title, ("读后自测 · " if guide else "") + prompt)
        if held:
            h, _, x = held.partition("+")
            h, _, meld = h.partition(" ")
            p.update(hand=tiles(h), melds=[tiles(meld)] if meld else [])
            if x:
                p.update(draw=x, tag="出")
            assert len(p["hand"]) + 3 * len(p["melds"]) == (13 if x or spec[0] == "选" else 14), (no, held)
        if dora:
            p["doraTile"] = dora
        blocks = []
        if guide:
            a, b = printed(key, *next(reads))
            blocks += [dict(p=rich(guide)), scan(key, a, "原书", b)]
        else:
            d = no - 32
            p["scan"] = dict(book=key, page=1000 + d, caption="原题", expanded=True)
        blocks += [dict(q=no), answer(p, spec, note, rng)]
        if not guide:
            blocks.append(scan(key, 2000 + d, f"练习 {d} 原书解答"))
        lessons.append(dict(no=no, chapter=c, title=plain(title) if guide else f"练习 {d} · {plain(title)}", zh=blocks))
        problems.append(p)
    return dict(id=key, title="鸣牌教科书", lang="ja", kind="course", chapters=[c for c, _ in CHAPTERS], lessons=lessons, problems=problems)


if __name__ == "__main__":
    import sys
    for f in (weak, menzen, call):
        if len(sys.argv) < 2 or f.__name__ in sys.argv:
            b = f()
            save(b)
            print(b["id"], len(b["lessons"]), "lessons", len(b["problems"]), "exercises")
