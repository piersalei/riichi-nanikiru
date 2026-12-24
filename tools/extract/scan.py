"""Second batch of books: find tiles on a scanned page in any colour, and recognise them with one template set per book."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

from tiles import FH, FW, centre, distances, feature

ROOT = Path(__file__).resolve().parents[2]
PAGES = ROOT / "work" / "b1"
SHEETS = ROOT / "work" / "sheets"


def pages(book, start=0, stop=None):
    for p in sorted((PAGES / book).glob("*.jpg"))[start:stop]:
        yield int(p.stem), Image.open(p).convert("RGB")


def count(d, aspect, tol):
    """How many tiles a frame holds: the number whose dividers fall on dark columns."""
    h, w = d.shape
    if w < h:
        return 1 if abs(w / h - aspect) < tol else 0
    col = d[int(h * 0.12):int(h * 0.88)].mean(0)
    best = (0.8, 0)
    for n in range(max(2, int(w / h / (aspect + tol))), min(15, int(w / h / (aspect - tol)) + 1) + 1):
        if abs(w / n / h - aspect) < tol:
            best = max(best, (np.mean([col[max(0, round(i * w / n) - 2):round(i * w / n) + 3].max() for i in range(1, n)]), n))
    return best[1]


def find(im, lo=20, hi=130, aspect=0.715, thr=150, tol=0.075, y0=0, y1=None):
    """Tile frames as (x, y, w, h, n), frames of any dark or saturated colour. Touching tiles are one box."""
    a = np.asarray(im).astype(int).min(2)
    lab, _ = nd.label(a < thr, structure=np.ones((3, 3)))
    out = []
    for i, s in enumerate(nd.find_objects(lab), 1):
        y, x = s[0].start, s[1].start
        h, w = s[0].stop - y, s[1].stop - x
        if not lo <= h <= hi or w < 0.6 * h or y < y0 or (y1 and y > y1):
            continue
        d = lab[s] == i
        e = max(2, h // 14)
        c = slice(int(w * 0.5 - h * 0.2), int(w * 0.5 + h * 0.2)) if w < h else slice(h // 4, w - h // 4)
        v = slice(int(h * 0.2), int(h * 0.8))
        if min(m.mean() for m in (d[:e, c].any(0), d[-e:, c].any(0), d[v, :e].any(1), d[v, -e:].any(1))) < 0.85:
            continue
        if (a[s] < thr).mean() > 0.7:
            continue
        n = count(a[s] < thr, aspect, tol)
        if not n:
            continue
        out.append((x, y, w, h, n))
    inner = lambda b: any(o is not b and o[0] <= b[0] and o[1] <= b[1] and o[0] + o[2] >= b[0] + b[2] and o[1] + o[3] >= b[1] + b[3] for o in out)
    return sorted((b for b in out if not inner(b)), key=lambda b: (b[1], b[0]))


def split(b):
    x, y, w, h, n = b
    return [(x + i * w / n, y, w / n, h) for i in range(n)]


def cluster(book, thr, items, cols=24):
    """Group tile pictures by look and draw a numbered sheet, so that each group is named once by eye."""
    T, cnt, src = np.zeros((0, FW * FH * 3), np.float32), [], []
    for f, tag in items:
        if len(T):
            d = distances(f, T)
            j = int(d.argmin())
            if d[j] < thr:
                cnt[j] += 1
                continue
        T = np.vstack([T, centre(f)[None].astype(np.float32)])
        cnt.append(1), src.append(tag)
    o = np.argsort(cnt)[::-1]
    SHEETS.mkdir(exist_ok=True)
    np.savez(SHEETS / f"{book}.groups.npz", T=T[o], cnt=np.array(cnt)[o])
    k = len(o)
    sh = Image.new("RGB", (cols * 50, (k + cols - 1) // cols * 74), "white")
    dr = ImageDraw.Draw(sh)
    for q, i in enumerate(o):
        t = Image.fromarray((T[i].reshape(FH, FW, 3) * 255).clip(0, 255).astype("uint8")).resize((44, 60))
        sh.paste(t, (q % cols * 50 + 3, q // cols * 74 + 12))
        dr.text((q % cols * 50 + 3, q // cols * 74), f"{q}", fill="blue")
    sh.save(SHEETS / f"{book}.png")
    print(book, "tiles", sum(cnt), "groups", k, "singletons", sum(c == 1 for c in cnt))


class Tiles:
    """Named templates of one book."""

    def __init__(self, book):
        z = np.load(Path(__file__).with_name(f"templates_{book}.npz"))
        self.T, self.names = z["T"].astype(np.float32), [str(n) for n in z["names"]]

    def read(self, im, b, allowed=None):
        d, best = distances(feature(im, b), self.T), {}
        for v, n in zip(d, self.names):
            if not allowed or n in allowed:
                best[n] = min(v, best.get(n, 9))
        s = sorted(best.items(), key=lambda t: t[1]) + [("", 9)]
        return s[0][0], float(s[0][1]), float(s[1][1] - s[0][1])


def name(book, names):
    z = np.load(SHEETS / f"{book}.groups.npz")
    names = names.split()
    assert len(names) == len(z["T"]), (len(names), len(z["T"]))
    keep = [i for i, n in enumerate(names) if n != "x"]
    np.savez_compressed(Path(__file__).with_name(f"templates_{book}.npz"), T=z["T"][keep], names=np.array([names[i] for i in keep]))
    print(book, len(keep), "templates", len(set(names) - {"x", "?"}), "kinds")


if __name__ == "__main__":
    book, thr = sys.argv[1], float(sys.argv[2])
    cluster(book, thr, ((feature(im, t), n) for n, im in pages(book, 5) for b in find(im) for t in split(b)))
