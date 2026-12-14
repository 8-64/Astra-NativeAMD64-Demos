"""Ion Drift music. A note list and a little AVX-512 synthesizer in hex.

No samples in the file. The executable builds its own oscillators, renders
the song into two float planes and writes interleaved stereo at 48 kHz.
"""
from math import pi, exp
from struct import pack

RATE = 48000
BEAT = 22500
BAR = 4 * BEAT
FRAMES = 48 * BAR
WAVE = 16384

# Oscillator 0 is fundamental sine. 1..4 are the pitch-swept kick,
# white, band-passed and low-passed noise. The rest are periodic
# spectra. Build-time data specifies partial strengths, never samples.
SPECTRA = [
    [1, .58, .34, .24, .23, .19] + [1.35 / h for h in range(7, 49)],
    [1, .45, .46, .28, .32, .21, .24, .17, .14, .11, .13, .09, .09, .07, .06],
    [1, .46, .42, .25, .24, .14, .15, .14, .11, .097, .08, .07, .055, .05],
    [1, .12, .43, .125, .33, .16, .08, .07, .15],
    [1, .18, .24, .09, .11, .032, .046, .01],
    [1, .62, .39, .25, .23, .14, .13, .11, .09, .085, .072, .06],
    [1, .17, .06, .033],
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
    p.hex('f3 0f 11 8c 8f 00 00 02 00')
    # A four-tap FIR keeps the hi-hats out of the sub and Nyquist bands.
    p.hex('0f 28 d8 f3 0f 58 d9 0f 28 f4 f3 0f 5c f3')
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
    p.u32(round(46.25 * 2**32 / RATE))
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
    # Four cross-coupled feedback taps. The long echo lands on dotted
    # eighths. Shorter, asymmetric reflections spread the melodic voices.
    p.hex('bf'); p.ptr('mus_l')
    p.hex('bb'); p.ptr('mus_r')
    p.hex('b9'); p.u32(FRAMES // 8)
    p.hex('c4 e2 7d 18 15'); p.rel('mus_d1')
    p.hex('c4 e2 7d 18 1d'); p.rel('mus_d2')
    p.hex('c4 e2 7d 18 25'); p.rel('mus_d3')
    p.hex('c4 e2 7d 18 2d'); p.rel('mus_d4')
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
    p.hex('c5 fc 11 07 c5 fc 11 0b 48 83 c7 20 48 83 c3 20 ff c9 0f 85'); p.rel('mus_echo')
    p.hex('e8'); p.rel('mus_mix')

    # Pump the instruments around each kick. SSE handles the 22,500
    # samples per beat exactly, with no truncation over 192 iterations.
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
    p.hex('48 83 c2 04 81 fa'); p.ptr('mus_pump', 4 * 192)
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
    p.hex('c5 f8 77 b9'); p.u32(24000)
    p.hex('0f 57 c0 f3 0f 10 0d'); p.rel('mus_fade')
    p.label('mus_tail')
    p.hex('49 83 ec 08 f3 41 0f 10 14 24 f3 0f 59 d0 f3 41 0f 11 14 24')
    p.hex('f3 41 0f 10 54 24 04 f3 0f 59 d0 f3 41 0f 11 54 24 04')
    p.hex('f3 0f 58 c1 ff c9 0f 85'); p.rel('mus_tail')
    p.hex('48 83 c4 08 41 5c 5b c3')

    # Tracker record = start, length/16, patch address offset, phase
    # increment, left gain, right gain. Four-byte sentinel ends a bus.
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
    p.hex('62 f1 7c 48 28 15'); p.rel('mus_index')
    p.hex('62 f2 7d 48 18 5a 01 62 f2 7d 48 7c e1 62 f1 7c 48 5b e4')
    p.hex('62 f2 7d 48 18 6a 02 62 f2 7d 48 18 72 03')
    p.hex('0f b7 56 0c 62 f2 7d 48 7c fa 62 f1 7c 48 5b ff')
    p.hex('0f b7 56 0e 62 72 7d 48 7c c2 62 51 7c 48 5b c0')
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
    p.hex('62 f1 7d 48 fe c1 62 d1 6c 48 58 d1')
    p.hex('48 83 c7 40 48 83 c3 40 83 e9 10 0f 85'); p.rel('mus_osc')
    p.hex('48 83 c6 10 e9'); p.rel('mus_event')

    p.align(64)
    p.label('mus_index'); p.raw(pack('<16f', *range(16)))
    p.label('mus_i32'); p.raw(pack('<16i', *range(16)))
    for k, v in dict(angle=2*pi/WAVE, scale=2**-31, air=.08,
                     click=620 * 2**32 / RATE, drop=132 * 2**32 / RATE,
                     clickdec=exp(-1/42), dropdec=exp(-1/710),
                     d1=.32, d2=.116, d3=.101, d4=-.085,
                     one=1, four=4, suck=1/168, rise=1/12600,
                     sixteen=16, gain=2**-15, exp=127 * 2**23,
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


# Oscillator, attack time, decay half-life, release time (ms).
PATCHES = {
    'haze':   (9, 210, 2300, 410),
    'glass':  (7, 86,  1560, 260),
    'key':   (11, 6,    245, 180),
    'chime':  (8, 2,    108, 108),
    'arp':    (6, 2.5,   59,  84),
    'pluck':  (9, 4,    113,  85),
    'reed':  (10, 9,    540,  69),
    'air':    (7, 14,   300, 103),
    'accent': (6, 2,     62,  47),
    'sub':    (0, 5,    390,  32),
    'bass':   (5, 3,    157,  29),
    'edge':   (5, 2,     47,  24),
    'kick':   (1, .32,   78,  65),
    'thwip':  (3, .06,  1.4,   2),
    'shell':  (1, .39,   25,  21),
    'clap':   (2, .5,    19,  36),
    'snap':   (4, .4,    42,  40),
    'closed': (3, .4,   8.5,  14),
    'open':   (3, .6,    37,  47),
    'ride':   (3,  4,   134, 280),
    'swell':  (4, 1790,   0,  40),
    'lift':   (3, 1720,   0,  20),
    'wash':   (4,   5,  330, 670),
}

# Bass note, chord voicing, and singing line for each of the eight bars.
# Phrases are triples of sixteenth-note start, duration and MIDI pitch.
PHRASE = [
    (30, (54, 57, 61, 68), [(0, 4, 73), (6, 1, 76), (7, 4, 78), (12, 3, 81)]),
    (38, (50, 57, 61, 66), [(0, 6, 78), (7, 2, 76), (10, 3, 73), (14, 2, 69)]),
    (33, (52, 57, 61, 71), [(0, 3, 71), (3, 4, 73), (9, 2, 76), (12, 3, 73)]),
    (28, (52, 56, 59, 66), [(0, 6, 71), (7, 2, 68), (10, 2, 71), (12, 2, 73), (14, 2, 76)]),
    (30, (54, 57, 61, 64), [(0, 4, 73), (6, 1, 76), (7, 4, 78), (12, 2, 81), (14, 1, 83)]),
    (38, (50, 57, 61, 66), [(0, 6, 85), (6, 2, 81), (9, 2, 78), (12, 3, 76)]),
    (35, (47, 54, 57, 62), [(0, 4, 74), (6, 1, 73), (7, 3, 71), (11, 2, 69), (14, 2, 71)]),
    (28, (52, 56, 59, 64), [(0, 3, 68), (3, 5, 71), (9, 2, 73), (12, 3, 76)]),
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
    pump = [0.] * 192
    for bar in range(48):
        part, line = divmod(bar, 8)
        bass, chord, tune = PHRASE[line]
        # A change of harmony on the suspended bridge.
        if part == 3:
            bass, chord, _ = PHRASE[(1, 2, 3, 0, 1, 2, 6, 7)[line]]

        def note(bus, patch, t, length, pitch, volume, pan=0, lag=0):
            """Time in sixteenths, lag in frames. Noise pitch is playback speed."""
            start = bar * BAR + round(t * BEAT / 4) + lag
            blocks = round(min(length * BEAT / 4, FRAMES - start) // 16)
            if blocks <= 0 or volume == 0:
                return
            if PATCHES[patch][0] in (1, 2, 3, 4):
                step = round(pitch * 2**32 / WAVE)
            else:
                hz = 440 * 2 ** ((pitch - 69) / 12)
                step = round(hz * 2**32 / RATE)
            if PATCHES[patch][2]:
                assert blocks * 16 < PATCHES[patch][2] * 48 * 120
            assert 0 <= start < start + blocks * 16 <= FRAMES
            gains = [round(32768 * volume * (1 + sign * pan)**.5) for sign in (-1, 1)]
            bus.append(pack('<IHHIHH', start, blocks, patches[patch], step, *gains))

        # Stagger the chord onset across the stereo field.
        energy = (.86, .83, .91, 1., 1., .89)[part]
        if bar == 47:
            energy *= .66
        for i, tone in enumerate(chord):
            pan = (-1 if i & 1 else 1)
            note(wet, 'haze', 0, 19, tone - .071, .044 * energy, -.949*pan, 149*i)
            note(wet, 'haze', 0, 18, tone + .067, .044 * energy,  .949*pan, 173*i+423)
            if part in (1, 2, 4, 5):
                note(wet, 'glass', 0, 16.7, tone + .012, .032*energy, .23*pan, 320*i)
            if part in (0, 3):
                note(wet, 'key', i*.19, 12, tone, .069, .33*pan)
        # Refracted arpeggio. Alternating hands interlock under the lead.
        arps = (0, 2, 3, 1, 2, 1, 3, 2)
        for i, degree in enumerate(arps):
            if part == 3 and i % 2:
                continue
            if bar in (7, 15, 23, 31, 39, 47) and i > 5:
                continue
            pitch = chord[degree] + 12
            if line & 1 and i == 6:
                pitch = chord[0] + 24
            vel = (.102, .093, .052, .085, .064, .093)[part] * (1 if i%2 == 0 else .78)
            note(wet, 'pluck', i*2, 3.2, pitch, vel, -.62 if i%2 else .62)
            note(wet, 'arp', i*2, 1.9, pitch+.08, vel*.63, .68 if i%2 else -.68, 253)
            if part in (1, 4) and i in (0, 2, 3, 5, 7):
                note(wet, 'arp', 2*i+1.04, 1.4, chord[(degree+2)%4]+12,
                     vel*.76, .64 if i%2 else -.64)
        # Melody first appears as fragments, then a full detuned stack.
        if part in (2, 4) or (part == 5 and line < 4):
            for t, length, pitch in tune:
                if part == 4 and line == 7:
                    pitch += 12 if t < 10 else 0
                strength = .93 if length < 2 else 1.
                if part == 5:
                    strength *= .74
                note(wet, 'reed', t, length+.21, pitch, .088 * strength)
                note(wet, 'air', t, length+.44, pitch-.096, .055 * strength, -.87, 258)
                note(wet, 'air', t, length+.34, pitch+.083, .055 * strength,  .87, 467)
                note(wet, 'accent', t, length, pitch, .063 * strength)
                if part == 4:
                    note(wet, 'reed', t, length+.12, pitch-12, .056 * strength)
        if part in (0, 1, 3, 5) and (line % 2 or part == 3):
            for i, t in enumerate((0, 7, 12)):
                pitch = chord[(2, 3, 1)[i]] + 12
                if part == 3:
                    pitch += 12
                note(wet, 'chime', t, 6, pitch, .064, -.39 if i == 1 else .39)
                note(wet, 'key', t+.025, 8, pitch-.042, .102, .17 if i == 1 else -.17)

        # Bass. Hold long roots through the intro and break. Elsewhere the
        # two oscillators alternate octaves against a syncopated sub line.
        held = bar < 4 or part == 3 or bar >= 46
        if held:
            note(dry, 'sub', 0, 16, bass, .152 if bar != 47 else .087)
            note(dry, 'pluck', 0, 11, bass+12, .102)
        else:
            pulse = [(0, 1.85, 0), (2, 1.84, 0), (5, .99, 12), (6, 1.84, 0),
                     (8, 1.94, 0), (10, 1.8, 0), (13, 1., 12), (14, 1.85, 0)]
            if line in (3, 6):
                pulse[-2:] = [(12, 1., 0), (13, 1., 7), (14, 1.7, 12)]
            if line == 7:
                pulse = pulse[:6]
            for t, length, shift in pulse:
                pitch = bass + shift
                vel = .71 if shift else 1.
                note(dry, 'sub', t, length, pitch, .163*vel)
                note(dry, 'bass', t, length, pitch+.015, .083*vel)
                note(dry, 'edge', t, length, pitch+12, .075*vel, 0, 85)

        # Rhythm track. Kick starts on the visual pulse. Snare consists
        # of a tuned membrane, three staggered claps and a darker tail.
        kickbeats = (0, 1, 2, 3)
        if bar < 2 or bar == 47 or (part == 3 and line in (0, 6, 7)):
            kickbeats = ()
        elif bar < 4 or part == 3 or bar == 46:
            kickbeats = (0, 2)
        elif line == 7:
            kickbeats = (0, 1, 2)
        for beat in kickbeats:
            amp = .63 if held else 1.
            pump[bar*4 + beat] = .42 if held else .78
            note(drums, 'kick', beat*4, 2.81, 1., .663*amp)
            note(drums, 'thwip', beat*4, .09, 1., .129*amp)
        if line in (3, 6) and not held:
            note(drums, 'kick', 14.5, 1.28, 1.06, .37)

        def snare(t, amp):
            note(drums, 'shell', t, .655, 4.12, .314*amp)
            note(drums, 'snap', t, 1.95, 1.28, .54*amp, 0, 31)
            for i in range(3):
                note(drums, 'clap', t, (1.3 if i == 2 else .126),
                     1.02+i*.147, .203*amp, (-.44, .44, 0)[i], 432*i+81)
            note(wet, 'clap', t, 1.2, 1.12, .112*amp, -.35, 649)
        if bar >= 4 and not held:
            snare(4, 1.)
            if line != 7:
                snare(12, 1.)
            if line in (1, 5):
                snare(15, .26)
        elif part == 3 and 0 < line < 6:
            snare(8, .68)
        if (line == 7 and bar < 47) or bar == 30:
            for i, t in enumerate((8, 10, 11, 12, 13, 14, 14.5, 15)):
                if bar == 30 and i > 3:
                    break
                snare(t, .21 + i*.064)
        if 2 <= bar < 46 and part != 3:
            for i in range(4):
                if i == 3 and line == 7:
                    break
                note(drums, 'open', i*4+2, 1.8, 1.-i*.019, .067, -.36)
                note(drums, 'closed', i*4, .65, .94+i*.011, .034, .42)
                if bar >= 8:
                    note(drums, 'closed', i*4+3.06, .65, 1.-i*.023, .044, .59)
                    note(drums, 'closed', i*4+1.04, .53, .9+i*.013, .033, -.57)
        if part == 3 and line in (4, 5, 6):
            for i in range(8):
                note(drums, 'closed', i*2, .56, .863+i*.013, .052, -.52 if i%2 else .52)

        # Reverse swells and splashes mark the scene changes.
        if line == 7 and bar < 47:
            for pan in (-.87, .87):
                note(wet, 'swell', 0, 16, .86 + .21*pan, .254, pan)
                note(drums, 'lift', 0, 16, .81 + .18*pan, .032, pan)
        if line == 0:
            amp = .56 if part in (0, 3) else 1.
            note(wet, 'wash', 0, 15, 1.09, .237*amp, -.58)
            note(wet, 'wash', 0, 15, 1.31, .224*amp, .58, 404)
            note(wet, 'ride', 0, 6, .96, .061*amp, .56)
            note(wet, 'ride', 0, 6, .87, .056*amp, -.56, 223)

    p.label('mus_pump')
    p.raw(pack('<192f', *pump))
    p.label('mus_song')
    for bus in (wet, dry, drums):
        p.raw(b''.join(bus))
        p.u32(-1)
