"""ELF64 and AMD64 byte recipes for the two small editions.

The system loader binds glibc and SDL2. Our entry point runs the inverse of
codec.py, rebuilds the two demo-specific tables and calls the usual main.
"""
from struct import pack, pack_into
from codec import MASKS, MATCH, HASH, MASK32, TABLE

IMAGE = 0x300000
INTERP = b'/lib64/ld-linux-x86-64.so.2\0'
# Temporary work space inside the shows' zero-initialized video/audio buffers.
WORK, RAW, LAST, COUNTS = 0x500000, 0x501000, 0x600000, 0x800000
LIMIT = WORK + 16 * len(MASKS)


class Bytes:
    def __init__(self):
        self.data = bytearray(64 + 6*56)
        self.names = {}
        self.fix = []

    def mark(self, name):
        assert name not in self.names
        self.names[name] = IMAGE + len(self.data)

    def emit(self, *parts):
        for x in parts:
            self.data.extend(bytes.fromhex(x) if isinstance(x, str) else pack('<I', x & MASK32))

    def rel(self, op, name, size=4):
        self.emit(op)
        self.fix.append((len(self.data), name, size))
        self.data.extend(bytes(size))

    def finish(self):
        for offset, name, size in self.fix:
            target = self.names[name] if isinstance(name, str) else name
            distance = target - (IMAGE + offset + size)
            self.data[offset:offset+size] = distance.to_bytes(size, 'little', signed=True)
        return self.data


def decoder(p, size, checksum):
    """Integer-only bit prediction. Each model occupies four 32-bit words
    in WORK (key, counter pair address, vote, weight). Two more hold the
    match predictor's votes. All buffers start at zero on process entry.
    """
    h, rel, mark = p.emit, p.rel, p.mark
    # ESI scans packed bytes, EDI writes RAW, R8D = width, R9D = range code.
    # R10D = current match pointer (zero if absent), R11D = run length.
    p.rel('48 8d 35', 'stream')
    h('ad 0f c8 41 89 c1 41 83 c8 ff 45 31 d2 45 31 db bf', RAW)
    mark('byte')
    h('bb', WORK, '41 bf', p.names['masks'])
    mark('context')
    # Two-byte masks except for the longest histories.
    h('41 8b 0f 41 81 ff', p.names['wide_masks'])
    rel('73', 'wide', 1)
    h('0f b7 c9 49 83 ef 02')
    mark('wide')
    h('49 83 c7 04 89 c8 89 fa')
    mark('hash')
    h('ff ca d1 e9')
    rel('73', 'skip', 1)
    h('69 c0', 317, '44 0f b6 32 44 01 f0')
    mark('skip')
    h('85 c9')
    rel('75', 'hash', 1)
    h('69 c0', 257, '89 03 83 c3 10 81 fb', LIMIT)
    rel('75', 'context', 1)

    # Last position for the five-byte context. Continue longer matches.
    rel('69 05', WORK + MATCH*16 - 4)  # displacement precedes a 4-byte immediate
    h(HASH)
    h('c1 e8 0e 89 fa 87 14 85', LAST, '45 85 d2 44 0f 44 d2')
    h('41 bc', 1, '41 bd', 128)  # R12D prefix, R13D current bit mask
    mark('bit')
    h('45 31 f6 bb', WORK)
    mark('predict')
    h('8b 03 44 01 e0 69 c0', HASH, 'c1 e8 06 25', TABLE-2,
      '05', COUNTS, '89 43 04')
    # Difference of the two integer log counts, weighted into R14D.
    h('0f b6 08 0f b6 50 01 8d 4c 49 01 8d 54 52 01')
    h('0f bd c9 0f bd d2 29 ca 89 53 08 0f af 53 0c 41 01 d6')
    h('83 c3 10 81 fb', LIMIT)
    rel('75', 'predict', 1)
    h('45 85 d2')
    rel('74', 'mix', 1)
    h('41 8d 4b 01 0f bd c9 ff c1 ba', 3, '45 84 2a')
    rel('75', 'positive', 1)
    h('f7 d9 f7 da')
    mark('positive')
    h('89 4b 08 89 53 18 0f af 4b 0c 0f af 53 1c 01 d1 41 01 ce 83 c3 20')
    mark('mix')
    # Integer sigmoid, identical rounding on both sides of the codec.
    h('89 dd 44 89 f0 99 31 d0 29 d0 b9', 0xfffff, '39 c8 0f 47 c1')
    h('89 c1 c1 e9 10 0f b6 d4 81 c2', 256, 'd3 e2 8d 8a', 256)
    h('31 d2 b8', 1<<24, 'f7 f1 45 85 f6')
    rel('7e', 'split', 1)
    h('f7 d8 05', 65536)
    mark('split')
    h('44 89 c2 c1 ea 10 0f af d0 45 31 ff 41 39 d1')
    rel('72', 'one', 1)
    h('41 29 d1 41 29 d0')
    rel('eb', 'normalize', 1)
    mark('one')
    h('41 ff c7 41 89 d0')
    mark('normalize')
    h('41 81 f8', 1<<24)
    rel('73', 'adapt', 1)
    h('81 fe', p.names['end_stream'])
    rel('0f 83', 'error')
    h('41 c1 e0 08 41 c1 e1 08 44 8a 0e ff c6')
    rel('eb', 'normalize', 1)

    mark('adapt')
    # R15D holds the bit. Train all active weights, then update the counts.
    h('45 89 fe 41 c1 e6 10 41 29 c6 41 81 c6', 256, '41 c1 fe 09 bb', WORK)
    mark('train')
    h('8b 43 08 41 0f af c6 01 43 0c 8b 53 04 85 d2')
    rel('74', 'trained', 1)
    h('44 01 fa fe 02')
    rel('75', 'decay', 1)
    h('fe 0a')
    mark('decay')
    h('83 f2 01 80 3a 03')
    rel('76', 'trained', 1)
    h('d0 2a')
    mark('trained')
    h('83 c3 10 39 eb')
    rel('75', 'train', 1)
    h('45 85 d2')
    rel('74', 'prefix', 1)
    h('41 0f b6 02 44 85 e8 0f 95 c0 44 38 f8')
    rel('74', 'prefix', 1)
    h('45 31 d2 45 31 db')
    mark('prefix')
    h('45 01 e4 45 01 fc 41 d1 ed')
    rel('0f 85', 'bit')
    h('45 85 d2')
    rel('74', 'store', 1)
    h('41 ff c2 41 ff c3')
    mark('store')
    h('44 89 e0 aa 81 ff', RAW + size)
    rel('0f 85', 'byte')

    # Check all decoded bytes before using any as indexes or instructions.
    h('31 c0 be', RAW)
    mark('check')
    h('69 c0', 317, '32 06 ff c6 39 fe')
    rel('75', 'check', 1)
    h('3d', checksum)
    rel('0f 85', 'error')


