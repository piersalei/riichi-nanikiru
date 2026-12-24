"""Tables drawn by the replay viewer: four ponds, hands, calls, dora indicators, scores. Everything sits on a grid around the centre panel."""
import re
import sys

from scan import Image, Tiles, np
from tiles import FH, FW, PAD, feature

# Reference picture (panel left 499, bottom 600, width 329)
L, B, TOP = 499, 600, 322
A, HU, LW, LH = 55, 61, 73.5, 46.2  # upright tile 55x61, tile lying on its side 73.5x46.2


SIZE = {0: (A, HU, LW, LH), 1: (LH, LW, HU, A), 2: (A, HU, LW, LH), 3: (LH, LW, HU, A)}
ROT = {0: 0, 1: 270, 2: 180, 3: 90}  # turns the picture so that this seat is at the bottom
T = Tiles("board")


KEY = (T.T ** 2).sum(1)


ROWS = [FH, int(FH * 0.8)]
CUT = [None, (T.T.reshape(-1, FH, FW, 3)[:, :ROWS[1]]).reshape(len(T.T), -1)]


def red(f):
    """Is a five the red one? All of its ink is red, while a normal five also has black, blue or green."""
    p = f[PAD:PAD + ROWS[1], PAD:PAD + FW].reshape(-1, 3) * 255
    ink = p[p.min(1) < 110]
    return len(ink) > 40 and float((ink[:, 0] - ink[:, 1:].max(1) > 45).mean()) > 0.72


def match(f, cut=False):
    t, d, i, j = match1(f, cut)
    if t[0] in "05" and t[1] != "z":
        t = ("0" if red(f) else "5") + t[1]
    return t, d, i, j


def match1(f, cut=False):
    """(tile, distance, dx, dy): dx, dy is how far the tile sits from the expected place, in normalised pixels.
    cut: the lower end of the tile is outside the picture, compare the rest only."""
    if cut:
        X = np.stack([f[j:j + ROWS[1], i:i + FW].ravel() for j in range(2 * PAD + 1) for i in range(2 * PAD + 1)])
        D = (X ** 2).sum(1)[:, None] + (CUT[1] ** 2).sum(1)[None] - 2 * X @ CUT[1].T
        q, k = np.unravel_index(int(D.argmin()), D.shape)
        return T.names[k], float(np.sqrt(max(D[q, k], 0) / CUT[1].shape[1])), 0, 0
    X = np.stack([f[j:j + FH, i:i + FW].ravel() for j in range(2 * PAD + 1) for i in range(2 * PAD + 1)])
    D = (X ** 2).sum(1)[:, None] + KEY[None] - 2 * X @ T.T.T
    q, k = np.unravel_index(int(D.argmin()), D.shape)
    return T.names[k], float(np.sqrt(max(D[q, k], 0) / T.T.shape[1])), int(q) % (2 * PAD + 1) - PAD, int(q) // (2 * PAD + 1) - PAD


class Side:
    """The picture seen from one seat. (ox, oy) is the near left corner of the centre panel."""

    def __init__(self, im, seat, origin):
        l, b, S = origin
        w, h = im.size
        self.im = im.rotate(ROT[seat], expand=True) if seat else im
        r, top = l + 329 * S, b - 278 * S
        self.ox, self.oy = {0: (l, b), 1: (h - b, r), 2: (w - r, h - top), 3: (top, w - l)}[seat]
        self.g = np.asarray(self.im.convert("L")).astype(int)
        self.w, self.h, self.lw, self.lh = (v * S for v in SIZE[seat])
        self.S, self.cut = S, False

    def lit(self, x, y, w, h, need=3):
        x, y, w, h = map(int, (x, y, w, h))
        if x < 0 or y < 0 or x + w > self.im.width or y + h > self.im.height:
            return False
        q = self.g[y:y + h, x:x + w]
        k = max(3, int(min(w, h) * 0.17))
        c = [q[2:k + 2, 3:k + 3], q[2:k + 2, -k - 3:-3], q[-k - 3:-3, 3:k + 3], q[-k - 3:-3, -k - 3:-3]]
        return sum(np.percentile(v, 80) > 165 for v in (c[:2] * 2 if self.cut else c)) >= need

    def read(self, x, y, lying=False):
        """Best reading of a tile whose face starts at (x, y): (tile, distance, x, y)."""
        w, h = (self.lw, self.lh) if lying else (self.w, self.h)
        if not self.lit(x, y, w, h):
            return None
        if not lying:
            t, d, i, j = match(feature(self.im, (x, y, w, h)), self.cut)
            return t, d, x, y
        c = self.im.crop((int(x) - 5, int(y) - 5, int(x + w) + 5, int(y + h) + 5))
        out = []
        for rot in (90, 270):
            q = c.rotate(rot, expand=True)
            t, d, *_ = match(feature(q, (5, 5, h, w)))
            out.append((t, d, x, y))
        return min(out, key=lambda v: v[1])

    def pond(self):
        """[(tile, distance, lying, x, y)] in order of discard."""
        out, taken, y0 = [], False, self.oy
        for r in range(4):
            x, y, n = self.ox, y0 + r * self.h, 0
            while n < 6 or (r == 2 and n < 9):
                best = self.read(x, y)
                kind = False
                if not taken and (best is None or best[1] > 0.12):
                    for dx, dy in ((0, 0), (0, self.h - self.lh), (0, (self.h - self.lh) / 2), (6, 22 * self.S), (0, 22 * self.S)):
                        c = self.read(x + dx, y + dy, True)
                        if c and c[1] < 0.24 and (best is None or c[1] + 0.02 < best[1]):
                            best, kind = c, True
                if best is None or best[1] > 0.3:
                    break
                t, d, nx, ny = best
                if not kind:
                    x, y = nx, ny
                    if n == 0 and r == 0:
                        y0 = ny
                    if n == 0 and r:
                        y0 = ny - r * self.h
                out.append((t, d, kind, x, y))
                taken |= kind
                x += self.lw if kind else self.w
                n += 1
            if n < 6:
                break
        return out


