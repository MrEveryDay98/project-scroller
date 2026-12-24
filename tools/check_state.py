"""Take a moment from a build, go on from it in a 6502 emulator with the same buttons, and compare the game's memory
after every update: check_state.py NES-ROM BUILD "buttons to get there" "buttons to compare" """
import sys, json, collections
from py65.devices.mpu6502 import MPU
from player import Player
prg = open(sys.argv[1], "rb").read()[16:0x20010]; names = json.load(open(sys.argv[2] + ".json"))["names"]
LIMIT = int(sys.argv[5]) if len(sys.argv) > 5 else 60000; IGNORE = set(range(0x0C, 0x10)) | set(range(0x180, 0x200))     # scratch of the table jumps, and the stack


class Nes:
    """Only what the game's program needs: memory, bank changes, the controller, and a clock for the split."""
    def __init__(self, ram, sram, bank):
        self.ram, self.sram, self.bank = bytearray(ram), bytearray(sram), bank; self.shift = self.bits = 0; self.pad = self.pads = 0; self.poll = 0; self.wrote = {}
        self.cpu = MPU(memory=self, pc=0xC010); self.cpu.sp = 0xFF; self.cpu.p = 0x34

    def __getitem__(self, a):
        if a < 0x2000: return self.ram[a & 0x7FF]
        if a >= 0xC000: return prg[0x1C000 + a - 0xC000]
        if a >= 0x8000: return prg[self.bank * 0x4000 + a - 0x8000]
        if a >= 0x6000: return self.sram[a - 0x6000]
        if a & 0xE007 == 0x2002: self.poll ^= 0x40; return 0x80 | self.poll
        if a == 0x4016: v = self.pads >> 7; self.pads = self.pads << 1 & 255 | 1; return 0x40 | v
        return 0x40 if a == 0x4017 else 0

    def __setitem__(self, a, v):
        if a < 0x2000: self.ram[a & 0x7FF] = v; self.wrote[a & 0x7FF] = self.cpu.pc, self.bank
        elif 0x6000 <= a < 0x8000: self.sram[a - 0x6000] = v
        elif a == 0x4016 and v & 1: self.pads = self.pad
        elif a >= 0x8000:
            if v & 0x80: self.shift = self.bits = 0; return
            self.shift |= (v & 1) << self.bits; self.bits += 1
            if self.bits == 5:
                if a >= 0xE000: self.bank = self.shift & 7
                self.shift = self.bits = 0

    def update(self, pad):
        self.pad = pad; c = self.cpu; start = c.processorCycles; sp = c.sp; c.nmi(); n = 0
        while not (c.sp == sp and 0xC010 <= c.pc < 0xC01B):
            c.step(); n += 1
            if n > LIMIT: return None                              # the game has begun to load another area
        return c.processorCycles - start + 513


go = Player(sys.argv[2]); pb, m, play = go.pb, go.m, go.play
play(sys.argv[3]); first, after = [], []
grab = lambda: (bytes(m[0xC000:0xC800]), bytes(m[0xA000:0xC000]), m[0xFF85])
pb.hook_register(0, names["frame_end"], lambda _: (first.append(grab()) if not first else after.append(grab())), None)
start = go.frames; play(sys.argv[4]); frames = go.frames - start
nes = Nes(*first[0]); cost = []; bad = 0; events = collections.Counter()
for n, (ram, sram, bank) in enumerate(after):
    old = bytes(nes.ram); spent = nes.update(ram[0xF7])
    if spent is None: print(f"  the next area is loaded after {n} updates; compared up to there"); break
    cost.append(spent)
    d = [a for a in range(0x800) if ram[a] != nes.ram[a] and a not in IGNORE] + [0x6000 + a for a in range(0x2000) if sram[a] != nes.sram[a]]
    for what, a in (("experience", 0x776), ("life", 0x774), ("lives", 0x700), ("mode", 0x736)): events[what] += old[a] != nes.ram[a]
    events["monster hit"] += any(0 < nes.ram[0xC2 + i] < old[0xC2 + i] for i in range(6)); events["monster gone"] += any(old[0xB6 + i] == 1 and nes.ram[0xB6 + i] != 1 for i in range(6))
    if d:
        bad += 1
        if bad <= 4: print(f"  update {n}: {len(d)} bytes differ", [(hex(a), "build", (ram[a] if a < 0x800 else sram[a - 0x6000]), "NES", nes[a], "written at", "%X in bank %d" % nes.wrote.get(a, (0, 0))) for a in d[:8]])
        if bad > 200: break
cost.sort(); print("monsters at the start:", [first[0][0][0xA1 + i] for i in range(6) if first[0][0][0xB6 + i] == 1]); print(f"{frames} frames, {len(after)} updates on the build, {bad} with differences; happened: {dict(+events)}")
print(f"the NES needs {cost[len(cost) // 2]} cycles in the middle, {cost[-1]} at most, of 29780; it would skip frames in {sum(c > 29780 for c in cost)} updates")
sys.exit(bool(bad))
