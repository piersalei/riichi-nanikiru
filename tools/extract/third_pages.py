"""Export question and solution scans separately. All page numbers are 1-based PDF pages."""
from pathlib import Path
from io import BytesIO
import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {'chin':'メンチン', 'two':'２択', 'naki':'鳴き読み'}
CHIN = [(12,12), (26,12), (48,10), (76,15), (114,10), (142,10), (164,10), (186,8)]

def pairs(key, doc):
    if key == 'chin':
        for start, count in CHIN:
            for j in range(count):
                shared = start < 48 or start == 186
                yield start + 2 * (j//2 if shared else j), j%2 if shared else None
    else:
        for _, title, page in doc.get_toc():
            if (title.startswith('Q.') if key == 'two' else page >= 34 and '鳴き読みドリル' in title):
                yield page, None

def export(key):
    doc = fitz.open(next((ROOT/'日麻战术书').glob(f'*{SOURCES[key]}*.pdf')))
    folder = ROOT/'app/public/reader'/key
    folder.mkdir(exist_ok=True)
    pages = list(pairs(key,doc))
    assert len(pages) == {'chin':87,'two':65,'naki':80}[key]
    for i,(page,slot) in enumerate(pages,1):
        for answer in (0,1):
            same = key == 'two' and i == 1
            source = doc[page-1+(0 if same else answer)]
            [(xref,*_)] = source.get_images()
            im = Image.open(BytesIO(doc.extract_image(xref)['image'])).convert('RGB')
            w,h=im.size
            if key == 'naki':
                assert (w,h)==(1307,1920)
                im = im.crop((77,294,1140,1810) if not answer else (132,185,1275,1850))
            else:
                assert (w,h)==(945,1388)
                top,bottom=(130 if key=="chin" else 75),1316
                if key == 'chin' and i in (69,79) and answer:
                    bottom = 1360  # End-of-chapter notes extend below the normal text area.
                if slot is not None:
                    cut = 736 if page >= 186 else 715
                    top,bottom = (130,cut) if slot==0 else (cut,1316)
                if same:
                    top,bottom = (445,1316) if answer else (75,445)
                im = im.crop((36,top,917,bottom))
            # Keep the question/diagram and solution close to their controls on small screens.
            bounds = im.convert('L').point(lambda v: 255 if v < 144 else 0).getbbox()
            assert bounds
            im = im.crop((0, max(0,bounds[1]-22), im.width, min(im.height,bounds[3]+22)))
            im.save(folder/f'{i if answer else 1000+i}.webp',quality=82,method=5)
    print(key,len(pages))

if __name__=='__main__':
    for key in SOURCES:
        export(key)
