"""Find printed mahjong tiles in a page image and recognise them by template matching."""
import site
import sys

sys.path.append(site.getusersitepackages())
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ASPECT = 0.7215  # tile width / height in both books
FW, FH = 28, 38  # normalised tile size
PAD = 2  # shift search, in normalised pixels
TEMPLATES = Path(__file__).with_name("templates.npz")


def find_boxes(im, min_h=22, thr=140):
    """Tile frames as (x, y, w, h, n). Touching tiles come back as one box holding n tiles."""
    a = np.asarray(im).astype(int)
    dark = a.max(2) < thr
    lab, _ = nd.label(dark, structure=np.ones((3, 3)))
    out = []
    for s in nd.find_objects(lab):
        y, x = s[0].start, s[1].start
        h, w = s[0].stop - y, s[1].stop - x
        if h < min_h or h > 100 or w < 0.6 * h:
            continue
        r = w / (h * ASPECT)
        n = round(r)
        if n < 1 or abs(r - n) > 0.06 * n + 0.1:
            continue
        d = dark[s]
        e = max(2, h // 16)
        cx = slice(int(w * 0.5 - h * 0.2), int(w * 0.5 + h * 0.2)) if n == 1 else slice(h // 4, w - h // 4)
        cy = slice(int(h * 0.2), int(h * 0.8))
        edges = (d[:e, cx].any(0), d[-e:, cx].any(0), d[cy, :e].any(1), d[cy, -e:].any(1))
        if min(v.mean() for v in edges) < 0.8 or d.mean() > 0.62:
            continue
        out.append((x, y, w, h, n))
    return sorted(out, key=lambda b: (b[1], b[0]))


def split(box):
    x, y, w, h, n = box
    return [(x + i * w / n, y, w / n, h) for i in range(n)]


def feature(im, b):
    """Tile interior, with a PAD border so classify() can try small shifts."""
    x, y, w, h = b
    mx, my = w * 0.09, h * 0.07
    sx, sy = (w - 2 * mx) / FW, (h - 2 * my) / FH
    box = (x + mx - PAD * sx, y + my - PAD * sy, x + w - mx + PAD * sx, y + h - my + PAD * sy)
    t = im.resize((FW + 2 * PAD, FH + 2 * PAD), Image.BICUBIC, box=box) if min(box) >= 0 else im.crop(tuple(map(int, box))).resize((FW + 2 * PAD, FH + 2 * PAD))
    return np.asarray(t).astype(np.float32) / 255


def shifts(f):
    return np.stack([f[j:j + FH, i:i + FW].ravel() for j in range(2 * PAD + 1) for i in range(2 * PAD + 1)])


def centre(f):
    return f[PAD:PAD + FH, PAD:PAD + FW].ravel()


def distances(f, T):
    s = shifts(f)
    d2 = (s ** 2).sum(1)[:, None] + (T ** 2).sum(1)[None] - 2 * s @ T.T
    return np.sqrt(np.maximum(d2.min(0), 0) / T.shape[1])


_cache = None


def classify(im, b, allowed=None):
    """(tile, distance, margin to the best different tile), optionally limited to some tiles."""
    global _cache
    if _cache is None:
        z = np.load(TEMPLATES)
        _cache = z["T"].astype(np.float32), [str(x) for x in z["names"]]
    T, names = _cache
    d = distances(feature(im, b), T)
    best = {}
    for v, n in zip(d, names):
        if allowed and n not in allowed:
            continue
        best[n] = min(v, best.get(n, 9))
    (n1, d1), (_, d2) = (sorted(best.items(), key=lambda t: t[1]) + [("", 9)])[:2]
    return n1, float(d1), float(d2 - d1)