def origin(im):
    """(score, (left, bottom, scale)) of the panel, found by trying the few places the books use."""
    cand = []
    for l0 in (440, 539):
        for S in (0.97, 0.985, 1.0):
            for l in range(l0 - 6, l0 + 9, 3):
                for b in range(623, 638, 3):
                    ds = [Side.first(im, k, (l, b, S)) for k in range(4)]
                    sc = sum(max(0, 0.3 - d) for d in ds if d is not None)
                    cand.append((sc, (l, b, S)))
    best = (0, None, None)
    for sc, o in sorted(cand, key=lambda c: -c[0])[:14]:
        if sc < 0.15:
            break
        ponds = [Side(im, k, o).pond() for k in range(4)]
        total = sum(max(0, 0.25 - t[1]) for p in ponds for t in p)
        if total > best[0]:
            best = (total, o, ponds)
    return best


def first(im, seat, o):
    s = Side.__new__(Side)
    l, b, S = o
    r, top = l + 329 * S, b - 278 * S
    s.w, s.h, s.lw, s.lh = (v * S for v in SIZE[seat])
    A, HU, LW, LH = A0 * S, HU0 * S, LW0 * S, LH0 * S
    if seat == 0:
        box = (l, b, A, HU)
    elif seat == 2:
        box = (r - A, top - HU, A, HU)
    elif seat == 1:
        box = (r, b - LH, LW, LH)
    else:
        box = (l - LW, top, LW, LH)
    c = im.crop((int(box[0] - 8), int(box[1] - 8), int(box[0] + box[2] + 8), int(box[1] + box[3] + 8))).rotate(ROT[seat], expand=True)
    if np.percentile(np.asarray(c.convert("L"))[10:18, 10:18], 80) < 150:
        return None
    t, d, i, j = match(feature(c, (8, 8, s.w, s.h)))
    return d + 0.012 * (abs(i) + abs(j))


Side.first = staticmethod(first)
A0, HU0, LW0, LH0 = A, HU, LW, LH


def hand(s):
    """The row in front of a seat, at the height where it reads best."""
    rows = [row(s, d) for d in (0, 4, 8, -4)]
    return max(rows, key=lambda ts: sum(0.3 - t[1] for t in ts))


def row(s, shift):
    """Tiles in front of one seat, left to right: [(tile, distance, lying, raised, x, gap before)]."""
    out, S = [], s.S
    near = (248 if s.h < 65 * S else 296) * S
    y0, x, last = s.oy + near + shift, 0.0, None
    while x < s.im.width - s.w:
        best = None
        for dy, raised in ((0, 0), (-13 * S, 1), (13 * S, 0)):
            for lying in (False, True):
                y = y0 + dy + ((s.h - s.lh) if lying else 0)
                if y + s.h * 0.8 > s.im.height:
                    continue
                r = s.read(x, y, lying)
                if r and r[1] < 0.27 and (best is None or r[1] + 0.07 * lying + 0.01 * (dy > 0) < best[0]):
                    best = (r[1] + 0.07 * lying + 0.01 * (dy > 0), r[0], r[1], lying, raised)
        if not best:
            x += 2
            continue
        # settle on the best of the next few positions, so a run starts on the true edge
        if last is None or x - last > 3:
            tries = []
            for k in range(0, 13, 2):
                for dy, raised in ((0, 0), (-13 * S, 1), (13 * S, 0)):
                    for lying in (False, True):
                        r = s.read(x + k, y0 + dy + ((s.h - s.lh) if lying else 0), lying)
                        if r:
                            tries.append((r[1] + 0.07 * lying + 0.01 * (dy > 0), r[0], r[1], lying, raised, k))
            best = min(tries)
            x += best[5]
        _, t, d, lying, raised = best[:5]
        out.append((t, round(d, 3), lying, raised, x, 99 if last is None else x - last))
        x += s.lw if lying else s.w
        last = x
    return out


