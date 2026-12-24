"""Put translated code, tables, graphics and the runtime together as a Game Boy Color ROM."""
import re
from collections import defaultdict
from asm import assemble, shorten
from discover import find, RAM_FROM
from compiler import blocks, liveness, stack, groups, Emitter, label
from nescolors import words as colours
import runtime
from translate import HELPERS

NAME = re.compile(r"\b(L\d_[0-9A-F]{4}|P_[0-9A-F]{4})\b")
HOT = set()                                                  # filled from hot.py: routines used in every frame
try: from hot import HOT
except ImportError: pass


class Bank:
    def __init__(self, number, start, limit): self.number, self.start, self.limit = number, start, limit; self.blocks, self.wanted, self.size = [], set(), 0


def window(code, k):
    """The table at a fixed address: 256 bytes, or less where code begins."""
    b, a = k; end = min(a + 256, 0x10000 if b == 7 else 0xC000); run = 0
    if k == RAM_FROM: return b, a, end                        # a routine that is copied, code and all
    for x in range(a, end):
        run = run + 1 if (b, x) in code.covered else 0
        if run == 16: end = max(a + 1, x - 15); break
    return b, a, end


def merge(ranges):
    out = []
    for b, s, e in sorted(ranges):
        if out and out[-1][0] == b and s <= out[-1][2]: out[-1][2] = max(out[-1][2], e)
        else: out.append([b, s, e])
    return out


