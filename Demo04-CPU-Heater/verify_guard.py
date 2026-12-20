"""Offline safety tests using temporary ELFs with sleeping workers.

The production sensor and hot kernels are never linked into these fixtures.
The CLI, session, monitor, stop arbitration and SDL control loop are real.
No readings or thresholds in the shipped heater are changed.
"""
import os
import subprocess
import sys
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.dont_write_bytecode = True
import build
from src.kernels import PROFILES, OPS
from src.load import REASONS

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='dummy')
MARKER = b'fixture worker\n'
HEADER = b'elapsed_ms,tctl_mC,peak_mC,workers,gflop_s'


def key(k, repeat=False):
    return pack('<6I40x', 0x300, 0, 0, 1 + (repeat << 8), 0, ord(k))


def click(x, y, button=1):
    return pack('<7I36x', 0x401, 0, 0, 0, 0x10100 + button, x, y)


def scripted_draw(p, events, shorten):
    """Trace real session state, then inject one SDL event per rendered frame."""
    h, rel = p.hex, p.rel
    p.bss('fixture_frame', 4)
    h('53')
    for field in ('fixture_frame', 'monitored', 'created', 'duration', 'elapsed', 'play_ms'):
        h('8b 05'); rel(field); h('50')
    h('bf'); p.u32(1); h('be'); p.ptr('fixture_format')
    for op, field in zip(('8b 15', '8b 0d', '44 8b 05', '44 8b 0d'),
                         ('stress', 'notice', 'locked', 'profile')):
        h(op); rel(field)
    h('31 c0'); p.lib('dprintf'); h('48 83 c4 30')
    h('83 3d'); rel('stress', -1); h('00'); p.short('74', 'fixture_next')
    # Do not stop a freshly launched worker before its first sleeping batch.
    h('83 3d'); rel('fixture_seen', -1); h('00'); p.short('74', 'fixture_return')
    if shorten:
        # Delay the next event until the session automatically returns to Demo.
        h('c7 05'); rel('deadline', -4); p.u32(200)
        p.short('eb', 'fixture_return')
    p.label('fixture_next')
    h('8b 05'); rel('fixture_frame')
    h('3d'); p.u32(len(events)); p.short('73', 'fixture_return')
    h('ff 05'); rel('fixture_frame')
    # SDL_PushEvent expects a writable SDL_Event. Copy it onto the stack.
    h('c1 e0 06 8d b0'); p.ptr('fixture_events')
    h('48 83 ec 40 48 89 e7 b9'); p.u32(8); h('f3 48 a5 48 89 e7')
    p.lib('SDL_PushEvent'); h('48 83 c4 40')
    p.label('fixture_return'); h('5b c3')
    p.label('fixture_format'); p.raw(b'UI' + b' %u'*10 + b'\n\0')
    p.label('fixture_events'); p.raw(b''.join(events))


