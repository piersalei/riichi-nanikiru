"""Names for the groups printed by cluster.py, saved as the matching templates."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tiles import *
NAMES = """back 6p 3p 7p 7m 2p 2s 8m 2m 6m 4p 4p 3s 6m 5m 5p 3m 7s 3m 4m
9m 4m 4s 1m 5s 3s 7s 6s 4s 5p 7z 8p 9p 5m 6s 8p 5s 1s 8s 3s
0m 0p 1p 3m 4s 1p 1s 4m 6s 7s 6s 4p 8s 9s 9s 9p 8s 5s 3z 4z
0s 8p 8s 7s 6s 2z 4s 0s 5p 1p 1z 2s 9p 8p 8s 5p 6s 8s 2z 7s
1s 9s 9s 8s 7s 5s 9s 9s 6s 9s 0s 6z 8s 6s 5s 6s 6z ? 9s 1z
9p 4s 6s ? ? 9s 3s 9s ? ? ? ? 7s 5s ? 5s""".split()
z = np.load(Path(sys.argv[1]) / "groups.npz"); T = z["T"]
assert len(NAMES) == len(T), (len(NAMES), len(T))
T = np.vstack([T, np.ones((1, T.shape[1]), np.float32)])
np.savez_compressed(TEMPLATES, T=T, names=np.array(NAMES + ["5z"]))
print("kinds", len(set(NAMES + ["5z"]) - {"?", "back"}))
