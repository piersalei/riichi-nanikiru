"""Translate the pages shown in the reader: Japanese paragraphs (page_para.py, page_vertical.py) -> books/pages/<id>.txt, one '#page' heading and one paragraph per line.
  page_translate.py --todo <ids>, then mt_batch.py in the mlx environment, then page_translate.py <ids>
Edit the result by hand; existing pages are kept unless --again is given."""
import json
import re
import sys

from mt import translate
from page_para import TILES, book_text
from scan import ROOT

OUT = ROOT / "books/pages"
WORDS = {"ツモ切り": "摸切", "手出し": "手切", "ツモ": "摸", "ドラ表示牌": "宝牌指示牌", "ドラ": "宝牌", "ポン": "碰", "チー": "吃", "カン": "杠", "ロン": "荣和", "リーチ": "立直", "待ち": "待牌", "捨牌": "舍牌", "捨て牌": "舍牌", "切り": "切",
         "手牌": "手牌", "配牌": "起手牌", "出る": "打出", "または": "或", "もしくは": "或", "東": "东", "巡目": "巡", "種": "种", "図": "图", "枚": "枚", "解答": "解答", "問題": "问题", "赤": "赤", "本場": "本场", "持ち": "", "供託": "供托", "トップ目": "一位", "トップ": "一位", "2着目": "第二名", "3着目": "第三名", "4着目": "第四名", "ラス目": "末位", "子": "闲家", "親": "庄家", "リャンシャンテン": "两向听", "局": "局", "点": "点", "差": "差", "渋川": "涩川", "五十嵐": "五十岚", "岩村": "岩村", "水城": "水城", "と": "和", "を": "", "の": "的"}


GROUP = r"(\[[0-9mpsz]+\]|[0-9][mpsz])"


def wait(w):
    """Waits in order, for 5s8s6s printed next to each other."""
    ts = re.findall(r"([0-9]+)([mpsz])", w)
    if len(ts) == 1 and len(ts[0][0]) > 1:
        return f"[{''.join(sorted(ts[0][0], key=lambda c: int(c) or 5))}{ts[0][1]}]"
    return w


def simple(t):
    """Rows of tiles with labels only, and the fixed phrases about waits. None when real words remain."""
    m = re.fullmatch(rf"(?:打{GROUP}(?:とする|の))?{GROUP}(?:の形は、?|)・?{GROUP}・?待ち\(全(\d+)枚\)(?:です|となります|になります)。", t)
    if m:
        a, x, w, n = m.groups()
        return (f"打{a}后，" if a else "") + f"{x}的形状听{wait(w)}，共{n}枚。"
    m = re.fullmatch(rf"打{GROUP}(?:とすると、?|は|の){GROUP}待ち\(全(\d+)枚\)(?:です|となります|になります)。", t)
    if m:
        return f"打{m[1]}听{wait(m[2])}，共{m[3]}枚。"
    keep = []
    rest = TILES.sub(lambda m: keep.append(m[0]) or "\0", t)
    for a in sorted(WORDS, key=len, reverse=True):
        rest = rest.replace(a, f"\1{WORDS[a]}\1")
    if re.search(r"[ぁ-んァ-ヶ]", rest) or len(re.sub(r"\x01[^\x01]*\x01|[\x00\d\s、。,.()（）【】\[\]：:→←+＋・=-]|[东南西北图家局巡枚种点差ABC①-⑳✕△]", "", rest)) > 0:
        return None
    parts = iter(keep)
    return tidy(re.sub("\0", lambda m: next(parts), rest.replace("\1", "")))


def tidy(t):
    keep = []
    t = re.sub(r"\[[0-9mpsz]+\]", lambda m: keep.append(m[0]) or "\0", t)
    t = re.sub(r"_+|^<(.*)>$", r"\1", t).lstrip("<") if "_" in t or t[:1] == "<" else t
    t = t.translate(str.maketrans("渋発両託嵐沢鳥薫", "涩发两托岚泽鸟薰"))
    t = re.sub(r"\[([^\[\]]*)\]", r"【\1】", t)
    t = re.sub(r"[\[\]]", "", t)
    if re.match(r"[东南]\d局", t):  # round, seat, turn, points
        t = re.sub(r"(局|本场|巡目?|家|点|名|位|[0-9][mpsz]|\0)(?=宝牌|[东南西北]家|第?\d+(?:本场|巡|点)|\d[\d,]*点|第.名|供托|一位)", r"\1 ", t)
    t = t.replace("(", "（").replace(")", "）").replace("宝牌宝牌", "两张宝牌").replace("!", "！").replace("?", "？")
    t = re.sub(r"(?<=[^\d\s]),|,(?=[^\d\s])", "，", t)
    t = re.sub(r"(?<=[一-龥）\0]):|:(?=[一-龥\0])", "：", t)
    t = re.sub(r"\.{3,}|。{3,}|…+", "……", t)
    t = re.sub(r"(?<=[一-龥，。、；：？！（）“”]) (?=[一-龥，。、；：？！（）“”])", "", t)
    parts = iter(keep)
    return re.sub("\0", lambda m: next(parts), t).strip()


def todo(books):
    """work/mt_todo.json for mt_batch.py: the paragraphs that no rule covers."""
    lines = [t for b in books for v in book_text(b).values() for t in v if simple(t) is None]
    (ROOT / "work/mt_todo.json").write_text(json.dumps(list(dict.fromkeys(lines)), ensure_ascii=False, indent=0))
    print("paragraphs", len(lines), "characters", sum(map(len, lines)))


SHORT = "默听 追立 目标 持平 危险 海底 鸣牌 终盘 断幺 无 思考 立直 不行 摸切 放过 问题 诶？".split()


def junk(t):
    """Labels and scraps of drawings left in the output."""
    words = TILES.sub("牌牌牌", t).strip()
    return len(words) < 3 and words not in SHORT or re.search(r"[$^¥]", words) and len(words) < 8


def main(books, again):
    OUT.mkdir(exist_ok=True)
    for b in books:
        path = OUT / f"{b}.txt"
        old = {}
        if path.exists() and not again:
            for block in re.split(r"^#", path.read_text(), flags=re.M)[1:]:
                head, *lines = block.rstrip("\n").split("\n")
                old[int(head)] = lines
        pages = {p: v for p, v in book_text(b).items() if p not in old}
        easy = {t: simple(t) for v in pages.values() for t in v}
        lines = [t for v in pages.values() for t in v if easy[t] is None]
        r = translate(lines) if lines else {}
        bad = []
        for p, v in pages.items():
            z = []
            for t in v:
                zh, f = (easy[t], []) if easy[t] is not None else r[t]
                if zh and not junk(tidy(zh)):
                    z.append(tidy(zh))
                if f:
                    bad.append(dict(page=p, faults=f, ja=t, zh=zh))
            old[p] = z
        f = ROOT / "books/revisions/headings.json"
        for p, x in json.loads(f.read_text()).get(b, {}).items() if f.exists() else ():
            if int(p) in pages or int(p) not in old:
                old[int(p)] = [x[k] for k in ("first",) if k in x] + old.get(int(p), []) + [x[k] for k in ("last",) if k in x]
        path.write_text("".join(f"#{p}\n" + "\n".join(v) + "\n" for p, v in sorted(old.items()) if v))
        (ROOT / "work" / f"{b}.mtflags.json").write_text(json.dumps(bad, ensure_ascii=False, indent=1))
        print(b, "pages", len(old), "paragraphs", len(lines), "flagged", len(bad), flush=True)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a[0] != "-"]
    todo(names) if "--todo" in sys.argv else main(names, "--again" in sys.argv)
