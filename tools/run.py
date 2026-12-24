"""Run a build in an emulator with scripted buttons: run.py ROM OUT "frames:BUTTONS ..." ; prints state and saves pictures."""
import sys, json
from pyboy import PyBoy
rom, out, script = sys.argv[1:4]
names = json.load(open(rom + ".json"))["names"]; near = sorted((v, k) for k, v in names.items() if k[0] in "Af" or k.islower())
pb = PyBoy(rom, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory
KEY = dict(A="a", B="b", s="select", S="start", U="up", D="down", L="left", R="right"); shots = []; total = 0
for part in script.split():
    n, _, keys = part.partition(":")
    for k in keys: pb.button_press(KEY[k])
    for _ in range(int(n)):
        pb.tick(1, True); total += 1
        if m[0xCAFF] == 0xEE: break
    for k in keys: pb.button_release(KEY[k])
    shots.append(pb.screen.image.convert("RGB").copy())
    print(total, "mode %02X world %d link x %02X y %02X nmi %02X bank %02X crash %02X %04X split %d pc %04X" % (
        m[0xC736], m[0xC707], m[0xC04D], m[0xC029], m[0xCAF8], m[0xFF86], m[0xCAFF], m[0xCAF0] | m[0xCAF1] << 8, m[0xFF98], pb.register_file.PC))
    if m[0xCAFF] == 0xEE: break
if m[0xCAFF] == 0xEE:
    where = {}
    for k, v in names.items():
        if k.startswith("A_L"): where.setdefault(names["B_" + k[2:]] if v >= 0x4000 else 0, []).append((v, k[2:]))
        elif k[0].islower(): where.setdefault(0, []).append((v, k))
    for v in where.values(): v.sort()
    def find(bank, a):
        c = [x for x in where.get(0 if a < 0x4000 else bank, []) if x[0] <= a]
        return f"{c[-1][1]}+{a - c[-1][0]:X}" if c else "?"
    sp = pb.register_file.SP; bank = m[0xFF86]; print("bank", bank, "NES bank", m[0xFF85], "pointer %02X%02X" % (m[0xC00F], m[0xC00E]), "scratch", hex(m[0xFF87]), hex(m[0xFF88]))
    top = m[0xCAF0] | m[0xCAF1] << 8; words = [top] + [m[a] | m[a + 1] << 8 for a in range(sp, min(sp + 60, 0xD000), 2)]; n = 0
    while n < len(words):
        w = words[n]; n += 1
        print("  %04X %s" % (w, find(bank, w) if w < 0x8000 else ""))
        if w == names["farret"] and n < len(words): bank = words[n] >> 8; print("       back to bank", bank); n += 1
from PIL import Image
w = Image.new("RGB", (164 * min(len(shots), 5), 148 * ((len(shots) + 4) // 5)), "white")
for i, s in enumerate(shots): w.paste(s, (i % 5 * 164, i // 5 * 148))
w.resize((w.width * 2, w.height * 2), 0).save(out)
