"""How often the game goes from one block of its program to another, in busy scenes: count_calls.py NES-ROM BUILD OUT PART PARTS
The scenes are played on the build; each update is then run in a 6502 emulator, which sees every jump."""
import sys, json, collections, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.argv, args = sys.argv[:1], sys.argv[1:]
from py65.devices.mpu6502 import MPU
from discover import find
from compiler import NATIVE
nes = open(args[0], "rb").read()[16:0x20010]; code = find(nes); part, parts = int(args[3]), int(args[4])
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_state.py")).read(); prg = nes; LIMIT = 60000
exec(src[src.index("class Nes:"):src.index("\n\ngo = Player")])
sys.argv = ["far_calls.py", args[1], args[2], str(part), str(parts)]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "far_calls.py")).read(); exec(src[src.index("from player"):src.index("N = json")])
import shutil
total = collections.Counter(); often = {}; leaders = code.leaders
for n, (name, there) in enumerate(SCENES.items()):
    if n % parts != part: continue
    mine = f"{out}.{part}.gbc"; shutil.copy(rom, mine); shutil.copy(rom + ".json", mine + ".json"); g = Player(mine); m = g.m; g.play(there); first, pads = [], []
    g.pb.hook_register(0, json.load(open(rom + ".json"))["names"]["frame_end"], lambda _: first.append((bytes(m[0xC000:0xC800]), bytes(m[0xA000:0xC000]), m[0xFF85])) if not first else pads.append(m[0xC0F7]), None)
    g.play("20:R 5:B 5 20:L 5:B 5"); g.pb.stop(save=False); x = Nes(*first[0]); c = x.cpu; edges = collections.Counter(); done = 0; often[name] = o = collections.Counter()
    for pad in pads[:50]:
        x.pad = pad; sp = c.sp; c.nmi(); now = None; steps = 0; back = False; quiet = None
        while not (c.sp == sp and 0xC010 <= c.pc < 0xC01B) and steps < LIMIT:
            pc = c.pc
            if quiet is None:
                k = (7 if pc >= 0xC000 or pc < 0x8000 else x.bank, pc)
                if pc in NATIVE: quiet = c.sp
                elif k in leaders:
                    if now and not back and now != k: edges[now, k] += 1
                    now = k; o[k] += 1
                back = x[pc] in (0x60, 0x40)
            elif x[pc] == 0x60 and c.sp == quiet: quiet = None; back = True
            c.step(); steps += 1
        if steps >= LIMIT: break
        done += 1
    print(name, done, "updates,", sum(edges.values()) // max(1, done), "steps between blocks each")
    for k, v in edges.items(): total[k] += v / max(1, done)
json.dump({n: [[*k, round(v / 50, 3)] for k, v in o.items()] for n, o in often.items()}, open(f"{out}.{part}.blocks", "w"))
json.dump([[a, b, round(v, 3)] for (a, b), v in total.most_common()], open(f"{out}.{part}.calls", "w"))
