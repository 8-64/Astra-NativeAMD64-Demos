"""The camera clock, tile entry points and final phosphor pass."""
from struct import pack
from math import cos,pi
from .lanes import Lanes
from .extras import kaleido,ducks

OSC = {
    'ts':(.433,.28), 'tc':(.433,1.85079633),
    'sway':(.52,0), 'bob':(.83,1.3), 'slow':(.32,-2.4), 'sweep':(.23,-1.7),
    'sn':(.67,0), 'cs':(.67,1.57079633), 'sn2':(.37,.2), 'cs2':(.37,1.77079633),
    'deep':(.14,-1.05),
}


# World-space orbits for the ray tracer.
for i in range(5):
    phase=i*2*pi/5.
    OSC['cx%d'%i] = (.94,phase+pi/2.)
    OSC['cy%d'%i] = (1.61,phase*2.)
    OSC['cz%d'%i] = (.94,phase)


def uniforms(p):
    # Once per frame. EBX is the soundtrack position in sample frames.
    h, rel = p.hex, p.rel
    p.bss('part',4,4)
    p.bss('power',4,4)
    p.bss('levels',64)
    # Centre a 2048-frame stereo RMS window on sample EBX, rounding only
    # the meter inputs to BF16. The audio itself stays full-precision.
    p.label('meter')
    h('89 d8 31 d2 2d 00 04 00 00 0f 42 c2 48 8d 04 c5');p.ptr('music')
    h('b9 80 00 00 00 62 f1 7c 48 57 c0')
    p.label('rms')
    h('62 f1 7c 48 10 08 62 f2 77 48 72 50 01 62 f2 6e 48 52 c2')
    h('48 05 80 00 00 00 ff c9 0f 85');rel('rms')
    h('62 f1 7c 48 29 05');rel('levels')
    h('c5 f8 77 0f 57 c0')
    for offset in range(0,64,16):
        h('0f 58 05');rel('levels',offset)
    h('f2 0f 7c c0 f2 0f 7c c0 f3 0f 51 c0 f3 0f 59 05');rel('normalize')
    h('f3 0f 11 05');rel('power')
    spectrum(p)
    for name in ['time','beat','fade','kick'] + list(OSC):
        p.bss(name,4,4)
    h('89 d8 31 d2 b9');p.u32(576000);h('f7 f1 89 05');rel('part')
    h('f3 0f 2a c2 f3 0f 59 05');rel('tick')
    h('f3 0f 11 05');rel('time')
    h('f3 0f 10 0d');rel('bar_end')
    h('f3 0f 5c c8 f3 0f 5d c8 f3 0f 59 0d');rel('fade_rate')
    h('f3 0f 5d 0d');rel('one')
    h('f3 0f 11 0d');rel('fade')
    h('89 d0 31 d2 b9');p.u32(18000);h('f7 f1 f3 0f 2a c2 f3 0f 59 05');rel('beat_rate')
    h('f3 0f 11 05');rel('beat')
    h('f3 0f 10 0d');rel('one')
    h('f3 0f 5c c8 f3 0f 59 c9 f3 0f 59 c9 f3 0f 59 c9 f3 0f 11 0d');rel('kick')
    for name in OSC:
        h('d9 05');rel('time')
        h('d8 0d');rel('freq_'+name)
        h('d8 05');rel('phase_'+name)
        h('d9 fe d9 1d');rel(name)


def spectrum(p):
    # Sixteen Goertzel resonators. The mono analysis window is shared with
    # the BF16 meter. Integer periods in the window keep leakage modest.
    h=p.hex
    v=Lanes(p)
    p.bss('bars',64)
    h('48 2d 00 40 00 00 b9 00 08 00 00')
    v.z(0x10,0,0,'coeff',full=True)
    v.z(0x57,1,1,1)
    v.z(0x57,2,2,2)
    p.label('goertzel')
    h('62 f2 7d 48 18 18 62 f1 64 58 58 58 01')
    v.sub(3,3,2)
    v.mad(3,0,1)
    v.put(2,1)
    v.put(1,3)
    h('48 83 c0 08 ff c9 0f 85');p.rel('goertzel')
    v.dot2(3,1,2)
    v.mul(1,1,2)
    v.msub(3,1,0)
    v.root(3,3)
    v.z(0x59,3,3,'weights',full=True)
    v.root(3,3)
    h('62 f1 7c 48 29 1d');p.rel('bars')
    h('c5 f8 77')


