"""Where the time of a frame goes, in processor cycles: profile.py ROM FRAMES "script to get there" """
import sys, json, collections
from player import Player
rom, frames, script = sys.argv[1], int(sys.argv[2]), sys.argv[3]
N = json.load(open(rom + ".json"))["names"]; go = Player(rom); pb, m = go.pb, go.m; go.play(script)
time, count, last = collections.Counter(), collections.Counter(), [None, 0]
def cb(k):
    t = m[0xFF44] * 228                                     # by screen line: coarse, but fair over many frames
    if last[0]: time[last[0]] += (t - last[1]) % (154 * 228)
    count[k] += 1; last[:] = [k, t]
places = {}
for k, v in N.items():
    if k.startswith("A_L"): places.setdefault((N["B_" + k[2:]] if v >= 0x4000 else 0, v), k[2:])
    elif k[0].islower() and v < 0x4000 and k not in ("hud_table", "colours", "digits", "framing"): places.setdefault((0, v), k)
for (b, v), k in places.items():
    if (b, v) != (0, getattr(go, "used", None)): pb.hook_register(b, v, cb, k)
before = m[0xCAF8]; pb.tick(frames, False); ran = (m[0xCAF8] - before) & 255
print(f"{ran} game frames in {frames}; cycles per game frame:")
whole = sum(time.values()); group = collections.Counter()
for k, v in time.items(): group["translated" if k[0] == "L" else "runtime"] += v
print({k: v // max(ran, 1) for k, v in group.items()})
parts = collections.Counter()
for k, v in time.items():
    if k[0] == "L": parts[f"NES bank {k[1]}, {k[3]}000" if k[1] == "7" else f"NES bank {k[1]}"] += v
    else: parts["runtime: " + ("sprites" if k[:2] == "sp" else "copying the map" if k[:2] in ("cc", "co", "cr", "ro") else "status bar" if k[:2] in ("hc", "hu") else "pointers" if k[:3] in ("rdi", "rda", "rdr", "rdp", "map") else "bank changes" if k[:3] in ("far", "cal", "ji_", "jum", "dis", "prg", "pz1") else "interrupt" if k[:2] in ("vb", "st", "vp", "ps", "pu", "po", "pp", "bl") else "video writes" if k[:2] in ("w2", "wt", "at", "ar") else "other")] += v
print({k: v // max(ran, 1) for k, v in parts.most_common()})
for k, v in time.most_common(34): print(f"  {k:12} {v // max(ran, 1):6} cycles, {count[k] / max(ran, 1):6.1f} times")
if len(sys.argv) > 4:                                          # the busiest routines of NES bank 7, for hot.py
    print("HOT =", sorted({int(k[3:], 16) for k, v in count.items() if k.startswith("L7_") and v >= 2 * ran and k[3:] not in ("C010", "C017")}))
