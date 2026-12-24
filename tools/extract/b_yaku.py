"""麻雀手役大全: running text with lettered hands. The answer of a hand is in the paragraph after it."""
import json
import re
import sys

from PIL import ImageOps

from scipy import ndimage as nd

from book300 import runs
from prose import compact, erase, lines, markup, read, reader
from letters import Letters
from scan import ROOT, Tiles, find, np, pages, split


class Lettered(Tiles):
    """The black letter labels are read like tiles."""
    at = {}

    def read(self, im, b, allowed=None):
        k = (round(b[0]), round(b[1]))
        return (self.at[k], 0.0, 9.0) if k in self.at else super().read(im, b, allowed)


T, L = Lettered("yaku"), Letters("yaku")


def colour(im, rect):
    a = np.asarray(im.crop(tuple(map(int, rect)))).astype(int)
    ink = a.min(2) < 150
    if ink.sum() < 20:
        return 0
    p = a[ink]
    return float(((p.max(1) - p.min(1)) > 90).mean())


def hand_row(im, bs, row, x0, x1):
    """A lettered hand: tiles, called sets, the text to its right and the small labels above it."""
    row = sorted(row)
    y, H = row[0][1], max(b[3] for b in row)
    groups, last = [], None
    for b in row:
        if last is not None and b[0] - last < 6:
            groups[-1] += split(b)
        else:
            groups.append(split(b))
        last = b[0] + b[2]
    tiles = [[T.read(im, t) for t in g] for g in groups]
    right = row[-1][0] + row[-1][2]
    info, tags = [], []
    calls = melds(im, right + 8, x1, y, H, row[0][2] / row[0][4])
    side = [b for b in bs if b[3] < 55 and b[0] > right and y - 5 < b[1] < y + H]
    if x1 - right > 60:
        info = lines(im, side, (right + 6, y, x1, y + H), T, min_h=14)
    a = np.asarray(im.crop((x0, y - 27, x1, y - 4))).astype(int).max(2) < 150
    cols = np.flatnonzero(a.any(0))
    segs = np.split(cols, np.flatnonzero(np.diff(cols) > 9) + 1) if len(cols) else []
    for s in segs:
        if 14 < s[-1] - s[0] < 80:
            tags.append((x0 + (s[0] + s[-1]) / 2, im.crop((x0 + int(s[0]) - 5, y - 30, x0 + int(s[-1]) + 6, y - 2))))
    return dict(y=y, calls=calls, groups=[[t[0] for t in g] for g in tiles], xs=[[t[0] + t[2] / 2 for t in g] for g in groups], weak=max(t[1] for g in tiles for t in g), info=info, tags=tags, x=row[0][0])


def melds(im, x0, x1, y, H, tw):
    """Called sets right of the hand: frames of 2 upright tiles and one lying on its side."""
    a = np.asarray(im.crop((int(x0), y - 2, int(x1), y + H + 2))).astype(int).min(2) < 150
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    out = []
    for s in sorted(nd.find_objects(lab), key=lambda s: s[1].start):
        x, w = int(x0) + s[1].start, s[1].stop - s[1].start
        if s[0].stop - s[0].start < 0.7 * H or not 3.1 * tw < w < 3.8 * tw:
            continue
        side, best = w - 2 * tw, None
        for i in range(3):
            px, ts, cost = x, [], 0
            for j in range(3):
                if j == i:
                    r = im.crop((int(px), int(y + H - tw), int(px + side), y + H))
                    c = min((T.read(q, (0, 0, q.width, q.height)) for q in (r.rotate(90, expand=True), r.rotate(-90, expand=True))), key=lambda t: t[1])
                    px += side
                else:
                    c = T.read(im, (px, y, tw, H))
                    px += tw
                ts.append(c[0]); cost += c[1]
            if best is None or cost < best[0]:
                best = (cost, ts, i)
        out.append((best[1], best[0]))
    return out