def fixture(path, readings, *, mismatch=False, events=(), shorten=False,
            fail_thread=None, show=False, running_temp=None, wrap=False):
    """Supply preflight, launch and monitoring samples. Repeat the last one."""
    def sensor(p):
        p.bss('fixture_index', 4)
        p.label('temperature')
        if running_temp is not None:
            p.hex('83 3d'); p.rel('fixture_seen', -1); p.hex('00')
            p.short('74', 'fixture_initial')
            p.hex('b8'); p.u32(running_temp)
            p.short('eb', 'fixture_test_sample')
            p.label('fixture_initial')
        p.hex('8b 05'); p.rel('fixture_index')
        p.hex('ff 05'); p.rel('fixture_index')
        p.hex('3d'); p.u32(len(readings))
        p.short('72', 'fixture_sample')
        p.hex('b8'); p.u32(len(readings)-1)
        p.label('fixture_sample')
        p.hex('8b 04 85'); p.ptr('fixture_samples')
        p.label('fixture_test_sample')
        p.hex('85 c0'); p.short('79', 'fixture_ready')
        # A late reading should lose the race to the 500 ms worker timeout.
        p.hex('53 bf'); p.u32(800000); p.lib('usleep')
        p.hex('5b b8'); p.u32(48000)
        p.label('fixture_ready'); p.hex('c3')
        p.label('fixture_samples')
        for sample in readings:
            p.u32(sample)

    def sleeping(p):
        # The marker lets us verify that no worker ran on preflight failure.
        p.bss('fixture_seen', 4)
        for name in PROFILES:
            p.label(name)
        p.label('fixture_sleep')
        p.hex('83 3d'); p.rel('fixture_seen', -1); p.hex('00')
        p.short('75', 'fixture_wait')
        p.hex('ff 05'); p.rel('fixture_seen')
        p.hex('bf'); p.u32(2); p.hex('be'); p.ptr('fixture_marker')
        p.hex('ba'); p.u32(len(MARKER)); p.hex('b8 01 00 00 00 0f 05')
        p.label('fixture_wait')
        p.hex('53 bf'); p.u32(1000); p.lib('usleep')
        p.hex('5b b8'); p.u32(0 if mismatch else 1); p.hex('c3')
        p.label('fixture_marker'); p.raw(MARKER)
        p.label('profiles')
        for name in PROFILES:
            p.ptr(name)
        p.label('work_units')
        for units in OPS:
            p.u32(units)
        p.label('mode_names')
        for name in PROFILES:
            p.ptr('name_'+name)
        for name in PROFILES:
            p.label('name_'+name); p.raw(name.encode()+b'\0')

    def screen(p):
        p.label('draw')
        if wrap:
            # Seek to the last 300 ms once. Let the real player refill the
            # device and roll over while the independent Burn timer runs.
            h = p.hex
            p.bss('fixture_seek',4)
            h('53 83 3d'); p.rel('fixture_seek',-1); h('00')
            p.short('75','queue_trace')
            h('ff 05'); p.rel('fixture_seek')
            h('48 81 2d'); p.rel('media_epoch',-4); p.u32(59700)
            h('8b 3d'); p.rel('audio_device'); h('85 ff'); p.short('74','queue_trace')
            p.lib('SDL_ClearQueuedAudio')
            h('8b 3d'); p.rel('audio_device'); h('be'); p.ptr('music')
            h('ba'); p.u32(300*192); p.lib('SDL_QueueAudio')
            p.label('queue_trace')
            h('31 c0 8b 3d'); p.rel('audio_device'); h('85 ff'); p.short('74','queue_log')
            p.lib('SDL_GetQueuedAudioSize')
            p.label('queue_log')
            h('89 c2 bf'); p.u32(1); h('be'); p.ptr('queue_fmt'); h('31 c0')
            p.lib('dprintf'); h('5b')
            p.jump('e9','trace_start')
            p.label('queue_fmt'); p.raw(b'QUEUE %u\n\0')
            p.label('trace_start')
        if events:
            scripted_draw(p, events, shorten)
        else:
            p.hex('c3')
        p.label('hud'); p.hex('c3')
        p.label('synth'); p.hex('c3')

    emit_load = build.load

    def load(p):
        create_calls = 0
        lib = p.lib

        def inject_failure(name):
            nonlocal create_calls
            if name == 'pthread_create':
                create_calls += 1
                if create_calls == fail_thread:
                    p.hex('b8'); p.u32(11)  # EAGAIN
                    return
            lib(name)

        with patch.object(p, 'lib', inject_failure):
            emit_load(p)

    parts = dict(sensor=sensor, kernels=sleeping, load=load)
    if not show:
        parts.update(draw=screen, hud=lambda p: None, score=lambda p: None)
    with patch.multiple(build, **parts):
        p = build.demo()
        assert all(p.names[name] == p.names['fixture_sleep'] for name in PROFILES)
        assert 'fixture_samples' in p.names and 'hw_path' not in p.names
        p.write(path)


