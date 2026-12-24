"""Put the page translations books/pages/<id>.txt into books/<id>.json. Run it after any script that builds a book, and after editing a translation."""
import json
import re

from course import ROOT, segs


def read(path):
    out = {}
    for block in re.split(r"^#", path.read_text(), flags=re.M)[1:]:
        head, *lines = block.rstrip("\n").split("\n")
        assert int(head) not in out, (path.name, head)
        out[int(head)] = [segs(l) for l in lines if l.strip()]
    return out


def attach(path):
    pages = read(path)
    file = ROOT / "books" / f"{path.stem}.json"
    book = json.loads(file.read_text())
    scans = [b["scan"] for l in book.get("lessons", []) for b in l["zh"] if "scan" in b]
    scans += [p[k] for p in book["problems"] for k in ("scan", "answerScan") if k in p]
    used, bare = set(), set()
    for s in scans:
        s.pop("translation", None)
        ns = range(s["page"], (s.get("end") or s["page"]) + 1)
        used |= set(ns) & set(pages)
        bare |= set(ns) - set(pages)
        found = {str(n): pages[n] for n in ns if pages.get(n)}
        if found:
            s["translation"] = found
    file.write_text(json.dumps(book, ensure_ascii=False, separators=(",", ":")) + ("\n" if file.read_text().endswith("\n") else ""))
    print(path.stem, "pages", len(used), "without translation", sorted(bare), "unused", sorted(set(pages) - used))


if __name__ == "__main__":
    for path in sorted((ROOT / "books/pages").glob("*.txt")):
        attach(path)
