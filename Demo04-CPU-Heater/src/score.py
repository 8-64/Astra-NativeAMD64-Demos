"""CPU HEATER / Tempering • 128 BPM, 32 bars, 60 seconds.

The synth inherits ABYSS FM's 16-lane phase, envelope and glide engine.
A separate valve-style overdrive bus distorts power chords before the room
and sidechain. The renderer consumes signed, interleaved stereo PCM.
"""
from math import exp, pi
from random import Random
from struct import pack

RATE = 48000
BEAT = 22500
BAR = BEAT * 4
STEP = BEAT // 4
FRAMES = BAR * 32
WAVE = 16384

# Runtime builds 0 sine, 1 pitch-swept drum and 2..4 filtered noise.
# The numbered spectra below are overtone amplitudes, never PCM samples.
SPECTRA = [
    # 5: raw guitar. Piecewise comb response of the two pickups.
    [((1 if h%2 else .46) - (.42 if h%5 == 0 else 0)) *
     (.77 + .64*exp(-((h-24)/11)**2)) / h**.72 for h in range(1,89)],
    # 6: muted low strings with a strong third and fifth harmonic.
    [.68,.33,.79,.37,.61,.16,.29,.12,.19,.15,.22,.07,.17,.04,.13]
    + [2.4/h for h in range(16, 54)],
    # 7: sub, 8: tearing mid-bass.
    [1,.28,.18,.11,.08,.04,.035],
    [.76,.35,.47,-.15,.42,.3,.34,.28,.2,.11,.19,-.23,.14,.12,.05],
    # 9: broad saw, 10: hollow lead, 11: filtered pad.
    [1/h**.9 for h in range(1,17)],
    [1,.23,.49,.11,.36,-.16,.19,-.11,.087,.032,.066,.054,.045,.02],
    [1,-.12,.28,.1,-.087,.058,.07,.035,.038,.05],
    # 12: hammer attack, 13: overblown octave.
    [.26,.31,.16,.52,.06,.24,.14,-.27,.09,.13,.09,.07],
    [.63,1,.4,.24,.26,.18,.09,.11,.05,.04,.052],
]


