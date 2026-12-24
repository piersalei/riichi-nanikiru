"""Vertical text: every column is cut into character cells, which are laid out again as a horizontal line for OCR."""
import re

from PIL import Image

from book300 import runs
from ocr import Reader
from scan import ROOT, find, np, split

reader = Reader(ROOT / "work" / "ocr_cache_v.json")


def turn(cell, W):
    """Undo vertical forms: long dash, brackets, comma and full stop. Returns (glyph, vertical place 0..1)."""
    a = np.asarray(cell).astype(int).min(2) < 170
    ys, xs = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    if not len(ys):
        return None
    t, b, l, r = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
    g = cell.crop((l, t, r, b))
    h, w, ink = (b - t) / W, (r - l) / W, a[t:b, l:r].mean()
    if h > 0.6 and w < 0.3:
        return g.rotate(90, expand=True), 0.5  # ー
    if h < 0.42 and w < 0.42 and l > cell.width * 0.5 and t < cell.height * 0.45:
        return g, 0.95  # 、 。
    if 0.25 < h < 0.62 and 0.25 < w < 0.62 and ink < 0.42:
        top, bot, lef, rig = a[t:t + 3, l:r].any(0).mean(), a[b - 3:b, l:r].any(0).mean(), a[t:b, l:l + 3].any(1).mean(), a[t:b, r - 3:r].any(1).mean()
        if top > 0.85 and rig > 0.85 and bot < 0.5:
            return g.rotate(90, expand=True), 0.05  # 「
        if bot > 0.85 and lef > 0.85 and top < 0.5:
            return g.rotate(90, expand=True), 0.95  # 」
    if h < 0.42 and w > 0.7 and 0.08 < ink < 0.5 and h > 0.2:
        up = a[t:t + max(1, (b - t) // 3), l:r].any(0)
        mid = up[len(up) // 3:2 * len(up) // 3].mean()
        if (mid > 0.9 and t > cell.height * 0.45) or (mid < 0.2 and t < cell.height * 0.3 and b < cell.height * 0.6):
            return g.rotate(90, expand=True), 0.5  # （ ）
    return g, None


def relay(seg, P, shift=0.0):
    """One column piece (white background) as a horizontal line."""
    W = P * 0.92
    a = np.asarray(seg).astype(int).min(2) < 170
    rows = runs(a.any(1), 0)
    if not rows:
        return None
    cells, o = [], rows[0][0] - 1 - shift * P  # o: top of the current cell
    for t, b in rows:
        i = int(((t + b) / 2 - o) // P)
        if cells and i <= 0 and b - cells[-1][0] <= 1.06 * P:
            cells[-1][1] = max(cells[-1][1], b)
        else:
            if cells:
                o += max(1, i) * P
            cells.append([t, b, o])
        t0, b0 = cells[-1][:2]
        if b0 - t0 > 0.72 * P:  # a tall character fixes the grid again
            o = cells[-1][2] = (t0 + b0 - P) / 2
    H = int(W * 1.25)
    out = Image.new("RGB", (int(len(cells) * (W + 3)) + 12, H + 8), "white")
    x = 6
    for t, b, o in cells:
        top = int(max(0, min(t, o)))
        c = seg.crop((0, top, seg.width, max(b + 1, min(seg.height, int(top + P)))))
        c = np.asarray(c).copy()
        c[b - top:] = 255
        r = turn(Image.fromarray(c), W)
        if not r:
            continue
        g, place = r
        y = 4 + ((H - g.height) // 2 if place is None else int((H - g.height) * place))
        out.paste(g, (int(x + (0 if place in (0.95,) and g.width < W * 0.5 else max(0, (W - g.width) / 2))), max(0, y)))
        x += (W + 3) * (0.62 if place == 0.95 and g.width < W * 0.5 else 1)
    return out.crop((0, 0, int(x) + 6, out.height))


def columns(im, rect, tiles_at, gap=6, min_w=14):
    """Columns right to left: {x, x1, y, end, w, red, parts: [('text', strip) | ('tiles', names)]}. tiles_at: [(box, names)]."""
    X0, Y0, X1, Y1 = rect
    band = im.crop(rect)
    px = np.asarray(band).astype(int)
    a = px.min(2) < 170
    out = []
    for c0, c1 in runs(a.any(0), gap)[::-1]:
        if c1 - c0 < min_w:
            continue
        inside = sorted([(b, n) for b, n in tiles_at if b[0] + b[2] > X0 + c0 - 2 and b[0] < X0 + c1 + 2 and Y0 - 3 <= b[1] <= Y1], key=lambda t: t[0][1])
        sub = px[:, c0:c1]
        ink = sub.min(2) < 170
        for (x, y, w, h, n), _ in inside:
            ink[max(0, y - Y0 - 2):y - Y0 + h + 2] = False
        glyph = ink.any(0)
        g0, g1 = (np.flatnonzero(glyph)[[0, -1]] if glyph.any() else (0, c1 - c0 - 1))
        col = dict(x=X0 + c0, x1=X0 + c1, w=int(g1 - g0 + 1), parts=[], y=None, end=None)
        inkpx = sub[ink]
        col["red"] = float(((inkpx[:, 0] - inkpx[:, 1] > 90)).mean()) if len(inkpx) > 20 else 0
        bold = ink.mean()
        y = 0
        for b, names in inside + [(None, None)]:
            stop = b[1] - Y0 - 1 if b else Y1 - Y0
            if stop > y:
                seg = np.full((stop - y, c1 - c0 + 8, 3), 255, np.uint8)
                part = px[y:stop, c0:c1].astype(np.uint8)
                seg[:, 4:4 + c1 - c0] = part
                rows = np.flatnonzero((part.min(2) < 170).any(1))
                if len(rows) and rows[-1] - rows[0] >= 3:
                    col["parts"].append(("text", Image.fromarray(seg), int(g1 - g0 + 1)))
                    col["y"] = Y0 + y + int(rows[0]) if col["y"] is None else col["y"]
                    col["end"] = Y0 + y + int(rows[-1])
            if b:
                col["parts"].append(("tiles", names))
                col["y"] = b[1] if col["y"] is None else col["y"]
                col["end"] = b[1] + b[3]
                y = b[1] + b[3] - Y0 + 1
        if col["parts"]:
            out.append(col)
    return out


def read(cols, pitch):
    """OCR of all text parts. pitch(col) gives the character pitch in pixels."""
    jobs = []
    for c in cols:
        for i, p in enumerate(c["parts"]):
            if p[0] == "text":
                r = relay(p[1], pitch(c))
                if r is None:
                    c["parts"][i] = ("text", "")
                else:
                    jobs.append((c, i, r, p[1]))
    low, best = [], [list(r) for r in reader.read([j[2] for j in jobs])]
    for shift in (0.08, 0.16, 0.26, 0.36, 0.48):  # a column whose first character is small starts off the grid
        weak = [k for k, (t, v) in enumerate(best) if v < 0.93]
        again = [relay(jobs[k][3], pitch(jobs[k][0]), shift) for k in weak]
        for k, (t, v) in zip(weak, reader.read(again)):
            if v > best[k][1]:
                best[k] = [t, v]
    for (c, i, *_), (t, v) in zip(jobs, best):
        c["parts"][i] = ("text", t)
        if v < 0.8:
            low.append((round(v, 2), t))
    return low
