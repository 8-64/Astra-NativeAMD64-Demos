"""Compare each compact demo with its original, using headless SDL devices."""
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy')


def image(path):
    data = path.read_bytes()
    if not os.access(path, os.X_OK):
        raise PermissionError(f'{path} is missing execute permission')
    if bytes.fromhex(path.with_suffix('.hex').read_text('ascii')) != data:
        raise ValueError(f'{path} differs from its hex copy')
    return data


def run(path, cwd, args, expected):
    result = subprocess.run([path, *args], cwd=cwd, env=ENV, capture_output=True,
                            timeout=30, stdin=subprocess.DEVNULL)
    if result.returncode != expected:
        raise RuntimeError(f'{path.name} {args} exited {result.returncode}, '
                           f'expected {expected}. {result.stderr[:500]!r}')
    return result.stdout, result.stderr


def verify(original, duration, times):
    compact = original.with_name(original.name + '_min')
    full, small = image(original), image(compact)
    if len(small) >= len(full):
        raise ValueError(f'{compact.name} is no smaller than {original.name}')
    print(f'{compact.name}   {len(full):,} → {len(small):,} bytes   '
          f'{1 - len(small) / len(full):.1%} smaller. Both hex copies match.', flush=True)

    # Run the compact image with no sibling executable, hex, source or preview.
    with TemporaryDirectory(dir=ROOT) as folder:
        copy = Path(folder) / compact.name
        copy.write_bytes(small)
        copy.chmod(0o700)

        def compare(*args, expected=0, size=None):
            reference = run(original, folder, args, expected)
            if size is not None and len(reference[0]) != size:
                raise ValueError(f'{original.name} {args} produced {len(reference[0])} '
                                 f'bytes, expected {size}')
            if run(copy, folder, args, expected) != reference:
                raise ValueError(f'{compact.name} {args} output differs from original')

        compare('--help')
        compare('--unknown', expected=2)
        compare('--frame', str(duration), expected=2)
        compare('--audio', size=duration * 48000 * 2 * 4)
        variants = [('--fast',)]
        if original.name == 'abyss':
            variants.extend([('--ducks',), ('--kaleido',), ('--ducks', '--kaleido')])
        for seconds in times:
            compare('--frame', str(seconds), size=1280 * 720 * 4)
        for flags in variants:
            compare('--frame', '27', *flags, size=1280 * 720 * 4)
        compare('--smoke')
        compare('--smoke', '--mute', '--fullscreen', '--once', '--fast')
        print(f'  Matched CLI, {duration}s of stereo, {len(times) + len(variants)} '
              'frames and both SDL smoke tests.', flush=True)


if __name__ == '__main__':
    verify(ROOT / 'Demo01-Ion-Drift/iondrift', 90, [2, 8, 20.5, 33, 53, 68.5, 80, 87])
    verify(ROOT / 'Demo02-Abyss-FM/abyss', 96, [2, 8, 20.5, 33, 40, 53, 68.5, 80, 87, 93])
