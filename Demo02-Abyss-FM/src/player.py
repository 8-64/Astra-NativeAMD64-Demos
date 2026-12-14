"""ABYSS FM • the window, transport and audio callback.

These are x86-64 instruction bytes. Only addresses and branch distances need
fixups. SDL2 supplies device access, scaling and presentation. The score and
pixel buffer both come straight from the demo's own machine code.
"""


def player(p):
    h, here, addr, rel, lib = p.hex, p.label, p.ptr, p.rel, p.lib
    p.bss('pl_stamp', 8)                # atomic pair: first sample, tick (ms)
    p.bss('pl_cursor', 4, 4)            # next block's starting sample
    p.bss('pl_once', 4, 4)
    p.bss('pl_frames', 4, 4)
    p.bss('pl_event', 64)

    p.align(16)
    here('play')
    # Six preserved registers + eight scratch bytes. r13d = flags, r12d =
    # visible sample, ebp = audio device, r14/r15/rbx = window/renderer/texture.
    h('53 55 41 54 41 55 41 56 41 57 48 83 ec 08')
    h('41 89 fd 41 83 e5 0f 45 31 e4 31 ed 45 31 f6 45 31 ff 31 db')
    h('89 f8 83 e0 02 89 05'); rel('pl_once')
    h('44 89 25'); rel('pl_cursor')
    h('44 89 25'); rel('pl_frames')
    h('bf 21 00 00 00'); lib('SDL_Init')   # video and timer
    h('85 c0 0f 88'); rel('pl_error')
    h('bf'); addr('pl_filter')
    h('be'); addr('pl_linear')
    lib('SDL_SetHint')
    # Centered 1280 x 720, high DPI and resizable. Optionally a borderless
    # desktop fullscreen window, so there's no monitor mode switch.
    h('bf'); addr('pl_caption')
    h('be 00 00 ff 2f 89 f2 b9 00 05 00 00 41 b8 d0 02 00 00')
    h('45 89 e9 41 83 e1 01 45 69 c9 01 10 00 00 41 81 c9 24 20 00 00')
    lib('SDL_CreateWindow')
    h('49 89 c6 48 85 c0 0f 84'); rel('pl_error')
    h('4c 89 f7 be ff ff ff ff ba 06 00 00 00'); lib('SDL_CreateRenderer')
    h('48 85 c0 0f 85'); rel('pl_renderer')
    h('4c 89 f7 be ff ff ff ff 31 d2'); lib('SDL_CreateRenderer')
    h('48 85 c0 0f 84'); rel('pl_error')
    here('pl_renderer')
    h('49 89 c7 48 89 c7 be 00 05 00 00 ba d0 02 00 00')
    lib('SDL_RenderSetLogicalSize')
    h('85 c0 0f 88'); rel('pl_error')
    h('4c 89 ff be 04 20 36 16 ba 01 00 00 00 b9 00 05 00 00 41 b8 d0 02 00 00')
    lib('SDL_CreateTexture')
    h('48 89 c3 48 85 c0 0f 84'); rel('pl_error')
    h('44 89 ef 83 e7 01 83 f7 01'); lib('SDL_ShowCursor')

    # Open audio separately. A muted run, a missing device or a failed
    # negotiation falls through to the same millisecond clock.
    h('41 f6 c5 04 0f 85'); rel('pl_start')
    h('bf 10 00 00 00'); lib('SDL_InitSubSystem')
    h('85 c0 0f 88'); rel('pl_silent')
    h('31 ff 31 f6 ba'); addr('pl_audio_spec')
    h('31 c9 45 31 c0'); lib('SDL_OpenAudioDevice')
    h('89 c5 85 c0 0f 85'); rel('pl_start')
    here('pl_silent')
    lib('SDL_GetError')
    h('48 89 c7'); lib('puts')
    h('bf'); addr('pl_warning')
    lib('puts')
    here('pl_start')
    h('e8'); rel('pl_reset_clock')
    h('e9'); rel('pl_resume')

    # Drain pending SDL events. SDL_KeyboardEvent.repeat is at byte 13,
    # SDL_Keysym.sym at byte 20. Ignore key repeats for toggles and jumps.
    here('pl_poll')
    h('bf'); addr('pl_event')
    lib('SDL_PollEvent')
    h('85 c0 0f 84'); rel('pl_advance')
    h('8b 05'); rel('pl_event')
    h('3d 00 01 00 00 0f 84'); rel('pl_done')
    h('3d 00 03 00 00 0f 85'); rel('pl_poll')
    h('0f b6 05'); rel('pl_event', 13)
    h('85 c0 0f 85'); rel('pl_poll')
    h('8b 05'); rel('pl_event', 20)
    h('83 f8 1b 0f 84'); rel('pl_done')      # Esc
    h('83 f8 71 0f 84'); rel('pl_done')      # Q
    h('83 f8 66 0f 84'); rel('pl_full')      # F
    h('3d 44 00 00 40 0f 84'); rel('pl_full')  # F11
    h('83 f8 64 0f 84'); rel('pl_ducks')
    h('83 f8 6b 0f 84'); rel('pl_kaleido')
    h('83 f8 20 0f 84'); rel('pl_toggle')
    h('83 f8 72 0f 84'); rel('pl_restart')
    h('3d 50 00 00 40 0f 84'); rel('pl_prev')
    h('3d 4f 00 00 40 0f 85'); rel('pl_poll')

    # Round down to a scene boundary, then step modulo eight.
    h('41 81 c4 00 ca 08 00 e9'); rel('pl_step')
    here('pl_prev')
    h('41 81 ec 00 ca 08 00 0f 89'); rel('pl_step')
    h('41 81 c4 00 50 46 00')
    here('pl_step')
    h('44 89 e0 31 d2 b9 00 ca 08 00 f7 f1 41 29 d4')
    h('41 81 fc 00 50 46 00 0f 82'); rel('pl_seek')
    here('pl_restart')
    h('45 31 e4')
    here('pl_seek')
    h('85 ed 0f 84'); rel('pl_set')
    h('89 ef be 01 00 00 00'); lib('SDL_PauseAudioDevice')
    here('pl_set')
    h('e8'); rel('pl_reset_clock')
    h('41 f6 c5 10 0f 85'); rel('pl_draw')   # refresh even on a paused seek
    h('e9'); rel('pl_resume')

    for label,bit in [('pl_ducks',1),('pl_kaleido',2)]:
        here(label)
        h('80 35');rel('effects',-1)
        p.raw(bytes([bit]))
        h('e9');rel('pl_draw')

    here('pl_full')
    h('4c 89 f7 44 89 ee 83 e6 01 83 f6 01 69 f6 01 10 00 00')
    lib('SDL_SetWindowFullscreen')
    h('85 c0 0f 88'); rel('pl_poll')
    h('41 83 f5 01 44 89 ef 83 e7 01 83 f7 01'); lib('SDL_ShowCursor')
    h('e9'); rel('pl_poll')

    here('pl_toggle')
    h('41 83 f5 10 41 f6 c5 10 0f 84'); rel('pl_start')
    h('85 ed 0f 84'); rel('pl_poll')
    h('89 ef be 01 00 00 00'); lib('SDL_PauseAudioDevice')
    h('44 8b 25'); rel('pl_cursor')
    h('41 81 fc 00 50 46 00 0f 83'); rel('pl_done')
    h('e9'); rel('pl_poll')

    here('pl_resume')
    h('85 ed 0f 84'); rel('pl_draw')
    h('89 ef 31 f6'); lib('SDL_PauseAudioDevice')
    h('e9'); rel('pl_draw')

    # Interpolate within the callback block, limiting extrapolation to
    # 256 samples. On x86 an aligned 64-bit load observes one whole stamp.
    here('pl_advance')
    h('41 f6 c5 10 0f 85'); rel('pl_paused')
    h('48 8b 05'); rel('pl_stamp')
    h('41 89 c4 48 c1 e8 20 89 04 24')
    lib('SDL_GetTicks')
    h('2b 04 24 6b c0 30 85 ed 0f 84'); rel('pl_add')
    h('ba 00 01 00 00 39 d0 0f 47 c2')
    here('pl_add')
    h('41 01 c4 41 81 fc 00 50 46 00 0f 82'); rel('pl_draw')
    h('41 f6 c5 02 0f 85'); rel('pl_done')
    h('41 81 ec 00 50 46 00 85 ed 0f 85'); rel('pl_draw')
    h('e8'); rel('pl_reset_clock')

    here('pl_draw')
    h('44 89 e7 e8'); rel('draw')
    h('48 89 df 31 f6 ba'); addr('pixels')
    h('b9 00 14 00 00'); lib('SDL_UpdateTexture')
    h('85 c0 0f 88'); rel('pl_error')
    h('e9'); rel('pl_present')
    here('pl_paused')
    h('bf 10 00 00 00'); lib('SDL_Delay')   # keep handling resizes, save CPU
    here('pl_present')
    h('4c 89 ff'); lib('SDL_RenderClear')
    h('4c 89 ff 48 89 de 31 d2 31 c9'); lib('SDL_RenderCopy')
    h('85 c0 0f 88'); rel('pl_error')
    h('4c 89 ff'); lib('SDL_RenderPresent')
    h('41 f6 c5 08 0f 84'); rel('pl_poll')
    h('ff 05'); rel('pl_frames')
    h('8b 05'); rel('pl_frames')
    h('83 f8 14 0f 82'); rel('pl_poll')

    here('pl_done')
    h('45 31 e4 e9'); rel('pl_cleanup')
    here('pl_error')
    lib('SDL_GetError')
    h('48 89 c7'); lib('puts')
    h('41 bc 01 00 00 00')
    here('pl_cleanup')
    h('85 ed 0f 84'); rel('pl_close_texture')
    h('89 ef'); lib('SDL_CloseAudioDevice')
    here('pl_close_texture')
    h('48 85 db 0f 84'); rel('pl_close_renderer')
    h('48 89 df'); lib('SDL_DestroyTexture')
    here('pl_close_renderer')
    h('4d 85 ff 0f 84'); rel('pl_close_window')
    h('4c 89 ff'); lib('SDL_DestroyRenderer')
    here('pl_close_window')
    h('4d 85 f6 0f 84'); rel('pl_quit')
    h('4c 89 f7'); lib('SDL_DestroyWindow')
    here('pl_quit')
    lib('SDL_Quit')
    h('44 89 e0 48 83 c4 08 41 5f 41 5e 41 5d 41 5c 5d 5b c3')

    # Only called with the callback stopped, or in video-only mode.
    here('pl_reset_clock')
    h('44 89 25'); rel('pl_cursor')
    h('50'); lib('SDL_GetTicks')
    h('48 c1 e0 20 4c 09 e0 48 89 05'); rel('pl_stamp')
    h('58 c3')

    # SDL_AudioCallback(userdata, stream, byte_count). A stereo frame is
    # exactly one qword. Split at the end of the score for gapless looping,
    # or pad the final partial block with zeroes in single-play mode.
    p.align(16)
    here('pl_callback')
    h('56 52 50'); lib('SDL_GetTicks')
    h('48 c1 e0 20 8b 15'); rel('pl_cursor')
    h('48 09 d0 48 89 05'); rel('pl_stamp')
    h('58 59 5f c1 e9 03')
    here('pl_copy')
    h('41 89 c9 b9 00 50 46 00 29 d1 0f 84'); rel('pl_zero')
    h('44 39 c9 41 0f 47 c9 41 29 c9')
    h('48 8d 34 d5'); addr('music')
    h('01 ca f3 48 a5 44 89 c9 81 fa 00 50 46 00 0f 82'); rel('pl_copied')
    h('8b 05'); rel('pl_once')
    h('85 c0 0f 85'); rel('pl_zero')
    h('31 d2 85 c9 0f 85'); rel('pl_copy')
    here('pl_copied')
    h('89 15'); rel('pl_cursor')
    h('c3')
    here('pl_zero')
    h('44 89 c9 31 c0 f3 48 ab e9'); rel('pl_copied')

    p.align(8)
    here('pl_audio_spec')
    h('80 bb 00 00 20 81 02 00 00 01 00 00 00 00 00 00')
    addr('pl_callback')
    p.raw(bytes(12))
    here('pl_caption')
    p.raw(b'ABYSS FM   /   AMD64\0')
    here('pl_filter')
    p.raw(b'SDL_RENDER_SCALE_QUALITY\0')
    here('pl_linear')
    p.raw(b'1\0')
    here('pl_warning')
    p.raw(b'ABYSS FM: no audio device. Continuing silently.\0')