def flow(first, last):
    items = []
    for n, im in pages("yaku", first, last):
        odd = n % 2
        x0, x1 = (196, 1232) if odd else (66, 1106)
        a = np.asarray(im).astype(int)
        bs = [b for b in find(im) if x0 - 20 < b[0] < x1 + 20]
        marks_ = L.read(im)
        T.at = {}
        big = [b for b in bs if b[3] >= 58 and T.read(im, split(b)[0])[1] < 0.24]
        rows = []
        for b in sorted(big, key=lambda b: b[1]):
            r = next((r for r in rows if abs(r[0][1] - b[1]) < 12), None)
            r.append(b) if r else rows.append([b])
        rows = [r for r in rows if sum(b[4] for b in r) >= 4]
        label = {}
        for r in rows:
            y0, y1 = r[0][1], r[0][1] + r[0][3]
            for m in marks_:
                if y0 < m[1] + m[3] / 2 < y1 and m[0] < min(b[0] for b in r):
                    label[y0] = m[4]
        inline = [m for m in marks_ if not any(r[0][1] - 5 < m[1] + m[3] / 2 < r[0][1] + r[0][3] + 5 and m[0] < min(b[0] for b in r) for r in rows)]
        T.at = {(m[0], m[1]): m[4] for m in inline}
        bs = bs + [(m[0], m[1], m[2], m[3], 1) for m in inline]
        # white-on-black titles
        dark = (a[:, x0 + 60:x1 - 300].max(2) < 90).mean(1) > 0.45
        for t0, t1 in runs(dark, 12):
            if t1 - t0 >= 40 and t0 > 120:
                c = im.crop((x0, t0, x1, t1))
                items.append(("title", n, ImageOps.invert(c.convert("L")).convert("RGB")))
                bs = [b for b in bs if not (t0 - 5 <= b[1] <= t1)]
                im.paste((255, 255, 255), (x0 - 20, t0 - 8, x1 + 20, t1 + 9))
                items[-1] += (t0,)
        rows = [r for r in rows if r[0] in bs]
        titles = [(i[3], i[:3]) for i in items if i[0] == "title" and i[1] == n]
        items = [i for i in items if not (i[0] == "title" and i[1] == n)]
        im = erase(im, 500, 140)
        y = 150
        marks = sorted([(r[0][1], r) for r in rows] + titles, key=lambda t: t[0]) + [(1790, None)]
        for top, r in marks:
            end = top - (32 if r and r[0] != "title" else 0)
            end = max([end] + [b[1] + b[3] + 1 for b in bs if b[3] < 58 and b[1] < end < b[1] + b[3] and b[1] + b[3] < top])
            if top - y > 40:
                for ln in lines(im, [b for b in bs if b[3] < 58], (x0, y, x1, end), T, min_h=16):
                    ln["pink"] = colour(im, (ln["x"], ln["y"], ln["end"], ln["b"]))
                    items.append(("line", n, ln))
            if r and r[0] == "title":
                items.append(r)
                y = top + 60
            elif r:
                h = hand_row(im, bs, r, x0, x1)
                h["label"] = label.get(r[0][1], "")
                items.append(("hand", n, h))
                y = top + max(b[3] for b in r) + 8
    return items


CH = [(12, "一番"), (57, "两番"), (99, "三番以上"), (113, "役满"), (140, "麻将用语")]


def main():
    items = flow(12, 176)
    read([[v] for k, *r in items if k == "line" for v in [r[1]]] + [i[2]["info"] for i in items if i[0] == "hand"])
    ts = [i for i in items if i[0] == "title"]
    names = {id(i): t for i, (t, _) in zip(ts, reader.read([i[2] for i in ts]))}
    out, hands, para, full = [], [], [], None

    def close():
        for t in markup(para, 0):
            out.append(t)
        para.clear()

    for it in items:
        k, n, v = it[:3]
        if k == "title":
            close()
            out.append(f"@@ {n} {names[id(it)]}")
        elif k == "hand":
            close()
            v["tags"] = [(x, t.replace(" ", "")) for (x, _), (t, c) in zip(v["tags"], reader.read([c for _, c in v["tags"]])) if c > 0.4]
            hands.append(dict(page=n, groups=v["groups"], xs=v["xs"], weak=round(v["weak"], 2), info=" ".join(markup(v["info"], 0)), tags=[(float(x), t) for x, t in v["tags"]], calls=v["calls"], label=v["label"]))
            out.append(f"<h:{len(hands)}>")
        else:
            x0 = 206 if n % 2 else 80
            if v["pink"] > 0.6:
                close()
                out.append("### " + "".join(markup([v], 0)))
                continue
            bullet = v["parts"][0][0] == "text" and re.match(r"[・·•①-⑨]", v["parts"][0][1])
            if v["x"] > x0 + 24 or bullet:
                close()
            para.append(v)
            if v["end"] < x0 + 960:
                close()
    close()
    fix = lambda t: re.sub(r"^[·•]", "・", re.sub(r"り(?=[ャー])", "リ", t))
    out = [fix(t) for t in out]
    json.dump(hands, open(ROOT / "work" / "yaku.h.json", "w"), ensure_ascii=False)
    (ROOT / "work" / "yaku.draft.txt").write_text("\n".join(out))
    print("hands", len(hands), "weak", [(h["page"], h["weak"]) for h in hands if h["weak"] > 0.17][:30])
    from collections import Counter
    print(Counter(len(h["groups"]) for h in hands), Counter(sum(map(len, h["groups"])) + 3 * len(h["calls"]) for h in hands), Counter(t for h in hands for _, t in h["tags"]))
    print("titles", [names[id(i)] + f"@{i[1]}" for i in ts])


if __name__ == "__main__":
    main()
