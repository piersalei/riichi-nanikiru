"""work/<id>.pages.json -> {page: [Japanese paragraph]}. A sentence that runs over the page end is kept whole on the first page."""
import json
import re
import unicodedata

from scan import ROOT, np

TILES = re.compile(r"\[[0-9mpsz]+\]|[0-9][mpsz]")
FIX = [(r"(巡|裏|注|ラス|トップ|(?<=[1-4])着|親の役|項)日(?!本)", r"\1目"), ("放統", "放銃"), ("[ヅジ]モ(?!ン)", "ツモ"), (r"スジの力(?=が|を|は)", "スジの方"), ("前間", "前問"), ("再解休|専解休", "再解体"), ("山現", "出現"),
       ("イーベー", "イーペー"), ("ピンプ", "ピンフ"), ("ニ萬", "二萬"), (r"シモ(?=\[?[0-9][0-9]*[mpsz])", "ツモ"), ("国土[無无][双水]", "国士無双"), ("国土へ", "国士へ"), ("リャシメン|リヤンメン", "リャンメン"), ("駄日", "駄目"), (r"(?<=\d枚)日", "目"), ("目?高日(?=ピン|イー|タン|一)", "高目"), ("ピンク(?=ドラ|一|[。、])", "ピンフ"), ("ピンフィー", "ピンフイー"), ("ーペーコー", "ーペーコー"), ("宜言", "宣言"), ("(?<=[ァ-ヶ一-龥])ニ暗刻|ミ暗刻", "三暗刻"), ("アガリ辛", "アガリ率"), (r"\\\(\\rightarrow\\\)", "→"), (r"^\[?(?:状況|対局者|練習問題[.\d®]*|解答[.\d]*)$|^[ー→]+$|^笑。$", ""), ("プ[口囗]", "プロ"), ("ピンフー(?=気?通)", "ピンフ一"), (r"^column\.\d+$|^[—∞]+$", ""), (r"シャンボン", "シャンポン"), ("待ち際", "待ち牌"), (r"[•·]", "・"), (r"…?・{2,}…?|\.{3,}|…・+", "……"), ("危険[.．]", "危険"), ("満費", "満貫"), ("べタ", "ベタ"), ("ションの", "ション牌の"), ("と1頭", "と1雀頭"), (r"((?:[0-9][mpsz]|\]))O(?=[0-9\[])", r"\1。"), ("°", ""), ("日指す", "目指す"), (r"^.{0,3}頼度(?=.{4})", ""), (r"ツ([0-9][mpsz])モ", r"ツモ\1"), (r"(?<=モ)([0-9][mpsz])打(?=[。、( ])", r"打\1"), ("(?<=率|銃|リ)¥|¥(?=[0-9])", "率"), (r"((?:\[[0-9mpsz]+\]|[0-9][mpsz])+)\(\)", r"(\1)"),
       (r"((?:[0-9][mpsz]|\]))o(?!r)", r"\1。"), (r"\^(?=[0-9][mpsz])", ""), (r"^[Ll]es\S{0,3}?(?=\d*[^\w\d]|\D)[0&.]*", ""), (r"^(?:ー{1,2}|—+|一一|\-+)(?=[^ー])", "——")]
LABEL = re.compile(r"(?:ツモ|ドラ|リーチ|ポン|チー|カン|加カン|アンカン|明カン|Answer|Or'?|or|[ABQ]?[.。]?\d{1,3}|★+|信頼度|理解度|Less.*|出る|親|[、。・.…]+|↓|→|←|↑|の|と|0)+")
START = re.compile(r"[①-⑳■●◆▼★☆※・【［〈《<＜]|——|[（(]?[0-9０-９][)）.]|渋川「|石橋「|Q\.|A\.|[ABCDＡ-Ｄ][:：]|[ABC](?=[0-9ァ-ヶ][mpsz]?[ぁ-んァ-ヶ一-龥])")
END = re.compile(r"[。！？!?」』】］）)]$")


