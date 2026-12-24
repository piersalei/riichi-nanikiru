"""Shared page rules: both books print the question and answer blocks the same way."""
import re

import numpy as np
from PIL import Image

from tiles import classify, find_boxes, split

TRAD = str.maketrans("東", "东")


def rect(b, *pad):
    l, t, r, d = pad if pad else (0, 0, 0, 0)
    return (int(b[0] - l), int(b[1] - t), int(b[0] + b[2] + r), int(b[1] + b[3] + d))


def read_tiles(im, box, weak):
    out = []
    for t in split(box):
        n, d, m = classify(im, t)
        if d > 0.16 or m < 0.02:
            weak.append(f"{n} d={d:.2f} m={m:.2f}")
        out.append(n)
    return out


def read_melds(im, right_of, strip, weak):
    """Called sets to the right of the hand: three tiles, one lying on its side."""
    from scipy import ndimage as nd
    x0, y, H = int(right_of), strip[1], strip[3]
    a = np.asarray(im.crop((x0, y - 2, im.width, y + H + 2))).astype(int).max(2) < 140
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    out, tw = [], strip[2] / strip[4]
    for s in sorted(nd.find_objects(lab), key=lambda s: s[1].start):
        x, w = s[1].start, s[1].stop - s[1].start
        if s[0].stop - s[0].start < 0.7 * H or w < 2.5 * tw:
            continue
        side = w - 2 * tw
        if side > 1.7 * tw or side < 1.1 * tw:
            weak.append(f"meld width {w / tw:.2f}")
            continue
        best = None
        for i in range(3):
            px, tiles, cost = x0 + x, [], 0
            for j in range(3):
                if j == i:
                    b = (px, y + H - tw, side, tw)
                    r = im.crop(rect(b))
                    c = min((classify(q, (0, 0, q.width, q.height)) for q in (r.rotate(90, expand=True), r.rotate(-90, expand=True))), key=lambda t: t[1])
                    px += side
                else:
                    c = classify(im, (px, y, tw, H))
                    px += tw
                tiles.append(c[0]); cost += c[1]
            if best is None or cost < best[0]:
                best = (cost, tiles)
        if best[0] > 0.6:
            weak.append(f"meld cost {best[0]:.2f}")
        out.append(best[1])
    return out


def faint_row(im, strip):
    """The dora row again, for small pictures whose tile frames are only light grey."""
    from scipy import ndimage as nd
    x, y, _, H, _ = strip
    top = max(0, int(y - 1.25 * H))
    a = np.asarray(im.crop((int(x + 3 * H), top, int(x + 9 * H), y - 2))).astype(int).max(2) < 205
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    for s in nd.find_objects(lab):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if 0.45 * H < h < 0.8 * H and 5.5 < w / (h * 0.7215) < 7.6:
            return [(int(x + 3 * H) + s[1].start, top + s[0].start, w, h, round(w / (h * 0.7215)))]
    return []


def header(im, boxes, strip, weak):
    """Dora indicators plus the crop holding round, seat and turn."""
    H = strip[3]
    row = [b for b in boxes if b[4] >= 5 and 0 < strip[1] - b[1] < 1.6 * H and b[3] < 0.85 * H]
    if not row:
        row = faint_row(im, strip)
    if not row:
        weak.append("no dora row")
        return [], None, None
    d = max(row, key=lambda b: b[1])
    dora = [t for t in read_tiles(im, d, []) if t not in ("back", "?")]
    head = im.crop((max(0, strip[0] - 4), d[1] - 4, d[0] - 4, d[1] + d[3] + 4))
    return dora, head, d


def question(im, boxes, strip):
    weak = []
    H = strip[3]
    dora, head, _ = header(im, boxes, strip, weak)
    draw = [b for b in boxes if b[4] == 1 and abs(b[1] - strip[1]) < 0.1 * H and abs(b[3] - H) < 0.1 * H and 0 < b[0] - strip[0] - strip[2] < H]
    if not draw:
        weak.append("no draw")
    hand = read_tiles(im, strip, weak)
    dr = read_tiles(im, draw[0], weak)[0] if draw else ""
    end = draw[0][0] + draw[0][2] if draw else strip[0] + strip[2]
    melds = read_melds(im, end + 3, strip, weak) if strip[4] < 13 else []
    return dict(hand=hand, draw=dr, dora=dora, melds=melds, weak=weak), head


