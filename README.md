# Astra Native AMD64 Demos

Four audiovisual demos built from hand-encoded x86-64 instructions for Linux. Each executable draws its own 1280 × 720 scenes on the CPU and synthesizes a 48 kHz stereo score. The target machine is an AMD Ryzen 9 7900X3D running openSUSE Tumbleweed.

## [04 · CPU HEATER](Demo04-CPU-Heater/README.md)

**60-second loop · 128 BPM · optional CPU stress test** — Fly through a ring of molten rock, meet a fire-breathing eye and watch the furnace turn blue to an industrial metal score.

[![Eclipse over lava, rotating plasma, fire tunnel, dragon eye, blue flame and a horned mask](Demo04-CPU-Heater/preview/scenes.png)](Demo04-CPU-Heater/preview/heater.mp4)

[60 fps recording](Demo04-CPU-Heater/preview/heater.mp4) · [Executable](Demo04-CPU-Heater/heater) · [Cooling test guide](Demo04-CPU-Heater/README.md#test-the-cooler) · [Workloads](Demo04-CPU-Heater/src/kernels.py) · [Synth](Demo04-CPU-Heater/src/score.py)

Run `./Demo04-CPU-Heater/heater --fullscreen` for the looping show. **T** holds the magma tunnel and **Esc** exits. Read the cooling test guide before using **BURN**. It defaults to Forge with a 90 °C Tctl cutoff, above the [Ryzen 9 7900X3D’s 89 °C Tjmax](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-9-7900x3d.html). Click **DEMO** or **BURN** or press **B** to switch modes. **K** selects one of four workloads in Demo. A UI Burn lasts up to three minutes, then returns to Demo. Stress mode requires a readable Linux k10temp sensor. The show uses AVX-512, glibc, SDL2 and GNU OpenMP and contains bright pulses and fast motion.

## [03 · POCKET NOVA](Demo03-Pocket-Nova/README.md)

**4,076 bytes · 64 seconds · 120 BPM** — Dive through a knot of neon filaments as a star goes supernova. The complete Linux executable fits in 4 KiB with 20 bytes left over.

[![Six views of the filaments, star field and prism effect](Demo03-Pocket-Nova/preview/scenes.png)](Demo03-Pocket-Nova/preview/nova.mp4)

[60 fps recording](Demo03-Pocket-Nova/preview/nova.mp4) · [Executable](Demo03-Pocket-Nova/nova) · [Hex](Demo03-Pocket-Nova/nova.hex) · [Renderer](Demo03-Pocket-Nova/nova.py) · [Synth](Demo03-Pocket-Nova/score.py)

Run `./Demo03-Pocket-Nova/nova f` for fullscreen or omit `f` for a window. **Space** flips the prism effect and **Esc** exits. The show contains bright pulses and fast motion. Playback uses AVX-512F, glibc, SDL2, Brotli and GNU OpenMP. See the [4 KiB build notes](Demo03-Pocket-Nova/README.md#inside-the-4-kib-limit) for the byte budget and requirements.

## The first two shows

| [01 · ION DRIFT](Demo01-Ion-Drift/README.md) | [02 · ABYSS FM](Demo02-Abyss-FM/README.md) |
| --- | --- |
| [![Sunset, neon tunnel, chrome knot, ringed planet, fractal and highway](Demo01-Ion-Drift/preview/scenes.png)](Demo01-Ion-Drift/preview/iondrift.mp4) | [![Underwater radio, a singing lanternfish, DJ Ocho, mirrored pearls, jellyfish and a fractal dive](Demo02-Abyss-FM/preview/scenes.png)](Demo02-Abyss-FM/preview/abyss.mp4) |
| **90 seconds · 6 scenes · 128 BPM** | **96 seconds · 8 scenes · 160 BPM** |
| Chase a striped sunset through a neon tunnel, past a chrome trefoil and a ringed planet, then head home on a moonlit highway. | Tune in to DJ Ocho’s underwater jungle set. A lanternfish sings, six pearls reflect each other and a double-precision zoom dives into Seahorse Valley. |
| [60 fps recording](Demo01-Ion-Drift/preview/iondrift.mp4) · [Executable](Demo01-Ion-Drift/iondrift) · [Source](Demo01-Ion-Drift/src/) | [60 fps recording](Demo02-Abyss-FM/preview/abyss.mp4) · [Executable](Demo02-Abyss-FM/abyss) · [Source](Demo02-Abyss-FM/src/) |

## Play ION DRIFT and ABYSS FM live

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

## Compact editions of the first two shows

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

All four demos include an executable, an exact hex copy and the Python files that pack the instructions and ELF headers. Demos 01, 02 and 04 also include address maps. The builds invoke no assembler, compiler or external linker. Playback needs neither Python nor the preview files.

| Demo | Executable size | Bytes and symbols | A place to start reading |
| --- | ---: | --- | --- |
| ION DRIFT | 140,480 bytes | [Hex](Demo01-Ion-Drift/iondrift.hex) · [Map](Demo01-Ion-Drift/iondrift.map) | [Ray marching the trefoil](Demo01-Ion-Drift/src/scenes.py) |
| ABYSS FM | 287,936 bytes | [Hex](Demo02-Abyss-FM/abyss.hex) · [Map](Demo02-Abyss-FM/abyss.map) | [Measuring 16 frequency bands](Demo02-Abyss-FM/src/raster.py) |
| POCKET NOVA | 4,076 bytes | [Hex](Demo03-Pocket-Nova/nova.hex) · [ELF builder](Demo03-Pocket-Nova/build.py) | [Tracing the filaments](Demo03-Pocket-Nova/nova.py) |
| CPU HEATER | 206,048 bytes | [Hex](Demo04-CPU-Heater/heater.hex) · [Map](Demo04-CPU-Heater/heater.map) | [Shaping the flames](Demo04-CPU-Heater/src/fire.py) |

To check all four releases without opening a window, run these commands from the repository root.

```bash
python3 Demo01-Ion-Drift/verify.py
python3 Demo02-Abyss-FM/verify.py
python3 Demo03-Pocket-Nova/verify.py
python3 Demo04-CPU-Heater/verify.py
```

Each check compares a fresh build with the shipped executable and hex copy, tests video frames and synthesized audio, then runs the player with SDL dummy devices. To experiment, edit the Python byte recipes and run `python3 build.py` from that demo’s directory. POCKET NOVA also needs the system Brotli encoder for rebuilding. The individual guides explain how to capture frames, export the music and record the full show.
