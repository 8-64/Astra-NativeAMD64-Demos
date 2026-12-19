"""Small EVEX templates. Integers select zmm registers, floats select broadcasts."""
from struct import pack


class Vectors:
    def __init__(self, p):
        self.p = p
        self.pool = {}

    def constant(self, value):
        key = pack('<f', value) if isinstance(value, float) else value
        return self.pool.setdefault(key, len(self.pool))

    def tail(self):
        self.p.label('pool')
        for k in self.pool:
            self.p.raw(k)
        assert len(self.pool) < 128

    def z(self, op, d, a, b, mp=1, pp=0, broadcast=True):
        # EVEX.512, destination d, first operand a, second operand b.
        # Constants use the compressed displacement from RDX in 4-byte units.
        mem = not isinstance(b, int)
        r = 2 if mem else b
        e0 = (0xf0 | mp) ^ ((d & 8)<<4 | (d & 16) | (r & 24)<<2)
        e1 = (0x7c | pp) ^ ((a & 15)<<3)
        e2 = (0x58 if mem and broadcast else 0x48) ^ ((a & 16)>>1)
        modrm = (0x40 if mem else 0xc0) | ((d & 7)<<3) | (r & 7)
        self.p.raw(bytes((0x62, e0, e1, e2, op, modrm)))
        if mem:
            self.p.raw(bytes((self.constant(b),)))

    def put(self,d,b):
        if isinstance(b,int):
            if d != b: self.z(0x28,d,0,b)
        else:
            self.z(0x18,d,0,b,2,1,False)

    def add(self,d,a,b): self.z(0x58,d,a,b)
    def sub(self,d,a,b): self.z(0x5c,d,a,b)
    def mul(self,d,a,b): self.z(0x59,d,a,b)
    def low(self,d,a,b): self.z(0x5d,d,a,b)
    def high(self,d,a,b): self.z(0x5f,d,a,b)
    def mad(self,d,a,b): self.z(0xb8,d,a,b,2,1)
    def msub(self,d,a,b): self.z(0xbc,d,a,b,2,1)
    def inv(self,d,a): self.z(0x4c,d,0,a,2,1)
    def rsq(self,d,a): self.z(0x4e,d,0,a,2,1)
    def sqrt(self,d,a): self.z(0x51,d,0,a)
    def square(self,d,a): self.mul(d,a,a)
    def abs(self,d,a): self.z(0x54,d,a,pack('<I',0x7fffffff))
    def round(self,d,a):
        self.z(0x08,d,0,a,3,1)
        self.p.hex('08')
    def limit(self,d,a):
        self.high(d,a,0.)
        self.low(d,d,1.)

    def scale(self,d,a,b,c):
        if d == a:
            self.mul(d,a,b)
            self.add(d,d,c)
        else:
            assert d != b
            self.put(d,c)
            self.mad(d,a,b)

    def wave(self,d,a,freq=1.,offset=0.,correct=False):
        # Parabolic sine, one unit per cycle. Scratch registers 30 and 31.
        self.scale(30,a,freq,offset)
        self.round(31,30)
        self.sub(30,30,31)
        self.abs(31,30)
        self.scale(31,31,-16.,8.)
        self.mul(d,30,31)
        if correct:
            self.abs(31,d)
            self.scale(31,31,.225,.775)
            self.mul(d,d,31)

    def turn(self,x,y,c,s):
        self.mul(31,x,c)
        self.msub(31,y,s)
        self.mul(y,y,c)
        self.mad(y,x,s)
        self.put(x,31)
