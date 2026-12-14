"""ION DRIFT. Two original wordmarks built from sloped spans.

All rendering, interpolation, motion and shading happen in the executable.
The glyph pen gives each trapezoid as y0, y1, left0, right0, left1, right1.
"""
from struct import pack


def titles(p):
    p.label('titles')
    # RDI is the start of the 1280x720 framebuffer. ESI counts stereo frames.
    # Run during the first and last 12 beats. 375 audio frames per tick.
    p.hex('81 fe'); p.u32(270000)
    p.hex('b9'); p.ptr('ty_intro')
    p.hex('0f 82'); p.rel('ty_start')
    p.hex('81 ee'); p.u32(4050000)
    p.hex('73 01 c3 b9'); p.ptr('ty_outro')
    p.label('ty_start')
    p.hex('53 55 41 54 41 55 41 56 41 57 49 89 ff 41 89 ce')
    p.hex('89 f0 31 d2 b9 77 01 00 00 f7 f1')
    p.hex('b9 d0 02 00 00 29 c1 39 c1 0f 47 c8 41 89 cc')
    # Shine makes a pass every bar. EBP holds its current horizontal position.
    p.hex('31 d2 b9 f0 00 00 00 f7 f1 6b ea 09 81 ed bc 01 00 00')

    # Six fractional bits for subpixel coverage. ZMM3..8 hold the pixel unit,
    # paired weights, RGB replication constant, shine radius and 16-pixel step.
    p.hex('b8 40 00 00 00 62 f2 7d 48 7c d8')
    p.hex('b8 ff 00 ff 00 62 f2 7d 48 7c e0')
    p.hex('b8 40 00 40 00 62 f2 7d 48 7c e8')
    p.hex('b8 01 01 01 00 62 f2 7d 48 7c f0')
    p.hex('b8 00 1c 00 00 62 f2 7d 48 7c f8')
    p.hex('b8 00 04 00 00 62 72 7d 48 7c c0')
    p.hex('62 a1 7d 40 ef c0')
    p.hex('bb'); p.ptr('ty_layers')
    p.label('ty_pass')
    p.hex('45 89 f5')
    p.label('ty_trap')
    # ECX = current row, ESI = number of scanlines. R8D, R9D are the edges
    # in 16.16 fixed point and R10D, R11D their increments. Sample at y + .5.
    p.hex('41 0f b6 75 03 41 0f b6 4d 02 29 ce 0f 84'); p.rel('ty_next')
    p.hex('45 0f b6 45 04 41 0f b6 45 06 44 29 c0 c1 e0 10 99 f7 fe')
    p.hex('41 89 c2 d1 f8 41 c1 e0 10 41 01 c0')
    p.hex('45 0f b6 4d 05 41 0f b6 45 07 44 29 c8 c1 e0 10 99 f7 fe')
    p.hex('41 89 c3 d1 f8 41 c1 e1 10 41 01 c1')
    p.hex('41 0f b7 45 00 c1 e0 10 83 f9 78 0f 83'); p.rel('ty_upright')
    p.hex('ba 78 00 00 00 29 ca c1 e2 0e 01 d0 2d 00 20 00 00')
    p.hex('41 81 ea 00 40 00 00 41 81 eb 00 40 00 00')
    p.label('ty_upright')
    p.hex('41 01 c0 41 01 c1')
    p.label('ty_row')
    # Time-staggered slices interlock on entry and peel apart on exit.
    p.hex('89 c8 c1 e8 03 6b c0 0b 83 e0 1f 83 c0 49 44 29 e0')
    p.hex('7f 04 31 c0 eb 0d 0f af c0 c1 e8 02 f6 c1 08 74 02 f7 d8')
    p.hex('c1 e0 10 03 03 89 c2 44 01 c0 2b 43 08 44 01 ca 03 53 08')
    # Clamp the 26.6 span before touching memory. Skip fully off-screen rows.
    p.hex('c1 f8 0a c1 fa 0a 31 ff 85 c0 0f 48 c7 bf 00 40 01 00')
    p.hex('39 fa 0f 4f d7 39 d0 0f 8d'); p.rel('ty_advance')
    p.hex('62 f2 7d 48 7c c0 62 f2 7d 48 7c ca 83 e0 c0')
    p.hex('62 f2 7d 48 7c d0 62 f1 6d 48 fe 15'); p.rel('ty_lanes')
    p.hex('c1 e8 06 8b 7b 04 01 cf 69 ff 00 05 00 00 01 c7 49 8d 3c bf')
    p.hex('8b 43 0c ba 00 10 00 00 85 c0 75 0b 8b 04 8d'); p.ptr('ty_glass')
    p.hex('89 ea 29 ca c1 e2 06')
    p.hex('62 72 7d 48 7c c8 62 72 7d 48 7c d2')

    p.label('ty_pixels')
    # 16 horizontal pixels per iteration. Find the subpixel distance to the
    # closest boundary, clamp to [0,64], duplicate (64-a,a) for BG and RA.
    p.hex('62 71 6d 48 fa d8 62 71 75 48 fa e2 62 71 25 48 fe db')
    p.hex('62 52 25 48 39 dc 62 72 25 48 39 db 62 32 25 48 3d d8')
    p.hex('62 72 25 48 40 dc 62 71 25 48 fe dd')
    p.hex('62 51 25 48 62 e3 62 51 25 48 6a eb')
    # Reflect a moving diagonal strip light. Saturating byte addition clips
    # each color channel independently at full brightness.
    p.hex('62 51 6d 48 fa f2 62 52 7d 48 1e f6 62 51 45 48 fa f6')
    p.hex('62 32 0d 48 3d f0 62 d1 0d 48 72 d6 06 62 72 0d 48 40 f6')
    p.hex('62 51 35 48 dc f6')
    # Interleave old and new BGRA. VPMADDUBSW combines the two weighted
    # channels. Keep one partial vector masked at the end of each scanline.
    p.hex('62 f3 6d 48 1f c9 01 62 71 7e c9 6f 3f')
    p.hex('62 51 05 48 60 de 62 51 05 48 68 fe')
    p.hex('62 52 25 48 04 dc 62 52 05 48 04 fd')
    p.hex('62 d1 25 48 71 d3 06 62 d1 05 48 71 d7 06')
    p.hex('62 51 25 48 67 ff 62 71 7e 49 7f 3f')
    p.hex('62 d1 6d 48 fe d0 48 83 c7 40 62 f3 6d 48 1f c9 01')
    p.hex('c5 f8 98 c9 0f 85'); p.rel('ty_pixels')
    p.label('ty_advance')
    p.hex('45 01 d0 45 01 d9 ff c1 ff ce 0f 85'); p.rel('ty_row')
    p.hex('41 83 c5 08 e9'); p.rel('ty_trap')
    p.label('ty_next')
    p.hex('83 c3 10 81 fb'); p.ptr('ty_caption')
    p.hex('75 04 45 8d 75 08 81 fb'); p.ptr('ty_done')
    p.hex('0f 82'); p.rel('ty_pass')
    p.hex('c5 f8 77 41 5f 41 5e 41 5d 41 5c 5d 5b c3')

    p.align(64)
    p.label('ty_lanes')
    p.raw(pack('<16I', *(64*i for i in range(16))))
    p.label('ty_layers')

    def layer(dx, dy, pad, color):
        p.raw(pack('<iiiI', int(dx*65536), 274 + dy, int(pad*65536), color))

    layer(-4, 12, 3, 0xfffc4655)
    layer(-3, 10, 4, 0xff1a1033)
    layer(-1,  6, 4, 0xff1a1033)
    layer( 0,  2, 4, 0xff1a1033)
    layer( 1, -3, 3, 0xff1a1033)
    layer(-1,  5, 1, 0xffae4384)
    layer(-1,  3, 1, 0xff503381)
    layer( 0, -1, 1, 0xffffffff)
    layer( 0,  0, 0, 0)
    p.label('ty_caption')
    layer( 0,  1, 1, 0xff110d27)
    layer( 0, -1, 1, 0xff110d27)
    layer( 0,  0, 0, 0xfffff4d0)
    p.label('ty_done')

    # A stylised sky, bright horizon, sharp edge and warm ground reflection.
    p.label('ty_glass')
    stops = [
        (0, 0xffffff), (3, 0xe9ffff), (18, 0xb9edff), (41, 0x74bfff),
        (54, 0x6250ba), (57, 0x1f195a), (58, 0xfffaff), (60, 0xffe6ec),
        (69, 0xff93ad), (89, 0xfa446e), (110, 0xff9951), (119, 0xfff5aa),
    ]
    for (a, c0), (b, c1) in zip(stops, stops[1:]):
        for y in range(a, b):
            p.raw(bytes(round(((c0 >> s & 255)*(b-y) + (c1 >> s & 255)*(y-a))/(b-a))
                        for s in (0, 8, 16)) + b'\xff')
    p.u32(0xff000000 | stops[-1][1])
    p.label('ty_intro')
    _word(p, 'ION DRIFT')
    _caption(p, 'RYZEN 9  //  7900X3D')
    p.label('ty_outro')
    _word(p, 'PURE HEX')
    _caption(p, 'GREETINGS TO THE SCENE')

