"""Read text crops with PaddleOCR-VL on the GPU: python vlm_read.py <folder of png> <result.json>. Needs mlx-vlm and the model in ~/.paddlex. Vertical columns are fine."""
import json
import re
import sys
from pathlib import Path

from mlx_vlm import generate, load
from mlx_vlm.prompt_utils import apply_chat_template

folder, out = Path(sys.argv[1]), Path(sys.argv[2])
done = json.loads(out.read_text()) if out.exists() else {}
model, processor = load(str(Path.home() / ".paddlex/official_models/PaddleOCR-VL-1.8"))
prompt = apply_chat_template(processor, model.config, "OCR:", num_images=1)
todo = [f for f in sorted(folder.glob("*.png")) if f.name not in done]
for i, f in enumerate(todo, 1):
    r = generate(model, processor, prompt, image=str(f), max_tokens=160, temperature=0.0, verbose=False)
    t = getattr(r, "text", r)
    done[f.name] = re.sub(r"<[^>]*>", "", re.sub(r"<rt>.*?</rt>", "", t)).replace("\n", "").strip()
    if i % 200 == 0 or i == len(todo):
        out.write_text(json.dumps(done, ensure_ascii=False, indent=0))
        print(i, "/", len(todo), flush=True)
