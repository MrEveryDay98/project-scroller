"""Compare what the game asked of the NES's sound chip with what the Game Boy's channels play: check_pitch.py ROM "buttons" FRAMES [WAV]"""
import sys, json, collections, wave
from player import Player
import numpy as np
g = Player(sys.argv[1]); g.play(sys.argv[2]); m = g.m; at = json.load(open(sys.argv[1] + ".json"))["names"]; rows = []
def look(_):
    out = []
    for r, t, lo in ((0x88, 0xA0, 1), (0x8C, 0xA8, 2)):
        if m[0xCA00 + t + 1]:
            per = m[0xCA04 + t] | m[0xCA05 + t] << 8; x = m[0xCA02 + t] | m[0xCA03 + t] << 8; out.append((lo, 1789773 / 16 / (per + 1), 131072 / (2048 - x)))
    if m[0xCAB1] and (m[0xCAB2], m[0xCAB3]) != (255, 7): per = m[0xCA92] | (m[0xCA93] & 7) << 8; x = m[0xCAB2] | m[0xCAB3] << 8; out.append((3, 1789773 / 32 / (per + 1), 65536 / (2048 - x)))
    if m[0xCAB9]: out.append((4, 1, 1))
    rows.append(out)
g.pb.hook_register(0, at["blanking"], look, None); sound = []
for _ in range(int(sys.argv[3])):
    g.pb.tick(1, False); sound.append(np.array(g.pb.sound.ndarray, dtype=np.int16).copy())
heard = collections.Counter(c for r in rows for c, _, _ in r); off = [abs(np.log2(b / a)) * 1200 for r in rows for c, a, b in r if c < 4 and a > 64.5]
notes = {c: len({round(a) for r in rows for k, a, _ in r if k == c}) for c in (1, 2, 3)}
print(f"{len(rows)} updates; channels heard in: {dict(sorted(heard.items()))}; different pitches: {notes}; furthest off: {max(off, default=0):.0f} hundredths of a semitone, middle {np.median(off) if off else 0:.1f}")
s = np.concatenate(sound); print("loudness", round(float(np.abs(s.astype(float) - s.mean()).mean()), 1))
if len(sys.argv) > 4:
    w = wave.open(sys.argv[4], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(g.pb.sound.sample_rate); w.writeframes((np.clip(s.astype(int) * 200, -32000, 32000)).astype("<i2").tobytes()); w.close()
