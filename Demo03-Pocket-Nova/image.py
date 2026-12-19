"""Little-endian byte and address fields shared by the demo and ELF header."""
from struct import pack


class Image:
    def __init__(self, base):
        self.base = base
        self.data = bytearray()
        self.names = {}
        self.fix = []

    @property
    def pc(self):
        return self.base + len(self.data)

    def label(self, name):
        if name in self.names:
            raise ValueError(f'duplicate label {name}')
        self.names[name] = self.pc

    def raw(self, data):
        self.data.extend(data)

    def hex(self, text):
        self.raw(bytes.fromhex(text))

    def u32(self, value):
        self.raw(pack('<I', value & 0xffffffff))

    def align(self, n):
        self.raw(bytes(-self.pc % n))

    def ptr(self, name, add=0):
        self.fix.append((len(self.data), name, add, 4))
        self.u32(0)

    def rel(self, name, add=0):
        self.ptr(name, add - self.pc - 4)

    def short(self, opcode, name):
        self.hex(opcode)
        self.fix.append((len(self.data), name, -self.pc-1, 1))
        self.raw(b'\0')

    def finish(self):
        for off, name, add, size in self.fix:
            address = name if isinstance(name, int) else self.names[name]
            try:
                self.data[off:off+size] = (address+add).to_bytes(size,'little',signed=True)
            except OverflowError:
                raise ValueError(f'{name} needs a longer displacement ({address+add})') from None
        return bytes(self.data)