def check(path, readings, reason, *, peak, worker, options=(), live=False,
          video='dummy', **faults):
    fixture(path, readings, **faults)
    args = [path, '--stress', '--threads', '1', '--seconds', '2', *options]
    args.extend(['--mute'] if live else ['--headless'])
    result = subprocess.run(args, cwd=path.parent, env=dict(ENV, SDL_VIDEODRIVER=video),
                            capture_output=True, timeout=6)
    err = result.stderr
    assert result.returncode == (reason if reason >= 3 else 0), (args, err)
    assert REASONS[reason].encode() in err and f'peak {peak} mC'.encode() in err, err
    assert err.count(MARKER) == int(worker), err
    if worker:
        assert result.stdout.splitlines()[0] == HEADER
    return result


def switches(path):
    b, t, k, esc = key('b'), key('t'), key('k'), key('\x1b')
    forge = PROFILES.index('forge')

    def run(events, *, args=(), sensor=42000, reason=2, **options):
        fixture(path, [sensor], events=events, **options)
        result = subprocess.run([path, '--mute', *args], cwd=path.parent, env=ENV,
                                capture_output=True, timeout=5)
        assert result.returncode == (0 if reason == 2 else reason), result
        assert REASONS[reason].encode() in result.stderr, result
        rows = [tuple(map(int, row.split()[1:])) for row in result.stdout.splitlines()
                if row.startswith(b'UI ')]
        assert rows and rows[0][3] == forge and all(r[4] < 60000 for r in rows), rows
        clock = [r[4] for r in rows]
        assert clock == sorted(clock) and clock[-1] > clock[0], rows
        # A healthy Demo keeps the monitor, but only Burn has dedicated workers.
        assert all(bool(r[7]) == r[0] and r[8] == bool(sensor) for r in rows), rows
        assert (MARKER in result.stderr) == any(r[0] for r in rows), result
        return rows

    # Each row records state before the next queued event. A new worker may
    # take a frame to start, so keep the last row for each event index.
    demo, locked, burn = (0, 0, 0, forge), (0, 0, 1, forge), (1, 0, 0, forge)
    actions = [(key('b', True), demo), (t, locked), (key('t', True), locked), (t, demo),
               (b, burn), (key('b', True), burn), (k, burn), (b, demo),
               (key('h'), demo), (click(490, 35), demo), (key('h'), demo),
               (click(490, 35, 3), demo), (click(525, 35), demo),
               (click(490, 19), demo), (click(490, 64), demo),
               (click(459, 20), burn), (click(392, 20), burn), (click(458, 63), demo),
               (click(524, 63), burn), (click(393, 20), demo)]
    for step in range(1, len(PROFILES)+1):
        actions.append((k, (0, 0, 0, (forge+step) % len(PROFILES))))
    rows = run([event for event, _ in actions] + [esc])
    states = {r[-1]: r[:4] for r in rows}
    assert list(states.values()) == [demo] + [after for _, after in actions], states
    rows = run([b, esc], sensor=0)
    assert rows[-1][:2] == (0, 1) and not any(r[0] for r in rows), rows
    rows = run([b], sensor=89999, running_temp=90000, reason=3)
    assert any(r[0] for r in rows), rows
    for sample, code in ((0, 4), (-1, 5)):
        run([b], running_temp=sample, reason=code)
    for args, events, duration in (((), [b, esc], 180), (('--stress',), [esc], 60)):
        rows = run(events, args=args, shorten=True)
        active = [r for r in rows if r[0]]
        assert active and active[0][6] == duration and max(r[5] for r in active) > 0, rows
        assert rows[-1][0] == 0, rows
    print('B, T, K, clicks, refusal without a sensor, live cutoffs and timer return passed')


