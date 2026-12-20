# 04 · CPU HEATER

**60-second loop · 128 BPM · 1280 × 720 · 48 kHz stereo**

A black sun rises over a lava delta. A spinning ring of molten rock drags you through a furnace, an enormous eye opens, and the little demon in charge of the place starts headbanging. Halfway through, the whole fire turns blue.

[![Eclipse, plasma ring, magma tunnel, dragon eye, blue flame and the furnace demon](preview/scenes.png)](preview/heater.mp4)

[Watch the 60 fps recording](preview/heater.mp4) · [Player controls](preview/controls.png) · [Native executable](heater) · [Hex dump](heater.hex) · [Address map](heater.map)

## Play the show

From this directory, run the following command. Omit `--fullscreen` for a window.

```bash
./heater --fullscreen
```

The picture and stereo score loop together until you quit. Switching modes keeps your place in the music. Expect bright pulses and fast motion.

| Control | Action |
| --- | --- |
| Click **DEMO** or **BURN**, or press **B** | Switch between the regular show and a timed cooling test. The selected button lights up. |
| **K** in Demo | Cycle from `forge` to `fma512`, `fma256`, `mixed` and back. The footer shows your choice. |
| **T** | Hold the moving magma tunnel from 0:15 while the full score continues. Press again to rejoin the current scene. |
| **F** / **H** | Toggle fullscreen or hide the instruments and pointer. |
| **Esc** / **Q** | End the run and close the player. |

Use `--mute` for silence, `--no-hud` for a clean picture or `--tunnel` to hold scene three from launch.

In **DEMO** the renderer and synth run without dedicated load workers. If the temperature sensor is unavailable, the gauges read `--`. The MP4 contains the same show with the instruments hidden.

## Test the cooler

**Burn starts with Forge and a 90 °C software cutoff.** AMD lists an [89 °C Tjmax for the Ryzen 9 7900X3D](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-9-7900x3d.html). The app checks Tctl, which can differ from die temperature. The processor may reach its operating limit before the app stops. Use `./heater --stress --limit 85` for the previous cutoff.

**Save your work, check that the cooler is running and stay with the machine.** Leave firmware thermal protections enabled. The software cutoff is sampled and can lag a rapid temperature rise. End the test if readings climb unexpectedly or the machine becomes unstable.

**From the UI** run `./heater`, then click **BURN**. A three-minute countdown covers three full loops. Click **DEMO** at any time to stop the load. At zero the player returns to Demo automatically. Starting another Burn requires a new action. The cutoff and fault stops still exit the program. If a valid sensor is missing at activation, the player stays in Demo and displays a notice.

The panel shows current and peak Tctl, cutoff, worker count and verified GFLOP/s. The peak resets when you start a new Burn. The playback clock at the left of the footer always follows the score.

**From the terminal** start with two workers and a short timer.

```bash
./heater --stress --threads 2 --seconds 10 --limit 75
```

For an all-thread comparison with the tunnel held on screen, run each profile separately at the same cutoff.

```bash
./heater --stress --tunnel --limit 85
./heater --stress --kernel mixed --tunnel --limit 85
```

Launching with `--stress` keeps the original 60-second default for Burn. The window then continues in Demo. An explicit `--seconds` or `--headless` ends the process when the timer expires. The player remembers the launch settings when switching modes.

| Stress option | Default | Effect |
| --- | --- | --- |
| `--seconds 1..600` | 60 on CLI | Wall-clock deadline, independent of the playback loop. |
| `--threads 1..24` | Allowed logical CPUs, capped at 24 | Dedicated workers. The process affinity mask sets the upper bound. |
| `--limit 60..90` | 90 | Stop at or above this Tctl in °C. |
| `--kernel mixed` | | 16 AVX-512 FMA chains, half of the addends loaded from cache, plus integer multiplies, adds, rotates and XORs. |
| `--kernel forge` | Selected | The same arithmetic with three of every four addends loaded from cache and a 64-byte store per four FMAs. Each worker cycles over a private 1 KiB buffer and checks the final stores. |
| `--kernel fma512` | | 16 independent 512-bit FP32 fused multiply-add chains using registers. |
| `--kernel fma256` | | 12 independent 256-bit FP32 chains for comparison. |
| `--headless` | Off | Skip SDL playback and the renderer. Use Ctrl+C to interrupt from the terminal. |

### Comparing workloads

The tunnel requires less rendering work per frame than the opening landscape. To keep graphics work comparable, hold the tunnel with **T** or `--tunnel` in both runs. Burn uses a four-thread rendering team instead of the usual eight to reduce competition with the compute workers. The `forge` profile increases cache traffic, which may change the balance between throughput and heat on your CPU.

