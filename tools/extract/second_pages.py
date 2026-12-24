"""Render only the relevant question and solution from each local book. Page numbers include the PDF cover."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import io
import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BOOKS = {'agari':'アガリ率', 'tesuji':'基本手筋', 'hitome':'ひと目'}

def jobs(book):
    rows = (ROOT / f'books/{book}.hands.txt').read_text().splitlines()
    for row in rows:
        i, page = map(int, row.split()[:2])
        if book == 'agari':
            y = 158 + (i-1)%2 * 806
            yield i, page+1, (117,y,1190,1800 if i==117 else y+802)
        elif book == 'tesuji':
            slot = (i-1)%3
            y = [485,898,1312][slot]
            yield 1000+i, page, (170,y+9,1132,y+406)
            yield page+1+slot, page+1+slot, (80,205,1227,1820)
        else:
            # Use the printed page numbers in the in-app pager.
            yield page-2, page, (128,704,1239,1764) if i>=45 else (145,739,1162,1760)
            for p in range(page+1,page+(2 if i>=45 else 4)):
                yield p-2,p,(89,118,1220,1762)

def make(book):
    pdf, = (ROOT/'日麻战术书').glob(f'*{BOOKS[book]}*.pdf')
    out = ROOT/'app/public/reader'/book
    out.mkdir(exist_ok=True,parents=True)
    def encode(job):
        number, data, box = job
        with Image.open(io.BytesIO(data)) as im:
            assert im.size in [(1306,1920),(1307,1920)]
            im.crop(box).save(out/f'{number}.webp', quality=81, method=4)
    with fitz.open(pdf) as doc, ThreadPoolExecutor(4) as pool:
        def source():
            for number,p,box in jobs(book):
                image, = doc[p-1].get_images()
                yield number,doc.extract_image(image[0])['image'],box
        print(book,len(list(pool.map(encode,source()))),flush=True)

if __name__ == '__main__':
    for k in BOOKS: make(k)