# Width, followed by trapezoids. Four coordinates denote a rectangle.
_BOWL = [
    (0, 27, 24, 110, 0, 136),
    (27, 35, 0, 44, 0, 36), (27, 35, 92, 136, 100, 136),
    (35, 85, 0, 36), (35, 85, 100, 136),
    (85, 93, 0, 36, 0, 44), (85, 93, 100, 136, 92, 136),
    (93, 120, 0, 136, 24, 110),
]
_LOOP = [
    (0, 26, 0, 110, 0, 136),
    (26, 31, 0, 36), (26, 31, 94, 136, 99, 136),
    (31, 49, 0, 36), (31, 49, 99, 136),
    (49, 54, 0, 36), (49, 54, 99, 136, 94, 136),
    (54, 76, 0, 136, 0, 114),
]
_LETTERS = {
    ' ': (35, []),
    'I': (38, [(0, 120, 0, 38)]),
    'O': (136, _BOWL),
    'N': (143, [(0, 120, 0, 35), (0, 120, 108, 143),
                (0, 120, 0, 41, 101, 142)]),
    'D': (136, [(0, 27, 0, 105, 0, 136), (27, 93, 0, 37),
                (27, 35, 91, 136, 99, 136), (35, 85, 99, 136),
                (85, 93, 99, 136, 91, 136), (93, 120, 0, 136, 0, 105)]),
    'R': (140, _LOOP + [(76, 120, 0, 36), (76, 120, 59, 103, 95, 140)]),
    'F': (121, [(0, 29, 0, 121, 0, 109), (29, 49, 0, 37),
                (49, 76, 0, 105, 0, 94), (76, 120, 0, 37)]),
    'T': (130, [(0, 30, 0, 130, 0, 118), (30, 120, 44, 82)]),
    'P': (136, _LOOP + [(76, 120, 0, 36)]),
    'U': (136, [(0, 85, 0, 36), (0, 85, 100, 136)] + _BOWL[-3:]),
    'E': (124, [(0, 27, 0, 124, 0, 113), (27, 47, 0, 37),
                (47, 73, 0, 104), (73, 93, 0, 37), (93, 120, 0, 113, 0, 124)]),
    'H': (136, [(0, 46, 0, 37), (0, 46, 99, 136), (46, 74, 0, 136),
                (74, 120, 0, 37), (74, 120, 99, 136)]),
    'X': (148, [(0, 120, 0, 46, 102, 148), (0, 120, 102, 148, 0, 46)]),
}


