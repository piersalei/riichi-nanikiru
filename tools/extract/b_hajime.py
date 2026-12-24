"""ウザク式麻雀学習 はじめの書: question page (upper + lower), then answer page."""
import json
import re

from prose import erase, lines, markup, read, reader
from scan import ROOT, Tiles, find, pages, split

T = Tiles("hajime")
ROUNDS = ["東1局", "東2局", "東3局", "東4局", "南1局", "南2局", "南3局", "南4局"]
LOWER = ["孤立牌（1）", "孤立牌（2）", "ターツ選択", "ヘッド", "スリム化（1）", "スリム化（2）", "打点強化", "点数計算"]
THEORY = [12, 34, 50, 66, 84, 98, 118, 134]


def strip_info(im, bs, y):
    """Dora indicator, 'riichi' stick, text of the header, label over the last tile, for the hand at height y."""
    d = [b for b in bs if b[4] == 7 and 0 < y - b[1] < 140]
    dora = [n for t in split(d[0]) for n, *_ in [T.read(im, t)] if n != "back"] if d else []
    return dora, im.crop((d[0][0] - 290, d[0][1] - 3, d[0][0] - 28, d[0][1] + d[0][3] + 3)) if d else None


def main():
    Q, A, theory, crops = [], [], [], []
    for n, im in pages("hajime", 12, 153):
        bs = [b for b in find(im) if all(T.read(im, t)[1] < 0.24 for t in split(b))]
        if n in THEORY:
            theory.append(dict(title=im.crop((250, 0, 900, 1)), page=n, im=erase(im, 400, 120), bs=bs))
            continue
        for part, (lo, hi) in enumerate(((0, 980), (980, 1600))):
            hand = [b for b in bs if b[4] in (13, 10) and any(abs(b[1] - v) < 4 for v in ((361, 386) if n % 2 and not part else (1237, 1264) if n % 2 else (1103, 1122) if part else (216, 234)))]
            if len(hand) != 1:
                if n + 1 not in THEORY:
                    print("page", n, "part", part, "hands", len(hand))
                continue
            h = hand[0]
            y, H = h[1], h[3]
            ts = [T.read(im, t) for t in split(h)]
            dr = [b for b in bs if b[4] == 1 and abs(b[1] - y) < 5 and 0 < b[0] - h[0] - h[2] < 30]
            dora, head = strip_info(im, bs, y)
            rec = dict(page=n, part=part, hand=[t[0] for t in ts], weak=max(t[1] for t in ts), draw=T.read(im, dr[0][:4])[0] if dr else "", dora=dora)
            if n % 2:  # question
                clean = erase(im)
                rec["head"] = head
                rec["tag"] = im.crop((dr[0][0] - 12, y - 34, dr[0][0] + dr[0][2] + 14, y - 3)) if dr else None
                rec["stick"] = y in (386, 387, 388, 1264)
                rec["prompt"] = lines(clean, bs, (172, 505, 655, 840) if part == 0 else (155, y + H + 12, 880, 1420), T, max_tile=48, min_h=14)
                Q.append(rec)
            else:
                key = [b for b in bs if b[4] == 1 and 62 < b[3] < 76 and lo < b[1] < hi]
                rec["key"] = T.read(im, key[0][:4])[0] if key else ""
                rec["act"] = im.crop((165, key[0][1] + key[0][3] + 2, 245, key[0][1] + key[0][3] + 32)) if key else None
                rec["text"] = lines(im, bs, (272, y + H + 14, 975, 705 if part == 0 else 1575), T, max_tile=48, min_h=14)
                if part == 0:
                    clean = erase(im)
                    rec["point"] = lines(clean, bs, (372, 752, 955, 868), T, max_tile=48, min_h=24, ink=150)
                    rec["gloss"] = lines(im, bs, (372, 888, 975, 974), T, max_tile=34, min_h=12)
                A.append(rec)
    print("Q", len(Q), "A", len(A))
    th = [lines(t["im"], t["bs"], (185, 480, 950, 1330), T, max_tile=48, min_h=14) for t in theory]
    low = read([q["prompt"] for q in Q] + [a["text"] for a in A] + [a.get("point", []) for a in A] + [a.get("gloss", []) for a in A] + th)
    cr = [(r, k) for r in Q for k in ("head", "tag") if r[k]] + [(r, "act") for r in A if r["act"]]
    for (r, k), (t, c) in zip(cr, reader.read([r[k] for r, k in cr])):
        r[k] = t.replace(" ", "") if c > 0.5 else ""
    out, text = [], {}
    flag = lambda q, m: print("p", q["page"], "上下"[q["part"]], m)
    byp = {(a["page"], a["part"]): a for a in A}
    for q in Q:
        a = byp[q["page"] + 1, q["part"]]
        if q["hand"] != a["hand"] or q["draw"] != a["draw"] or q["dora"] != a["dora"] or a["page"] != q["page"] + 1:
            flag(q, f"题面 {q['hand']} {q['draw']} {q['dora']} / 答案 {a['hand']} {a['draw']} {a['dora']}")
        m = re.search(r"([東南西北])(\d)局([東南西北])家(\d+)巡", q["head"] or "")
        if not m: flag(q, f"题头 {q['head']}")
        if q["weak"] > 0.16: flag(q, "弱")
        i = sum(t < q["page"] for t in THEORY)
        les = i if q["part"] == 0 else i + 8
        no = len([1 for p in out if p["lesson"] == les]) + 1
        p = dict(lesson=les, label=f"{'第' if 0 else ''}{ROUNDS[i - 1].replace('東', '东')} 第 {no} 题" if q["part"] == 0 else f"练习 {len([1 for p in out if p['lesson'] > 8]) + 1}",
                 round=f"{m[1]}{m[2]}局".replace("東", "东") if m else "", seat=m[3].replace("東", "东") if m else "", turn=int(m[4]) if m else 0,
                 dora=q["dora"], hand=q["hand"], draw=q["draw"], melds=[], answer=a["key"], page=q["page"], act=a.get("act") or "", tag=q["tag"] or "", stick=q["stick"])
        L = text.setdefault(les, [])
        key = len(out) + 1
        L.append(f"<q:{key}>")
        L += [f"?? {x}" for x in [" ".join(markup(q["prompt"], 9999))] if x]
        body = markup(a["text"], 915)
        L += body
        L += [f"!! {x}" for x in [" ".join(markup(a.get("point", []), 0))] if x]
        L += [f"%% {x}" for x in markup(a.get("gloss", []), 9999)]
        out.append(p)
    json.dump(out, open(ROOT / "work" / "hajime.q.json", "w"), ensure_ascii=False, indent=0)
    with open(ROOT / "work" / "hajime.draft.txt", "w") as f:
        for les in sorted(text):
            f.write(f"## {les} {ROUNDS[les - 1] if les < 9 else LOWER[les - 9]}\n")
            if les < 9:
                f.write("\n".join(markup(th[les - 1], 0)) + "\n")
            f.write("\n".join(text[les]) + "\n\n")
    from collections import Counter
    print(Counter(p["tag"] for p in out), Counter(p["act"] for p in out), [(p["page"], p["label"]) for p in out if not p["answer"]])
    print("low", [x for x in low if x[1] and x[0] > 0])


main()
