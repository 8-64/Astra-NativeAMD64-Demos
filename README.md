# Astra Native AMD64 Demos

Two audiovisual demos built from hand-encoded x86-64 instructions for Linux. Each executable draws its own 1280 × 720 scenes on the CPU and synthesizes a 48 kHz stereo score. Both were built and tested on an AMD Ryzen 9 7900X3D running openSUSE Tumbleweed.

| [01 · ION DRIFT](Demo01-Ion-Drift/README.md) | [02 · ABYSS FM](Demo02-Abyss-FM/README.md) |
| --- | --- |
| [![Sunset, neon tunnel, chrome knot, ringed planet, fractal and highway](Demo01-Ion-Drift/preview/scenes.png)](Demo01-Ion-Drift/preview/iondrift.mp4) | [![Underwater radio, a singing lanternfish, DJ Ocho, mirrored pearls, jellyfish and a fractal dive](Demo02-Abyss-FM/preview/scenes.png)](Demo02-Abyss-FM/preview/abyss.mp4) |
| **90 seconds · 6 scenes · 128 BPM** | **96 seconds · 8 scenes · 160 BPM** |
| Chase a striped sunset through a neon tunnel, past a chrome trefoil and a ringed planet, then head home on a moonlit highway. | Tune in to DJ Ocho’s underwater jungle set. A lanternfish sings, six pearls reflect each other and a double-precision zoom dives into Seahorse Valley. |
| [60 fps recording](Demo01-Ion-Drift/preview/iondrift.mp4) · [Executable](Demo01-Ion-Drift/iondrift) · [Source](Demo01-Ion-Drift/src/) | [60 fps recording](Demo02-Abyss-FM/preview/abyss.mp4) · [Executable](Demo02-Abyss-FM/abyss) · [Source](Demo02-Abyss-FM/src/) |

## Play live

From the repository root, run either command for one fullscreen performance.

```bash
./Demo01-Ion-Drift/iondrift --fullscreen --once
./Demo02-Abyss-FM/abyss --fullscreen --once
```

Omit `--once` to loop or `--fullscreen` to open a resizable window. **Space** pauses, **← / →** change scenes, **R** restarts, **F** toggles fullscreen and **Esc** exits. Both shows contain bright pulses and fast motion.

**ABYSS FM bonus** — Press **D** to [release the rubber ducks](Demo02-Abyss-FM/preview/invasion.png) and **K** to turn the scene into a kaleidoscope. Try both during the encore at 72 seconds.

### Requirements

- Linux x86-64 with glibc and SDL2 (`libSDL2-2.0.so.0`).
- AVX2, FMA, AVX-512 F/DQ/BW/VL/VBMI/VNNI/BF16 and OS support for the extended vector registers. Both demos check these features at startup. The linked MP4s work on machines without those CPU features.

The renderer divides each frame among up to 24 threads and takes four samples per pixel. Use `--fast` for one sample, `--mute` for silent playback or `--bench` to measure rendering speed without a display.

## Compact editions

The `_min` executables play the same shows with the same controls. Each runs on its own with glibc and SDL2. A small native decoder expands the show in memory once at startup.

| Demo | Original | Compact | Saved | Compact hex |
| --- | ---: | ---: | ---: | --- |
| ION DRIFT | 140,480 bytes | [15,583 bytes](Demo01-Ion-Drift/iondrift_min) | 88.9% | [iondrift_min.hex](Demo01-Ion-Drift/iondrift_min.hex) |
| ABYSS FM | 287,936 bytes | [29,077 bytes](Demo02-Abyss-FM/abyss_min) | 89.9% | [abyss_min.hex](Demo02-Abyss-FM/abyss_min.hex) |

```bash
./Demo01-Ion-Drift/iondrift_min --fullscreen --once
./Demo02-Abyss-FM/abyss_min --fullscreen --once
```

The [compact build guide](mini/README.md) explains the encoding. Run `python3 verify_min.py` to compare the two editions headlessly.

## Explore the machine code

Each demo includes the executable, an exact hex copy, an address map and the Python files that pack the instructions and ELF headers. The packer uses the Python 3 standard library and invokes no assembler, compiler or external linker. Playback needs neither Python nor the preview files.

| Demo | Executable size | Bytes and symbols | A place to start reading |
| --- | ---: | --- | --- |
| ION DRIFT | 140,480 bytes | [Hex](Demo01-Ion-Drift/iondrift.hex) · [Map](Demo01-Ion-Drift/iondrift.map) | [Ray marching the trefoil](Demo01-Ion-Drift/src/scenes.py) |
| ABYSS FM | 287,936 bytes | [Hex](Demo02-Abyss-FM/abyss.hex) · [Map](Demo02-Abyss-FM/abyss.map) | [Measuring 16 frequency bands](Demo02-Abyss-FM/src/raster.py) |

To check both releases without opening a window, run these commands from the repository root.

```bash
python3 Demo01-Ion-Drift/verify.py
python3 Demo02-Abyss-FM/verify.py
```

Each check compares a fresh build with the shipped executable and hex copy, tests video frames and synthesized audio, then runs the player with SDL dummy devices. To experiment, edit a demo’s `src/` files and run `python3 build.py` from that demo’s directory. The individual guides explain how to capture frames, export the music and record the full show.
