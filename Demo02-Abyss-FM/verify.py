"""Check the exact native image, its raw output, and a headless SDL run."""
import os
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from array import array
from math import isfinite

sys.dont_write_bytecode = True
from build import demo

ROOT = Path(__file__).resolve().parent
EXE = ROOT / 'abyss'
ENV = dict(os.environ, SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy')


def run(*args, expected=0, **env):
    result = subprocess.run([EXE,*args],capture_output=True,timeout=30,env={**ENV,**env})
    if result.returncode != expected:
        raise RuntimeError(f'{args} exited {result.returncode} {result.stderr[:500]!r}')
    return result.stdout


def verify():
    disk = EXE.read_bytes()
    assert bytes.fromhex((ROOT / 'abyss.hex').read_text()) == disk
    with TemporaryDirectory(dir=ROOT) as folder:
        rebuilt = Path(folder) / 'new'
        demo().write(rebuilt)
        assert rebuilt.read_bytes() == disk
    print('ELF, hex and fresh pack agree',sha256(disk).hexdigest())
    for bad in ['-1','96','inf','nan','15s','']:
        assert not run('--frame',bad,expected=2)
    assert not run('--frame',expected=2)
    assert not run('--unknown',expected=2)
    assert b'ABYSS FM' in run('--help')
    print('Command line and time bounds passed')

    # Packed frame layout, scene changes and deterministic work sharing.
    frames = set()
    for seconds in ['2','8','20.5','33','40','53','68.5','80','87','93']:
        pic = run('--frame',seconds)
        assert len(pic) == 1280*720*4
        assert pic[3::4] == b'\xff'*(1280*720)
        assert len(set(pic[::4])) > 100
        assert pic == run('--frame',seconds,'--mute')
        frames.add(sha256(pic).digest())
    assert len(frames) == 10
    variants = [run('--frame','27',*flags) for flags in ([],['--ducks'],['--kaleido'],['--ducks','--kaleido'])]
    assert len({sha256(frame).digest() for frame in variants}) == 4
    assert run('--fast','--frame','33') != run('--frame','33')
    black = bytes.fromhex('00 00 00 ff')*(1280*720)
    assert run('--frame','0') == black
    assert run('--frame','95.99999') == black
    print('Eight scenes, both titles, repeatability, supersampling and loop edges passed')

    pcm = run('--audio')
    assert len(pcm) == 96*48000*2*4 and pcm[:8] == pcm[-8:] == bytes(8)
    assert sha256(run('--audio')).digest() == sha256(pcm).digest()
    samples = array('f',pcm)
    assert all(map(isfinite,samples))
    peak = max(map(abs,samples))
    assert .1 < peak < 1 and samples[::2] != samples[1::2]
    print(f'96 seconds of deterministic stereo, peak {peak:.4f}')
    run('--smoke')
    run('--smoke','--mute','--fullscreen','--once','--fast')
    assert b'Continuing silently' in run('--smoke',SDL_AUDIODRIVER='nonexistent')
    run('--smoke',expected=1,SDL_VIDEODRIVER='nonexistent')
    print('SDL dummy player, fullscreen, mute and device errors passed')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run verification without -O')
    verify()
