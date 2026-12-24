"""多井隆晴＆郡道美玲 初心者からぐんぐん強くなる麻雀何切る: question page (dialogue), then answer page."""
import json
import re

from PIL import ImageOps

from b_yaku import runs
from prose import erase, lines, markup, read, reader
from scan import ROOT, Tiles, find, np, pages, split

T = Tiles("gundo")


def good(im):
    return [b for b in find(im) if all(T.read(im, t)[1] < 0.24 for t in split(b))]


def tags(im, hand):
    """Small labels above the hand, as (tile index, crop)."""
    x, y, w, h, n = hand
    a = np.asarray(im.crop((x, y - 30, x + w + 90, y - 4))).astype(int).max(2) < 150
    cols = np.flatnonzero(a.any(0))
    segs = np.split(cols, np.flatnonzero(np.diff(cols) > 9) + 1) if len(cols) else []
    return [(int((s[0] + s[-1]) / 2 / (w / n)), im.crop((x + int(s[0]) - 5, y - 33, x + int(s[-1]) + 6, y - 2))) for s in segs if s[-1] - s[0] > 12]


def main():
    recs = []
    for n, im in pages("gundo", 7, 177):
        bs = good(im)
        big = [b for b in bs if b[3] > 95 and b[4] >= 7]
        small = [b for b in bs if 56 < b[3] < 70 and b[4] >= 7 and b[1] < 330]
        if big and big[0][1] > 400:
            h = big[0]
            extra = [b for b in bs if b[3] > 95 and b[4] < 7 and abs(b[1] - h[1]) < 30]
            head = lines(im, bs, (120, 150, 745, 480), T, max_tile=80, min_h=18)
            talk = lines(im, bs, (322, h[1] + h[3] + 60, 1290, 1690), T, max_tile=60, min_h=18)
            who = []
            for ln in talk:
                y = (ln["y"] + ln["b"]) // 2
                a = np.asarray(im.crop((196, y - 10, 312, y + 60))).astype(int)
                who.append(float(((a[:, :, 0] - a[:, :, 1] > 60) & (a[:, :, 2] - a[:, :, 1] > 40)).mean()) if (a.min(2) < 200).mean() > 0.3 else -1)
            recs.append(dict(k="q", n=n, hand=[T.read(im, t) for t in split(h)], extra=[T.read(im, t)[0] for b in extra for t in split(b)], tags=tags(im, h), head=head, talk=talk, who=who,
                             gloss=lines(im, bs, (560, 1690, 1290, 1836), T, max_tile=40, min_h=12)))
        elif small:
            body = lines(im, bs, (176, 372, 1125, 1420), T, max_tile=60, min_h=18)
            clean = erase(im, 420, 150)
            a = np.asarray(im).astype(int)
            red = ((a[:, 500:1110, 0] > 190) & (a[:, 500:1110, 1] < 60)).mean(1) > 0.4
            bar = [r for r in runs(red, 6) if r[0] > 900 and r[1] - r[0] > 40]
            t0 = bar[0][1] + 14 if bar else 1500
            recs.append(dict(k="a", n=n, hands=[[T.read(im, t)[0] for t in split(b)] for b in small], keytile=[T.read(im, b[:4])[0] for b in bs if b[4] == 1 and b[3] > 95 and b[1] < 330],
                             act=lines(im, [b for b in bs if b[1] < 330], (355, 95, 520 if small[0][0] > 510 else small[0][0] - 8, 330), T, min_h=20),
                             body=[l for l in body if l["b"] < (bar[0][0] if bar else 1420)], teach=lines(clean, bs, (478, t0, 1100, min(t0 + 300, 1725)), T, max_tile=80, min_h=26),
                             gloss=lines(im, bs, (430, 1690, 1125, 1836), T, max_tile=40, min_h=12), bar=len(bar)))
        else:
            a = np.asarray(im).astype(int)
            col = ((a[:, 40:900].max(2) < 60).mean(1) > 0.45)
            bands = [r for r in runs(col, 20) if r[1] - r[0] > 35 and r[0] > 100]
            for y0, y1 in bands:
                im.paste(ImageOps.invert(im.crop((0, y0, 1306, y1)).convert("L")).convert("RGB").point(lambda v: 255 if v > 170 else v), (0, y0))
            recs.append(dict(k="p", n=n, bands=bands, white=float((a[300:1500, 100:1200].min(2) > 245).mean()), text=lines(im, bs, (40, 130, 1290, 1800), T, max_tile=80, min_h=16)))
    fields = [r[k] for r in recs for k in ("head", "talk", "gloss", "act", "body", "teach", "text") if k in r]
    low = read(fields)
    tg = [(r, i) for r in recs if r["k"] == "q" for i in range(len(r["tags"]))]
    for (r, i), (t, c) in zip(tg, reader.read([r["tags"][i][1] for r, i in tg])):
        r["tags"][i] = (r["tags"][i][0], t.replace(" ", "") if c > 0.5 else "")
    out, qs = [], []
    for r in recs:
        n = r["n"]
        if r["k"] == "q":
            qs.append(dict(page=n, hand=[t[0] for t in r["hand"]], weak=round(max(t[1] for t in r["hand"]), 2), extra=r["extra"], tags=r["tags"]))
            out.append(f"<q:{len(qs)}>  %page {n}")
            out += ["?? " + " / ".join(markup(r["head"], 9999))]
            cur, speaker = [], None
            for ln, w in zip(r["talk"], r["who"]):
                t = "".join(markup([ln], 0))
                if t.startswith(("「", "『")) and w >= 0 or not cur:
                    cur.append([w, t])
                else:
                    cur[-1][1] += t
            out += [f"?? {'郡道' if w > 0.04 else '多井'}：{t}" for w, t in cur]
            out += ["%% " + t for t in ["".join(markup(r["gloss"], 0)).replace("麻雀用語を覚えよう", "")] if len(t) > 6]
        elif r["k"] == "a":
            qs[-1].update(after=r["hands"], keytile=r["keytile"], act=" ".join(markup(r["act"], 9999)), apage=n)
            out += markup(r["body"], 1085)
            out += ["!! " + " ".join(markup(r["teach"], 0)).replace("\n", "")]
            out += ["%% " + t for t in ["".join(markup(r["gloss"], 0)).replace("麻雀用語を覚えよう", "")] if len(t) > 6]
            if r["bar"] != 1:
                print("teach bar", n, r["bar"])
        else:
            out.append(f"@@ {n} white={r['white']:.2f} bands={len(r['bands'])}")
            out += markup(r["text"], 1070)
    json.dump(qs, open(ROOT / "work" / "gundo.q.json", "w"), ensure_ascii=False, indent=0)
    (ROOT / "work" / "gundo.draft.txt").write_text("\n".join(out))
    print("questions", len(qs), "without answer", [q["page"] for q in qs if "act" not in q], "weak", [(q["page"], q["weak"]) for q in qs if q["weak"] > 0.16])
    print([(q["page"], q.get("act"), "".join(q.get("keytile", [])), len(q["hand"]), "+".join(q["extra"]), q["tags"], [len(x) for x in q.get("after", [])]) for q in qs])


main()
