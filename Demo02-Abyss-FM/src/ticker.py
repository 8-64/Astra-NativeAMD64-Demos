"""One very old-fashioned sine scroller, complete with a pixel shadow."""
from struct import pack

FONT = {
    ' ': (0,0,0,0,0,0,0),
    '0': (14,17,19,21,25,17,14),
    '2': (14,17,1,6,8,16,31),
    '4': (2,6,10,18,31,2,2),
    '8': (14,17,17,14,17,17,14),
    'A': (14,17,17,31,17,17,17),
    'B': (30,17,17,30,17,17,30),
    'C': (15,16,16,16,16,16,15),
    'D': (30,17,17,17,17,17,30),
    'E': (31,16,16,30,16,16,31),
    'F': (31,16,16,30,16,16,16),
    'G': (15,16,16,19,17,17,15),
    'H': (17,17,17,31,17,17,17),
    'I': (14,4,4,4,4,4,14),
    'J': (7,2,2,2,2,18,12),
    'K': (17,18,20,24,20,18,17),
    'L': (16,16,16,16,16,16,31),
    'M': (17,27,21,21,17,17,17),
    'N': (17,25,21,21,19,17,17),
    'O': (14,17,17,17,17,17,14),
    'P': (30,17,17,30,16,16,16),
    'Q': (14,17,17,17,21,18,13),
    'R': (30,17,17,30,20,18,17),
    'S': (15,16,16,14,1,1,30),
    'T': (31,4,4,4,4,4,4),
    'U': (17,17,17,17,17,17,14),
    'V': (17,17,17,17,17,10,4),
    'W': (17,17,17,21,21,21,10),
    'X': (17,17,10,4,10,17,17),
    'Y': (17,17,10,4,4,4,4),
    'Z': (31,1,2,4,8,16,31),
    '!': (4,4,4,4,4,0,4),
    '*': (0,10,31,31,14,4,0),
}

MESSAGE = 'GREETZ FROM THE DEEP!   *   24 THREADS   8 ARMS   0 ASSEMBLERS   *'


def ticker(v):
    columns = [0]
    for ch in MESSAGE:
        for i in range(5):
            columns.append(sum(((row >> (4-i)) & 1) << (6-j) for j,row in enumerate(FONT[ch])))
        columns.append(0)
    # Jump over the read-only column data.
    v.p.hex('e9');v.p.rel('scroll')
    v.p.align(4)
    v.p.label('letters')
    for col in columns:v.p.u32(col)
    v.p.label('scroll')
    v.put(5,'time')
    v.scale(6,0,45.,-81.)
    v.mad(6,5,(len(columns)+162)/12.)
    v.mul(7,5,.582)
    v.wave(8,0,.487,7)
    v.scale(9,1,45.,38.)
    v.mad(9,8,3.55)
    for dx,dy in [(-.535,.694),(0.,0.)]:
        v.add(10,6,dx)
        v.high(10,10,0.)
        v.low(10,10,float(len(columns)-1))
        v.integer(11,10)
        v.add(12,9,dy)
        v.high(12,12,-1.)
        v.low(12,12,7.)
        v.integer(13,12)
        # 16 independent column fetches, one per output lane.
        v.p.hex('c5 f4 46 c9 62 b2 7d 49 90 3c 9d');v.p.ptr('letters')
        v.z(0x45,7,7,13,2,1)
        v.z(0xdb,7,7,pack('<I',1),1,1)
        v.real(7,7)
        if dx:
            v.blend(7,(29,6,56))
        else:
            v.fold(10,10)
            v.fold(11,12)
            v.high(10,10,11)
            v.scale(10,10,-8.,4.51)
            v.limit(10,10)
            v.mul(7,7,10)
            v.scale(14,12,26.,93.)
            v.scale(15,12,43.,-106.)
            v.high(15,15,27.)
            v.blend(7,(255,(14,),(15,)))
