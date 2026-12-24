"""Turn reviewed study notes and hands into chaptered offline exercises."""
import json
from random import Random
from batch_books import ROOT, save, segs
from course import tiles
from third_pages import CHIN

BOOKS = {
    'chin': ('清一色何切', ['基本形','复合形','反复练习','应用','手役选择','听口比较','综合判断','鸣牌'], [n for _,n in CHIN]),
    'two': ('麻将二选一', ['基础判断','防守','门清与副露','七对子','押引与点况','特殊局面'], [3,10,19,8,18,7]),
    'naki': ('鸣牌读牌训练', ['读牌基础','进阶推断','打点与速度','复杂局面与综合题'], [21,20,19,20]),
}
# Notes for ties and cases where the most valuable line differs from the widest one.
NOTES = {
    1:'切四筒听口相同。切七筒保留一杯口，高目还能组成一气通贯。',
    2:'切五索也听同样的牌，切八索可以确保一杯口。',
    3:'切六筒也是三面听。切九筒保留平和与一杯口叠加的机会。',
    4:'切六万听口相同。切九万保留平和，高目还有一杯口。',
    10:'切八筒可确保平和与一杯口。听牌种数更多的打法未必有更多剩余枚数。',
    50:'切五万的听口相同。切八万保留了做两杯口的机会。',
    51:'切六索也有四面听。两种打法都可能一气通贯，切三索还留下了一杯口的机会。',
    52:'切四万和切一万的听口相同。切一万给断幺和一杯口留出了空间。',
    53:'切八索的听口相同，但切五索可以确保一杯口。',
    54:'切七万也有四面听。切四万在一杯口之外还保留平和的可能。',
    57:'切五筒的听口相同，切二筒有平和与一杯口同时成立的高目。',
    58:'切二筒也有六面听。两边都有一气通贯的机会，切五筒时能做一杯口的和牌张更多。',
    59:'切六万或九万也有四面听，切二万还保留平和与一气通贯的机会。',
    68:'切一万、四万也有相同枚数。切七万更有机会做一气通贯。',
    69:'切七索枚数相同。切三索有机会同时做断幺和一杯口。',
    73:'原书首选三筒，另算打七筒为 11 枚。实际打七筒还可和三筒，拆成 [111p] [234p] [567p] [888p] 和 [33p]。补上这两枚后两种切法均为 13 枚，本题都算对。',
    76:'切九万可听五种 15 枚。原书选三万，确保一杯口，和一万还有一气通贯，和一万、四万或七万还有平和机会。',
}

def lines(name):
    return (ROOT/'books'/name).read_text().splitlines()

def choose(p, prompt, correct, other, note, rng):
    assert prompt and correct and other and correct != other and note
    pick = rng.randrange(2)
    options = [other]
    options.insert(pick,correct)
    p.update(choices=options,pick=pick,prompt=[segs(prompt)])
    return [dict(p=segs(f'选「{correct}」。{note}'))]

def discard(p, row, calculated):
    h,d,k = row.split()
    suit = h[0]
    hand = tiles(h[1:]+suit)
    draw,answer = d+suit,k+suit
    assert len(hand)==13 and hand+[draw]==calculated['hand']
    opts = calculated['options']
    best = next(o for o in opts if o['discard']==answer)
    assert best['shanten']==0
    n = p['no']
    p.update(hand=hand,draw=draw,answer=answer,analysis=opts,
             prompt=[segs('切哪张？兼顾听口、剩余枚数和手役。')])
    if n==73:
        p['alt']=['7p']
    waits = best['tiles']
    counts = '、'.join(f"{x['tile']} × {x['count']}" for x in waits)
    note = f"打 {answer}，听 {len(waits)} 种，共 {best['total']} 枚。"
    if n in NOTES:
        note += NOTES[n]
    else:
        runner = next((o for o in opts if o['discard']!=answer and o['shanten']==0),None)
        if runner:
            assert runner['total'] < best['total'],n
            note += f"对照打 {runner['discard']}，听 {len(runner['tiles'])} 种 {runner['total']} 枚，少 {best['total']-runner['total']} 枚。"
        else:
            note += '其余切法都无法保持听牌。'
    overlap = {67:114,75:116}.get(n)
    if overlap:
        note += f'与《和牌率提升 5% 何切》第 {overlap} 题同牌，首选相同。'
    return [dict(p=segs(note)),dict(p=segs(counts))]

def build(key):
    title,chapters,sizes = BOOKS[key]
    rng = Random(key)
    if key=='chin':
        data = lines('chin.hands.txt')+lines('chin.calls.txt')
        calculated = json.loads((ROOT/'work/chin.analysis.json').read_text())
        assert len(calculated)==sum(sizes[:-1])
    else:
        data = lines(key+'.study.txt')
    assert len(data)==sum(sizes)
    problems,lessons=[],[]
    for i,row in enumerate(data,1):
        chapter = next(j for j in range(len(sizes)) if sum(sizes[:j+1])>=i)
        num = i-sum(sizes[:chapter])
        p = dict(no=i,lesson=i,round='',seat='',turn=0,hand=[],draw='',melds=[],dora=[],
                 answer='',action='discard',accepts=[],explanation=[],
                 scan=dict(book=key,page=1000+i,caption='原题牌桌' if key=='naki' else '原题'))
        if key=='chin':
            name = f'{chapters[chapter]} {num:02}'
            if i<=len(calculated):
                blocks = discard(p,row,calculated[i-1])
            else:
                src,*fields = row.split('|')
                h,d = src.split()
                p.update(hand=tiles(h),draw=d,tag='出')
                assert len(p['hand'])==13
                blocks = choose(p,*fields,rng)
        else:
            name,*fields = row.split('|')
            blocks = choose(p,*fields,rng)
        p['label'] = f'第 {i} 题 · {name}'
        problems.append(p)
        solution = dict(book=key,page=i,caption=f'第 {i} 题原书解答')
        lessons.append(dict(no=i,chapter=chapter,title=name,zh=[dict(q=i),*blocks,dict(scan=solution)]))
    save(dict(id=key,title=title,lang='ja',kind='course',chapters=chapters,lessons=lessons,problems=problems))
    print(key,len(problems))

if __name__=='__main__':
    for key in BOOKS:
        build(key)
