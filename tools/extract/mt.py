"""Offline translation with a local model (ollama). Lines in, lines out; tiles and numbers are compared with the original."""
import json
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MODEL = os.environ.get("MT_MODEL", "mlx")
CACHE = ROOT / "work" / os.environ.get("MT_CACHE", "mt_cache.json")
TILE = re.compile(r"\[[0-9mpsz□]+\]|[0-9][mps]|[1-7]z|<[a-z]:\d+>")
NUM = re.compile(r"(?:\d+|[一二两三四五六七八九十])(?=枚|張|张|種|种|点|分|番(?!手)|ハン|翻|巡|符|倍|％|%)")
SYSTEM = """你是日本麻将（立直麻将）书籍的中文译者。把日文逐行译成自然、简洁的简体中文，读者是中国的麻将爱好者。
规则：
1. 输入每行以“编号|”开头。每行译成一行，保留相同的编号，不合并、不拆分、不遗漏。只输出译文。
2. 牌的记号原样保留，不要改写，也不要换成汉字：5m（万子）、3p（饼子）、7s（索子）、1z-7z（字牌）、[234p] 这样的牌组、<q:12> 这样的标记。每行里记号的个数必须和原文相同。
3. 数字（枚数、点数、巡目、翻数、百分比）必须和原文相同，单位译成 枚、点、巡、番、符。
4. 原文来自文字识别，可能有错字（例如“一”和“ー”、“力”和“カ”、“り”和“リ”混淆，“*”是脚注记号）。按麻将常识理解正确的意思，不要照抄错字，也不要在译文里说明。
5. 不要留下日文假名，不要出现英文单词。语气平实，像教科书或作者本人在说话，不要文言腔。人名保留汉字。
6. 译文要像中文作者直接写的：按中文语序断句，长定语拆成短句，不用“进行……的吃”“作为……而言”这类直译腔。
术语：ブロック=块（5ブロック=5块，6ブロック=6块，绝不是面子） メンツオーバー=搭子过多 カン8s/カン7m（カン后面直接跟数牌）=坎8s/坎7m，指坎张听，不是杠 ペン3m=边3m 打牌/打X=打X 引き/ツモX=摸X（“4p-7p引き”=摸到4p或7p） 受け/受ける=取某种形状 広さ=进张宽度 裏目=摸反 ツモ切り=摸切 手出し=手切 テンパイ外し=不取听牌 高目/安目=高目/低目 リャンメンカンチャン=两面坎张 4連形=四连形 一発=一发 ひっかけ=骗筋 メンツ=面子 雀頭/ヘッド/アタマ=雀头 ターツ=搭子 トイツ=对子 アンコ/暗刻=暗刻 コーツ=刻子 シュンツ=顺子 リャンメン=两面 カンチャン=坎张 ペンチャン=边张 シャンポン/シャボ=对碰 タンキ=单骑 ノベタン=延单骑 リャンカン=两坎 亜リャンメン=亚两面 中ぶくれ=中膨 くっつき=靠张 孤立牌/浮き牌=孤张 愚形=愚形 好形=好形 テンパイ=听牌 イーシャンテン/1シャンテン=一向听 2シャンテン=两向听 受け入れ=进张 手変わり=改良 フリテン=振听 リーチ=立直 ダマ/ダマテン/ヤミテン=默听 追っかけリーチ=追立 先制リーチ=先制立直 ツモ=自摸或摸到（按上下文） ロン/出アガリ=荣和 アガリ=和牌 放銃/振り込み=放铳 鳴く/仕掛け=鸣牌 ポン=碰 チー=吃 カン=杠 メンゼン=门清 配牌=起手牌 打点=打点 押し引き=押引 押す=押 オリ/ベタオリ=弃和 回し打ち=兜牌 現物=现物 スジ=筋 無スジ=无筋 裏スジ=里筋 壁/カベ=壁 安全牌=安全牌 ドラ=宝牌 赤ドラ=赤宝牌 裏ドラ=里宝牌 ドラ表示牌=宝牌指示牌 役牌=役牌 オタ風=客风 親=庄家 子=闲家 上家/対面/下家=上家/对家/下家 トップ=一位 ラス=四位 トップ目=领先者 ラス目=末位 オーラス=终局（南4局） 半荘=半庄 1翻/1ハン=1番 満貫=满贯 ハネ満=跳满 倍満=倍满 役満=役满 形テン/ケイテン/ケーテン=形式听牌（不是一向听） ドラドラ=两张宝牌 ハイテイ=海底（最后一张牌） ホウテイ=河底 リンシャン=岭上 ダブリー/ダブルリーチ=双立直 ツモ切りリーチ=摸切立直 生牌=生张 地獄単騎=地狱单骑 残り山=牌山剩余 着順=名次 2着/3着/4着=第二名/第三名/第四名 Nハン=N番（翻数不变：3ハン=3番，2ハン=2番） シャンテン戻し=退向听 赤=赤宝牌 役役ダッシュ=役役冲刺 トイトイスキップ/ダッシュ=对对和切换/冲刺 ノーテン=未听 巡目=第N巡 マンズ=万子 ピンズ=饼子 ソーズ=索子 数牌=数牌 字牌=字牌 局収支=局收支 半荘収支=半庄收支 アガリ率/和了率=和牌率 放銃率=放铳率 流局率=流局率 ノーチャンス=无机会 ワンチャンス=一机会 モロ引っ掛け/モロひっかけ=直接骗筋 ウラスジ=里筋 またぎスジ/またぎ=跨筋 間四軒=间四间 空切り=空切 スライド=滑动（换牌） ターニングポイント=转折点 場況=场况 山読み=读牌山 手牌読み=读手牌 鳴き読み=副露读牌 牌姿=牌形 絞る=扣住不打 一鳴き=第一张就鸣 バック=后付 喰い伸ばし/食い伸ばし=吃牌延展 チーテン/ポンテン=吃/碰后听牌 片アガリ/片和了=只有一边能和 ツモ専=只能自摸 2軒リーチ=两家立直 先切り=先切 内切り/外切り=内切/外切 ターツ落とし=拆搭子 フォロー牌=补充牌 安牌/安パイ=安全牌 トイツ手=对子手 良形=好形 複合形=复合形 連続形=连续形 カンツ=杠子 レッスン/Lesson N=第N课 サンマ=三麻 3メンチャン/3面チャン/3面張=三面听（不是坎张） 5面張=五面听 受けが広い=进张宽 一色手=清/混一色 バレる=露馅、被看穿 アガリ目=和牌的希望 本手=像样的大牌 端っこ=边上的牌 手役=手役 浮いている牌=孤张 形式テンパイ=形式听牌 切り順=切牌顺序 メンツ手=面子手 縦/横=对子刻子方向/顺子方向 親かぶり/親カブリ=庄家被自摸多付点数 2番手=第二名 3番手=第三名 4番手=第四名 1役=1个役（役和番不同，1役不写成1番） ドラ1=宝牌1张 ドラ2/ドラドラ=宝牌2张 赤赤=两张赤宝牌 サンシャンテン/3シャンテン=三向听 4シャンテン=四向听 小林プロ=小林选手（人名后的プロ译作选手） アシスト=喂牌相助 アガリトップ=和牌即第一 ノーテン=未听牌 テンパイ料=听牌罚符 頭=雀头 出アガリ=荣和 ダブ1z/ダブ東=双1z/双东（连风牌，两番；不是双立直） チャンタ/チャンタ系=混全带幺九/混全带一系（绝不是断幺） ピンズ=饼子（与平和无关） 三色=三色 振り込む=放铳 晒す/さらす=副露亮出 ドラなし=没有宝牌 タンピン=断幺平和 メンピン=立直平和 ピンのみ=只有平和 マンズの下/ピンズの下=万子/饼子的小数牌（1〜3一带，不是下家） ソーズの上=索子的大数牌（7〜9一带，不是上家） 通る/通っている=能安全打出、不会放铳（“対面にも通る牌”=对对家也安全的牌，不是能和） 通す=安全打掉 当たる=会放铳 止める=扣住不打 引っ張る=留到后面才打 絡む=牵涉 本線=首要目标/主要方向（说听口时才是最可能的听口） 関連牌=关联牌 河が濃い=牌河强 決め打つ=认准一条路做 粘る=周旋 勝負手=决胜的大牌 手なり=顺着手牌自然地打 色=花色 端牌=边张（1、9附近的牌） 中張牌=中张 ヤオチュー牌=幺九牌 雀荘=麻将馆 フリー=自由桌 ご祝儀=祝仪 ション牌=生张 オタ風=客风 他家=别家 アン牌/アンパイ=安全牌（不是起手牌、不是暗杠） 捨牌1段目/2段目/3段目=第一排/第二排/第三排舍牌（每排6张，不是第几巡） トイメン=对家 トイメンの仕掛け=对家的副露 連帯=进前两名 ネック=瓶颈 ポンテンチーテン=碰吃听牌 2件リーチ=两家立直 横移動=别家之间放铳 着順ダウン=名次下降 リーのみ=只有立直 マンツモ条件=满贯自摸条件 シャンテン数が変わらない鳴き=不减少向听数的鸣牌 手が短くなる=手里的牌变少 大トップ目=大幅领先的第一名 2着目/3着目=第二名/第三名 牌姿A=牌形A 立体図=牌桌图 平面=只看手牌 立体=结合牌局 場況=场况 和了逃し=漏和 押し寄り/オリ寄り=偏向押/偏向弃和 片スジ=单边筋 中スジ=中筋 宣言牌=立直宣言牌 マンガン圏内/圏外=一个满贯能/不能追上的范围 ツモられる=被别家自摸 被る=重复 二鳴き=等第二张才碰（役牌二鳴きは禁止=不要等役牌第二张才碰） 急所=急所（最缺的那张牌） スルー=不鸣、放过 形テン狙い=瞄准形式听牌 ドラまたぎ=宝牌跨筋 ホンイツ気配=像在做混一色 脇=另外两家 手代わり=改良 落とす=拆掉打出 たたく=碰 遠い仕掛け=离和牌很远时的副露 王牌=王牌（牌山末尾14张） 
役名：タンヤオ=断幺 ピンフ=平和 イーペーコー=一杯口 リャンペーコー=二杯口 三色=三色 イッツー/一通=一气通贯 チャンタ=混全带幺九 ジュンチャン=纯全带幺九 チートイツ=七对子 トイトイ=对对和 サンアンコウ=三暗刻 スーアンコウ=四暗刻 ホンイツ=混一色 チンイツ=清一色 メンホン=门清混一色 メンチン=门清清一色 メンタンピン=立直断幺平和 ホンロウ=混老头 コクシ=国士无双 喰いタン=鸣牌断幺 後付け=后付"""
SHOTS = [("1|7zをシャンポンでアガリにくいと見て、ツモ[36p]で好形になる打5sとする。\n2|2sと5sの比較。受け入れは5s切りが20枚で最大だが、ドラを使えるカンチャンを残したい。",
          "1|7z做对碰不容易和牌，所以打5s，摸到[36p]就能变成好形。\n2|比较2s和5s。进张以切5s的20枚最多，但想留下能用上宝牌的坎张。"),
         ("1|ソーズの3面待ちを活かすにはヘッドが必要。4sをヘッドに固定して、素直にくっつきテンパイを狙う。先にピンズが埋まったらカン8s待ちでも即リーが実戦的。\n2|ピンズを[1p1p]と[3p5p]に分けると6ブロックになる。5pを切れば余剰牌なしで5ブロックにできる。\n3|ただ、ここで1mをツモ切るのは損です。みなさんも、こんな場面ではひと呼吸おいて考えてみてください。",
          "1|要用上索子的三面听，就需要雀头。把4s固定为雀头，老实地瞄准靠张听牌。如果饼子先摸齐，就算是听坎8s，立即立直也更实战。\n2|把饼子分成[1p1p]和[3p5p]，就有6块。切5p就能没有多余牌地变成5块。\n3|不过，在这里摸切1m是吃亏的。遇到这种场面，大家也先停一拍，好好想一想。"),
         ("1|今回は対面が[789p]というチーをしているのでタンヤオが否定されており、手役としてあり得るのがほぼ役牌のみです。\n2|手牌が良いときに過剰に振り込みを恐れてしまうのは「読みに振り回されている」状態。\n3|そう考えると自分の手は今回あまりにもバラバラなので、1mや5sなどを切ってピンズを絞りながら守備的に進めるのが良さそうです。\n4|7zが当たる可能性が極めて高い以上、テンパイを崩してでも止めるべきです。",
          "1|这次对家吃了[789p]，断幺已经排除，能做的手役几乎只剩役牌。\n2|手牌好的时候还过分害怕放铳，就是“被读牌牵着走”了。\n3|这样看来，自己这手牌实在太散，不如切1m、5s这类牌，扣住饼子，偏防守地打。\n4|7z放铳的可能性极高，哪怕拆掉听牌也该扣住。")]


