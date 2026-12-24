"""バビィの究極! 麻雀何切る365: question page, then answer page, four problems each."""
import json
import re
import sys

from prose import join, lines, read, reader
from scan import ROOT, Tiles, feature, find, pages, split

T = Tiles("365")
KAN = dict(zip("一二三四", "1234"))


def tile(im, b):
    n, d, m = T.read(im, b)
    if n in ("5p", "0p"):  # the red 5p differs only in colour
        f = feature(im, b).reshape(-1, 3)
        n = "0p" if (f.max(1) - f.min(1)).mean() > 0.06 else "5p"
        d = min(d, 0.1)
    return n, d, m


T_read = lambda im, b, allowed=None: tile(im, b)


class Colour(Tiles):
    read = lambda self, im, b, allowed=None: tile(im, b)


C = Colour("365")


def rows(im, boxes, lo, hi):
    """Hands: neighbouring boxes of one height on one line."""
    out = []
    for b in sorted((b for b in boxes if lo <= b[3] <= hi), key=lambda b: (b[1] // 12, b[0])):
        r = next((r for r in out if abs(r[0][1] - b[1]) < 8), None)
        r.append(b) if r else out.append([b])
    return [(r, [t for b in sorted(r) for t in split(b)]) for r in out if sum(b[4] for b in r) >= 10]


def main():
    Q, A, heads = [], [], []
    for n, im in pages("365"):
        bs = find(im)
        big, small = rows(im, bs, 80, 96), rows(im, bs, 54, 66)
        if big and big[0][0][0][1] > 500:
            dora = [b for b in bs if b[3] > 80 and b[1] < 400 and b[0] > 900]
            heads.append(im.crop((330, 150, 700, 215))), heads.append(im.crop((320, 310, 900, 385)))
            for r, ts in big:
                Q.append(dict(page=n, hand=[tile(im, t) for t in ts], dora=[tile(im, b[:4])[0] for b in dora], h=len(heads) - 2, xy=(r[0][0], r[0][1])))
        elif small:
            for i, (r, ts) in enumerate(small):
                x, y = min(b[0] for b in r), r[0][1]
                key = [b for b in bs if b[3] > 110 and 60 < b[1] - y < 130 and b[0] < x]
                y1 = small[i + 1][0][0][1] - 78 if i + 1 < len(small) else min(y + 500, 1815)
                A.append(dict(page=n, hand=[tile(im, t)[0] for t in ts], key=tile(im, key[0][:4])[0] if key else "?",
                              text=lines(im, bs, (x - 4, y + 68, x + 806, y1), C, max_tile=56), x=x))
    print("Q", len(Q), "A", len(A))
    low = read([a["text"] for a in A])
    heads = [t.replace(" ", "") for t, _ in reader.read(heads)]
    out, next_no = [], 1
    for n in sorted({q["page"] for q in Q}):
        qs, as_ = [q for q in Q if q["page"] == n], [a for a in A if a["page"] == n + 1]
        h0, h = heads[qs[0]["h"]], heads[qs[0]["h"] + 1]
        nos = [int(x) for x in re.findall(r"\d+", h0)]
        if len(nos) != 2:
            print("skip page", n, h0)
            continue
        want = nos[1] - nos[0] + 1 if len(nos) == 2 else 0
        common = []
        if want != len(qs) or want != len(as_) or nos[0] != next_no:
            common.append(f"页 {n}: 题号 {h0}，题 {len(qs)}，答案 {len(as_)}，应从 {next_no} 开始")
        m = re.search(r"([東南西北])([一二三四])局.*?([東南西北])家.*?(\d+)巡目(.*)", h)
        if not m:
            common.append(f"题头 {h}")
        for i, q in enumerate(qs):
            flags = list(common)
            a = as_[i] if i < len(as_) else dict(hand=[], key="?", text=[], x=0)
            hand = [t[0] for t in q["hand"]]
            if hand != a["hand"]:
                flags.append(f"题面 {' '.join(hand)} / 答案页 {' '.join(a['hand'])}")
            if any(d > 0.16 for _, d, _ in q["hand"]):
                flags.append("手牌识别偏弱")
            if len(q["dora"]) != 1:
                flags.append(f"宝牌 {q['dora']}")
            if a["key"] not in hand:
                flags.append(f"答案 {a['key']}")
            out.append(dict(no=next_no + i, round=f"{m[1]}{KAN[m[2]]}局".replace("東", "东") if m else "", seat=m[3].replace("東", "东") if m else "", turn=int(m[4]) if m else 0,
                            state=m[5] if m else "", doraTile=q["dora"][0] if q["dora"] else "", hand=hand, draw="", melds=[], answer=a["key"], action="discard", accepts=[],
                            explanation=join(a["text"], a["x"] + 700), flags=flags, page=n))
        next_no += len(qs)
    json.dump(dict(id="365", title="何切365", lang="ja", problems=out), open(ROOT / "work" / "365.raw.json", "w"), ensure_ascii=False, indent=0)
    print(len(out), "flags:")
    for p in [p for p in out if p["flags"]][:25]:
        if p["flags"]:
            print(p["no"], p["page"], p["flags"])
    print(sorted({p["state"] for p in out}))
    print("low", len(low), low[:40])


if __name__ == "__main__":
    main()
