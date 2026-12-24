"""Play a build, then give the NES (cynes) the buttons each update saw, and compare: check_play.py NES-ROM BUILD [PICTURES] [BUTTONS [BUTTONS TO GET THERE]]

A sample is taken when an update of the game ends, so a skipped frame does not count as a difference; it is counted apart."""
import sys, json, cynes
from cynes import NES
from pyboy import PyBoy
START = "300 10:S 60 10:S 60 10:A 20 10:S 60 10:S 300" + (" " + sys.argv[5] if len(sys.argv) > 5 else "")
PLAY = sys.argv[4] if len(sys.argv) > 4 else "40:R 20 30:L 10:LA 40:L 20 12:A 60 30:D 10 6:B 40 60:R 10:RA 50:R 6:B 30 20:D 6:DB 40 90:L 30"
WATCH = {0x4D: "x", 0x3B: "page", 0x29: "y", 0x80: "picture", 0x9F: "facing", 0x70: "speed", 0x57D: "fall", 0x736: "mode", 0x774: "life", 0x773: "magic", 0x72C: "scroll", 0x73: "map y", 0x74: "map x", 0x700: "lives", 0x561: "area", 0x707: "world", 0x775: "points high", 0x776: "points", 0x74C: "talk"}
NESKEY = dict(A="A", B="B", S="START", U="UP", D="DOWN", L="LEFT", R="RIGHT"); GBKEY = dict(A="a", B="b", S="start", U="up", D="down", L="left", R="right")
def steps(s):
    for p in s.split():
        n, _, k = p.partition(":")
        if n == "poke": yield p; continue                     # poke:73=2D,74=1A sets bytes of the game's memory on both
        for _ in range(int(n)): yield k
nes = NES(sys.argv[1]); names = json.load(open(sys.argv[2] + ".json"))["names"]
pb = PyBoy(sys.argv[2], window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory; held = set()
def gb_step(k):
    for c in held - set(k): pb.button_release(GBKEY[c])
    for c in set(k) - held: pb.button_press(GBKEY[c])
    held.clear(); held.update(k); pb.tick(1, False)
def poke(k, put):
    for q in k[5:].split(","): a, v = (int(z, 16) for z in q.split("=")); put(a, v)
def nesput(a, v): nes[a] = v
def gbput(a, v): m[0xC000 + a] = v
for k in steps(START):
    if k[:4] == "poke": poke(k, gbput); poke(k, nesput); continue
    gb_step(k); nes.controller = sum(getattr(cynes, "NES_INPUT_" + NESKEY[c]) for c in k); nes.step(1)
seen = []; pb.hook_register(0, names["frame_end"], lambda _: seen.append((m[0xC0F7], tuple(m[0xC000 + x] for x in WATCH))), None)
frames = 0
pokes = {}
for k in steps(PLAY):
    if k[:4] == "poke": poke(k, gbput); pokes.setdefault(len(seen), []).append(k); continue
    gb_step(k); frames += 1
BIT = [(0x80, "A"), (0x40, "B"), (0x20, "SELECT"), (0x10, "START"), (8, "UP"), (4, "DOWN"), (2, "LEFT"), (1, "RIGHT")]
want = []
for n, (pad, _) in enumerate(seen):
    for k in pokes.get(n, []): poke(k, nesput)
    nes.controller = sum(getattr(cynes, "NES_INPUT_" + n) for b, n in BIT if pad & b); nes.step(1); want.append(tuple(nes[x] for x in WATCH))
got = [s for _, s in seen]; n = len(got)
best = min(range(-3, 4), key=lambda d: sum(want[i] != got[i + d] for i in range(5, n - 5)))
bad = [i for i in range(5, n - 5) if want[i] != got[i + best]]
print(f"{frames} frames, {n} updates, {len(bad)} differ (offset {best:+d}), {len(set(x[:3] + x[-2:] for x in want))} places visited")
if len(sys.argv) > 3:
    from PIL import Image; import numpy as np
    Image.fromarray(np.array(nes.step(1))).save(sys.argv[3] + "_nes.png"); pb.tick(1, True); pb.screen.image.convert("RGB").save(sys.argv[3] + "_gbc.png")
if bad:                                                        # loading takes a little more or less time: line up equal states
    from itertools import groupby; from difflib import SequenceMatcher
    w, g = [k for k, _ in groupby(want)], [k for k, _ in groupby(got)]
    odd = [o for o in SequenceMatcher(None, w, g, False).get_opcodes() if o[0] != "equal"]; lost = sum(max(o[2] - o[1], o[4] - o[3]) for o in odd)
    print(f"lined up: {len(w)} different states on the NES, {len(g)} on the build, {lost} without a partner; at the end", {k: (a, b) for k, a, b in zip(WATCH.values(), want[-1], got[-1]) if a != b} or "equal")
    for _, a, b, c, d in odd[:6]: print("  NES", *[dict(zip(WATCH.values(), x)) for x in w[a:b][:1]], "build", *g[c:d][:1])
    sys.exit(lost > 40)
for i in bad[:5]: print("  update", i, dict(zip(WATCH.values(), want[i])), "build", got[i + best])
if m[0xFFA2] == 3: print("overworld: the map is not compared"); sys.exit(bool(bad))
wrong = sum(m[0, 0x9800 + row * 32 + (c & 31)] != m[2, 0xD000 + (c & 32) * 32 + row * 32 + (c & 31)] for c in ((m[0xFF9D] + j) & 63 for j in range(32)) for row in range(4, 30))
print(f"{wrong} of 832 squares on the map differ from the screen in memory")
print("bar: tiles", [m[0, 0x9C20 + i] for i in range(10)], "NES screen", [m[2, 0xD000 + 96 + 1 + i] for i in range(9)], "attributes", [m[1, 0x9C20 + i] & 7 for i in range(10)])
sys.exit(bool(bad or wrong))
