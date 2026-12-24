"""押引 zip (Unity TextAssets) → books/oshihiki.json. Usage: oshihiki.py <folder with the unpacked json files>
Every distinct set of conditions is kept once; the simulated result depends only on the conditions, the hand illustrates them."""
import collections
import glob
import json
import random
import sys

TYPES = ["Rvs1R", "Rvs2R", "MIvs1R", "MInaki"]
SIT = ["トンパツ", "南1・平ら", "南1・4万・トップ", "南1・1万・ラス目"]
SHAPE = ["待ち 三面張", "待ち 両面25,58", "待ち 字牌シャボ", "待ち 筋カン28", "待ち 2枚見えカン37", "待ち 無筋カン37", "待ち 両無筋カン46",
         "完全一向聴", "両面両面一向聴", "両面リャンカン一向聴", "カンチャンリャンカン一向聴"]
DANGER = ["初手 筋2378", "初手 無筋2378", "初手 無筋456"]
REL = ["子VS子", "親VS子", "子VS親", "子", "親"]


def tile(i):
    return {10: "0m", 20: "0p", 30: "0s"}.get(i) or f"{i % 10}{'mpsz'[i // 10]}"


def hand(h):
    order = lambda i: (0 if i <= 10 else (i - 1) // 10, 5.5 if i in (10, 20, 30) else (i - 1) % 10 + 1)
    out = ""
    for s in range(4):
        t = [tile(i)[0] * h[i] for i in sorted((i for i in range(1, 38) if h[i]), key=order) if tile(i)[1] == "mpsz"[s]]
        out += "".join(t) + "mpsz"[s] if t else ""
    return out


def record(p):
    b = p["bikou"]; pick = lambda xs, pre="": next(i for i, x in enumerate(xs) if pre + x in b)
    n = p["shubetu"] == "MInaki"
    if n:
        shape = 7 + pick(SHAPE[7:], "スルー "); han = int(next(x for x in b if x.startswith("副露"))[3]); danger = 0 if "チー 両面待ち" in b else 1
        rel = 3 + (p["oya"] == 0); extra = int("ピンフあり" in b)
    else:
        shape = 7 + pick(SHAPE[7:], "受け入れ ") if p["shubetu"] == "MIvs1R" else pick(SHAPE[:7])
        han = int(next(x for x in b if x.endswith("ハン"))[0]); danger = pick(DANGER); rel = pick(REL[:3]); extra = 0
    turn = int(next(x for x in b if x.endswith("巡目"))[:-2])
    seen = [[s, i, tile(t)] for s, r in enumerate(p["sutehais"]) for i, t in enumerate(r) if t]
    call = tile(p["sutehais"][3][-1]) if n else ""
    res = [[round(x, 1) for x in r[:6]] + [round(r[6]), round(r[7], 2), round(r[8], 2)] for r in p["results"]]
    if p["shubetu"] == "MIvs1R":
        res[0].append(p["results"][0][9])  # how far to keep pushing after this tile: 0, 5, 10, 15 or 100
    cond = [TYPES.index(p["shubetu"]), shape, han, danger, rel, extra, pick(SIT), turn]
    return cond, [hand(p["mytehai"]), tile(p["shotehai"]), tile(p["dora_marker"]), p["oya"], [[s, t] for s, t in enumerate(p["ritijuns"]) if t], [x for x in seen if not (n and x[0] == 3 and x[2] == call)], call, res]


def main(folder):
    P = []
    for f in sorted(glob.glob(folder + "/**/*.json", recursive=True)):
        s = json.load(open(f, encoding="utf-8-sig"))["0 TextAsset Base"]["1 string m_Script"].lstrip("\ufeff")
        dec = json.JSONDecoder(); i = 0
        while i < len(s):
            if s[i] in " \r\n\t,[]":
                i += 1; continue
            o, i = dec.raw_decode(s, i)
            if o.get("results"): P.append(o)
    D = {}; clash = 0
    for p in P:
        c, r = record(p); k = tuple(c)
        if k in D and D[k][7] != r[7]: clash += 1; print("冲突", k, D[k][7], r[7]) if clash < 4 else None
        D.setdefault(k, r)
    print("读入", len(P), "不同条件", len(D), "同条件结果不同", clash)
    # Study order: alternate push and fold answers, clear decisions near the border first.
    rnd = random.Random(7); order = []
    for t in range(4):
        side = {True: [], False: []}
        for k, r in D.items():
            if k[0] == t:
                d = r[7][0][8] - r[7][1][8]; side[d > 0].append((abs(abs(d) - 5) // 3 if abs(d) > 1 else 9, rnd.random(), k))
        a, b = (sorted(side[x]) for x in (True, False)); mix = []
        while a or b:
            src = a if a and (not b or rnd.random() < .5) else b
            mix.append(src.pop(0)[2])
        order.append(mix); print(TYPES[t], len(mix))
    seq = []
    for i in range(max(map(len, order))):
        four = [o[i] for o in order if i < len(o)]; rnd.shuffle(four); seq += four
    json.dump(dict(id="oshihiki", title="押引判断", lang="zh", kind="push", rows=[[*k, *D[k]] for k in seq]), open("books/oshihiki.json", "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1])
