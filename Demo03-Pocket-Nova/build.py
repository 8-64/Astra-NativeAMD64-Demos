#!/usr/bin/env python3
"""Build a Linux ELF directly from the byte recipes. The limit includes the header."""
import sys
from ctypes import CDLL, POINTER, byref, c_size_t, c_void_p, c_int, create_string_buffer
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into
from tempfile import NamedTemporaryFile

sys.dont_write_bytecode = True
from image import Image
from player import CODE, RW, END, player

BASE = 0x300000
ROOT = Path(__file__).resolve().parent
LIMIT = 4096


def compress(data):
    enc = CDLL('libbrotlienc.so.1').BrotliEncoderCompress
    enc.argtypes = [c_int, c_int, c_int, c_size_t, c_void_p, POINTER(c_size_t), c_void_p]
    out = create_string_buffer(2*len(data)+1024)
    n = c_size_t(len(out))
    if not enc(11, 16, 0, len(data), data, byref(n), out):
        raise RuntimeError('Brotli compression failed')
    return out.raw[:n.value]


def elf(raw):
    stream = compress(raw)
    if len(raw) >= RW-CODE:
        raise ValueError('Demo exceeds its memory allocation')
    p = Image(BASE)
    p.raw(bytes(64 + 6*56))
    interp = b'/lib64/ld-linux-x86-64.so.2\0'
    ip = p.pc
    p.raw(interp)
    strings = p.pc
    offsets = []
    p.raw(b'\0')
    for s in ('libSDL2-2.0.so.0', 'libc.so.6', 'libbrotlidec.so.1', 'libgomp.so.1',
              '__libc_start_main', 'dlsym', 'BrotliDecoderDecompress'):
        offsets.append(p.pc-strings)
        p.raw(s.encode()+b'\0')
    length = p.pc - strings
    symbols = p.pc
    p.raw(bytes(24))
    for off in offsets[4:]:
        p.raw(pack('<IBBHQQ',off,0x12,0,0,0,0))
    hashes = p.pc
    p.raw(pack('<7I', 1,4,1,0,2,3,0))
    rela = p.pc
    for i in range(3):
        p.raw(pack('<QQq',RW+8*i,((i+1)<<32)|6,0))
    dynamic = p.pc
    for tag,val in [(1,n) for n in offsets[:4]] + [
            (4,hashes),(5,strings),(6,symbols),(10,length),(11,24),
            (7,rela),(8,72),(9,24),(0,0)]:
        p.raw(pack('<QQ',tag,val))
    dynlen = p.pc-dynamic

    # Start glibc with our setup routine as main. The stack holds the loader
    # finalizer and argument vector just as in the two larger demos.
    entry = p.pc
    h, u = p.hex, p.u32
    h('31 ed 49 89 d1 5e 48 89 e2 48 83 e4 f0 50 54 45 31 c0 31 c9 bf')
    p.ptr('setup')
    h('ff 15'); p.rel(RW)
    p.label('setup')
    # BrotliDecoderDecompress(size, data, &unpacked_size, destination).
    h('56 56 68'); u(len(raw))
    h('48 89 e2 bf'); u(len(stream)); h('be'); p.ptr('stream')
    h('b9'); u(CODE); h('ff 15'); p.rel(RW+16)
    h('5a 59 5e ff c8'); p.short('75','error')
    # The demo pages start writable. Seal them read/execute before use.
    h('56 bf'); u(CODE); h('be'); u(len(raw)); h('ba'); u(5)
    h('b8'); u(10); h('0f 05 5f 85 c0'); p.short('75','error')
    h('e9'); p.rel(CODE)
    p.label('error')
    h('6a 01 58 c3')
    p.label('stream')
    p.raw(stream)
    size = len(p.data)
    ph = [(6,4,64,BASE+64,336,336,8),
          (3,4,ip-BASE,ip,len(interp),len(interp),1),
          (1,5,0,BASE,size,size,4096),
          (1,6,0,CODE,0,END-CODE,4096),
          (2,4,dynamic-BASE,dynamic,dynlen,dynlen,8),
          (0x6474e551,6,0,0,0,0,16)]
    pack_into('<16sHHIQQQIHHHHHH', p.data, 0, b'\x7fELF\x02\x01\x01',2,62,1,
              entry,64,0,0,64,56,6,0,0,0)
    for i,(kind,flags,off,addr,fs,ms,align) in enumerate(ph):
        pack_into('<IIQQQQQQ',p.data,64+56*i,kind,flags,off,addr,addr,fs,ms,align)
    return p.finish()


def build():
    from score import score
    from nova import draw
    p = Image(CODE)
    player(p)
    score(p)
    draw(p)
    return elf(p.finish())


if __name__ == '__main__':
    data = build()
    if len(data) > LIMIT:
        sys.exit(f'{len(data)-LIMIT} bytes over the 4 KiB limit')
    with NamedTemporaryFile(dir=ROOT, delete=False) as f:
        f.write(data)
    new = Path(f.name)
    new.chmod(0o755)
    new.replace(ROOT/'nova')
    (ROOT/'nova.hex').write_text(''.join(data[i:i+32].hex()+'\n'
                                        for i in range(0,len(data),32)), 'ascii')
    print(f'{len(data):,} bytes   {LIMIT-len(data)} free   SHA-256 {sha256(data).hexdigest()}')
