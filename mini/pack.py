"""Build the two compact demos from their original byte recipes."""
import subprocess
import sys
from pathlib import Path
from struct import pack, unpack_from
from tempfile import NamedTemporaryFile, TemporaryDirectory

sys.dont_write_bytecode = True
from codec import encode, MASK32

ROOT = Path(__file__).resolve().parents[1]
DEMOS = {'iondrift': 'Demo01-Ion-Drift', 'abyss': 'Demo02-Abyss-FM'}
TAG = 7


def deltas(words):
    prev = 0
    out = bytearray()
    for x in words:
        out.extend(pack('<I', (x-prev) & MASK32))
        prev = x
    return out


def graphics(p, data, meta):
    """Split vector instructions from their operands, using 16-bit pool indexes."""
    a = p.names
    keys = {k for k in a if k.startswith('k') and k[1:].isdigit()}
    start = a['row0']
    tables = min(a[k] for k in keys)
    pool = a['k0']  # All larger vectors and doubles precede the float pool.
    floats = sorted(a[k] for k in keys if a[k] >= pool)
    assert floats == list(range(pool, pool + len(floats)*4, 4))
    end = pool + 4*len(floats)
    def u32(addr):
        return unpack_from('<I', data, addr - meta['base'])[0]

    order = sorted(floats, key=u32)
    moved = {addr:pool+4*i for i, addr in enumerate(order)}
    meta.update(tables=tables, pool=pool, pool_end=end, tag=TAG)

    body, refs = bytearray(), bytearray()
    cursor = start - meta['base']
    for off, name, add in p.fix:
        ip = meta['base'] + off
        if not (start <= ip < tables and data[off-6] == 0x62 and data[off-1] & 0xc7 == 5):
            assert name not in keys
            continue
        assert add == -ip-4 and cursor <= off-6
        body.extend(data[cursor:off-6])
        body.append(TAG)
        body.extend(data[off-5:off])
        cursor = off + 4
        assert a[name] % 4 == 0
        if name == 'lanes':
            idx = 0
        elif name in keys:
            idx = 1 + (moved.get(a[name], a[name]) - tables)//4
            assert 0 < idx < 0x8000
        else:
            idx = 0x8000 + (a[name] - a['power'])//4
            assert 0x8000 <= idx <= 0xffff
        refs.extend(pack('<H', idx))
    body.extend(data[cursor:tables-meta['base']])
    # No literal opcode or operand in the stripped raster may equal the marker.
    assert body.count(TAG) == len(refs)//2
    return body, refs, deltas(map(u32, order))


def song(raw, meta):
    """Code each 16-byte note as four indexes, keeping the three buses in order."""
    buses, words = [], [set() for _ in range(4)]
    i = 0
    for _ in range(3):
        prev, notes = 0, []
        while raw[i:i+4] != b'\xff'*4:
            start, *rest = unpack_from('<4I', raw, i)
            row = [(start-prev) & MASK32, *rest]
            for col, value in zip(words, row):
                col.add(value)
            notes.append(row)
            i += 16
            prev = start
        i += 4
        buses.append(notes)
    assert i == len(raw) and len(words[0]) < 256
    lookup = [{v:i for i, v in enumerate(sorted(col))} for col in words]
    widths = [1 if len(col) <= 256 else 2 for col in words]
    meta.update(widths=widths, counts=list(map(len, words)))
    events = bytearray()
    for bus in buses:
        for note in bus:
            for dic, width, val in zip(lookup, widths, note):
                events.extend(dic[val].to_bytes(width, 'little'))
        events.append(255)
    return deltas(v for col in lookup for v in col), events


def prepare(name):
    folder = ROOT / DEMOS[name]
    sys.path.insert(0, str(folder))
    from build import BASE, demo
    p = demo()
    end = len(p.data)
    with TemporaryDirectory(dir=folder) as tmp:
        p.write(Path(tmp)/'reference')
    assert p.data == (folder/name).read_bytes() == bytes.fromhex((folder/(name+'.hex')).read_text())
    a = p.names
    meta = dict(base=BASE, main=a['main'], rows=a['row0'], lanes=a['lanes'],
                power=a['power'], song=a['mus_song'], got=a['@__libc_start_main'],
                bss=a['pixels'], end=a['mus_r'] + p.space[-1][1])
    assert list(p.imports)[0] == '__libc_start_main' and p.space[-1][0] == 'mus_r'
    assert all(a['@'+key] == meta['got']+8*i for i, key in enumerate(p.imports))
    assert meta['got'] % 4096 == 0 and BASE+end <= meta['got']
    body, refs, pool = graphics(p, p.data, meta)
    tables, notes = song(p.data[a['mus_song']-BASE:end], meta)
    parts = {
        'engine': p.data[a['main']-BASE:a['row0']-BASE],
        'graphics': body,
        'refs': refs,
        'constants': p.data[meta['tables']-BASE:meta['pool']-BASE] + pool,
        'synth': p.data[meta['pool_end']-BASE:a['mus_song']-BASE],
        'tables': tables,
        'notes': notes,
        'names': b''.join(s.encode()+b'\0' for s in list(p.imports)[1:]) + b'\0'
    }
    meta['lengths'] = {key: len(part) for key, part in parts.items()}
    return b''.join(parts.values()), meta


def save(path, data, permissions):
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    new = Path(f.name)
    new.chmod(permissions)
    new.replace(path)


def release(name):
    from native import executable
    data, meta = prepare(name)
    print(f'Compressing {name}...', flush=True)
    packed = encode(data)
    image = executable(data, packed, meta)
    path = ROOT / DEMOS[name] / (name+'_min')
    save(path, image, 0o755)
    save(path.with_suffix('.hex'), b''.join(image[i:i+32].hex().encode()+b'\n'
                                           for i in range(0,len(image),32)), 0o644)
    print(f'{name}_min  {len(packed):,} compressed bytes  {len(image):,} bytes total')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Build without -O so that layout checks run')
    if len(sys.argv) == 1:
        for name in DEMOS:
            subprocess.run([sys.executable, __file__, name], check=True)
    elif len(sys.argv) == 2 and sys.argv[1] in DEMOS:
        release(sys.argv[1])
    else:
        sys.exit('Usage: python3 mini/pack.py [iondrift|abyss]')
