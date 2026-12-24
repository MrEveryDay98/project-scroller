"""The NES's sound registers played on the Game Boy: the game's own sound program writes them, wapu keeps them at
$CA88-$CA9F, and once in every update cold_sound sets the Game Boy's channels to match.

Two pulse channels, the triangle (as a wave) and noise are translated here, the recorded sounds in samples.py."""
import samples
LENGTH = [10, 254, 20, 2, 40, 4, 80, 6, 160, 8, 60, 10, 14, 12, 26, 14, 12, 16, 24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30]
NOISE = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]
CLOCK = 1789773


def polynomial(period):
    """The Game Boy's noise setting whose speed is nearest."""
    want = CLOCK / period; best = None
    for s in range(14):
        for r in range(8):
            d = abs(524288 / (r or 0.5) / 2 ** (s + 1) / want - 1)
            if best is None or d < best[0]: best = d, s << 4 | r
    return best[1]


def tables():
    decay = [0xF0 | min(7, max(1, round((v + 1) * 64 / 240))) for v in range(16)]
    row = lambda name, v: f"{name}: db " + ",".join(map(str, v)) + "\n"
    wave = [n for n in range(16)] + [15 - n for n in range(16)]
    return (row("snd_lengths", [max(1, v // 2) for v in LENGTH]) + row("snd_decay", decay) + row("snd_noise", [polynomial(p) for p in NOISE])
            + row("snd_wave", [wave[i] << 4 | wave[i + 1] for i in range(0, 32, 2)]))


def pulse(n):
    """Channel 1 or 2. State: +0 frames left, +1 volume last set, +2/+3 pitch last set, +4/+5 period, +6 slide, +7 volume
    register last seen; $CAC1-$CAC4 the periods last seen."""
    r, t, bit = 0x84 + 4 * n, 0xA0 + 8 * (n - 1), n - 1; nr = {1: 0x11, 2: 0x16}[n]; p = f"p{n}_"
    a = lambda k: f"($CA{r + k:02X})"
    st = lambda k: f"($CA{t + k:02X})"
    return f"""
 ld a,($CA9D)
 bit {bit},a
 jp z,{p}mute
 ld a,($CAC0)
 bit {bit},a
 jr z,{p}old
 ld a,{a(2)}
 ld {st(4)},a
 ld a,{a(3)}
 and 7
 ld {st(5)},a
 xor a
 ld {st(6)},a
 ld a,{a(3)}
 call snd_length
 ld {st(0)},a
 jr {p}timer
{p}old: ld a,{a(1)}
 bit 7,a
 jr nz,{p}timer
 ld a,{a(2)}
 ld {st(4)},a
{p}timer: ld a,{a(0)}
 bit 5,a
 jr nz,{p}slide
 ld a,{st(0)}
 and a
 jp z,{p}mute
 dec a
 ld {st(0)},a
{p}slide: ld a,{a(1)}
 bit 7,a
 jr z,{p}even
 and 7
 jr z,{p}even
 ld a,{a(1)}
 swap a
 and 7
 ld b,a
 ld a,{st(6)}
 add a,2
{p}step: cp b
 jr z,{p}kept
 jr c,{p}kept
 sub b
 dec a
 push af
 push bc
 ld a,{st(4)}
 ld l,a
 ld a,{st(5)}
 ld h,a
 ld d,h
 ld e,l
 ld a,{a(1)}
 and 7
{p}shift: srl d
 rr e
 dec a
 jr nz,{p}shift
 ld a,{a(1)}
 bit 3,a
 jr z,{p}down
 ld a,l
 sub e
 ld l,a
 ld a,h
 sbc a,d
 ld h,a
 jr {p}moved
{p}down: add hl,de
{p}moved: ld a,l
 ld {st(4)},a
 ld a,h
 ld {st(5)},a
 pop bc
 pop af
 jr {p}step
{p}kept: ld {st(6)},a
{p}even: ld a,($CAC0)
 bit {bit},a
 jr nz,{p}work
 ld a,{st(7)}
 ld b,a
 ld a,{a(0)}
 cp b
 jr nz,{p}work
 ld a,($CA{0xC1 + 2 * bit:02X})
 ld b,a
 ld a,{st(4)}
 cp b
 jr nz,{p}work
 ld a,($CA{0xC2 + 2 * bit:02X})
 ld b,a
 ld a,{st(5)}
 cp b
 jp z,{p}done
{p}work: ld a,{a(0)}
 ld {st(7)},a
 ld a,{st(4)}
 ld ($CA{0xC1 + 2 * bit:02X}),a
 ld a,{st(5)}
 ld ($CA{0xC2 + 2 * bit:02X}),a
 cp 8
 jr nc,{p}mute
 ld h,a
 and a
 ld a,{st(4)}
 ld l,a
 jr nz,{p}heard
 cp 8
 jr c,{p}mute
{p}heard: call snd_pitch
 ld a,{a(0)}
 call snd_volume
 and a
 jr z,{p}mute
 ld b,a
 ld a,{a(0)}
 and $C0
 ldh ($FF{nr:02X}),a
 ld a,($CAC0)
 bit {bit},a
 jr nz,{p}start
 ld a,{st(1)}
 cp b
 jr nz,{p}start
 ld a,{st(2)}
 cp e
 jr nz,{p}tune
 ld a,{st(3)}
 cp d
 jr z,{p}done
{p}tune: ld a,e
 ld {st(2)},a
 ldh ($FF{nr + 2:02X}),a
 ld a,d
 ld {st(3)},a
 ldh ($FF{nr + 3:02X}),a
 jr {p}done
{p}start: ld a,b
 ld {st(1)},a
 ldh ($FF{nr + 1:02X}),a
 ld a,e
 ld {st(2)},a
 ldh ($FF{nr + 2:02X}),a
 ld a,d
 ld {st(3)},a
 or $80
 ldh ($FF{nr + 3:02X}),a
 jr {p}done
{p}mute: ld a,$FF
 ld ($CA{0xC2 + 2 * bit:02X}),a
 xor a
 ld {st(1)},a
 ldh ($FF{nr + 1:02X}),a
{p}done:
"""


CODE = "cold_sound:" + pulse(1) + pulse(2) + """
 ldh a,($C6)
 and a
 jr nz,tri_done
 ld a,($CA9D)
 bit 2,a
 jr z,tri_mute
 ld a,($CAC0)
 bit 2,a
 jr z,tri_old
 ld a,($CA90)
 and $7F
 srl a
 srl a
 inc a
 ld b,a
 ld a,($CA93)
 call snd_length
 cp b
 jr c,tri_short
 ld a,b
tri_short: ld ($CAB0),a
tri_old: ld a,($CA90)
 and $7F
 jr z,tri_mute
 ld a,($CA90)
 bit 7,a
 jr nz,tri_on
 ld a,($CAB0)
 and a
 jr z,tri_mute
 dec a
 ld ($CAB0),a
tri_on: ld a,($CA92)
 ld l,a
 ld a,($CA93)
 and 7
 ld h,a
 or l
 jr z,tri_mute
 call snd_pitch
 ld a,($CAB1)
 and a
 jr z,tri_start
 ld a,($CAB2)
 cp e
 jr nz,tri_tune
 ld a,($CAB3)
 cp d
 jr z,tri_done
tri_tune: ld a,e
 ld ($CAB2),a
 ldh ($FF1D),a
 ld a,d
 ld ($CAB3),a
 ldh ($FF1E),a
 jr tri_done
tri_start: ld a,1
 ld ($CAB1),a
 ld a,($CAC6)
 and a
 call nz,snd_triangle
 ld a,$80
 ldh ($FF1A),a
 ld a,$20
 ldh ($FF1C),a
 ld a,e
 ld ($CAB2),a
 ldh ($FF1D),a
 ld a,d
 ld ($CAB3),a
 or $80
 ldh ($FF1E),a
 jr tri_done
tri_mute: xor a
 ld ($CAB1),a
 ldh ($FF1C),a
tri_done:
 ld a,($CA9D)
 bit 3,a
 jr z,noi_mute
 ld a,($CAC0)
 bit 3,a
 jr z,noi_old
 ld a,($CA97)
 call snd_length
 ld ($CAB8),a
noi_old: ld a,($CA94)
 bit 5,a
 jr nz,noi_on
 ld a,($CAB8)
 and a
 jr z,noi_mute
 dec a
 ld ($CAB8),a
noi_on: ld a,($CA94)
 call snd_volume
 and a
 jr z,noi_mute
 ld b,a
 ld a,($CA96)
 and 15
 ld hl,snd_noise
 add a,l
 ld l,a
 jr nc,noi_same
 inc h
noi_same: ld c,(hl)
 ld a,($CA96)
 bit 7,a
 jr z,noi_long
 set 3,c
noi_long: ld a,c
 ldh ($FF22),a
 ld a,($CAC0)
 bit 3,a
 jr nz,noi_start
 ld a,($CAB9)
 cp b
 jr z,noi_done
noi_start: ld a,b
 ld ($CAB9),a
 ldh ($FF21),a
 ld a,$80
 ldh ($FF23),a
 jr noi_done
noi_mute: xor a
 ld ($CAB9),a
 ldh ($FF21),a
noi_done: xor a
 ld ($CAC0),a
""" + samples.CONTROL + """
snd_length: rrca
 rrca
 rrca
 and 31
 ld hl,snd_lengths
 add a,l
 ld l,a
 jr nc,sl1
 inc h
sl1: ld a,(hl)
 ret
snd_volume: bit 4,a
 jr z,sv_decay
 and 15
 swap a
 ret
sv_decay: and 15
 ld hl,snd_decay
 add a,l
 ld l,a
 jr nc,sv1
 inc h
sv1: ld a,(hl)
 ret
snd_pitch: inc hl
 ld d,h
 ld e,l
 srl d
 rr e
 srl d
 rr e
 srl d
 rr e
 push de
 add hl,de
 srl d
 rr e
 srl d
 rr e
 add hl,de
 srl d
 rr e
 add hl,de
 pop de
 ld a,h
 cp 8
 jr c,sp_low
 ld hl,$0800
sp_low: xor a
 sub l
 ld e,a
 ld a,8
 sbc a,h
 and 7
 ld d,a
 ret
snd_start: ld a,$80
 ldh ($FF26),a
 ld a,$77
 ldh ($FF24),a
 ld a,$FF
 ldh ($FF25),a
 xor a
 ldh ($FF10),a
 ldh ($FF1A),a
snd_triangle: xor a
 ldh ($FF1A),a
 ld ($CAC6),a
 ld hl,snd_wave
 ld c,$30
ss1: ld a,(hl+)
 ldh (c),a
 inc c
 ld a,c
 cp $40
 jr nz,ss1
 ret
""" + tables()
