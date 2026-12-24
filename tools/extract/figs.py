"""Hands and ponds printed on their side in vertical text, and any strip where one tile lies down."""
import re

import numpy as np
from PIL import Image
from scipy import ndimage as nd


def decode(im, x, y, w, H, T, tw):
    """One row of touching tiles, at most one of them lying: [(name, distance, lying)] or None."""
    best = None
    for lie in (0, 1):
        u = round((w - lie * H) / tw)
        if u < 0 or u + lie < 1:
            continue
        t = (w - lie * H) / u if u else tw
        if u and abs(t - tw) > 0.07 * tw or not u and abs(w - H) > 0.1 * H:
            continue
        for pos in range(u + 1) if lie else [None]:
            px, out = x, []
            for i in range(u + lie):
                if i == pos:
                    r = im.crop((int(px), int(y + H - t), int(px + H), int(y + H)))
                    n, d = min(((q[0], q[1]) for q in (T.read(p, (0, 0, p.width, p.height)) for p in (r.rotate(90, expand=True), r.rotate(-90, expand=True)))), key=lambda q: q[1])
                    out.append((n, d, True))
                    px += H
                else:
                    n, d, _ = T.read(im, (px, y, t, H))
                    out.append((n, d, False))
                    px += t
            m = np.mean([o[1] for o in out])
            if best is None or m < best[0]:
                best = (m, out)
    return best[1] if best and best[0] < 0.26 and max(o[1] for o in best[1]) < 0.36 else None


def strips(im, T, H, tw, tol=0.06):
    """[(x, y, w, tiles)] for every strip of the page whose tiles stand upright in im and are H high."""
    a = np.asarray(im).astype(int).min(2) < 150
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    out = []
    for i, s in enumerate(nd.find_objects(lab), 1):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        k = round(h / H)
        if k < 1 or k > 4 or abs(h / k - H) > tol * H + 1 or w < 0.9 * tw or w > 15 * tw:
            continue
        d = lab[s] == i
        for r in range(k):
            y0 = int(r * h / k)
            cols = np.flatnonzero(d[y0 + 6:int((r + 1) * h / k) - 6].any(0))
            if not len(cols):
                continue
            x, x1 = s[1].start + cols[0], s[1].start + cols[-1] + 1
            t = decode(im, x, s[0].start + r * h / k, x1 - x, h / k, T, tw)
            if t:
                out.append((int(x), int(s[0].start + r * h / k), int(x1 - x), t))
    return sorted(out, key=lambda s: (s[1], s[0]))
