"""Build the second batch of courses from reviewed hands and Chinese teaching notes."""
from collections import Counter
from batch_books import ROOT, save, segs
from course import tiles

# Each action is a complete decision. Ordinary discard analysis cannot evaluate a called tile.
CALLS = {
    49: ('吃五六七万，打北','吃三四五万，打北'),
    50: ('吃五六七万，打北','吃三四五万，打北'),
    51: ('吃五六七万，打北','吃三四五万，打北'),
    52: ('吃七八九索，打北','吃五六七索，打北'),
    53: ('吃一二三索，打北','吃二三四索，打北'),
    54: ('吃三四五索，打北','吃一二三索，打北'),
    55: ('吃一二三索，打北','保持原听口，不吃'),
    56: ('吃三四五索，打北','不吃，等摸四索'),
    57: ('吃六七八索，打三索','保持原听口，不吃'),
    59: ('吃五六七索，打北','吃三四五索，打北'),
    64: ('吃三四赤五万，打二万','不吃，保持门清'),
    65: ('吃三四五万，打北','不吃，保留北暗刻'),
    67: ('吃二三四万，打北','碰四万，打北'),
    68: ('吃一二三万，打北','碰一万，打北'),
}
HI_CALLS = {
    29: ('用一二索吃，打北','用四五索吃，打北','用二四索吃，打北'),
    34: ('吃','不吃'), 35: ('碰','不碰'), 40: ('碰','不碰'),
    43: ('吃','不吃'), 44: ('吃','不吃'), 50: ('吃','不吃'), 51: ('吃','不吃'),
}
# Original page headers. Ranges are inclusive of the first number.
STATES = [
 (1,'东1','东',0,25000),(5,'东1','东',11,25000),(7,'东1','南',11,25000),
 (24,'南3','南',11,45000),(26,'南3','南',11,15000),(27,'南3','北',11,20000),
 (29,'南4','南',11,None),(30,'东1','南',1,25000),
 (34,'东1','南',6,25000),(35,'东1','南',1,25000),(38,'南2','北',2,40000),(39,'南2','北',7,30000),
 (40,'南2','北',10,30000),(41,'南2','北',12,30000),(42,'南2','北',9,30000),
 (43,'东3','西',7,20000),(44,'东3','东',9,20000),
 (45,'','南',0,25000),(47,'','北',0,25000),(48,'','东',0,25000),
 (49,'','南',0,25000),(50,'','东',0,10000),
]
def rows(book,kind):
    return (ROOT/f'books/{book}.{kind}.txt').read_text().splitlines()

def make(book):
    basic = book=='tesuji'
    topics = rows(book,'study')
    starts = [1,16,24,31] if basic else [1,30,39,45]
    chapters = ['门清牌效率','鸣牌手筋','宝牌取舍','手役选择'] if basic else ['牌效率','序盘','中盘','终盘']
    lessons,problems=[],[]
    for row in rows(book,'hands'):
        no,src,hand,draw,key,dora,*melds=row.split()
        i,page=int(no),int(src)
        assert i==len(problems)+1
        j,slot=divmod(i-1,3 if basic else 1)
        title,*parts=topics[j].split('|')
        if not slot:
            blocks=[]
            lessons.append(dict(no=j+1,title=title,chapter=sum(j+1>=s for s in starts)-1,zh=blocks))
        p=dict(no=i,label=f'手筋 {j+1} · 第 {i} 题' if basic else f'第 {i} 题 · {title}',
               lesson=j+1,round='',seat='',turn=0,hand=tiles(hand),melds=[tiles(m) for m in melds],
               answer=key,draw='' if draw=='-' else draw,dora=[],doraTile=dora,action='discard',accepts=[],explanation=[])
        choices=(CALLS if basic else HI_CALLS).get(i)
        if basic:
            p.update(round='东1局',seat='西',state='配牌或第一摸 · 忽略牌河')
            if i>=46:p.pop('state')
            if i==65:p['turn']=5
            if i==104:
                p.update(round='南场',seat='',action='kan',state='已没有庄位，点数落后。这手已经自摸，若要继续争取高打点，选择哪张牌做什么？')
            if i==86:p['action']='riichi'
            if choices:p['prompt']=[segs('上家打出这张牌，怎么处理？')]
            note=parts[slot]
            first=last=page+slot+1
            p['scan']=dict(book=book,page=1000+i,caption=f'原题 {i}')
        else:
            page-=2  # Printed page number, excluding two cover pages.
            _,rnd,seat,turn,score=next(s for s in reversed(STATES) if i>=s[0])
            p.update(round=rnd+'局' if rnd else '',seat=seat,turn=turn,prompt=[segs(parts[0])])
            if score:p['state']=('配牌 · ' if i<=4 else '')+f'{score:,} 点'
            note=parts[1]
            first,last=page+1,page+(1 if i>=45 else 3)
            p['scan']=dict(book=book,page=page,caption='牌河与点数' if i>=45 else '原题',expanded=i>=45)
        if choices:
            pick=(i*13+i//3)%len(choices)
            options=list(choices)
            options.insert(pick,options.pop(0))
            p.update(choices=options,pick=pick,answer='')
            if p['draw']:p['tag']='出'
        else:
            assert key in p['hand']+[p['draw']],row
        all_tiles=p['hand']+tiles(draw)+sum(p['melds'],[])
        assert len(all_tiles)==(13 if not basic and i>=50 else 14),row
        assert max(Counter(t.replace('0','5') for t in all_tiles).values())<=4,row
        problems.append(p)
        blocks.extend([{'q':i},{'p':segs(note)},{'scan':dict(book=book,page=first,end=last,caption=f'第 {i} 题解答')}])
    assert len(lessons)==len(topics)==(50 if basic else 51)
    save(dict(id=book,title='麻将基本手筋合集' if basic else '二阶堂·一目何切',
              kind='course',lang='ja',chapters=chapters,lessons=lessons,problems=problems))
    print(book,len(lessons),len(problems))

if __name__=='__main__':
    for key in ('tesuji','hitome'):make(key)