def saturate(p, drive, level, loop):
    """Stereo eight-frame group. X / sqrt(1 + X*X) with bounded peak."""
    p.hex('bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('b9'); p.u32(FRAMES // 8)
    p.hex('c4 e2 7d 18 25'); p.rel('mus_one')
    p.hex('c4 e2 7d 18 2d'); p.rel(drive)
    p.hex('c4 e2 7d 18 35'); p.rel(level)
    p.label(loop)
    p.hex('c5 d4 59 07 c5 d4 59 0b c5 fc 59 d0 c5 f4 59 d9')
    p.hex('c5 ec 58 d4 c5 e4 58 dc c5 fc 52 d2 c5 fc 52 db')
    p.hex('c5 fc 59 c2 c5 f4 59 cb c5 fc 59 c6 c5 f4 59 ce')


def score(p):
    # Synth entry. RBX and R12 saved, R12 keeps the stereo destination.
    p.align(16)
    p.label('synth')
    p.hex('53 41 54 48 83 ec 08 49 89 fc')
    p.bss('mus_bank', (5 + len(SPECTRA)) * WAVE * 4)
    for ch in ('l', 'r'):
        p.bss('mus_pad_' + ch, 32768 * 4)
        p.bss('mus_' + ch, FRAMES * 4)
    p.hex('31 c0 bf'); p.ptr('mus_l')
    p.hex('b9'); p.u32(FRAMES * 2 + 32768)
    p.hex('f3 ab bf'); p.ptr('mus_bank')
    p.hex('b9'); p.u32((5 + len(SPECTRA)) * WAVE)
    p.hex('f3 ab bf'); p.ptr('mus_bank')

    # Sine and three colours of noise. x87 sine only runs at bank setup.
    p.hex('bb ed 5e de c0 31 c9 0f 57 c0 0f 57 d2')
    p.hex('0f 57 e4 0f 57 ed')
    p.label('mus_source')
    p.hex('89 4c 24 fc db 44 24 fc d8 0d'); p.rel('mus_angle')
    p.hex('d9 fe d9 1c 8f 69 db 0d 66 19 00 81 c3 5f f3 6e 3c')
    p.hex('f3 0f 2a cb f3 0f 59 0d'); p.rel('mus_scale')
    # Two-tap smoothed snare noise and a four-tap band-pass for hats.
    p.hex('0f 28 d8 f3 0f 58 d9 0f 28 f3 f3 0f 59 35'); p.rel('mus_smooth')
    p.hex('f3 0f 11 b4 8f 00 00 02 00 0f 28 f4 f3 0f 5c f3')
    p.hex('f3 0f 11 b4 8f 00 00 03 00 0f 28 e5 0f 28 eb')
    p.hex('0f 28 c1 f3 0f 5c ca')
    p.hex('f3 0f 59 0d'); p.rel('mus_air')
    p.hex('f3 0f 58 d1 f3 0f 11 94 8f 00 00 04 00')
    p.hex('ff c1 81 f9 00 40 00 00 0f 85'); p.rel('mus_source')

    # Kick pitch = sub + sharp click + falling shell. Q0.32 phase.
    p.hex('31 c9 31 d2 f3 0f 10 1d'); p.rel('mus_click')
    p.hex('f3 0f 10 25'); p.rel('mus_drop')
    p.label('mus_kick')
    p.hex('89 d0 c1 e8 12 f3 0f 10 04 87 f3 0f 11 84 8f 00 00 01 00')
    p.hex('0f 28 c3 f3 0f 58 c4 f3 0f 2d c0 01 c2 81 c2')
    p.u32(round(49.0 * 2**32 / RATE))
    p.hex('f3 0f 59 1d'); p.rel('mus_clickdec')
    p.hex('f3 0f 59 25'); p.rel('mus_dropdec')
    p.hex('ff c1 81 f9 00 40 00 00 0f 85'); p.rel('mus_kick')

    # Sum partials, wrapping the phase at one table length.
    p.hex('be'); p.ptr('mus_partials')
    p.label('mus_nextpartial')
    p.hex('8b 1e 85 db 0f 84'); p.rel('mus_compose')
    p.hex('f3 0f 10 4e 04 8b 46 08 31 c9 31 d2')
    p.label('mus_partial')
    p.hex('f3 0f 10 04 97 f3 0f 59 c1 f3 0f 58 04 88 f3 0f 11 04 88')
    p.hex('01 da 81 e2 ff 3f 00 00 ff c1 81 f9 00 40 00 00 0f 85'); p.rel('mus_partial')
    p.hex('48 83 c6 0c e9'); p.rel('mus_nextpartial')

    p.label('mus_compose')
    p.hex('be'); p.ptr('mus_song')
    p.hex('e8'); p.rel('mus_mix')
    saturate(p, 'mus_preamp', 'mus_cabinet', 'mus_clip')
    p.hex('c5 fc 11 07 c5 fc 11 0b 48 83 c7 20 48 83 c3 20 ff c9 0f 85'); p.rel('mus_clip')
    p.hex('e8'); p.rel('mus_mix')
    # Six cross-coupled feedback taps. The long echo lands on dotted
    # eighths. Shorter, asymmetric reflections spread the melodic voices.
    p.hex('bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('b9'); p.u32(FRAMES // 8)
    p.hex('c4 e2 7d 18 15'); p.rel('mus_d1')
    p.hex('c4 e2 7d 18 1d'); p.rel('mus_d2')
    p.hex('c4 e2 7d 18 25'); p.rel('mus_d3')
    p.hex('c4 e2 7d 18 2d'); p.rel('mus_d4')
    p.hex('c4 e2 7d 18 35'); p.rel('mus_d5')
    p.hex('c4 e2 7d 18 3d'); p.rel('mus_d6')
    p.label('mus_echo')
    p.hex('c5 fc 10 07 c5 fc 10 0b')
    p.hex('c4 e2 6d b8 83'); p.u32(-16875 * 4)
    p.hex('c4 e2 6d b8 8f'); p.u32(-16875 * 4)
    p.hex('c4 e2 65 b8 87'); p.u32(-4283 * 4)
    p.hex('c4 e2 65 b8 8b'); p.u32(-5779 * 4)
    p.hex('c4 e2 5d b8 83'); p.u32(-2081 * 4)
    p.hex('c4 e2 5d b8 8f'); p.u32(-2287 * 4)
    p.hex('c4 e2 55 b8 87'); p.u32(-1249 * 4)
    p.hex('c4 e2 55 b8 8b'); p.u32(-1327 * 4)
    p.hex('c4 e2 4d b8 83'); p.u32(-7867 * 4)
    p.hex('c4 e2 4d b8 8f'); p.u32(-8831 * 4)
    p.hex('c4 e2 45 b8 87'); p.u32(-451 * 4)
    p.hex('c4 e2 45 b8 8b'); p.u32(-881 * 4)
    p.hex('c5 fc 11 07 c5 fc 11 0b 48 83 c7 20 48 83 c3 20 ff c9 0f 85'); p.rel('mus_echo')
    p.hex('e8'); p.rel('mus_mix')

    # Duck instruments at quarter-note resolution under the kick drum.
    p.hex('c5 f8 77 bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('ba'); p.ptr('mus_pump')
    p.hex('c4 e2 79 18 0d'); p.rel('mus_four')
    p.hex('c4 e2 79 18 15'); p.rel('mus_one')
    p.hex('c4 e2 79 18 1d'); p.rel('mus_suck')
    p.hex('c4 e2 79 18 25'); p.rel('mus_rise')
    p.label('mus_beat')
    p.hex('c4 e2 79 18 2a 0f 28 05'); p.rel('mus_index')
    p.hex('b9'); p.u32(BEAT // 4)
    p.label('mus_duck')
    p.hex('0f 28 f0 0f 59 f3 0f 5d f2 0f 59 f5')
    p.hex('0f 28 f8 0f 59 fc 0f 5d fa')
    p.hex('44 0f 28 c2 44 0f 5c c7 41 0f 59 f0 41 0f 59 f0')
    p.hex('0f 28 fa 0f 5c fe 0f 28 f7 0f 59 37 0f 29 37 0f 59 3b 0f 29 3b')
    p.hex('0f 58 c1 48 83 c7 10 48 83 c3 10 ff c9 0f 85'); p.rel('mus_duck')
    p.hex('48 83 c2 04 81 fa'); p.ptr('mus_pump', 4 * 128)
    p.hex('0f 85'); p.rel('mus_beat')
    p.hex('e8'); p.rel('mus_mix')

    # Block DC from the asymmetrical overdrive and tame the top octave.
    # XMM2 follows the bias. XMM3 holds the stereo low-pass output.
    p.hex('c5 f8 77 bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('b9'); p.u32(FRAMES)
    p.hex('c4 e2 79 18 25'); p.rel('mus_dc')
    p.hex('c4 e2 79 18 2d'); p.rel('mus_roll')
    p.hex('0f 57 d2 0f 57 db')
    p.label('mus_tone')
    p.hex('f3 0f 10 07 f3 0f 10 0b 0f 14 c1 0f 5c c2')
    p.hex('0f 28 c8 0f 59 cc 0f 58 d1 0f 5c c3 0f 59 c5 0f 58 d8')
    p.hex('f3 0f 11 1f 0f 28 cb 0f c6 c9 55 f3 0f 11 0b')
    p.hex('48 83 c7 04 48 83 c3 04 ff c9 0f 85'); p.rel('mus_tone')

    # Stereo soft limiter, float to signed 16-bit. Interleaving before
    # packing keeps the two 128-bit halves in chronological order.
    saturate(p, 'mus_drive', 'mus_ceiling', 'mus_master')
    p.hex('c5 fc 14 d1 c5 fc 15 d9 c5 fd 5b d2 c5 fd 5b db c5 ed 6b d3')
    p.hex('c4 c1 7e 7f 14 24')
    p.hex('48 83 c7 20 48 83 c3 20 49 83 c4 20 ff c9 0f 85'); p.rel('mus_master')
    p.hex('c5 f8 77 49 8d bc 24'); p.u32(-65536)
    p.hex('b9 00 80 00 00')
    p.label('mus_tail')
    p.hex('0f bf 07 0f af c1 c1 f8 0f 66 ab ff c9 0f 85'); p.rel('mus_tail')
    p.hex('89 4f fc 48 83 c4 08 41 5c 5b c3')

    # Tracker record = start, length/16, patch address offset, phase
    # increment, stereo gains and signed glide. A -1 sentinel ends a bus.
    # The AVX-512 loop makes 16 samples per iteration. Registers 0..1
    # store oscillator phase and advance. 2..6 hold envelope state.
    p.label('mus_mix')
    p.hex('62 72 7d 48 18 0d'); p.rel('mus_sixteen')
    p.hex('62 72 7d 48 18 15'); p.rel('mus_one')
    p.hex('62 72 7d 48 18 1d'); p.rel('mus_exp')
    p.hex('62 72 7d 48 18 25'); p.rel('mus_gain')
    p.label('mus_event')
    p.hex('8b 3e 83 ff ff 75 05 48 83 c6 04 c3')
    p.hex('c1 e7 02 8d 9f'); p.ptr('mus_r')
    p.hex('81 c7'); p.ptr('mus_l')
    p.hex('0f b7 4e 04 c1 e1 04 0f b7 56 06 81 c2'); p.ptr('mus_patch')
    p.hex('8b 02 62 f2 7d 48 58 4e 02')
    p.hex('62 f2 75 48 40 05'); p.rel('mus_i32')
    p.hex('62 f1 75 48 72 f1 04')
    # Quadratic phase for continuously gliding pitches. Each lane i
    # starts at step*i + d*i*(i-1)/2. Its stride to the next vector
    # is 16*step + (16*i+120)*d, increasing by 256*d per iteration.
    p.hex('44 0f bf 46 0e 62 52 7d 48 7c e8')
    p.hex('62 72 15 48 40 35'); p.rel('mus_triangle')
    p.hex('62 d1 7d 48 fe c6 62 72 15 48 40 35'); p.rel('mus_stride')
    p.hex('62 d1 75 48 fe ce 62 d1 7d 40 72 f5 08')
    p.hex('62 f1 7c 48 28 15'); p.rel('mus_index')
    p.hex('62 f2 7d 48 18 5a 01 62 f2 7d 48 7c e1 62 f1 7c 48 5b e4')
    p.hex('62 f2 7d 48 18 6a 02 62 f2 7d 48 18 72 03')
    p.hex('0f b6 56 0c 62 f2 7d 48 7c fa 62 f1 7c 48 5b ff')
    p.hex('0f b6 56 0d 62 72 7d 48 7c c2 62 51 7c 48 5b c0')
    p.hex('62 d1 44 48 59 fc 62 51 3c 48 59 c4')
    p.label('mus_osc')
    p.hex('62 f1 15 48 72 d0 12 c5 f4 46 c9 62 32 7d 49 92 34 a8')
    p.hex('62 71 5c 48 5c fa 62 71 6c 48 59 eb 62 71 04 48 59 fd')
    p.hex('62 51 14 48 5d ea 62 51 14 48 5d ef')
    # Piecewise-linear approximation of exp2 via float exponent bits.
    p.hex('62 71 6c 48 59 fe 62 51 04 48 58 fb 62 51 7d 48 5b ff')
    p.hex('62 51 14 48 59 ef 62 51 0c 48 59 f5')
    p.hex('62 71 7c 48 10 2f 62 71 7c 48 10 3b')
    p.hex('62 72 0d 48 b8 ef 62 52 0d 48 b8 f8')
    p.hex('62 71 7c 48 11 2f 62 71 7c 48 11 3b')
    p.hex('62 f1 7d 48 fe c1 62 b1 75 48 fe c8 62 d1 6c 48 58 d1')
    p.hex('48 83 c7 40 48 83 c3 40 83 e9 10 0f 85'); p.rel('mus_osc')
    p.hex('48 83 c6 10 e9'); p.rel('mus_event')

    p.align(64)
    p.label('mus_index'); p.raw(pack('<16f', *range(16)))
    p.label('mus_i32'); p.raw(pack('<16i', *range(16)))
    p.label('mus_triangle'); p.raw(pack('<16i', *(i*(i-1)//2 for i in range(16))))
    p.label('mus_stride'); p.raw(pack('<16i', *(16*i+120 for i in range(16))))
    for k, v in dict(angle=2*pi/WAVE, scale=2**-31, air=.066, smooth=.715,
                     click=930 * 2**32 / RATE, drop=183 * 2**32 / RATE,
                     clickdec=exp(-1/32), dropdec=exp(-1/373),
                     d1=.265, d2=.097, d3=.101, d4=-.073, d5=.058, d6=-.041,
                     one=1, four=4, suck=1/106, rise=1/9200,
                     sixteen=16, gain=2**-8, exp=127 * 2**23,
                     dc=.00164, roll=.715, preamp=5.1, cabinet=.162, drive=1.20, ceiling=30650).items():
        p.label('mus_' + k)
        p.raw(pack('<f', v))
    p.label('mus_partials')
    for wave, partials in enumerate(SPECTRA, 5):
        for h, amp in enumerate(partials, 1):
            p.u32(h)
            p.raw(pack('<f', amp))
            p.ptr('mus_bank', wave * WAVE * 4)
    p.u32(0)
    _tracker(p)


# Bank, attack, decay half-life, release. Times in milliseconds.
PATCHES = {
    'steel':   (5,  1.8, 320, 24),
    'mute':    (6,   .4,  61, 11),
    'plec':    (3,   .2, 4.1,  7),
    'sub':     (0,    4, 521, 31),
    'bass':    (7,    3, 257, 17),
    'acid':    (8,  1.5,  55, 16),
    'lead':    (10,   9, 477, 65),
    'edge':    (9,    7, 302, 70),
    'choir':   (11, 288,1242,531),
    'bloom':   (9,  348,1320,412),
    'spark':   (13,  .4,  90, 43),
    'anvil':   (12,  .5, 173, 89),
    'hollow':  (0,    1, 208, 96),
    'rush':    (4, 1180,   0,236),
    'up':      (3, 1210,   0, 40),
    'smoke':   (4,  126, 734,435),
    'crackle': (3,  .13, 2.8,6.2),
    'ember':   (0,  .16, 5.1,  8),
    'strike':  (1,  .31,  59, 52),
    'click':   (3,  .11, 1.9,  4),
    'thump':   (0,   .5,  80, 56),
    'snare':   (2,  .55,  32, 74),
    'wire':    (3,   .8,  18, 30),
    'shell':   (7,   .5,  24, 21),
    'clank':   (12, .21,  19, 27),
    'hat':     (3,   .4,  12, 18),
    'open':    (3,   .8,  52, 94),
    'crash':   (3,    5, 301,290),
}

# The bell's D–A–F call returns as a full melody halfway through the riff.
# Every pitch is a MIDI note. All offsets and lengths are in sixteenths.
CHANGES = [
    (26, (57,62,65,69)),  # D minor
    (22, (58,62,65,69)),  # B flat major seventh
    (29, (57,60,65,67)),  # F add nine
    (24, (55,60,64,67)),  # C
]
HOOK = [
    [(0,3.8,74),(4,1.8,76),(6,3.8,77),(10,1.7,81),(12,3.7,79)],
    [(0,5.8,77),(6,1.8,74),(8,1.8,69),(10,3.8,72),(14,1.8,74)],
    [(0,3.8,77),(4,1.8,79),(6,5.9,81),(12,1.8,84),(14,1.8,81)],
    [(0,5.8,79),(6,1.8,76),(8,2.8,72),(11,1.8,76),(13,2.9,73)],
]


def _tracker(p):
    p.label('mus_patch')
    index = {}
    for i, (name, (bank, attack, decay, release)) in enumerate(PATCHES.items()):
        index[name] = 16*i
        p.ptr('mus_bank', bank*WAVE*4)
        p.raw(pack('<3f', 1/(48*attack), 1/(48*release),
                   -2**23/(48*decay) if decay else 0))

    amp, wet, dry, drums = [], [], [], []
    pump = [0.] * 128
    rng = Random(0xF1AE)
    for bar in range(32):
        act, row = divmod(bar, 4)
        root, chord = CHANGES[row] if bar != 31 else CHANGES[0]
        quiet = act in (0,4)
        last = bar == 31

        def note(bus, name, beat, length, pitch, volume, pan=0, slide=0, lag=0):
            start = bar*BAR + round(beat*STEP) + lag
            blocks = int(min(length*STEP, FRAMES-start) // 16)
            if blocks <= 0 or volume <= 0:
                return
            bank, _, decay, _ = PATCHES[name]
            if bank in (1,2,3,4):
                step = round(pitch * 2**32 / WAVE)
            else:
                step = round(440 * 2**((pitch-69)/12) * 2**32 / RATE)
            if decay:
                assert blocks*16 <= decay*48*120
            assert 0 <= start < start+blocks*16 <= FRAMES
            gains = [round(256*volume*(1+i*pan)**.5) for i in (-1, 1)]
            bend = round(step*(2**(slide/12)-1) / (blocks*16))
            assert -32768 <= bend < 32768, (name, pitch, length, slide, bend)
            bus.append(pack('<IHHIBBh', start, blocks, index[name], step, *gains, bend))

        def bell(t, key, gain, pan):
            # Two inharmonic metallic modes and the resonant body.
            note(wet, 'anvil', t, 5.5, key, .114*gain, pan, -.3)
            note(wet, 'hollow', t, 6, key+14.76, .097*gain, pan)
            note(wet, 'spark', t, 4, key+23.8, .048*gain, -pan, -.43)
            note(dry, 'wire', t, .45, .55, .108*gain, pan)

        def power(t, key, length, muted=False, gain=1):
            # Double-track the root, fifth and octave. Small pitch and
            # timing differences fan the two performances out in stereo.
            for side in (-1,1):
                lag = 0 if side < 0 else 244
                for shift, vol in [(0,.255),(7,.154),(12,.096)]:
                    note(amp, 'mute' if muted else 'steel', t, length,
                         key+shift+side*.066, vol*gain, side*.96,
                         -.62 if muted else -.11, lag+shift*8)
                note(amp, 'plec', t, .22, .53, .113*gain, .89*side, 0, lag)
            note(dry,'bass',t,length,key-12,.222*gain,0,-.18)
            if not muted:
                note(dry,'acid',t,length,key,.063*gain)

        def kick(t, gain=1):
            if t % 4 == 0:
                pump[bar*4 + int(t//4)] = .71
            note(drums,'strike',t,2.75,1.,.684*gain)
            note(drums,'click',t,.24,.71,.123*gain)
            note(drums,'thump',t,2.1,31,.096*gain,0,-2.5,436)

        def snare(t, gain=1):
            note(drums,'shell',t,.91,58,.224*gain,0,-6.2)
            note(drums,'snare',t,1.62,.76,.288*gain,.04,-3)
            note(drums,'wire',t,1.05,1.,.137*gain,-.12)
            note(wet,'snare',t,2.1,.42,.122*gain,.41,-4,498)

        # Flickering combustion. Layer slow filtered noise and rapid
        # clusters of individual pops with dropping resonant pitches.
        ash = 1 if quiet or last else .24
        for sign in (-1,1):
            note(dry,'smoke',0,17,.128+sign*.025,.304*ash,.94*sign,-1.31)
            note(dry,'smoke',6,13,.37-sign*.07,.142*ash,.72*sign,3.6)
        for _ in range(24 if quiet or last else 5):
            pos = rng.random()*15.9
            pan = rng.uniform(-.94,.94)
            vel = ash*(.17+.83*rng.random()**3)
            for i in range(1+rng.randrange(3)):
                at = pos+i*.069
                note(dry,'crackle',at,.15,rng.uniform(.24,1.23),.173*vel,pan)
                note(dry,'ember',at,.17,rng.randrange(64,84),.062*vel,pan,-.9)
                vel *= .55

        # Pads, pumping air and the steel bell that prefaces the riff.
        if quiet or act in (3,6) or last:
            for i, key in enumerate(chord):
                for sign in (-1,1):
                    note(wet,'choir',i*.36,17,key+sign*.084,
                         .043 if quiet else .022,.85*sign)
            note(wet,'bloom',0,17,root+24,.041 if quiet else .018)
        if quiet:
            note(dry,'sub',0,14.8,root,.203)
            note(dry,'bass',6,7,root+12,.12)
            for t, n in [(0,1),(6,3),(10,2)]:
                bell(t,chord[n]-12,.81 if t == 0 else .44,(-1 if t==6 else 1)*.52)
            if act==4:
                for t,n in enumerate((0,1,2,1,3,1,2,3)):
                    note(wet,'spark',t*2,2.8,chord[n]+12,.069,.61*(-1)**t)
            if row in (2,3):
                for i in (0,4,8,12):
                    note(dry,'mute',i,1.6,root+12,.084)
                if row==3:
                    for side in (-1,1):
                        note(wet,'up',0,15.95,.36+side*.06,.155,.86*side,15)
                        note(wet,'rush',0,16,.22,.314,.54*side,24)
                    for i in range(8):
                        snare(8+i,.26+i*.067)
                        if i>=4:
                            snare(8.5+i,.21+i*.051)
        elif last:
            power(0,38,12)
            bell(0,50,1.2,0)
            note(wet,'lead',0,12,74,.16)
            note(wet,'edge',0,10,81,.062,-.48)
        else:
            # Muted chugs leave gaps between power chords. Two different
            # syncopations alternate against the four-on-the-floor pulse.
            key = root+12
            if act in (1,5):
                pattern = [(0,3.6),(4,.9),(5,.9),(7,1.8),(10,.9),(11,.9),(12,1.55)]
            elif act in (2,7):
                pattern = [(0,1.8),(2,.87),(3,.87),(4,.87),(6,3.2),(10,1.65),(12,1.8)]
            else:
                pattern = [(0,5.5),(6,1.7),(8,3.6),(12,.88),(13,.88)]
            for t,duration in pattern:
                power(t,key,duration,duration<1.6,.89 if duration<1.6 else 1)
            offset = (3,5,-2,-3)[row] if act in (1,2,5,7) else 0
            power(14,key+offset,1.83)
            if act in (2,5,7):
                for t in (1,3,5,7,9,11,13,15):
                    note(dry,'acid',t,.78,key+12*(t in (3,11)),.061,.37*(-1)**((t-1)//2))
            if act in (3,6,7):
                for t,length,key in HOOK[row]:
                    note(wet,'lead',t,length,key,.118,0,-.17)
                    for sign in (-1,1):
                        note(wet,'edge',t,length,key+sign*.103,.039,.77*sign,.11)
                    if act==6:
                        note(wet,'spark',t,length,key+12,.046,.16)
                        note(wet,'lead',t,length,key-12,.052,-.15)
                    if length>3.7:
                        note(wet,'edge',t,.44,key-2,.034,.25,2)
            if row==3:
                bell(14,49,.62,-.52)

        # Drum kit, machine-shop percussion and fills.
        if not quiet:
            for t in ((0,) if last else (0,4,8,12)):
                kick(t)
            if not last:
                if act in (2,5,6,7):
                    for t in ((2,10,14) if row%2==0 else (3,9,10,15)):
                        kick(t,.73)
                snare(4)
                snare(12)
                if row==3 or bar==30:
                    for t,g in [(10,.43),(13,.4),(14,.69),(15,.9),(15.5,.63)]:
                        snare(t,g)
                for i in range(16):
                    if i%4==2:
                        note(drums,'open',i,1.85,.88,.116,.33)
                    else:
                        note(drums,'hat',i+.056*(i%2),.62,1.14,
                             .037 if i%2 else .072,-.4 if i%2 else .46)
                for t, key in [(3,69),(7,74),(10.5,67),(14,69)]:
                    note(wet,'clank',t,.73,key,.047,(t-8)/10)
        elif row>=2:
            kick(0,.82)
            kick(8,.74)

        if (row==0 and bar>0) or last:
            for side in (-1,1):
                note(wet,'crash',0,10,1.+side*.13,.141,.86*side,-6)
                note(dry,'smoke',0,13,.27+side*.06,.25,.76*side,-17)
            note(dry,'sub',0,7.8,42,.225,0,-25)

    p.label('mus_pump')
    p.raw(pack('<128f', *pump))
    p.label('mus_song')
    for bus in (amp, wet, dry, drums):
        p.raw(b''.join(bus))
        p.u32(-1)
