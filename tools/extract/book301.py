"""何切301: a text PDF whose question and answer blocks are small pictures."""
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fitz
from PIL import Image

from layout import answer, parse_accepts, parse_head, question
from ocr import Reader
from tiles import find_boxes, split, classify

SKIP = ("本文禁止转载",)


def to_segs(text):
    out, pos = [], 0
    for m in re.finditer(r"(红|赤)?([0-9]+)([mps])(?![a-zA-Z])", text):
        if m.start() > pos:
            out.append({"text": text[pos:m.start()]})
        ts = [("0" if m[1] and d == "5" else d) + m[3] for d in m[2]]
        out.append({"tile": ts[0]} if len(ts) == 1 else {"hand": ts})
        pos = m.end()
    if pos < len(text):
        out.append({"text": text[pos:]})
    return out


def main(pdf, work):
    doc, Q, A, cur, column = fitz.open(pdf), [], [], None, False
    (work / "src301").mkdir(exist_ok=True)
    for pno, page in enumerate(doc):
        items = [(b[1], "text", b[4]) for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
        items += [(i["bbox"][1], "img", i["xref"]) for i in page.get_image_info(xrefs=True)]
        for y, k, v in sorted(items, key=lambda t: t[0]):
            if k == "text":
                t = "".join(v.split("\n")).strip()
                if re.match(r"^\d\d\s", t):
                    column, cur = "解答" not in t and "问" not in t, None
                    continue
                if cur is not None and not any(s in t for s in SKIP):
                    if cur["segs"] and y - cur["last"] > 60:
                        cur["segs"].append({"text": "\n"})
                    cur["segs"] += to_segs(t); cur["last"] = y
                continue
            im = Image.open(io.BytesIO(doc.extract_image(v)["image"])).convert("RGB")
            name = f"p{pno + 1:03d}-{int(y):03d}.png"
            boxes = find_boxes(im, 17)
            big = [b for b in boxes if 40 < b[3] < 52 and b[4] in (13, 10, 7, 4) and im.height > 200]
            if big and not column:
                im.save(work / "src301" / name)
                for s in big:
                    d, h = question(im, boxes, s)
                    Q.append(dict(d, head=h, src=[name, 0, max(0, s[1] - 50), im.width, min(im.height, s[1] + s[3] + 6)]))
                continue
            strips = lambda bs: [b for b in bs if 28 < b[3] < 36 and b[4] in (14, 11, 8, 5)]
            mid = strips(boxes)
            if not mid and 100 < im.height < 170:
                for thr in (160, 175):
                    boxes = find_boxes(im, 17, thr)
                    mid = strips(boxes)
                    if mid:
                        break
            r = answer(im, boxes, mid[0]) if mid and im.height > 100 and not column else None
            if r:
                im.save(work / "src301" / name)
                d, h, label, pieces, _ = r
                cur = dict(d, head=h, label=label, pieces=pieces, segs=[], last=y, src=[name, 0, 0, im.width, im.height])
                A.append(cur)
            elif cur is not None and not column:
                hand = [n for b in boxes for t in split(b) for n in [classify(im, t)[0]] if n not in ("?", "back")]
                if hand:
                    cur["segs"] += [{"text": "\n"}, {"hand": hand}, {"text": "\n"}]
                cur.setdefault("extra", []).append(name); im.save(work / "src301" / name); cur["last"] = y
    print("questions", len(Q), "answers", len(A))
    finish(301, Q, A, work, "zh", "何切301")


def finish(book, Q, A, work, lang, title):
    rd = Reader(work / "ocr_cache.json")
    crops = [q["head"] for q in Q] + [a["head"] for a in A] + [a["label"] for a in A]
    pcs = [(i, j) for i, a in enumerate(A) for j, p in enumerate(a["pieces"]) if p[0] == "text" and p[1].width > 6]
    blank = Image.new("RGB", (20, 20), "white")
    res = rd.read([c if c is not None and c.width > 3 else blank for c in crops] + [A[i]["pieces"][j][1] for i, j in pcs])
    nq, na = len(Q), len(A)
    acc = dict(zip(pcs, res[nq + 2 * na:]))
    out = []
    for i in range(max(nq, na)):
        q, a, flags = Q[i] if i < nq else None, A[i] if i < na else None, []
        if not q or not a:
            out.append(dict(no=i + 1, flags=["题目或答案缺失"])); continue
        h1, h2 = parse_head(res[i][0]), parse_head(res[nq + i][0])
        if h1 != h2 or not h1:
            flags.append(f"局况不一致：{res[i][0]} / {res[nq + i][0]}")
        unread = lambda k: not re.search(r"\d{3}", res[nq + na + k][0].replace(" ", ""))
        lab = re.search(r"(\d{3})", res[nq + na + i][0].replace(" ", ""))
        if (lab and int(lab[1]) != i + 1) or (not lab and 0 < i < na - 1 and unread(i - 1) and unread(i + 1)):
            flags.append(f"题号识别为 {res[nq + na + i][0]!r}")
        acs, bad, act = parse_accepts([(k, acc.get((i, j), ("", 1))[0] if k == "text" else v) for j, (k, v) in enumerate(a["pieces"])])
        if bad or not acs:
            print("  row", i + 1, [acc.get((i, j), ("", 1))[0] if k == "text" else v for j, (k, v) in enumerate(a["pieces"])])
        flags += [f"进张行：{b}" for b in bad]
        key = lambda t: ("mpsz".index(t[1]) if len(t) == 2 else 9, 4.5 if t[0] == "0" else ord(t[0]) - 48)
        if sorted(q["hand"] + [q["draw"]], key=key) != sorted(a["hand"], key=key):
            flags.append("题目页与答案页手牌不同")
        if q["melds"] != a["melds"]: flags.append(f"副露不同：{q['melds']} / {a['melds']}")
        if not q["dora"] or (q["dora"] != a["dora"] and a["dora"] and book == 300): flags.append(f"宝牌指示不同：{q['dora']} / {a['dora']}")
        if any("不同" in f for f in flags) or any("no " in w or "meld" in w for w in q["weak"]):
            flags += [f"认牌存疑：{w}" for w in a["weak"] + q["weak"]]
        flags += a.get("flags", [])
        h = h1 or h2 or ("", "", 0)
        out.append(dict(no=i + 1, round=h[0], seat=h[1], turn=h[2], dora=q["dora"], hand=q["hand"], draw=q["draw"], melds=q["melds"],
                        answer=a["answer"], action=act or "discard", accepts=acs, explanation=a["segs"], flags=flags, ahand=a["hand"], src=dict(q=q["src"], a=a["src"], extra=a.get("extra", []))))
    (work / f"{book}.raw.json").write_text(json.dumps(dict(id=str(book), title=title, lang=lang, problems=out), ensure_ascii=False, indent=1))
    from collections import Counter
    fl = [p for p in out if p["flags"]]
    print("flagged", len(fl), Counter(f.split("：")[0][:12] for p in fl for f in p["flags"]).most_common())
    for p in fl[:14]: print(p["no"], p["flags"][:3])


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