def _word(p, word):
    gap = 13
    width = sum(_LETTERS[c][0] + gap for c in word) - gap
    x = 640 - (width + 30)//2
    for ch in word:
        w, spans = _LETTERS[ch]
        for coords in spans:
            if len(coords) == 4:
                coords = coords + coords[2:]
            p.raw(pack('<H6B', x, *coords))
        x += w + gap
    p.raw(bytes(8))


# Caption pen. The five low bits in each row describe the five columns.
_TYPE = {
    'R': (30, 17, 17, 30, 20, 18, 17), 'Y': (17, 17, 10, 4, 4, 4, 4),
    'Z': (31, 1, 2, 4, 8, 16, 31), 'E': (31, 16, 16, 30, 16, 16, 31),
    'N': (17, 25, 25, 21, 19, 19, 17), '9': (14, 17, 17, 15, 1, 1, 14),
    '/': (1, 1, 2, 4, 8, 16, 16), '7': (31, 1, 2, 4, 8, 8, 8),
    '0': (14, 17, 17, 17, 17, 17, 14), 'X': (17, 17, 10, 4, 10, 17, 17),
    '3': (30, 1, 1, 14, 1, 1, 30), 'D': (30, 17, 17, 17, 17, 17, 30),
    'G': (15, 16, 16, 23, 17, 17, 14), 'T': (31, 4, 4, 4, 4, 4, 4),
    'I': (14, 4, 4, 4, 4, 4, 14), 'S': (15, 16, 16, 14, 1, 1, 30),
    'O': (14, 17, 17, 17, 17, 17, 14), 'H': (17, 17, 17, 31, 17, 17, 17),
    'C': (15, 16, 16, 16, 16, 16, 15), ' ': (),
}


def _caption(p, text):
    scale, pitch, y = 2, 21, 168
    x = 640 - ((len(text)-1)*pitch + 5*scale)//2
    for c in text:
        rows = _TYPE[c]
        # Combine touching cells into vertical or horizontal rectangles.
        cells = {(i, j) for j, bits in enumerate(rows) for i in range(5) if bits & 16 >> i}
        while cells:
            i, j = min(cells)
            w = h = 1
            while (i+w, j) in cells:
                w += 1
            while all((u, j+h) in cells for u in range(i, i+w)):
                h += 1
            cells -= {(u, v) for u in range(i, i+w) for v in range(j, j+h)}
            a, b = scale*i, scale*(i+w)
            p.raw(pack('<H6B', x, y+scale*j, y+scale*(j+h), a, b, a, b))
        x += pitch
    for origin in (x + 12, 1280 - x - 122):
        p.raw(pack('<H6B', origin, y+6, y+8, 0, 110, 0, 110))
    p.raw(bytes(8))
