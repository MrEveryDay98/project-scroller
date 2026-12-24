"""Moving water and lava, colours of their own for some figures, and a fade when a place appears.

The code sits in the bank of the pause menu (pause.py). flair at $4015 runs at the end of every update; flair_colours is part
of pause_colours. Only the schemes ORACLE and DX have these things (the fade is for all): the others keep to the NES.

The waves and the lava are shapes made here, not the game's. The game changes the graphics bank to make its water flicker; the lists of
tiles that differ (link.py) have the water and lava last, so that they can be left out while $CE37 is 5.

$CE35 updates left of the fade (runtime.py), $CE37 tiles left out, $CE38 picture of the water shown, $FF: write all,
$CE39 updates on the map, $CE58 to $CED7 for each pair of sprite tiles the change of colours, $CED8 to $CEF7 four more palettes for
sprites, $CEFB graphics bank that $CE58 is for, plus one."""
import math
import schemes

WATER = ["........", ".##.....", "#..#....", "......o.", "........", ".....##.", ".o......", "........"]      # # crest, o dark speck
LAVA = ["................", "..##............", ".#**#....oo.....", ".#**#...oooo....", "..##.....oo.....", "............##..", "..oo.......#**#.", ".oooo......#**#.",
        "..oo........##..", "................", "......##........", ".....#**#....oo.", ".....#**#...oooo", "......##.....oo.", ".oo.............", "................"]
# more palettes for sprites: pink, gold, fire, steel
FIGURES = [((29, 4, 13), (31, 18, 23), (31, 31, 31)), ((16, 6, 2), (31, 21, 3), (31, 31, 20)), ((29, 6, 1), (31, 20, 2), (31, 31, 17)), ((5, 8, 18), (13, 20, 28), (31, 31, 31))]
# pairs of sprite tiles that every side view has: which of these palettes (4 to 7). Only where the second usual palette was meant; ANY: always
PINK, GOLD, FIRE, STEEL = 4, 5, 6, 7
LOOKS = {0x68: PINK, 0x6A: PINK, 0x66: GOLD, 0x72: GOLD, 0x8C: FIRE, 0x8E: GOLD, 0x90: GOLD, 0x94: GOLD, 0x9A: GOLD, 0x76: GOLD,
         0x52: FIRE, 0x84: FIRE, 0x86: FIRE, 0xB6: FIRE, 0xB8: FIRE, 0x92: STEEL, 0x96: STEEL, 0x98: STEEL, 0xAC: STEEL}
ANY = {0x52}

