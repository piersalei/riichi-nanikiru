"""Text of the pages shown in the reader: app/public/reader/<id>/*.webp -> work/<id>.pages.json, {page: [[line, start, end, height, y], ...]}.
Horizontal books only. Apple Vision reads the page without its tiles (swiftc -O tools/extract/vision.swift -o work/tl/vision);
PP-OCR reads the single characters between tiles that it skips. Tiles come out as 5m or [234p]; board diagrams are left out."""
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

from ocr import Reader
from prose import compact
from scan import ROOT, Image, Tiles, find, nd, np, split

FONT = dict(agari="agari", tesuji="agari", hitome="hitome", chin="chin", two="two", naki="mynavi", majin="mynavi", digital="mynavi", jissen="gundo", muteki="gundo", muhai="gundo", weak="weak", menzen="menzen", call="mynavi")
READER = ROOT / "app/public/reader"


def frames(im, board=False):
    """Boxes drawn with a line, large enough for a board. board: the exact shape, also with thin grey lines."""
    lab, _ = nd.label(np.asarray(im).astype(int).max(2) < (210 if board else 140), structure=np.ones((3, 3)))
    boxes = [(s[1].start, s[0].start, s[1].stop, s[0].stop) for s in nd.find_objects(lab)]
    if board:
        return [b for b in boxes if b[2] - b[0] > 0.28 * im.width and b[3] - b[1] > 100 and 0.8 < (b[2] - b[0]) / (b[3] - b[1]) < 1.35]
    return [b for b in boxes if b[2] - b[0] > im.width * 0.4 and b[3] - b[1] > im.width * 0.3]


def picture(book, f):
    """The page without photos and screenshots of the table."""
    im = Image.open(f).convert("RGB")
    if book not in ("jissen", "muteki", "muhai"):
        return im
    a, k = np.asarray(im).copy(), 24
    H, W = a.shape[0] // k, a.shape[1] // k
    m = (a[:H * k, :W * k].min(2) < 200).reshape(H, k, W, k).mean((1, 3)) > 0.7
    lab, _ = nd.label(nd.binary_opening(m, structure=np.ones((5, 5))))
    for s in nd.find_objects(lab):
        a[max(0, (s[0].start - 1) * k):(s[0].stop + 1) * k, max(0, (s[1].start - 1) * k):(s[1].stop + 1) * k] = 255
    return Image.fromarray(a)


