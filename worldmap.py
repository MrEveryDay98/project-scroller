"""The maps: pictures of the three parts of the world, two pixels a square, and plans of the palaces, a page of a room four pixels
wide. Both come from the game's own data while building. What of them is shown is up to the player's travels (CODE)."""
import itertools, random
import schemes
from schemes import colour
from nescolors import rgb555

WORLD = 0x505C, 0x664C, 0x9046                          # the squares of each part: runs, a byte each: length and kind
EXITS = {3: 0x1071B, 4: 0x121F8, 5: 0x1471B}           # four ways out of each room: the room * 4 + the page to arrive on
WIDE, HIGH = 64, 75
LOOK = {0: "town", 1: "cave", 2: "palace", 3: "road", 4: "sand", 5: "grass", 6: "wood", 7: "swamp", 8: "grave", 9: "road", 10: "earth", 11: "rock", 12: "sea", 13: "shore", 14: "cave", 15: "rock"}
ORACLE = dict(town=(31, 31, 31), cave=(0, 0, 0), palace=(31, 6, 5), road=(30, 23, 12), sand=(31, 27, 14), grass=(10, 23, 5), wood=(2, 13, 5), swamp=(8, 13, 9), grave=(19, 17, 20), earth=(22, 14, 7),
              rock=(17, 8, 4), sea=(3, 9, 26), shore=(8, 17, 30))


def grid(prg, part):
    at, rows = WORLD[part], []
    for _ in range(HIGH):
        row = []
        while len(row) < WIDE: row += [LOOK[prg[at] & 15]] * ((prg[at] >> 4) + 1); at += 1
        if len(row) != WIDE: raise ValueError("the map of the world is not where it was")
        rows.append(row)
    return rows


def coast(rows):
    """Below its last place the part with the mountains is filler with straight edges that nobody gets to: there the land ends in a coast."""
    plain = next(y for y in range(HIGH) if all(set(r) <= {"rock", "sea"} for r in rows[y:])); wide = rows[plain].index("sea"); R, reach, out = random.Random(7), [], [list(r) for r in rows]
    for x in range(wide): reach.append(max(3, round(9 * (1 - (x / wide) ** 2)) + R.choice((-1, 0, 0, 1))))
    for y in range(plain, HIGH): out[y] = ["rock" if x < wide and y - plain < reach[x] else "sea" for x in range(WIDE)]
    return out


def far(a, b): return sum((x - y) ** 2 * w for x, y, w in zip(ORACLE[a], ORACLE[b], (3, 6, 1)))


# for each part eight sets of looks, chosen by trying many so that the tiles lose as little as possible
SETS = [["sea swamp grass", "road grass sea", "road grass wood", "grass wood rock", "grave sand sea", "sand rock sea", "road rock swamp", "grass rock sand"],
        ["rock palace sea", "wood rock road", "palace rock road", "road sea rock", "road shore rock", "sand rock sea", "wood sea sand", "rock sand grave"],
        ["sand rock shore", "sea shore earth", "rock swamp grass", "rock grave earth", "road grass wood", "rock sea road", "sea wood sand", "rock wood sand"]]


