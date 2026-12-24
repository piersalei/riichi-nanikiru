"""多井隆晴's books with vertical text (muteki, muhai; jissen uses the parts): pages -> work/<id>.items.json, in reading order."""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import ImageOps
from scipy import ndimage as nd

from book300 import runs
from figs import strips
from ocr import Reader
from prose import compact, erase, lines, markup
from prose import read as read_lines
from scan import PAGES, ROOT, Image, Tiles, find, np, split
from vertical import columns, read, relay
from vertical import reader as vreader

T = Tiles("gundo")
SIZE = {"muteki": (79, 53), "muhai": (92, 61), "jissen": (69, 46)}
PITCH = lambda c: c["w"] * 1.02 if c["w"] > 38 else 34.1
tagreader = Reader(ROOT / "work" / "ocr_cache2.json")


def tile_boxes(im):
    """Tiles printed inside vertical text."""
    out = []
    for b in find(im, lo=44, hi=62):
        if b[4] == 1:
            n, d, _ = T.read(im, b[:4])
            if d < 0.26:
                out.append((b, [n]))
    a = np.asarray(im).astype(int).min(2) < 150  # tiles stacked without a gap
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    for s in nd.find_objects(lab):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        k = round(h / 54.5)
        if 34 <= w <= 42 and 2 <= k <= 6 and abs(h / k - 54.5) < 3:
            r = [T.read(im, (s[1].start, s[0].start + i * h / k, w, h / k)) for i in range(k)]
            if max(q[1] for q in r) < 0.26:
                out.append(((s[1].start, s[0].start, w, h, k), [q[0] for q in r]))
    return out


def figures(im, bk):
    """Hands and ponds on their side: [(x0, x1, y0, y1, rows)], rows as [{x, tiles, tags}] in page coordinates of the turned page."""
    H, tw = SIZE[bk]
    R = im.rotate(90, expand=True)
    st = strips(R, T, H, tw)
    figs = []
    for s in st:
        f = next((f for f in figs if s[1] - f["y1"] < 75 and s[1] > f["y0"] - 20), None)
        if not f:
            f = dict(y0=s[1], y1=s[1] + H, x0=s[0], x1=s[0] + s[2], rows=[])
            figs.append(f)
        f["y1"], f["x0"], f["x1"] = max(f["y1"], s[1] + H), min(f["x0"], s[0]), max(f["x1"], s[0] + s[2])
        a = np.asarray(R.crop((s[0], s[1] - 34, s[0] + s[2], s[1] - 3))).astype(int).max(2) < 150
        cols = np.flatnonzero(a.any(0))
        tags = []
        for g in np.split(cols, np.flatnonzero(np.diff(cols) > 14) + 1) if len(cols) else []:
            if 12 < g[-1] - g[0] < 130:
                tags.append((float(g[0] + g[-1]) / 2, R.crop((s[0] + int(g[0]) - 5, s[1] - 36, s[0] + int(g[-1]) + 6, s[1] - 1))))
        f["rows"].append(dict(x=s[0], y=s[1], w=s[2], tiles=[t[0] for t in s[3]], weak=round(max(t[1] for t in s[3]), 2), lying=next((i for i, t in enumerate(s[3]) if t[2]), -1), tags=tags))
    W = im.width
    return [dict(x0=W - f["y1"], x1=W - f["y0"] + 34, y0=f["x0"], y1=f["x1"], rows=f["rows"]) for f in figs]


def panels(im):
    """Black label boxes: [(x0, y0, x1, y1)]."""
    a = np.asarray(im).astype(int).max(2) < 75
    b = nd.binary_opening(a, structure=np.ones((25, 25)))
    lab, _ = nd.label(b)
    out = []
    for s in nd.find_objects(lab):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if w > 60 and h > 200 and w < 260:
            out.append((s[1].start, s[0].start, s[1].stop, s[0].stop))
    # pieces of one panel around its letters
    res = []
    for p in sorted(out):
        q = next((q for q in res if p[0] < q[2] + 30 and p[1] < q[3] + 30 and q[1] < p[3] + 30), None)
        if q:
            res[res.index(q)] = (min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3]))
        else:
            res.append(p)
    return res


def cream(im):
    """The pale yellow box with the conclusion."""
    a = np.asarray(im).astype(int)
    m = (a[:, :, 0] > 245) & (a[:, :, 1] > 243) & (a[:, :, 2] < 242) & (a[:, :, 2] > 205)
    lab, _ = nd.label(nd.binary_opening(m, structure=np.ones((9, 9))))
    best = max(((s[0].stop - s[0].start) * (s[1].stop - s[1].start), s) for s in nd.find_objects(lab)) if lab.max() else None
    if not best or best[0] < 90000:
        return None
    s = best[1]
    return s[1].start, s[0].start, s[1].stop, s[0].stop


def invert(im, box):
    """Yellow or white letters on black as black on white."""
    c = np.asarray(im.crop(box)).astype(int)
    g = 255 - np.minimum(c[:, :, 0], c[:, :, 1])
    return Image.fromarray(np.repeat(g[:, :, None], 3, 2).astype("uint8"))