To compare workloads, start from similar idle readings with the same fan settings, worker count and duration. Let the machine cool down between runs. Change `mixed` to `forge`, `fma512` or `fma256` and give each log its own filename.

```bash
./heater --stress --headless --kernel mixed --seconds 30 > mixed.csv
```

The CSV columns are `elapsed_ms,tctl_mC,peak_mC,workers,gflop_s`. Temperatures are in thousandths of a degree Celsius. The program reports about once per second and writes its stop reason and average throughput to stderr. Each new Burn resets the elapsed time and operation counters. Compare the temperature curves, peaks and time to cutoff. GFLOP/s measures completed floating-point work. It excludes the visuals and integer operations and cannot tell you power consumption. Which load runs hottest depends on the system.

### What stops the workers

CPU HEATER uses the [Linux k10temp driver’s Tctl reading](https://docs.kernel.org/hwmon/k10temp.html) from `temp1_input`. At a cutoff of 89 °C or higher, it prints a warning to stderr before launching the workers. Changing the software threshold leaves firmware and hardware settings untouched.

- The program checks the sensor twice before starting the workers, including on UI transitions. Stress mode requires a valid reading from the same device throughout the run.
- A separate thread checks roughly every 100 ms. A reading at the cutoff stops either live mode. A missing, replaced or malformed sensor stops a stress run.
- Between batches each worker checks the stop flag, its monotonic deadline and the age of the last sensor poll. A heartbeat older than 500 ms stops the workers even if the display or sensor thread stalls. A driver returning a plausible but frozen value cannot be detected this way.
- Every batch performs 16,384 iterations of `x = fma(x, x, c)` on each lane. The constants vary by lane. The code compares every final FP32 bit against a scalar reference generated at build time with `fmaf`. A mismatch ends the run. Passing this check does not establish overall system stability.

Exit codes are 0 for completion or a player quit, 2 for usage or CPU features, 3 for cutoff, 4 for an unavailable sensor, 5 for a late poll, 6 for thread startup failure, 7 for a result mismatch and 8 for a display error. If you see code 4, check for a readable `k10temp` device under `/sys/class/hwmon`. The regular show and recording work without it.

## Inside the executable

The Linux x86-64 ELF contains the instructions, score, type and tables. All images and audio samples are generated at runtime. Python writes the bytes, relocations and ELF headers directly. The build uses no assembler, compiler or external linker.

- [Fire renderer](src/fire.py) and [vector encodings](src/lanes.py) draw 16 pixels at a time across strips of four scanlines. Advected noise feeds the flames, polar coordinates curl the plasma and signed distances carve the mask. Scene cuts land every four bars.
- [Tempering](src/score.py) is a 32-bar industrial metal track. A hammer attack grows into overdriven power chords, double kicks, stereo echoes and a crackling ember break. The native synth generates the full stereo mix before playback.
- [Compute kernels](src/kernels.py), [worker timing](src/load.py) and [sensor reader](src/sensor.py) implement the cooling test. Each worker has its own cache line for verified operation counts.
- [Main loop](src/main.py), [player](src/player.py) and [instrument panel](src/hud.py) handle the command line, SDL2 and live measurements.

### Build and verify

Playback requires Linux x86-64, a recent glibc with pthread symbols, SDL2 and GNU OpenMP (`libgomp.so.1`). The executable checks OS vector state, POPCNT, AVX2, FMA and AVX-512 F/DQ/BW/VL/VBMI/VNNI. Rebuilding needs Python 3 and the system math library.

```bash
python3 build.py
./heater --self-test
python3 verify.py
```

The self-test runs one short batch per kernel. Verification rebuilds into a temporary directory, compares the binary and hex, checks a corrupted reference, renders every act, checks both stereo channels and exercises SDL dummy devices. [Sensor tests](verify_sensor.py) use temporary files. [Guard tests](verify_guard.py) substitute sleeping workers and simulated readings. They exercise keyboard and mouse controls, mode transitions, audio refill and playback rollover with an independent Burn clock. These tests do not measure cooler performance.

### Capture

`./capture.sh` uses FFmpeg and ffprobe to regenerate the MP4, control preview and contact sheet. Raw export modes never start stress workers. The video stream is 3,600 frames, so pipe it directly to an encoder.

```bash
./heater --frame 9.3 --no-hud | ffmpeg -f rawvideo -pix_fmt bgr0 -s 1280x720 -i pipe:0 -frames:v 1 -update 1 ring.png
./heater --audio | ffmpeg -f s16le -ar 48000 -ac 2 -i pipe:0 tempering.wav
```
