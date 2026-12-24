"""Where a build spends its time: where.py ROM FRAMES SAMPLES"""
import sys, json, collections
from pyboy import PyBoy
rom, first, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
names = json.load(open(rom + ".json"))["names"]; where = {}
for k, v in names.items():
    if k.startswith("A_L"): where.setdefault(names["B_" + k[2:]] if v >= 0x4000 else 0, []).append((v, k[2:]))
    elif k[0].islower(): where.setdefault(0, []).append((v, k))
for v in where.values(): v.sort()
def find(bank, a):
    c = [x for x in where.get(0 if a < 0x4000 else bank, []) if x[0] <= a]
    return c[-1][1] if c else hex(a)
pb = PyBoy(rom, window="null", sound_emulated=True, cgb=True); pb.set_emulation_speed(0); m = pb.memory
for _ in range(first): pb.tick(1, False)
seen = collections.Counter(); stack = None
for _ in range(count):
    pb.tick(1, False); r = pb.register_file; seen[find(m[0xFF86], r.PC)] += 1
print(seen.most_common(12)); sp = pb.register_file.SP; bank = m[0xFF86]; n = sp; trail = []
while n < 0xCFFE:
    w = m[n] | m[n + 1] << 8; n += 2
    if w == names["farret"]: bank = m[n + 1]; n += 2; trail.append(f"<bank {bank}>"); continue
    if 0x150 <= w < 0x8000: trail.append(find(bank, w))
print("trail", trail)
