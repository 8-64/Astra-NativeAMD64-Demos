"""Instrument overlay for CPU HEATER. All code and type are generated here."""
from struct import pack
from .kernels import PROFILES

W, H = 1280, 720
COAL, IVORY, ASH, ORANGE, GOLD = 0x130e10, 0xfff1de, 0xe7cbbc, 0xff6429, 0xffb451

# Five bits per row. The caret is the raised temperature degree sign.
TYPE = {
    '0': (14,17,19,21,25,17,14), '1': (4,12,4,4,4,4,14),
    '2': (30,1,1,14,16,16,31), '3': (30,1,1,14,1,1,30),
    '4': (2,6,10,18,31,2,2), '5': (31,16,16,30,1,1,30),
    '6': (14,16,16,30,17,17,14), '7': (31,1,2,4,8,8,8),
    '8': (14,17,17,14,17,17,14), '9': (14,17,17,15,1,1,14),
    'A': (14,17,17,31,17,17,17), 'B': (30,17,17,30,17,17,30),
    'C': (15,16,16,16,16,16,15), 'D': (30,17,17,17,17,17,30),
    'E': (31,16,16,30,16,16,31), 'F': (31,16,16,30,16,16,16),
    'G': (15,16,16,19,17,17,15), 'H': (17,17,17,31,17,17,17),
    'I': (14,4,4,4,4,4,14), 'K': (17,18,20,24,20,18,17),
    'L': (16,16,16,16,16,16,31), 'M': (17,27,21,21,17,17,17),
    'N': (17,25,25,21,19,19,17), 'O': (14,17,17,17,17,17,14),
    'P': (30,17,17,30,16,16,16), 'Q': (14,17,17,17,21,18,13),
    'R': (30,17,17,30,20,18,17), 'S': (15,16,16,14,1,1,30),
    'T': (31,4,4,4,4,4,4), 'U': (17,17,17,17,17,17,14),
    'V': (17,17,17,17,17,10,4), 'W': (17,17,17,21,21,27,17),
    'X': (17,17,10,4,10,17,17), 'Y': (17,17,10,4,4,4,4),
    'Z': (31,1,2,4,8,16,31), '^': (12,18,18,12,0,0,0),
    '.': (0,0,0,0,0,6,6), ':': (0,4,4,0,4,4,0),
    '/': (1,1,2,4,8,16,16), '-': (0,0,0,31,0,0,0),
    ' ': (0,)*7,
}


def _plate():
    """Ink runs for the slanted wordmark, fire emblem, controls and trim."""
    groups = {}

    def box(x, y, w, h, color, group='hud_art'):
        assert 0 <= x < x+w <= W and 0 <= y < y+h <= H
        groups.setdefault(group, []).append((4*(y*W+x), w, h, color | 0xff000000))

    fire = (
        '     r     ',
        '     or    ',
        '    roor   ',
        '    rooor  ',
        ' r rooooor ',
        ' oroooaoor ',
        ' ooooaaooor',
        'rooaawaooor',
        'rooaawwaoor',
        'roaawwwaaor',
        ' roawwwaar ',
        '  roaaaro  ',
        '   rooorr  ',
    )
    for y, row in enumerate(fire):
        for x, ch in enumerate(row):
            if ch != ' ':
                ink = dict(r=0xe03c1d, o=ORANGE, a=GOLD, w=IVORY)[ch]
                box(31+4*x, 17+4*y, 4, 4, ink)
    x = 85
    for ch in 'CPU HEATER':
        for y, row in enumerate(TYPE[ch]):
            for bit in range(5):
                if row & (16 >> bit):
                    box(x+5*bit+6-y, 29+4*y, 7, 4, IVORY)
        x += 30 if ch != ' ' else 15

    # Two 66x44 keys share a narrow seam at the mouse hit boundary.
    for x, group, face, edge in [(393,'hud_demo_key',GOLD,0xbc6926),
                                (459,'hud_burn_key',0xff7638,0xcb3715)]:
        box(x,20,66,44,COAL)
        box(x+1,20,64,44,0x956044)
        box(x+2,21,62,42,0x32201b)
        box(x+2,21,62,2,0x543329)
        box(x+1,20,64,44,edge,group)
        box(x+1,20,64,41,face,group)
        box(x+1,20,64,2,IVORY,group)
    for x in (668, 818, 953, 1085):
        box(x, 24, 1, 38, 0x765040)
    box(32, 644, 1216, 3, 0x684d41)
    for i in range(1,8):
        box(31+152*i, 640, 2, 4, 0xb58365)
    for x in (283, 562, 671, 823, 1006, 1128):
        group = 'hud_k_key' if x==283 else 'hud_art'
        w = 54 if x==1128 else 30
        box(x, 665, w, 26, 0x956044, group)
        box(x+1, 666, w-2, 24, 0x281a16, group)
    box(671,665,30,26,GOLD,'hud_lock')
    for y, row in enumerate((' ### ', '#   #', '#   #', '#####', '## ##', '## ##', '#####')):
        for x, ch in enumerate(row):
            if ch == '#':
                box(793+2*x,671+2*y,2,2,GOLD,'hud_lock')
    return groups


