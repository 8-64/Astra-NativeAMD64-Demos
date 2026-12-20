"""Argument parsing, CPU checks, offline capture and switchable sessions."""
from struct import pack
from .kernels import PROFILES
from .load import MAX_WORKERS

SIZE = 1280*720*4
SOUND = 60*48000*4
DEFAULT_PROFILE = 'forge'
DEFAULT_LIMIT = 90
MAX_LIMIT = 90
HELP = f"""CPU HEATER  /  04                 720p   128 BPM   60-second loop
  ./heater                        Loop in Demo. B starts a 180 s Burn.
  ./heater --stress               Start in Burn (60 s), then loop in Demo
    --headless                    Stress without video or sound
    --seconds 1..600              Set run time and exit at the deadline
    --threads 1..24               Workers (default allowed CPUs, up to 24)
    --kernel NAME                 {DEFAULT_PROFILE} (default), mixed, fma512, fma256
    --limit 60..{MAX_LIMIT}                Stop at this Tctl in C (default {DEFAULT_LIMIT})
  --tunnel                        Hold the third scene over the whole score
  --fullscreen  --mute  --no-hud  Player options. F fullscreen, H HUD, Esc quit
  Click DEMO or BURN, or press B. K cycles kernels in Demo. T holds the tunnel.
  --self-test                     Check one short batch per kernel
  --smoke                         Three frames on SDL
  --frame SECONDS                 One raw BGR0 frame, 0 <= t < 60
  --video                         Full 60 fps BGR0 stream
  --audio                         Stereo 48 kHz signed 16-bit LE
Stress requires a working Ryzen k10temp sensor. Keep the cooling unobstructed.
Ryzen 9 7900X3D Tjmax is 89 C. The default Tctl cutoff is higher.
An automatic stop can lag a rapid temperature rise. Stay with the machine."""


