"""Horizontal running text with tiles printed inside it, for the second batch of books."""
import re

import numpy as np

from book300 import fix_kana, runs
from ocr import Reader
from scan import ROOT, split

reader = Reader(ROOT / "work" / "ocr_cache2.json")


def lines(im, boxes, rect, tiles, ink=170, gap=4, min_h=10, max_tile=0):
    """Printed lines inside rect: [{y, x, end, parts: [('text', crop) | ('tiles', names)]}]."""
    X0, Y0, X1, Y1 = map(int, rect)
    a = np.asarray(im.crop((X0, Y0, X1, Y1))).astype(int).min(2) < ink
    a[a.mean(1) > 0.85] = False
    inside = [b for b in boxes if X0 - 4 <= b[0] and b[0] + b[2] <= X1 + 4 and Y0 - 4 <= b[1] and b[1] + b[3] <= Y1 + 4 and (not max_tile or b[3] <= max_tile)]
    inside = [b for b in inside if all(d < 0.24 for _, d, _ in (tiles.read(im, t) for t in split(b)))]
    out = []
    for t, b in runs(a.any(1), gap):
        if b - t < min_h:
            continue
        t, b = t + Y0, b + Y0
        row = sorted(q for q in inside if t - 3 <= q[1] and q[1] + q[3] <= b + 3)
        parts, x, first, last = [], X0, None, X0
        for q in row + [None]:
            end = q[0] - 1 if q else X1
            seg = a[t - Y0:b - Y0, x - X0:max(0, end - X0)]
            cols = np.flatnonzero(seg.any(0))
            if len(cols) and cols[-1] - cols[0] >= 3:
                l, r = x + cols[0], x + cols[-1]
                parts.append(("text", im.crop((l - 5 if l - 5 >= x else x, t - 4, min(end, r + 7), b + 4))))
                first, last = l if first is None else first, r
            if q:
                parts.append(("tiles", [tiles.read(im, s)[0] for s in split(q)]))
                first, last = q[0] if first is None else first, q[0] + q[2]
                x = q[0] + q[2] + 1
        if parts:
            out.append(dict(y=t, b=b, x=first, end=last, parts=parts))
    return out


def read(blocks):
    """Replaces the text crops of many blocks (lists of lines) in one OCR run. Returns low-confidence notes."""
    jobs = [(ln, i) for bl in blocks for ln in bl for i, p in enumerate(ln["parts"]) if p[0] == "text"]
    low = []
    for (ln, i), (t, c) in zip(jobs, reader.read([ln["parts"][i][1] for ln, i in jobs])):
        if re.fullmatch(r"[一ー\-―－.・~〜]", t):
            t = "-"
        elif t in ("十", "+", "＋"):
            t = "+"
        elif t == "卜":
            t = "ト"
        elif c < 0.8:
            low.append((round(c, 2), t))
        ln["parts"][i] = ("text", t)
    return low


def join(block, full, brk="\n"):
    """One block as segments. A line that stops before x=full ends a paragraph."""
    segs = []
    for ln in block:
        for k, v in ln["parts"]:
            if k == "text":
                segs.append({"text": v})
            else:
                segs.append({"tile": v[0]} if len(v) == 1 else {"hand": v})
        if ln["end"] < full:
            segs.append({"text": brk})
    out = []
    for s in segs:
        if "text" in s and out and "text" in out[-1]:
            out[-1]["text"] += s["text"]
        else:
            out.append(dict(s))
    for s in out:
        if "text" in s:
            s["text"] = fix_kana(s["text"])
    if out and "text" in out[-1]:
        out[-1]["text"] = out[-1]["text"].rstrip("\n")
    return [s for s in out if s.get("text") != ""]


def erase(im, big_w=300, big_h=90, ink=170):
    """A copy without large outlines (speech bubbles, boxes), so the words inside can be read."""
    from scipy import ndimage as nd
    a = np.asarray(im).copy()
    lab, _ = nd.label(a.astype(int).min(2) < ink, structure=np.ones((3, 3)))
    for i, s in enumerate(nd.find_objects(lab), 1):
        if s[1].stop - s[1].start > big_w or s[0].stop - s[0].start > big_h:
            a[s][lab[s] == i] = 255
    from PIL import Image
    return Image.fromarray(a)


def compact(ts):
    """['1m','2m','3p'] -> '12m3p'."""
    out, run = "", ""
    for i, t in enumerate(ts):
        if t == "back":
            t = "□ "
        run += t[0]
        if i + 1 == len(ts) or (ts[i + 1][-1] if ts[i + 1] != "back" else " ") != t[1]:
            out, run = out + run + t[1].strip(), ""
    return out


def markup(block, full):
    """One block as course text: '5m' for a tile, '[234p]' for a group, one paragraph per line."""
    t = "".join(s["text"] if "text" in s else s["tile"] if "tile" in s else f"[{compact(s['hand'])}]" for s in join(block, full, "\v"))
    return [x.strip() for x in re.split("[\n\v]", t) if x.strip()]