def hud(p):
    """Emit the SysV hud() function. It runs after workers finish a frame."""
    h, here, u, ptr, rel = p.hex, p.label, p.u32, p.ptr, p.rel
    p.bss('hud_buffer', 32)
    words = {}

    def text(x, y, string=None, scale=2, color=IVORY):
        assert scale in (2,3) and (string is None or all(c in TYPE for c in string))
        h('bf'); ptr('pixels',4*(W*y+x))
        h('be'); ptr(name(string) if string else 'hud_buffer')
        h('ba'); u(color | 0xff000000)
        h('bd'); u(scale)
        p.call('hud_text')

    def name(string):
        return words.setdefault(string,'hud_string_%d'%len(words))

    def fmt(string):
        # The caller supplies the first two unsigned arguments in ECX/R8D.
        h('bf'); ptr('hud_buffer')
        h('be'); u(32)
        h('ba'); ptr(name(string))
        h('31 c0'); p.lib('snprintf')

    def number(x, y, var, string, color=IVORY):
        h('8b 0d'); rel(var)
        fmt(string)
        text(x, y, None, 3, color)

    def art(group):
        h('be'); ptr(group)
        p.call('hud_spans')

    def clock(x, countdown=False):
        h('8b 05'); rel('elapsed' if countdown else 'play_ms')
        h('31 d2 b9'); u(1000); h('f7 f1')
        if countdown:
            # Round remaining seconds up and saturate an expired timer at zero.
            h('8b 0d'); rel('duration')
            h('29 c1 89 c8 73 02 31 c0')
        h('31 d2 b9'); u(60); h('f7 f1 89 c1 41 89 d0')
        fmt('%02u:%02u')
        text(x, 668, None, 3, GOLD if countdown else IVORY)

    def profile(x):
        h('8b 05'); rel('profile')
        for i,kernel in enumerate(PROFILES):
            label = 'hud_kernel_%d_%d' % (x,i)
            h('3d'); u(i)
            p.short('75',label)
            text(x,671,kernel.upper(),2,IVORY)
            p.jump('e9','hud_kernel_done_%d'%x)
            here(label)
        here('hud_kernel_done_%d'%x)

    def thermometer(x, var):
        h('8b 05'); rel(var)
        h('85 c0'); p.jump('0f 8e','hud_empty_'+var)
        h('31 d2 b9'); u(100); h('f7 f1 31 d2 b9'); u(10)
        h('f7 f1 89 c1 41 89 d0')
        fmt('%u.%u^C')
        text(x, 45, None, 3)
        p.jump('e9','hud_end_'+var)
        here('hud_empty_'+var)
        text(x,45,'--',3,ASH)
        here('hud_end_'+var)

    # Five saved registers put the stack at a 16-byte boundary for calls.
    p.align(16)
    here('hud')
    h('53 55 41 54 41 55 41 56 fc')
    h('be'); ptr('hud_fades')
    h('66 0f ef db')
    # Blend each four-pixel packet over a nearly black amber gradient.
    here('hud_band')
    h('ad 85 c0'); p.jump('0f 84','hud_base')
    h('89 c7 ad 66 0f 6e e0 66 0f 70 e4 00')
    h('f3 0f 7e 2e 66 0f 6c ed 83 c6 08 b9'); u(W//4)
    here('hud_row')
    h('f3 0f 6f 07 66 0f 6f c8 66 0f 60 c3 66 0f 68 cb')
    h('66 0f d5 c4 66 0f d5 cc 66 0f fd c5 66 0f fd cd')
    h('66 0f 71 d0 08 66 0f 71 d1 08 66 0f 67 c1 f3 0f 7f 07')
    h('83 c7 10 ff c9'); p.short('75','hud_row')
    p.jump('e9','hud_band')

    here('hud_base')
    art('hud_art')
    text(547,21,'CPU TEMP',2,ASH)
    text(694,21,'PEAK',2,ASH)
    thermometer(547,'temp')
    thermometer(694,'peak')
    h('8b 05'); rel('stress')
    h('85 c0'); p.jump('0f 84','hud_demo')
    art('hud_burn_key')
    text(403,35,'DEMO')
    text(469,35,'BURN',2,COAL)
    text(842,21,'LIMIT',2,ASH)
    number(842,45,'limit','%u^C',GOLD)
    text(978,21,'WORKERS',2,ASH)
    number(978,45,'threads','%u')
    text(1112,21,'GFLOP/S',2,ASH)
    number(1112,45,'gflops','%u',GOLD)
    profile(283)
    text(370,671,'/',2,ORANGE)
    clock(397,True)
    text(497,671,'LEFT',2,ASH)
    text(606,671,'DEMO',2,ASH)
    p.jump('e9','hud_footer')
    here('hud_demo')
    text(606,671,'BURN',2,ASH)
    for x, title, value in [(842,'BPM','128'), (978,'AUDIO','48KHZ'), (1112,'VIDEO','720P')]:
        text(x,21,title,2,ASH)
        text(x,45,value,3)
    art('hud_demo_key')
    text(403,35,'DEMO',2,COAL)
    text(469,35,'BURN')
    h('8b 05'); rel('notice')
    h('83 f8 01'); p.short('75','hud_choose')
    text(283,671,'BURN NEEDS CPU SENSOR',2,GOLD)
    p.jump('e9','hud_footer')
    here('hud_choose')
    art('hud_k_key')
    text(293,671,'K',2,GOLD)
    text(327,671,'KERNEL',2,ASH)
    profile(414)
    here('hud_footer')
    clock(32)
    text(136,671,'/',2,ORANGE)
    text(160,668,'01:00',3,ASH)
    text(572,671,'B',2,GOLD)
    h('8b 05'); rel('locked')
    h('85 c0'); p.short('74','hud_unlock')
    art('hud_lock')
    text(681,671,'T',2,COAL)
    text(715,671,'TUNNEL',2,GOLD)
    p.short('eb','hud_shortcuts')
    here('hud_unlock')
    text(681,671,'T',2,GOLD)
    text(715,671,'TUNNEL',2,ASH)
    here('hud_shortcuts')
    text(833,671,'F',2,GOLD)
    text(867,671,'FULLSCREEN',2,ASH)
    text(1016,671,'H',2,GOLD)
    text(1050,671,'HUD',2,ASH)
    text(1138,671,'ESC',2,GOLD)
    text(1196,671,'QUIT',2,ASH)

    # The 60s playback loop is independent of the stress timer.
    h('b9'); u(60000)
    h('8b 05'); rel('play_ms')
    h('39 c8 0f 47 c1 ba'); u(1216)
    h('f7 e2 f7 f1 89 c1 bf'); ptr('pixels',4*(644*W+32))
    h('b8'); u(0xff000000 | ORANGE)
    for _ in range(3):
        h('89 ce 89 fa f3 ab 89 f1 8d ba'); u(W*4)
    here('hud_return')
    h('41 5e 41 5d 41 5c 5d 5b c3')

    # ESI points at a sequence of (destination, width, height, ink) spans.
    here('hud_spans')
    h('ad 85 c0'); p.short('74','hud_spans_done')
    h('89 c7 ad 44 0f b7 c0 c1 e8 10 89 c2 ad')
    here('hud_fill')
    h('41 89 f9 44 89 c1 f3 ab 41 8d b9'); u(W*4)
    h('ff ca'); p.short('75','hud_fill')
    p.short('eb','hud_spans')
    here('hud_spans_done')
    h('c3')

    # EDI points at the origin, ESI at a zero-terminated ASCII string.
    # EDX is the color and EBP the integer scale. Advance six cells.
    here('hud_text')
    h('41 89 fb 41 89 f2 41 89 d1')
    here('hud_char')
    h('41 0f b6 02 41 ff c2 85 c0'); p.short('74','hud_text_end')
    h('8d 34 c5'); ptr('hud_font')
    h('44 89 df 41 b8'); u(7)
    here('hud_scan')
    h('0f b6 16 c1 e2 1b ff c6 89 eb')
    here('hud_repeat')
    h('41 89 fc 41 89 d5 44 89 c8 41 be'); u(5)
    here('hud_cell')
    h('89 e9 41 d1 e5'); p.short('73','hud_space')
    h('f3 ab'); p.short('eb','hud_next_cell')
    here('hud_space')
    h('8d 3c 8f')
    here('hud_next_cell')
    h('41 ff ce'); p.short('75','hud_cell')
    h('41 8d bc 24'); u(4*W)
    h('ff cb'); p.short('75','hud_repeat')
    h('41 ff c8'); p.short('75','hud_scan')
    h('8d 44 6d 00 45 8d 1c c3')
    p.short('eb','hud_char')
    here('hud_text_end')
    h('c3')

    here('hud_fades')
    for section in ('top', 'bottom'):
        for i in range(118):
            y = i if section=='top' else H-1-i
            t = max(0.,(i-62)/56)
            v = round(256*(.115+.885*(t*t*(3-2*t))))
            ptr('pixels',4*y*W)
            p.raw(pack('<6H', v, v, *((256-v)*k for k in (14,11,15,255))))
    u(0)
    for group, spans in _plate().items():
        here(group)
        for offset,w,height,color in spans:
            ptr('pixels',offset)
            p.raw(pack('<HHI',w,height,color))
        u(0)
    here('hud_font')
    for i in range(128):
        p.raw(bytes(TYPE.get(chr(i),TYPE[' ']))+b'\0')
    for string, key in words.items():
        here(key)
        p.raw(string.encode()+b'\0')
