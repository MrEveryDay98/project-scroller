"""Run the hand-written routines of native.py inside a build and the 6502 originals side by side, with random memory and
registers: check_native.py NES-ROM BUILD FOLDER ROUNDS"""
import sys, os, json, random, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from py65.devices.mpu6502 import MPU
from pyboy import PyBoy
from native import NATIVE
prg = open(sys.argv[1], "rb").read()[16:0x20010]; N = json.load(open(sys.argv[2] + ".json"))["names"]; rounds = int(sys.argv[4]); R = random.Random(5); rom = sys.argv[3] + "/native.gbc"; shutil.copy(sys.argv[2], rom)
STOP = {0xEAE8: [], 0xF27D: [], 0xD633: [0xD658], 0xD254: [0xD25D], 0xC177: [0xC182], 0xC19B: [0xC1A2], 0xE1BE: [], 0xD1CE: [], 0xD20A: []}   # where each ends, besides RTS
FLAGS = {0xEAE8: "Z", 0xF27D: "C", 0xD633: "CZN", 0xD254: "", 0xC177: "", 0xC19B: "", 0xE1BE: "CZN", 0xD1CE: "C", 0xD20A: "C"}; REGS = {0xEAE8: "axy", 0xF27D: "axy", 0xD633: "xy", 0xD254: "axy", 0xC177: "xy", 0xC19B: "xy", 0xE1BE: "axy", 0xD1CE: "axy", 0xD20A: "axy"}
pb = PyBoy(rom, window="null", sound_emulated=False, cgb=True); pb.set_emulation_speed(0); pb.tick(500, False); g = pb.memory; r = pb.register_file; wrong = 0
sram = bytes(g[0xA000:0xC000])
for (b, at), _ in NATIVE.items():
    bad = 0; ways = set()
    for n in range(rounds):
        ram = bytearray(R.randbytes(0x800)); s = bytearray(sram); s[0xC60:0xD28] = prg[5 * 0x4000 + 0x25A1:5 * 0x4000 + 0x25A1 + 0xC8]; a, x, y = R.randrange(256), R.randrange(6), R.randrange(6); C = R.randrange(2)
        s[:0x340] = R.randbytes(0x340)
        for i in range(8): ram[0x3B + i] = R.choice((0, 1, 2, 3, 3, 4, 255)); ram[0x19 + i] = R.choice((0, 1, 1, 2))
        ram[0x72A] = R.choice((ram[0x3B + x], max(0, ram[0x3B + x] - 1)))
        if at == 0xD633:
            p = R.choice((0x7000, 0x7033, 0x70F8)); ram[0xD6], ram[0xD7] = p & 255, p >> 8; size = R.randrange(1, 30) * 2 + 1; s[p - 0x6000:p - 0x6000 + 80] = R.randbytes(80); s[p - 0x6000] = size; y = 1; ram[0] = R.randrange(4); ram[1] = R.randrange(16)
            if n % 2: k = R.randrange(1, size, 2) if size > 2 else 1; s[p - 0x6000 + k] = s[p - 0x6000 + k] & 0xF0 | ram[1]; s[p - 0x6000 + k + 1] = s[p - 0x6000 + k + 1] & 0x3F | ram[0] << 6
        if at == 0xD254: y = 4
        if at == 0xC177: x = R.choice((0x14, 0x18, 3)); [ram.__setitem__(0x501 + i, 0) for i in range(25) if R.random() < .5]
        if at == 0xC19B: x, y = 0, 9
        if at == 0xE1BE: ram[0] = R.randrange(2, 0x10); ram[1] = R.randrange(3)
        nb = R.randrange(1, 6) if at == 0xE1BE else 0
        if at == 0xE1BE:
            for i in range(8): ram[0x3B + i] &= 3
        if at == 0xEAE8: y = R.randrange(0, 0x10)
        mem = [0] * 65536; mem[:0x800] = ram; mem[0x800:0x1000] = ram; mem[0x6000:0x8000] = s; mem[0x8000:0xC000] = prg[nb * 0x4000:nb * 0x4000 + 0x4000]; mem[0xC000:] = prg[0x1C000:]
        c = MPU(memory=mem); c.pc, c.a, c.x, c.y, c.sp, c.p = at, a, x, y, 0xFD, 0x30 | C; stack = 0
        while c.pc not in STOP[at]:
            if mem[c.pc] == 0x20: stack += 1
            if mem[c.pc] == 0x60:
                if not stack: ways.add("return"); break
                stack -= 1
            c.step()
        else: ways.add(hex(c.pc))
        # the build: put everything in place and run the routine from work memory until it comes back
        g[0xC000:0xC800] = list(ram); g[0xA000:0xC000] = list(s); bank = N[f"B_L7_{at:04X}"] or 1; g[0x2000] = bank; g[0xFF86] = bank; g[0xFF80] = C; g[0xFF85] = nb; g[0xFFBC] = g[0xCBC0 + 2 * nb]; g[0xFFBB] = g[0xCBC1 + 2 * nb]
        stub = [0xF3, 0x21, 0, 0xD0, 0x31, 0xF0, 0xCF, 0x01, x, 0, 0x11, y, 0, 0x3E, a, 0xCD, N[f"A_L7_{at:04X}"] & 255, N[f"A_L7_{at:04X}"] >> 8, 0xEA, 0x40, 0xCD, 0x79, 0xEA, 0x41, 0xCD, 0x7B, 0xEA, 0x42, 0xCD, 0x78, 0xB2, 0xEA, 0x43, 0xCD, 0x3E, 0xA5, 0xEA, 0x44, 0xCD, 0x18, 0xFE]
        g[0xCD80:0xCD80 + len(stub)] = stub; g[0xCD44] = 0; g[0xFFFF] = 0; r.PC = 0xCD80; ends = []
        for e in STOP[at]: ends.append((N[f"B_L7_{e:04X}"], N[f"A_L7_{e:04X}"]))
        if STOP[at] and not globals().get("hook" + hex(at)):
            globals()["hook" + hex(at)] = True

            def there(_, reg=r):
                g[0xCD40], g[0xCD41], g[0xCD42], g[0xCD43], g[0xCD44] = reg.A, reg.C, reg.E, reg.B | reg.D, 0xA6; reg.PC = 0xCDA7
            for q in ends: pb.hook_register(*q, there, None)
        for _ in range(4):
            pb.tick(1, False)
            if g[0xCD44]: break
        got = dict(a=g[0xCD40], x=g[0xCD41], y=g[0xCD42]); flag = dict(C=g[0xFF80] & 1, Z=int(g[0xFF81] == 0), N=g[0xFF82] >> 7); want = dict(a=c.a, x=c.x, y=c.y); wf = dict(C=c.p & 1, Z=c.p >> 1 & 1, N=c.p >> 7)
        returned = mem[c.pc] == 0x60 and c.pc not in STOP[at]; now = bytes(g[0xC000:0xC800])
        diff = [hex(i) for i in range(0x800) if now[i] != mem[i] and not 0x1F0 <= i < 0x200]
        if g[0xCD44] != (0xA5 if returned else 0xA6) or g[0xCD43] or diff or any(got[k] != want[k] for k in REGS[at]) or returned and any(flag[k] != wf[k] for k in FLAGS[at]):
            bad += 1
            if bad < 3: print(f"  {at:04X}: a,x,y {a},{x},{y}: build {got} {flag} end {g[0xCD44]:X}, NES {want} {wf}", diff[:5])
    print(f"{at:04X}: {rounds} runs, {bad} wrong; ways out: {sorted(ways)}"); wrong += bad
sys.exit(bool(wrong))
