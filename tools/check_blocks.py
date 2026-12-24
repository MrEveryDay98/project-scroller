"""Run every block of the translated game with random registers and memory, and compare with a 6502 emulator:
check_blocks.py NES-ROM PART PARTS [ROUNDS]. Calls, video and sound are left out; flags are compared where the game
goes on to use them. Needs WORK, a folder for test ROMs."""
import sys, os, re, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from collections import defaultdict
from py65.devices.mpu6502 import MPU
from pyboy import PyBoy
from asm import assemble
from discover import find, DISPATCH
from compiler import blocks, liveness, stack, Emitter, label, hardware, NATIVE
from link import window, merge
import runtime
from translate import HELPERS
prg = open(sys.argv[1], "rb").read()[16:0x20010]; part, parts = int(sys.argv[2]), int(sys.argv[3]); rounds = int(sys.argv[4]) if len(sys.argv) > 4 else 2
code = find(prg); B = blocks(code); drops = stack(B)[1]; into, ret, ends = liveness(B, drops); em = Emitter(code, B, into, ret, ends); em.drops = drops
R = random.Random(part)


def testable(k):
    x = B[k]; depth = 0
    if k[1] < 0x8000: return False                             # runs from work memory, which is random here
    for a, i in x.ins:
        name, mode, arg, _ = i
        if name in ("JSR", "BRK", "RTI", "TXS", "TSX") or (k[0], a) in code.hops or (k[0], a) in drops: return False
        if name == "JMP" and (mode == "ind" or arg in NATIVE): return False
        if mode in ("abs", "abx", "aby") and name != "JMP" and (hardware(arg) or 0x800 <= arg < 0x5F00 or arg >= 0x8000 and name[:2] == "ST"): return False
        if mode in ("iny", "inx"): return False
        if mode in ("abx", "aby") and (arg >= 0x7F00 and arg < 0x8000 or 0x100 <= arg < 0x200): return False   # a random index leaves the area
        if k[0] == 7 and mode in ("abs", "abx", "aby") and name != "JMP" and 0x8000 <= arg < 0xC000: return False
        if name in ("PHA", "PHP"): depth += 1
        if name in ("PLA", "PLP"): depth -= 1
        if depth < 0: return False
    return depth == 0


def helper(name):
    at = runtime.SOURCE.index(f"\n{name}:"); end = runtime.SOURCE.index("\n ret\n", at); return runtime.SOURCE[at:end + 6]


