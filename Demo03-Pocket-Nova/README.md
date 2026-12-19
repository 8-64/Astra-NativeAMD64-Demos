# POCKET NOVA

**4,076 bytes · 64 seconds · 120 BPM · 1280 × 720 · 48 kHz stereo**

A star gets tangled in its own magnetic field. The camera slips between glowing wires, the sky folds into three mirrors, and the last bass note turns the star inside out.

[![Six views of the neon filaments and their central star](preview/scenes.png)](preview/nova.mp4)

[Watch the 60 fps recording](preview/nova.mp4) · [Native Linux executable](nova) · [Exact hex copy](nova.hex)

## Play

From this directory, run `./nova` in a window or `./nova f` in desktop fullscreen. **Space** flips the prism effect and **Esc** exits. Let the show run for one minute and four seconds to see the finale. Contains bright pulses and fast motion.

The prism normally switches on at 16 and 48 seconds for the two lead passages. Pressing Space inverts that schedule. Try it during the quieter passage at 32 seconds.

The only demo file needed for playback is `nova`. It targets Linux x86-64 with AVX-512F and OS support for the extended vector registers. It uses glibc 2.34 or newer, SDL2, the Brotli decoder and the GNU OpenMP runtime. The shared libraries on the test machine are `libc.so.6`, `libSDL2-2.0.so.0`, `libbrotlidec.so.1` and `libgomp.so.1`. Linux must allow the decoded code pages to switch from writable to executable. If the audio device fails to open, the animation continues silently.

## Inside the 4 KiB limit

| Part | Bytes on disk |
| --- | ---: |
| ELF headers, dynamic linking and startup | 1,045 |
| Compressed player, renderer, synth and score | 3,031 |
| **Complete executable** | **4,076** |
| Room left in 4,096 bytes | 20 |

The limit counts every byte of the file, including the startup instructions that call the system Brotli decoder. As with the other demos, installed system libraries are external. There are no external textures, music files or shaders. The recording and stills are outputs.

- [build.py](build.py) writes an ELF64 image and the startup instructions. The player expands directly into memory. The code pages become read-only and executable before the show starts.
- [image.py](image.py) places literal bytes, addresses and branch distances. [lanes.py](lanes.py) fills in the EVEX register fields, sharing repeated float constants across the renderer.
- [nova.py](nova.py) traces 16 rays per vector. Each ray samples a twisted torus 75 times, accumulating light from filaments folded around the tube. Fourteen spherical inversions turn the drifting background into a star field. A team of 16 CPU threads shares four-row jobs.
- [score.py](score.py) builds a note sequence from chords, riffs and drum patterns. The executable creates a sine table, synthesizes the FM bells, pads, bass, lead and percussion, and crosses two delay taps between channels. It generates 3,072,000 stereo frames before playback.
- [player.py](player.py) queues the audio, drives animation from elapsed time, handles the keyboard and provides the raw capture modes. The camera and central flare use the same 120 BPM grid as the score.

## Rebuild and verify

The builder uses Python 3 and the system Brotli encoder (`libbrotlienc.so.1`) through `ctypes`. It invokes no assembler, compiler or external linker. The build stops if the executable exceeds 4,096 bytes. Different Brotli encoder versions may produce different bytes.

```bash
python3 build.py
python3 verify.py
xxd -r -p nova.hex | cmp - nova
```

[verify.py](verify.py) checks the byte limit, rebuild, hex, frame output, prism switch, stereo score and headless SDL playback. The hex copy alone can reproduce the executable with `xxd -r -p nova.hex > nova-copy && chmod +x nova-copy`.

## Capture

| Command | Output |
| --- | --- |
| `./nova 12` | One 1280 × 720 BGR0 frame at second 12. Use two digits from `00` to `63`. |
| `./nova 12k` | The same instant with the prism switch flipped. |
| `./nova a` | 64 seconds of interleaved signed 16-bit little-endian stereo at 48 kHz. |
| `./nova v` | 3,840 BGR0 frames at 60 fps. Pipe this directly to an encoder. |
| `./nova t` | One live player frame for the SDL smoke test. |

For a still, pipe the frame into FFmpeg.

```bash
./nova 12k | ffmpeg -f rawvideo -pix_fmt bgr0 -s 1280x720 -i - -frames:v 1 prism.png
```

Run [capture.sh](capture.sh) to recreate the H.264/AAC recording with FFmpeg and ffprobe.
