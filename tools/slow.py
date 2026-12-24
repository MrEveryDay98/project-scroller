"""Time each update of the game and show what the slowest ones do: slow.py ROM "script to get there" "script to time" """
import sys, json, collections
from pyboy import PyBoy
rom, there, play = sys.argv[1:4]; N = json.load(open(rom + ".json"))["names"]
pb = PyBoy(rom, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory
KEY = dict(A="a", B="b", s="select", S="start", U="up", D="down", L="left", R="right"); f = 0
def run(s):
    global f
    for part in s.split():
        n, _, keys = part.partition(":")
        for k in keys: pb.button_press(KEY[k])
        for _ in range(int(n)): pb.tick(1, False); f += 1
        for k in keys: pb.button_release(KEY[k])
run(there); updates = []; now = [None]; last = [None, 0]
sofar = [0, 0]
def clock():                                                   # adds up screen lines, so it does not matter where a frame ends
    y = m[0xFF44]; sofar[0] += (y - sofar[1]) % 154 * 228; sofar[1] = y
    return sofar[0]
def cb(k):
    t = clock()
    if now[0] is not None and last[0]: now[0][1][last[0]] += t - last[1]
    if k == "push_state": now[0] = [t, collections.Counter(), collections.Counter()]
    if k == "pop_state" and now[0]: updates.append((t - now[0][0], now[0][1], now[0][2])); now[0] = None
    if now[0]: now[0][2][k] += 1
    last[:] = [k, t]
places = {}
for k, v in N.items():
    if k.startswith("A_L"): places.setdefault((N["B_" + k[2:]] if v >= 0x4000 else 0, v), k[2:])
    elif k[0].islower() and v < 0x4000 and k not in ("hud_table", "colours", "digits", "framing"): places.setdefault((0, v), k)
for (b, v), k in places.items(): pb.hook_register(b, v, cb, k)
run(play); t = sorted(u[0] for u in updates)
print(f"{len(t)} updates; cycles: middle {t[len(t) // 2]}, 90% {t[len(t) * 9 // 10]}, most {t[-1]}; over 33000: {sum(x > 33000 for x in t)}")
heavy = sorted(updates, key=lambda u: -u[0])[:3]; usual = sorted(updates, key=lambda u: u[0])[len(t) // 2]
extra = collections.Counter()
for u in heavy: extra.update(u[1])
for k, v in usual[1].items(): extra[k] -= 3 * v
for k, v in extra.most_common(26): print(f"  {k:12} {v // 3:6} more, {heavy[0][2][k]:4} times against {usual[2][k]}")
