"""Check the 4 KiB executable, its offline outputs and the SDL player."""
import os
import subprocess
import sys
from array import array
from hashlib import sha256
from math import sqrt
from pathlib import Path

sys.dont_write_bytecode = True
import build

ROOT = Path(__file__).resolve().parent
EXE = ROOT / 'nova'
ENV = dict(os.environ, SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy')


def run(mode, expected=0):
    result = subprocess.run([EXE, mode], env=ENV, capture_output=True, timeout=30)
    if result.returncode != expected:
        raise RuntimeError(f'nova {mode} exited {result.returncode} {result.stderr[:500]!r}')
    return result.stdout


def frame(second):
    pixels = bytearray(run(f'{second:02d}'))
    assert len(pixels) == 1280 * 720 * 4, f'Incomplete frame at {second}s'
    del pixels[3::4]  # Ignore the unused byte of each BGR0 pixel.
    assert pixels != pixels[:3] * (1280 * 720), f'Flat frame at {second}s'
    return sha256(pixels).digest()


def verify():
    disk = EXE.read_bytes()
    assert disk.startswith(b'\x7fELF') and os.access(EXE, os.X_OK)
    assert len(disk) <= 4096, f'Exceeded 4 KiB by {len(disk) - 4096} bytes'
    assert bytes.fromhex((ROOT / 'nova.hex').read_text('ascii')) == disk
    assert build.build() == disk, 'Rebuild differs from nova'
    print(f'ELF, hex and rebuild agree at {len(disk):,} bytes', sha256(disk).hexdigest())

    frames = [frame(t) for t in range(4, 64, 8)]
    assert len(set(frames)) == len(frames), 'Repeated frame between sections'
    assert frames[3] == frame(28), 'Non-deterministic frame'
    assert run('00') == bytes(1280*720*4), 'The opening should be black'
    assert run('12k') != run('12') and run('20k') != run('20')
    for bad in ['4', '64', '99', '1x', '43kk']:
        assert not run(bad, expected=1)
    print('Eight distinct frames, repeatability, prism switch and time bounds passed')

    pcm = run('a')
    assert len(pcm) == 64 * 48000 * 2 * 2
    assert run('a') == pcm, 'Non-deterministic audio'
    samples = array('h', pcm)
    assert samples[::2] != samples[1::2], 'Expected different left and right channels'
    peak = max(map(abs, samples)) / 32768
    rms = sqrt(sum(x*x for x in samples) / len(samples)) / 32768
    assert 0.001 < rms < peak <= 1, 'Expected a varying signal'
    section = 8 * 48000 * 2
    for i in range(0, len(samples), section):
        for ch in (0, 1):
            channel = samples[i+ch:i+section:2]
            assert min(channel) < max(channel), f'Silent or constant channel at {i//96000}s'
    print(f'64 seconds of repeatable stereo, RMS {rms:.4f}, peak {peak:.4f}')

    run('t')
    print('SDL dummy video and audio smoke test passed')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run verification without -O')
    verify()
