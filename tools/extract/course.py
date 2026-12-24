"""Course books. books/<id>.ja.txt and books/<id>.zh.txt hold the text line by line (same line = same content);
work/<id>.q.json holds the problems, work/<id>.boards.json the tables. Usage: course.py mt <id> | build <id>

  # chapter      ## 3 lesson title      ### heading      !! key point      %% small note
  <q:12> problem   ?? words of the question   == printed answer   <h:5> a hand to look at   <b:84> a table
  5m tile   [234p] group   anything else is a paragraph"""
import json
import re
import sys

from mt import faults, translate
from scan import ROOT

PRE = re.compile(r"^(#{1,3} (?:\d+ )?|!! |%% |\?\? |== |<[qhb]:\d+>)")
META = {"hajime": ("はじめの書", 3), "yaku": ("手役大全", 5), "gundo": ("多井隆晴 何切", 4), "jissen": ("多井隆晴 实战对局", 6), "muteki": ("多井隆晴 无敌的麻将", 7), "muhai": ("多井隆晴 无败的手筋", 8)}


def cut(line):
    m = PRE.match(line)
    return (m[1], line[m.end():]) if m else ("", line)


def text(name):
    return (ROOT / "books" / name).read_text().split("\n")


def mt(id):
    ja = text(f"{id}.ja.txt")
    body = [cut(l)[1] for l in ja]
    r = translate([b for b in body if b.strip()])
    out, bad = [], []
    for i, (l, b) in enumerate(zip(ja, body), 1):
        z = r[b][0] if b.strip() else ""
        out.append(cut(l)[0] + z)
        if b.strip() and faults(b, z):
            bad.append((i, faults(b, z), b, z))
    (ROOT / "books" / f"{id}.zh.txt").write_text("\n".join(out))
    json.dump(bad, open(ROOT / "work" / f"{id}.mt.json", "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print(id, "lines", len([b for b in body if b.strip()]), "chars", sum(map(len, body)), "flagged", len(bad), Counter(f for _, fs, _, _ in bad for f in fs))


def tiles(s):
    out = []
    for d, k in re.findall(r"([0-9□]+)([mpsz]?)", s):
        out += ["back" if c == "□" else c + k for c in d]
    return out


def segs(t):
    out = []
    for part in re.split(r"(\[[0-9mpsz□]+\]|[0-9][mps]|[1-7]z)", t):
        if not part:
            continue
        if re.fullmatch(r"\[[0-9mpsz□]+\]", part):
            out.append({"hand": tiles(part[1:-1])})
        elif re.fullmatch(r"[0-9][mps]|[1-7]z", part):
            out.append({"tile": part})
        elif out and "text" in out[-1]:
            out[-1]["text"] += part
        else:
            out.append({"text": part})
    return out


def blocks(lines, hands):
    """(chapters, {lesson: (chapter, title, blocks)}, {q: prompt}, {q: say})"""
    chapters, lessons, ask, say, cur, q = [], {}, {}, {}, None, None
    for l in lines:
        p, b = cut(l.strip())
        if p == "# ":
            chapters.append(b)
        elif p.startswith("## "):
            cur = []
            lessons[int(p[3:])] = (max(0, len(chapters) - 1), b, cur)
        elif p.startswith("<q"):
            q = int(p[3:-1])
            cur.append({"q": q})
        elif p.startswith("<h"):
            cur.append({"show": hands[p[3:-1]]})
        elif p.startswith("<b"):
            cur.append({"board": int(p[3:-1])})
        elif p == "?? ":
            ask.setdefault(q, []).append(segs(b))
        elif p == "== ":
            say[q] = segs(b)
        elif p == "### ":
            cur.append({"h": segs(b)})
        elif p == "!! ":
            cur.append({"point": segs(b)})
        elif p == "%% ":
            cur.append({"aside": segs(b)})
        elif b:
            cur.append({"p": segs(b)})
    return chapters, lessons, ask, say


def build(id):
    raw = json.load(open(ROOT / "work" / f"{id}.q.json"))
    hands, problems = (raw.get("hands", {}), raw["problems"]) if isinstance(raw, dict) else ({}, raw)
    ja, zh = (blocks(text(f"{id}.{k}.txt"), hands) for k in ("ja", "zh"))
    lessons = [dict(no=n, chapter=c, title=t, zh=b, ja=dict(title=ja[1][n][1], blocks=ja[1][n][2])) for n, (c, t, b) in zh[1].items()]
    where = {b["q"]: l["no"] for l in lessons for b in l["zh"] if "q" in b}
    keep = ("label", "round", "seat", "turn", "dora", "doraTile", "hand", "draw", "melds", "answer", "alt", "action", "tag", "riichi", "state", "choices", "pick", "board", "open", "ask", "tiles", "hands")
    out = []
    for i, p in enumerate(problems, 1):
        q = dict(no=i, round="", seat="", turn=0, dora=[], hand=[], draw="", melds=[], answer="", action="discard", accepts=[], explanation=[], lesson=where[i])
        q.update({k: p[k] for k in keep if p.get(k) not in (None, "", [], False) or k in ("hand", "melds", "dora", "draw", "answer")and k in p})
        for k, (z, j) in dict(prompt=(zh[2], ja[2]), say=(zh[3], ja[3])).items():
            if i in z:
                q[k], q[k + "Ja"] = z[i], j[i]
        out.append(q)
    book = dict(id=id, title=META[id][0], lang="ja", kind="course", chapters=zh[0], lessons=lessons, problems=out)
    f = ROOT / "work" / f"{id}.tables.json"
    if f.exists():
        used = {str(b["board"]) for l in lessons for b in l["zh"] if "board" in b} | {str(p["board"]) for p in out if p.get("board")}
        book["boards"] = {k: v for k, v in json.load(open(f)).items() if k in used}
    json.dump(book, open(ROOT / "books" / f"{id}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(id, "lessons", len(lessons), "problems", len(out), "tables", len(book.get("boards", {})))


if __name__ == "__main__":
    dict(mt=mt, build=build)[sys.argv[1]](sys.argv[2])