def revisions(book):
    f = ROOT / "books/revisions/pages.json"
    return json.loads(f.read_text()).get(book, {}) if f.exists() else {}


def clean(t):
    t = "".join(c if "①" <= c <= "⑳" or c in "…～" else unicodedata.normalize("NFKC", c) for c in t)
    for a, b in FIX:
        t = re.sub(a, b, t)
    t = re.sub("([一二三四五伍六七八九])[萬罵](?![人点円])", lambda m: f"{'一二三四五六七八九'.find(m[1].replace('伍', '五')) + 1}m", t)
    return re.sub(rf"(?:{TILES.pattern})+", lambda m: m[0] if TILES.fullmatch(m[0]) else "[" + re.sub(r"[\[\]]", "", m[0]) + "]", t).strip()


JUNK = re.compile(r"萬+|【(?:牌?図.?|】図)】?|】図【|赤+|.")


def paragraphs(book):
    """{page: [(text, open)]}: open is true when the last line of the page has no end."""
    pages = json.loads((ROOT / "work" / f"{book}.pages.json").read_text())
    ends = sorted(l[2] for p in pages.values() for l in p["lines"] if re.search("[ぁ-ん]", l[0]))
    rev, out = revisions(book), {}
    for page, v in pages.items():
        if page in rev and isinstance(rev[page], list) and rev[page] and isinstance(rev[page][0], str):
            out[int(page)] = [(t, False, False) for t in rev[page]]
            continue
        L = []
        hs = [l[3] for l in v["lines"] if l[3]]
        usual = float(np.median(hs)) if hs else 0
        for i, (t, x0, x1, h, y0, y1) in enumerate(v["lines"]):
            t = clean(t)
            for a, b in rev.get(page, []):
                t = t.replace(a, b)
            if JUNK.fullmatch(t) and not TILES.fullmatch(t):
                continue
            if not re.search("[ぁ-ん]", TILES.sub("", t)) and TILES.search(t):  # a row of tiles; the riichi tile lies on its side
                t = re.sub("^[^\\[0-9ァ-ヶ一-龥]*萬+$|[¥$&*]\\S*$|萬+$", "", t)
            words = TILES.sub("", t)
            if book in ("majin", "digital") and int(page) < 1000 and y1 < 75:
                continue  # running head
            if h and h < 0.62 * usual and re.fullmatch("[ぁ-んァ-ヶー]+", t):
                continue  # reading aid
            if not t or h and LABEL.fullmatch(words) and (len(t) < 7 or not TILES.search(t)):
                continue
            if book == "tesuji" and re.match(r"解答0?\d+", t) or book == "hitome" and not words and y0 < 90 or re.fullmatch(r"第?\d+(?:ページ)?", t):
                continue
            if book == "jissen" and not re.search("[ぁ-んァ-ヶ]", words) and not re.search("状況|局.*点", words):
                continue
            if h and not re.search("[ぁ-んァ-ヶ一-龥]", words) and not re.search(r"\d", words):
                continue  # misread drawings
            if re.fullmatch(r"[A-Z0-9 !:.|/\-]{4,}", words) and not re.fullmatch(r"[-\d%,.]+", words):
                continue
            L.append((t, x0, x1, h or usual, bool(words) and not (LABEL.fullmatch(re.sub(r"[^ァ-ヶ一-龥ぁ-ん]", "", words) or "ツモ") and len(re.findall("[0-9]", t)) > 6), y0))
        full = [l for l in L if l[2] - l[1] > v["width"] * (0.42 if book == "jissen" else 0.6) and l[4]]
        left = float(np.percentile([l[1] for l in full], 20)) if full else 0
        right = float(np.percentile([l[2] for l in full], 75)) if full else v["width"]
        ps, prev = [], None
        for l in L:
            t, x0, x1, h, words, _ = l
            pitch = 0.8 * usual
            if prev and prev[4] and re.fullmatch(r"[-△▲]?[\d,]+", t):
                ps[-1][0] += " " + t  # the value under a bar
                continue
            new = not prev or not words or not prev[4] or x0 > left + 0.55 * pitch or prev[2] < right - 1.7 * pitch or START.match(t) or prev[3] > 1.45 * h and prev[3] > 1.3 * usual and prev[2] - prev[1] < 0.7 * (right - left)
            centre = lambda q: full and q[4] and q[1] > left + 1.2 * pitch and abs((q[1] - left) - (right - q[2])) < 2.2 * pitch and not TILES.search(q[0]) and not START.match(q[0])
            if new and prev and book in ("majin", "digital", "tesuji", "hitome") and centre(l) and centre(prev) and not END.search(prev[0]) and prev[2] - prev[1] > x1 - x0 and l[5] - prev[5] < 2.2 * usual and re.search("[ぁ-ん]", prev[0]):
                new = False
            if new:
                ps.append([t, x0 <= left + 0.55 * pitch and words and not START.match(t), False])
            else:
                a, b = re.search(r"(\[[0-9mpsz]+\]|[0-9][mpsz])$", ps[-1][0]), re.match(r"(\[[0-9mpsz]+\]|[0-9][mpsz])", t)
                if a and b:  # one group of tiles printed over two lines
                    ps[-1][0] = ps[-1][0][:a.start()] + f"[{a[0].strip('[]')}{b[0].strip('[]')}]" + t[b.end():]
                else:
                    ps[-1][0] += t
            prev = l
        if ps and prev and prev[4]:
            ps[-1][2] = prev[2] > right - 1.7 * pitch and not END.search(prev[0]) or prev[2] > right - 0.6 * pitch and not re.search("[。！？]$", prev[0])
        out[int(page)] = [tuple(p) for p in ps if book in ("chin", "agari") or not (TILES.fullmatch(p[0]) and len(re.findall(r"\d", p[0])) < 3)]
    return out