def small_tiles(im, H):
    """Tiles in the accept row, found by size because their frames are faint in small pictures."""
    from scipy import ndimage as nd
    a, out = np.asarray(im).astype(int).max(2), []
    for thr in (140, 160, 180, 200, 215):
        lab, _ = nd.label(a < thr, structure=np.ones((3, 3)))
        for s in nd.find_objects(lab):
            y, x = s[0].start, s[1].start
            h, w = s[0].stop - y, s[1].stop - x
            if 0.58 * H < h < 0.76 * H and 0.42 * H < w < 0.58 * H and not any(abs(x - o[0]) < 6 and abs(y - o[1]) < 6 for o in out):
                out.append((x, y, w, h, 1))
    return out


def answer(im, boxes, strip):
    """Answer block. Returns the data, header crop, label crop, accept-row pieces and the y where text starts."""
    weak = []
    H = strip[3]
    hand = read_tiles(im, strip, weak)
    dora, head, d = header(im, boxes, strip, weak)
    below = [b for b in boxes if b[4] == 1 and 1.0 * H < b[1] - strip[1] < 2.0 * H and 1.2 * H < b[3] < 1.55 * H and b[0] < strip[0] + 1.2 * H]
    if not below:
        return None
    k = below[0]
    label = im.crop((d[0] + d[2] + 8, max(0, d[1] - 6), min(im.width, int(strip[0] + 15.3 * H)), strip[1] - 3)) if d else None
    boxes = [b for b in boxes if b[3] >= 0.85 * H] + small_tiles(im, H)
    small = sorted(b for b in boxes if b[4] == 1 and classify(im, b[:4], set(hand))[1] < 0.24 and b[3] < 0.85 * H and k[1] - 0.2 * H < b[1] < k[1] + k[3] and b[0] > k[0] + k[2])
    rows = []
    for b in small:
        for r in rows:
            if abs(r[0][1] - b[1]) < 0.4 * H:
                r.append(b)
                break
        else:
            rows.append([b])
    pieces, right = [], min(im.width, int(strip[0] + 15.3 * H))
    for r in sorted(rows, key=lambda r: r[0][1]):
        x = k[0] + k[2] + 6
        for b in r:
            pieces += [("text", im.crop((x, b[1] - 3, max(x + 2, b[0] - 1), b[1] + b[3] + 3))), ("tile", classify(im, b[:4], set(hand))[0])]
            x = b[0] + b[2] + 1
        pieces.append(("text", im.crop((x, r[-1][1] - 3, right, r[-1][1] + r[-1][3] + 3))))
    data = dict(hand=hand, answer=classify(im, k[:4], set(hand))[0], dora=dora,
                melds=read_melds(im, strip[0] + strip[2] + 3, strip, weak) if strip[4] < 14 else [], weak=weak)
    return data, head, label, pieces, k[1] + k[3]


def parse_head(text):
    text = re.sub(r"^\D*?([東南西北]家)\s*([東南]\d局)", r"\2\1", text.replace(" ", ""))
    m = re.search(r"([東东南西北])\s*(\d).{0,3}?局?\s*([東东南西北]).{0,3}?(\d+)", text.replace(" ", ""))
    if not m:
        return None
    return f"{m[1]}{m[2]}局".translate(TRAD), m[3].translate(TRAD), int(m[4])


def parse_accepts(parts):
    """parts: [('text', str) | ('tile', name)] -> ([{shanten, items}], problems, 'riichi' | 'kan' | None)."""
    out, bad, tile, act = [], [], None, None
    first = parts[0][1].replace(" ", "") if parts and parts[0][0] == "text" else ""
    if "リーチ" in first:
        act = "riichi"
    elif first.startswith("カン"):
        act = "kan"
    for k, v in parts:
        if k == "tile":
            if tile:
                bad.append(f"no count for {tile}")
            tile = v
            continue
        v = v.replace(" ", "")
        if tile:
            m = re.match(r"(カン)?[^0-9]{0,2}(\d+)", v)
            if m and out:
                out[-1]["items"].append(dict(tile=tile, count=int(m[2]), **({"kan": True} if m[1] else {})))
            else:
                bad.append(f"count? {v!r}")
            tile, v = None, v[m.end():] if m else v
        m = re.search(r"(\d)?シャ[ンソ]", v)
        if m:
            out.append(dict(shanten=int(m[1] or 1), items=[]))
        elif re.search(r"[テデ][ンソ][パバハ]", v):
            out.append(dict(shanten=0, items=[]))
    if tile:
        bad.append(f"no count for {tile}")
    return out, bad, act
