"""POCKET NOVA • SDL2 shell, clock, and raw capture. All opcodes are literal."""
from struct import pack

W, H, RATE = 1280, 720, 48000
SAMPLES = RATE * 64
SIZE = W*H*4
CODE, RW = 0x400000, 0x410000
GOT, PRISMS = RW + 32, RW + 272
WINDOW, RENDERER, EVENT = RW+512, RW+520, RW+544
MUSIC, PIXELS = 0x500000, 0x1200000
END = PIXELS + SIZE


def player(p):
    h, u, label, ptr, j = p.hex, p.u32, p.label, p.ptr, p.short
    def branch(op, dest):
        h(op)
        p.rel(dest)
    functions = []
    def lib(name):
        if name not in functions:
            functions.append(name)
        p.raw(bytes([0xff, 0x55, functions.index(name)*8]))

    # RDI = argv. Generate the score in advance, with no samples on disk.
    label('main')
    # Require OSXSAVE, all ZMM state and AVX-512F before entering draw.
    h('57 b8'); u(1); h('0f a2 0f ba e1 1b'); branch('0f 83','bad')
    h('31 c9 0f 01 d0 24 e6 3c e6'); branch('0f 85','bad')
    h('b8'); u(7); h('31 c9 0f a2 0f ba e3 10'); branch('0f 83','bad')
    h('c6 04 25'); u(PRISMS); h('44')
    h('31 ff be'); ptr('parallel')
    branch('ff 15',RW+8)
    h('48 85 c0'); branch('0f 84','bad')
    h('48 89 04 25'); u(RW+256)
    h('bf'); u(MUSIC); branch('e8','synth')
    h('48 8b 04 24 48 8b 40 08 31 db 48 85 c0')
    branch('0f 84','window')
    h('0f b6 18 80 fb 61')
    j('72','number')
    h('80 78 01 00'); branch('0f 85','bad')
    h('80 fb 61'); j('75','pictures')
    h('be'); u(MUSIC); h('ba'); u(4*SAMPLES)
    branch('e9','output')
    label('pictures')
    h('45 31 e4 80 fb 76')
    j('74','video')
    h('80 fb 66'); branch('0f 84','window')
    h('80 fb 74'); branch('0f 85','bad')
    branch('e9','window')
    label('number')
    h('83 eb 30 83 fb 06'); branch('0f 87','bad')
    h('0f b6 48 01 83 e9 30 83 f9 09'); branch('0f 87','bad')
    h('48 89 c2 6b db 0a 8d 04 19 83 f8 40'); branch('0f 83','bad')
    # Optional trailing k applies the live kaleidoscope switch to a still.
    h('80 7a 02 00')
    j('74','seconds')
    h('66 83 7a 02 6b'); branch('0f 85','bad')
    h('f6 14 25'); u(PRISMS)
    label('seconds')
    h('44 69 e0'); u(RATE)
    label('video')
    h('44 89 e7'); branch('e8','draw')
    h('be'); u(PIXELS); h('ba'); u(SIZE)
    label('output')
    h('bf'); u(1); h('89 f8 0f 05 48 83 f8 fc')
    j('74','output')
    h('48 85 c0'); branch('0f 8e','bad')
    h('48 01 c6 29 c2'); j('75','output')
    h('80 fb 76'); branch('0f 85','ok')
    h('41 81 c4'); u(RATE//60); h('41 81 fc'); u(SAMPLES)
    j('72','video')
    branch('e9','ok')

    # Bind the SDL calls in order. EBP anchors their short displacements.
    label('window')
    h('bd'); u(GOT); h('41 bc'); ptr('names')
    label('resolve')
    h('31 ff 44 89 e6'); branch('ff 15',RW+8)
    h('48 85 c0'); branch('0f 84','bad')
    h('48 89 45 00 83 c5 08 44 89 e7 31 c0 83 c9 ff f2 ae 41 89 fc 80 3f 00')
    j('75','resolve')
    h('bd'); u(GOT)
    h('bf'); u(0x21); lib('Init')
    h('85 c0'); branch('0f 85','bad')
    h('31 d2 80 fb 66'); j('75','normal')
    h('ba'); u(0x1001)
    label('normal')
    h('bf'); u(W); h('be'); u(H); h('b9'); u(WINDOW); h('41 b8'); u(RENDERER)
    lib('CreateWindowAndRenderer')
    h('85 c0'); branch('0f 85','bad')
    h('48 8b 3c 25'); u(WINDOW); h('be'); ptr('title'); lib('SetWindowTitle')
    h('31 ff'); lib('ShowCursor')
    h('4c 8b 3c 25'); u(RENDERER)
    h('4c 89 ff be'); u(W); h('ba'); u(H); lib('RenderSetLogicalSize')
    h('4c 89 ff be'); u(0x16161804); h('ba'); u(1)
    h('b9'); u(W); h('41 b8'); u(H); lib('CreateTexture')
    h('49 89 c6 48 85 c0'); branch('0f 84','bad')

    # Missing audio devices leave the show on the same millisecond clock.
    h('bf'); u(16); lib('InitSubSystem')
    h('85 c0'); j('75','start')
    h('31 ff 31 f6 ba'); ptr('audio'); h('31 c9 45 31 c0'); lib('OpenAudioDevice')
    h('85 c0'); j('74','start')
    h('41 89 c5 89 c7 be'); u(MUSIC); h('ba'); u(4*SAMPLES); lib('QueueAudio')
    h('44 89 ef 31 f6'); lib('PauseAudioDevice')

    label('start')
    lib('GetTicks'); h('41 89 c4')
    label('poll')
    h('bf'); u(EVENT); lib('PollEvent')
    h('85 c0'); j('74','advance')
    h('8b 04 25'); u(EVENT); h('3d'); u(0x100); j('74','done')
    h('3d'); u(0x300); j('75','poll')
    h('8b 04 25'); u(EVENT+20)
    h('83 f8 1b'); j('74','done')
    h('83 f8 20'); j('75','poll')
    h('80 3c 25'); u(EVENT+13); h('00'); j('75','poll')
    h('f6 14 25'); u(PRISMS); j('eb','poll')
    label('advance')
    lib('GetTicks'); h('44 29 e0 3d'); u(64000); j('73','done')
    h('6b f8 30'); branch('e8','draw')
    h('4c 89 f7 31 f6 ba'); u(PIXELS); h('b9'); u(W*4); lib('UpdateTexture')
    h('4c 89 ff 4c 89 f6 31 d2 31 c9'); lib('RenderCopy')
    h('4c 89 ff'); lib('RenderPresent')
    h('80 fb 74'); branch('0f 85','poll')
    label('done')
    lib('Quit')
    label('ok')
    h('31 ff'); j('eb','exit')
    label('bad')
    hint = b'nova [f|a|v|t|00..63[k]]  /  AVX-512F\n'
    h('bf'); u(2); h('b8'); u(1); h('be'); ptr('usage'); h('ba'); u(len(hint)); h('0f 05')
    h('bf'); u(1)
    label('exit')
    h('b8'); u(231); h('0f 05')

    label('usage'); p.raw(hint)
    label('parallel'); p.raw(b'GOMP_parallel\0')
    label('audio')
    p.raw(pack('<iHBBH22x', RATE, 0x8010, 2, 0, 1024))
    label('title')
    p.raw(b'POCKET NOVA  /  SPACE flips the prism  /  ESC exits\0')
    label('names')
    assert len(functions) <= 16
    for name in functions:
        p.raw(('SDL_'+name).encode()+b'\0')
    p.raw(b'\0')
