"""Seahorse Valley. Two independent 8-lane double-precision orbits."""
from struct import pack


def wide(v,op,d,a,b,mp=1,mask=0):
    # W=1 and 66 prefix select the packed double forms.
    v.z(op,d,a,b,mp,0x81,mask=mask)


def dive(v):
    v.put(5,'time')
    # The camera advances a constant number of octaves per second.
    v.scale(6,5,-1.393,-.61)
    v.z(0x08,7,0,6,3,1)
    v.p.hex('09')
    v.sub(8,6,7)
    v.scale(9,8,.07944,.22405)
    v.z(0xa8,9,8,.69651,2,1)
    v.z(0xa8,9,8,1.,2,1)
    v.z(0x2c,9,9,7,2,1)
    v.mul(6,0,9)
    v.mul(7,1,9)
    v.turn(6,7,'cs2','sn2')

    # Split the upper and lower halves of the camera packet.
    for a,b in [(6,8),(7,9)]:
        v.z(0x1b,a,0,b,3,1)
        v.p.hex('01')
    for i in [6,7,8,9]:
        v.z(0x5a,i,0,i)
        wide(v,0x58,i,i,pack('<d',-.743643887037151 if i%2==0 else .13182590420533))
    # For each half keep x, y, x*x, y*y and smooth iteration count.
    for i in range(10,20):
        v.z(0x57,i,i,i)
    v.put(26,1.)
    v.z(0x5a,26,0,26)
    v.put(27,128.)
    v.z(0x5a,27,0,27)
    # Minimum orbit distance to a circle of radius 1/2.
    for i in [28,29]:
        v.put(i,1.)
        v.z(0x5a,i,0,i)
    v.p.hex('ba');v.p.u32(256)
    v.p.label('dive_loop')
    for m in (0,1):
        a,b,c,d,e = range(10+m*5,15+m*5)
        k=m+1
        wide(v,0x58,20+m,c,d)
        wide(v,0x5c,30+m,20+m,pack('<d',.25))
        wide(v,0x59,30+m,30+m,30+m)
        wide(v,0x5d,28+m,28+m,30+m)
        wide(v,0xc2,k,20+m,27)
        v.p.hex('01')
        wide(v,0x59,22+m,a,b)
        wide(v,0x5c,24+m,c,d)
        wide(v,0x58,22+m,22+m,22+m)
        wide(v,0x58,a,24+m,6+2*m)
        wide(v,0x58,b,22+m,7+2*m)
        wide(v,0x58,e,e,26,mask=k)
        wide(v,0x59,c,a,a,mask=k)
        wide(v,0x59,d,b,b,mask=k)
    # OR test k1/k2. Escaped lanes keep their first outside radius.
    v.p.hex('c5 f8 98 ca 0f 84');v.p.rel('dive_end')
    v.p.hex('ff ca 0f 85');v.p.rel('dive_loop')
    v.p.label('dive_end')
    for i in (0,1):
        a=10+i*5
        wide(v,0x58,a,a+2,a+3)
        v.z(0x5a,5+i,0,a,1,0x81)
        v.z(0x5a,7+i,0,a+4,1,0x81)
        v.z(0x5a,20+i,0,28+i,1,0x81)
    for i in [5,7,20]:
        v.z(0x1a,i,i,i+1,3,1)
        v.p.hex('01')
    # Approximate log2(log2(|z|^2)) by extracting float exponents twice.
    v.high(5,5,128.)
    for j in range(2):
        v.real(5,5)
        v.scale(5,5,2.**-23,-127.)
    v.sub(7,7,5)
    v.put(9,'time')
    v.scale(8,7,.046,0.)
    v.msub(8,9,.192)
    v.wave(10,8)
    v.wave(11,8,1.,.317)
    v.wave(12,8,1.,.59)
    v.scale(2,10,106.,124.)
    v.scale(3,11,90.,101.)
    v.scale(4,12,100.,137.)
    v.wave(13,8,2.97,.3)
    v.scale(13,13,.44,.55)
    v.wave(14,7,.073,.51)
    v.scale(14,14,.34,.81)
    v.mul(13,13,14)
    v.add(13,13,.132)
    v.scale(14,7,-.065,16.35)
    v.limit(14,14)
    v.mul(13,13,14)
    for i in [2,3,4]:v.mul(i,i,13)
    v.fold(15,8)
    v.glow(15,15,1132.)
    v.mul(15,15,14)
    v.tint(15,(188,209,94))
    # Ghostly luminous tracery inside the non-escaping set.
    v.root(20,20)
    v.root(20,20)
    v.scale(21,14,-1.,1.)
    v.mul(22,20,5.)
    v.mad(22,9,.14)
    v.wave(23,22)
    v.scale(23,23,.46,.54)
    v.mul(23,23,21)
    v.tint(23,(32,18,67))
    v.fold(22,22)
    v.glow(24,22,370.)
    v.mul(24,24,21)
    v.tint(24,(9,57,79))
    v.tint(21,(2,6,16))
