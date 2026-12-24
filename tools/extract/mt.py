"""Offline translation with a local model (ollama). Lines in, lines out; tiles and numbers are compared with the original."""
import json
import re
import sys
import time
import urllib.request

from scan import ROOT

import os

MODEL = os.environ.get("MT_MODEL", "mlx")
CACHE = ROOT / "work" / os.environ.get("MT_CACHE", "mt_cache.json")
TILE = re.compile(r"\[[0-9mpsz□]+\]|[0-9][mps]|[1-7]z|<[a-z]:\d+>")
NUM = re.compile(r"(?:\d+|[一二两三四五六七八九十])(?=枚|張|张|種|种|点|分|番|ハン|翻|巡|符|倍|％|%)")
SYSTEM = """你是日本麻将（立直麻将）书籍的中文译者。把日文逐行译成自然、简洁的简体中文，读者是中国的麻将爱好者。
规则：
1. 输入每行以“编号|”开头。每行译成一行，保留相同的编号，不合并、不拆分、不遗漏。只输出译文。
2. 牌的记号原样保留，不要改写，也不要换成汉字：5m（万子）、3p（饼子）、7s（索子）、1z-7z（字牌）、[234p] 这样的牌组、<q:12> 这样的标记。每行里记号的个数必须和原文相同。
3. 数字（枚数、点数、巡目、翻数、百分比）必须和原文相同，单位译成 枚、点、巡、番、符。
4. 原文来自文字识别，可能有错字（例如“一”和“ー”、“力”和“カ”、“り”和“リ”混淆，“*”是脚注记号）。按麻将常识理解正确的意思，不要照抄错字，也不要在译文里说明。
5. 不要留下日文假名，不要出现英文单词。语气平实，像教科书或作者本人在说话，不要文言腔。人名保留汉字。
术语：ブロック=块（5ブロック=5块，6ブロック=6块，绝不是面子） メンツオーバー=搭子过多 カン8s/カン7m（カン后面直接跟数牌）=坎8s/坎7m，指坎张听，不是杠 ペン3m=边3m 打牌/打X=打X 引き/ツモX=摸X（“4p-7p引き”=摸到4p或7p） 受け/受ける=取某种形状 広さ=进张宽度 裏目=摸反 ツモ切り=摸切 手出し=手切 テンパイ外し=不取听牌 高目/安目=高目/低目 リャンメンカンチャン=两面坎张 4連形=四连形 一発=一发 ひっかけ=骗筋 メンツ=面子 雀頭/ヘッド/アタマ=雀头 ターツ=搭子 トイツ=对子 アンコ/暗刻=暗刻 コーツ=刻子 シュンツ=顺子 リャンメン=两面 カンチャン=坎张 ペンチャン=边张 シャンポン/シャボ=对碰 タンキ=单骑 ノベタン=延单骑 リャンカン=两坎 亜リャンメン=亚两面 中ぶくれ=中膨 くっつき=靠张 孤立牌/浮き牌=孤张 愚形=愚形 好形=好形 テンパイ=听牌 イーシャンテン/1シャンテン=一向听 2シャンテン=两向听 受け入れ=进张 手変わり=改良 フリテン=振听 リーチ=立直 ダマ/ダマテン/ヤミテン=默听 追っかけリーチ=追立 先制リーチ=先制立直 ツモ=自摸或摸到（按上下文） ロン/出アガリ=荣和 アガリ=和牌 放銃/振り込み=放铳 鳴く/仕掛け=鸣牌 ポン=碰 チー=吃 カン=杠 メンゼン=门清 配牌=起手牌 打点=打点 押し引き=押引 押す=押 オリ/ベタオリ=弃和 回し打ち=兜牌 現物=现物 スジ=筋 無スジ=无筋 裏スジ=里筋 壁/カベ=壁 安全牌=安全牌 ドラ=宝牌 赤ドラ=赤宝牌 裏ドラ=里宝牌 ドラ表示牌=宝牌指示牌 役牌=役牌 オタ風=客风 親=庄家 子=闲家 上家/対面/下家=上家/对家/下家 トップ=一位 ラス=四位 トップ目=领先者 ラス目=末位 オーラス=终局（南4局） 半荘=半庄 1翻/1ハン=1番 満貫=满贯 ハネ満=跳满 倍満=倍满 役満=役满 形テン/ケイテン/ケーテン=形式听牌（不是一向听） ドラドラ=两张宝牌 ハイテイ=海底（最后一张牌） ホウテイ=河底 リンシャン=岭上 ダブリー/ダブルリーチ=双立直 ツモ切りリーチ=摸切立直 生牌=生张 地獄単騎=地狱单骑 残り山=牌山剩余 着順=名次 2着/3着/4着=第二名/第三名/第四名 Nハン=N番（翻数不变：3ハン=3番，2ハン=2番） シャンテン戻し=退向听 赤=赤宝牌 役役ダッシュ=役役冲刺 トイトイスキップ/ダッシュ=对对和切换/冲刺 ノーテン=未听 巡目=第N巡 マンズ=万子 ピンズ=饼子 ソーズ=索子 数牌=数牌 字牌=字牌 
役名：タンヤオ=断幺 ピンフ=平和 イーペーコー=一杯口 リャンペーコー=二杯口 三色=三色 イッツー/一通=一气通贯 チャンタ=混全带幺九 ジュンチャン=纯全带幺九 チートイツ=七对子 トイトイ=对对和 サンアンコウ=三暗刻 スーアンコウ=四暗刻 ホンイツ=混一色 チンイツ=清一色 メンホン=门清混一色 メンチン=门清清一色 メンタンピン=立直断幺平和 ホンロウ=混老头 コクシ=国士无双 喰いタン=鸣牌断幺 後付け=后付"""
SHOTS = [("1|7zをシャンポンでアガリにくいと見て、ツモ[36p]で好形になる打5sとする。\n2|2sと5sの比較。受け入れは5s切りが20枚で最大だが、ドラを使えるカンチャンを残したい。",
          "1|7z做对碰不容易和牌，所以打5s，摸到[36p]就能变成好形。\n2|比较2s和5s。进张以切5s的20枚最多，但想留下能用上宝牌的坎张。"),
         ("1|ソーズの3面待ちを活かすにはヘッドが必要。4sをヘッドに固定して、素直にくっつきテンパイを狙う。先にピンズが埋まったらカン8s待ちでも即リーが実戦的。\n2|ピンズを[1p1p]と[3p5p]に分けると6ブロックになる。5pを切れば余剰牌なしで5ブロックにできる。\n3|ただ、ここで1mをツモ切るのは損です。みなさんも、こんな場面ではひと呼吸おいて考えてみてください。",
          "1|要用上索子的三面听，就需要雀头。把4s固定为雀头，老实地瞄准靠张听牌。如果饼子先摸齐，就算是听坎8s，立即立直也更实战。\n2|把饼子分成[1p1p]和[3p5p]，就有6块。切5p就能没有多余牌地变成5块。\n3|不过，在这里摸切1m是吃亏的。遇到这种场面，大家也先停一拍，好好想一想。")]


