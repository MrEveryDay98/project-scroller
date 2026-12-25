"""Does the picture move on every frame? check_smooth.py BUILD FOLDER SEED ["script to a side-view place"]: walks at random, on the map or in that
place, and counts how often no update of the game ended in a frame, by how many frames in a row. An average over seconds hides this: a build
that stood still for 4 frames at every square and then caught up ran at 99.6 percent."""
import sys, os, io, shutil, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from player import Player, KEY, PALACE
rom = f"{sys.argv[2]}/smooth{sys.argv[3]}.gbc"; R = random.Random(int(sys.argv[3])); there = sys.argv[4] if len(sys.argv) > 4 else ""
for e in ("", ".json"): shutil.copy(sys.argv[1] + e, rom + e)
if os.path.exists(rom + ".ram"): os.remove(rom + ".ram")
go = Player(rom); pb, m = go.pb, go.m; go.play(PALACE + " 300:R 90 " + there); want = m[0xC736]; start = io.BytesIO(); pb.save_state(start); frames = still = 0; runs = collections.Counter()
for turn in range(40):
    d = R.choice("LR" if there else "LRUD"); pb.button_press(KEY[d]); last = m[0xCAF8]
    for _ in range(40):
        pb.tick(1, False); now = m[0xCAF8]
        if m[0xC736] != want or m[0xFFA1]: still = 0; break           # a door, a fight or a loading screen: not walking
        frames += 1
        if now == last: still += 1
        elif still: runs[still] += 1; still = 0
        last = now
    pb.button_release(KEY[d])
    if m[0xC736] != want: start.seek(0); pb.load_state(start)
print("frames", frames, "stood still, by length", dict(sorted(runs.items())))