def vertical(book, out):
    """The three 多井隆晴 books: explanation pages come from page_vertical.py."""
    for page, L in json.loads((ROOT / "work" / f"{book}.vertical.json").read_text()).items():
        ps, prev = [], None
        for i, (t, indented, large) in enumerate(L):
            if book == "jissen" and large == 3:
                continue  # red headings, translated by eye in books/revisions/headings.json
            t = re.sub("^——(?=[^—])", "" if indented else "ー", clean(t)) if t[0] in "ー一" else clean(t)
            t = re.sub("^(?:解答)?・?解[説說]", "", t)
            if JUNK.fullmatch(t):
                continue
            if not t or t in ("白鳥翔", "松本吉弘", "日向藍子", "多井隆晴"):
                continue
            if prev and TILES.fullmatch(t) and TILES.fullmatch(ps[-1][0].split("　")[-1]):
                ps[-1][0] += "　" + t  # hand, drawn tile, dora
                prev = (t, True, large)
                continue
            if prev and ps[-1][0][0] == "■" and len(ps[-1][0]) < 18 and len(t) < 18 and not t.startswith("■") and not re.search("[。！？!?]$", ps[-1][0]):
                ps[-1][0] += t  # a heading of two columns
                prev = (t, True, large)
                continue
            if indented and prev and not large and not prev[2] and not TILES.search(ps[-1][0][-12:]) and re.search("[ぁ-んァ-ヶ一-龥ー、]$", ps[-1][0]) and ps[-1][0][0] != "■" and len(ps[-1][0]) > 14 and not START.match(t):
                indented = False  # a small first character
            if t.startswith("■"):
                ps.append([t, False, False])
            elif prev and ps[-1][0][0] == "■":
                ps.append([t, False, False])
            elif not prev or indented or prev[2] != large or prev[1] and prev[2]:
                if large and prev and prev[2]:
                    ps[-1][0] += t  # a heading of several columns
                else:
                    ps.append([t, not indented and not large, False])
            else:
                ps[-1][0] += t
            prev = (t, indented and not large and TILES.fullmatch(t) is not None, large)
        for a, b in revisions(book).get(page, []):
            assert any(a in p[0] for p in ps), (book, page, a)
            for p in ps:
                p[0] = p[0].replace(a, b)
        if ps:
            ps[-1][2] = ps[-1][0][0] != "■" and not re.search("[。！？!?]$", ps[-1][0]) and not TILES.fullmatch(ps[-1][0])
        out[int(page)] = [tuple(p) for p in ps]


