# Inside the compact editions

Both shows fit in **44,660 bytes** together, including two independent native decoders. Each `_min` file is a Linux x86-64 ELF. It needs the same CPU features and SDL2 as the original and uses glibc 2.34 or newer for `dlsym`. All artwork, instrumentation and note events are inside the executable.

## Rebuild or compare

Run these commands from the repository root with Python 3. The first builds both compact editions. The second runs the headless comparison against the originals.

```bash
python3 mini/pack.py
python3 verify_min.py
```

Pass `iondrift` or `abyss` to the build command to select one show. The builder checks the original byte recipes against the shipped executable and hex copy before writing only the corresponding `_min` and `_min.hex` files. It uses the Python standard library. No assembler, compiler or external linker is involved.

Each compact hex file contains 32 bytes per full line, with no spaces. For example, this checks the ION DRIFT hex dump directly against its executable.

```bash
xxd -r -p Demo01-Ion-Drift/iondrift_min.hex | cmp - Demo01-Ion-Drift/iondrift_min
```

[The comparison script](../verify_min.py) copies each compact executable into an empty directory and compares its output with the original. It checks the entire stereo score, frames from every scene, fast rendering, the ABYSS FM bonus effects, help and invalid arguments. It also exercises both players with dummy SDL devices.

## Where the bytes went

1. **Graphics.** The same floating-point constants appear in thousands of instructions. Their relative addresses change at every use. [The builder](pack.py) separates those addresses from the instruction bytes and replaces them with 16-bit indexes. It sorts the scalar constants by bit pattern and stores consecutive differences.
2. **Music.** The synth reads 16-byte events. Storing the interval from the preceding event exposes repeated rhythms. Four dictionaries reduce the events to four bytes in ION DRIFT and six in ABYSS FM. The decoder restores the sample positions and the original mixing order.
3. **Compression.** [The encoder](codec.py) predicts each bit from nearby bytes, repeated phrases and regularly spaced fields. A range coder uses those predictions to store both common patterns and rare details. The encoded streams occupy 13,653 and 27,145 bytes respectively.
4. **Playback.** [The hand-encoded startup code](native.py) uses the show's video and audio buffers as temporary workspace, verifies the decoded data, restores the graphics operands and note records, and resolves library calls. It releases the scratch pages and switches the completed code from writable to read-only and executable before starting the show. No unpacked file is written to disk.

The size savings apply to storage. Playback still uses the original resolution, sample rate and audio buffers. Startup takes a little longer, and Linux must allow the transition from writable to executable memory. The original `.map` files describe the original ELF layout. Use the original executables for browsing individual instructions by file offset.
