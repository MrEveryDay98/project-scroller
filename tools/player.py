"""Drive a build with short scripts: "60:R" holds right for 60 frames, "20" waits, "fight" walks the overworld until a
fight begins, "monsters:3" waits in a fight until that many are there (or 900 frames have passed), "poke:73=2D" sets a byte,
"save:FILE" and "load:FILE" keep the game's memory and put it back."""
import json
from pyboy import PyBoy

KEY = dict(A="a", B="b", s="select", S="start", U="up", D="down", L="left", R="right")
PALACE = "300 10:S 60 10:S 60 10:A 20 10:S 60 10:S 300"
FIGHT = PALACE + " 300:R 90 150:R fight"


class Player:
    def __init__(self, rom):
        self.rom = rom; self.pb = PyBoy(rom, window="null", sound_emulated=True, cgb=True); self.pb.set_emulation_speed(0); self.m = self.pb.memory; self.frames = 0

    def hold(self, keys, n, draw=False):
        for k in keys: self.pb.button_press(KEY[k])
        self.pb.tick(n, draw); self.frames += n
        for k in keys: self.pb.button_release(KEY[k])

    def play(self, script, draw=False):
        m = self.m
        for part in script.split():
            n, _, keys = part.partition(":")
            if n == "fight":
                for turn in range(200):
                    if m[0xC736] == 0x0B: break
                    self.hold("RRUURDDLLULD"[turn % 12], 20)
                else: raise SystemExit("no fight began")
                self.hold("", 60, draw)
            elif n == "monsters":
                for _ in range(90):
                    if sum(m[0xC0B6 + i] == 1 for i in range(6)) >= int(keys): break
                    self.hold("", 10, draw)
            elif n == "poke":                                  # poke:73=2D,74=1A sets bytes of the game's memory
                for p in keys.split(","):
                    a, v = (int(x, 16) for x in p.split("=")); m[a + (0xC000 if a < 0x800 else 0x4000)] = v
            elif n in ("load", "save"): self.memory(n, keys)      # at the start of an update, when nothing is half done
            else: self.hold(keys, int(n), draw)

    def memory(self, what, name):
        at = json.load(open(self.rom + ".json"))["names"]["vb_again"]; m = self.m; done = []

        def now(_):
            if done: return
            done.append(1)
            if what == "save": open(name, "wb").write(bytes(m[0xC000:0xC800]) + bytes(m[0xA000:0xC000])); return
            data = open(name, "rb").read()
            for i, v in enumerate(data[:0x800]):
                if not 0x100 <= i < 0x200: m[0xC000 + i] = v
            for i, v in enumerate(data[0x800:]): m[0xA000 + i] = v
        self.pb.hook_register(0, at, now, None)
        for _ in range(30):
            if done: break
            self.pb.tick(1, False); self.frames += 1
        else: raise SystemExit("no update to " + what + " at")
        self.used = at                                        # PyBoy cannot hook a place again once it was released