def call(text, temp=0.1, seed=1):
    msgs = [dict(role="system", content=SYSTEM)]
    for a, b in SHOTS:
        msgs += [dict(role="user", content=a), dict(role="assistant", content=b)]
    msgs.append(dict(role="user", content=text))
    if MODEL == "mlx":  # mlx_lm.server on this machine, see README
        body = json.dumps(dict(messages=msgs, temperature=temp, seed=seed, max_tokens=4000, chat_template_kwargs=dict(enable_thinking=False))).encode()
        t0 = time.time()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8791/v1/chat/completions", body, {"Content-Type": "application/json"}), timeout=900))
        return re.sub(r"(?s)<think>.*?</think>", "", r["choices"][0]["message"]["content"]), r["usage"]["completion_tokens"], time.time() - t0
    body = json.dumps(dict(model=MODEL, messages=msgs, stream=False, think=False, keep_alive="30m", options=dict(temperature=temp, seed=seed, num_ctx=8192, num_predict=4000))).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", body, {"Content-Type": "application/json"}), timeout=900))
    return r["message"]["content"], r.get("eval_count", 0), r.get("eval_duration", 1) / 1e9


def tokens(t):
    """Single tiles in the text, groups opened up, so that [23p] and 2p3p count the same."""
    out = []
    for x in TILE.findall(t):
        if x[0] == "[":
            for d, k in re.findall(r"([0-9□]+)([mpsz]?)", x):
                out += [c + k for c in d]
        else:
            out.append(x)
    return sorted(out)


