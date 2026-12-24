"""One problem of book 365 as a single line for translation."""
from prose import compact


def line(p):
    return "".join(q.get("text") or q.get("tile") or f"[{compact(q['hand'])}]" for q in p["explanation"]).replace("\n", "")