def restore(p, m, src):
    h, rel, mark = p.emit, p.rel, p.mark
    # Copy the player and titles. Reinsert compact AVX-512 operands.
    h('be', src['engine'], 'bf', m['main'], 'b9', m['rows']-m['main'], 'f3 a4 bb', src['refs'])
    mark('raster')
    h('ac 3c', f"{m['tag']:02x}")
    rel('75', 'literal', 1)
    h('b0 62 aa a5 a4 0f b7 03 83 c3 02 85 c0')
    rel('75', 'operand', 1)
    h('b8', m['lanes'])
    rel('eb', 'displacement', 1)
    mark('operand')
    h('3d', 0x8000)
    rel('72', 'constant', 1)
    h('8d 04 85', m['power']-4*0x8000)
    rel('eb', 'displacement', 1)
    mark('constant')
    h('8d 04 85', m['tables']-4)
    mark('displacement')
    h('29 f8 83 e8 04 ab')
    rel('eb', 'advance', 1)
    mark('literal')
    h('aa')
    mark('advance')
    h('81 ff', m['tables'])
    rel('75', 'raster', 1)
    h('be', src['constants'], 'b9', m['song']-m['tables'], 'f3 a4')

    # Both ordered dictionaries use the same cumulative sum.
    for label, start, end in [('floats', m['pool'], m['pool_end']),
                               ('patches', src['tables'], src['notes'])]:
        h('be', start, '31 d2')
        mark(label)
        h('ad 01 c2 89 56 fc 81 fe', end)
        rel('75', label, 1)
    # EDI points at mus_song, ESI at its index stream.
    mark('bus')
    h('31 d2')
    mark('note')
    h('80 3e ff')
    rel('74', 'sentinel', 1)
    lookup = src['tables']
    for i, (n, width) in enumerate(zip(m['counts'], m['widths'])):
        h('0f b6 06 ff c6' if width == 1 else '0f b7 06 83 c6 02')
        h('8b 04 85', lookup)
        if i == 0:
            h('01 d0 89 c2')  # sample time delta
        h('ab')
        lookup += n*4
    rel('eb', 'note', 1)
    mark('sentinel')
    h('ff c6 83 c8 ff ab 81 fe', src['names'])
    rel('75', 'bus', 1)

    # Resolve the original SDL and libc functions in their usual slot order.
    h('89 f3 bd', m['got']+8)
    mark('bind')
    h('89 de 31 ff')
    rel('ff 15', m['base']+8)  # dlsym(RTLD_DEFAULT, name)
    h('48 85 c0')
    rel('0f 84', 'error')
    h('48 89 45 00 83 c5 08 31 c0 89 df 83 c9 ff f2 ae 89 fb 80 3b 00')
    rel('75', 'bind', 1)

    # Return the borrowed work pages as zero-filled memory. Make the finished
    # code read/execute only. No page ever has both write and execute access.
    h('bf', WORK, 'be', COUNTS+TABLE-WORK, 'ba', 4, 'b8', 28, '0f 05 85 c0')
    rel('75', 'error', 1)
    h('bf', m['base'], 'be', m['got']-m['base'], 'ba', 5, 'b8', 10, '0f 05 85 c0')
    rel('75', 'error', 1)
    h('41 5f 41 5e 41 5d 41 5c 5d 5b 5a 5e 5f')
    rel('e9', m['main'])
    mark('error')
    h('b8', 1, 'bf', 2)
    rel('48 8d 35', 'message')
    message = b'Compact demo initialization failed.\n'
    h('ba', len(message), '0f 05 bf', 1, 'b8', 231, '0f 05')
    mark('message')
    p.data.extend(message)


