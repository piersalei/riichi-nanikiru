"""Make the offline originals for the three match books from the local scans."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
def encode(pair):
    book,p=pair
    unused={'jissen':{34,35,36,77,78,145,146},'muteki':{172,173},'muhai':{146,147,165,172,173}}
    if p in unused[book]:return
    path=ROOT/'app/public/reader'/book/f'{p}.webp'
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with Image.open(ROOT/f'work/b1/{book}/{p:03}.jpg') as im:
            im.thumbnail((1230,1800),Image.Resampling.LANCZOS)
            im.save(path,quality=82,method=4)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(encode,[(k,p) for k,a,b in [('muteki',12,173),('muhai',14,173),('jissen',11,174)] for p in range(a,b+1)]))
