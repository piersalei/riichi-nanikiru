"""Vertical text of the three 多井隆晴 books: cut every column between its tiles, read the pieces with vlm_read.py, put them together.
  python page_vertical.py cut            -> work/columns/*.png, work/columns.json
  python vlm_read.py work/columns work/columns.read.json     (another environment, see there)
  python page_vertical.py join           -> work/<id>.vertical.json, {page: [[text, indented, large]]}"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from scan import ROOT, Image, nd, np

# Columns set over the full height, with their headings (read by eye) where the author's photo stands beside them.
MAGAZINE = {64: "シルバーコレクター", 73: "多井隆晴、麻雀の新ルールを考える", 80: "直接的な痛みと間接的な痛み", 81: "", 102: "闘魂杯を終えて", 103: "", 109: "VTuberとのコラボ（共演）について",
            110: "", 111: "", 122: "戦い方の引き出しを増やす", 123: "", 139: "字牌の意味", 154: "これからの麻雀プロに求められること", 155: ""}
FLAT = dict(jissen=[16, 18, 28, 38, 44, 46, 72, 76, 80, 82, 86, 88, 92, 98, 100, 110, 112, 122, 130, 132, 144, 156, 158], muteki=[47, 49, 117, 118, 119, 155, 156, 157, 158, 159], muhai=[66, 68, 70, 72, 94, 95, 162, 164])  # horizontal pages: page_text.py
PHOTOS = dict(jissen=[], muteki=[], muhai=[38, 39])


def magazine(n):
    from b_tai import PAGES, columns, erase, figures, tile_boxes
    im = Image.open(PAGES / "muhai" / f"{n:03d}.jpg").convert("RGB")
    a = np.asarray(im).copy()
    a[:175] = a[1745:] = a[:, :70] = a[:, 1240:] = 255  # coloured frame
    dark = (a.min(2) < 225).astype(float)
    k = 30
    H, W = dark.shape[0] // k, dark.shape[1] // k
    m = dark[:H * k, :W * k].reshape(H, k, W, k).mean((1, 3)) > 0.8
    m = (nd.binary_opening(m, structure=np.ones((3, 3))))
    lab, _ = nd.label(m)
    for s in nd.find_objects(lab):
        a[max(0, s[0].start * k - 34):s[0].stop * k + 34, max(0, s[1].start * k - 12):s[1].stop * k + 12] = 255
    if MAGAZINE[n]:
        a[1150:, 730:] = 255
        a[:, 925:] = 255
    im = Image.fromarray(a)
    figs = figures(im, "muhai")
    clean = im.copy()
    for f in figs:
        clean.paste((255, 255, 255), (int(f["x0"]) - 2, int(f["y0"]) - 12, int(f["x1"]) + 2, int(f["y1"]) + 12))
    items = [(c["x"], "col", dict(c, band=0)) for c in columns(erase(clean, 150, 320), (60, 175, 1250, 1745), tile_boxes(clean)) if c["y"] is not None and 14 < c["w"] < 60]
    items += [(f["x0"], "fig", f) for f in figs]
    return [(k, v) for _, k, v in sorted(items, key=lambda t: -t[0])]


def one(job):
    from b_tai import page
    bk, n = job
    return magazine(n) if bk == "muhai" and n in MAGAZINE else page(bk, n)


def cut():
    from page_para import ranges
    folder = ROOT / "work/columns"
    folder.mkdir(exist_ok=True)
    out = {}
    for bk in ("jissen", "muteki", "muhai"):
        asked = {p["scan"]["page"] for p in json.loads((ROOT / f"books/{bk}.json").read_text())["problems"] if "scan" in p}
        ns = [n for n in sorted({p for a, b in ranges(bk) for p in range(a, b + 1)} - asked) if n not in FLAT[bk] + PHOTOS[bk]]
        with ProcessPoolExecutor(8) as ex:
            pages = list(ex.map(one, [(bk, n) for n in ns]))
        res = {}
        for n, its in zip(ns, pages):
            L = []
            for k, v in its:
                if k == "fig":
                    L += [dict(tiles=[t for t in r["tiles"] if t != "back"]) for r in v["rows"]]
                elif k in ("col", "q", "a"):
                    for c in [v] if k == "col" else v:
                        if c["y"] is None:
                            continue
                        parts = []
                        for i, p in enumerate(c["parts"]):
                            if p[0] == "tiles":
                                parts.append([t for t in p[1] if t != "back"])
                                continue
                            ys = np.flatnonzero((np.asarray(p[1]).min(2) < 170).any(1))
                            crop = p[1].crop((0, max(0, int(ys[0]) - 8), p[1].width, int(ys[-1]) + 9))
                            pad = Image.new("RGB", (crop.width + 24, crop.height + 24), "white")
                            pad.paste(crop, (12, 12))
                            f = f"{bk}_{n:03d}_{len(L):03d}_{i}.png"
                            pad.save(folder / f)
                            parts.append(f)
                        L.append(dict(kind=k, parts=parts, x=c["x"], y=c["y"], end=c["end"], w=c["w"], band=c.get("band", -1)))
            res[n] = L
        out[bk] = res
        print(bk, "pages", len(res), "columns", sum(map(len, res.values())), flush=True)
    (ROOT / "work/columns.json").write_text(json.dumps(out, default=float))


def join():
    from prose import compact
    read = json.loads((ROOT / "work/columns.read.json").read_text())
    for bk, pages in json.loads((ROOT / "work/columns.json").read_text()).items():
        res = {}
        for n, its in pages.items():
            if int(n) in FLAT[bk]:
                continue
            L = [[MAGAZINE[int(n)], True, 3]] if bk == "muhai" and MAGAZINE.get(int(n)) else []
            tops = {}
            for v in its:
                if "kind" in v and v["kind"] == "col" and 26 < v["w"] < 45:
                    tops.setdefault(v["band"], []).append(v["y"])
            for v in its:
                if "tiles" in v:
                    if v["tiles"]:
                        L.append([f"[{compact(v['tiles'])}]", True, 0])
                    continue
                t = "".join(read.get(p, "") if isinstance(p, str) else "" if not p else p[0] if len(p) == 1 else f"[{compact(p)}]" for p in v["parts"])
                if v["y"] > 1740 or v["w"] < 29.5 and v["kind"] == "col" and v["end"] - v["y"] > 90 and all(isinstance(p, str) for p in v["parts"]) or not t or re.fullmatch("[解答説・ ]+", t):
                    continue
                large = dict(q=1, a=2).get(v["kind"], 3 if v["w"] > 45 and v["band"] != 0 else 0)
                L.append([t, bool(large) or v["y"] - min(tops.get(v["band"], [v["y"]])) > 18, large])
            res[n] = L
        (ROOT / f"work/{bk}.vertical.json").write_text(json.dumps(res, ensure_ascii=False, indent=0))
        print(bk, "pages", len(res), "characters", sum(len(l[0]) for p in res.values() for l in p))


if __name__ == "__main__":
    dict(cut=cut, join=join)[sys.argv[1]]()
