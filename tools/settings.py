"""Prepare a comparison with options switched on: settings.py REDUX-ROM PATCHES BUILD OUT "AUTO FAIRY=ON,TITLE=OLD"
writes OUT.gbc with a battery file that holds the settings, and OUT.nes with the same patches applied. A plain number
instead of settings puts every option on that setting, or on its last one."""
import sys, os, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from options import Options, repair


def chosen(options, text):
    if text.isdigit(): return [min(int(text), len(v) - 1) for _, v in options.names]
    want = dict(p.split("=") for p in text.split(",") if p); names = dict(options.names)
    for n, v in want.items():
        if v not in names[n]: raise SystemExit(f"{n} can be {names[n]}")
    return [v.index(want.get(n, v[0])) for n, v in options.names]


def battery(values):
    ram = bytearray(8192); ram[0x1780:0x1780 + len(values) + 3] = b"SQ" + bytes(values) + bytes([sum(values) & 255]); return bytes(ram)


if __name__ == "__main__":
    nes = repair(open(sys.argv[1], "rb").read()); o = Options(nes, sys.argv[2]); values = chosen(o, sys.argv[5]); rom = bytearray(nes); out = sys.argv[4]
    for g, v in reversed(list(enumerate(values))):
        if v:
            for i, w in enumerate(o.images[g, v]):
                if w != nes[i]: rom[i] = w
    open(out + ".nes", "wb").write(rom); shutil.copy(sys.argv[3], out + ".gbc"); shutil.copy(sys.argv[3] + ".json", out + ".gbc.json")
    open(out + ".gbc.ram", "wb").write(battery(values)); print({n: v[x] for (n, v), x in zip(o.names, values) if x})
