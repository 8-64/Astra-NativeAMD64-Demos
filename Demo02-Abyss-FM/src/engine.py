"""ABYSS FM process entry, command line, frame clock and work distribution.
Raw little-endian x86-64 bytes. Four-byte holes refer to the end of the field
for branches and RIP-relative data, or to a low virtual address for a pointer.
"""
from struct import pack

N = 4608000
FRAME = 1280*720*4
HELP = """ABYSS FM   /   7900X3D      160 BPM   64 bars   96 seconds
  ./abyss [--fullscreen] [--once] [--mute] [--fast]
  F fullscreen  SPACE pause  arrows change scene  R restart  ESC exit
  --ducks           Toggle the rubber ducks with D
  --kaleido         Toggle the kaleidoscope with K
  --fast            One sample per pixel instead of four (any render mode)
  --bench           Measure 384 frames across all eight scenes without SDL
  --frame SECONDS   Write one 1280x720 BGRA frame to stdout (0 <= t < 96)
  --video           Write the loop at 60 fps (raw BGRA) to stdout
  --audio           Write the loop as stereo 48 kHz f32le to stdout
  --smoke           Run 20 frames of the player, then exit"""


def engine(p, uniforms):
    h, rel, ptr, u = p.hex, p.rel, p.ptr, p.u32
    p.bss('pixels',FRAME,4096)
    p.bss('music',N*8+1024*8,4096)   # silent padding for the last RMS window
    for name in ('wave','job','done','workers','sample'):
        p.bss(name,4)
    p.bss('threads',23*8)
    p.bss('timer',32)
    p.bss('endnum',8)
    p.bss('aa',4)
    p.bss('effects',4)

    # argc -> r12d, argv -> r13, mode flags -> ebx
    p.label('main')
    h('53 41 54 41 55 41 56 41 57 41 89 fc 49 89 f5')
    # CPUID.1: OSXSAVE, AVX, FMA. Check XMM, YMM, opmask and all ZMM state.
    h('b8 01 00 00 00 0f a2 81 e1 00 10 00 18 81 f9 00 10 00 18 0f 85');rel('unsupported')
    h('31 c9 0f 01 d0 25 e6 00 00 00 3d e6 00 00 00 0f 85');rel('unsupported')
    # CPUID.7.0: AVX2, AVX-512F/DQ/BW/VL, VBMI, VNNI.
    h('b8 07 00 00 00 31 c9 0f a2 81 e3 20 00 03 c0 81 fb 20 00 03 c0 0f 85');rel('unsupported')
    h('81 e1 02 08 00 00 81 f9 02 08 00 00 0f 85');rel('unsupported')
    # CPUID.7.1: AVX-512 BF16 dot products for the audio meter.
    h('b8 07 00 00 00 b9 01 00 00 00 0f a2 a8 20 0f 84');rel('unsupported')
    h('31 db 45 31 f6')
    p.label('arg')
    h('41 ff c6 45 39 e6 0f 8d');rel('start')
    h('4f 8b 7c f5 00')
    options = [('fullscreen',1),('once',2),('mute',4),('smoke',8),
               ('audio',16),('video',32),('bench',64),('frame',128),('fast',256),('ducks',512),('kaleido',1024),('help',0)]
    for name,flag in options:
        h('4c 89 ff be');ptr('arg_'+name);p.lib('strcmp')
        h('85 c0 0f 85');rel('next_'+name)
        if name == 'frame':
            # Convert seconds, reject non-numeric input, NaNs, out of range.
            h('41 ff c6 45 39 e6 0f 8d');rel('usage')
            h('4f 8b 7c f5 00 4c 89 ff be');ptr('endnum');p.lib('strtod')
            h('48 8b 05');rel('endnum')
            h('4c 39 f8 0f 84');rel('usage')
            h('80 38 00 0f 85');rel('usage')
            h('66 0f ef c9 66 0f 2e c1 0f 82');rel('usage')
            h('f2 0f 59 05');rel('rate')
            h('f2 0f 2c c0 3d');u(N);h('0f 83');rel('usage')
            h('89 05');rel('sample')
        if name == 'help':
            h('bf');ptr('help');p.lib('puts');h('31 c0 e9');rel('return')
        else:
            h('81 cb');u(flag);h('e9');rel('arg')
        p.label('next_'+name)
    p.label('usage')
    h('be');ptr('help');h('ba');u(len(HELP)+1);h('e9');rel('error')
    p.label('unsupported')
    msg = b'ABYSS FM needs AVX2, FMA, OS ZMM state and AVX-512 F/DQ/BW/VL/VBMI/VNNI/BF16.\n'
    h('be');ptr('cpu_error');h('ba');u(len(msg))
    p.label('error')
    h('bf 02 00 00 00 b8 01 00 00 00 0f 05 b8 02 00 00 00')
    p.label('return')
    h('41 5f 41 5e 41 5d 41 5c 5b c3')
    p.label('start')
    # The renderer reads the score even in muted and offline modes.
    h('bf');ptr('music');h('e8');rel('synth')
    h('f7 c3 10 00 00 00 0f 84');rel('visual')
    h('be');ptr('music');h('ba');u(N*8);h('e8');rel('output')
    h('e9');rel('return')
    p.label('visual')
    h('89 d8 c1 e8 09 89 05');rel('effects')
    h('89 d8 c1 e8 06 83 e0 04 83 f0 04 89 05');rel('aa')
    # Spawn up to 23 workers. Main participates as the 24th.
    h('45 31 e4')
    p.label('spawn')
    h('4a 8d 3c e5');ptr('threads')
    h('31 f6 ba');ptr('worker');h('31 c9');p.lib('pthread_create')
    h('85 c0 0f 85');rel('spawned')
    h('41 ff c4 41 83 fc 17 0f 82');rel('spawn')
    p.label('spawned')
    h('44 89 25');rel('workers')
    for mask,name in [(128,'single'),(64,'bench'),(32,'video')]:
        h('f7 c3');u(mask);h('0f 85');rel(name)
    h('89 df e8');rel('play');h('e9');rel('shutdown')
    p.label('single')
    h('8b 3d');rel('sample');h('e8');rel('frame_out');h('e9');rel('shutdown')
    p.label('video')
    h('45 31 f6')
    p.label('video_frame')
    h('44 89 f7 e8');rel('frame_out')
    h('85 c0 0f 85');rel('shutdown')
    h('41 81 c6');u(800);h('41 81 fe');u(N);h('0f 82');rel('video_frame')
    h('31 c0 e9');rel('shutdown')

    p.label('bench')
    h('45 31 f6')
    for i in (0,16):
        h('bf 01 00 00 00 be');ptr('timer',i);p.lib('clock_gettime')
        if not i:
            p.label('bench_loop')
            h('44 89 f7 e8');rel('draw')
            h('41 81 c6');u(12000);h('41 81 fe');u(N);h('0f 82');rel('bench_loop')
    h('48 8b 05');rel('timer',16);h('48 2b 05');rel('timer')
    h('48 69 c0');u(1000000000);h('48 03 05');rel('timer',24);h('48 2b 05');rel('timer',8)
    h('f2 48 0f 2a c8 f2 0f 10 05');rel('frames_ns')
    h('f2 0f 5e c1 41 8d 74 24 01 bf');ptr('result')
    h('b8 01 00 00 00');p.lib('printf')
    h('31 c0')
    p.label('shutdown')
    h('89 c3 b8 ff ff ff ff 87 05');rel('wave')
    h('e8');rel('wake')
    p.label('join')
    h('45 85 e4 0f 84');rel('joined')
    h('41 ff cc 4a 8b 3c e5');ptr('threads');h('31 f6');p.lib('pthread_join')
    h('e9');rel('join')
    p.label('joined')
    h('89 d8 e9');rel('return')
    p.label('frame_out')
    h('50 e8');rel('draw');h('58 be');ptr('pixels');h('ba');u(FRAME)
    # Write all bytes, retry even if a pipe accepts only a partial buffer.
    p.label('output')
    h('bf 01 00 00 00 b8 01 00 00 00 0f 05 48 83 f8 fc 0f 84');rel('output')
    h('48 85 c0 7f 06 b8 01 00 00 00 c3 48 01 c6 29 c2 0f 85');rel('output')
    h('31 c0 c3')

    # Frame barrier. Workers sleep on a generation word. The last finisher
    # wakes the main thread if it's already waiting for the frame.
    p.label('wake')
    h('bf');ptr('wave');h('ba ff ff ff 7f')
    p.label('signal')
    h('be 81 00 00 00 b8 ca 00 00 00 0f 05 c3')
    p.label('park')
    h('be 80 00 00 00 45 31 d2 b8 ca 00 00 00 0f 05 c3')
    p.align(16)
    p.label('worker')
    h('53 31 db')
    p.label('watch')
    h('8b 15');rel('wave');h('85 d2 0f 88');rel('stop')
    h('39 da 0f 85');rel('work')
    h('bf');ptr('wave');h('e8');rel('park')
    h('e9');rel('watch')
    p.label('stop')
    h('31 c0 5b c3')
    p.label('work')
    h('89 d3 e8');rel('jobs')
    h('b8 01 00 00 00 f0 0f c1 05');rel('done')
    h('ff c0 3b 05');rel('workers');h('0f 85');rel('watch')
    h('bf');ptr('done');h('ba 01 00 00 00 e8');rel('signal')
    h('e9');rel('watch')
    p.align(16)
    p.label('draw')
    h('53 89 fb 89 3d');rel('sample')
    uniforms(p)
    h('31 c0 89 05');rel('job');h('89 05');rel('done')
    h('f0 ff 05');rel('wave');h('e8');rel('wake')
    h('e8');rel('jobs')
    p.label('await')
    h('8b 15');rel('done')
    h('3b 15');rel('workers');h('0f 84');rel('compose')
    h('bf');ptr('done');h('e8');rel('park')
    h('e9');rel('await')
    p.label('compose')
    h('bf');ptr('pixels');h('89 de 5b e9');rel('titles')
    p.align(16)
    p.label('jobs')
    h('53')
    p.label('fetch')
    h('bb 04 00 00 00 f0 0f c1 1d');rel('job')
    h('81 fb');u(720);h('0f 83');rel('end_jobs')
    h('89 df e8');rel('tile')
    h('e9');rel('fetch')
    p.label('end_jobs')
    h('c5 f8 77 5b c3')
    p.label('help');p.raw(HELP.encode()+b'\n\0')
    p.label('cpu_error');p.raw(msg)
    p.label('rate');p.raw(pack('<d',48000))
    p.label('frames_ns');p.raw(pack('<d',384e9))
    p.label('result');p.raw(b'ABYSS FM   %d rendering threads   1280x720   384 frames   %.1f fps\n\0')
    for name,_ in options:
        p.label('arg_'+name);p.raw(b'--'+name.encode()+b'\0')