def one(group, depth=0):
    em.wanted, em.dispatch, em.by_bank = set(), [], defaultdict(set); em.junk = []; tests, text, want = [], [], []
    for k in group:
        lines = em.block(k, None)
        if em.junk and em.junk[-1][0] == k: continue
        tests += [(k, lines)] * 1
    if not tests: return 0, []
    ram, sram = bytearray(R.randbytes(0x800)), bytearray(R.randbytes(0x2000)); mem = [0] * 65536; mem[:0x800] = ram; mem[0x6000:0x8000] = sram
    cpu = MPU(memory=mem); body = []; exits = {}
    for n, (k, lines) in enumerate(tests):
        for m, line in enumerate(lines[1:]):
            g = re.match(r"(jp (?:(?:nz|z|nc|c),)?)(\w+)$", line)
            if g and g[2][0] != "H": exits.setdefault(n, []).append(g[2]); lines[m + 1] = f"{g[1]}X{n}_{len(exits[n]) - 1}"
            if line == "ret": exits.setdefault(n, []).append("ret"); lines[m + 1] = f"jp X{n}_{len(exits[n]) - 1}"
        for r in range(rounds):
            sprites = [i[0] for _, i in B[k].ins] == ["STA", "INY", "INY", "INY", "INY", "BNE"]
            a, x, y = (R.choice((R.randrange(256), R.randrange(8), 0, 255, 128)) for _ in range(3)); y = y & 0xFC if sprites else y; C, Z, N, V = (R.randrange(2) for _ in range(4))
            body += [f"ld a,{r + 1}", "ldh ($FF90),a", f"ld a,{C * R.choice((1, 255))}", "ldh ($FF80),a", f"ld a,{1 - Z}", "ldh ($FF81),a", f"ld a,{N * 128}", "ldh ($FF82),a",
                     f"ld a,{V * 128}", "ldh ($FF83),a", "ld b,0", "ld d,0", f"ld c,{x}", f"ld e,{y}", f"ld a,{a}", f"call G{n}"]
            b = k[0]
            for lo, bank in ((0x8000, b if b != 7 else 0), (0xC000, 7)): mem[lo:lo + 0x4000] = prg[bank * 0x4000:(bank + 1) * 0x4000]
            cpu.pc, cpu.a, cpu.x, cpu.y, cpu.sp = k[1], a, x, y, 0xFD; cpu.p = 0x30 | C | Z << 1 | V << 6 | N << 7; stackpage = mem[0x100:0x200]
            ins = B[k].ins; spins = 0; last = ins[-1]
            while True:
                at = cpu.pc
                if at == last[0]:
                    i = last[1]
                    if i[0] == "RTS": where = "ret"; break
                    cpu.step(); to = (7 if cpu.pc >= 0xC000 or cpu.pc < 0x8000 else b, cpu.pc); where = label(to) if to in B else "crash"
                    if cpu.pc == k[1] and sprites: continue
                    break
                cpu.step()
            mem[0x1F0:0x200] = stackpage[0xF0:]; live = ends[k] | (set(ret.get(k, ())) if B[k].ret else set())
            want.append((k, (a, x, y, C, Z, N, V), where, (cpu.a, cpu.x, cpu.y, cpu.p & 1, cpu.p >> 1 & 1, cpu.p >> 7), live, n))
        text += [f"G{n}: jp L{n}s", f"L{n}s:"] + [l for l in lines if l != lines[0]]
        for j, _ in enumerate(exits.get(n, [])): text += [f"X{n}_{j}: ldh ($FF84),a", f"ld a,{j}", "jp log"]
    src = "di\nld sp,$DFF0\nld a,$0A\nld ($0000),a\nld a,2\nld ($2000),a\nld hl,$4000\nld de,$C000\nld bc,$0800\ncall copy\nld hl,$5000\nld de,$A000\nld bc,$2000\ncall copy\nld a,1\nld ($2000),a\nxor a\nldh ($FF91),a\nld a,$D0\nldh ($FF92),a\n"
    src += "\n".join(body) + "\nld a,$A5\nld ($DFFF),a\nstop: jp stop\ncopy: ld a,(hl+)\nld (de),a\ninc de\ndec bc\nld a,b\nor c\njp nz,copy\nret\n"
    src += "log: push hl\npush af\nldh a,($FF91)\nld l,a\nldh a,($FF92)\nld h,a\npop af\nld (hl+),a\nldh a,($FF84)\nld (hl+),a\nld a,c\nld (hl+),a\nld a,e\nld (hl+),a\nldh a,($FF80)\nld (hl+),a\nldh a,($FF81)\nld (hl+),a\nldh a,($FF82)\nld (hl+),a\nld a,b\nor d\nld (hl+),a\nld a,l\nldh ($FF91),a\nld a,h\nldh ($FF92),a\npop hl\nret\n"
    src += helper("flagsout") + helper("flagsin") + "\n".join(text)
    win = merge(window(code, w) for w in em.wanted); own = set(re.findall(r"^(\w+):", src, re.M))
    size = len(assemble(src, 0x150, {w: 0x4000 for w in re.findall(r"[A-Za-z_]\w*", src) if w not in own})[0]); pos = 0x150 + size; names = {}
    for nb, s, e in win:
        for w in em.wanted:
            if w[0] == nb and s <= w[1] < e: names[f"T{nb}_{w[1]:04X}"] = pos + w[1] - s
        pos += e - s
    if pos > 0x8000:
        h = len(group) // 2; p, q = one(group[:h], depth), one(group[h:], depth); return p[0] + q[0], p[1] + q[1]
    out = assemble(src, 0x150, names)[0] + b"".join(prg[nb * 0x4000 + (s & 0x3FFF):nb * 0x4000 + (s & 0x3FFF) + e - s] for nb, s, e in win)
    rom = bytearray(b"\xFF" * 0x10000); rom[0x100:0x150] = bytes(0x50); rom[0x100:0x104] = b"\x00\xC3\x50\x01"; rom[0x143], rom[0x147], rom[0x148], rom[0x149] = 0xC0, 0x1B, 1, 3
    rom[0x150:0x150 + len(out)] = out; rom[0x8000:0x8800] = ram; rom[0x9000:0xB000] = sram; v = 0
    for q in rom[0x134:0x14D]: v = (v - q - 1) & 255
    rom[0x14D] = v; path = f"{os.environ['WORK']}/b{part}.gbc"; open(path, "wb").write(rom)
    pb = PyBoy(path, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); g = pb.memory
    for _ in range(900):
        pb.tick(1, False)
        if g[0xDFFF] == 0xA5: break
    else: pb.stop(save=False); return 0, [("did not finish", [label(k) for k in group][:4])]
    bad = []
    for n, (k, start, where, w, live, t) in enumerate(want):
        r = bytes(g[0xD000 + n * 8:0xD008 + n * 8]); f = (r[4] & 1, int(r[5] == 0), r[6] >> 7); there = exits[t][r[0]] if r[0] < len(exits.get(t, [])) else "?"
        if there[:2] == "P_" or there in NATIVE.values(): there = where   # another bank, or done by the runtime
        odd = 0x40 if any(i[0] == "PHP" for _, i in B[k].ins) else 0                      # V is not kept in the flags byte
        wrong = there != where or (r[1] | odd, *r[2:4]) != (w[0] | odd, *w[1:3]) or r[7] or any(c in live and f["CZN".index(c)] != w[3 + "CZN".index(c)] for c in "CZN")
        if wrong: bad.append((label(k), "a,x,y,C,Z,N,V", start, "NES", where, w, "build", there, tuple(r[1:4]), f, "wanted", "".join(sorted(live))))
    m = [a for a in range(0x800) if g[0xC000 + a] != mem[a] and not 0x1F0 <= a < 0x200] + [0x6000 + a for a in range(0x2000) if g[0xA000 + a] != mem[0x6000 + a]]
    if m and not bad and len(group) > 1 and depth < 9:
        pb.stop(save=False); h = len(group) // 2; p, q = one(group[:h], depth + 1), one(group[h:], depth + 1)
        return p[0] + q[0], p[1] + q[1]
    if m and not bad: bad.append(("memory differs", [hex(a) for a in m[:5]], "in one of", [label(k) for k in group], [w[1] for w in want]))
    pb.stop(save=False); return len(want), bad


if __name__ == "__main__":
    mine = [k for n, k in enumerate(sorted(k for k in B if testable(k))) if n // 24 % parts == part]; total = 0; wrong = []
    for n in range(0, len(mine), 24):
        t, b = one(mine[n:n + 24]); total += t; wrong += b
    print(f"part {part}: {len(mine)} of {len(B)} blocks, {total} runs, {len(wrong)} wrong")
    for w in wrong[:6]: print("  ", *w)
    sys.exit(bool(wrong))
