"""Compile the two reading courses. All source indices are 1-based PDF pages.
Run with --pages to also export the offline images from the local books.
"""
from io import BytesIO
from random import Random
import sys

from batch_books import ROOT, save, segs

# (chapter title, lesson starts, final page, first exercise page, exercise count)
BOOKS = {
    'majin': ('魔神的读牌', '魔神の読み', 1, [
        ('实战基础与点况', [11,15,19,24,33,38,42,47,52,56,65,69,73,77,81], 84, None, 0),
        ('读副露与读牌山', [91,95,103,107,112,116,121,131,136,141], 144, None, 0),
        ('实战复盘', [148,155,161,166,170,174,177,184,187,192,195,200,205,210,215], 220, None, 5),
    ]),
    'digital': ('数字化读牌', 'デジタルに読む', 2, [
        ('牌形组合与安全度', [10,14,18,22,26,32], 36, 37, 12),
        ('推测立直听口', [50,54,58,62,66,70,74], 78, 79, 16),
        ('读场况与牌山', [100,104,108,112,118,122], 126, 127, 8),
        ('读副露', [144,148,152,156,162,168], 172, 173, 8),
        ('实战中的读牌取舍', [194,198,202,206,212], 216, None, 0),
    ]),
}
# When extras interrupt the main text, stop the previous lesson here.
ENDS = {24:28,56:60,95:99,121:125,161:163,177:181,187:189,195:197,205:207}
BREAKS = [164,182,190,198,208]
# Separate the two exercises on each spread. Left/right layouts have different heights.
# Values are in thousandths of the height of the respective question and solution pages.
SPLIT = {
    37:(550,550),39:(410,516),41:(410,516),43:(444,480),45:(443,444),47:(480,588),
    79:(658,480),81:(481,410),83:(481,445),85:(479,445),87:(443,481),89:(481,480),
    91:(481,445),93:(481,552),
}


def export(doc, folder, pdf, number, slot=None, split=None):
    from PIL import Image
    [(xref, *_)] = doc[pdf-1].get_images()
    im = Image.open(BytesIO(doc.extract_image(xref)['image'])).convert('RGB')
    w, h = im.size
    if slot is not None:
        top, bottom = 80, 974
        if split:
            top, bottom = (top, split) if slot == 0 else (split, bottom)
        im = im.crop((0, h*top//1000, w, h*bottom//1000))
    # Remove outer whitespace without relying on OCR for the tile rows.
    x, y, right, bottom = im.convert('L').point(lambda v: 255 if v < 150 else 0).getbbox()
    im = im.crop((max(0,x-32), max(0,y-27), min(w,right+32), min(im.height,bottom+27)))
    im.thumbnail((1100,1920), Image.Resampling.LANCZOS)
    im.save(folder/f'{number}.webp',quality=82,method=4)


def records(key, suffix):
    for line in (ROOT/f'books/{key}.{suffix}.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            page, *row = line.split('|')
            yield int(page), row


def compile_book(key, pages):
    title, pattern, offset, chapters = BOOKS[key]
    folder = ROOT/'app/public/reader'/key
    if pages:
        import fitz
        doc = fitz.open(next((ROOT/'日麻战术书').glob(f'*{pattern}*.pdf')))
        folder.mkdir(exist_ok=True)
    lessons, problems = [], []
    rng = Random(key)
    study = dict(records(key,'study'))
    drills = iter(records(key,'drills'))
    for chapter, (_, starts, last, first, count) in enumerate(chapters):
        items = []
        for start, end in zip(starts, starts[1:]+[last+1]):
            items.append((start, ENDS.get(start,end-1) if key=='majin' else end-1, 0))
        for i in range(count):
            page = BREAKS[i] if key=='majin' else first+2*(i//2 if first in SPLIT else i)
            items.append((page, None, i+1))
        for page, end, drill in sorted(items):
            no = len(lessons)+1
            blocks = []
            problem = dict(no=no,lesson=no,round='',seat='',turn=0,hand=[],draw='',melds=[],
                           dora=[],answer='',action='discard',accepts=[],explanation=[])
            if drill:
                source, (topic, prompt, options, note) = next(drills)
                assert page == source, (page,source)
                prefix = '魔神的休息' if key=='majin' else '章末练习'
                name = f'{prefix} {drill} · {topic}'
                problem['scan'] = dict(book=key,page=1000+no,caption=f'原题 · 第 {page-offset} 页',expanded=True)
                if pages:
                    for side in range(2):
                        split = SPLIT[page][side] if page in SPLIT else None
                        export(doc,folder,page+side,1000*(side+1)+no,(drill-1)%2,split)
            else:
                name, guide, prompt, options, note = study.pop(page)
                blocks += [dict(p=segs(guide)),dict(scan=dict(book=key,page=page-offset,end=end-offset,caption='原书'))]
                if pages:
                    for pdf in range(page,end+1):
                        export(doc,folder,pdf,pdf-offset)
            choices = options.split('/')
            assert len(set(choices)) == len(choices) >= 2
            answer = choices[0]
            rng.shuffle(choices)
            problem.update(label=f'第 {no} 题 · {name}',prompt=[segs(prompt if drill else '读后自测 · '+prompt)],
                           choices=choices,pick=choices.index(answer))
            blocks += [dict(q=no),dict(p=segs(f'选「{answer}」。{note}'))]
            if drill:
                blocks.append(dict(scan=dict(book=key,page=2000+no,caption=f'原书解答 · 第 {page+1-offset} 页')))
            lessons.append(dict(no=no,title=name,chapter=chapter,zh=blocks))
            problems.append(problem)
    assert not study and next(drills,None) is None
    save(dict(id=key,title=title,lang='ja',kind='course',chapters=[c[0] for c in chapters],
              lessons=lessons,problems=problems))
    print(key,len(lessons),len(problems))


if __name__=='__main__':
    for key in BOOKS:
        compile_book(key,'--pages' in sys.argv)
