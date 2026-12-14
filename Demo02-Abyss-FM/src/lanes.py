"""Pixels travel in packs of sixteen. A register index is an int (0..31),
a broadcast value is a float or a reference to a 4-byte constant/uniform.
These byte templates keep the opcode, map and prefix bits explicit. There is
no parser or instruction set database. Each six-byte pattern starts with 62.
"""
from struct import pack


class Lanes:
    def __init__(self, p):
        self.p = p
        self.pool = {}

    def constant(self, value):
        if isinstance(value, float):
            value = pack('<f', value)
        if isinstance(value, bytes):
            return self.pool.setdefault(value, 'k%d' % len(self.pool))
        return value

    def tail(self):
        for data, name in sorted(self.pool.items(), key=lambda kv: -len(kv[0])):
            self.p.align(min(len(data),64))
            self.p.label(name)
            self.p.raw(data)

    def z(self, op, d, a, b, mp=1, pp=0, full=False, mask=0):
        # EVEX [~R ~X ~B ~R' 0 mmm] [0 ~vvvv 1 pp] [0 10 b ~V' aaa].
        # Register third source or RIP + disp32, with optional m32bcst.
        mem = not isinstance(b, int)
        r = 0 if mem else b
        e0 = (0xf0 | mp) ^ ((d & 8)<<4 | (d & 16) | (r & 8)<<2 | (r & 16)<<2)
        e1 = (0x7c | pp) ^ ((a & 15)<<3)
        e2 = (0x48 | (16 if mem and not full else 0) | mask) ^ ((a & 16)>>1)
        self.p.raw(bytes((0x62, e0, e1, e2, op, (d & 7)<<3 | (5 if mem else 0xc0 | (r & 7)))))
        if mem:
            self.p.rel(self.constant(b))

    def put(self,d,b):
        if isinstance(b,int):
            if d != b:
                self.z(0x28,d,0,b)
        else:
            self.z(0x18,d,0,b,2,1,True)

    def add(self,d,a,b): self.z(0x58,d,a,b)
    def sub(self,d,a,b): self.z(0x5c,d,a,b)
    def mul(self,d,a,b): self.z(0x59,d,a,b)
    def low(self,d,a,b): self.z(0x5d,d,a,b)
    def high(self,d,a,b): self.z(0x5f,d,a,b)
    def mad(self,d,a,b): self.z(0xb8,d,a,b,2,1)     # d += a*b
    def msub(self,d,a,b): self.z(0xbc,d,a,b,2,1)    # d -= a*b
    def scale(self,d,a,b,c):
        if d == a:
            if isinstance(c,int) and d == c:
                raise ValueError('overlap')
            if isinstance(c,int):
                self.z(0x98,d,c,b,2,1)
            else:
                self.mul(d,a,b)
                self.add(d,d,c)
        elif isinstance(b,int) and d == b:
            self.scale(d,b,a,c)
        else:
            self.put(d,c)
            self.mad(d,a,b)

    def absolute(self,d,a): self.z(0x54,d,a,pack('<I',0x7fffffff))
    def inv(self,d,a): self.z(0x4c,d,0,a,2,1)
    def rsq(self,d,a): self.z(0x4e,d,0,a,2,1)
    def root(self,d,a): self.z(0x51,d,0,a)
    def integer(self,d,a): self.z(0x5b,d,0,a,1,1)
    def real(self,d,a): self.z(0x5b,d,0,a)
    def nearest(self,d,a):
        self.z(0x08,d,0,a,3,1)
        self.p.hex('08')
    def limit(self,d,a):
        self.high(d,a,0.)
        self.low(d,d,1.)
    def square(self,d,a): self.mul(d,a,a)
    def quart(self,d,a):
        self.square(d,a)
        self.square(d,d)
    def dot2(self,d,a,b):
        if d == b: a,b = b,a
        self.square(d,a)
        self.mad(d,b,b)

    # Common wave, glow and blending functions may use 27..31 as scratch.
    def wave(self,d,a,freq=1.,offset=0.):
        # Smooth periodic parabolic approximation to sin(2*pi*x).
        self.scale(29,a,freq,offset)
        self.nearest(30,29)
        self.sub(29,29,30)
        self.absolute(30,29)
        self.scale(30,30,-16.,8.)
        self.mul(29,29,30)
        self.absolute(30,29)
        self.scale(30,30,.225,.775)
        self.mul(d,29,30)
    def fold(self,d,a):
        self.nearest(30,a)
        self.sub(d,a,30)
        self.absolute(d,d)
    def glow(self,d,a,sharpness):
        # Lorentzian halo. a is signed distance.
        self.square(30,a)
        self.scale(30,30,sharpness,1.)
        self.inv(d,30)
    def tint(self,amount,rgb):
        for i,k in enumerate(rgb):
            if k: self.mad(i+2,amount,float(k))
    def blend(self,amount,rgb):
        for i,k in enumerate(rgb):
            if isinstance(k,int):
                self.put(31,float(k))
                self.sub(31,31,i+2)
            else:
                self.sub(31,k[0],i+2)
            self.mad(i+2,amount,31)

    def turn(self,x,y,cs,sn):
        self.mul(31,x,cs)
        self.msub(31,y,sn)
        self.mul(y,y,cs)
        self.mad(y,x,sn)
        self.put(x,31)

    def hash(self,d,x,y):
        # Coordinates rounded onto a lattice, then mixed as 32-bit words.
        # The byte dot product folds all four bytes into the low bits.
        self.integer(28,x)
        self.integer(29,y)
        self.z(0x40,28,28,pack('<I',0x9e3779b9),2,1)
        self.z(0x40,29,29,pack('<I',0x85ebca6b),2,1)
        self.z(0xef,28,28,29,1,1)
        self.z(0x50,28,28,pack('<I',0x0bdb4f29),2,1)
        self.z(0x40,28,28,pack('<I',0x27d4eb2d),2,1)
        self.real(d,28)
        self.scale(d,d,2.3283064365386963e-10,.5)

    def stars(self,x,y,density,threshold,rgb):
        self.mul(23,x,density)
        self.mul(24,y,density)
        self.hash(25,23,24)
        # Break the square grid with two additional random offsets.
        for xy,k in ((23,139.43),(24,271.89)):
            self.nearest(30,xy)
            self.sub(xy,xy,30)
            self.mul(29,25,k)
            self.nearest(30,29)
            self.sub(29,29,30)
            self.mad(xy,29,.76)
        self.dot2(24,23,24)
        self.scale(24,24,160.,1.)
        self.inv(24,24)
        self.sub(25,25,threshold)
        self.high(25,25,0.)
        self.mul(25,25,1./(1.-threshold))
        self.mul(25,25,24)
        self.tint(25,rgb)

    def noise(self,d,x,y):
        # Bicubic-smoothed lattice, 2-D. Three parallel 64-byte lookup
        # tables reside in registers or cache. vpermb takes the low 6 bits
        # of each index. Only the low byte of each dword is needed here.
        # Clobbers 18..31.
        for src,base,frac in [(x,18,22),(y,20,23)]:
            self.sub(frac,src,.5)
            self.nearest(base,frac)
            self.sub(frac,src,base)
            self.integer(base,base)
            self.z(0xfe,base+1,base,pack('<I',1),1,1)
            self.scale(30,frac,-2.,3.)
            self.square(frac,frac)
            self.mul(frac,frac,30)
        for i in [18,19]:
            self.z(0x8d,i,i,CONST_A,2,1,True)
        for i in [20,21]:
            self.z(0x8d,i,i,CONST_B,2,1,True)
        for i in range(4):
            q = 24+i
            self.z(0xfe,q,18+i%2,20+i//2,1,1)
            self.z(0x8d,q,q,CONST_C,2,1,True)
            self.z(0xdb,q,q,pack('<I',255),1,1)
            self.real(q,q)
        self.sub(25,25,24)
        self.sub(27,27,26)
        self.mad(24,25,22)
        self.mad(26,27,22)
        self.sub(26,26,24)
        self.mad(24,26,23)
        self.mul(d,24,1./255.)

    def clouds(self,d,x,y,n,decay=.5):
        # Octaves of rotated noise. Uses registers 15..31.
        self.put(15,x)
        self.put(16,y)
        self.put(d,0.)
        gain = (1.-decay)/(1.-decay**n)
        for i in range(n):
            self.noise(17,15,16)
            self.mad(d,17,gain)
            gain *= decay
            if i+1 < n:
                self.turn(15,16,1.644,1.233)
                self.add(15,15,7.37)
                self.add(16,16,11.31)


    def inside(self,d,a,k=350.):
        self.scale(d,a,-k,.5)
        self.limit(d,d)

    def paint(self,d,color,k=350.):
        self.inside(30,d,k)
        self.blend(30,color)

    def disc(self,d,x,y,cx,cy,r):
        self.sub(27,x,float(cx))
        self.sub(28,y,float(cy))
        self.dot2(d,27,28)
        self.root(d,d)
        self.sub(d,d,float(r))

    def oval(self,d,x,y,cx,cy,rx,ry):
        self.sub(27,x,float(cx))
        self.sub(28,y,float(cy))
        self.mul(27,27,1./rx)
        self.mul(28,28,1./ry)
        self.dot2(d,27,28)
        self.root(d,d)
        self.sub(d,d,1.)
        self.mul(d,d,min(rx,ry))

    def box(self,d,x,y,cx,cy,rx,ry,rad=0.):
        for i,src,c,r in [(27,x,cx,rx),(28,y,cy,ry)]:
            self.sub(i,src,float(c))
            self.absolute(i,i)
            self.sub(i,i,float(r-rad))
        self.high(d,27,28)
        if rad:
            self.low(d,d,0.)
            self.high(27,27,0.)
            self.high(28,28,0.)
            self.dot2(29,27,28)
            self.root(29,29)
            self.add(d,d,29)
            self.sub(d,d,float(rad))

    def outline(self,d,color,width,k=350.):
        self.add(29,d,-width)
        self.paint(29,color,k)


# Small, fixed permutations to seed the procedural field.
CONST_A = bytes.fromhex('''
6e2830a8c4cc371b 360d75ff61a62fdc f8d10b85a3fe98dc deab74eb416308a7
704bce19532736cd 093db5e9fba1ce7b 1869f041d25b899c 9566240913d108f2''')
CONST_B = bytes.fromhex('''
a4691b2bea78d8c6 27b2985d19c405ee 694146dcd43be90e eb0515b21d79825c
c295a7b45357038e 9134ac080195c076 a63cb68ed3042df8 f629bbd35feb02cc''')
CONST_C = bytes.fromhex('''
318393d9a83b17fb bbad19d3be880c3c eeb4e845510a2ccd 5ef819726295fc41
6535db679c26e40b 8905c7f556127dc1 6fa52a6af2ccca12 2f9de29601317d46''')
