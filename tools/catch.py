"""Find the block after which a byte changes: catch.py ROM ADDRESS FIRST-FRAME FRAMES "script"  (address on the Game Boy)"""
import sys, json
from pyboy import PyBoy
rom, at, first, frames, script = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
N = json.load(open(rom + ".json"))["names"]
pb = PyBoy(rom, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory; r = pb.register_file
KEY = dict(A="a", B="b", s="select", S="start", U="up", D="down", L="left", R="right"); f = 0; trail = []; last = [None]; found = []
def cb(l):
    v = m[at]
    if last[0] is not None and v != last[0]: found.append((f, f"{last[0]:02X}->{v:02X}", trail[-6:]))
    last[0] = v; trail.append(f"{l} a{r.A:02X} x{r.C:02X} y{r.E:02X}"); del trail[:-8]
done = False
for part in script.split():
    n, _, keys = part.partition(":")
    for k in keys: pb.button_press(KEY[k])
    for _ in range(int(n)):
        if f == first:
            places = {}
            for k, v in N.items():
                if k.startswith("A_L"): places.setdefault((N["B_" + k[2:]] if v >= 0x4000 else 0, v), k[2:])
            for (b, v), k in places.items(): pb.hook_register(b, v, cb, k)
        pb.tick(1, False); f += 1
        if f > first + frames: done = True; break
    for k in keys: pb.button_release(KEY[k])
    if done: break
for x in found[:12]: print(x[0], x[1], *x[2], sep=" | ")
