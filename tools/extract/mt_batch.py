"""Translate work/mt_todo.json into the cache of mt.py, many requests at a time: MT_CACHE=mt_pages.json python mt_batch.py. Needs mlx-lm only.
The long instructions are the same for every request, so they are read once and their state is copied."""
import copy
import json
import re
import time

from mlx_lm import batch_generate, load
from mlx_lm.models.cache import make_prompt_cache
from mlx_lm.sample_utils import make_sampler

from mt import CACHE, ROOT, faults, messages

import mlx.core as mx

model, tok = load(str(ROOT / "work/models/qwen36-35b-a3b"))
encode = lambda text: tok.apply_chat_template(messages(text), add_generation_prompt=True, enable_thinking=False)
a, b = encode("1|あ"), encode("2|い")
n = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y) - 1
prefix = make_prompt_cache(model)
for i in range(0, n, 1024):
    model(mx.array(a[i:min(n, i + 1024)])[None], cache=prefix)
    mx.eval([c.state for c in prefix])


def run(groups, temp):
    """[[line]] -> [{line: translation}]"""
    texts = ["\n".join(f"{i}|{x}" for i, x in enumerate(g, 1)) for g in groups]
    prompts = [encode(t) for t in texts]
    assert all(p[:n] == a[:n] for p in prompts)
    r = batch_generate(model, tok, [p[n:] for p in prompts], prompt_caches=[copy.deepcopy(prefix) for _ in prompts],
                       max_tokens=[max(200, len(t) * 2) for t in texts], sampler=make_sampler(temp), completion_batch_size=16, prefill_batch_size=8)
    out = []
    for g, t in zip(groups, r.texts):
        t = re.sub(r"(?s)<think>.*?</think>", "", t)
        got = {int(m[1]): m[2].strip() for m in re.finditer(r"^(\d+)\s*[|｜](.*)$", t, re.M)}
        out.append({x: got[i] for i, x in enumerate(g, 1) if got.get(i)})
    return out


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [l for l in json.loads((ROOT / "work/mt_todo.json").read_text()) if l not in cache or not cache[l][0] or faults(l, cache[l][0])]
    chunks, cur = [], []
    for l in todo:
        if cur and (sum(map(len, cur)) + len(l) > 700 or len(cur) >= 10):
            chunks.append(cur)
            cur = []
        cur.append(l)
    chunks += [cur] if cur else []
    print("lines", len(todo), "chunks", len(chunks), "instructions", n, "tokens", flush=True)
    t0, done, size = time.time(), 0, 48
    for i in range(0, len(chunks), size):
        part = chunks[i:i + size]
        best = {x: (cache[x][0], faults(x, cache[x][0])) for c in part for x in c if x in cache and cache[x][0]}  # an earlier try with faults
        for attempt in range(4):
            left = [x for c in part for x in c if x not in best or best[x][1]]
            if not left:
                break
            for got in run(part if attempt == 0 else [[x] for x in left], 0.1 + 0.2 * attempt):
                for x, zh in got.items():
                    f = faults(x, zh)
                    if x not in best or len(f) < len(best[x][1]):
                        best[x] = (zh, f)
        for c in part:
            for x in c:
                cache[x] = best.get(x, ("", ["没有译文"]))
                done += 1
        CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
        bad = sum(bool(cache[x][1]) for c in part for x in c)
        print(f"{done}/{len(todo)}  {(time.time() - t0) / 60:.1f} min  flagged {bad}", flush=True)


main()