def verify():
    with TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp)/'guard-test'
        check(path, [0], 4, peak=0, worker=False)
        check(path, [90000], 3, peak=90000, worker=False)
        check(path, [51000, 0], 4, peak=51000, worker=False)
        check(path, [51000, 70000], 3, peak=70000, worker=False,
              options=('--limit', '70'))
        for thread in (1, 2):  # Watchdog, then worker
            check(path, [51000], 6, peak=51000, worker=False, fail_thread=thread)
        print('Missing or hot sensor and thread startup failures blocked work')

        default = check(path, [85000, 89999, 89999, 90000], 3, peak=90000, worker=True)
        assert b'kernel forge' in default.stderr, default
        assert 0 <= default.stderr.find(b'Tjmax') < default.stderr.index(MARKER), default
        lower = check(path, [84000, 84999, 85000], 3, peak=85000, worker=True,
                      options=('--limit', '85'))
        assert b'Tjmax' not in lower.stderr, lower
        check(path, [59000, 59999, 60000], 3, peak=60000, worker=True,
              options=('--limit', '60', '--kernel', 'fma256'), live=True)
        check(path, [52000, 49000, 0], 4, peak=52000, worker=True)
        check(path, [52000, 49000, -1], 5, peak=52000, worker=True)
        check(path, [51000], 7, peak=51000, worker=True, mismatch=True)
        print('Forge, default 90 C and lower cutoffs, sensor loss, timeout and math error passed')

        check(path, [42000], 8, peak=42000, worker=False, live=True,
              video='nonexistent')
        check(path, [42000], 2, peak=42000, worker=True, live=True, events=[key('\x1b')])
        fixture(path, [0])
        show = subprocess.run([path, '--smoke', '--mute'], cwd=tmp, env=ENV,
                              capture_output=True, timeout=6)
        assert show.returncode == 0 and REASONS[1].encode() in show.stderr, show
        assert MARKER not in show.stderr and HEADER not in show.stdout, show
        result = check(path, [45000, 46500, 53000, 51000], 1, peak=53000,
                       worker=True, options=('--kernel', 'mixed'))
        assert b'kernel mixed' in result.stderr and b'Mean ' in result.stderr
        lines = result.stdout.splitlines()
        assert len(lines) >= 3 and int(lines[-1].split(b",")[0]) >= 2000, result.stdout
        ms, temp, peak, workers, rate = map(int, lines[1].split(b','))
        assert 1000 <= ms < 2000 and (temp, peak, workers) == (51000, 53000, 1)
        assert rate > 0
        print('Display failure, SDL Escape, passive show, timer, peak and CSV passed')
        switches(path)

        fixture(path, [48000], wrap=True, events=[key('x')]*36 + [key('\x1b')])
        for options in ([], ['--mute']):
            result = subprocess.run([path,'--stress','--threads','1',*options],
                                    cwd=tmp,env=ENV,capture_output=True,timeout=5)
            assert result.returncode == 0, result
            lines = result.stdout.splitlines()
            frames = [list(map(int,r.split()[1:])) for r in lines if r.startswith(b'UI ')]
            queue = [int(r.split()[1]) for r in lines if r.startswith(b'QUEUE ')]
            assert any(r[4] > 59000 for r in frames) and frames[-1][4] < 3000, frames
            assert frames[-1][5] >= 300 and all(r[0] == 1 for r in frames)
            if options:
                assert max(queue) == 0
            else:
                assert queue[0] <= 300*192 and queue[-1] > 55*192000, queue
        print('Audio refill and picture wrap passed with a separate Burn clock')

        # One short run through the real renderer, BURN display and synth.
        # All workers still do nothing except sleep, including on 24-way SMT.
        fixture(path, [49000], show=True)
        args = [path, '--stress', '--seconds', '1']
        env = dict(ENV, OMP_THREAD_LIMIT='2', OMP_WAIT_POLICY='PASSIVE')
        result = subprocess.run(args, cwd=tmp, env=env, capture_output=True, timeout=6)
        assert result.returncode == 0 and MARKER in result.stderr, result
        workers = min(24, len(os.sched_getaffinity(0)))
        fields = list(map(int, result.stdout.splitlines()[-1].split(b',')))
        assert fields[0] >= 1000 and fields[1:4] == [49000,49000,workers], fields
        print(f'BURN panel, audio and timer passed with {workers} sleeping workers')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run verification without -O')
    verify()
