"""Which calls go from one bank to another, and how fast the game runs: crossings.py ROM FRAMES "script to get there" ["script to time"]"""
import sys, json, collections
from player import Player
rom, frames, script = sys.argv[1], int(sys.argv[2]), sys.argv[3]
N = json.load(open(rom + ".json"))["names"]; go = Player(rom); pb, m, play = go.pb, go.m, go.play
play(script)
if len(sys.argv) > 4:
    for part in sys.argv[4].split():
        before = m[0xCAF8]; play(part); print(part, (m[0xCAF8] - before) & 255, "updates", end="; ")
    print()
where = {}
for k, v in N.items():
    if k.startswith("A_L"): where.setdefault((N["B_" + k[2:]] if v >= 0x4000 else 0, v), k[2:])
pairs, last, seen = collections.Counter(), [None], collections.Counter()
def block(k): last[0] = k; seen[k] += 1
for (b, v), k in where.items(): pb.hook_register(b, v, block, k)
def far(_):
    r = pb.register_file; to = where.get((r.D if r.HL >= 0x4000 else 0, r.HL), hex(r.HL))
    pairs[f"{last[0]} -> {to}", m[0xFF86], r.D] += 1
pb.hook_register(0, N["farjump"], far, None)
before = m[0xCAF8]; pb.tick(frames, False); n = max(1, (m[0xCAF8] - before) & 255)
for (k, a, b), v in pairs.most_common(34): print(f"  {k:24} bank {a:2} to {b:2} {v / n:6.1f}")
