# ABYSS FM

**Eight Arms, Two Decks** · 160 BPM · 64 bars · 96 seconds

Pirate radio from the ocean floor. Ping has picked up a strange signal on the hydrophone. Somewhere past the singing anglerfish, DJ Ocho is trying to mix two records with eight arms.

```bash
cd Demo02-Abyss-FM
./abyss --fullscreen
```

[Watch the 60 fps recording](preview/abyss.mp4) or launch the [native Linux executable](abyss). The player only needs the executable and the system libraries. The recording contains the standard show. You get two extra controls in the live version.

![Nine moments from the show](preview/scenes.png)

## Live controls

| Key | Action |
| --- | --- |
| **D** | Release the rubber ducks. Press again to recall the fleet. |
| **K** | Turn the screen into an eight-way kaleidoscope. Try it during Ocho's encore. |
| ← / → | Tune to the previous or next movement |
| Space | Pause or resume |
| R | Restart |
| F or F11 | Switch between the resizable window and desktop fullscreen |
| Esc or Q | Leave the party |

Both effects work together and can be toggled while paused. Run `./abyss --ducks --kaleido` to start with both. For one pass, use `--once`. For quieter fish, use `--mute`. Add `--fast` for one sample per pixel instead of four. The show contains bright pulses, fast zooms and moving patterns.

## Set list

| Time | On the air | Under the hood |
| --- | --- | --- |
| 0 s | Station ID | Hand-drawn jelly lettering, light shafts and Ping's tiny bathysphere |
| 12 s | Lumi on vocals | A singing lanternfish with a glowing lure and a sound-driven jaw |
| 24 s | Eight arms, two decks | An octopus, two speakers, and a live 16-band spectrum |
| 36 s | Pearl jam | Six iridescent spheres, three ray bounces and a pixel sine scroller |
| 48 s | The quiet drift | Pulsing jellyfish bells and independently moving filaments |
| 60 s | Seahorse Valley | A rotating double-precision Mandelbrot dive with an orbit trap |
| 72 s | One more tune | Ocho's mirror shades, new lighting and the final breakbeat |
| 84 s | FIN! | A warm-water return trip and the station sign-off |

## How the bytes work

The show runs as a **287,936-byte x86-64 ELF** built for the Ryzen 9 7900X3D on openSUSE. It reuses the ELF writer, player and parts of the CPU renderer and synthesizer from ION DRIFT. The music, characters, scenes, letterforms and audience effects are new.

[abyss.hex](abyss.hex) contains the whole executable as plain hexadecimal, with 32 bytes per line. [abyss.map](abyss.map) links file offsets, hex lines and runtime addresses. For example, line 17 starts the Linux entry point. Look for `goertzel`, `bounce`, `dive_loop`, `floaties` and `mus_osc` in the map.

To recreate the executable directly from the bytes, use a hex decoder.

```bash
xxd -r -p abyss.hex > abyss-copy
chmod +x abyss-copy
cmp abyss abyss-copy
./abyss-copy --once
```

The editable recipes in [src](src) use literal opcode bytes and numeric vector encoding fields. Python 3 packs the fields, constant data and ELF headers and fills in addresses. It uses only the standard library. The build invokes no assembler, compiler or external linker. Python is unnecessary during playback.

```bash
python3 build.py
python3 verify.py
./abyss --bench
./abyss --fast --bench
```

The benchmark times 384 frames distributed across all eight movements, excluding audio synthesis and display presentation. Live playback requests vertical sync. Verification compares a fresh build with both the executable and plain hex, checks frame and stereo output, and runs SDL using dummy devices.

### Renderer

- [engine.py](src/engine.py) and [player.py](src/player.py) use up to 24 rendering threads, four rows per job. The audio callback supplies the animation clock. If a sound device is unavailable, the show uses a timer.
- [lanes.py](src/lanes.py) and [raster.py](src/raster.py) handle 16 pixels per vector, usually with four rotated samples per pixel. The fractal splits each packet into two sets of eight doubles. VBMI byte permutations feed procedural noise, and VNNI dot products mix lattice hashes.
- [scenes.py](src/scenes.py) contains the running order. [dj.py](src/dj.py), [mirror.py](src/mirror.py), [bloom.py](src/bloom.py) and [seahorse.py](src/seahorse.py) contain the headline acts. [extras.py](src/extras.py) is responsible for the ducks.
- [titles.py](src/titles.py) builds letter distance fields in memory at first use. All scenery and character art are generated inside the executable.

### Sound

[score.py](src/score.py) builds a liquid jungle track from oscillator harmonics, pitch sweeps, filtered noise and a note sequence. It synthesizes 4,608,000 stereo frames at startup. The mixer uses AVX-512 gathers, per-voice pitch bends, sixteenth-note ducking, a six-tap stereo room and a soft limiter. The visualizer analyzes 2,048-frame windows using 16 Goertzel resonators. BF16 dot products drive the level meter while playback stays full 32-bit float.

### Runtime and recording

The executable imports glibc and SDL2 (`libSDL2-2.0.so.0`). SDL handles windowing, presentation, input and sound devices. All procedural drawing runs on the CPU. The startup check requires AVX2, FMA, AVX-512 F/DQ/BW/VL/VBMI/VNNI/BF16 and OS support for the extended vector state. It targets useful user-space instructions for this workload.

Run `./capture.sh` to replace the MP4 using FFmpeg with libx264 and AAC. Raw output is also available for custom recordings. Pipe `--video` straight to an encoder since 5,760 uncompressed frames take about 21.2 GB.

```bash
./abyss --frame 26.4 --ducks | ffmpeg -f rawvideo -pix_fmt bgra -s 1280x720 -i - -frames:v 1 ducks.png
./abyss --audio | ffmpeg -f f32le -ar 48000 -ac 2 -i - -c:a pcm_f32le eight-arms.wav
```