def call(text, temp=0.1, seed=1):
    msgs = messages(text)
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


# (word in the translation, what the original must contain) and (word in the original, what the translation must contain)
EXTRA = [("亚两面", "亜"), ("双立直", "ダブル?リー|ダブリー"), ("原文|乱码|识别错误", "原文"), ("空切", "空切"), ("杠", "カン|槓"), ("荒牌", "荒"), ("四暗刻", "四暗刻|スーアン"), ("国士", "国士|コクシ"), ("里宝牌", "裏|ウラ"), ("连庄", "連荘|連チャン|親|続"), ("海底", "海底|ハイテイ"),
         ("起手", "配牌|手牌|第一|最初|1巡"), ("一发", "一発"), ("混一色", "ホンイツ|染め|混一|メンホン|ホンチン"), ("七对子", "七対子|チートイ|トイツ手|7トイツ"), ("断幺", "タンヤオ|タンピン|メンタン|[喰食ク]いタン|クイタン|断"), ("平和", "ピンフ|ピン|平和"),
         ("对对和", "トイトイ|対々|対対"), ("一杯口", "イーペ|一盃"), ("二杯口", "リャンペ|二盃"), ("起手牌", "配牌|第一打"), ("混老头", "ホンロ|混老"), ("庄家|亲家", "親|オヤ|連荘|起家"), ("末位", "ラス|4着|最下位|下位")]
