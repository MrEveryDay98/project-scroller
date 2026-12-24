"""For random mixes of settings, compare the data and graphics banks that the game chooses when it starts with a ROM
that has the same patches applied: check_settings.py REDUX-ROM PATCHES BUILD FOLDER PART MIXES"""
import sys, os, random, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settings import Options, battery
from options import OPTIONS, RAWSEL, CHRSEL, repair
from pyboy import PyBoy
nes = repair(open(sys.argv[1], "rb").read()); o = Options(nes, sys.argv[2]); o.program(); part = int(sys.argv[5]); R = random.Random(part); wrong = 0
rom = f"{sys.argv[4]}/mix{part}.gbc"; shutil.copy(sys.argv[3], rom); gb = open(rom, "rb").read(); bank = lambda n, at, size: gb[n * 0x4000 + at:n * 0x4000 + at + size]
code = {(7 if a >= 0xC000 else b) * 0x4000 + (a + x & 0x3FFF) for c in o.codes.values() for (b, a), i in c.ins.items() if a >= 0x8000 for x in range(i[3])}
code |= {i for (g, _), d in o.data.items() if OPTIONS[g][3] for i in d}      # these are read as tables only
for turn in range(int(sys.argv[6])):
    v = [R.randrange(len(s)) if R.random() < .6 else 0 for _, s in o.names]; want = bytearray(nes)
    for g, s in reversed(list(enumerate(v))):
        if s:
            for i in range(16, len(nes)):
                if o.images[g, s][i] != nes[i]: want[i] = o.images[g, s][i]
    open(rom + ".ram", "wb").write(battery(v)); pb = PyBoy(rom, window="null", sound_emulated=False, cgb=True); pb.set_emulation_speed(0); pb.tick(400, False); m = pb.memory
    if list(m[0xCBA0:0xCBA0 + len(v)]) != v: print("settings not read", v); wrong += 1
    raw, chr_ = list(m[RAWSEL:RAWSEL + 16]), list(m[CHRSEL:CHRSEL + 16]); pb.stop(save=False)
    bad = [hex(i) for n, x in enumerate(raw) for i, w in enumerate(bank(x, (n & 1) * 0x2000, 0x2000), n * 0x2000) if w != want[16 + i] and i not in code]
    for n, x in enumerate(chr_):
        t = bank(gb_first + x // 2, x % 2 * 0x2000, 0x2000) if (gb_first := json.load(open(sys.argv[3] + ".json"))["names"]["CHRBANK"]) else b""
        bad += [f"tile {n}:{i // 16}" for i in range(0, 0x2000, 16) if bytes(t[i + y] for p in (0, 1) for y in range(p, 16, 2)) != want[0x20010 + n * 0x2000 + i:0x20010 + n * 0x2000 + i + 16]]
    if bad: wrong += 1; print({o.names[g][0]: o.names[g][1][s] for g, s in enumerate(v) if s}, len(bad), bad[:6])
print(f"part {part}: {sys.argv[6]} mixes, {wrong} wrong"); sys.exit(bool(wrong))
