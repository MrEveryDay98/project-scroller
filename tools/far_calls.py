"""Count the calls that go from one Game Boy bank to another: far_calls.py ROM OUT PART PARTS [FRAMES]
Plays a list of busy scenes; writes {"caller block>called block": calls for each update} for each scene."""
import sys, json, bisect, collections, shutil
from player import Player, PALACE, KEY
rom, out, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); frames = int(sys.argv[5]) if len(sys.argv) > 5 else 150
W = PALACE + " 300:R 90 "; IN = "24:R 200 "; E = "40:R 6:RA 14:R " * 12; FIGHT = "20:R 5:B 5 20:L 5:B 5 5:DB 10 "
SCENES = {"grass": W + "150:R fight monsters:4", "palace": W + "poke:73=20,74=3D " + IN + E + "90:D 120:D 60:R", "town": W + "poke:73=36,74=2D " + IN,
          "cave rocks": W + "poke:73=3A,74=0 " + IN, "cave bats": W + "poke:73=3E,74=25 " + IN, "swamp": W + "poke:73=4D,74=14 " + IN, "bridge": W + "poke:73=52,74=F " + IN,
          "graves": W + "poke:73=40,74=6 " + IN, "map": W, "desert": W + "poke:73=44,74=24 " + IN, "forest": W + "poke:73=2A,74=24 " + IN, "palace 2": W + "poke:73=40,74=A " + IN + "60:R",
          # any room of a palace: a square of the map is made to lead there ($6AF1 which palaces, $6AB2 room and page)
          **{f"room {k:X} {r}": W + f"poke:73=20,74=3D,6AF1={k:X},6AB2={v:X} " + IN for k, r, v in ((0xC, 54, 54), (0xC, 27, 27 | 128), (0xC, 46, 46 | 128), (0xC, 47, 47 | 128), (0x10, 42, 42 | 128), (0x10, 38, 38 | 128), (0x16, 31, 31 | 128), (0x16, 35, 35))}}
N = json.load(open(rom + ".json"))["names"]; at = collections.defaultdict(list)
for k, v in N.items():
    if k.startswith("A_L"): at[N["B_" + k[2:]]].append((v, k[2:]))
for v in at.values(): v.sort()


def block(bank, a):
    l = at[0 if a < 0x4000 else bank]; i = bisect.bisect_right(l, (a, "~")) - 1; return l[i][1] if i >= 0 else "?"


result = {}
for n, (name, there) in enumerate(SCENES.items()):
    if n % parts != part: continue
    mine = f"{out}.{part}.gbc"; shutil.copy(rom, mine); shutil.copy(rom + ".json", mine + ".json"); g = Player(mine); m = g.m; g.play(there); r = g.pb.register_file; c = collections.Counter(); ups = [0]

    def far(_): s = r.SP; w = m[s] | m[s + 1] << 8; c[f"{'runtime' if w == N['farret'] else block(m[0xFF86], w)}>{block(r.D, r.HL)}"] += 1
    g.pb.hook_register(0, N["farpush"], far, None); g.pb.hook_register(0, N["frame_end"], lambda _: ups.__setitem__(0, ups[0] + 1), None)
    done = 0
    while done < frames: g.play(FIGHT); done += 75
    result[name] = {k: round(v / max(1, ups[0]), 3) for k, v in c.most_common()}; result[name]["total"] = round(sum(c.values()) / max(1, ups[0]), 1); result[name]["speed"] = round(100 * ups[0] / done, 1); g.pb.stop(save=False)
json.dump(result, open(f"{out}.{part}.json", "w"))
for k, v in result.items(): print(f"{k:12} {v['speed']:5}% speed, {v['total']:5} calls each update:", ", ".join(f"{a} {b:.1f}" for a, b in list(v.items())[:9]))
