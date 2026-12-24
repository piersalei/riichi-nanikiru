"""何切300: scanned pages. Text lines are cut around the inline tiles, then read piece by piece."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image

from book301 import finish
from layout import answer, question
from ocr import Reader
from tiles import classify, find_boxes, split

X0, X1, BOTTOM = 108, 985, 1512
KATA = "ァ-ヺ"


def runs(v, gap):
    out, start, last = [], None, None
    for i in np.flatnonzero(v):
        if start is None:
            start = i
        elif i - last > gap:
            out.append((start, last + 1)); start = i
        last = i
    return out + ([(start, last + 1)] if start is not None else [])


def text_lines(im, boxes, y0, y1):
    """[[('text', crop) | ('tiles', names)]] for each printed line between y0 and y1."""
    a = np.asarray(im.crop((X0, y0, X1, y1))).astype(int).min(2) < 170
    a[a.mean(1) > 0.85] = False  # separator rules
    out, spans = [], []
    for t, b in runs(a.any(1), 4):
        t, b = t + y0, b + y0
        tops = sorted({q[1] // 12: q for q in boxes if t - 3 <= q[1] and q[1] + q[3] <= b + 3 and X0 - 5 <= q[0] < X1}.values(), key=lambda q: q[1])
        if b - t > 60 and len(tops) > 1:  # furigana can glue two printed lines together
            spans += [(q[1] - 1, q[1] + q[3] + 1) for q in tops]
        elif b - t >= 10:
            spans.append((t, b))
    for t, b in spans:
        row = sorted(q for q in boxes if t - 3 <= q[1] and q[1] + q[3] <= b + 3 and X0 - 5 <= q[0] < X1)
        parts, x = [], X0
        for q in row + [None]:
            end = q[0] - 1 if q else X1
            seg = a[t - y0:b - y0, x - X0:max(0, end - X0)]
            cols = np.flatnonzero(seg.sum(0) > 0)
            if len(cols) and cols[-1] - cols[0] >= 4:
                parts.append(("text", im.crop((x + cols[0] - 5, t - 4, min(end, x + cols[-1] + 7), b + 4)), x + cols[-1]))
            if q:
                parts.append(("tiles", [classify(im, s)[0] for s in split(q)], q[0] + q[2]))
                x = q[0] + q[2] + 2
        if parts:
            out.append((parts, (t, b)))
    return out


# Look-alike characters the OCR mixed up, seen when the whole book was read for translation.
TYPOS = [
    (r"[ヘへ][ツッ]ド", "ヘッド"), (r"力(?=ンチャン|べ|ベ)", "カ"), (r"カべ", "カベ"), (r"ノべタン", "ノベタン"), (r"レべル", "レベル"),
    (r"す[ベべ]て", "すべて"), (r"比ベ", "比べ"), (r"くつつ|くつっ|くっつっ", "くっつ"), (r"はつきり", "はっきり"), (r"しつかり", "しっかり"),
    (r"よリー番|よりー番", "より一番"), (r"つまリソ", "つまりソ"), (r"フ[ー一]通", "フ一通"), (r"即り[一ー]", "即リー"), (r"イー[ぺペ][一ー]コー", "イーペーコー"),
    (r"フォロ[一ー]", "フォロー"), (r"口ス", "ロス"), (r"アガり", "アガリ"), (r"喰いタン[ー一]直線", "喰いタン一直線"), (r"オカルテイ", "オカルティ"),
    (r"才バカ", "オバカ"), (r"ツモナ$", "ツモ+"), (r"ペーコー\)", "ペーコー）"),
]


def fix_kana(t):
    t = re.sub(r"(?<=[^。！？!?」）)\n])\n", "", t)  # a printed line that ended early in mid-sentence
    t = re.sub(rf"(?<![{KATA}ー])ー", "一", t)
    t = re.sub(rf"(?<=[{KATA}])[一―-](?=[{KATA}])", "ー", t)
    t = re.sub(r"(?<=[ないもが残])つ(?=[たて])", "っ", t)
    t = re.sub(r"(?<=[チシリ])ヤ(?=ン)", "ャ", t).replace("によリ", "により")
    t = re.sub(rf"卜(?=[{KATA}])|(?<=[{KATA}])卜", "ト", t)
    t = re.sub(rf"(?<=[{KATA}ー])力(?=[{KATA}ー])", "カ", t)
    for bad, good in TYPOS:
        t = re.sub(bad, good, t)
    return t


def main(folder, work):
    Q, A = [], []
    for p in sorted(Path(folder).glob("*.jpg"))[11:]:
        im = Image.open(p).convert("RGB")
        boxes = find_boxes(im, 24)
        for s in [b for b in boxes if 72 < b[3] < 84 and b[4] in (13, 10, 7, 4) and b[0] < 200]:
            d, h = question(im, boxes, s)
            Q.append(dict(d, head=h, src=[p.name, 100, s[1] - 75, 960, s[1] + s[3] + 8]))
        strips = [b for b in boxes if 50 < b[3] < 62 and b[4] in (14, 11, 8, 5) and b[0] < 200]
        found = [(s, r) for s in strips for r in [answer(im, boxes, s)] if r]
        for i, (s, (d, h, label, pieces, y)) in enumerate(found):
            y1 = found[i + 1][0][1] - 68 if i + 1 < len(found) else BOTTOM
            A.append(dict(d, head=h, label=label, pieces=pieces, lines=text_lines(im, boxes, y + 6, y1), src=[p.name, 100, s[1] - 60, 985, y1]))
    print("questions", len(Q), "answers", len(A), flush=True)
    rd = Reader(work / "ocr_cache.json")
    jobs = [q[1] for a in A for ln, _ in a["lines"] for q in ln if q[0] == "text"]
    print("text pieces", len(jobs), flush=True)
    res = iter(rd.read(jobs))
    for a in A:
        segs, a["flags"] = [], []
        for ln, (t0, t1) in a["lines"]:
            for k, v, end in ln:
                if k == "text":
                    t, c = next(res)
                    if re.fullmatch(r"[一ー\-―.・~〜]", t):
                        t = "-"
                    elif t in ("十", "+", "＋"):
                        t = "+"
                    elif t == "卜":
                        t = "ト"
                    elif c < 0.8:
                        a["flags"].append(f"讲解置信度 {c:.2f}：{t[:14]}")
                        a.setdefault("extra", []).append([a["src"][0], X0, int(t0) - 4, X1, int(t1) + 4])
                    segs.append({"text": t})
                else:
                    segs.append({"tile": v[0]} if len(v) == 1 else {"hand": v})
            if t1 - t0 > 60:
                a["flags"].append(f"讲解行高异常 {t1 - t0}")
            if ln[-1][2] < 880 or any(len(v) > 4 for k, v, _ in ln if k == "tiles"):
                segs.append({"text": "\n"})
        out = []
        for s in segs:
            if "text" in s and out and "text" in out[-1]:
                out[-1]["text"] += s["text"]
            else:
                out.append(dict(s))
        for s in out:
            if "text" in s:
                s["text"] = fix_kana(s["text"])
            elif any(t in ("?", "back") for t in s.get("hand", [s.get("tile")])):
                a["flags"].append("讲解里有没认出的牌")
        a["segs"] = out
    finish(300, Q, A, work, "ja", "何切300")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
