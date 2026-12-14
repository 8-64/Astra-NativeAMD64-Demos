"""ABYSS FM's buoyant hand lettering.

Each pen stroke is a run of (x, y, radius) control points. The demo builds
distance fields from the strokes on first use, then lights and composites
the moving letters sixteen pixels at a time. No fonts or baked textures.
"""
from math import cos, sin, tau, exp, sqrt
from struct import pack
from .lanes import Lanes


class _Pen(Lanes):
    def constant(self, value):
        if isinstance(value, float):
            value = pack('<f', value)
        if isinstance(value, bytes):
            return self.pool.setdefault(value, 'ty_k%d' % len(self.pool))
        return value


_PLANE = 256 * 320 * 4


def titles(p):
    h, rel, ptr, u = p.hex, p.rel, p.ptr, p.u32
    v = _Pen(p)
    p.bss('ty_field', len(_PENS)*_PLANE)
    p.bss('ty_ready', 4)
    p.label('titles')
    # RDI points to a 1280x720 framebuffer. ESI counts stereo samples.
    h('81 fe'); u(360000)
    h('b9'); ptr('ty_intro')
    h('ba'); u(1440)
    h('0f 82'); rel('ty_start')
    h('81 ee'); u(4320000)
    h('81 fe'); u(288000)
    h('72 01 c3 b9'); ptr('ty_outro')
    h('ba'); u(1152)
    p.label('ty_start')
    h('53 55 41 54 41 55 41 56 41 57 49 89 fe 89 cb 41 89 d5')
    # 192Hz motion clock. R12 and R13 count ticks from either end. R15
    # cycles once per bar at 160 BPM.
    h('89 f0 31 d2 b9 fa 00 00 00 f7 f1 41 89 c4 41 29 c5')
    h('31 d2 b9 20 01 00 00 f7 f1 41 89 d7')
    h('83 3d'); rel('ty_ready', -1)
    h('00 0f 85'); rel('ty_item')
    _stroke_fields(v)
    h('ff 05'); rel('ty_ready')

    p.label('ty_item')
    # Read a letter's two-dimensional buoy motion, then apply staggered
    # spring impulses as it surfaces from below and floats off the top.
    h('8b 33 85 f6 0f 84'); rel('ty_end')
    h('0f b7 43 0c 44 01 f8 3d 20 01 00 00 72 05 2d 20 01 00 00')
    h('44 0f be 90'); ptr('ty_sway')
    h('44 0f be 98'); ptr('ty_bob')
    h('83 7b 10 00 75 06 41 d1 fa 41 d1 fb')
    h('44 03 53 04 44 03 5b 08')
    h('31 d2 b9 c0 00 00 00')
    h('44 89 e0 0f b6 7b 0e 29 f8 0f 48 c2 39 c8 0f 47 c1')
    h('0f bf 04 45'); ptr('ty_up')
    h('41 01 c3 44 89 e8 0f b6 7b 0f 29 f8 0f 48 c2 39 c8 0f 47 c1')
    h('0f bf 04 45'); ptr('ty_away')
    h('41 29 c3 8b 43 10 85 c0 0f 84'); rel('ty_label')

    # ZMM18..23 hold two colors in base + slope form.
    h('62 e2 7d 48 18 10 62 e2 7d 48 18 58 01 62 e2 7d 48 18 60 02')
    h('62 e2 7d 48 18 68 03 62 e2 7d 48 18 70 04 62 e2 7d 48 18 78 05')
    h('ba 14 00 00 00 81 c6 00 50 00 00')
    p.label('ty_row')
    # Skip 20 rows of field padding used by the extruded outline.
    h('41 8d 04 13 3d d0 02 00 00 0f 83'); rel('ty_skip')
    h('69 c0 00 05 00 00 44 01 d0 49 8d 3c 86 b9 10 00 00 00')
    h('62 e2 7d 48 7c ca')
    v.real(17,17)
    p.label('ty_span')
    h('62 f1 7c 48 28 06 62 f1 7c 48 10 8e'); u(-16*1024+4*4)
    v.low(5,0,1)
    v.put(8,19.)
    v.z(0xc2,1,5,8)
    h('01 c5 f8 98 c9 0f 84'); rel('ty_blank')
    _shade(v)
    p.label('ty_blank')
    h('48 83 c7 40 83 c6 40 ff c9 0f 85'); rel('ty_span')
    h('eb 06')
    p.label('ty_skip')
    h('81 c6 00 04 00 00')
    h('ff c2 81 fa 38 01 00 00 0f 82'); rel('ty_row')
    h('e9'); rel('ty_next')

    # Caption pen. Each record specifies one colored rectangle.
    p.label('ty_label')
    h('0f b6 6e 03 85 ed 0f 84'); rel('ty_next')
    h('0f b6 56 02 44 01 da 0f bf 3e 44 01 d7 41 89 f8')
    # The tiny meter bars pulse around their midline at the beat rate.
    h('0f b6 46 07 85 c0 0f 84'); rel('ty_solid')
    h('44 01 f8 0f be 80'); ptr('ty_meter')
    h('01 c5 d1 f8 29 c2')
    p.label('ty_solid')
    h('0f b6 46 06 8b 04 85'); ptr('ty_inks')
    p.label('ty_rule')
    h('81 fa d0 02 00 00 0f 83'); rel('ty_clipped')
    h('69 fa 00 05 00 00 44 01 c7 49 8d 3c be 0f b7 4e 04 f3 ab')
    p.label('ty_clipped')
    h('ff c2 ff cd 0f 85'); rel('ty_rule')
    h('83 c6 08 e9'); rel('ty_label')

    p.label('ty_next')
    h('83 c3 14 e9'); rel('ty_item')
    p.label('ty_end')
    h('c5 f8 77 41 5f 41 5e 41 5d 41 5c 5d 5b c3')
    _art(p)
    v.tail()


