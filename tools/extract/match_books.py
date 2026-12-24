"""Offline study cards and original page ranges. Page indices refer to the local scans."""
import random
from course import tiles
from batch_books import ROOT,load,save,segs

def rows(b,which):
    return [line.split('|') for line in (ROOT/f'books/{b}.{which}.txt').read_text().splitlines() if line.strip()]

def compile_match(bk,title,last):
    rng=random.Random(bk)
    lessons=[]; problems=[]
    match=bk=='jissen'
    hands={int(i):rest for i,*rest in (line.split() for line in (ROOT/'books/jissen.hands.txt').read_text().splitlines())} if match else {}
    situations=(ROOT/'books/jissen.situations.txt').read_text().splitlines() if match else []
    main=rows(bk,'study')
    extra=rows(bk,'extra')
    path=ROOT/f'work/{bk}.paragraphs.json'
    mt=load(path) if not match else {}
    # Magazine columns use a different grid. Show the scan alone where OCR interleaves columns.
    if bk=='muhai':
        for p in [64,73,80,81,102,103,109,110,111,122,123,139,154,155,174,175]:
            mt.pop(str(p),None)
    fixes=ROOT/f'books/revisions/{bk}.json'
    edits=load(fixes) if fixes.exists() else {}
    def scan(first,last,caption):
        s=dict(book=bk,page=first,end=last,caption=caption)
        translated={}
        for i in range(first,last+1):
            paras=[edits.get(f'{i}.{j}',z).replace('宝牌宝牌','两张宝牌') for j,(_,z,_) in enumerate(mt.get(str(i),[]))]
            if paras: translated[i]=[segs(z) for z in paras if z]
        if translated:s['translation']=translated
        return s
    def card(page,label,prompt,choices,answer,note,img=None):
        no=len(problems)+1
        if answer is None:
            answer=rng.randrange(2)
            if answer:choices.reverse()
        q=dict(no=no,label=label,lesson=num,round='',seat='',turn=0,dora=[],hand=[],draw='',melds=[],answer='',action='discard',accepts=[],explanation=[],prompt=[segs(prompt)],choices=choices,pick=answer)
        if img:q['scan']=scan(page,page,'原题')
        if page in hands:
            hand,draw,*melds=hands[page]
            q.update(hand=tiles(hand),draw='' if draw=='-' else draw,melds=[tiles(m) for m in melds])
            round_,seat,turn,dora,own,top,honba=situations[num-1].split()
            score=f'{own} 点'+(' · 暂列第一' if top==own else f' · 第一名 {top} 点' if top!='-' else '')
            q.update(round=round_+'局'+(f' {honba}本场' if honba!='0' else ''),seat=seat,turn=int(turn),doraTile=dora,state=score)
            if page in (73,137,171):q['scan']['expanded']=True
            if page in (19,51,55,151):q['tag']='出'
        problems.append(q)
        blocks.extend([{'q':no},{'p':segs(note)}])
    for num,(p,name,ask,yes,no,reason) in enumerate(main,1):
        start=int(p)
        end=int(main[num][0])-1 if num<len(main) else last
        blocks=[]
        label=('实战' if match else '手筋')+f' {num}'
        card(start,label,ask,[yes,no],None,reason,match)
        # The answer pages must never include a later question or its solution.
        ex=[r for r in extra if start<int(r[0])<=end]
        until=int(ex[0][0])-1 if ex else end
        if match:
            until={29:33,73:76,141:144}.get(start,until)
        if bk=='muhai' and start==140:until=145
        blocks.append({'scan':scan(start+int(match),until,'实战解析' if match else '课文对照')})
        for j,(v,prompt,a,b,note) in enumerate(ex):
            page=int(v)
            opts=list(a) if match else [a,b]
            card(page,f'{label} · 练习 {j+1}',prompt,opts,opts.index(b) if match else None,note,True)
            if j+1==len(ex) or ex[j+1][0]!=v:
                blocks.append({'scan':scan(page+1,page+1,'练习解答')})
        if ex and not match and int(ex[-1][0])+1<end and start in (58,88):
            blocks.append({'scan':scan(int(ex[-1][0])+2,end,'专栏')})
        lessons.append(dict(no=num,title=name,chapter=0,zh=blocks))
    book=dict(id=bk,title=title,lang='ja',kind='course',chapters=['实战问题' if match else '战术问答'],lessons=lessons,problems=problems)
    print(bk,len(main),len(extra),len(problems),len(mt))
    save(book)
if __name__=='__main__':
    compile_match('jissen','实战对局问题集',174)
    compile_match('muteki','无敌的麻将',171)
    compile_match('muhai','麻将无败的手筋',171)
