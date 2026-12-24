"""Build the first four books from the reviewed translation files and OCR drafts."""
from course import ROOT,build,segs
import json,re
from collections import Counter
def load(path):
    return json.loads((ROOT/path).read_text())
def save(d):
    (ROOT/'books'/f"{d['id']}.json").write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
STATES={'アガリトップ':'和牌即第一','満貫条件':'需满贯','八ネ満ツモ条件':'需自摸跳满','倍満ツモ条件':'需自摸倍满','満貫ツモ条件':'需自摸满贯','上家の親が1pをポン':'上家是庄家，碰了1p','ダントツトップ目・オーラス':'南4局，大幅领先','上家がハイテイ、残り山4枚':'牌山剩4枚，上家摸海底','配牌':'起手牌','親が5zと6zをポンしている':'庄家碰了5z和6z','3zは安全牌':'3z是安全牌','8sが2枚見え':'8s已见2枚','1mが1枚切れ':'1m已打出1枚','1mは2枚切れ':'1m已打出2枚','トップの西家と3000点差':'落后第一名西家3000点','親（上家）が暗カン・リーチ、残り山4枚':'上家是庄家，暗杠后立直，牌山剩4枚'}
def state(t):
    if t.endswith('を切っている'):return '已切过'+t[:2]
    assert not re.search('[ぁ-ヺ]',STATES.get(t,t)),t
    return STATES.get(t,t)
def compile_books():
    b=load('work/365.raw.json')
    zh={int(i):segs(z) for i,z in re.findall('^#([0-9]+) (.+)$',(ROOT/'books/365.zh.txt').read_text(),re.M)}
    assert len(zh)==len(b['problems'])==365
    for p in b['problems']:
        assert not p.pop('flags') or p['no']==351 # the question shows a red five, the answer page an ordinary five
        if p['no']==85: # answer page 50, two contiguous tile images missing in OCR
            p['explanation'][1:2]=[{'text':'を自分で１枚使っているため打'},{'hand':['5s','8s']},{'text':'が最も手広く、6種20枚なのだが、一通のイーシャンテンに受けられる打'}]
        p.update(zh=zh[p['no']],dora=[],state=state(p['state']))
    save(b)
    for k,title in [('hajime','麻将第一本书'),('yaku','麻将手役大全'),('gundo','多井与郡道的何切')]:
        if k=='yaku':
            ja,zh=[(ROOT/f'books/yaku.{lang}.txt').read_text().splitlines() for lang in ('ja','zh')]
            assert len(ja)==len(zh)
            for j,z in zip(ja,zh):
                m=re.search(r'出現率\s*([\d.]+)%、(\d+)/38位',j)
                if m:assert f'出现率 {m[1]}%，在 38 种役中排第 {m[2]}。' in z
        build(k)
        b=load(f'books/{k}.json')
        b['title']=title
        for p in b['problems']:
            if 'state' in p:p['state']=state(p['state'])
            if k=='hajime' and p['melds']==[[]]:
                p['melds']=[{105:['4s','3s','0s'],107:['4s','3s','0s'],116:['5p','6p','7p'],124:['9s']*3,126:['7z']*3}[p['no']]]
            if p.get('choices'):p.setdefault('pick',0)
            if k=='yaku':p['label']=f"第 {p['no']} 题"+(' · '+p['label'] if p.get('label') else '')
            p.setdefault('label',f"第 {p['no']} 题")
        for l in b['lessons']:
            for a in l['zh']:
                if 'show' in a:
                    h=a['show']
                    if h.get('info'):h['info']=state(h['info'])
                    if h.get('label'):h['label']=h['label'].replace('東','东')
        save(b)
if __name__=='__main__':compile_books()
