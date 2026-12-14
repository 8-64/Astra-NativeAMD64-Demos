"""ABYSS FM / "Eight Arms, Two Decks" • 160 BPM liquid jungle.

The oscillator core started life on Ion Drift. This version adds continuous
per-voice pitch bends, short breakbeat ducking and a six-tap stereo room.

No samples in the file. The executable builds its own oscillators, renders
the song into two float planes and writes interleaved stereo at 48 kHz.
"""
from math import pi, exp
from struct import pack

RATE = 48000
BEAT = 18000
BAR = 4 * BEAT
FRAMES = 64 * BAR
WAVE = 16384

# Oscillator 0 is fundamental sine. 1..4 are the pitch-swept kick,
# smoothed, band-passed and low-passed noise. The rest are periodic
# spectra. Build-time data specifies partial strengths, never samples.
SPECTRA = [
    # 5..7  Reese growl, steel bell and drifting strings.
    [.68, .69, .31, .29, .41, .32, .26, .21, .22, .18, .16]
    + [2.4 / h for h in range(12, 39)],
    [1, .32, .13, -.33, .29, .08, .11, -.09, .084, .046, .032],
    [1, .16, .33, .09, .16, .042, .086, .022, .055, .025],
    # 8..10  Cheeky brass, picked bass and electric piano.
    [.91, .54, .62, -.16, -.22, .18, .15, .12, -.101, .067, .055],
    [1, .53, .25, -.22, -.19, .13, .14, .23, .09, -.12, -.11, .13, .12,
     .09, .092, .081, -.063, -.053, .041, .03],
    [1, .16, .22, .102, -.091, .025, .04],
    # 11..15  glass, sonar, pulse, vowel and vinyl scratch.
    [1, .058, .042, .022, .016],
    [1, .09, .005, .012],
    [1, .06, .46, .10, .29, .06, .14, .032, .10, .024, .061],
    [.76, .12, .43, .52, .33, .13, .11, -.17, -.28, -.39, -.22, .10, .05],
    [.2, -.15, .31, -.38, .52, -.19, .22, .28, .32, .41, -.17, .18],
]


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
    p.u32(round(53.4 * 2**32 / RATE))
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
    p.hex('c4 e2 6d b8 83'); p.u32(-13500 * 4)
    p.hex('c4 e2 6d b8 8f'); p.u32(-13500 * 4)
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

    # Duck the instruments around each breakbeat hit, down to individual
    # sixteenths. Every step lasts exactly 4,500 samples.
    p.hex('c5 f8 77 bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('ba'); p.ptr('mus_pump')
    p.hex('c4 e2 79 18 0d'); p.rel('mus_four')
    p.hex('c4 e2 79 18 15'); p.rel('mus_one')
    p.hex('c4 e2 79 18 1d'); p.rel('mus_suck')
    p.hex('c4 e2 79 18 25'); p.rel('mus_rise')
    p.label('mus_beat')
    p.hex('c4 e2 79 18 2a 0f 28 05'); p.rel('mus_index')
    p.hex('b9'); p.u32(BEAT // 16)
    p.label('mus_duck')
    p.hex('0f 28 f0 0f 59 f3 0f 5d f2 0f 59 f5')
    p.hex('0f 28 f8 0f 59 fc 0f 5d fa')
    p.hex('44 0f 28 c2 44 0f 5c c7 41 0f 59 f0 41 0f 59 f0')
    p.hex('0f 28 fa 0f 5c fe 0f 28 f7 0f 59 37 0f 29 37 0f 59 3b 0f 29 3b')
    p.hex('0f 58 c1 48 83 c7 10 48 83 c3 10 ff c9 0f 85'); p.rel('mus_duck')
    p.hex('48 83 c2 04 81 fa'); p.ptr('mus_pump', 4 * 1024)
    p.hex('0f 85'); p.rel('mus_beat')
    p.hex('e8'); p.rel('mus_mix')

    # Soft limiter x/sqrt(1+x*x) and stereo interleave.
    p.hex('bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('b9'); p.u32(FRAMES // 8)
    p.hex('c4 e2 7d 18 25'); p.rel('mus_one')
    p.hex('c4 e2 7d 18 2d'); p.rel('mus_drive')
    p.hex('c4 e2 7d 18 35'); p.rel('mus_ceiling')
    p.label('mus_master')
    p.hex('c5 d4 59 07 c5 d4 59 0b c5 fc 59 d0 c5 f4 59 d9')
    p.hex('c5 ec 58 d4 c5 e4 58 dc c5 fc 52 d2 c5 fc 52 db')
    p.hex('c5 fc 59 c2 c5 f4 59 cb c5 fc 59 c6 c5 f4 59 ce')
    p.hex('c5 fc 14 d1 c5 fc 15 d9 c4 e3 6d 06 c3 20 c4 e3 6d 06 cb 31')
    p.hex('c4 c1 7c 11 04 24 c4 c1 7c 11 4c 24 20')
    p.hex('48 83 c7 20 48 83 c3 20 49 83 c4 40 ff c9 0f 85'); p.rel('mus_master')
    p.hex('c5 f8 77 49 c7 44 24 f8 00 00 00 00 b9'); p.u32(24000)
    p.hex('0f 57 c0 f3 0f 10 0d'); p.rel('mus_fade')
    p.label('mus_tail')
    p.hex('49 83 ec 08 f3 41 0f 10 14 24 f3 0f 59 d0 f3 41 0f 11 14 24')
    p.hex('f3 41 0f 10 54 24 04 f3 0f 59 d0 f3 41 0f 11 54 24 04')
    p.hex('f3 0f 58 c1 ff c9 0f 85'); p.rel('mus_tail')
    p.hex('48 83 c4 08 41 5c 5b c3')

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
    for k, v in dict(angle=2*pi/WAVE, scale=2**-31, air=.08, smooth=.715,
                     click=930 * 2**32 / RATE, drop=183 * 2**32 / RATE,
                     clickdec=exp(-1/32), dropdec=exp(-1/373),
                     d1=.35, d2=.13, d3=.111, d4=-.084, d5=.074, d6=-.052,
                     one=1, four=4, suck=1/105, rise=1/4496,
                     sixteen=16, gain=2**-8, exp=127 * 2**23,
                     drive=1.12, ceiling=.965, fade=1/24000).items():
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
    'sonar':    (12,   2,    189, 138),
    'whale':    (11, 209,    770, 375),
    'bubble':   (12,   3,     27,  31),
    'vinyl':    (15,   4,    146,  24),
    'radio':    ( 4,  61,    267, 213),
    'reef':     ( 7, 195,   1800, 420),
    'aurora':   (11, 360,   2950, 640),
    'keys':     (10,   5,    293, 205),
    'chord':    (13,  11,    103,  61),
    'pluck':    ( 6, 1.8,     93, 113),
    'fm':       (11,  .6,     31,  51),
    'flute':    (12,  29,    385, 110),
    'brass':    ( 8,  10,    210,  49),
    'reply':    (13,   6,    101,  36),
    'quack':    (14,   3,     37,  38),
    'sub':      ( 0,   6,    712,  24),
    'pick':     ( 9, 2.2,     78,  28),
    'reese':    ( 5,  28,    278,  34),
    'wah':      (14,  27,    110,  41),
    'kick':     ( 1, .32,     52,  52),
    'tick':     ( 3, .11,    2.1,   4),
    'shell':    ( 1,  .4,     19,  17),
    'wire':     ( 2,  .8,     22,  37),
    'skin':     ( 4,  .6,     37,  51),
    'rim':      ( 9,  .3,     12,  18),
    'hat':      ( 3,  .4,    9.5,  15),
    'skip':     ( 3,  .8,     29,  39),
    'crash':    ( 3, 2.5,    128, 300),
    'undertow': ( 4,  13,    400, 460),
    'spray':    ( 3,1340,      0,  58),
    'swell':    ( 4,1420,      0,  89),
    'liftoff':  (13,2000,      0, 100),
}

# The brass riff and its changes. Each row is a bass root, four upper voices
# and a bar of (sixteenth, length in sixteenths, MIDI pitch).
RIFF = [
    (31, (53, 58, 62, 69), [(0,2,74), (3,1,77), (5,2,79), (8,1,74), (10,1,70), (11,3,72)]),
    (31, (55, 58, 65, 69), [(1,2,70), (5,1,67), (6,2,69), (9,3,70), (14,2,74)]),
    (36, (51, 58, 62, 67), [(0,2,75), (3,1,77), (5,2,79), (8,1,75), (10,1,72), (11,3,70)]),
    (29, (51, 57, 62, 67), [(1,2,69), (5,1,67), (6,2,65), (10,3,72), (14,1,69)]),
    (34, (53, 57, 62, 65), [(0,2,74), (3,1,77), (5,2,79), (8,1,81), (10,1,82), (11,3,77)]),
    (27, (51, 55, 62, 65), [(1,2,79), (5,1,77), (6,2,75), (9,3,74), (14,2,70)]),
    (33, (55, 60, 63, 67), [(0,2,72), (3,1,69), (5,2,67), (8,1,72), (10,1,74), (11,3,75)]),
    (38, (54, 60, 63, 69), [(1,2,74), (5,1,72), (6,2,69), (9,1,66), (10,1,67), (11,3,69)]),
]

# The jellyfish interlude floats over a different progression.
DRIFT = [
    (27, (55, 58, 62, 65)), (29, (53, 57, 62, 67)),
    (31, (53, 58, 62, 69)), (34, (53, 57, 62, 70)),
    (27, (55, 58, 62, 65)), (36, (55, 58, 62, 63)),
    (29, (53, 58, 63, 67)), (38, (54, 60, 62, 69)),
]


def _tracker(p):
    p.label('mus_patch')
    patches = {}
    for i, (name, (bank, attack, decay, release)) in enumerate(PATCHES.items()):
        patches[name] = i * 16
        p.ptr('mus_bank', bank * WAVE * 4)
        p.raw(pack('<3f', 1/(48*attack), 1/(48*release),
                   -2**23/(48*decay) if decay else 0))

    wet, dry, drums = [], [], []
    pump = [0.] * 1024
    for bar in range(64):
        scene, line = divmod(bar, 8)
        bass, chord, horn = RIFF[line]
        if scene == 4:
            bass, chord = DRIFT[line]
        if bar in (62, 63):
            bass, chord, _ = RIFF[0]
        if scene == 3:
            bass, chord, _ = RIFF[(0, 1, 5, 7, 0, 5, 2, 7)[line]]

        def n(bus, name, t, length, pitch, volume, pan=0, slide=0, lag=0):
            """Slide in semitones, lag in frames. Noise pitch is playback speed."""
            start = bar * BAR + round(t * BEAT / 4) + lag
            blocks = int(min(length * BEAT / 4, FRAMES - start) // 16)
            if blocks <= 0 or volume == 0:
                return
            bank, _, half, _ = PATCHES[name]
            if bank in (1, 2, 3, 4):
                step = round(pitch * 2**32 / WAVE)
            else:
                hz = 440 * 2 ** ((pitch - 69) / 12)
                step = round(hz * 2**32 / RATE)
            if half:
                assert blocks * 16 < half * 48 * 120
            assert 0 <= start < start + blocks * 16 <= FRAMES
            gains = [round(256 * volume * (1 + sign * pan)**.5) for sign in (-1, 1)]
            bend = round(step * (2**(slide / 12) - 1) / (blocks * 16))
            assert -32768 <= bend < 32768, (name, bar, t, bend)
            bus.append(pack('<IHHIBBh', start, blocks, patches[name], step, *gains, bend))

        def bubble(t, tone, side, vel=1.):
            n(wet, 'bubble', t, .97, tone, .093*vel, side, 19.5)
            n(wet, 'bubble', t+.047, .75, tone+12, .028*vel, side, 11)
            n(wet, 'tick', t, .13, .59, .035*vel, side)

        def scratch(t, side):
            n(dry, 'vinyl', t, .95, 48, .097, side, 21)
            n(dry, 'vinyl', t+1, 1.42, 69, .083, side, -27)
            n(dry, 'wire', t+1, 1.12, .67, .071, side, -18)
            n(dry, 'vinyl', t+2.55, .81, 52, .072, side, 14)

        # Tune in. Two sonar pings and whistling heterodynes settle into G.
        if bar in (0, 1, 63):
            for t, speed, pan in ((0, .42, -.62), (2, 1.23, .53)):
                n(wet, 'radio', t, 8, speed, .31, pan, 11)
            if bar == 0:
                n(wet, 'sonar', .22, 8, 85, .056, -.35, -23)
                n(wet, 'whale', 1, 10, 52, .111, .46, 15)
                n(wet, 'sonar', 8, 8, 79, .141, -.42)
                n(wet, 'sonar', 10, 6, 86, .068, .56)
            if bar == 63:
                n(wet, 'sonar', .18, 8, 79, .115, -.51)
                n(wet, 'sonar', 2, 5, 86, .068, .58)
                n(wet, 'sonar', 5, 6, 67, .064, -.12, -24)

        # Bubble trails move across the stereo field in opposite directions.
        if scene in (0, 1, 4, 7) or line in (1, 5):
            side = (-1 if line % 2 else 1)
            t = (4, 11, 2.5, 9.75)[line % 4]
            if bar == 63:
                t = 3
            bubble(t, 56+line, side*.81)
            bubble(t+.72, 63+line, side*.16, .79)
            if line % 2:
                bubble(t+1.16, 69+line, -side*.36, .75)
                bubble(t+1.77, 59+line, -side*.83, .67)
        if bar in (7, 15, 23, 31, 47, 55):
            scratch(11.9, -.42 if scene % 2 else .4)
        if scene == 3 and line in (0, 3, 5):
            scratch(5, (.45 if line % 2 else -.54))

        # Luminous slowly beating pad, with a different octave on either side.
        ocean = scene in (0, 1, 4, 5, 7)
        if bar not in (0, 63):
            if scene != 3 or line in (0, 4, 7):
                volume = (.043, .035, .023, .025, .049, .041, .023, .042)[scene]
                for i, tone in enumerate(chord):
                    side = .93 if i % 2 else -.93
                    at = i*.176
                    n(wet, 'reef', at, 19, tone-.063, volume, side)
                    n(wet, 'reef', at, 18, tone+.071, volume, -side, lag=434)
                    if scene == 4:
                        n(wet, 'aurora', i*.72, 23, tone+12, .034, side*.57, -.085)
            if ocean:
                for i, tone in enumerate(chord):
                    n(wet, 'keys', i*.15, 13, tone, .055, (-.44, .47, -.26, .31)[i])
                    n(wet, 'fm', i*.15, 2.2, tone+19.23, .024, .17*i-.38)
            if scene in (1, 2, 3, 6) or 56 <= bar < 60:
                stabs = (2, 7, 13) if line % 2 else (2, 6, 9, 14)
                for j, t in enumerate(stabs):
                    for i, tone in enumerate(chord[1:]):
                        n(dry, 'chord', t, 1.29, tone, .053 if j != 2 else .044, .48*i-.47)
                # Reflected skank, answered in the other channel.
                n(wet, 'pluck', 6, 3.2, chord[1]+12, .059, -.47)
                n(wet, 'pluck', 14, 2.6, chord[2]+12, .054, .51)

        if scene == 4:
            # Glass harmonics, then a soft flute motif answered an octave up.
            for j, i in enumerate((0, 1, 2, 3, 2, 1, 0, 2)):
                pitch = chord[i] + (12 if j in (2, 3, 4, 7) else 0)
                n(wet, 'pluck', 2*j, 5.2, pitch, .066, -.8 if j % 2 else .8)
                n(wet, 'fm', 2*j, 3, pitch+12.13, .031, .45 if j % 2 else -.45)
            for t, pitch in ((0, chord[3]+12), (7, chord[2]+12), (12, chord[1]+12)):
                n(wet, 'flute', t, 5.7, pitch-.09, .088, .06, .23)
                n(wet, 'whale', t, 8.6, pitch-12.14, .066, -.38, .32)
            if line in (0, 4):
                n(wet, 'whale', 2, 16, 48, .068, .51, 7)
                n(wet, 'whale', 14, 18, 55, .057, -.63, -8)

        if scene in (0, 1, 5, 7) and bar not in (0, 63):
            # A few phrases on the steel bell introduce the hook.
            for j, (t, length, pitch) in enumerate(horn):
                if (scene == 0 and j % 2) or (scene == 5 and line > 5):
                    continue
                if bar == 62:
                    pitch = (67, 70, 74, 77, 79, 86)[j]
                if scene == 5:
                    pitch -= 12
                side = .45 if j % 2 else -.45
                n(wet, 'pluck', t, length+1.8, pitch, .108, side)
                n(wet, 'fm', t, 2, pitch+12.13, .051, -side)
                n(wet, 'flute', t, length+.93, pitch-12.06, .069, -side)
                if scene == 1 and j in (2, 4):
                    n(wet, 'bubble', t-.43, .71, pitch-13, .071, side, 13)

        if scene in (2, 6):
            # Main horn. The finale doubles the octave and gets a bass reply.
            for j, (t, length, pitch) in enumerate(horn):
                accent = .80 if length == 1 else 1.
                pan = .27 if j%2 else -.27
                n(wet, 'brass', t, length+.08, pitch, .099*accent, pan)
                n(wet, 'reply', t, length+.23, pitch-.11, .073*accent, -.74, .11, 334)
                n(wet, 'reply', t, length+.27, pitch+.09, .069*accent,  .74, -.12, 488)
                n(dry, 'quack', t, .9, pitch-12, .069*accent, -.14, -1.3)
                if j == 2:
                    n(wet, 'quack', t-.42, .55, pitch-5, .065, .44, 5)
                if scene == 6:
                    n(wet, 'brass', t, length+.01, pitch-12, .061*accent, -.14)
                    n(wet, 'pluck', t, length+.27, pitch+12, .049*accent, pan)
            if line % 2:
                for t, pitch in ((3, bass+24), (4, bass+31), (13, bass+24)):
                    n(dry, 'wah', t, 1.27, pitch, .102, .26, -3.1)
        if scene == 3:
            # Abstract cut-up. A chattering, pitch-bent vowel synth.
            for j, t in enumerate((0, 1, 3, 6, 6.5, 7, 9, 10.5, 13, 14.5)):
                pitch = chord[(j+line)%4] + (12 if j % 3 else 0)
                side = .64 if j%2 else -.64
                n(wet, 'quack', t, .73, pitch, .103, side, -3.4 if j%2 else 3.5)
                n(dry, 'reply', t, .92, pitch-12, .075, -.19)
            for t in (2, 8, 11):
                n(wet, 'bubble', t, 2, bass+24, .141, .66, 24)
                n(wet, 'bubble', t+1.085, 1.33, bass+48, .112, -.66, -17)

        # Bass players. A rounded anchor, a short picked attack and the
        # wide, detuned Reese layer. Each break has its own syncopation.
        moving = scene in (1, 2, 3, 6) or 56 <= bar < 60 or 43 <= bar < 47
        if moving:
            lines = [
                [(0, 3.7, 0), (5, 1., 12), (6, 3.6, 0), (10, 1.9, 7), (13, 2.8, 0)],
                [(0, 2.8, 0), (3, 1., 7), (5, 2.8, 0), (8, 1.65, 12), (10, 2.72, 0), (14, 1.7, 7)],
                [(0, 1.85, 0), (2, 1., 12), (3, 2.8, 0), (7, 2.9, 7), (10, 1., 12), (11, 3.9, 0)],
                [(0, 3., 0), (4, 1., 12), (6, 3.8, 0), (11, 1.7, 7), (13, 1., 12), (14, 1.9, 0)]]
            notes = lines[(line + (1 if scene == 3 else 0)) % 4]
            if line == 7:
                notes = notes[:3]
            for j, (t, length, shift) in enumerate(notes):
                pitch = bass + (6 if bass == 33 and shift == 7 else shift)
                bend = -3.3 if shift and j%2 else 0
                level = (.76 if shift else 1) * (.8 if scene == 1 else 1.)
                n(dry, 'sub', t, length, pitch, .234*level, 0, bend)
                n(dry, 'pick', t, length, pitch+.011, .133*level, -.05, bend)
                n(dry, 'wah', t, length, pitch+12, .059*level, .08, bend-1.42)
                if scene in (2, 3, 6) and length > 2:
                    n(dry, 'reese', t, length, pitch-.18, .056, -.91, -.29)
                    n(dry, 'reese', t, length, pitch+.14, .056, .91, .21)
            if line in (1, 5):
                n(dry, 'quack', 15, 1, bass+24, .087, .13, -12)
        elif bar not in (0, 47, 63):
            n(dry, 'sub', 0, 15.9, bass, .145 if scene != 4 else .163)
            n(wet, 'keys', 0, 13, bass+12, .074)
            if bar in (3, 7, 39):
                n(wet, 'whale', 8, 7.5, bass+12, .087, -.43, -7)

        # Two-step break. Main snares on 2 and 4, ghost notes in between,
        # half-time spaces, backstroked hats and last-second tape edits.
        def kick(t, amp=1., speed=1.):
            if int(t) == t:
                pump[bar*16+int(t)] = .85*amp
            n(drums, 'kick', t, 1.94, speed, .677*amp)
            n(drums, 'tick', t, .091, .92, .112*amp)
            n(drums, 'skin', t, .92, .57, .224*amp)

        def snare(t, amp=1., speed=1.):
            if int(t) == t:
                pump[bar*16+int(t)] = .41*amp
            n(drums, 'shell', t, .71, 3.68*speed, .362*amp)
            n(drums, 'skin', t, 2.03, 1.42*speed, .59*amp, -.05, lag=15)
            n(drums, 'wire', t, 1.46, 1.01*speed, .248*amp, .12, lag=68)
            n(drums, 'rim', t, .61, 58, .094*amp, -.29, -5, 137)
            n(wet, 'wire', t, 1.72, .79*speed, .106*amp, -.44, lag=453)

        if moving or 4 <= bar <= 7 or bar in (41, 42, 60, 61):
            level = .79 if scene in (0, 1, 5, 7) else 1.
            kick(0, level)
            if scene in (0, 5, 7) and not moving:
                kick(10, .53)
                snare(8, .83)
            else:
                kick(10 if line != 6 else 9, level*.95)
                snare(4, level)
                if line not in (3, 7):
                    snare(12, level)
                if line in (1, 4, 6):
                    kick(7, level*.61, 1.115)
                if scene in (2, 3, 6):
                    for j, t in enumerate((3.071, 6.057, 9.073, 15.066)):
                        if line%2 == j%2:
                            snare(t, .21 if j%2 else .29, 1.143)
                if line == 3:
                    snare(11, .55, 1.173)
                    snare(12, .92)
                    snare(14, .66, .927)
                    kick(15, .55)
            for i in range(8):
                if i > 5 and line == 7:
                    break
                pan = .46 if i%2 else -.46
                speed = .84 + (i*7+bar)%13 * .013
                n(drums, 'skip' if i in (1, 5) else 'hat', i*2, 1.42,
                  speed, (.089 if i%2 else .057)*level, pan)
                if moving and i not in (1, 4):
                    n(drums, 'hat', i*2+1.065, .78, 1.034-speed*.21,
                      (.048 if i%2 else .037)*level, -pan)
            if scene == 6:
                for i in range(4):
                    n(wet, 'skip', i*4+2, 1.82, .73, .043, .54, -3.4)
                    n(drums, 'rim', i*4+3.03, .48, 71-i, .035, -.52, -3)

        if scene == 4 and 3 <= line <= 6:
            kick(0, .52, .85)
            n(wet, 'rim', 8, 1, 69, .077, -.52, -3)
            n(wet, 'wire', 8, 1.3, .84, .093, .48)
        if line == 7 and scene not in (4, 5, 7):
            for i, t in enumerate((8, 9.5, 11, 12, 13, 13.5, 14.5)):
                snare(t, (.29 + .052*i), .94+i*.052)
        if 44 <= bar <= 47:
            count = (4, 8, 16, 32)[bar-44]
            for i in range(count):
                t = i * 16 / count
                if bar == 47 and t >= 12:
                    break
                n(drums, 'wire', t, .84, .87+i*.012, .078+i*.0022, .19)
                n(drums, 'shell', t, .49, 3.12+i*.044, .098+i*.004, -.21)
            n(wet, 'liftoff', 0, 14 if bar == 47 else 16, 55+(bar-44)*7, .049, .28, 7)
        if line == 7 and bar < 63:
            for pan in (-.81, .81):
                n(wet, 'swell', 0, 15, .79+.19*pan, .247, pan, 11)
                n(drums, 'spray', 0, 15, .81+.19*pan, .029, pan, 5.3)
        if line == 0 and bar > 0:
            amp = .60 if scene in (1, 4, 5, 7) else 1.
            for pan in (-.79, .79):
                n(wet, 'undertow', 0, 15, .95+.23*pan, .248*amp, pan, -17)
                n(wet, 'crash', 0, 8, .89+.11*pan, .068*amp, pan, -5)

    p.label('mus_pump')
    p.raw(pack('<1024f', *pump))
    p.label('mus_song')
    for bus in (wet, dry, drums):
        p.raw(b''.join(bus))
        p.u32(-1)
