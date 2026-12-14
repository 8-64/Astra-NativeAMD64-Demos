# ION DRIFT

A 90-second audiovisual loop for the Ryzen 9 7900X3D on openSUSE x86-64.
The 140,480-byte executable draws every frame on the CPU and synthesizes its own stereo score.
The [60 fps recording](preview/iondrift.mp4) is optional. Only `iondrift` is needed to play live on this machine.

```bash
cd Demo01-Ion-Drift
./iondrift --fullscreen
```

Run `./iondrift` for a resizable window. The show contains bright pulses, fast camera motion and rapidly changing patterns.

| Key | Action |
| --- | --- |
| F or F11 | Toggle desktop fullscreen |
| Space | Pause or resume |
| ← or → | Jump to the previous or next scene |
| R | Restart the show |
| Esc or Q | Exit |

Add `--once` to stop after one pass, `--mute` for silent playback, or `--fast` for one sample per pixel. The default uses four samples per pixel on a rotated grid. With no available audio device, playback uses a timer.

![Six frames from ION DRIFT](preview/scenes.png)

## The show

Each movement lasts eight bars at 128 BPM. The audio callback supplies the sample clock, so dropped video frames do not slow down the music. A short-window stereo level meter drives the lighting alongside the beat envelope.

| Start | Scene | How it works |
| --- | --- | --- |
| 0 s | First light | Slit sun, parallax ridges, moving wave normals and hand-drawn chrome type |
| 15 s | Overdrive | A banked polar tunnel with depth-mapped lights and repeating panels |
| 30 s | Trefoil | A ray-marched (2,3) torus knot, surface normals and reflected strip lights |
| 45 s | Transit | A ringed gas giant in a warped noise field, with eclipsed rings and a distant moon |
| 60 s | Reactor | A kaleidoscope of mirrored, recursively folded 3D prisms |
| 75 s | Night drive | An aurora, three skyline layers and a neon grid highway |

The score includes a detuned string pad, alternating stereo arpeggios, a lead, syncopated bass, a pitch-swept kick and filtered noise percussion. At startup the synth builds oscillator tables from harmonics, mixes 48 bars, applies cross-channel feedback delays and sidechain attenuation, then soft-limits 4,320,000 stereo frames. The note events, shape outlines and numeric seeds are part of the executable. No recordings, external fonts, textures, or video files are used at runtime.

## From bytes to a running process

[iondrift.hex](iondrift.hex) is the entire ELF image in plain hex, 32 bytes per line. This rebuild path needs only a hex decoder. It does not evaluate Python or parse any assembly language.

```bash
xxd -r -p iondrift.hex > iondrift-copy
chmod +x iondrift-copy
cmp iondrift iondrift-copy
./iondrift-copy --once
```

The [address map](iondrift.map) gives file offsets, one-based hex line numbers and virtual addresses. The first 512 bytes contain the ELF and program headers and the interpreter path. Line 17 starts the entry point at 0x400200. The first bytes `31 ed 49 89 d1 5e` clear the frame pointer, preserve the loader's finalizer and take the argument count from the stack. The stereo meter uses `62 f2 6e 48 52 c2` to accumulate pairs of BF16 squares into 16 single-precision sums. The signal sent to the speakers stays 32-bit float.

To change the effects or music, edit the byte recipes and rebuild with Python 3. The packer uses only the standard library. It emits opcode bytes, fills register fields and relative displacements, and writes the ELF tables directly. No compiler, assembler or external linker runs. Close any running copy before rebuilding.

```bash
python3 build.py
python3 verify.py
./iondrift --bench
./iondrift --fast --bench
```

- [elf.py](src/elf.py) writes the ELF64 headers, dynamic imports, memory layout and address fixups.
- [engine.py](src/engine.py) checks CPU and OS state, distributes four-row jobs and implements the command line.
- [lanes.py](src/lanes.py) packs numeric EVEX fields and provides the vector math used by [scenes.py](src/scenes.py).
- [raster.py](src/raster.py) runs the meter, camera clock, supersampling and final color pass.
- [titles.py](src/titles.py) draws custom letter outlines with subpixel span blending.
- [score.py](src/score.py) contains the synthesizer bytes, harmonics, patches and musical phrases.
- [player.py](src/player.py) handles the window, transport and audio callback.

## Hardware and measurements

The renderer shares work across up to 24 threads, including the main thread. Each vector processes 16 pixels. It uses fused arithmetic, masked ray advancement, VBMI byte permutations for lattice noise, VNNI byte dot products for hashing, and BF16 for the meter. The synth uses x87, SSE, AVX and AVX-512 gathers. These are selected for the workload. Privileged and unrelated CPU instructions are outside the demo.

The startup check requires AVX2, FMA, AVX-512 F/DQ/BW/VL/VBMI/VNNI/BF16 and OS support for the extended vector state. There is no scalar fallback. The ELF imports glibc and SDL2 (`libSDL2-2.0.so.0`). SDL handles windowing, scaling, presentation, input and sound devices. It can use hardware for presentation. All scene shading happens on the CPU.

`--bench` times 360 frames spread evenly across the six scenes. It excludes synthesis, display refresh and device presentation. Live playback requests vertical sync. The verification script checks byte reproducibility, frame output, stereo data, loop boundaries and playback with SDL dummy drivers.

## Capture

`./capture.sh` uses Bash and FFmpeg with libx264 and AAC to replace the recording in `preview/`. It streams 5,400 frames directly to the encoder. The native output modes also work independently.

```bash
./iondrift --frame 31.7 | ffmpeg -f rawvideo -pix_fmt bgra -s 1280x720 -i - -frames:v 1 trefoil.png
./iondrift --audio | ffmpeg -f f32le -ar 48000 -ac 2 -i - -c:a pcm_f32le score.wav
```

`--video` writes raw 1280×720 BGRA at 60 fps. Pipe it to an encoder since the full uncompressed stream is about 19.9 GB.
