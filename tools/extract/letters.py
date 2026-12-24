"""White letters on small black squares, used to name hands in the text."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

from scan import SHEETS, pages

S = 24


def find(im, lo=22, hi=48):
    """[(x, y, w, h, picture)]"""
    g = np.asarray(im.convert("L")).astype(float)
    c = np.asarray(im).astype(int)
    lab, _ = nd.label(g < 110)
    out = []
    for i, s in enumerate(nd.find_objects(lab), 1):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (lo <= h <= hi and 0.85 < w / h < 1.15):
            continue
        d = lab[s] == i
        if min(d[:3].any(0).mean(), d[-3:].any(0).mean(), d[:, :3].any(1).mean(), d[:, -3:].any(1).mean()) < 0.85 or not 0.55 < d.mean() < 0.95:
            continue
        p = c[s][d]
        if (p.max(1) - p.min(1)).mean() > 40:
            continue
        pic = np.asarray(Image.fromarray(g[s].astype("uint8")).resize((S, S), Image.BILINEAR)).astype(np.float32)[2:-2, 2:-2]
        pic = (pic - pic.min()) / (np.ptp(pic) + 1)
        out.append((s[1].start, s[0].start, w, h, pic))
    return out


def dist(p, T):
    best = np.full(len(T), 9.0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            best = np.minimum(best, np.abs(np.roll(p, (dy, dx), (0, 1))[None] - T)[:, 1:-1, 1:-1].mean((1, 2)))
    return best


class Letters:
    def __init__(self, book):
        z = np.load(Path(__file__).with_name(f"letters_{book}.npz"))
        self.T, self.names = z["T"], [str(n) for n in z["names"]]

    def read(self, im):
        """[(x, y, w, h, letter)]"""
        out = []
        for x, y, w, h, p in find(im):
            d = dist(p, self.T)
            j = int(d.argmin())
            if d[j] < 0.2 and self.names[j] != "x":
                out.append((x, y, w, h, self.names[j]))
        return out


if __name__ == "__main__":
    book, a, b, thr = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
    f = SHEETS / f"{book}.letters.npz"
    if len(sys.argv) > 5:
        z, names = np.load(f), sys.argv[5].split()
        assert len(names) == len(z["T"]), (len(names), len(z["T"]))
        np.savez_compressed(Path(__file__).with_name(f"letters_{book}.npz"), T=z["T"], names=np.array(names))
        sys.exit()
    T, cnt = [], []
    for n, im in pages(book, a, b):
        for *_, p in find(im):
            if T:
                d = dist(p, np.array(T))
                j = int(d.argmin())
                if d[j] < thr:
                    cnt[j] += 1
                    continue
            T.append(p), cnt.append(1)
    o = np.argsort(cnt)[::-1]
    np.savez(f, T=np.array(T)[o])
    sh = Image.new("RGB", (16 * 60, (len(o) + 15) // 16 * 76), "white")
    dr = ImageDraw.Draw(sh)
    for q, i in enumerate(o):
        sh.paste(Image.fromarray((T[i] * 255).astype("uint8")).resize((52, 52)), (q % 16 * 60 + 4, q // 16 * 76 + 16))
        dr.text((q % 16 * 60 + 4, q // 16 * 76 + 2), f"{q}:{cnt[i]}", fill="blue")
    sh.save(SHEETS / f"{book}.letters.png")
    print(book, "letters", sum(cnt), "groups", len(o))
