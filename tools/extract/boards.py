"""Reads every table picture of one book into work/<book>.boards.json."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from board import table
from ocr import Reader
from scan import PAGES, ROOT, Image, np


def one(a):
    bk, n = a
    im = Image.open(PAGES / bk / f"{n:03d}.jpg").convert("RGB")
    a = np.asarray(im.convert("L"))[60:880, 200:1040]
    if np.median(a) > 110 or (a > 245).mean() > 0.3:  # no dark table on this page
        return n, None
    t = table(im)
    return n, t


if __name__ == "__main__":
    bk = sys.argv[1]
    with ProcessPoolExecutor(7) as ex:
        res = [(n, t) for n, t in ex.map(one, [(bk, n) for n in range(11, 176) if (PAGES / bk / f"{n:03d}.jpg").exists()]) if t and t["score"] > 0.5]
    rd = Reader(ROOT / "work" / f"ocr_cache_{bk}.json")
    tx = [x for x, _ in rd.read([c for _, t in res for c in t["crops"]])]
    out = {}
    for k, (n, t) in enumerate(res):
        out[n] = dict(o=t["o"], score=t["score"], dora=t["dora"], text=[x.replace(" ", "") for x in tx[k * 6:k * 6 + 6]],
                      ponds=[[(a, round(d, 2), bool(l), round(float(x)), round(float(y))) for a, d, l, x, y in p] for p in t["ponds"]],
                      hands=t["hands"], raw=[[(r[0], round(r[1], 2), bool(r[2]), int(r[3]), round(float(r[4]))) for r in h] for h in t["raw"]])
    json.dump(out, open(ROOT / "work" / f"{bk}.boards.json", "w"), ensure_ascii=False)
    bad = [n for n, t in out.items() if not t["hands"][0][3] or len(t["hands"][0][0]) + 3 * len(t["hands"][0][2]) < 13]
    print(bk, "tables", len(out), "own hand doubtful", bad)
    print("pond tiles", sum(len(p) for t in out.values() for p in t["ponds"]), "weak", [(n, s, p[0], p[1]) for n, t in out.items() for s, q in enumerate(t["ponds"]) for p in q if p[1] > 0.2][:15])