def finish(v):
    # Slight lens falloff, subtle low amplitude CRT mask, scene fade.
    v.square(10,0)
    v.mul(10,10,.38)
    v.mad(10,1,1)
    v.scale(10,10,-.225,1.08)
    # RMS modulates light output. Keep the shadow level stable in quiet bars.
    v.put(11,'power')
    v.scale(11,11,.42,.921)
    v.mul(10,10,11)
    v.mul(10,10,'fade')
    v.mul(10,10,6)
    for i in [2,3,4]:
        v.mul(i,i,10)
        v.high(i,i,0.)
        v.low(i,i,255.)
        v.integer(i,i)
    # Assemble B,G,R,A in parallel. Shift amounts are immediate bytes.
    v.p.hex('62 f1 65 48 72 f3 08 62 f1 6d 48 72 f2 10')
    v.z(0xeb,4,4,3,1,1)
    v.z(0xeb,4,4,2,1,1)
    v.z(0xeb,4,4,pack('<I',0xff000000),1,1)
    v.p.hex('62 f1 7d 48 7f 26')   # 64-byte aligned scanout


def raster(p, scenes):
    values = dict(normalize=1./64.,tick=1/48000, bar_end=12., fade_rate=5.0, one=1., beat_rate=1/18000)
    for name,(f,ph) in OSC.items():
        values['freq_'+name] = f
        values['phase_'+name] = ph
    for name,k in values.items():
        p.label(name)
        p.raw(pack('<f',k))
    p.align(64)
    p.label('coeff')
    bins = (2,3,4,5,7,10,14,20,28,40,57,81,114,161,256,420)
    p.raw(pack('<16f', *(2*cos(2*pi*i/2048) for i in bins)))
    p.label('weights')
    p.raw(pack('<16f', *(0.00176 * (i/2.)**.52 for i in bins)))
    p.label('lanes')
    p.raw(pack('<16f', *(i+.5-640 for i in range(16))))
    p.label('offsets')
    # Centre sample, then four points on a rotated grid.
    p.raw(pack('<10f',0.,0.,-.375,-.125,.125,-.375,.375,.125,-.125,.375))
    p.label('scans')
    p.raw(pack('<ff',1.,.959))
    v = Lanes(p)
    h, rel = p.hex, p.rel
    p.align(16)
    p.label('tile')
    # Three unaligned 64-byte accumulators on each thread's own stack.
    h('48 81 ec c0 00 00 00 44 8b 1d');rel('aa')
    # edi = first of 4 rows, r8d = first row after this job, rsi = destination
    h('69 f7');p.u32(5120);h('48 81 c6');p.ptr('pixels')
    h('44 8d 47 04 8b 05');rel('part')
    for i in range(7):
        h('83 f8');p.raw(bytes([i]));h('0f 84');rel('row%d'%i)
    h('e9');rel('row7')
    for i,scene in enumerate(scenes):
        p.align(16)
        p.label('row%d'%i)
        h('31 c9 89 f8 83 e0 01 44 8b 0c 85');p.ptr('scans')
        # r9d holds the scanline gain for the row.
        p.label('pack%d'%i)
        h('45 89 da 45 85 d2 0f 84');rel('subpixel%d'%i)
        h('62 f1 6d 48 ef d2 62 f1 7c 48 11 14 24 62 f1 7c 48 11 54 24 01 62 f1 7c 48 11 54 24 02')
        p.label('subpixel%d'%i)
        h('62 f2 7d 48 7c c1 62 f2 7d 48 7c cf')
        v.real(0,0)
        v.real(1,1)
        v.z(0x58,0,0,'lanes',full=True)
        h('62 b1 7c 58 58 04 d5');p.ptr('offsets')
        h('62 b1 74 58 58 0c d5');p.ptr('offsets',4)
        v.mul(0,0,1./360.)
        v.scale(1,1,-1./360.,359.5/360.)
        # The two overlay kernels are shared across scenes. Skip the calls
        # entirely with audience effects off. Only ZMM registers are touched.
        h('f6 05');rel('effects',-1);h('02 74 05 e8');rel('prism')
        scene(v)
        h('f6 05');rel('effects',-1);h('01 74 05 e8');rel('floaties')
        h('45 85 d2 0f 84');rel('resolve%d'%i)
        h('62 f1 6c 48 58 14 24 62 f1 64 48 58 5c 24 01 62 f1 5c 48 58 64 24 02')
        h('41 ff ca 0f 84');rel('avg%d'%i)
        h('62 f1 7c 48 11 14 24 62 f1 7c 48 11 5c 24 01 62 f1 7c 48 11 64 24 02')
        h('e9');rel('subpixel%d'%i)
        p.label('avg%d'%i)
        for reg in (2,3,4):
            v.mul(reg,reg,.25)
        p.label('resolve%d'%i)
        h('62 d2 7d 48 7c f1') # broadcast scanline gain into zmm6
        finish(v)
        h('48 83 c6 40 83 c1 10 81 f9');p.u32(1280)
        h('0f 82');rel('pack%d'%i)
        h('ff c7 44 39 c7 0f 82');rel('row%d'%i)
        h('48 81 c4 c0 00 00 00 c3')
    p.label('prism')
    kaleido(v)
    h('c3')
    p.label('floaties')
    ducks(v)
    h('c3')
    v.tail()