def shapes(ps):
    """《アガリ率５％アップ》: the fixed phrases about waits, joined to whole sentences."""
    t = ""
    for p, *_ in ps:
        p = re.sub(r"^.*?[▶封村]+[^\[]*(?=\[|$)", "", p)
        p = re.sub(r"[「\[【]?参[照点](?:[AB]\d?(?:[-.]\d)?)+", "", p)
        p = re.sub(r"(?:\d枚[、:]?)+$", "", p) if re.fullmatch(r"(?:\d枚[、:]?)+|.*形は(?:\d枚)+", p) else p
        t += re.sub(r"^す」(?=\d)|^扛", "打", p) if re.search(r"[ぁ-ん]", p) or TILES.fullmatch(p) or p.startswith("(") else ""
    first = lambda x: re.sub(r"^\[([0-9mpsz]+)\](?:A?打(?:国は季)?)?(?=\[)", lambda m: "" if len(re.findall(r"\d", m[1])) > 12 else m[0], x)
    return [(re.sub(r"^打(?=\[)", "", first(x)), False, False) for x in re.findall(r"[^。]+。|[^。]+$", t)]


def ranges(book):
    """Pages read one after another in the app."""
    b = json.loads((ROOT / "books" / f"{book}.json").read_text())
    scans = [x["scan"] for l in b.get("lessons", []) for x in l["zh"] if "scan" in x] + [p[k] for p in b["problems"] for k in ("scan", "answerScan") if k in p]
    return sorted({(s["page"], s.get("end") or s["page"]) for s in scans})


def boxed(ps):
    """「魔神への道 N」: the label stands beside two lines and lands in the middle of the sentence."""
    out = []
    for t, a, b in ps:
        if out and out[-1][0].startswith("魔神への道") and len(out[-1]) == 4 and len(t) < 26 and not END.search(out[-1][0]):
            out[-1] = (out[-1][0] + t, *out[-1][1:3])
            continue
        m = re.search(r"魔神への道(\d+)", t)
        out.append((f"魔神への道{m[1]}:" + t.replace(m[0], ""), a, b, 1) if m else (t, a, b))
    return [x[:3] for x in out]


def book_text(book):
    ps, out = paragraphs(book), {}
    if (ROOT / "work" / f"{book}.vertical.json").exists():
        vertical(book, ps)
    if book == "majin":
        ps = {p: boxed(v) for p, v in ps.items()}
    if book == "agari":
        ps = {p: shapes(v) for p, v in ps.items()}
    for a, b in ranges(book):
        cur = [[t for t, *_ in ps.get(p, [])] for p in range(a, b + 1)]
        for i in range(len(cur) - 1):
            x, y = ps.get(a + i, []), ps.get(a + i + 1, [])
            if x and y and x[-1][2] and y[0][1] and cur[i] and cur[i + 1]:
                first = cur[i + 1][0]
                m = re.search(r"[。！？](?![」』）)])[」』）)]*", first)
                k = m.end() if m else len(first)
                cur[i][-1] += first[:k]
                cur[i + 1][:1] = [first[k:]] if first[k:].strip() else []
        for i, c in enumerate(cur):
            if c:
                out[a + i] = c
    return out


if __name__ == "__main__":
    import sys
    for b in sys.argv[1:]:
        r = book_text(b)
        n = [t for v in r.values() for t in v]
        print("=====", b, "pages", len(r), "paragraphs", len(n), "chars", sum(map(len, n)))
        (ROOT / "work/tl" / f"{b}.ja.txt").write_text("".join(f"#{p}\n" + "\n".join(v) + "\n" for p, v in sorted(r.items())))
