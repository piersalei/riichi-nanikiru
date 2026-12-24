"""Cached recognition of single-line crops with PP-OCRv6 (offline)."""
import hashlib
import json
from pathlib import Path

import numpy as np


class Reader:
    def __init__(self, cache: Path):
        self.path, self.cache, self.model = cache, json.loads(cache.read_text()) if cache.exists() else {}, None

    def read(self, crops):
        """[(text, score)] for PIL crops. Only crops not seen before reach the model."""
        keys = [hashlib.md5(c.tobytes() + str(c.size).encode()).hexdigest() for c in crops]
        todo = {k: c for k, c in zip(keys, crops) if k not in self.cache}
        if todo:
            if self.model is None:
                from paddleocr import TextRecognition
                self.model = TextRecognition(model_name="PP-OCRv6_medium_rec")
            ks = sorted(todo, key=lambda k: todo[k].width / todo[k].height)
            for i in range(0, len(ks), 128):
                part = ks[i:i + 128]
                for k, r in zip(part, self.model.predict([np.asarray(todo[k])[:, :, ::-1].copy() for k in part], batch_size=16)):
                    self.cache[k] = [r["rec_text"], round(float(r["rec_score"]), 3)]
                self.path.write_text(json.dumps(self.cache, ensure_ascii=False))
                print("ocr", min(i + 128, len(ks)), "/", len(ks), flush=True)
        return [tuple(self.cache[k]) for k in keys]