CODE = """
flair: ldh a,($A0)
 inc a
 ld hl,$CEFB
 cp (hl)
 jr z,fl_water
 ld (hl),a
 dec a
 ld e,a
 ld d,0
 ld hl,look_banks
 add hl,de
 ld c,(hl)
 ld a,(SCHEME)
 cp 2
 jr c,fl_own
 ld c,0
fl_own: ld hl,figure_looks
 ld de,$CE58
 ld b,128
fl_look: ld a,(hl+)
 and c
 ld (de),a
 inc e
 dec b
 jr nz,fl_look
fl_water: ld a,(SCHEME)
 cp 2
 ret nc
 ld a,($CE34)
 and a
 jr z,fl_still
 ldh a,($A0)
 cp 8
 jr z,fl_moves
 cp 13
 jr nc,fl_moves
fl_still: xor a
 ld ($CE37),a
 dec a
 ld ($CE38),a
 ret
fl_moves: ld a,5
 ld ($CE37),a
 ld hl,$CE39
 inc (hl)
 ld a,(hl)
 rrca
 rrca
 rrca
 and 7
 ld b,a
 ld hl,$CE38
 ld a,(hl)
 cp b
 jr z,fl_crawl
 ld (hl),b
 cp $FF
 push af
 ld a,b
 swap a
 ld e,a
 ld d,0
 ld hl,waves
 add hl,de
 ld de,WATER_AT
 ld b,8
 call fl_write
 pop af
 jr z,fl_lava
fl_crawl: ld a,($CE39)
 and 15
 cp 4
 ret nz
fl_lava: ld a,($CE39)
 add a,12
 swap a
 and 15
 add a,a
 ld e,a
 ld d,0
 ld hl,lava
 add hl,de
 push hl
 ld de,LAVA_AT
 ld b,16
 call fl_write
 pop hl
 ld de,64
 add hl,de
 ld de,LAVA_AT+32
 ld b,16
fl_write: ld a,1
 ldh ($4F),a
fw1: ld a,(hl+)
 ld c,a
 di
fw2: ldh a,($41)
 and 2
 jr nz,fw2
 ld a,c
 ld (de),a
 inc e
 ld a,(hl+)
 ld (de),a
 ei
 inc de
 dec b
 jr nz,fw1
 xor a
 ldh ($4F),a
 ret
flair_colours: ld a,(SCHEME)
 cp 2
 jr nc,fc_plain
 swap a
 add a,a
 ld e,a
 ld d,0
 ld hl,$CA15
 ld a,(hl+)
 cp $16
 jr nz,fc_plain
 ld a,(hl+)
 cp $27
 jr nz,fc_plain
 ld a,(hl)
 cp $30
 jr nz,fc_plain
 ld hl,figure_colours
 add hl,de
 ld de,$CED8
 ld b,32
 jp pc_copy
fc_plain: ld de,$CED8
 ld c,4
fc_p1: ld hl,$CA48
 ld b,8
 call pc_copy
 dec c
 jr nz,fc_p1
 ret
"""


def tile(rows, codes): return b"".join(bytes(sum((codes[c] >> bit & 1) << 7 - x for x, c in enumerate(r)) for bit in (0, 1)) for r in rows)


def waves():
    """Eight pictures: each row drifts to the left, and sways a little against its neighbours."""
    out = b""
    for n in range(8):
        rows = []
        for y, r in enumerate(WATER): k = (n + round(0.8 * math.sin((n + y) * math.pi / 4))) % 8; rows.append(r[k:] + r[:k])
        out += tile(rows, {".": 3, "#": 1, "o": 0})
    return out


def lava():
    """Two strips of 8 by 32: 16 rows, twice; a picture starts one row further down than the one before."""
    return b"".join(tile([r[x:x + 8] for r in LAVA + LAVA], {".": 3, "#": 2, "*": 1, "o": 0}) for x in (0, 8))


def data(chr_, squares):
    """The code's tables, and the places in video memory of the water and lava."""
    look = bytearray(128)
    for t, p in LOOKS.items(): look[t >> 1] = 8 | p if t in ANY else (p ^ 1) << 4 | 1
    side = 4 * 0x2000; same = lambda b: all(chr_[b * 0x2000 + (t & 0xFE) * 16:][:32] == chr_[side + (t & 0xFE) * 16:][:32] for t in LOOKS)
    water = {t for t, p in squares if p & 7 == 6}; hot = sorted(t for t, p in squares if p & 7 == 7)
    if len(water) != 1 or len(hot) != 4 or hot[3] - hot[0] != 3 or hot[0] >= 0x100: raise ValueError("the water and lava of the map are not where they were expected")
    pink = b"".join(schemes.pack([(0, 0, 0)] + [schemes.deep(c) if s == "ORACLE" and c != (31, 31, 31) else c for c in p]) for s in ("ORACLE", "DX") for p in FIGURES)
    tables = {"look_banks": bytes(255 if same(b) else 0 for b in range(16)), "figure_looks": bytes(look), "figure_colours": pink, "waves": waves(), "lava": lava()}
    at = lambda t: 0x8000 + t * 16
    return tables, {"WATER_AT": at(*water), "LAVA_AT": at(hot[0])}


ON_MAP = {8, 13, 14, 15}                                              # the graphics banks that the map goes through


def moving(squares): return sorted(256 + t for t, p in squares if p & 7 in (6, 7))          # numbers among a bank's 512 tiles