def _stroke_fields(v):
    p = v.p
    h, rel, ptr = p.hex, p.rel, p.ptr
    h('be'); ptr('ty_bones')
    h('bf'); ptr('ty_field')
    p.label('ty_letter')
    h('44 8b 06 83 c6 04 ba 60 ff ff ff')
    p.label('ty_field_y')
    h('b9 80 ff ff ff 62 f2 7d 48 7c ca')
    v.real(1,1)
    p.label('ty_field_x')
    h('62 f2 7d 48 7c c1')
    v.real(0,0)
    v.z(0x58,0,0,pack('<16f', *range(16)),full=True)
    v.put(2,500.)
    h('89 f0')
    p.label('ty_capsule')
    # Project each pixel onto a line segment and interpolate the nib's
    # radius there. Min combines round strokes into a single silhouette.
    h('62 f1 7c 58 5c 18 62 f1 74 58 5c 60 01')
    h('62 f2 7d 48 18 68 02 62 f2 7d 48 18 70 03')
    v.mul(7,3,5)
    v.mad(7,4,6)
    h('62 f1 44 58 59 78 04')
    v.limit(7,7)
    v.msub(3,5,7)
    v.msub(4,6,7)
    v.dot2(8,3,4)
    v.root(8,8)
    h('62 72 7d 48 18 48 05 62 72 45 58 b8 48 06')
    v.sub(8,8,9)
    v.low(2,2,8)
    h('83 c0 1c 44 39 c0 0f 82'); rel('ty_capsule')
    h('62 f1 7c 48 29 17 83 c7 40 83 c1 10 81 f9 80 00 00 00 0f 8c'); rel('ty_field_x')
    h('ff c2 81 fa a0 00 00 00 0f 8c'); rel('ty_field_y')
    h('44 89 c6 81 ff'); ptr('ty_field', len(_PENS)*_PLANE)
    h('0f 82'); rel('ty_letter')


