"""Pages of the fifth batch (weak, menzen, call) for the reader. All page numbers here are 1-based PDF pages; reading pages are
saved under their printed number, question n as 1000+n and its solution as 2000+n. Several exercises share a page in two of
the books: every exercise gets its own picture, together with the discards printed once at the top."""
from io import BytesIO
import re

from PIL import Image

from scan import ROOT, nd, np

# id: (file name contains, PDF page minus printed page)
SOURCES = {"weak": ("弱点克服", 3), "menzen": ("メンゼンドリル", 2), "call": ("鳴きの教科書", 2)}
# (first page, last page) of the text, and of the exercises (question page, solution page, ...)
READ = {
    "weak": [(7, 10), (15, 18), (48, 50), (53, 56), (86, 88), (91, 94), (128, 130), (133, 136), (172, 174), (177, 178), (204, 207)],
    "menzen": [(14, 14), (56, 56), (98, 98), (140, 140), (182, 182)],
    "call": [(10, 15), (16, 19), (20, 23), (24, 27), (32, 37), (38, 43), (44, 47), (48, 53), (54, 59), (60, 65), (66, 71), (72, 77), (78, 83),
             (88, 91), (92, 97), (98, 103), (104, 109), (110, 115), (116, 121), (122, 127), (128, 133), (138, 143), (144, 149), (150, 155), (156, 161),
             (162, 167), (172, 177), (178, 181), (182, 187), (188, 193), (194, 199), (200, 203)],
}
DRILLS = {
    "weak": [(20, 35), (36, 47), (58, 67), (68, 85), (96, 107), (108, 127), (138, 147), (148, 171), (180, 203)],
    "menzen": [(15, 54), (57, 96), (99, 138), (141, 180), (183, 222)],
    "call": [(204, 223)],
}


# question page: (where the second question starts, where the second solution starts, where the first question starts)
CALL = {204: (0.453, 0.455, 0.160), 206: (0.452, 0.455, 0.095), 208: (0.453, 0.455, 0.095), 210: (0.526, 0.563, 0.095), 212: (0.453, 0.455, 0.095), 214: (0.525, 0.526, 0.095), 216: (0.490, 0.491, 0.095), 218: (0.560, 0.563, 0.095), 220: (0.489, 0.490, 0.095), 222: (0.489, 0.491, 0.095)}


def picture(doc, pdf):
    xref, *_ = max(doc[pdf - 1].get_images(), key=lambda x: x[2] * x[3])
    return Image.open(BytesIO(doc.extract_image(xref)["image"])).convert("RGB")


def labels(im):
    """Tops of the boxes 「Q 001」 and 「A 001」 in weak, as parts of the page height."""
    a = np.asarray(im).astype(int).min(2) < 150
    H, W = a.shape
    lab, _ = nd.label(a, structure=np.ones((3, 3)))
    return sorted(s[0].start / H for s in nd.find_objects(lab)
                  if 0.12 * W < s[1].stop - s[1].start < 0.16 * W and 0.03 * H < s[0].stop - s[0].start < 0.036 * H and s[1].start < 0.2 * W)


def slots(key, im):
    """[(top, bottom)] of each exercise, and the part shared by all of them."""
    if key == "menzen":
        return [(0.092, 1)], None
    tops = labels(im)
    ends = tops[1:] + [0.965]
    return [(a - 0.012, b - 0.012) for a, b in zip(tops, ends)], (0.0, tops[0] - 0.012) if tops[0] > 0.1 else None


def trim(im):
    x, y, right, bottom = im.convert("L").point(lambda v: 255 if v < 150 else 0).getbbox()
    return im.crop((max(0, x - 32), max(0, y - 27), min(im.width, right + 32), min(im.height, bottom + 27)))


def save(im, file):
    im = trim(im)
    im.thumbnail((1100, 1920), Image.Resampling.LANCZOS)
    im.save(file, quality=82, method=4)


def cut(im, part, head):
    h = im.height
    if part[0] < 0:
        part, head = (0, part[1]), None
    body = im.crop((0, round(h * part[0]), im.width, round(h * part[1])))
    if not head:
        return body
    top = im.crop((0, round(h * head[0]), im.width, round(h * head[1])))
    rows = np.flatnonzero((np.asarray(top).astype(int).min(2) < 150).any(1))
    top = top.crop((0, 0, im.width, min(top.height, rows[-1] + 20))) if len(rows) else top.crop((0, 0, im.width, 1))
    out = Image.new("RGB", (im.width, top.height + body.height), "white")
    out.paste(top, (0, 0))
    out.paste(body, (0, top.height))
    return out


def exercises(key, doc):
    """[(question picture, solution picture, PDF page of the question)]"""
    out = []
    for a, b in DRILLS[key]:
        for p in range(a, b, 2):
            q, r = picture(doc, p), picture(doc, p + 1)
            if key == "call":
                parts = []
                for im in (q, r):
                    y = CALL[p][im is r]
                    parts.append([(0.092 if im is r else CALL[p][2], y), (y, 0.97)])
                heads = (None, None)
            else:
                (x, hx), (y, hy) = slots(key, q), slots(key, r)
                parts, heads = (x, y), (hx, hy)
                if key == "weak" and 138 <= p <= 147:  # one explanation below all answers: shown whole with the last exercise only
                    y[:] = [(t, t + 0.105) for t, _ in y[:-1]] + [(-hy[1], 0.965)]
            assert len(parts[0]) == len(parts[1]), (key, p, parts)
            out += [(cut(q, s, heads[0]), cut(r, t, heads[1]), p) for s, t in zip(*parts)]
    return out




def export(key):
    import fitz
    pattern, offset = SOURCES[key]
    doc = fitz.open(next((ROOT / "日麻战术书").glob(f"*{pattern}*.pdf")))
    folder = ROOT / "app/public/reader" / key
    folder.mkdir(exist_ok=True)
    for a, b in READ[key]:
        for p in range(a, b + 1):
            save(picture(doc, p), folder / f"{p - offset}.webp")
    ps = exercises(key, doc)
    for n, (q, r, _) in enumerate(ps, 1):
        save(q, folder / f"{1000 + n}.webp")
        save(r, folder / f"{2000 + n}.webp")
    print(key, "exercises", len(ps), "files", len(list(folder.iterdir())), "MB", round(sum(f.stat().st_size for f in folder.iterdir()) / 1e6, 1))


if __name__ == "__main__":
    import sys
    for key in sys.argv[1:] or SOURCES:
        export(key)
