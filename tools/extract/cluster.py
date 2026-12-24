"""One-off: group tiles by look so each group can be named once."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tiles import *
from PIL import ImageDraw
root = Path(sys.argv[1]); thr = float(sys.argv[2])
F = []; n_boxes = {}
files = sorted((root / "img300").glob("*.jpg"))[11:] + sorted((root / "img301").glob("*.png"))[2:]
for p in files:
    im = Image.open(p).convert("RGB")
    for b in find_boxes(im, 28):
        n_boxes[b[4]] = n_boxes.get(b[4], 0) + 1
        if b[4] >= 7 or b[3] > 40:
            for t in split(b): F.append(feature(im, t))
print("boxes by tile count", dict(sorted(n_boxes.items())), "tiles", len(F))
T = np.zeros((0, FW * FH * 3), np.float32); cnt = []
for f in F:
    if len(T):
        d = distances(f, T); j = int(d.argmin())
        if d[j] < thr: cnt[j] += 1; continue
    T = np.vstack([T, centre(f)]); cnt.append(1)
o = [i for i in np.argsort(cnt)[::-1]]
print("groups", len(o), [cnt[i] for i in o])
np.savez(root / "groups.npz", T=T[o], cnt=np.array(cnt)[o])
cols = 20; k = min(len(o), 200); sh = Image.new("RGB", (cols * 62, (k + cols - 1) // cols * 92), "white"); dr = ImageDraw.Draw(sh)
for q, i in enumerate(o[:k]):
    t = Image.fromarray((T[i].reshape(FH, FW, 3) * 255).clip(0, 255).astype("uint8")).resize((56, 76))
    sh.paste(t, (q % cols * 62 + 3, q // cols * 92 + 13)); dr.text((q % cols * 62 + 4, q // cols * 92), str(q), fill="blue")
sh.save("/tmp/mj-groups.png")
