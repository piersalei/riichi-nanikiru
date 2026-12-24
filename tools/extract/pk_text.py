"""work/pk.pages.json → work/pk.ja.txt: one block per line, tiles as 5m, strips as [234p 5m], tables as | rows."""
import itertools
import json
import re
import sys

sys.path.insert(0, "tools/extract")
from book300 import fix_kana

SKIP = {26, 27, 56, 57, 80, 81, 142, 143, 166, 167, 182, 183,  # comics and chapter covers
        110, 111, 128, 129, 164, 165}  # notebook pages, written by hand in tools/extract/pk_build.py
NOISE = re.compile(r"^(P[aoi]+n?t?|Pon|Poin|Point|N|A|X1|KV|C)$")


def compact(ts):
    return "".join("".join(t[0] for t in g) + k for k, g in itertools.groupby(ts, key=lambda t: "□" if t == "back" else t[-1])).replace("bb", "b")


def strip(ts):
    return "[" + "□" * len(ts) + "]" if set(ts) == {"back"} else "[" + "".join(("□" * len(list(g))) if k == "□" else "".join(t[0] for t in g) + k for k, g in ((k, list(g)) for k, g in itertools.groupby(ts, key=lambda t: "□" if t == "back" else t[-1]))) + "]"


def text(line, single_max=60):
    s = ""
    for g in line["segs"]:
        if "text" in g:
            t = g["text"]
            if NOISE.match(t.strip()) and g["x"] > 780:
                continue
            s += {"十": "+", "·": "・"}.get(t.strip(), t)
        elif len(g["tiles"]) == 1:
            s += "‹" + g["tiles"][0] + "›"
        else:
            s += strip(g["tiles"])
    s = re.sub(r"(Poin|Pon|Pain|Point|Poi)$", "", s)
    s = re.sub(r"›[一-](?=‹)", "›-", s); s = re.sub(r"›[.·](?=‹)", "›・", s)
    return fix_kana(s.replace("一ヤ", "ーヤ")).strip()


def blocks(P):
    """Yield (theme, kind, text) in reading order, joining printed lines into paragraphs."""
    th = 0; cur = None
    for p in P:
        if p["page"] in SKIP and not p["theme"]:
            continue
        if p["theme"]:
            if cur: yield cur; cur = None
            th += 1
            yield [th, "title", " ".join(text(l) for l in p["title"])]
        first = True
        last = None
        for k, v in p["items"]:
            if k in ("line", "term", "point"):
                t = text(v)
                if not t: continue
                strips = "[" in t and len(re.sub(r"\[.*?\]", "", t)) <= 14 or any(len(g.get("tiles", [])) > 8 for g in v["segs"])
                near = last is not None and (first or v["y"] - last["y"] < 62)
                if cur and cur[1] == k and not cur[3] and not strips and (last is None or near) and cur[4] > (880 if k == "line" else 640 if k == "term" else 760):
                    cur[2] += t; cur[4] = v["r"]
                else:
                    if cur: yield cur
                    cur = [th, k, t, strips, v["r"] if k != "point" else v["r"]]
                last = v; first = False
            else:
                if cur: yield cur; cur = None
                last = None; first = False
                if k == "ex": yield [th, "ex", v["label"][0], v]
                elif k == "table": yield [th, "table", [[" ".join(text(l) for l in c) for c in r] for r in v]]
                elif k == "answer": yield [th, "answer", text(v)]
    if cur: yield cur


if __name__ == "__main__":
    P = json.load(open("work/pk.pages.json")); out = []; n = 0
    for b in blocks(P):
        th, k, t = b[:3]
        if k == "title": out.append(f"\n## {th} {t}")
        elif k == "line": out.append(t); n += len(t)
        elif k == "ex": out.append(f"<{t}> {strip(b[3]['hand'])}" + (f" 宝{strip(b[3]['dora'])}" if b[3]['dora'] else "") + (" " + b[3]["cond"][0] if b[3]["cond"][0] else ""))
        elif k == "table": out += ["| " + " | ".join(r) for r in t]
        else: out.append({"term": "%% ", "point": "!! ", "answer": "== "}[k] + t); n += len(t) if k == "point" else 0
    open("work/pk.ja.txt", "w").write("\n".join(out)); print("字数", n, "全文件", sum(map(len, out)))