def executable(data, packed, m):
    p = Bytes()
    h = p.emit
    assert m['bss'] <= WORK and COUNTS+TABLE <= m['end']
    assert RAW + len(data) < LAST and LAST + (1<<20) <= COUNTS
    src = {}
    pos = RAW
    for name, length in m['lengths'].items():
        src[name] = pos
        pos += length

    # Minimal dynamic tables. Only two standard entry points need eager
    # relocations. All other names share the shows' compressed string data.
    p.mark('interp')
    p.data.extend(INTERP)
    strings = bytearray(b'\0')
    offsets = []
    for name in ('libSDL2-2.0.so.0', 'libc.so.6', '__libc_start_main', 'dlsym'):
        offsets.append(len(strings))
        strings.extend(name.encode()+b'\0')
    p.mark('strings')
    p.data.extend(strings)
    p.data.extend(bytes(-len(p.data) % 8))
    p.mark('symbols')
    p.data.extend(bytes(24))
    for off in offsets[2:]:
        p.data.extend(pack('<IBBHQQ', off, 0x12, 0, 0, 0, 0))
    p.mark('hashes')
    h(1, 3, 1, 0, 2, 0)
    p.mark('rela')
    for i in range(2):
        p.data.extend(pack('<QQq', m['base'] + 8*i, ((i+1)<<32)|6, 0))
    p.mark('dynamic')
    for tag, val in [(1,offsets[0]), (1,offsets[1]), (4,p.names['hashes']),
                     (5,p.names['strings']), (6,p.names['symbols']), (10,len(strings)),
                     (11,24), (7,p.names['rela']), (8,48), (9,24), (0,0)]:
        p.data.extend(pack('<QQ', tag, val))
    dyn_size = IMAGE + len(p.data) - p.names['dynamic']
    p.mark('masks')
    assert LIMIT + 32 <= RAW - 32
    for mask in MASKS[:-2]:
        p.data.extend(pack('<H', mask))
    p.mark('wide_masks')
    h(*MASKS[-2:])
    p.mark('stream')
    p.data.extend(packed)
    p.mark('end_stream')
    p.mark('entry')
    # Linux entry, as in src/elf.py. Supply the setup routine as glibc main.
    h('31 ed 49 89 d1 5e 48 89 e2 48 83 e4 f0 50 54 45 31 c0 31 c9')
    p.rel('48 8d 3d', 'setup')
    p.rel('ff 15', m['base'])
    h('0f 0b')
    p.mark('setup')
    h('57 56 52 53 55 41 54 41 55 41 56 41 57')
    checksum = 0
    for byte in data:
        checksum = ((checksum * 317) ^ byte) & MASK32
    decoder(p, len(data), checksum)
    restore(p, m, src)
    size = len(p.data)
    assert IMAGE + size < m['base']
    ph = [(6,4,64,IMAGE+64,6*56,6*56,8),
          (3,4,p.names['interp']-IMAGE,p.names['interp'],len(INTERP),len(INTERP),1),
          (1,5,0,IMAGE,size,size,4096),
          (1,6,0,m['base'],0,m['end']-m['base'],4096),
          (2,4,p.names['dynamic']-IMAGE,p.names['dynamic'],dyn_size,dyn_size,8),
          (0x6474e551,6,0,0,0,0,16)]
    pack_into('<16sHHIQQQIHHHHHH', p.data, 0, b'\x7fELF\x02\x01\x01', 2,62,1,
              p.names['entry'],64,0,0,64,56,len(ph),0,0,0)
    for i,(kind, flags, off, addr, fs, ms, align) in enumerate(ph):
        pack_into('<IIQQQQQQ', p.data, 64+56*i, kind,flags,off,addr,addr,fs,ms,align)
    return p.finish()