def page(bk, n):
    im = Image.open(PAGES / bk / f"{n:03d}.jpg").convert("RGB")
    a = np.asarray(im).astype(int)
    out = []
    top = a[200:420, 200:1100]
    if ((top.max(2) - top.min(2)) > 120).mean() > 0.3 and (a[60:180, 200:1100].min(2) > 240).mean() > 0.95:
        return title(im, n)
    is_table = (a[80:860, 200:1040].max(2) < 110).mean() > 0.35
    clean = im.copy()
    if is_table:
        out.append(("table", n))
        L = lines(im, [b for b in find(im, lo=16, hi=30)], (40, 962, 1290, 1036), Tiles("gundo"), min_h=9, gap=2)
        out.append(("caption", L))
    figs = figures(im, bk)
    for f in figs:
        clean.paste((255, 255, 255), (int(f["x0"]) - 2, int(f["y0"]) - 12, int(f["x1"]) + 2, int(f["y1"]) + 12))
    ps = panels(clean) if not is_table else [p for p in panels(clean) if p[1] > 950]
    box = cream(im)
    if box:
        clean.paste((255, 255, 255), (box[0] - 45, box[1] - 60, box[2] + 45, box[3] + 40))
    for p in ps:
        clean.paste((255, 255, 255), (p[0] - 24, p[1] - 24, p[2] + 24, p[3] + 24))
    tb = [b for b in tile_boxes(clean)]
    for y0, y1 in ((165, 900), (1040, 1775)):
        if is_table and y0 < 900:
            continue
        band = erase(clean, 150, 320)
        items = []
        for c in columns(band, (40, y0, 1290, y1), tb):
            if c["y"] is None or c["w"] < 12:
                continue
            items.append((c["x"], "col", c))
        for f in figs:
            if y0 - 40 < f["y0"] < y1:
                items.append((f["x0"], "fig", f))
        for p in ps:
            if y0 - 60 < p[1] < y1:
                items.append((p[0], "panel", p))
        if box and y0 - 60 < box[1] < y1:
            items.append((box[0], "box", box))
        for x, k, v in sorted(items, key=lambda t: -t[0]):
            if k == "panel":
                m = (v[0] + v[2]) // 2
                c = columns(ImageOps.expand(invert(im, (m - 32, v[1] + 30, m + 32, v[3] - 30)), 6, "white"), (0, 0, 76, v[3] - v[1] - 48), [])
                out.append(("panel", sorted(c, key=lambda c: -c["w"])[:1]))
            elif k == "box":
                crop = im.crop(v)
                g = np.asarray(crop).astype(int)
                m = np.where((g.max(2) < 110)[:, :, None], g, 255).astype("uint8")
                for x0, x1 in runs((m[30:].min(2) < 170).any(0), 8):  # the portrait below the words
                    rs = runs((m[30:, x0:x1].min(2) < 170).any(1), 60)
                    if len(rs) > 1:
                        m[30 + rs[0][1] + 1:, x0:x1] = 255
                c = columns(Image.fromarray(m), (0, 30, crop.width, crop.height), [(b, t) for b, t in tile_boxes(crop)], gap=8, min_w=30)
                out.append(("box", c))
            else:
                out.append((k, v if k == "fig" else dict(v, band=y0)))
    return out


def title(im, n):
    a = np.asarray(im).astype(int)
    out = []
    # the heading is dark on white (muteki) or white on red (muhai)
    band = im.crop((230, 290, 1090, 410))
    b = np.asarray(band).astype(int)
    if (b.min(2) > 235).mean() > 0.3:
        g = np.where((b.max(2) < 120)[:, :, None], b, 255)
    else:
        g = np.repeat((255 - b[:, :, 2])[:, :, None], 3, 2)
        g = np.where(g > 120, 255, g)
    out.append(("title", Image.fromarray(g.astype("uint8"))))
    for k, x0, x1 in (("q", 680, 1085), ("a", 222, 626)):
        c = im.crop((x0, 700, x1, 1690))
        out.append((k, columns(c, (0, 0, x1 - x0, 990), [(b, t) for b, t in tile_boxes(c)], gap=8, min_w=20)))
    return out


def main(bk):
    ns = list(range(12, len(list((PAGES / bk).glob("*.jpg"))) - 3))
    with ProcessPoolExecutor(8) as ex:
        pages = list(zip(ns, ex.map(page, [bk] * len(ns), ns)))
    cols, caps, tags = [], [], []
    for n, its in pages:
        for k, v in its:
            if k == "col":
                cols.append(v)
            elif k in ("panel", "box", "q", "a"):
                cols += v
            elif k == "caption":
                caps.append(v)
            elif k == "fig":
                tags += [(r, i) for r in v["rows"] for i in range(len(r["tags"]))]
    low = read(cols, PITCH)
    read_lines(caps)
    for (r, i), (t, c) in zip(tags, tagreader.read([r["tags"][i][1] for r, i in tags])):
        r["tags"][i] = (round(r["tags"][i][0]), t.replace(" ", "") if c > 0.4 else "?")
    tt = [v for n, its in pages for k, v in its if k == "title"]
    names = iter([t for t, _ in tagreader.read(tt)])
    txt = lambda c: "".join(p[1] if p[0] == "text" else p[1][0] if len(p[1]) == 1 else f"[{compact(p[1])}]" for p in c["parts"])
    out = []
    for n, its in pages:
        r = []
        for k, v in its:
            if k == "col":
                r.append((k, dict(t=txt(v), red=round(v["red"], 2), x=v["x"], y=v["y"], end=v["end"], w=v["w"], band=v["band"])))
            elif k in ("panel", "box", "q", "a"):
                r.append((k, [txt(c) for c in v]))
            elif k == "caption":
                r.append((k, markup(v, 9999)))
            elif k == "title":
                r.append((k, next(names)))
            elif k == "fig":
                r.append((k, dict(rows=v["rows"], y0=int(v["y0"]))))
            else:
                r.append((k, v))
        out.append((n, r))
    json.dump(out, open(ROOT / "work" / f"{bk}.items.json", "w"), ensure_ascii=False, default=float)
    from collections import Counter
    print(bk, "pages", len(out), Counter(k for _, r in out for k, _ in r), "low", len(low), low[:12])


if __name__ == "__main__":
    main(sys.argv[1])
