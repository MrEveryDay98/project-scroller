"""Walk into room after room, play at random, and compare every update with the 6502 program:
check_rooms.py NES-ROM BUILD FOLDER CODE REGION FIRST LAST SECONDS. CODE is what the map keeps for a place (world * 4 + region);
rooms from FIRST up to LAST, that one not included. Updates around a change of place are not compared. The pause menu is this
program's own, so opening it shows as a few bytes that differ: the spell chosen, and the sound of the cursor. Some rooms are in the
data but not in the game, and the NES hangs in them too."""
import sys, os, io, json, random, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU
from player import Player, KEY, PALACE
prg = open(sys.argv[1], "rb").read()[16:0x20010]; LIMIT = 60000
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_state.py")).read(); exec(src[src.index("class Nes:"):src.index("go = Player")])
code, region, first, last, seconds = int(sys.argv[4], 16), *map(int, sys.argv[5:9]); rom = f"{sys.argv[3]}/rooms{code}_{region}_{first}.gbc"
for e in ("", ".json"): shutil.copy(sys.argv[2] + e, rom + e)
if os.path.exists(rom + ".ram"): os.remove(rom + ".ram")
y, x = (0x29, 0x30) if code < 4 else (0x20, 0x3E); go = Player(rom); pb, m = go.pb, go.m; go.play(PALACE + f" 300:R 90 poke:73={y:X},74={x - 1:X}")
place = next(i for i in range(63) if m[0xAA00 + i] & 0x7F == y and m[0xAA3F + i] & 0x3F == x); before = io.BytesIO(); pb.save_state(before)
GEAR = {**{a: 1 for a in (*range(0x77B, 0x783), *range(0x785, 0x78D))}, 0x777: 8, 0x778: 8, 0x779: 8, 0x784: 8, 0x783: 8, 0x782: 1, 0x796: 0x14, 0x794: 0}
KEEP = {0x774: 0xFF, 0x773: 0xFF}; nes = None; calm = 0; here = None; n = bad = 0; shown = None; faults = []; held = set(); total = wrong = 0


def update(_):
    global nes, calm, here, n, bad, shown
    if m[0xCAF8] == shown: return                              # an interrupt came at this very place, and it is reached twice
    shown = m[0xCAF8]
    now = m[0xC736], m[0xC561]; calm = 12 if now != here or m[0xFFA1] else max(0, calm - 1); here = now
    ram, sram = bytes(m[0xC000:0xC800]), bytes(m[0xA000:0xC000])
    if calm: nes = None
    elif nes is None or nes.update(ram[0xF7]) is None: nes = Nes(ram, sram, m[0xFF85])
    else:
        n += 1; d = [a for a in range(0x800) if ram[a] != nes.ram[a] and not 0x0C <= a < 0x10 and not 0x180 <= a < 0x200] + [0x6000 + a for a in range(0x2000) if sram[a] != nes.sram[a] and not 0x1740 <= a < 0x1800]
        if d: bad += 1; faults.append([(hex(a), ram[a] if a < 0x800 else sram[a - 0x6000], nes[a]) for a in d[:5]]); nes = Nes(ram, sram, m[0xFF85])
    for a, v in KEEP.items():
        m[0xC000 + a] = v
        if nes: nes.ram[a] = v


def hold(keys, frames):
    global held
    for k in held - set(keys): pb.button_release(KEY.get(k, "select"))
    for k in set(keys) - held: pb.button_press(KEY.get(k, "select"))
    held = set(keys); pb.tick(frames, False)


pb.hook_register(0, json.load(open(rom + ".json"))["names"]["frame_end"], update, None)
for room in range(first, last):
    R = random.Random(room * 100 + code); before.seek(0); pb.load_state(before); held = set(); nes = None
    for a, v in GEAR.items(): m[0xC000 + a] = v
    m[0xC706] = m[0xC70A] = region; page = room % 2 * 2; m[0xAABD + place] = code; m[0xAA7E + place] = room | page << 6; hold("R", 24); hold("", 190); n = bad = t = 0; faults.clear(); d = "L" if page else "R"
    if m[0xC736] == 0x0B:
        while t < seconds * 60 and m[0xCAFF] != 0xEE and m[0xC736] != 5:
            keys, k = R.choice(((d, 40), (d, 40), (d + "B", 5), ("", 5), (d + "A", 14), (d + "AB", 4), ("DB", 5), ("D", 12), ("U", 10), ("E", 4), ("B", 4), (d + "AD", 20), ("S", 4)))
            if R.random() < .06: d = "L" if d == "R" else "R"
            hold(keys, k); t += k
            if keys == "S": hold("", 30); hold("S", 4); hold("", 30); t += 64
    total += n; wrong += bad
    if m[0xCAFF] == 0xEE: print("room", room, "stops at %02X%02X" % (m[0xCAF1], m[0xCAF0]))
    if bad: print("room", room, "updates that differ", bad, "of", n, faults[0])
print("rooms", first, "to", last - 1, "updates", total, "different", wrong)