def build(nes):
    prg, chr_ = nes[16:0x20010], nes[0x20010:0x40010]
    code = find(prg); B = blocks(code); _, drops, tied = stack(B); into, returns = liveness(B, drops)
    code.covered = {(b, a + n) for (b, a) in code.sure for n in range(code.ins[b, a][3])}
    em = Emitter(code, B, into, returns); em.drops, em.by_bank = drops, defaultdict(set)

    def text(keys):
        em.wanted, em.dispatch = set(), []; lines = []
        for n, k in enumerate(keys): lines += em.block(k, keys[n + 1] if n + 1 < len(keys) else None)
        return "\n".join(lines), em.wanted, em.dispatch

    def dummy(t, extra=()):
        own = set(re.findall(r"^(\w+):", t, re.M))
        return {w: 0x4000 for w in re.findall(r"[A-Za-z_]\w*", t) if w not in own}

    # what is called from other NES banks comes first in bank 0, which is always in sight
    callers = defaultdict(set)
    for k, x in B.items():
        for j in x.calls: callers[j].add(k)
    parts = []
    for g in groups(B, tied):
        t, wanted, disp = text(g)
        size = len(assemble(t, 0x4000, dummy(t))[0]) + sum(3 * len(d[2]) for d in disp)
        parts.append((g, size, wanted, sum(len(callers[k]) for k in g) + (1000 if any(k[1] in HOT for k in g) else 0)))
    rt = re.sub(r"\bjr\b", "jp", runtime.SOURCE + HELPERS)       # shorten() makes the near ones short again
    hud = "hud_table: " + "\n".join(f"db {x},{n}" for x, n in runtime.hud_table())
    col = colours(range(64)); hud += "\ncolours: " + "\n".join("db " + ",".join(str(v) for v in col[i:i + 16]) for i in range(0, 128, 16))
    hud += "\ndigits: " + "\n".join("db " + ",".join(map(str, runtime.digits()[i:i + 8])) for i in range(0, 136, 8))
    rt_size = len(assemble(rt + hud, 0x150, dummy(rt + hud))[0])
    room = 0x4000 - 0x150 - rt_size - 0x500                                # the rest is for stubs
    zero, banks = Bank(0, 0x150, room), []
    for p in sorted(parts, key=lambda p: -p[3] / (p[1] + 20)):
        g, size, wanted, weight = p
        if any(k[0] != 7 for k in g) or not weight: continue
        w = zero.wanted | wanted; extra = sum(e - s for _, s, e in merge(window(code, k) for k in w))
        if zero.size + size + extra <= room: zero.blocks += g; zero.size += size; zero.wanted = w; p[2].add("done")
    now = None
    for g, size, wanted, _ in sorted((p for p in parts if "done" not in p[2]), key=lambda p: p[0][0]):
        if now:
            w = now.wanted | wanted; extra = sum(e - s for _, s, e in merge(window(code, k) for k in w))
        if not now or now.size + size + extra > 0x3500: now = Bank(len(banks) + 1, 0x4000, 0); banks.append(now); w = wanted
        now.blocks += g; now.size += size; now.wanted = w
    for b in banks + [zero]: b.blocks.sort()
    where = {k: b.number for b in banks + [zero] for k in b.blocks}
    raw = len(banks) + 1; gfx, vec = raw + 8, raw + 16
    entry = {"ENTRY_NMI": (7, prg[0x1FFFA] | prg[0x1FFFB] << 8), "ENTRY_RESET": (7, prg[0x1FFFC] | prg[0x1FFFD] << 8)}
    names = {"RAWBANK": raw, "CHRBANK": gfx, "VECBANK": vec, "FARRET_LO": 0, "FARRET_HI": 0}

    def compose(bank):
        t, wanted, disp = text(bank.blocks); has = set(bank.blocks); by = {label(k): k for k in B}
        if bank.number == 0:
            r = rt
            for n, k in entry.items(): r = r.replace(n, label(k))
            t = r + "\n" + hud + "\n" + t
        if "crash" in t: pass
        for _, a, targets in disp:
            b = _[0]; lines = [f"D{b}_{a:04X}:"]
            for x in targets:
                if x is None: lines.append("db 1\ndw crash"); continue
                k = (7, x) if x >= 0xC000 else (b, x)
                if x < 0xC000 and b == 7:
                    em.by_bank[x] |= {n for n in code.far[7, a]}; lines.append(f"db $FF\ndw Q_{x:04X}"); needq.add((bank.number, x))
                else: lines.append(f"db B_{label(k)}\ndw A_{label(k)}" if k in B else "db 1\ndw crash")
            t += "\n" + "\n".join(lines)
        stubs = []

        def swap(m):
            n = m[1]
            if n[0] == "P": stubs.append(n); return n
            k = by[n]
            if k in has or where[k] == 0: return n
            stubs.append(n); return "S_" + n
        out = []
        for line in t.split("\n"):
            if line.startswith("dw") or line.startswith("db") or NAME.match(line) and line.rstrip().endswith(":"): out.append(line)
            else: out.append(NAME.sub(swap, line))
        for n in sorted(set(stubs)):
            if n[0] == "L": out.append(f"S_{n}: call farcall\ndb B_{n}\ndw A_{n}")
            else: out.append(f"{n}: call farprg"); out += prgrow(int(n[2:], 16))
        for num, x in sorted(needq):
            if num == bank.number: out.append(f"Q_{x:04X}:"); out += prgrow(x)
        return "\n".join(out), merge(window(code, k) for k in wanted), wanted

    def prgrow(x):
        out = []
        for b in range(8):
            k = (b, x); ok = b in em.by_bank[x] and k in B
            out.append(f"db B_{label(k)}\ndw A_{label(k)}" if ok else "db 1\ndw crash")
        return out
    needq = set(); final = {}
    for b in [zero] + banks: compose(b)                                    # learns which banks each address needs
    made = {b.number: compose(b) for b in [zero] + banks}
    for b in B: names["B_" + label(b)] = max(1, where[b])
    for b in [zero] + banks:
        t, win, wanted = made[b.number]; own = set(re.findall(r"^(\w+):", t, re.M))
        made[b.number] = shorten(t, b.start, {n: 0x4000 for n in re.findall(r"[A-Za-z_]\w*", t) if n not in own}), win, wanted
    # sizes do not depend on addresses, so one round finds every address and the next writes the code
    sizes = {}
    for round_ in (0, 1):
        for b in [zero] + banks:
            t, win, wanted = made[b.number]; own = set(re.findall(r"^(\w+):", t, re.M))
            known = {k: v for k, v in names.items() if k not in own}
            for n in re.findall(r"[A-Za-z_]\w*", t) if not round_ else (): known.setdefault(n, 0x4000) if n not in own else None
            at = {}; pos = b.start + sizes.get(b.number, 0)
            for nb, s, e in win:
                for k in wanted:
                    if k[0] == nb and s <= k[1] < e: at[f"T{nb}_{k[1]:04X}"] = pos + k[1] - s
                pos += e - s
            known.update(at)
            raw_code, labels = assemble(t, b.start, known); sizes[b.number] = len(raw_code)
            tables = b"".join(prg[nb * 0x4000 + (s & 0x3FFF):nb * 0x4000 + (s & 0x3FFF) + e - s] for nb, s, e in win)
            top = 0x4000 if b.number == 0 else 0x8000
            if b.start + len(raw_code) + len(tables) > top: raise ValueError(f"bank {b.number} is {b.start + len(raw_code) + len(tables) - top} bytes too long")
            final[b.number] = raw_code + tables
            for n in own:
                if n[0] == "L" and n[1].isdigit(): names["A_" + n] = labels[n]
                if b.number == 0: names[n] = labels[n]
            if b.number == 0: names["FARRET_LO"], names["FARRET_HI"] = labels["farret"] & 255, labels["farret"] >> 8
    rom = bytearray(b"\xFF" * 0x4000 * 128)

    def put(bank, at, data): rom[bank * 0x4000 + at:bank * 0x4000 + at + len(data)] = data
    put(0, 0x150, final[0])
    for b in banks: put(b.number, 0, final[b.number])
    for b in range(8): put(raw + b, 0, prg[b * 0x4000:(b + 1) * 0x4000])
    tiles = bytearray()
    for i in range(0, len(chr_), 16):
        for y in range(8): tiles += bytes((chr_[i + y], chr_[i + 8 + y]))
    put(gfx, 0, tiles)
    buckets = defaultdict(list)
    for k in sorted(code.vectors):
        if k in B: buckets[k[1] & 255].append(bytes((k[1] >> 8, k[0], max(1, where[k]))) + names["A_" + label(k)].to_bytes(2, "little"))
    lists = bytearray(); heads = bytearray()
    for n in range(256): heads += (0x4200 + len(lists)).to_bytes(2, "little"); lists += b"".join(buckets[n]) + b"\0"
    put(vec, 0, heads + lists)
    # graphics banks that are nearly alike: which tiles to change to get from one to the other
    few, index = bytearray(), bytearray()
    for a in range(16):
        for b in range(16):
            d = [t for t in range(512) if tiles[a * 8192 + t * 16:][:16] != tiles[b * 8192 + t * 16:][:16]]
            index += (0x5200 + len(few) if 0 < len(d) <= 40 else 0).to_bytes(2, "little")
            if 0 < len(d) <= 40: few += bytes([len(d)]) + b"".join((t * 16).to_bytes(2, "little") for t in d)
    if len(heads + lists) > 0x1000: raise ValueError("the list of jump targets is too long")
    put(vec, 0x1000, index + few)
    jp = lambda n: b"\xC3" + names[n].to_bytes(2, "little")
    rom[0x38:0x3B] = jp("crash"); rom[0x40:0x43] = jp("vblank"); rom[0x48:0x4B] = jp("stat")
    rom[0x100:0x104] = b"\x00" + jp("start"); rom[0x104:0x150] = bytes(0x4C)
    rom[0x134:0x13C] = b"SCROLLER"; rom[0x143], rom[0x147], rom[0x148], rom[0x149] = 0xC0, 0x1B, 6, 2
    x = 0
    for v in rom[0x134:0x14D]: x = (x - v - 1) & 255
    rom[0x14D] = x; rom[0x14E:0x150] = (sum(rom) & 0xFFFF).to_bytes(2, "big")
    info = {"not code": len({k for k, _ in em.junk}), "code banks": len(banks), "sizes": {n: len(d) for n, d in final.items()}, "raw": raw}
    return bytes(rom), names, info


if __name__ == "__main__":
    import sys, json
    rom, names, info = build(open(sys.argv[1], "rb").read()); open(sys.argv[2], "wb").write(rom); print(info)
    json.dump({"names": names}, open(sys.argv[2] + ".json", "w"))
