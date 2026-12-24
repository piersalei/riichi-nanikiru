"""Extract main text paragraphs for the two strategy books. Keep the page number for checking against the scan."""
import json,re,unicodedata
from mt import ROOT,translate

def paragraphs(bk):
    out={}
    pages=json.loads((ROOT/f'work/{bk}.items.json').read_text())
    skip=set([*range(46,50),117,118,119,*range(155,160)]) if bk=='muteki' else set([12,13,38,39,*range(65,73),93,94,95,146,147,*range(161,166),172,173,174,175])
    for p,items in pages:
        if p in skip:continue
        lines=[]
        prev=''
        for k,v in items:
            if k!='col': continue
            t=unicodedata.normalize('NFKC',v['t']).strip().replace('りーチ','リーチ').replace('リ一チ','リーチ').replace('ツモ切りり','ツモ切りリ').replace('東ー局','東一局').replace('アガり','アガリ')
            if not t or t in ('*','※','。'):continue
            if not lines or t.startswith('■') or prev.endswith(('。','？','!','」','?','。)')) or len(lines[-1])>230 or lines[-1].startswith('■') and len(prev)<18:
                lines.append(t)
            else:lines[-1]+=t
            prev=t
        if lines:out[p]=[x for x in lines if len(x)>3]
    return out

if __name__=='__main__':
    for bk in ['muteki','muhai']:
        ps=paragraphs(bk)
        lines=sum(ps.values(),[])
        print(bk,len(lines),sum(map(len,lines)),flush=True)
        r=translate(lines)
        data={k:[[j,*r[j]] for j in v] for k,v in ps.items()}
        (ROOT/f'work/{bk}.paragraphs.json').write_text(json.dumps(data,ensure_ascii=False,indent=1))
