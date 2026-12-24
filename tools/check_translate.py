"""Run random 6502 instructions in py65 and their translations in a Game Boy emulator; compare everything."""
import random, sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from py65.devices.mpu6502 import MPU
from pyboy import PyBoy
from asm import assemble
from translate import translate as plain, expand, HELPERS, FC, FZ, FN, FV
def translate(*a, **k): return expand(plain(*a, **k))
SKIP = {"BRK", "RTI", "RTS", "JSR", "JMP", "TSX", "TXS", "PHP", "PLP", "PLA", "???"}
OPS = [(i, *MPU.disassemble[i]) for i in range(256) if MPU.disassemble[i][0] not in SKIP]


def run(seed, count=250):
    R = random.Random(seed); ram = bytearray(R.randbytes(0x800)); sram = bytearray(R.randbytes(0x200))
    mem = [0] * 65536; mem[:0x800] = ram; mem[0x6000:0x6200] = sram
    cpu = MPU(memory=mem); src = []; want = []; names = []
    order = [OPS[(seed * count + k) % len(OPS)] for k in range(count)]; R.shuffle(order)
    for n, (op, name, mode) in enumerate(order):
        a, x, y, p = (R.choice((R.randrange(256), 0, 255, 127, 128)) for _ in range(4))
        C, Z, N, V = (R.randrange(2) for _ in range(4))
        arg = R.randrange(256)
        if mode in ("abs", "abx", "aby"): arg = R.choice((R.randrange(0x200, 0x700), R.randrange(0x6000, 0x6100)))
        if mode in ("iny", "inx"):
            at = arg if mode == "iny" else (arg + x) & 255; ptr = R.choice((R.randrange(0x200, 0x600), R.randrange(0x6000, 0x6100)))
            if at == 255: arg = (arg - 1) & 255; at = 254
            mem[at], mem[at + 1] = ptr & 255, ptr >> 8
            src += [f"ld a,${ptr & 255:02X}", f"ld (${0xC000 + at:04X}),a", f"ld a,${ptr >> 8:02X}", f"ld (${0xC001 + at:04X}),a"]
        src += [f"ld a,{C}", f"ldh (${FC:04X}),a", f"ld a,{1 - Z}", f"ldh (${FZ:04X}),a", f"ld a,{N * 128}", f"ldh (${FN:04X}),a",
                f"ld a,{V * 128}", f"ldh (${FV:04X}),a", "ld b,0", "ld d,0", f"ld c,{x}", f"ld e,{y}", f"ld a,{a}"]
        at = 0x1000; code = [op] + ([arg & 255] if mode not in ("imp", "acc") else []) + ([arg >> 8] if mode in ("abs", "abx", "aby") else [])
        steps = 1
        if mode == "rel": code = [op, 1, 0xE8, 0xEA]                       # a branch over INX, then NOP
        if name == "PHA": code = [0x48, 0xA9, 0x55, 0x68]; steps = 3      # PHA, LDA #$55, PLA
        mem[at:at + len(code)] = code
        cpu.pc, cpu.a, cpu.x, cpu.y, cpu.sp = at, a, x, y, 0xFF
        keep = mem[0x1FF]; cpu.p = 0x30 | C | Z << 1 | V << 6 | N << 7
        for _ in range(steps): cpu.step()
        mem[0x1FF] = keep if name == "PHA" else mem[0x1FF]
        if mode == "rel":
            while cpu.pc < at + 4: cpu.step()
            src += translate(name, mode, target=f"t{n}") + translate("INX", "imp") + [f"t{n}:"]
        elif name == "PHA": src += translate("PHA", "imp") + translate("LDA", "imm", 0x55) + translate("PLA", "imp")
        else: src += translate(name, mode, arg)
        src += ["call log"]
        want.append((cpu.a, cpu.x, cpu.y, cpu.p & 1, cpu.p >> 1 & 1, cpu.p >> 7, cpu.p >> 6 & 1, 0, 0)); names.append((name, mode, arg, a, x, y))
    text = """di
 ld sp,$DFF0
 ld a,$0A
 ld ($0000),a
 ld hl,$7000
 ld de,$C000
 ld bc,$0800
 call copy
 ld hl,$7800
 ld de,$A000
 ld bc,$0200
 call copy
 ld hl,$D000
 push hl
 pop bc
 ld a,c
 ldh ($FF90),a
 ld a,b
 ldh ($FF91),a
""" + "\n".join(src) + """
 ld a,$A5
 ld ($DFFF),a
stop: jr stop
copy: ld a,(hl+)
 ld (de),a
 inc de
 dec bc
 ld a,b
 or c
 jr nz,copy
 ret
log: push af
 ldh a,($FF90)
 ld l,a
 ldh a,($FF91)
 ld h,a
 pop af
 ld (hl+),a
 ld a,c
 ld (hl+),a
 ld a,e
 ld (hl+),a
""" + "".join(f" ldh a,(${f:04X})\n ld (hl+),a\n" for f in (FC, FZ, FN, FV)) + """ ld a,b
 ld (hl+),a
 ld a,d
 ld (hl+),a
 ld a,l
 ldh ($FF90),a
 ld a,h
 ldh ($FF91),a
 ret
""" + HELPERS
    code, _ = assemble(text, 0x150)
    if 0x150 + len(code) > 0x7000: raise SystemExit("test ROM is too long")
    rom = bytearray(b"\xFF" * 0x8000); rom[0x100:0x150] = bytes(0x50); rom[0x100:0x104] = b"\x00\xC3\x50\x01"
    rom[0x143], rom[0x147], rom[0x149] = 0xC0, 0x1B, 3
    rom[0x150:0x150 + len(code)] = code; rom[0x7000:0x7800] = ram; rom[0x7800:0x7A00] = sram
    x = 0
    for b in rom[0x134:0x14D]: x = (x - b - 1) & 255
    rom[0x14D] = x
    path = f"{os.environ['WORK']}/t{seed}.gbc"; open(path, "wb").write(rom)
    pb = PyBoy(path, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0)
    for _ in range(900):
        pb.tick(1, False)
        if pb.memory[0xDFFF] == 0xA5: break
    else: raise SystemExit(f"seed {seed}: test ROM did not finish")
    bad = []
    for n, w in enumerate(want):
        g = [pb.memory[0xD000 + n * 9 + k] for k in range(9)]
        g = (g[0], g[1], g[2], g[3] & 1, int(g[4] == 0), g[5] >> 7, g[6] >> 7, g[7], g[8])
        if g != w: bad.append((names[n], "want a,x,y,C,Z,N,V", w, "got", g))
    m = [i for i in range(0x800) if pb.memory[0xC000 + i] != mem[i]] + [0x6000 + i for i in range(0x200) if pb.memory[0xA000 + i] != mem[0x6000 + i]]
    pb.stop(save=False); return bad, m, {(o[1], o[2]) for o in order}


if __name__ == "__main__":
    first, last = int(sys.argv[1]), int(sys.argv[2]); total = 0; fails = []; seen = set()
    for s in range(first, last):
        bad, m, ops = run(s); total += 250; seen |= ops; fails += bad
        if m: fails.append((f"seed {s}: memory differs at", [hex(i) for i in m[:6]]))
    print(f"seeds {first}-{last - 1}: {total} cases, {len(seen)} of {len(OPS)} instruction forms, {len(fails)} wrong")
    for f in fails[:8]: print("  ", *f)
    sys.exit(bool(fails))