def fix(m):
    """A called set that is neither a run nor a triplet has one misread tile; the two equal ones win."""
    n = lambda t: t.replace("0", "5")
    k = sorted(n(t) for t in m)
    if len(m) == 3 and len(set(k)) == 2 and not (k[0][1] == k[2][1] != "z" and int(k[2][0]) - int(k[0][0]) == 2 and k[1][0] == str(int(k[0][0]) + 1)):
        two = max(set(k), key=k.count)
        return [t if n(t) == two else two for t in m]
    return m


def groups(ts):
    """Closed tiles, drawn tile and called sets from the row in front of a seat. Returns (hand, draw, melds, ok)."""
    if not ts:
        return [], "", [], True
    if len(ts) <= 12 and len(ts) % 3 == 0 and any(t[2] for t in ts[:3]) and all(any(t[2] for t in ts[i:i + 3]) for i in range(0, len(ts), 3)):
        return [], "", [fix([t[0] for t in ts[i:i + 3]]) for i in range(0, len(ts), 3)], all(t[1] < 0.22 for t in ts)
    first = next((i for i, t in enumerate(ts) if t[2] or (i and t[5] > 12 and not t[3] and any(q[2] for q in ts[i:i + 3]))), len(ts))
    if first < len(ts) and ts[first][2]:  # a lying tile: its set may start up to two tiles earlier
        for k in (0, 1, 2):
            if (len(ts) - (first - k)) % 3 == 0 and (first - k) % 3 in (1, 2):
                first -= k
                break
    closed, called = ts[:first], ts[first:]
    draw = ""
    if len(closed) % 3 == 2 and (closed[-1][3] or closed[-1][5] > 6):
        draw, closed = closed[-1][0], closed[:-1]
    sets = [fix([t[0] for t in called[i:i + 3]]) for i in range(0, len(called), 3)]
    n = len(closed) + bool(draw) + 3 * len(sets)
    if set(t[0] for t in ts) == {"5z"}:
        return [], "", [], True
    return [t[0] for t in closed], draw, sets, n in (13, 14) and all(len(m) == 3 for m in sets) and all(t[1] < 0.22 for t in ts)


def dora(s):
    """Open indicators on the dead wall (bottom seat's view)."""
    out = []
    for k in range(5):
        r = s.read(s.ox + (28 + k * 55) * s.S, s.oy - 277 * s.S)
        if r and r[1] < 0.24:
            out.append(r[0])
    return out


def texts(im, o):
    """Crops of the centre panel: round, sticks, and wind + score of the four seats."""
    l, b, S = o
    c = lambda x0, y0, x1, y1, rot=0: im.crop((int(l + x0 * S), int(b + y0 * S), int(l + x1 * S), int(b + y1 * S))).rotate(rot, expand=True)
    return [c(70, -138, 180, -60), c(185, -138, 260, -56), c(66, -46, 262, -2), c(278, -172, 328, -2, 270), c(70, -196, 262, -150, 180), c(2, -190, 48, -20, 90)]


def table(im):
    """Everything on one table picture, or None when there is none."""
    sc, o, ponds = origin(im)
    if not o or sc < 0.25:
        return None
    crops = texts(im, o)
    l, b, S = o
    frame = Image.new("RGB", im.size)  # black outside the picture, so that white paper is not taken for a blank tile
    r = tuple(int(v) for v in (l - 368 * S, b - 577 * S, l + 696 * S, b + 322 * S))
    frame.paste(im.crop(r), r[:2])
    a = np.asarray(frame).copy()
    a[a.min(2) > 249] = 0
    im = Image.fromarray(a)
    sides = [Side(im, k, o) for k in range(4)]
    sides[2].cut = True
    hs = [hand(s) for s in sides]
    sides[2].cut = False
    return dict(o=o, score=round(sc, 2), ponds=ponds, hands=[groups(h) for h in hs], raw=hs, dora=dora(sides[0]), crops=crops)
