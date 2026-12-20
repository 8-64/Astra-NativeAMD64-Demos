"""Checked Zen 4 workloads. Each call is one short, deterministic batch."""
from ctypes import CDLL, c_float
from struct import pack
from .lanes import Lanes

ROUNDS = 16384
# Each multiply-add performs two operations per 32-bit lane.
PROFILES = ('fma512', 'fma256', 'mixed', 'forge')
OPS = (16*16*2*ROUNDS, 12*8*2*ROUNDS, 16*16*2*ROUNDS, 16*16*2*ROUNDS)


def kernels(p):
    # Iterate x <- x*x + c. The constants stay inside the bounded region of
    # the real quadratic map. The mantissas change throughout a long run.
    # A separate, scalar C99 fmaf implementation supplies the reference bits.
    fma = CDLL('libm.so.6').fmaf
    fma.argtypes = (c_float, c_float, c_float)
    fma.restype = c_float
    seeds = [c_float((i+3)/19).value for i in range(16)]
    coeff = [c_float(-1.99991+i*.000091).value for i in range(16)]
    reference = []
    for x,c in zip(seeds,coeff):
        for _ in range(ROUNDS):
            x = fma(x,x,c)
        reference.append(x)

    v = Lanes(p)
    h, here = p.hex, p.label
    def ymm(op,d,a,b,map_id=1):
        # VEX.256.66 (W=0). RIP-relative 32-byte blocks or register operands.
        mem = isinstance(b,str)
        right = 0 if mem else b
        prefix = (0xe0 | map_id) ^ ((d&8)<<4 | (right&8)<<2)
        p.raw(bytes([0xc4,prefix,0x7d^(a<<3),op,
                     ((d&7)<<3) | (5 if mem else 0xc0 | (right&7))]))
        if mem:
            p.rel(b)

    for mode,name in enumerate(PROFILES):
        wide = mode != 1
        count = 16 if wide else 12
        p.align(64)
        here(name)
        for i in range(count):
            if wide: v.z(0x28,i,0,'seed'+str(i%4),full=True)
            else: ymm(0x6f,i,0,'seed'+str(i%4))
        for i in range(4):
            if wide: v.z(0x28,16+i,0,'coef'+str(i),full=True)
            else: ymm(0x6f,12+i,0,'coef'+str(i))
        if name == 'forge':
            # Leave room for a private 64-byte-aligned ring of 16 stores.
            h('48 81 ec 40 04 00 00 48 8d 7c 24 3f 48 83 e7 c0')
        if name in ('mixed','forge'):
            h('41 b8 35 71 fe 49 41 b9 9d ca 64 bc 41 ba 0b 21 f6 2d 41 bb 47 12 7c 63')
        h('b9');p.u32(ROUNDS//4)
        here(name+'_loop')
        for u in range(4):
            for i in range(count):
                # FMA213PS across independent recurrence chains. In the mixed
                # variant every second addend comes from a hot L1 cache line.
                # Forge sources three out of four from L1 and adds stores.
                if (name=='mixed' and i%2) or (name=='forge' and i%4):
                    v.z(0xa8,i,i,'coef'+str(4+u*16+i),2,1,True)
                elif wide:
                    v.z(0xa8,i,i,16+i%4,2,1)
                else:
                    ymm(0xa8,i,i,12+i%4,2)
                if name == 'forge' and i%4 == 3:
                    # VMOVAPS [RDI + 64*slot], ZMMi. Stores cycle over
                    # 1 KiB of the worker's own stack every four rounds.
                    p.raw(bytes([0x62,0xf1 ^ ((i&8)<<4),0x7c,0x48,0x29,
                                 0x47 | ((i&7)<<3),u*4+i//4]))
                if name in ('mixed','forge') and i%4 == 3:
                    h(['4d 01 c8 49 c1 cb 11','4d 31 d3 4d 01 da',
                       '4d 0f af c8 49 c1 c2 1d','4d 31 d0 4d 01 d9'][i//4])
        h('ff c9');p.jump('0f 85',name+'_loop')
        if name == 'forge':
            # Verify the last store of each of the four writing chains.
            for i in range(3,16,4):
                p.raw(bytes([0x62,0xf1 ^ ((i&8)<<4),0x7c,0x48,0x28,
                             0x47 | ((i&7)<<3),12+i//4]))
            h('48 81 c4 40 04 00 00')
        # Combine every differing bit, then return 1 exactly on a full match.
        for i in range(count):
            if wide: v.z(0xef,i,i,'ref'+str(i%4),1,1,True)
            else: ymm(0xef,i,i,'ref'+str(i%4))
            if i:
                if wide: v.z(0xeb,0,0,i,1,1)
                else: ymm(0xeb,0,0,i)
        h('31 c0')
        if wide: h('62 f2 7d 48 27 c8 c5 f8 98 c9')  # vptestmd k1 + kortestw
        else: h('c4 e2 7d 17 c0')
        h('0f 94 c0 c5 f8 77 c3')
    p.align(64)
    for name,values,blocks in [('seed',seeds,4),('ref',reference,4),('coef',coeff,68)]:
        for i in range(blocks):
            here(name+str(i))
            shift = 3*(i%4)
            p.raw(pack('<16f', *(values[shift:]+values[:shift])))
    here('profiles')
    for s in PROFILES:
        p.ptr(s)
    here('work_units')
    for n in OPS:
        p.u32(n)
    here('mode_names')
    for s in PROFILES:
        p.ptr('name_'+s)
    for s in PROFILES:
        here('name_'+s);p.raw(s.encode()+b'\0')
