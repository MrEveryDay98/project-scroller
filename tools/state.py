"""Show the runtime's video state after a script of buttons."""
import sys
from pyboy import PyBoy
pb = PyBoy(sys.argv[1], window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory
KEY = dict(A="a", B="b", s="select", S="start", U="up", D="down", L="left", R="right")
for part in sys.argv[2].split():
    n, _, keys = part.partition(":")
    for k in keys: pb.button_press(KEY[k])
    pb.tick(int(n), False)
    for k in keys: pb.button_release(KEY[k])
hx = lambda a, n: bytes(m[a + i] for i in range(n)).hex()
print("high", hx(0xFF80, 0x30)); print("LCDC", hx(0xFF40, 12), "palette", hx(0xCA00, 32)); print("colours", hx(0xCA20, 32))
for name, a in (("screen 0", 0xD000), ("screen 1", 0xD400)): print(name, sum(m[2, a + i] != m[2, a] for i in range(960)), hx(a + 0x200, 0) or [m[2, a + 0x200 + i] for i in range(32)])
print("map", [m[0, 0x9A00 + i] for i in range(32)], "tiles", sum(m[0, 0x8000 + i] != 0 for i in range(4096)), sum(m[1, 0x8000 + i] != 0 for i in range(4096)))
print("sprites", hx(0xC800, 16), "NES", hx(0xC200, 16))