def _shade(v):
    h = v.p.hex
    # Face, dark contour, purple extrusion, vanilla piping and soft rim.
    def coat(d, radius, color):
        v.scale(6,d,-1.,radius+.5)
        v.limit(6,6)
        v.blend(6,color)

    for i,c in enumerate((24.,12.,65.)):
        v.put(2+i,c)
    coat(1,12,(78,33,138))
    coat(0,17,(24,12,65))
    coat(0,7,(255,248,203))
    # A finite difference on a diagonal approximates the candy's normal.
    h('62 f1 7c 48 10 be'); v.p.u32(6*1024+4*4)
    v.sub(7,0,7)
    v.scale(8,17,-.0036,.947)
    v.scale(9,0,.033,1.)
    v.limit(9,9)
    v.mul(9,7,9)
    v.mad(8,9,.057)
    v.mad(8,0,-.008)
    v.limit(8,8)
    for i in range(3):
        v.scale(i+9,8,i+21,i+18)
    coat(0,0,((9,),(10,),(11,)))
    # Follow the upper-left edge with a little glint.
    v.add(8,0,11.)
    v.absolute(8,8)
    v.scale(8,8,-.4,1.35)
    v.limit(8,8)
    v.scale(9,7,.35,-1.34)
    v.limit(9,9)
    v.mul(8,8,9)
    v.blend(8,(255,255,247))

    # Composite the last antialiased pixel into the underlying water.
    v.scale(5,5,-1.,18.5)
    v.limit(5,5)
    h('62 71 7e 48 6f 17 62 d1 35 48 72 d2 10 62 d1 3d 48 72 d2 08')
    for i,src in enumerate((9,8,10)):
        v.z(0xdb,11,src,pack('<I',255),1,1)
        v.real(11,11)
        v.sub(2+i,2+i,11)
        v.scale(2+i,2+i,5,11)
        v.integer(2+i,2+i)
    h('62 f1 65 48 72 f3 08 62 f1 6d 48 72 f2 10')
    v.z(0xeb,4,4,3,1,1)
    v.z(0xeb,4,4,2,1,1)
    v.z(0xeb,4,4,pack('<I',0xff000000),1,1)
    h('62 f1 7e 48 7f 27')


def _curve(a, b, c, d, steps=16):
    points = []
    for i in range(steps+1):
        t = i/steps
        s = 1.-t
        points.append(tuple(s*s*s*x + 3*s*t*(s*y+t*z) + t*t*t*w
                            for x,y,z,w in zip(a,b,c,d)))
    return points


# The two S's have different buoyancy phases, but share a stroke.
_PENS = {
    'A': (-.08, [
        [(-57,67,30), (-30,-16,25), (-2,-66,29), (29,-16,25), (57,66,29)],
        [(-34,45,17), (37,42,17)],
    ]),
    'B': (-.04, [
        [(-40,-63,28), (-40,65,28)],
        _curve((-37,-68,24), (78,-98,24), (77,-9,24), (-5,-4,23)),
        _curve((-5,-4,23), (79,-9,24), (89,91,23), (-40,70,25)),
        [(-30,-4,22), (-5,-4,23)],
    ]),
    'Y': (.09, [
        [(-52,-68,29), (0,5,29), (52,-68,30)],
        [(0,6,29), (0,66,31)],
    ]),
    'S': (.055, [
        _curve((44,-61,24), (-6,-95,30), (-100,-44,28), (-3,-2,24)),
        _curve((-3,-2,24), (94,35,27), (14,102,31), (-46,61,24)),
    ]),
    'F': (.045, [
        [(-35,-62,29), (-35,66,31)],
        [(-35,-65,28), (43,-71,27)],
        [(-23,7,24), (27,4,23)],
    ]),
    'M': (.085, [
        [(-69,67,27), (-54,-67,29), (0,27,23), (52,-67,29), (68,65,27)],
    ]),
    'I': (-.035, [
        [(0,-63,30), (0,65,32)],
        [(-24,-65,28), (23,-68,28)],
        [(-22,69,28), (26,65,28)],
    ]),
    'N': (.05, [
        [(-52,66,29), (-52,-65,29), (53,65,29), (53,-65,29)],
    ]),
    '!': (.19, [
        [(0,-68,33), (0,9,23)],
        [(0,72,29), (0,72,29)],
    ]),
}


