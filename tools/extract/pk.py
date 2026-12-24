"""牌効率 (textbook): page images work/imgpk/p-NNN.jpeg (NNN = printed page) → work/pk.pages.json."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import tiles
from ocr import Reader
from tiles import *

tiles.TEMPLATES = Path(__file__).with_name("templates_pk.npz")
X0, X1 = 118, 978


def runs(v, gap):
    out, start, last = [], None, None
    for i in np.flatnonzero(v):
        if start is None:
            start = i
        elif i - last > gap:
            out.append((int(start), int(last) + 1)); start = i
        last = i
    return out + ([(int(start), int(last) + 1)] if start is not None else [])


def boxes_of(im):
    """Tile strips as (x, y, w, h, names); shapes that are not tiles are dropped."""
    out = []
    for b in find_boxes(im, 20):
        names = [classify(im, s)[0] for s in split(b)]
        if names.count("?") == 0:
            out.append((*b[:4], names))
    return out


def lines(im, boxes, y0, y1, x0=X0, x1=X1, ink=150, gap=5):
    """[(pieces, top, bottom, left, right)] with pieces ('text', crop) or ('tiles', names)."""
    if y1 - y0 < 9 or x1 - x0 < 12:
        return []
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(int).min(2) < ink
    out = []
    inside = [b for b in boxes if y0 - 3 <= b[1] and b[1] + b[3] <= y1 + 3 and x0 - 4 <= b[0] < x1]
    for t, b in runs(a.any(1), gap):
        if b - t < 9:
            continue
        t, b = t + y0, b + y0
        row = sorted(q for q in inside if t - 3 <= q[1] and q[1] + q[3] <= b + 3)
        parts, x = [], x0
        for q in row + [None]:
            end = q[0] - 1 if q else x1
            seg = a[t - y0:b - y0, x - x0:max(0, end - x0)]
            for l, r in runs(seg.any(0), 40):  # wide gaps separate columns
                if r - l >= 4 and min(end, x + r + 6) - max(x0 - 6, x + l - 5) >= 4:
                    parts.append(("text", im.crop((max(x0 - 6, x + l - 5), t - 4, min(end, x + r + 6), b + 4)), x + l, x + r))
            if q:
                parts.append(("tiles", q[4], q[0], q[0] + q[2])); x = q[0] + q[2] + 1
        if parts:
            out.append((parts, t, b, parts[0][2], parts[-1][3]))
    return out


def tables(im, boxes):
    """Ruled tables as (top, bottom, xs, ys) grid positions."""
    a = np.asarray(im).astype(int).max(2) < 110
    for x, y, w, h, _ in boxes:
        a[y - 2:y + h + 3, x - 2:x + w + 3] = False
    ys = [t for t, b in runs(a[:, 125:965].mean(1) > .45, 1) if b - t <= 4 and t > 90]
    out, group = [], []
    for y in ys + [10 ** 6]:
        if group and y - group[-1] > 130:
            if len(group) >= 3:
                t, b = group[0], group[-1]
                xs = [(l + r) // 2 for l, r in runs(a[t:b].mean(0) > .8, 2)]
                if len(xs) >= 3:
                    out.append((t, b, xs, group))
            group = []
        group.append(y)
    return out


def zones(im):
    """Example frames (magenta rules), the grey glossary box and the pink point box as y ranges."""
    a = im.astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 180) & (g < 90) & (b > 90) & (b < 200)
    rules = [(t + b) // 2 for t, b in runs(mag[:, 135:955].mean(1) > 0.8, 2)]
    ex = []
    i = 0
    while i + 1 < len(rules):
        if 100 < rules[i + 1] - rules[i] < 260 and rules[i] > 60 and mag[rules[i]:rules[i + 1], 955:968].any(1).mean() > .8:
            ex.append((int(rules[i]), int(rules[i + 1]))); i += 2
        else:
            i += 1
    grey = (abs(r - g) < 6) & (abs(g - b) < 6) & (r > 205) & (r < 232)
    pink = (r > 235) & (g > 180) & (g < 215) & (b > 200) & (b < 235)
    band = lambda m, lo: [z for z in runs(m > lo, 60) if z[1] - z[0] > 40 and z[0] > 640]
    boxes = []
    for t, b in band(grey[:, 130:930].mean(1), .35):
        cols = runs(grey[t:b].mean(0) > .45, 60)
        l, r = max(cols, key=lambda c: c[1] - c[0]) if cols else (130, 930)
        boxes.append((t, b, l, r))
    return ex, boxes, band(pink[:, 120:960].mean(1), .02)


def page(im, n):
    B = boxes_of(im); T = tables(im, B)
    plain = np.asarray(im).copy()
    for t, b, _, _ in T:
        plain[t - 3:b + 4] = 255
    ex, grey, pink = zones(plain)
    a = np.asarray(im).astype(int)
    corner = a[4:200, 4:150]
    theme = ((corner[..., 0] > 190) & (corner[..., 1] < 140) & (corner[..., 2] > 90)).mean() > .3
    out = dict(page=n, theme=bool(theme), items=[])
    top = 236 if theme else 90
    if theme:
        out["title"] = lines(im, [], 112, 206, 186, 970, 110, 12)
    end = min([z[0] - 4 for z in grey] + [z[0] for z in pink] + [1490])
    def body(y0, y1):
        for t, b, xs, ys in T:
            if y0 <= t < y1:
                body(y0, t - 4)
                rows = [[lines(im, B, r0 + 3, r1 - 2, l + 4, r - 3) for l, r in zip(xs, xs[1:])] for r0, r1 in zip(ys, ys[1:])]
                out["items"].append(("table", rows)); body(b + 4, y1); return
        out["items"].extend(("line", l) for l in lines(im, B, y0, y1))
    y = top
    for ft, fb in ex:
        t, b = ft - 8, fb + 6
        body(y, t)
        hand = [q for q in B if ft < q[1] < fb and q[3] > 50]; dora = [q for q in B if ft < q[1] < fb and q[3] <= 50]
        head = lines(im, [], ft + 4, max(ft + 46, min([q[1] for q in hand] + [fb]) - 4), 128, min([q[0] for q in dora] + [955]) - 4, 150, 12)
        out["items"].append(("ex", dict(y=ft, label=im.crop((130, ft + 2, 246, ft + 44)), cond=im.crop((250, ft + 8, max(262, min([q[0] for q in dora] + [955]) - 4), ft + 52)),
                                          hand=[t for q in sorted(hand) for t in q[4]], groups=[q[4] for q in sorted(hand)], dora=[t for q in dora for t in q[4] if t != "back"])))
        y = b
    body(y, end)
    for z in grey:
        if z[1] > z[0]:
            out["items"] += [("term", l) for l in lines(im, B, z[0] + 34, z[1] - 4, z[2] + 6, z[3] - 6, 120)]
    for z in pink:
        if z[1] > z[0]:
            out["items"] += [("point", l) for l in lines(im, B, z[0] + 14, z[1] - 12, 140, 950, 110)]
    if n >= 8:
        out["items"] += [("answer", l) for l in lines(im, B, 1494, 1540, 130, 1000, 120)]
    return out


def main(work):
    work = Path(work); rd = Reader(work / "ocr_cache.json"); P = []
    for n in range(8, 196):
        im = Image.open(work / f"imgpk/p-{n:03d}.jpeg").convert("RGB")
        P.append(page(im, n))
    jobs = []
    def walk(l):
        jobs.extend(p[1] for p in l[0] if p[0] == "text")
    for p in P:
        for l in p.get("title", []): walk(l)
        for k, v in p["items"]:
            if k == "ex": jobs += [v["label"], v["cond"]]
            elif k == "table": [walk(l) for row in v for cell in row for l in cell]
            else: walk(v)
    print("text pieces", len(jobs), flush=True)
    res = iter(rd.read(jobs))
    low = []
    def read(l, n):
        segs = []
        for p in l[0]:
            if p[0] == "text":
                t, c = next(res); segs.append(dict(text=t, x=p[2], r=p[3], c=c))
                if c < .8: low.append((n, t, c))
            else: segs.append(dict(tiles=p[1], x=p[2], r=p[3]))
        return dict(y=l[1], b=l[2], x=int(l[3]), r=int(l[4]), segs=segs)
    for p in P:
        if "title" in p: p["title"] = [read(l, p["page"]) for l in p["title"]]
        items = []
        for k, v in p["items"]:
            if k == "ex":
                v["label"], v["cond"] = next(res), next(res); items.append([k, v])
            elif k == "table": items.append([k, [[[read(l, p["page"]) for l in cell] for cell in row] for row in v]])
            else: items.append([k, read(v, p["page"])])
        p["items"] = items
    (work / "pk.pages.json").write_text(json.dumps(P, ensure_ascii=False))
    print("pages", len(P), "themes", sum(p["theme"] for p in P), "examples", sum(k == "ex" for p in P for k, _ in p["items"]), "low", len(low), low[:60])


if __name__ == "__main__":
    main(sys.argv[1])
