"""Show how blocks are translated: show.py NES-ROM BANK FIRST LAST"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from collections import defaultdict
from discover import find
from compiler import blocks, liveness, stack, Emitter
code = find(open(sys.argv[1], "rb").read()[16:0x20010]); B = blocks(code); drops = stack(B)[1]; into, ret, ends = liveness(B, drops)
e = Emitter(code, B, into, ret, ends); e.drops = drops; e.by_bank = defaultdict(set); e.wanted = set(); e.dispatch = []
for k in sorted(k for k in B if k[0] == int(sys.argv[2]) and int(sys.argv[3], 16) <= k[1] <= int(sys.argv[4], 16)):
    print(f"{k[1]:04X}", " ".join(f"{i[0]}{'' if i[2] is None else f' {i[2]:X}'}{dict(abx=',x', aby=',y', zpx=',x', iny='),y', imm='#').get(i[1], '')};" for a, i in B[k].ins))
    print("       ", "; ".join(e.block(k, None)[1:]))