def _art(p):
    p.label('ty_bones')
    for ch,(angle,strokes) in _PENS.items():
        end = 'ty_bone_'+ch
        p.ptr(end)
        s, c = sin(angle), cos(angle)
        for stroke in strokes:
            nodes = [(c*x-s*y, c*y+s*x, r) for x,y,r in stroke]
            for (x,y,r),(u,w,t) in zip(nodes,nodes[1:]):
                dx,dy = u-x,w-y
                p.raw(pack('<7f', x,y,dx,dy,1./max(dx*dx+dy*dy,.0001),r,t-r))
        p.label(end)
    # A two-beat swell and a smaller ripple on each beat.
    p.label('ty_sway')
    for i in range(288):
        p.raw(pack('<b',round(4*sin(tau*i/288))))
    p.label('ty_bob')
    for i in range(288):
        phase = tau*i/288
        p.raw(pack('<b',round(11*sin(phase*2) - 6*cos(phase*4))))
    p.label('ty_meter')
    for i in range(360):
        p.raw(pack('<b', 2*round(3*cos(tau*i/72))))
    p.label('ty_up')
    for i in range(193):
        t = (i-80)/72
        y = 636*t*t if t < 0 else -135*exp(-4.3*t)*sin(7.7*t)
        p.raw(pack('<h',round(y)))
    p.label('ty_away')
    for i in range(193):
        t = (i-65)/70
        y = 821*t*t if t < 0 else -68*exp(-4*t)*sin(6*t)
        p.raw(pack('<h',round(y)))
    p.label('ty_gold')
    p.raw(pack('<6f',253.,111.,20.,2.,128.,60.))
    p.label('ty_berry')
    p.raw(pack('<6f',237.,17.,96.,18.,126.,106.))

    def letter(ch,x,y,i,color):
        p.ptr('ty_field', list(_PENS).index(ch)*_PLANE)
        p.raw(pack('<iiHBB',x-128,y-160,(-i*15)%288,11*i,10*i))
        p.ptr('ty_'+color)

    def label(name,delay):
        p.ptr(name)
        p.raw(pack('<iiHBBII',640,483,20,delay,0,0,0))

    p.label('ty_intro')
    letter('A',137,331,0,'gold')
    letter('B',303,309,1,'gold')
    letter('Y',457,300,2,'gold')
    letter('S',605,298,3,'gold')
    letter('S',759,300,4,'gold')
    letter('F',952,313,5,'berry')
    letter('M',1127,331,6,'berry')
    label('ty_radio',80)
    p.label('ty_outro')
    letter('F',423,311,0,'gold')
    letter('I',562,295,1,'berry')
    letter('N',708,303,2,'gold')
    letter('!',858,315,3,'berry')
    label('ty_thanks',53)
    p.label('ty_inks')
    for col in (0x160e43,0xfef5cb,0xfa498a,0x68ffdc,0xffd333):
        p.u32(0xff000000|col)
    p.label('ty_radio')
    _caption(p, '160 BPM  //  UNDERWATER RADIO')
    p.label('ty_thanks')
    _caption(p, 'THANKS FOR TUNING IN')


_TYPE = {
    'A': (14,17,17,31,17,17,17), 'B': (30,17,17,30,17,17,30),
    'D': (30,17,17,17,17,17,30), 'E': (31,16,16,30,16,16,31),
    'F': (31,16,16,30,16,16,16), 'G': (15,16,16,23,17,17,14),
    'H': (17,17,17,31,17,17,17), 'I': (14,4,4,4,4,4,14),
    'K': (17,18,20,24,20,18,17), 'M': (17,27,21,21,17,17,17),
    'N': (17,25,25,21,19,19,17), 'O': (14,17,17,17,17,17,14),
    'P': (30,17,17,30,16,16,16), 'R': (30,17,17,30,20,18,17),
    'S': (15,16,16,14,1,1,30), 'T': (31,4,4,4,4,4,4),
    'U': (17,17,17,17,17,17,14), 'W': (17,17,17,21,21,27,17),
    '1': (4,12,4,4,4,4,14), '6': (14,16,16,30,17,17,14),
    '0': (14,17,17,17,17,17,14), '/': (1,1,2,4,8,16,16), ' ': (),
}


def _caption(p, text):
    scale,pitch = 3,21
    x = -((len(text)-1)*pitch+5*scale)//2

    def rect(left,top,w,h,ink,phase=0):
        p.raw(pack('<hBBHBB',left,top,h,w,ink,phase))

    radius = 30
    for y in range(2*radius):
        dx = round(sqrt(radius**2 - (radius-y-.5)**2)) - x + 48
        rect(-dx,y,2*dx,1,0)
    for side in (-1,1):
        for i,height in enumerate((12,24,32,18,8)):
            left = side*(-x+23+7*i) - 2
            rect(left,30-height//2,4,height,3 if i<3 else 2,1+12*i)
    for i,c in enumerate(text):
        cells = {(u,v) for v,bits in enumerate(_TYPE[c]) for u in range(5) if bits & 16 >> u}
        while cells:
            a,b = min(cells)
            w = h = 1
            while (a+w,b) in cells:
                w += 1
            while all((u,b+h) in cells for u in range(a,a+w)):
                h += 1
            cells -= {(u,v) for u in range(a,a+w) for v in range(b,b+h)}
            ink = 2 if c=='/' else 4 if i<7 and text.startswith('160') else 1
            rect(x+a*scale,20+b*scale,w*scale,h*scale,ink)
        x += pitch
    p.raw(bytes(8))