def main(p):
    h,u,at,ptr,rel,j,s = p.hex,p.u32,p.label,p.ptr,p.rel,p.jump,p.short
    call,lib = p.call,p.lib
    def imm(name,value):
        h('c7 05');rel(name,-4);u(value)
    def test(name):
        h('83 3d');rel(name,-1);h('00')
    def string(name,value):
        at(name);p.raw(value.encode()+b'\0')

    p.bss('pixels',SIZE,4096)
    p.bss('lead_pad',524288)
    p.bss('music',SOUND+524288)
    p.bss('affinity',128)
    p.bss('media_epoch',8)
    for name in ('stress','duration','limit','threads','profile','elapsed','deadline',
                 'stress_arg','mode','headless','mute','hidden','full','smoke',
                 'still','audio_device','smoke_count','fixed','notice','locked','play_ms','from_ui','header_sent'):
        p.bss(name,4,4)
    at('main')
    h('53 41 54 41 55 41 56 41 57 41 89 fc 49 89 f5')
    imm('duration',60);imm('limit',DEFAULT_LIMIT);imm('profile',PROFILES.index(DEFAULT_PROFILE))
    h('45 31 f6')
    at('args')
    h('41 ff c6 45 39 e6');j('0f 8d','parsed')
    h('4f 8b 7c f5 00')
    flags = {'stress':'stress','fullscreen':'full','no-hud':'hidden','mute':'mute',
             'headless':'headless','smoke':'smoke','tunnel':'locked'}
    bounds = {'threads':('threads',1,MAX_WORKERS),'seconds':('duration',1,600),
              'limit':('limit',60,MAX_LIMIT)}
    modes = {'audio':1, 'video':2, 'frame':3, 'self-test':4}
    options = ['help', *flags, *modes, *bounds, 'kernel']
    for name in options:
        h('4c 89 ff be');ptr('arg_'+name);lib('strcmp')
        h('85 c0');j('0f 85','next_'+name)
        if name == 'help':
            j('e9','help')
        elif name in flags:
            imm(flags[name],1)
        if name in modes:
            test('mode');j('0f 85','usage')
            imm('mode',modes[name])
        if name in bounds or name in ('kernel','frame'):
            h('41 ff c6 45 39 e6');j('0f 8d','usage')
            h('4f 8b 7c f5 00')
            if name != 'frame':
                imm('stress_arg',1)
        if name == 'kernel':
            for i,profile in enumerate(PROFILES):
                h('4c 89 ff be');ptr('name_'+profile);lib('strcmp')
                h('85 c0');s('75','not_'+profile)
                imm('profile',i);j('e9','args')
                at('not_'+profile)
            j('e9','usage')
        if name in bounds:
            if name=='seconds': imm('fixed',1)
            field,lo,hi = bounds[name]
            h('4c 89 ff');call('natural')
            h('3d');u(lo);j('0f 82','usage')
            h('3d');u(hi);j('0f 87','usage')
            h('89 05');rel(field)
        if name == 'frame':
            p.bss('endptr',8)
            h('4c 89 ff be');ptr('endptr');lib('strtod')
            h('48 8b 05');rel('endptr');h('4c 39 f8');j('0f 84','usage')
            h('80 38 00');j('0f 85','usage')
            h('66 0f ef c9 66 0f 2e c1');j('0f 82','usage')
            h('f2 0f 59 05');rel('rate')
            h('f2 0f 2c c0 3d');u(2880000);j('0f 83','usage')
            h('89 05');rel('still')
        j('e9','args')
        at('next_'+name)
    at('usage')
    h('bf');u(2);h('be');ptr('help_text');h('ba');u(len(HELP))
    h('b8');u(1);h('0f 05 b8');u(2);j('e9','return')
    at('help')
    h('bf');ptr('help_text');lib('puts');j('e9','ok')
    at('natural')
    # Unsigned decimal only. Stop long before an arithmetic wrap.
    h('31 c0')
    at('digit')
    h('0f b6 0f 85 c9');s('74','digits_done')
    h('83 e9 30 83 f9 09');s('77','invalid_number')
    h('6b c0 0a 01 c8 3d');u(600);s('77','invalid_number')
    h('48 ff c7');s('eb','digit')
    at('invalid_number');h('31 c0')
    at('digits_done');h('c3')

    at('parsed')
    test('stress');s('74','passive')
    test('mode');j('0f 85','usage')
    test('smoke');j('0f 85','usage')
    s('eb','cpu')
    at('passive')
    for field in ('stress_arg','headless'):
        test(field);j('0f 85','usage')
    test('smoke');s('74','cpu')
    test('mode');j('0f 85','usage')
    at('cpu')
    # AVX2, FMA, POPCNT, AVX-512F/DQ/BW/VL/VBMI/VNNI and OS ZMM state.
    h('b8');u(1);h('0f a2 81 e1');u(0x18801000);h('81 f9');u(0x18801000)
    j('0f 85','unsupported')
    h('31 c9 0f 01 d0 24 e6 3c e6');j('0f 85','unsupported')
    h('b8');u(7);h('31 c9 0f a2 81 e3');u(0xc0030020)
    h('81 fb');u(0xc0030020);j('0f 85','unsupported')
    h('81 e1');u(0x802);h('81 f9');u(0x802);j('0f 85','unsupported')
    h('8b 05');rel('mode')
    for n,name in enumerate(('live','audio','video','still_frame')):
        h('83 f8');p.raw(bytes([n]));j('0f 84',name)
    for profile in PROFILES:
        call(profile);h('85 c0');j('0f 84','check_fail')
    h('bf');ptr('verified');lib('puts');j('e9','ok')
    at('check_fail')
    h('bf');u(7);call('stop');j('e9','summary')

    at('audio')
    h('bf');ptr('music');call('synth')
    h('be');ptr('music');h('ba');u(SOUND);call('write_all');j('e9','return')
    at('still_frame')
    h('8b 1d');rel('still');j('e9','export')
    at('video');h('31 db')
    at('export')
    h('89 d8 31 d2 b9');u(48);h('f7 f1 89 05');rel('play_ms')
    h('89 df');call('picture')
    h('be');ptr('pixels');h('ba');u(SIZE);call('write_all')
    h('85 c0');j('0f 85','return')
    h('83 3d');rel('mode',-1);h('02');j('0f 85','ok')
    h('81 c3');u(800);h('81 fb');u(2880000);s('72','export')
    j('e9','ok')
    at('write_all')
    h('bf');u(1);h('89 f8 0f 05 48 83 f8 fc');s('74','write_all')
    h('48 85 c0');s('7f','more');h('b8');u(1);h('c3')
    at('more');h('48 01 c6 29 c2');s('75','write_all')
    h('31 c0 c3')

    # A player launched in Demo has a 3-loop Burn available from the UI.
    # Preserve the 60 s CLI stress default and explicit finite test runs.
    at('live')
    test('stress');s('75','configure')
    imm('duration',180)
    at('configure')
    h('69 05');rel('duration',-4);u(1000);h('89 05');rel('deadline')
    test('stress');j('0f 84','prepare')
    # Read the current affinity mask on every transition into Burn.
    at('affinity_check')
    h('31 ff be');u(128);h('ba');ptr('affinity');lib('sched_getaffinity')
    h('85 c0');j('0f 85','affinity_failed')
    h('31 c0 31 c9')
    at('pop')
    h('f3 48 0f b8 14 cd');ptr('affinity')
    h('01 d0 ff c1 83 f9 10');s('72','pop')
    h('85 c0');j('0f 84','affinity_failed')
    h('3b 05');rel('threads');j('0f 82','affinity_failed')
    test('threads');s('75','prepare')
    h('b9');u(MAX_WORKERS);h('39 c8 0f 47 c1 89 05');rel('threads')
    at('prepare')
    call('sample_temp');test('reason');j('0f 85','preflight_error')
    test('headless');s('75','begin')
    test('from_ui');s('75','begin')
    call('open_player');h('85 c0');s('74','ready')
    h('bf');u(8);call('stop');j('e9','close')
    at('ready')
    call('now');h('48 89 05');rel('media_epoch')
    test('audio_device');s('74','begin')
    h('8b 3d');rel('audio_device');h('31 f6');lib('SDL_PauseAudioDevice')
    at('begin')
    test('stress');s('74','start_threads')
    # Keep the warning off the CSV stream and ahead of worker creation.
    h('83 3d');rel('limit',-1);h('59');s('72','write_header')
    h('bf');u(2);h('be');ptr('warn_limit');h('8b 15');rel('limit')
    h('31 c0');lib('dprintf')
    at('write_header')
    test('header_sent');s('75','start_threads')
    h('bf');ptr('columns');lib('puts');h('31 ff');lib('fflush')
    imm('header_sent',1)
    at('start_threads')
    call('launch');test('reason');j('0f 85','finish')
    at('loop')
    test('reason');j('0f 85','finish')
    call('now');h('48 2b 05');rel('epoch')
    h('89 05');rel('elapsed')
    test('stress');s('74','display')
    h('8b 0d');rel('deadline');h('48 39 c8');j('0f 83','complete')
    h('89 c7');call('statistics')
    at('display')
    test('headless');s('74','display_frame')
    h('bf');u(20000);lib('usleep');j('e9','loop')
    at('display_frame')
    call('present')
    h('85 c0');s('75','request_stop')
    test('smoke');j('0f 84','loop')
    h('ff 05');rel('smoke_count')
    h('83 3d');rel('smoke_count',-1);h('03');j('0f 82','loop')
    at('complete')
    h('b8');u(1)
    at('request_stop');h('89 c7');call('stop')
    at('finish');call('join_all')
    # No worker or watchdog can see the next session's stop flag or counters.
    h('48 8b 05');rel('epoch');h('48 85 c0');j('0f 84','preflight_error')
    h('48 8b 3d');rel('stopped');h('48 29 c7 89 3d');rel('elapsed')
    test('created');s('74','ended')
    call('statistics')
    at('ended')
    h('83 3d');rel('reason',-1);h('09');j('0f 84','switch_mode')
    h('83 3d');rel('reason',-1);h('01');j('0f 85','close')
    test('stress');j('0f 84','close')
    test('headless');j('0f 85','close')
    test('fixed');j('0f 85','close')
    j('e9','switch_mode')

    at('affinity_failed')
    test('from_ui');j('0f 84','usage')
    h('bf');u(6);call('stop');j('e9','close')
    at('preflight_error')
    # A missing sensor on an attempted UI start leaves Demo available.
    # A fault in an active Burn always ends the session and exits.
    test('from_ui');j('0f 84','summary')
    h('83 3d');rel('reason',-1);h('04');j('0f 85','close')
    imm('notice',1)
    call('report');j('e9','flip')
    at('switch_mode')
    imm('notice',0)
    test('stress');s('74','flip')
    call('report')
    at('flip')
    # Keep the window, audio queue, playhead and selected kernel intact.
    imm('from_ui',1)
    h('83 35');rel('stress',-1);h('01')
    h('31 c0')
    for field in ('created','monitored','reason','elapsed','temp','gflops'):
        h('89 05');rel(field)
    for field in ('epoch','stopped','heartbeat','last_ops','last_ms','report_ms'):
        h('48 89 05');rel(field)
    h('bf');ptr('counters');h('b9');u(MAX_WORKERS*8);h('f3 48 ab')
    test('stress');j('0f 84','prepare')
    imm('peak',0)
    j('e9','affinity_check')
    at('close')
    test('headless');s('75','summary')
    lib('SDL_Quit')
    at('summary')
    call('report')
    h('83 f8 03');j('0f 82','ok')
    j('e9','return')

    at('report')
    h('53 8b 1d');rel('reason')
    h('bf');u(2);h('be');ptr('status')
    h('8b 14 9d');ptr('reasons')
    h('8b 0d');rel('elapsed');h('44 8b 05');rel('peak')
    h('41 b9');ptr('in_show')
    test('mode');s('74','live_mode')
    h('41 b9');ptr('in_test')
    at('live_mode')
    test('stress');s('74','print_mode')
    h('be');ptr('hot_status')
    h('8b 05');rel('profile');h('44 8b 0c 85');ptr('mode_names')
    at('print_mode')
    h('31 c0');lib('dprintf')
    test('created');s('74','result')
    test('elapsed');s('74','result')
    call('count_ops')
    h('8b 0d');rel('elapsed');h('48 69 c9');u(1000000)
    h('31 d2 48 f7 f1 89 c2 bf');u(2);h('be');ptr('mean')
    h('8b 0d');rel('created');h('31 c0');lib('dprintf')
    at('result');h('89 d8 5b c3')
    at('unsupported')
    h('bf');ptr('needs');lib('puts');h('b8');u(2);s('eb','return')
    at('ok');h('31 c0')
    at('return');h('41 5f 41 5e 41 5d 41 5c 5b c3')
    at('rate');p.raw(pack('<d',48000))
    string('help_text',HELP+'\n')
    string('needs','CPU HEATER needs AVX2, FMA, POPCNT and AVX-512 F/DQ/BW/VL/VBMI/VNNI')
    string('verified','All four FMA batches matched the independent reference.')
    string('warn_limit','Warning: %u C Tctl cutoff. Ryzen 9 7900X3D Tjmax is 89 C. '
           'Tctl can differ from die temperature. Keep hardware protections enabled.\n')
    string('columns','elapsed_ms,tctl_mC,peak_mC,workers,gflop_s')
    string('mean','Mean %u GFLOP/s over %u worker(s)\n')
    string('in_show','demo')
    string('in_test','self-test')
    string('status','CPU HEATER  %s  /  %u ms  /  peak %u mC (0 = unavailable)  /  %s\n')
    string('hot_status','CPU HEATER  %s  /  %u ms  /  peak %u mC (0 = unavailable)  /  kernel %s\n')
    for name in options: string('arg_'+name,'--'+name)