def touching(im, thr, lo=17, hi=130):
    """Tiles whose frame touches a bracket or whose thin frame has gaps: a box between two upright strokes."""
    a = np.asarray(im).astype(int).min(2) < thr
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    out = []
    for s in nd.find_objects(lab):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (lo <= h <= hi and w >= 0.6 * h):
            continue
        d = a[s]
        up = np.flatnonzero(d[int(h * 0.12):int(h * 0.88)].mean(0) > 0.72)
        if len(up) < 2:
            continue
        l, r = int(up[0]), int(up[-1]) + 1
        n = round((r - l) / h / 0.725)
        if n < 1 or n > 14 or abs((r - l) / n / h - 0.725) > 0.07:
            continue
        c = slice(l + int(h * 0.15), r - int(h * 0.15))
        e = max(2, h // 12)
        if min(d[:e, c].any(0).mean(), d[-e:, c].any(0).mean()) > 0.7:
            out.append((s[1].start + l, s[0].start, r - l, h, n))
    return out


def melds(im, thr, T, limit):
    """Touching tiles of which one or two lie on their side: [(box, names)]."""
    lab, _ = nd.label(np.asarray(im).astype(int).min(2) < thr, structure=np.ones((3, 3)))
    out = []
    for j, s in enumerate(nd.find_objects(lab), 1):
        x, y, h, w = s[1].start, s[0].start, s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (24 <= h <= 90 and 1.6 * h < w < 9 * h):
            continue
        best = (limit, None)
        for m in (1, 2):
            for k in range(1, 9):
                full = k * 0.725 + m
                if abs(w / h / full - 1) > 0.045:
                    continue
                u = w / full * 0.725
                for lying in combinations(range(k + m), m):
                    at, r = float(x), []
                    for i in range(k + m):
                        if i in lying:
                            v, t = u / 0.725, u
                            ys = np.flatnonzero((lab[s] == j)[:, int(at - x + v * 0.2):int(at - x + v * 0.8)].any(1))
                            if not len(ys) or abs(ys[-1] + 1 - ys[0] - t) > 0.15 * t:
                                r.append(("x", 1, 0))
                                break
                            top, t = y + int(ys[0]), int(ys[-1] + 1 - ys[0])
                            c = im.crop((round(at) - 6, top - 6, round(at + v) + 6, top + t + 6))
                            r.append(min((T.read(c.rotate(a, expand=True), (6, 6, t, v)) for a in (90, 270)), key=lambda q: q[1]))
                            at += v
                        else:
                            r.append(T.read(im, (at, y, u, h)))
                            at += u
                        if r[-1][1] >= best[0] or r[-1][0] in ("x", "back", "digit"):
                            break
                    else:
                        best = (max(q[1] for q in r), [q[0] for q in r])
        if best[1]:
            out.append(((x, y, w, h, len(best[1])), best[1]))
    return out


def zero(im, b):
    """A printed 0: a ring with white corners."""
    x, y, w, h = map(int, b[:4])
    a = np.asarray(im.crop((x, y, x + w, y + h))).astype(int).min(2) < 130
    k = max(2, h // 9)
    return not (a[:k, :k].any() or a[:k, -k:].any() or a[-k:, :k].any() or a[-k:, -k:].any()) and not a[h // 3:-(h // 3), w // 3:-(w // 3)].any()


def look(args):
    """(tiles that stand upright, areas of board diagrams, other tiles)"""
    book, f = args
    im, T = picture(book, f), Tiles(FONT[book])
    k = 2 if book in ("chin", "two") else 1
    big = im.resize((im.width * k, im.height * k), Image.BICUBIC) if k > 1 else im
    boxes = []
    limit = 0.27 if book == "chin" else 0.2
    over = lambda p, q: min(p[0] + p[2], q[0] + q[2]) - max(p[0], q[0]) > 3 and min(p[1] + p[3], q[1] + q[3]) - max(p[1], q[1]) > 3
    tried = [find(big, lo=17 * k, hi=130 * k)] + [touching(big, t, 17 * k, 130 * k) for t in (150, 185, 215)] + [find(big, lo=17 * k, hi=130 * k, thr=t) for t in (185, 215)]
    for i, bs in enumerate(tried):
        for b in bs:
            b = tuple(v / k for v in b[:4]) + (b[4],)
            if any(over(b, o[0]) and (o[2] or i == 0) for o in boxes):
                continue
            r = [T.read(im, t) for t in split(b)]
            if r[0][0] == "digit" or len(r) == 1 and zero(im, b):
                continue
            ok = max(q[1] for q in r) < limit and all(q[0] not in ("x", "back") for q in r)
            if not ok and 1.2 < b[2] / b[3] < 1.55:  # a tile on its side
                x, y, w, h = b[:4]
                c = im.crop((round(x) - 6, round(y) - 6, round(x + w) + 6, round(y + h) + 6))
                turned = [T.read(c.rotate(a, expand=True), (6, 6, h, w)) for a in (90, 270)]
                q = min(turned, key=lambda q: q[1])
                if q[1] < limit and q[0] not in ("x", "back", "digit"):
                    r, ok = [q], True
            if ok or i == 0:
                boxes.append((b, [q[0] for q in r], ok))
    for thr in (150, 185) if book not in ("chin", "two") else ():
        for b, names in melds(im, thr, T, limit):
            if not any(o[2] and over(b, o[0]) and o[0][3] > 0.8 * b[3] and len(o[1]) >= len(names) for o in boxes):
                boxes = [o for o in boxes if not over(b, o[0])] + [(b, names, True)]
    boxes = [(b, [n for n in ns if n != "back"], True) if not ok and len(ns) > 2 and "x" not in ns and set(ns) != {"back"} and max(T.read(im, t)[1] for t in split(b)) < limit else (b, ns, ok) for b, ns, ok in boxes]
    if book == "chin":  # one suit per problem
        suit = Counter(n[1] for _, ns, ok in boxes if ok for n in ns).most_common(1)
        if suit:
            allowed = {f"{i}{suit[0][0]}" for i in range(1, 10)}
            boxes = [(b, [T.read(im, t, allowed)[0] for t in split(b)], True) if ok else (b, ns, ok) for b, ns, ok in boxes]
    good, odd = [((*map(round, b[:4]), b[4]), ns) for b, ns, ok in boxes if ok], [tuple(map(round, b)) for b, _, ok in boxes if not ok]
    inside = lambda b, z: z[0] <= b[0] and z[1] <= b[1] and b[0] + b[2] <= z[2] and b[1] + b[3] <= z[3]
    zones = frames(im, True) if book in ("weak", "menzen") and int(Path(f).stem) > 1000 else [z for z in frames(im) if sum(inside(b, z) for b in odd) >= 3]
    odd = [b for b in odd if not any(inside(b, z) for z in zones)]
    return good, zones, odd


def rows(im, good, zones, text):
    """Rows of characters and tiles, top to bottom: [{y0, y1, parts: [(x0, x1, characters | [tile names])]}]. text: [[(char, x0, y0, x1, y1)]] in pixels."""
    out = []
    hit = lambda b: any(z[0] - 4 <= (b[0] + b[2]) / 2 <= z[2] + 4 and z[1] - 4 <= (b[1] + b[3]) / 2 <= z[3] + 4 for z in zones)
    area = lambda cs: (min(c[1] for c in cs), min(c[2] for c in cs), max(c[3] for c in cs), max(c[4] for c in cs))
    for cs in sorted(text, key=lambda cs: sum(area(cs)[1::2])):
        b = area(cs)
        if hit(b) or b[3] - b[1] > 1.6 * (b[2] - b[0]) and len(cs) > 1:
            continue
        for r in out:
            h, H = sorted((b[3] - b[1], r["y1"] - r["y0"]))
            apart = all(b[2] < c[1] + 6 or b[0] > c[3] - 6 for c in r["text"])
            if min(b[3], r["y1"]) - max(b[1], r["y0"]) > (0.5 if apart else 0.8) * h and H < 2.2 * h:
                twice = [c for c in r["text"] if b[0] + 4 < (c[1] + c[3]) / 2 < b[2] - 4]
                if len(twice) > 0.7 * min(len(cs), len(r["text"])) and len(twice) > 1:  # the same words found twice
                    if len(cs) > len(r["text"]):
                        r["text"] = list(cs)
                    break
                r["text"] += cs
                break
        else:
            out.append(dict(y0=b[1], y1=b[3], text=list(cs), tiles=[]))
    usual = float(np.median([r["y1"] - r["y0"] for r in out])) if out else 0
    for (x, y, w, h, n), names in good:
        if hit((x, y, x + w, y + h)):
            continue
        c = y + h / 2
        near = [r for r in out if r["y0"] < c < r["y1"] and h < 1.9 * max(r["y1"] - r["y0"], min(usual, 1.6 * (r["y1"] - r["y0"])))]
        if near:
            min(near, key=lambda r: abs(c - (r["y0"] + r["y1"]) / 2))["tiles"].append((x, x + w, names))
        else:
            r = next((r for r in out if not r["text"] and abs(c - (r["y0"] + r["y1"]) / 2) < h * 0.3), None)
            if r is None:
                r = dict(y0=y, y1=y + h, text=[], tiles=[])
                out.append(r)
            r["tiles"].append((x, x + w, names))
    for r in [r for r in out if not r["text"]]:  # words such as ドラ inside a row of large tiles
        qs = [q for q in out if q["text"] and r["y0"] < (q["y0"] + q["y1"]) / 2 < r["y1"] and all(c[3] < t[0] + 6 or c[1] > t[1] - 6 for c in q["text"] for t in r["tiles"])]
        if len(qs) > 1 and max(q["y0"] + q["y1"] for q in qs) - min(q["y0"] + q["y1"] for q in qs) > usual:
            continue
        for q in qs:
            r["text"] += q["text"]
            r["tiles"] += q["tiles"]
            out.remove(q)
    return sorted(out, key=lambda r: r["y0"] + r["y1"])


def settle(dark, r, pitch):
    """Vision spreads the characters evenly over a gap, so near a tile they may land on the wrong side. Their order is right,
    so deal them out again: the characters between two tiles must be as wide as the marks printed there."""
    if not r["tiles"] or not r["text"]:
        return
    y0, y1 = int(r["y0"]), int(r["y1"]) + 1
    cs, ts = sorted(r["text"], key=lambda c: c[1]), sorted(r["tiles"], key=lambda t: t[0])
    ink = dark[y0:y1].any(0)
    regions, at = [], 0
    for x0, x1 in [(t[0], t[1]) for t in ts] + [(len(ink) + 3, 0)]:
        xs = np.flatnonzero(ink[at:max(at, int(x0) - 2)]) + at
        if at == 0:  # only marks that belong to this line
            xs = xs[xs > cs[0][1] - pitch]
        elif not x1:
            xs = xs[xs < cs[-1][3] + pitch]
        regions.append((float(xs[0]), float(xs[-1]) + 1) if len(xs) else None)
        at = int(x1) + 3
    wide = [0.52 if c[0] in "0123456789.,、。()（）「」『』【】・:：!！?？[]" or c[0].isascii() else 1.0 for c in cs]

    def cost(k, i, j):
        g = regions[k]
        if i == j:
            return 0 if g is None else min(2.0, 0.4 + (g[1] - g[0]) / pitch)
        if g is None:
            return 3.0 * (j - i)
        away = sum(max(0, g[0] - (c[1] + c[3]) / 2, (c[1] + c[3]) / 2 - g[1]) for c in cs[i:j]) / pitch
        return abs((g[1] - g[0]) / pitch - (sum(wide[i:j]) - 0.12)) + 0.25 * away

    n = len(cs)
    now = [0] + [sum((c[1] + c[3]) < 2 * t[0] + (t[1] - t[0]) / len(t[2]) for c in cs) for t in ts] + [n]
    before = sum(cost(k, now[k], max(now[k], now[k + 1])) for k in range(len(regions)))
    best = [cost(0, 0, j) for j in range(n + 1)]
    back = []
    for k in range(1, len(regions)):
        step = [min((best[i] + cost(k, i, j), i) for i in range(j + 1)) for j in range(n + 1)]
        best, choice = [v for v, _ in step], [i for _, i in step]
        back.append(choice)
    if best[n] > before - 0.6:
        return
    cuts, j = [n], n
    for choice in back[::-1]:
        j = choice[j]
        cuts.append(j)
    cuts = [0] + cuts[::-1]
    text = []
    for k, g in enumerate(regions):
        part = cs[cuts[k]:cuts[k + 1]]
        if part and g:
            w, x = (g[1] - g[0]) / sum(wide[cuts[k]:cuts[k + 1]]), g[0]
            for c, v in zip(part, wide[cuts[k]:cuts[k + 1]]):
                text.append((c[0], x, c[2], x + w * v, c[4]))
                x += w * v
        else:
            text += part
    r["text"] = text


def holes(clean, r):
    """Printed marks next to a tile that the page recognition skipped, as (x0, x1, crop)."""
    if not r["tiles"] or not r["text"]:
        return []
    y0, y1 = int(r["y0"]), int(r["y1"]) + 1
    H = y1 - y0
    a = np.asarray(clean.crop((0, y0, clean.width, y1))).astype(int)
    ink = (a.max(2) < 150).any(0)
    for _, x0, _, x1, _ in r["text"]:
        ink[max(0, int(x0) - 3):int(x1) + 4] = False
    xs = np.flatnonzero(ink)
    res = []
    for g in np.split(xs, np.flatnonzero(np.diff(xs) > H * 0.45) + 1) if len(xs) else []:
        l, e = int(g[0]), int(g[-1]) + 1
        near = any(abs(l - t[1]) < 1.2 * H or abs(t[0] - e) < 1.2 * H for t in r["tiles"])
        if near and 0.25 * H < e - l < 6 * H and len(g) > 0.2 * H:
            res.append((l, e, clean.crop((max(0, l - 5), y0 - 2, e + 6, y1 + 2))))
    return res


DIGIT = "0123456789０１２３４５６７８９"


def figures(clean, r):
    """Numbers of a row for a second reading, because Vision drops repeated zeros: [(characters replaced, crop)]."""
    cs, res, i = sorted(r["text"], key=lambda c: c[1]), [], 0
    while i < len(cs):
        j = i
        while j < len(cs) and cs[j][0] in DIGIT + ",，.":
            j += 1
        if j > i and any(c[0] in DIGIT for c in cs[i:j]):
            res.append((cs[i:j], cs[i][1], cs[j - 1][3]))
        elif cs[i][0] in "％%点" and i and cs[i][1] - cs[i - 1][3] > 0.3 * (r["y1"] - r["y0"]):
            res.append(([], cs[i - 1][3] + 1, cs[i][1] - 1))
        i = max(j, i + 1)
    return [(c, l, e, clean.crop((max(0, int(l) - 3), int(r["y0"]) - 2, int(e) + 4, int(r["y1"]) + 3))) for c, l, e in res]


def main(book):
    fs = sorted((READER / book).glob("*.webp"), key=lambda f: int(f.stem))
    tmp = ROOT / "work/tl/clean" / book
    tmp.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(10) as ex:
        seen = list(ex.map(look, [(book, f) for f in fs]))
    for f, (good, zones, odd) in zip(fs, seen):
        a = np.asarray(picture(book, f)).copy()
        for x, y, w, h, *_ in [g[0] for g in good] + odd:
            a[max(0, y - 1):y + h + 1, max(0, x - 1):x + w + 1] = 255
        Image.fromarray(a).save(tmp / f"{f.stem}.png", compress_level=1)
    res = subprocess.run([ROOT / "work/tl/vision"], input="".join(f"{tmp / f.stem}.png\n" for f in fs), capture_output=True, text=True, check=True).stdout
    pages, jobs, nums = [], [], []
    for f, (good, zones, odd), line in zip(fs, seen, res.splitlines()):
        path, found = json.loads(line)
        assert Path(path).stem == f.stem
        clean = Image.open(path)
        W, H = clean.size
        dark = np.asarray(clean).astype(int).max(2) < 170

        def tight(b):  # character boxes reach into the gap left by a tile
            x0, y0, x1, y1 = b[0] * W, b[1] * H, b[2] * W, b[3] * H
            if x1 - x0 > 0.9 * (y1 - y0):
                xs = np.flatnonzero(dark[int(y0):int(y1) + 1, int(x0):int(x1) + 1].any(0))
                if len(xs):
                    x0, x1 = int(x0) + int(xs[0]), int(x0) + int(xs[-1]) + 1
            return x0, y0, x1, y1

        text = [[(c, *tight(b)) for c, b in zip(t, bs) if c.strip()] for t, conf, bs in found]
        if book == "two" and int(f.stem) < 1000:  # number, answer tile and its label beside the heading
            text = [[c for c in t if c[3] > 320 or c[4] > 150] for t in text]
            good = [g for g in good if g[0][0] + g[0][2] > 320 or g[0][1] + g[0][3] > 150]
        rs = rows(clean, good, zones, [t for t in text if t])
        ws = [c[3] - c[1] for t in text for c in t if "ぁ" <= c[0] <= "龥"]
        for r in rs:
            settle(dark, r, float(np.median(ws)) if ws else 30)
        for r in rs:
            jobs += [(r, h) for h in holes(clean, r)]
            nums += [(f.stem, r, n) for n in figures(clean, r)]
        pages.append((f.stem, W, rs))
    reader, filled = Reader(ROOT / "work" / f"ocr_cache_{book}.json"), []
    for (r, (l, e, _)), (t, c) in zip(jobs, reader.read([h[2] for _, h in jobs])):
        t = "-" if re.fullmatch(r"[一ー\-―－～~〜]", t) else "→" if t == "→" else t
        if c > 0.5 and t.strip():
            r["text"].append((t, l, 0, e, 0))
            filled.append(t)
    changed, doubt = [], []
    plain = lambda t: unicodedata.normalize("NFKC", t).replace(" ", "").replace("O", "0").replace("o", "0").replace("l", "1").strip(".")
    for (page, r, (cs, l, e, _)), (t, c) in zip(nums, reader.read([n[2][3] for n in nums])):
        a, b = plain("".join(x[0] for x in cs)), plain(t)
        if a == b or not re.fullmatch(r"[\d,.]+", b):
            continue
        zeros = lambda v: re.sub(r"0+", "0", v.replace(",", "").replace(".", ""))
        if c > 0.75 and (zeros(a) == zeros(b) and len(b) > len(a) or not a):
            for x in cs:
                r["text"].remove(x)
            r["text"].append((b, l, 0, e, 0))
            changed.append((page, a, b))
        elif c > 0.9 and len(b) >= len(a):
            doubt.append((book, page, a, b, c))
    print("numbers", len(nums), "changed", len(changed), changed[:20], "doubt", doubt)
    out = {}
    for page, width, rs in pages:
        lines = []
        for r in rs:
            parts = sorted([(c[1], c[3], c[0]) for c in r["text"]] + r["tiles"], key=lambda p: p[0] + p[1] if isinstance(p[2], str) else 2 * p[0] + (p[1] - p[0]) / len(p[2]))
            k = 0
            if book == "weak" and int(page) > 1000:  # discards or a hand at the left, words of their own at the right
                k = next((i for i in range(1, len(parts)) if isinstance(parts[i - 1][2], list) and parts[i][0] > 0.48 * width and parts[i][0] - parts[i - 1][1] > 30), 0)
            for half in (parts[:k], parts[k:]) if k else (parts,):
                t, run = "", []
                for x0, x1, v in half + [(0, 0, "")]:
                    if isinstance(v, list):
                        run += v
                        continue
                    if run:
                        t += run[0] if len(run) == 1 else f"[{compact(run)}]"
                        run = []
                    t += v
                words = any(isinstance(p[2], str) for p in half)
                lines.append([t, round(min(p[0] for p in half)), round(max(p[1] for p in half)), round(r["y1"] - r["y0"]) if words else 0, round(r["y0"]), round(r["y1"])])
        out[page] = dict(width=width, lines=lines)
    (ROOT / "work" / f"{book}.pages.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print(book, "pages", len(out), "chars", sum(len(l[0]) for p in out.values() for l in p["lines"]), "filled", len(filled), Counter(filled).most_common(25), flush=True)


if __name__ == "__main__":
    for b in sys.argv[1:]:
        main(b)
