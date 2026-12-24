"""An estimate of the cycles each block of the program takes in each update: costs.py NES-ROM COUNTS SCENE [BLOCKS TO SHOW]
COUNTS is what count_calls.py wrote. Branches count as half taken; calls to the runtime count with their usual length."""
import sys, os, json, re, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from options import Options
from compiler import *
from collections import defaultdict
o = Options(open(sys.argv[1], "rb").read()); code, B = o.program(); _, drops, tied = stack(B); into, ret, ends = liveness(B, drops)
em = Emitter(code, B, into, ret, ends, o); em.drops, em.by_bank, em.wanted, em.dispatch = drops, defaultdict(set), set(), []
RUN = {"rdinya": 25, "rdiny": 30, "maph": 12, "rdprg": 40, "swapprg": 35, "swapbank": 25, "wapu": 40, "w2007": 60, "w2006": 25, "dispatch": 45, "jumpind": 60, "flagsout": 25, "flagsin": 20, "swapchr": 30, "readpads": 120}


def cycles(l):
    op, _, a = l.partition(" "); two = a.split(",")
    if op in ("jp", "jr"): return 1 if a == "hl" else 3.5 if len(two) > 1 else 3.5
    if op == "call": return 6 + RUN.get(a.split(",")[-1], 0)
    if op == "ret": return 4 if not a else 3
    if op == "push": return 4
    if op == "pop": return 3
    if op == "ldh": return 3 if "(c)" not in a else 2
    if op == "ld":
        if re.search(r"\((\$|\w{3,})", a): return 4
        if a[:2] in ("hl", "bc", "de") and two[0] in ("hl", "bc", "de"): return 3
        if "(" in a: return 2 if "$" not in a else 3
        return 2 if "$" in a or two[1].isdigit() else 1
    if op == "add" and a[:2] == "hl": return 2
    if op in ("sla", "srl", "rl", "rr", "swap", "sra", "bit", "res", "set"): return 2 if "(hl)" not in a else 4
    if op in ("inc", "dec"): return 3 if "(hl)" in a else 2 if a in ("hl", "de", "bc") else 1
    return 2 if "(hl)" in a or "$" in a or a.isdigit() or two[-1].isdigit() else 1


if __name__ == "__main__":
    count = {}
    for p in range(9):  # parts
        f = f"{sys.argv[2]}.{p}.blocks"
        if os.path.exists(f): count.update(json.load(open(f)))
    rows = []
    for b, a, n in count[sys.argv[3]]:
        k = (b, a)
        if k in B: t = em.block(k, None); rows.append((n * sum(cycles(l) for l in t[1:]), n, k, t))
    rows.sort(reverse=True, key=lambda r: r[0]); print("translated code:", round(sum(r[0] for r in rows)), "cycles"); show = int(sys.argv[4]) if len(sys.argv) > 4 else 40; part = 0
    for c, n, k, t in rows[:show]: part += c; print(f"{label(k)} {c:6.0f} = {n:5.1f} x {c / n:4.0f}   {' '.join(i[0] + ('' if i[1] in ('imp', 'acc') else ':' + i[1]) for _, i in B[k].ins)[:150]}")