KEEP = [("ピンフ|タンピン", "平和"), ("タンヤオ|タンピン", "断幺"), ("ホンイツ", "混一色"), ("トイトイ", "对对"), ("イーペーコー", "一杯口"), ("フリテン", "振听"), ("一通|イッツー", "一气通贯|一通"), ("カンチャン", "坎"), ("ペンチャン", "边"), ("シャンポン", "对碰"),
        ("アン牌", "安全牌"), ("トイメン", "对家"), ("連帯", "前两|前二|连对"), ("[1-3１-３]段目", "排"), ("ノーテン", "[没未不]听"), ("二鳴き", "第二张|第2张|二鸣"), ("横移動", "别家|他家|互相"), ("タンキ|単騎", "单骑"), ("ノベタン", "延单骑"), ("ヤミテン|ダマテン", "默听"), ("ベタオリ", "弃和"), ("現物", "现物"), ("ドラ", "宝牌"), ("(?<![ンペカ])チャンタ", "混全带"), ("七対子|チートイ", "七对")]


def faults(ja, zh):
    out = [f"多{w}" for w, need in EXTRA if re.search(w, zh) and not re.search(need, ja)] + [f"少{need}" for w, need in KEEP if re.search(w, ja) and not re.search(need, zh)]
    if tokens(ja) != tokens(zh):
        out.append("牌")
    dig = lambda t: {x for x in numbers(re.sub(r"[一二两三四五六七八九十]", "·", t))}
    if not dig(ja) <= set(numbers(zh)) or not {x for x in dig(zh) if x > 2} <= set(numbers(ja)) | {int(x) for x in re.findall(r"\d+", ja.translate(str.maketrans("０１２３４５６７８９", "0123456789")))}:
        out.append("数字")
    plain = lambda t: re.sub(r"(?<=\d)[,，](?=\d)", "", TILE.sub(" ", t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))))
    if not set(re.findall(r"\d{2,}", plain(ja))) <= set(re.findall(r"\d{2,}", plain(zh))):
        out.append("数")
    if "本線" in ja and "听口" in zh and not re.search("待ち|受け", ja) or "一片听" in zh:
        out.append("用语")
    if re.search("面坎", zh) or re.search("メンチャン|面チャン", ja) and "面" not in zh:
        out.append("面听")
    if re.search(r"吃(?:了|掉)?\[?[1-7]z", zh) or "吃" in zh and not re.search("チー(?![トム])|鳴|喰|食|仕掛|晒", ja) or "碰" in zh and not re.search("ポン|鳴|仕掛|シャンポン|シャボ|晒|副露", ja) or re.search("ポン(?!テン)", ja.replace("シャンポン", "")) and "碰" not in zh or re.search("チー(?![トム])", ja) and "吃" not in zh:
        out.append("吃碰")
    if re.search(r"[ぁ-ゖァ-ヺ]", zh):
        out.append("假名")
    if re.search(r"[A-Za-z]{4,}", re.sub(r"[A-Za-z]{4,}", lambda m: "" if m[0] in ja else m[0], TILE.sub("", zh))):
        out.append("英文")
    if re.search(r"カン\d[mps]", ja) and re.search(r"杠\d[mps]", zh) and "杠" not in ja:
        out.append("坎")
    if re.search(r"\d番", zh) and re.search(r"\d役", ja) and not re.search(r"\d(?:番|翻|ハン)", ja):
        out.append("役作番")
    if re.search("親[かカ][ぶブ]り", ja) and re.search("连庄", zh) and "連荘" not in ja:
        out.append("親かぶり")
    sh = lambda t, u: sorted({"サン": "3", "イ": "1", "リ": "2", "一": "1", "两": "2", "二": "2", "三": "3", "四": "4"}.get(c, c) for c in re.findall(u, t.translate(str.maketrans("１２３４", "1234"))))
    if set(sh(ja, r"([1-6一二三四]|イ(?=ー)|リ(?=ャン)|サン)(?:ー|ャン)?シャンテン")) != set(sh(zh, r"([1-6一两二三四])向听")):
        out.append("向听")
    if "宝牌宝牌" in zh or re.search("ハイテイ|ホウテイ", ja) and "荒牌" in zh:
        out.append("用语")
    ban = lambda t: sorted(set(re.findall(r"(\d+)(?:ハン|翻|番(?!手))", t.translate(str.maketrans("０１２３４５６７８９", "0123456789")))))
    if ban(ja) != ban(zh):
        out.append("番")
    seats = lambda t: {x for x in ("上家", "下家", "对家") if x in t.replace("対面", "对家").replace("対門", "对家").replace("对面", "对家").replace("对门", "对家")}
    if seats(ja) != seats(zh):
        out.append("座位")
    if "ブロック" in ja and "块" not in zh:
        out.append("块")
    if len(ja) > 30 and not 0.35 < len(zh) / len(ja) < 1.35:
        out.append("长度")
    return out


def messages(text):
    msgs = [dict(role="system", content=SYSTEM)]
    for a, b in SHOTS:
        msgs += [dict(role="user", content=a), dict(role="assistant", content=b)]
    return msgs + [dict(role="user", content=text)]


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
    done, lock = 0, threading.Lock()

    def work(c):
        nonlocal done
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
        with lock:
            for x in c:
                cache[x] = best.get(x, ("", ["没有译文"]))
            done += len(c)
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
            if log:
                print(f"mt {done}/{len(todo)}  {n / max(s, .01):.0f} tok/s", flush=True)

    with ThreadPoolExecutor(int(os.environ.get("MT_JOBS", 4))) as ex:  # mlx_lm.server answers several requests together
        list(ex.map(work, chunks))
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