def picture(prg, part):
    """(tiles, 19 rows of 16 (tile, palette), sets of looks); tile 0 is empty"""
    g = (coast if part == 1 else list)(grid(prg, part)) + [["sea"] * WIDE]; blocks = [[tuple(tuple(g[y * 4 + r][x * 4:x * 4 + 4]) for r in range(4)) for x in range(16)] for y in range(19)]
    sets = [["cave"] + s.split() for s in SETS[part]]; tiles = {bytes(16): 0}; out = []
    for row in blocks:
        o = []
        for b in row:
            cost = lambda p: sum(min(far(v, q) for q in p) for r in b for v in r); k = min(range(len(sets)), key=lambda k: cost(sets[k])); data = b""
            for r in b:
                c = [min(range(4), key=lambda q: far(v, sets[k][q])) for v in r]; line = bytes(sum((c[x // 2] >> n & 1) << 7 - x for x in range(8)) for n in (0, 1)); data += line * 2
            o.append((tiles.setdefault(data, len(tiles)), k))
        out.append(o)
    if len(tiles) > 256: raise ValueError("too many tiles for the map")
    return list(tiles), out, sets


def palaces(prg):
    """[(world, {room: (x, y)}, {(room, next room, page, page there)} of the lifts, {rooms next to each other})]: x in pages, y in floors"""
    out = []
    for world, at in EXITS.items():
        ways = [[(prg[at + q * 4 + k] >> 2, prg[at + q * 4 + k] & 3) for k in range(4)] for q in range(63)]
        go = lambda a: [(k, r, p) for k, (r, p) in enumerate(ways[a]) if r != 63 and (r or p)]
        seen = set()
        for first in range(63):
            if first in seen or not go(first): continue
            links, todo, rooms = [], [first], [first]
            while todo:
                a = todo.pop(0)
                for k, r, p in go(a):
                    if k in (1, 2):
                        back = [q for j, s, q in go(r) if s == a and j == 3 - k]; links.append((a, k, r, (back or [p])[0], p))
                    else: links.append((a, k, r, 0, 0))
                    if r not in rooms: rooms.append(r); todo.append(r)
            seen |= set(rooms); out.append((world, *place(rooms, links)))
    return out


def place(rooms, links):
    """Where the rooms go on paper: a lift is as long as it has to be for no two rooms to meet."""
    tree, into = {}, {rooms[0]: None}; todo = [rooms[0]]
    while todo:
        a = todo.pop(0)
        for l in links:
            if l[0] == a and l[2] not in into: into[l[2]] = l; todo.append(l[2])
    order = list(into); lifts = [r for r in order if into[r] and into[r][1] in (1, 2)]; best = None

    def lay(long):
        at = {}
        for r in order:
            l = into[r]
            if not l: at[r] = 0, 0; continue
            a, k, _, here, there = l; x, y = at[a]
            at[r] = (x - 4, y) if k == 0 else (x + 4, y) if k == 3 else (x + here - there, y + (1 if k == 1 else -1) * long.get(r, 1))
        return at

    def cost(at):
        c = 0; by = {}
        for r, (x, y) in at.items(): by.setdefault(y, []).append(x)
        for xs in by.values(): xs.sort(); c += sum(500 for a, b in zip(xs, xs[1:]) if b - a < 4)
        for a, k, r, here, there in links:
            (x, y), (u, v) = at[a], at[r]
            if k in (0, 3): c += 40 * ((u, v) != (x + (4 if k else -4), y))
            else:
                d = (v - y) * (1 if k == 1 else -1); c += 60 * (d < 1) + 40 * (x + here != u + there) + 3 * abs(d - 1)
                for q, (s, t) in at.items(): c += 80 * (min(y, v) < t < max(y, v) and s <= x + here < s + 4)
        ys = [y for _, y in at.values()]; return c + 2 * (max(ys) - min(ys))
    R = random.Random(2); long = {}; now = cost(lay(long)); best = now, dict(long)
    for n in range(3000 if lifts else 0):
        new = dict(best[1])
        for _ in range(R.choice((1, 1, 2, 3))): new[R.choice(lifts)] = R.choice((1, 1, 2, 3, 4))
        c = cost(lay(new))
        if c <= best[0]: best = c, new
    at = lay(best[1]); left, top = min(x for x, _ in at.values()), min(y for _, y in at.values()); at = {r: (x - left, y - top) for r, (x, y) in at.items()}
    lift = {(a, r, h, t) if k == 1 else (r, a, t, h) for a, k, r, h, t in links if k in (1, 2)}; side = {(a, r) if k == 3 else (r, a) for a, k, r, _, _ in links if k in (0, 3)}
    return at, lift, side


# $CBFD the map is up: 1 from the menu, 2 by SELECT, 3 the menu comes back after it. $CADC/$CADD scroll, $CADE/$CADF how far it goes, $CAEC/$CAED
# the player on the map, $CAEE/$CAEF square and $CAF9/$CAFA room last looked at, $CAFB the picture: a part of the world, or 3 for a palace.
# The part with the mountains is shown without the empty sea in its south, so it begins two rows lower. Work memory bank 5 from $D100: what was seen, 38 bytes for each part of the world (a bit for each 4 by 4 squares), 8 for each of
# the palaces' three sets of rooms. In the battery memory from $BA00, 144 bytes a saved game (kept and loaded by pause.py).
SEEN, SIZE = 0xD100, 138
CODE = """
 jp m_draw
 jp m_shades
 jp m_tick
 jp m_close
 jp m_watch
 jp m_keep
 jp m_load
 jp m_clear
m_put: ld c,a
 di
mp_wait: ldh a,($41)
 and 2
 jr nz,mp_wait
 ld a,c
 ld (hl+),a
 ei
 ret
m_cell: push bc
 call m_put
 dec hl
 ld a,1
 ldh ($4F),a
 pop bc
 push bc
 ld a,b
 call m_put
 xor a
 ldh ($4F),a
 pop bc
 ret
m_seen: ldh a,($70)
 ld c,a
 di
 ld a,5
 ldh ($70),a
 ld b,(hl)
 ld a,c
 ldh ($70),a
 ei
 ld a,b
 ret
m_room: ld a,($C736)
 cp $0B
 jr nz,mr_none
 ld a,($C707)
 sub 3
 cp 3
 jr nc,mr_none
 ld hl,m_rooms
 ld bc,64
 and a
mr_world: jr z,mr_found
 add hl,bc
 dec a
 jr mr_world
mr_found: ld a,($C561)
 ld c,a
 add hl,bc
 ld a,(hl)
 cp $FF
 ret
mr_none: ld a,$FF
 cp a
 ret
m_draw: ldh a,($4F)
 push af
 xor a
 ldh ($4F),a
 call m_room
 ld a,3
 jr nz,md_set
 ld a,($C736)
 cp 5
 ld a,($C706)
 jr z,md_part
 ld a,($CE22)
md_part: cp 3
 jr c,md_set
 xor a
md_set: ld ($CAFB),a
 swap a
 add a,$40
 ld b,a
 push bc
 call map_dma
 pop bc
 ld a,1
 ldh ($4F),a
 ld a,b
 add a,8
 ld b,a
 call map_dma
 xor a
 ldh ($4F),a
 ld hl,$8000
 ld de,m_mark
 ld b,96
md_mark: push bc
 di
md_read: ldh a,($41)
 and 2
 jr nz,md_read
 ld c,(hl)
 ei
 ld a,1
 ldh ($4F),a
 push hl
 ld a,l
 add a,$A0
 ld l,a
 ld h,$97
 ld a,c
 call m_put
 pop hl
 xor a
 ldh ($4F),a
 ld a,(de)
 inc de
 call m_put
 pop bc
 dec b
 jr nz,md_mark
 ldh a,($D8)
 ldh ($D7),a
 ld h,a
 ld l,0
 xor a
 ld b,160
md_list: ld (hl+),a
 dec b
 jr nz,md_list
 ld a,($CAFB)
 cp 3
 jr z,md_palace
 call m_world
 jr md_look
md_palace: call m_palace
md_look: ld hl,$CADE
 ld a,($CAEC)
 ld b,88
 call m_middle
 ld ($CADC),a
 ld hl,$CADF
 ld a,($CAED)
 ld b,84
 call m_middle
 ld ($CADD),a
 pop af
 ldh ($4F),a
 ret
m_middle: sub b
 jr nc,mi_near
 xor a
mi_near: and $FE
 cp (hl)
 ret c
 ld a,(hl)
 ret
m_world: xor a
 ld ($CADE),a
 ld a,8
 ld ($CADF),a
 ld hl,$C073
 ld a,($C736)
 cp 5
 jr z,mw_here
 ld hl,$CE24
mw_here: ld a,(hl+)
 sub 30
 cp 75
 jr c,mw_in
 xor a
mw_in: add a,a
 add a,13
 ld ($CAED),a
 ld a,(hl)
 and 63
 add a,a
 add a,21
 ld ($CAEC),a
 ld a,($CAFB)
 dec a
 jr nz,mw_tall
 ld ($CADF),a
 ld a,($CAED)
 add a,16
 ld ($CAED),a
mw_tall: ld a,($CAFB)
 ld bc,608
 ld de,m_parts
 ld hl,0
 and a
mw_table: jr z,mw_begin
 add hl,bc
 dec a
 jr mw_table
mw_begin: add hl,de
 ld d,h
 ld e,l
 ld hl,$9C00
 ld b,0
mw_row: push bc
 ld a,($CAFB)
 dec a
 ld a,b
 jr nz,mw_plain
 sub 2
 cp 14
 jr c,mw_plain
 ld c,20
mw_blank: push bc
 ld b,0
 xor a
 call m_cell
 pop bc
 dec c
 jr nz,mw_blank
 jr mw_end
mw_plain: call mw_bits
 ld b,0
 xor a
 call m_cell
 xor a
 call m_cell
 ld c,16
mw_one: push bc
 ld a,($CAFC)
 rrca
 ld ($CAFC),a
 jr c,mw_shown
 ld b,0
 xor a
 jr mw_put
mw_shown: inc de
 ld a,(de)
 ld b,a
 dec de
 ld a,(de)
mw_put: call m_cell
 inc de
 inc de
 pop bc
 dec c
 ld a,c
 cp 8
 jr nz,mw_same
 ld a,($CAFD)
 ld ($CAFC),a
mw_same: ld a,c
 and a
 jr nz,mw_one
 ld b,0
 xor a
 call m_cell
 xor a
 call m_cell
mw_end: ld a,l
 add a,12
 ld l,a
 jr nc,mw_page
 inc h
mw_page: pop bc
 inc b
 ld a,b
 cp 19
 jr nz,mw_row
 ret
mw_bits: push hl
 add a,a
 ld c,a
 ld a,($CAFB)
 call m_part
 ld b,0
 add hl,bc
 call m_seen
 ld ($CAFC),a
 inc hl
 call m_seen
 ld ($CAFD),a
 pop hl
 ret
m_part: ld l,a
 add a,a
 ld h,a
 add a,a
 add a,a
 add a,a
 add a,a
 add a,h
 add a,h
 add a,h
 add a,h
 sub h
 ld h,$D1
 ld l,a
 ret
m_palace: ld hl,$9C00
 ld b,4
 ld c,0
mq_clear: push bc
 push hl
 xor a
 ld b,a
 call m_cell
 pop hl
 inc hl
 pop bc
 dec c
 jr nz,mq_clear
 dec b
 jr nz,mq_clear
 call m_room
 add a,a
 ld e,a
 ld d,0
 ld hl,m_plans
 add hl,de
 ld a,(hl+)
 ld d,(hl)
 ld e,a
 ld a,(de)
 inc de
 ld ($CADE),a
 ld a,(de)
 inc de
 ld ($CADF),a
 ld a,(de)
 inc de
 ld b,a
mq_room: push bc
 ld a,(de)
 inc de
 ld b,a
 call mq_place
 ld a,b
 call m_been
 jr z,mq_unseen
 ld a,($C561)
 cp b
 ld b,0
 jr nz,mq_other
 call mq_mark
 ld b,1
mq_other: ld a,(de)
 inc de
 call m_cell
 ld a,(de)
 inc de
 call m_cell
 jr mq_next
mq_unseen: inc de
 inc de
mq_next: pop bc
 dec b
 jr nz,mq_room
 ld a,(de)
 inc de
 ld b,a
mq_lift: push bc
 ld a,(de)
 inc de
 call m_been
 push af
 ld a,(de)
 inc de
 call m_been
 pop bc
 jr nz,mq_way
 bit 7,c
 jr z,mq_way
 inc de
 inc de
 inc de
 jr mq_after
mq_way: call mq_place
 ld a,(de)
 inc de
 ld b,0
 call m_cell
mq_after: pop bc
 dec b
 jr nz,mq_lift
 call mq_place
 ld a,(de)
 inc de
 ld b,a
mq_word: push bc
 ld a,(de)
 inc de
 ld b,0
 call m_cell
 pop bc
 dec b
 jr nz,mq_word
 ret
mq_place: ld a,(de)
 inc de
 ld l,a
 ld a,(de)
 inc de
 add a,$9C
 ld h,a
 ret
mq_mark: ld a,l
 and 31
 add a,a
 ld c,a
 ld a,($C03B)
 and 3
 add a,c
 add a,a
 add a,a
 add a,6
 ld ($CAEC),a
 ld a,h
 and 3
 ld c,a
 ld a,l
 rlca
 rlca
 rlca
 and 7
 ld b,a
 ld a,c
 add a,a
 add a,a
 add a,a
 or b
 add a,a
 add a,a
 add a,a
 add a,16
 ld ($CAED),a
 ret
m_been: push bc
 push hl
 ld b,a
 call m_bit
 call mb_room
 push bc
 call m_seen
 pop bc
 and c
 pop hl
 pop bc
 ret
mb_room: ld a,b
 rrca
 rrca
 rrca
 and 7
 ld l,a
 ld a,($C707)
 sub 3
 add a,a
 add a,a
 add a,a
 add a,l
 add a,114
 ld l,a
 ld h,$D1
 ret
m_bit: and 7
 ld c,1
mb_more: and a
 ret z
 sla c
 dec a
 jr mb_more
m_mark_it: ldh a,($70)
 ld b,a
 di
 ld a,5
 ldh ($70),a
 ld a,(hl)
 or c
 ld (hl),a
 ld a,b
 ldh ($70),a
 ei
 ret
m_watch: ldh a,($A1)
 and a
 ret nz
 ld a,($C736)
 cp 5
 jr z,wa_map
 cp $0B
 ret nz
 ld a,($C707)
 cp 3
 ret c
 ld b,a
 ld hl,$CAFA
 ld a,(hl)
 ld (hl),b
 dec hl
 cp b
 ld a,($C561)
 jr nz,wa_new
 cp (hl)
 ret z
wa_new: ld (hl),a
 cp 63
 ret nc
 ld b,a
 call m_bit
 call mb_room
 jr m_mark_it
wa_map: ld a,($CE34)
 cp 5
 ret nz
 ld hl,$CAEE
 ld a,($C073)
 cp (hl)
 jr nz,wa_moved
 inc hl
 ld a,($C074)
 cp (hl)
 ret z
wa_moved: ld hl,$CAEE
 ld a,($C073)
 ld (hl+),a
 ld a,($C074)
 ld (hl),a
 ld a,($C706)
 cp 3
 ret nc
 ld a,($C073)
 sub 34
 ld d,a
 ld b,3
wa_row: push bc
 ld a,d
 cp 75
 jr nc,wa_off
 ld a,($C074)
 sub 4
 ld e,a
 ld b,3
wa_one: push bc
 ld a,e
 cp 64
 jr nc,wa_out
 rrca
 rrca
 and 15
 push af
 call m_bit
 pop af
 rrca
 rrca
 rrca
 and 1
 ld b,a
 ld a,d
 rrca
 and $FE
 and $3E
 add a,b
 ld b,a
 ld a,($C706)
 call m_part
 ld a,l
 add a,b
 ld l,a
 call m_mark_it
wa_out: pop bc
 ld a,e
 add a,4
 ld e,a
 dec b
 jr nz,wa_one
wa_off: pop bc
 ld a,d
 add a,4
 ld d,a
 dec b
 jr nz,wa_row
 ld d,0
 ret
m_shades: ld b,a
 and a
 jr z,ms_open
 ldh a,($D7)
 ld h,a
 ld l,0
 ld c,10
ms_hide: ld (hl),0
 inc l
 inc l
 inc l
 inc l
 dec c
 jr nz,ms_hide
ms_open:
 ld a,(SCHEME)
 ld c,0
 sub 3
 jr c,ms_known
 cp 2
 jr nc,ms_known
 inc a
 ld c,a
ms_known: ld a,c
 push af
 add a,a
 add a,a
 ld c,a
 ld a,($CAFB)
 add a,c
 ld c,a
 add a,a
 add a,a
 add a,c
 add a,b
 ld l,a
 ld h,0
 add hl,hl
 add hl,hl
 add hl,hl
 add hl,hl
 add hl,hl
 add hl,hl
 ld de,m_colours
 add hl,de
 ld d,0
 ld a,$80
 ldh ($68),a
 ld b,64
ms_1: ld a,(hl+)
 ld c,a
 di
ms_2: ldh a,($41)
 and 2
 jr nz,ms_2
 ld a,c
 ldh ($69),a
 ei
 dec b
 jr nz,ms_1
 ld a,$82
 ldh ($6A),a
 pop af
 rrca
 rrca
 rrca
 ld l,a
 ld h,0
 ld de,m_figure
 add hl,de
 ld d,0
 ld b,30
ms_3: ld a,(hl+)
 ld c,a
 di
ms_4: ldh a,($41)
 and 2
 jr nz,ms_4
 ld a,c
 ldh ($6B),a
 ei
 dec b
 jr nz,ms_3
 ret
m_tick: ld a,($CBF8)
 ld b,a
 ld hl,$CADC
 bit 0,b
 call nz,mt_on
 bit 1,b
 call nz,mt_back
 inc hl
 bit 2,b
 call nz,mt_on
 bit 3,b
 call nz,mt_back
 ldh a,($D7)
 ld h,a
 ld l,0
 ld a,($CBF1)
 and 31
 cp 22
 ld a,0
 jr nc,mt_show
 ld a,($CADD)
 ld b,a
 ld a,($CAED)
 sub b
 jr nc,mt_show
 xor a
mt_show: ld (hl+),a
 ld a,($CADC)
 ld b,a
 ld a,($CAEC)
 sub b
 jr nc,mt_place
 xor a
mt_place: ld (hl+),a
 xor a
 ld (hl+),a
 ld (hl+),a
 ld a,($CAFB)
 cp 3
 ret z
 add a,a
 ld e,a
 ld d,0
 push hl
 ld hl,m_points
 add hl,de
 ld a,(hl+)
 ld d,(hl)
 ld e,a
 pop hl
 ld a,(de)
 inc de
 ld b,a
mt_point: push bc
 ld c,1
 ld a,(de)
 inc de
 and a
 jr z,mt_known
 push hl
 ld l,a
 ld h,$AA
 ld a,(hl)
 pop hl
 and $7F
 ld c,a
mt_known: ld a,(de)
 inc de
 push hl
 push bc
 ld b,a
 ld a,($CAFB)
 call m_part
 ld a,l
 add a,b
 ld l,a
 call m_seen
 pop bc
 pop hl
 ld b,a
 ld a,(de)
 inc de
 and b
 jr z,mt_unknown
 ld a,c
 and a
 jr z,mt_unknown
 ld a,($CADD)
 ld b,a
 ld a,(de)
 inc de
 sub b
 ld (hl+),a
 ld a,(de)
 inc de
 ld (hl+),a
 ld a,(de)
 inc de
 ld (hl+),a
 ld a,($CBF1)
 bit 4,a
 ld a,(de)
 jr z,mt_flash
 ld a,3
mt_flash: ld (hl+),a
 inc de
 jr mt_next
mt_unknown: ld (hl),0
 ld bc,4
 add hl,bc
 inc de
 inc de
 inc de
 inc de
mt_next: pop bc
 dec b
 jr nz,mt_point
 ld d,0
 ret
mt_on: push hl
 ld a,(hl)
 inc hl
 inc hl
 cp (hl)
 pop hl
 ret nc
 inc (hl)
 inc (hl)
 ret
mt_back: ld a,(hl)
 and a
 ret z
 dec (hl)
 dec (hl)
 ret
m_close: ldh a,($D7)
 ld h,a
 xor 1
 ldh ($D7),a
 xor a
 ld l,a
 ld (hl),a
 ldh a,($4F)
 push af
 ld hl,$97A0
 ld de,$8000
 ld b,96
mc_one: ld a,1
 ldh ($4F),a
 di
mc_read: ldh a,($41)
 and 2
 jr nz,mc_read
 ld c,(hl)
 ei
 inc hl
 xor a
 ldh ($4F),a
 push hl
 ld h,d
 ld l,e
 ld a,c
 call m_put
 inc e
 pop hl
 dec b
 jr nz,mc_one
 pop af
 ldh ($4F),a
 ld d,0
 ret
m_slot: ld c,a
 add a,a
 add a,a
 add a,a
 add a,c
 swap a
 and $F0
 ld e,a
 ld d,$BA
 ld a,c
 cp 2
 jr c,mo_first
 inc d
mo_first: ld hl,$D100
 ld b,138
 ldh a,($70)
 ld c,a
 di
 ld a,5
 ldh ($70),a
 ret
m_keep: call m_slot
mk_one: ld a,(hl+)
 ld (de),a
 inc de
 dec b
 jr nz,mk_one
m_end: ld a,c
 ldh ($70),a
 ei
 ld d,0
 ld a,$FF
 ld ($CAEE),a
 ld ($CAF9),a
 ret
m_load: call m_slot
ml_one: ld a,(de)
 ld (hl+),a
 inc de
 dec b
 jr nz,ml_one
 jr m_end
m_clear: xor a
 call m_slot
 xor a
mx_one: ld (hl+),a
 dec b
 jr nz,mx_one
 jr m_end
"""


MARKS = ["00222000 02111200 21133120 21333312 21333312 02133120 00211200 00022000",                      # the player
         "00022000 00233200 02333320 23333332 02111120 02122120 02222220 00000000",                      # a town
         "00222200 02333320 23333332 02222220 02322320 02322320 23333332 22222222"]                      # a palace
HIDDEN = {2: [("town", 0x51, 0x3D, 49), ("palace", 0x66, 0x2D, 53)]}                                    # not on the map until found; the number of their place


def places(prg, part):
    """The towns and palaces of a part: how many, and for each the place that has to be found (0 for none), where it is among the seen
    squares, its place as a sprite, tile and palette"""
    found = []
    for y, row in enumerate(grid(prg, part)):
        for x, v in enumerate(row):
            if v not in ("town", "palace"): continue
            near = next((f for f in found if f[0] == v and f[2] == x and y + 30 - f[1] <= 2), None)       # one town has two squares, on both sides of a river
            if near: found[found.index(near)] = v, (near[1] + y + 30) // 2, x, 0
            else: found.append((v, y + 30, x, 0))
    out = bytearray(); found += HIDDEN.get(part, [])
    for v, y, x, number in found:
        r = y - 30; out += bytes([number, (r >> 2) * 2 + (x >> 5), 1 << (x >> 2 & 7), r * 2 + 13 + 16 * (part == 1), x * 2 + 21, 4 if v == "palace" else 2, 2 if v == "palace" else 1])
    return bytes([len(found)]) + bytes(out)


def source(prg, chr_, scheme):
    """(code of the bank, 16 KB of tiles)"""
    db = lambda n, d: f"{n}:\n" + "\n".join("db " + ",".join(map(str, d[i:i + 16])) for i in range(0, len(d), 16))
    pics, parts, looks = bytearray(0x4000), bytearray(), []
    for part in range(3):
        tiles, rows, sets = picture(prg, part)
        if len(tiles) > 250: raise ValueError("too many tiles for the map")
        pics[part * 0x1000:part * 0x1000 + 16 * len(tiles)] = b"".join(tiles); looks.append([[ORACLE[n] for n in s] for s in sets])
        for row in rows:
            for t, p in row: parts += bytes([t & 127, p | (t >> 7) << 3])
    bg = lambda t: chr_[8 * 0x2000 + 0x1000 + t * 16:][:16]; both = lambda a: bytes(a[y // 2 + (y & 1) * 8] for y in range(16))
    draw = lambda rows: b"".join(bytes(sum((int(c) >> n & 1) << 7 - x for x, c in enumerate(r)) for n in (0, 1)) for r in rows)
    wall, mid = "11111111", ["12222222"] * 6; way = ["12222222"] + ["22222222"] * 4 + ["12222222"]; turn = lambda rows: [r[::-1] for r in rows]; lift = lambda s: [s] * 8
    own = [bytes(16)] + [draw(r) for r in ([wall] + mid + [wall], [wall] + way + [wall], turn([wall] + mid + [wall]), turn([wall] + way + [wall]), lift("03300000"), lift("00000330"), lift("03300330"))]
    letters = " ACEGLPRT123456"; code = {c: len(own) + n for n, c in enumerate(letters)}; own += [bytes(16)] + [both(bg(0xDA + ord(c) - 65 if c.isalpha() else 0xD0 + int(c))) for c in letters[1:]]
    pics[0x3000:0x3000 + 16 * len(own)] = b"".join(own)
    looks.append([[(0, 0, 0), (31, 31, 31), (5, 10, 27), (28, 17, 5)], [(0, 0, 0), (31, 31, 31), (30, 20, 5), (28, 17, 5)]] + [[(0, 0, 0)] * 4] * 6)
    rooms, plans, order = bytearray(b"\xFF" * 192), [], [1, 2, 5, 3, 4, 6, 7]
    for n, (world, at, lifts, side) in enumerate(palaces(prg)):
        left = lambda r: at[r][0] // 2 + (at[r][0] & 1); wide, floors = max(map(left, at)) + 2, max(y for _, y in at.values()) + 1; big = wide > 20 or floors * 2 > 16; x0, y0 = (2, 3) if big else ((20 - wide) // 2, 2 + (17 - floors * 2) // 2)
        cell = lambda x, y: (y0 + y) * 32 + x0 + x; out = bytearray([max(0, (wide + 4 - 20) * 8) & 0xFE if big else 0, max(0, (floors * 2 + 4 - 18) * 8) if big else 0, len(at)]); full = set(); first = min(at)
        if x0 + wide > 32 or y0 + floors * 2 > 32: raise ValueError("a palace is too big for its map")
        for r, (_, y) in sorted(at.items()):
            rooms[(world - 3) * 64 + r] = n; c = cell(left(r), y * 2); full |= {c, c + 1}
            out += bytes([r]) + c.to_bytes(2, "little") + bytes([2 if r == first or any(b == r for _, b in side) else 1, 4 if any(a == r for a, _ in side) else 3])
        ways = {}
        for a, b, p, _ in sorted(lifts):
            x = left(a) * 2 + p
            for y in range(at[a][1] * 2 + 1, at[b][1] * 2):
                c = cell(x // 2, y)
                if c not in full: k = ways.setdefault(c, [a, b, 0]); k[2] |= 1 << (x & 1)
        if len(ways) > 255: raise ValueError("too many lifts")
        out.append(len(ways))
        for c, (a, b, k) in sorted(ways.items()): out += bytes([a, b]) + c.to_bytes(2, "little") + bytes([4 + k])
        name = "GREAT PALACE" if order[n] == 7 else f"PALACE {order[n]}"; out += ((1 if not big else 1) * 32 + (20 - len(name)) // 2).to_bytes(2, "little") + bytes([len(name)] + [code[c] for c in name]); plans.append(bytes(out))
    grey = lambda c, stops: (lambda y: tuple(round(p + (q - p) * (y - min(int(y), len(stops) - 2))) for p, q in zip(stops[min(int(y), len(stops) - 2)], stops[min(int(y), len(stops) - 2) + 1])))((.3 * c[0] + .59 * c[1] + .11 * c[2]) / 31 * (len(stops) - 1))
    schemes_ = [lambda c: c, lambda c: grey(c, [(1, 5, 2), (5, 11, 5), (15, 20, 3), (23, 28, 9)]), lambda c: grey(c, [(0, 0, 0), (31, 31, 31)])]
    pack = lambda c: (c[0] | c[1] << 5 | c[2] << 10).to_bytes(2, "little")
    colours = b"".join(pack(tuple(v * (4 - dark) // 4 for v in f(c))) for f in schemes_ for look in looks for dark in range(5) for s in look for c in s)
    mark = b"".join(draw(rows.split()) + bytes(16) for rows in MARKS)
    figures = [(31, 31, 31), (0, 0, 0), (31, 5, 4)], [(31, 31, 31), (0, 0, 0), (31, 31, 0)], [(31, 31, 31), (0, 0, 0), (31, 7, 30)], [(31, 31, 31), (0, 0, 0), (31, 31, 31)]        # the player, towns, palaces, a flash
    figures = b"".join(b"".join(b"\0\0" * (n > 0) + b"".join(pack(f(c)) for c in s) for n, s in enumerate(figures)).ljust(32, b"\0") for f in schemes_)
    data = [db("m_rooms", rooms), "m_plans:\n" + "\n".join(f"dw m_plan{n}" for n in range(len(plans)))] + [db(f"m_plan{n}", p) for n, p in enumerate(plans)] + [db("m_parts", parts), db("m_colours", colours), db("m_mark", mark), db("m_figure", figures)] + ["m_points: dw " + ",".join(f"m_points{n}" for n in range(3))] + [db(f"m_points{n}", places(prg, n)) for n in range(3)]
    import re
    return re.sub(r"\bjr\b", "jp", CODE).replace("SCHEME", str(scheme)) + "\n" + "\n".join(data), bytes(pics)