def numbers(t):
    t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    return sorted(set("一二三四五六七八九十".find(n.replace("两", "二")) + 1 if n in "一二两三四五六七八九十" else int(n) for n in NUM.findall(t)))


def faults(ja, zh):
    out = []
    if tokens(ja) != tokens(zh):
        out.append("牌")
    dig = lambda t: {x for x in numbers(re.sub(r"[一二两三四五六七八九十]", "·", t))}
    if not dig(ja) <= set(numbers(zh)) or not {x for x in dig(zh) if x > 2} <= set(numbers(ja)) | {int(x) for x in re.findall(r"\d+", ja.translate(str.maketrans("０１２３４５６７８９", "0123456789")))}:
        out.append("数字")
    if re.search(r"[ぁ-ゖァ-ヺ]", zh):
        out.append("假名")
    if re.search(r"[A-Za-z]{4,}", re.sub(r"[A-Za-z]{4,}", lambda m: "" if m[0] in ja else m[0], TILE.sub("", zh))):
        out.append("英文")
    if re.search(r"カン\d[mps]", ja) and re.search(r"杠\d[mps]", zh) and "杠" not in ja:
        out.append("坎")
    sh = lambda t, u: sorted({"イ": "1", "リ": "2", "一": "1", "两": "2", "二": "2", "三": "3", "四": "4"}.get(c, c) for c in re.findall(u, t.translate(str.maketrans("１２３４", "1234"))))
    if set(sh(ja, r"([1-4一二三四]|イ(?=ー)|リ(?=ャン))(?:ー|ャン)?シャンテン")) != set(sh(zh, r"([1-4一两二三四])向听")):
        out.append("向听")
    if "宝牌宝牌" in zh or re.search("ハイテイ|ホウテイ", ja) and "荒牌" in zh:
        out.append("用语")
    ban = lambda t: sorted(set(re.findall(r"(\d+)(?:ハン|翻|番)", t.translate(str.maketrans("０１２３４５６７８９", "0123456789")))))
    if ban(ja) != ban(zh):
        out.append("番")
    if "ブロック" in ja and "块" not in zh:
        out.append("块")
    if len(ja) > 30 and not 0.35 < len(zh) / len(ja) < 1.35:
        out.append("长度")
    return out


def translate(lines, log=True):
    """{ja: (zh, [faults])}. Only lines not translated before reach the model."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [l for l in dict.fromkeys(lines) if l not in cache]
    chunks, cur = [], []
    for l in todo:
        if cur and (sum(map(len, cur)) + len(l) > 700 or len(cur) >= 10):
            chunks.append(cur); cur = []
        cur.append(l)
    chunks += [cur] if cur else []
    done = 0
    for c in chunks:
        left, best = c, {}
        for attempt in range(3):
            groups = [left] if attempt == 0 else [[x] for x in left]
            for g in groups:
                text, n, s = call("\n".join(f"{i}|{x}" for i, x in enumerate(g, 1)), 0.1 + 0.25 * attempt, attempt + 1)
                got = {int(m[1]): m[2].strip() for m in re.finditer(r"^(\d+)\s*[|｜](.*)$", text, re.M)}
                for i, x in enumerate(g, 1):
                    if got.get(i):
                        f = faults(x, got[i])
                        if x not in best or len(f) < len(best[x][1]):
                            best[x] = (got[i], f)
            left = [x for x in c if x not in best or best[x][1]]
            if not left:
                break
        for x in c:
            cache[x] = best.get(x, ("", ["没有译文"]))
        done += len(c)
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
        if log:
            print(f"mt {done}/{len(todo)}  {n / max(s, .01):.0f} tok/s", flush=True)
    return {l: tuple(cache[l]) for l in lines}


if __name__ == "__main__":
    P = json.load(open(ROOT / "books" / "300.json"))["problems"]
    s = lambda x: "".join(q.get("text") or q.get("tile") or "[" + "".join(q["hand"]) + "]" for q in x).replace("\n", "")
    pick = [P[i] for i in (4, 5, 7, 40, 88, 130, 171, 205, 260, 290)]
    t = time.time()
    r = translate([s(p["explanation"]) for p in pick])
    print("sec", round(time.time() - t), sum(len(s(p["explanation"])) for p in pick))
    for p in pick:
        print("JA", s(p["explanation"])); print("ME", s(p["zh"])); print("LM", *r[s(p["explanation"])]); print()
