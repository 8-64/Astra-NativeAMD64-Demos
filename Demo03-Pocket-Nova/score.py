"""POCKET NOVA • 120 BPM. All sounds come from one sine table and a noise seed."""
from math import tau
from struct import pack


def events():
    # A track has its own sixteenth-note cursor. The three special delta
    # bytes rewind, print the stereo echoes, and finish the mix.
    stream = bytearray()
    last = 0

    def rewind(code=255):
        nonlocal last
        stream.append(code)
        last = 0

    def note(at, key, length, volume, ratio=1, index=0):
        nonlocal last
        samples = int(length * 6000)
        step = round((440*2**((key-69)/12)) * (1<<21)/48000)
        mod = round(index * 333780/samples)
        gain = round(volume * 128/samples)
        assert 0 <= at-last < 253 and 0 < samples <= min(65535, (512-at)*6000)
        stream.extend(pack('<BHHBBB', at-last, samples, step, ratio, mod, gain))
        last = at

    # F#m(add9), Dmaj7, A, Eadd9. Leave room for the delayed notes.
    chords = [(30, (66,69,73,80)), (26, (66,69,73,78)),
              (33, (64,69,73,76)), (28, (64,68,71,78))]

    def harmony(bar):
        return chords[0 if bar == 31 else bar % 4]

    # Send the bells, pads and high lead through the stereo delay.
    for bar in range(32):
        chord = harmony(bar)[1]
        for i, index in enumerate((0,2,1,3,2,1,0,2)):
            if bar == 31 and i > 1:
                break
            note(16*bar + 2*i, chord[index], 3.8, 2000 if i%2 else 2600, 3, 1.15)
    rewind()
    for bar in range(32):
        if bar//4 in (0,2,4,6):
            for t in (0,8):
                for key in harmony(bar)[1][:3]:
                    note(16*bar+t, key-12, 9.5, 1200, 1, .6)
    rewind()
    for bar in (8,12,24,28):
        for t,k in [(0,81),(6,80),(10,76),(14,73),(19,76),(24,78),(30,73),
                    (32,76),(38,73),(42,71),(46,68),(52,71),(58,76)]:
            if bar == 28 and t >= 46:
                note(31*16, 78, 8, 3050, 2, .8)
                break
            note(bar*16+t, k, 6, 3050, 2, .8)
    rewind(254)

    # Dry bass and percussion. Drop out the low end in the middle eight
    # seconds, then let a drum fill pull the bass back in.
    for bar in range(32):
        root = harmony(bar)[0]
        if bar//4 == 4:
            continue
        if bar < 4 or bar == 31:
            note(bar*16, root, 10, 5300, 2, .5)
        else:
            for t in (0,2,3,6,8,10,11,14):
                note(bar*16+t, root+(12 if t%2 else 0), 1.98,
                     4500 if t%2 else 6800, 1, 1.05)
    rewind()
    for bar in range(4,32):
        if 16 <= bar < 19:
            continue
        for t in (0,4,8,12) if bar != 31 else (0,):
            note(bar*16+t, 80, 2.7, 11700, 255)
    rewind()
    for bar in range(6,31):
        if 16 <= bar < 19:
            continue
        for t in (4,10,12,14,15) if bar%4 == 3 else (4,12):
            note(bar*16+t, 54, .96, 6200, 2, .4)
            note(bar*16+t, 60, 1.5, 6900, 0)
    rewind()
    for bar in range(4,31):
        if 16 <= bar < 19:
            continue
        for t in (2,6,10,14):
            note(bar*16+t, 73, .65, 2900, 0)
            if bar//4 in (2,3,6) or bar%4 == 3:
                note(bar*16+t+1, 60, .22, 1320, 0)
    rewind(253)
    return stream


def score(p):
    h, here = p.hex, p.label
    here('synth')
    # R12 is the start of the mix, RBP is a sine table in the leading pad.
    h('49 89 fc 48 8d af 00 00 f8 ff 31 c9')
    here('m_sine')
    h('89 4c 24 fc db 44 24 fc d8 0d'); p.rel('m_angle')
    h('d9 fe d8 0d'); p.rel('m_amp')
    h('df 5c 4d 00 ff c1 80 fd 20');p.short('75','m_sine')
    h('48 8d 35');p.rel('m_stream')
    here('m_rewind')
    h('4d 89 e5')
    here('m_event')
    h('0f b6 06 48 ff c6 3c fd')
    p.short('72','m_note')
    p.short('74','m_finish')
    h('3c ff');p.short('74','m_rewind')
    # Two cross-channel taps at a dotted eighth and a slightly offset quarter.
    h('4c 89 e7 b9');p.u32(3072000)
    here('m_room')
    h('66 8b 87'); p.u32(2-18000*4)
    h('66 d1 f8 66 01 07 66 8b 87'); p.u32(-23600*4)
    h('66 d1 f8 66 01 47 02 48 83 c7 04')
    p.short('e2','m_room')
    p.short('eb','m_rewind')
    here('m_finish')
    # Fade both channels across the last 16,384 frames.
    h('49 8d bc 24');p.u32(4*3072000-65536)
    h('b9 00 80 00 00')
    here('m_tail')
    h('0f bf 07 0f af c1 c1 f8 0f 66 ab')
    p.short('e2','m_tail')
    h('89 4f fc c3')
    here('m_note')
    # R13 advances by the time delta. EDX is Q0.32 cycles per sample.
    h('69 c0 c0 5d 00 00 49 01 c5 4c 89 ef')
    h('0f b7 0e 0f b7 56 02 c1 e2 0b 89 d3 f7 db')
    h('44 0f b6 46 04 44 0f b6 4e 05 44 0f b6 56 06 48 83 c6 07')
    here('m_voice')
    h('01 d3 89 d8 45 85 c0');p.short('74','m_noise')
    h('41 80 f8 ff');p.short('75','m_fm')
    # Kick pitch falls exponentially towards 48 Hz.
    h('89 d0 c1 e8 09 29 c2 81 c3');p.u32(round(48*2**32/48000))
    h('89 d8');p.short('eb','m_carrier')
    here('m_fm')
    # FM depth falls with the amplitude envelope.
    h('41 0f af c0 c1 e8 13 0f bf 44 45 00 0f af c1 c1 f8 04 41 0f af c1 01 d8')
    here('m_carrier')
    h('c1 e8 13 0f bf 44 45 00');p.short('eb','m_mix')
    here('m_noise')
    h('69 db 0d 66 19 00 89 d8 c1 f8 10')
    here('m_mix')
    h('0f af c1 c1 f8 08 41 0f af c2 c1 f8 0e')
    h('66 01 07 66 01 47 02 48 83 c7 04')
    p.short('e2','m_voice')
    h('e9');p.rel('m_event')
    here('m_angle');p.raw(pack('<f',tau/8192))
    here('m_amp');p.raw(pack('<f',32767))
    here('m_stream');p.raw(events())
