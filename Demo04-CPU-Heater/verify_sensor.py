"""Exercise the native k10temp reader against an isolated, temporary hwmon tree."""
import sys
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from src.elf import Image
from src.sensor import sensor


def _reader(path):
    p = Image()
    sensor(p)
    # Redirect only this in-memory copy to the child's working directory.
    template = b'/sys/class/hwmon/hwmon%d\0'
    if p.data.count(template) != 1:
        raise RuntimeError('Unexpected sensor path')
    p.data = p.data.replace(template, b'./hwmon%d'.ljust(len(template), b'\0'))

    # One request byte per sample. Keep the process alive to test device pinning.
    p.label('main')
    p.hex('53 bf'); p.u32(10); p.lib('alarm')
    p.label('poll')
    p.lib('getchar'); p.hex('85 c0'); p.short('78', 'done')
    p.call('temperature')
    p.hex('89 c2 bf'); p.u32(1); p.hex('be'); p.ptr('format')
    p.hex('31 c0'); p.lib('dprintf'); p.short('eb', 'poll')
    p.label('done'); p.hex('31 c0 5b c3')
    p.label('format'); p.raw(b'%u\n\0')
    p.write(path)


def verify():
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        root = Path(tmp)
        _reader(root/'reader')
        device = root/'device'
        name, value = device/'name', device/'temp1_input'
        alias = root/'hwmon17'
        with Popen(['./reader'], cwd=root, stdin=PIPE, stdout=PIPE, bufsize=0) as child:
            def expect(expected, case):
                child.stdin.write(b'?')
                got = child.stdout.readline()
                if got != f'{expected}\n'.encode():
                    raise AssertionError((case, expected, got))

            expect(0, 'no devices')
            device.mkdir()
            alias.symlink_to(device)
            value.write_bytes(b'46000\n')
            for wrong in (b'amdgpu\n', b'k10temp', b'k10temp\nextra'):
                name.write_bytes(wrong)
                expect(0, wrong)
            name.write_bytes(b'k10temp\n')
            for n in (1000, 9999, 10000, 46750, 84999, 85000, 99999, 100000, 125000):
                value.write_bytes(f'{n}\n'.encode())
                expect(n, n)
            for bad in (b'', b'0\n', b'999\n', b'0000\n', b'048000\n', b'125001\n',
                        b'1000000\n', b'-1000\n', b'+1000\n', b' 1000\n', b'1000 ',
                        b'48000', b'48.00\n', b'48000\r\n', b'4800\0\n',
                        b'48000\n\n', b'48000\n' + b'9'*40):
                value.write_bytes(bad)
                expect(0, bad)
            value.unlink()
            expect(0, 'missing temperature')
            other = root/'hwmon18'
            other.mkdir()
            (other/'name').write_bytes(b'k10temp\n')
            (other/'temp1_input').write_bytes(b'33000\n')
            value.symlink_to(other/'temp1_input')
            expect(0, 'symlinked attribute')
            value.unlink()
            value.write_bytes(b'52000\n')
            for i in range(500):
                expect(52000, i)
            name.write_bytes(b'amdgpu\n')
            expect(0, 'driver changed')
            alias.unlink()
            expect(0, 'device vanished with another k10temp available')
            alias.symlink_to(other)
            expect(0, 'hwmon index reused')
        if child.returncode:
            raise RuntimeError(f'Reader exited with {child.returncode}')
    print('Native k10temp parsing, repeated reads and device identity passed')


if __name__ == '__main__':
    verify()
