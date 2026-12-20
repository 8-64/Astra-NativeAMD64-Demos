"""Reproduce the ELF, exercise all four kernels briefly and check the show.

Only --self-test runs the actual FMA worker code. No sustained load.
"""
import os
import subprocess
import sys
from array import array
from hashlib import sha256
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
import build
import verify_guard
import verify_sensor

ROOT = Path(__file__).resolve().parent
EXE = ROOT/'heater'
ENV = dict(os.environ, SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy',
           OMP_WAIT_POLICY='PASSIVE', OMP_THREAD_LIMIT='3')


def run(*opts, expected=0, exe=EXE):
    result = subprocess.run([exe, *opts], env=ENV, capture_output=True, timeout=15)
    if result.returncode != expected:
        raise RuntimeError(f'{opts} returned {result.returncode} {result.stderr[:500]!r}')
    return result.stdout


def frame(t, *options):
    pixels = bytearray(run('--frame', str(t), *options))
    assert len(pixels) == 1280*720*4
    del pixels[3::4]
    assert pixels != pixels[:3] * (1280*720), f'Flat frame at {t}s'
    return sha256(pixels).digest()


def verify():
    disk = EXE.read_bytes()
    assert disk.startswith(b'\x7fELF') and os.access(EXE, os.X_OK)
    assert bytes.fromhex((ROOT/'heater.hex').read_text('ascii')) == disk
    with TemporaryDirectory(dir=ROOT) as temp:
        path = Path(temp)/'rebuild'
        p = build.demo()
        p.write(path)
        assert path.read_bytes() == disk, 'Rebuild differs from heater'
        assert 'fixture_samples' not in p.names and 'hw_path' in p.names
        print(f'ELF, hex and rebuild agree at {len(disk):,} bytes', sha256(disk).hexdigest())
        assert b'matched' in run('--self-test')
        # Force a one-bit difference in one lane of the reference. Only one
        # batch runs in this separate test image, with no worker threads.
        p = build.demo()
        p.data[p.names['ref0'] - build.BASE] ^= 1
        p.write(path)
        run('--self-test', exe=path, expected=7)
        print('Four short FMA batches matched, and a bad reference was rejected')

    for args in ('--headless', '--seconds 1', '--threads 2', '--kernel mixed',
                 '--limit 78', '--frame nan', '--frame -1', '--frame 60', '--frame 2x',
                 '--stress --self-test', '--stress --smoke', '--stress --frame 1',
                 '--stress --threads 25', '--stress --seconds 0', '--stress --seconds 601',
                 '--stress --limit 59', '--stress --limit 91', '--stress --limit 70x'):
        assert not run(*args.split(),expected=2), args
    print('Bad parameter combinations and out-of-range values rejected')

    frames = [frame(t,'--no-hud') for t in (4,11,18,26,34,41,48,56)]
    assert len(set(frames)) == len(frames)
    assert frames[3] == frame(26,'--no-hud') and frames[3] != frame(26)
    assert frame(18,'--no-hud','--tunnel') == frames[2]
    assert frame(4,'--no-hud','--tunnel') != frames[0]
    assert run('--no-hud','--frame','0') == bytes(1280*720*4)
    print('Eight distinct shots, repeatability, opening fade and HUD passed')

    pcm = run('--audio')
    assert len(pcm) == 60*48000*4 and pcm == run('--audio')
    samples = array('h',pcm)
    assert samples[::2] != samples[1::2]
    peak = max(map(abs,samples)) / 32768
    rms = sqrt(sum(x*x for x in samples) / len(samples)) / 32768
    assert .001 < rms < peak < 1 and samples[0] == samples[-1] == 0
    for act in range(8):
        for side in (0,1):
            channel = samples[act*720000+side:(act+1)*720000:2]
            assert min(channel) < 0 < max(channel)
    print(f'60 seconds of repeatable stereo, RMS {rms:.4f}, peak {peak:.4f}')
    run('--smoke')
    run('--smoke','--no-hud','--mute')
    print('SDL dummy player passed with and without sound and HUD')
    verify_sensor.verify()
    verify_guard.verify()


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run verification without -O')
    verify()
