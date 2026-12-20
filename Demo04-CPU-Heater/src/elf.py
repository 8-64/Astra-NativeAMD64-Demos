"""Small ELF64 file writer. All code arrives as bytes, including _start.
No assembly language, object files, compiler, linker or external build tools.
"""
from pathlib import Path
from tempfile import NamedTemporaryFile
from struct import pack, pack_into

BASE = 0x400000
INTERP = b'/lib64/ld-linux-x86-64.so.2\0'
HEADER = 512


def rounded(n, a):
    return (n + a - 1) & -a


class Image:
    def __init__(self):
        self.data = bytearray(HEADER)
        self.names = {}
        self.fix = []
        self.near = []
        self.space = []
        self.imports = {}
        self.label('_start')
        # Linux process entry -> glibc. Pass argc, argv, rtld_fini and stack end.
        self.hex('31 ed 49 89 d1 5e 48 89 e2 48 83 e4 f0 50 54 45 31 c0 31 c9 bf')
        self.ptr('main')
        self.lib('__libc_start_main')
        self.hex('0f 0b')

    def label(self, name):
        if name in self.names:
            raise ValueError(f'duplicate label {name}')
        self.names[name] = BASE + len(self.data)

    def raw(self, b):
        self.data.extend(b)

    def hex(self, h):
        self.raw(bytes.fromhex(h))

    def u32(self, value):
        self.raw(pack('<I', value & 0xffffffff))

    def align(self, n):
        self.raw(bytes(-len(self.data) % n))

    def bss(self, name, size, align=64):
        self.space.append((name, size, align))

    def ptr(self, name, add=0):
        self.fix.append((len(self.data), name, add))
        self.u32(0)

    def rel(self, name, add=0):
        self.ptr(name, add - BASE - len(self.data) - 4)

    def short(self, opcode, name):
        self.hex(opcode)
        self.near.append((len(self.data), name))
        self.raw(b'\0')

    def jump(self, opcode, name):
        self.hex(opcode)
        self.rel(name)

    def call(self, name):
        self.jump('e8', name)

    def lib(self, name):
        self.imports.setdefault(name, len(self.imports))
        self.hex('ff 15')
        self.rel('@' + name)

    def write(self, filename='heater'):
        # Read/execute segment followed by a page-aligned data segment.
        sections = []
        def section(name, kind, flags, offset, size, link=0, info=0, align=8, entsize=0):
            sections.append((name, kind, flags, BASE + offset if flags else 0,
                             offset, size, link, info, align, entsize))
        section('', 0, 0, 0, 0, align=0)
        section('.interp', 1, 2, 448, len(INTERP), align=1)
        section('.text', 1, 6, HEADER, len(self.data)-HEADER, align=16)
        strings = bytearray(b'\0')
        def string(s):
            at = len(strings)
            strings.extend(s.encode() + b'\0')
            return at
        needed = [string('libSDL2-2.0.so.0'), string('libc.so.6'), string('libgomp.so.1')]
        symbols = bytearray(24)
        for name in self.imports:
            symbols.extend(pack('<IBBHQQ', string(name), 0x12, 0, 0, 0, 0))
        st = len(self.data)
        self.raw(strings)
        section('.dynstr', 3, 2, st, len(strings), align=1)
        self.align(8)
        sy = len(self.data)
        self.raw(symbols)
        section('.dynsym', 11, 2, sy, len(symbols), 3, 1, 8, 24)
        hs = len(self.data)
        n = len(self.imports)
        # One SysV hash chain, containing only undefined symbols.
        self.raw(pack('<IIII', 1, n+1, 1, 0))
        for i in range(1, n+1):
            self.u32(i+1 if i<n else 0)
        section('.hash', 5, 2, hs, len(self.data)-hs, 4, align=4, entsize=4)
        self.align(8)
        rela = len(self.data)
        rw = rounded(rela + 24*n, 4096)
        for i in range(n):
            self.raw(pack('<QQq', BASE + rw + 8*i, (i+1)<<32 | 6, 0))
        section('.rela.dyn', 4, 2, rela, 24*n, 4, entsize=24)
        self.align(4096)
        for name in self.imports:
            self.label('@' + name)
            self.raw(bytes(8))
        section('.got', 1, 3, rw, n*8)
        dyn = len(self.data)
        for key, val in [(1,d) for d in needed] + [
                (4,BASE+hs), (5,BASE+st), (6,BASE+sy), (10,len(strings)), (11,24),
                (7,BASE+rela), (8,24*n), (9,24), (0,0)]:
            self.raw(pack('<QQ', key, val))
        file_end = len(self.data)
        section('.dynamic', 6, 3, dyn, file_end-dyn, 3, entsize=16)
        at = bss = rounded(file_end, 4096)
        for name, size, align in self.space:
            assert name not in self.names, name
            at = rounded(at, align)
            self.names[name] = BASE + at
            at += size
        section('.bss', 8, 3, bss, at-bss, align=64)
        ss = len(self.data)
        section('.shstrtab', 3, 0, ss, 0, align=1)
        offsets = []
        for s in sections:
            offsets.append(len(self.data)-ss)
            self.raw(s[0].encode()+b'\0')
        size = len(self.data)-ss
        self.align(8)
        sh = len(self.data)
        for i, (_, *fields) in enumerate(sections):
            if i == len(sections)-1:
                fields[4] = size
            self.raw(pack('<IIQQQQIIQQ',offsets[i],*fields))
        ph = [(6,4,64,6*56,6*56,8), (3,4,448,len(INTERP),len(INTERP),1),
              (1,5,0,rw,rw,4096), (1,6,rw,file_end-rw,at-rw,4096),
              (2,6,dyn,file_end-dyn,file_end-dyn,8), (0x6474e551,6,0,0,0,16)]
        pack_into('<16sHHIQQQIHHHHHH', self.data, 0, b'\x7fELF\x02\x01\x01', 2, 62, 1,
                  BASE+HEADER, 64, sh, 0, 64, 56, len(ph), 64, len(sections), len(sections)-1)
        for i,(kind, flags, off, fs, ms, a) in enumerate(ph):
            addr = BASE + off if kind != 0x6474e551 else 0
            pack_into('<IIQQQQQQ',self.data,64+56*i,kind,flags,off,addr,addr,fs,ms,a)
        self.data[448:448+len(INTERP)] = INTERP
        for offset, name, add in self.fix:
            self.data[offset:offset+4] = pack('<i', self.names[name]+add)
        for offset, name in self.near:
            distance = self.names[name] - (BASE + offset + 1)
            if not -128 <= distance <= 127:
                raise ValueError(f'Long branch needed to {name}: {distance}')
            self.data[offset] = distance & 255
        path = Path(filename)
        # A player can keep running the previous image during a rebuild.
        with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            tmp.write(self.data)
        new = Path(tmp.name)
        new.chmod(0o755)
        new.replace(path)
