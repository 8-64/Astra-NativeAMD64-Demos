"""Timed CPU load, independent thermal polling and checked work counters."""

MAX_WORKERS = 24
REASONS = ('idle', 'timer complete', 'stopped by user', 'temperature cutoff',
           'k10temp unavailable or lost', 'thermal watchdog timeout',
           'worker startup failed', 'FMA result mismatch', 'display error',
           'switched to Demo')


def load(p):
    h, u, at, ptr, rel, j, s = p.hex,p.u32,p.label,p.ptr,p.rel,p.jump,p.short
    call, lib = p.call, p.lib
    for name in ('epoch','stopped','heartbeat','monitor_id','last_ops','last_ms','report_ms'):
        p.bss(name,8)
    for name in ('temp','peak','gflops','reason','created','monitored'):
        p.bss(name,4)
    p.bss('worker_ids',8*MAX_WORKERS)
    p.bss('counters',64*MAX_WORKERS)

    at('now')
    # CLOCK_MONOTONIC, in milliseconds. Use a private timespec on each stack.
    # Use glibc's fast clock path when the kernel supplies a vDSO.
    h('48 83 ec 18 48 89 e6 bf');u(1);lib('clock_gettime');h('85 c0')
    s('74','clock_ok')
    h('bf');u(1);h('b8');u(231);h('0f 05')
    at('clock_ok')
    h('48 8b 44 24 08 31 d2 b9');u(1000000);h('48 f7 f1')
    h('48 69 14 24');u(1000);h('48 01 d0 48 83 c4 18 c3')

    at('stop')
    # First reason wins. Workers check this cache line between batches.
    h('31 c0 f0 0f b1 3d');rel('reason');s('75','already_stopped')
    h('53');call('now');h('5b 48 89 05');rel('stopped')
    at('already_stopped');h('c3')

    at('sample_temp')
    h('53');call('temperature');h('5b 89 05');rel('temp')
    h('85 c0');s('74','no_reading')
    h('3b 05');rel('peak');s('76','cutoff')
    h('89 05');rel('peak')
    at('cutoff')
    h('69 15');rel('limit',-4);u(1000)
    h('39 d0');s('72','valid_temp')
    h('bf');u(3);j('e9','stop')
    at('no_reading')
    h('83 3d');rel('stress',-1);h('00');s('74','valid_temp')
    h('bf');u(4);j('e9','stop')
    at('valid_temp')
    h('c3')

    # This thread is independent of window, presentation and stdout.
    p.align(16);at('watchdog')
    h('53')
    at('poll_guard')
    h('bf');u(100000);lib('usleep')
    h('83 3d');rel('reason',-1);h('00');s('75','guard_done')
    call('now');h('48 89 c3');call('sample_temp')
    h('48 89 1d');rel('heartbeat')
    h('83 3d');rel('stress',-1);h('00');s('74','poll_guard')
    h('48 2b 1d');rel('epoch');h('8b 05');rel('deadline')
    h('48 39 c3');s('72','poll_guard')
    h('bf');u(1);call('stop')
    at('guard_done')
    h('31 c0 5b c3')

    # EDI points to a per-thread, cache-line-aligned 64-bit operation count.
    p.align(64);at('burner')
    h('53 41 54 41 55 48 89 fb 8b 05');rel('profile')
    h('44 8b 24 85');ptr('profiles')
    h('44 8b 2c 85');ptr('work_units')
    at('batch')
    h('83 3d');rel('reason',-1);h('00');s('75','thread_done')
    call('now')
    h('48 89 c2 48 2b 05');rel('epoch');h('8b 0d');rel('deadline')
    h('bf');u(1);h('48 39 c8');s('73','thread_stop')
    # Fail closed even if a sensor read or other thread stalls. A newer
    # heartbeat can race the clock read, hence a signed comparison.
    h('48 2b 15');rel('heartbeat')
    h('bf');u(5);h('48 81 fa');u(500);s('7f','thread_stop')
    h('41 ff d4 85 c0');s('74','math_error')
    h('4c 01 2b');s('eb','batch')
    at('math_error')
    h('bf');u(7)
    at('thread_stop');call('stop')
    at('thread_done')
    h('31 c0 41 5d 41 5c 5b c3')

    at('launch')
    h('53');call('sample_temp')
    h('83 3d');rel('reason',-1);h('00');j('0f 85','started')
    call('now');h('48 89 05');rel('epoch');h('48 89 05');rel('heartbeat')
    # In DEMO mode without an available sensor no extra threads are needed.
    h('83 3d');rel('temp',-1);h('00');s('74','started')
    h('bf');ptr('monitor_id');h('31 f6 ba');ptr('watchdog');h('31 c9')
    lib('pthread_create');h('85 c0');s('75','start_fail')
    h('ff 05');rel('monitored')
    h('83 3d');rel('stress',-1);h('00');s('74','started')
    h('31 db')
    at('spawn')
    h('3b 1d');rel('threads');s('73','started')
    h('83 3d');rel('reason',-1);h('00');s('75','started')
    h('8d 3c dd');ptr('worker_ids')
    h('31 f6 ba');ptr('burner')
    h('89 d9 c1 e1 06 81 c1');ptr('counters')
    lib('pthread_create');h('85 c0');s('75','start_fail')
    h('ff c3 89 1d');rel('created');s('eb','spawn')
    at('start_fail')
    h('bf');u(6);call('stop')
    at('started')
    h('5b c3')

    at('join_all')
    h('53 31 db')
    at('join_worker')
    h('3b 1d');rel('created');s('73','join_guard')
    h('48 8b 3c dd');ptr('worker_ids');h('31 f6');lib('pthread_join')
    h('ff c3');s('eb','join_worker')
    at('join_guard')
    h('83 3d');rel('monitored',-1);h('00');s('74','joined')
    h('48 8b 3d');rel('monitor_id');h('31 f6');lib('pthread_join')
    at('joined')
    h('5b c3')

    at('count_ops')
    h('31 c0 31 c9')
    at('add_count')
    h('48 03 81');ptr('counters')
    h('83 c1 40 81 f9');u(64*MAX_WORKERS);s('72','add_count')
    h('c3')

    # EDI elapsed ms. Update at 4 Hz, report at 1 Hz. Count only complete
    # multiply-add batches, excluding the renderer and all integer work.
    at('statistics')
    h('53 89 fb 89 f9 2b 0d');rel('last_ms')
    j('0f 86','stats_return')
    h('81 f9');u(250);s('73','update_rate')
    # Include the last partial interval even on a one-second test.
    h('83 3d');rel('reason',-1);h('00');j('0f 84','stats_return')
    at('update_rate')
    h('89 1d');rel('last_ms');h('4c 69 c1');u(1000000)
    call('count_ops');h('48 89 c2 48 2b 05');rel('last_ops')
    h('48 89 15');rel('last_ops');h('31 d2 49 f7 f0 89 05');rel('gflops')
    h('89 d8 2b 05');rel('report_ms');h('3d');u(1000);s('73','print_csv')
    h('83 3d');rel('reason',-1);h('00');s('74','stats_return')
    at('print_csv')
    h('89 1d');rel('report_ms')
    h('bf');ptr('csv');h('89 de 8b 15');rel('temp');h('8b 0d');rel('peak')
    h('44 8b 05');rel('threads');h('44 8b 0d');rel('gflops')
    h('31 c0');lib('printf');h('31 ff');lib('fflush')
    at('stats_return');h('5b c3')
    at('csv');p.raw(b'%u,%u,%u,%u,%u\n\0')
    at('reasons')
    for i in range(len(REASONS)):
        ptr('why'+str(i))
    for i,msg in enumerate(REASONS):
        at('why'+str(i));p.raw(msg.encode()+b'\0')
