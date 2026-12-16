"""Small adaptive range coder for the two shows. See native.py for the inverse."""

# A set bit selects a byte of history. Bit zero means the preceding byte.
# Short and long phrases predict opcodes. Spaced taps pick up record fields.
MASKS = (0, 1, 3, 7, 15, 31, 63, 255, 1023, 4095, 65535,
         2, 4, 8, 32, 128, 32768, 10, 136, 2080, 0x888, 5, 9, 17, 129,
         6, 12, 24, 48, 96, 192, 384, 0xc000, 0x111, 0x555, 33, 65, 257,
         32769, 0x3333, 0xcccc, 0xf0, 0xffffff, 0xffffffff)
MATCH = MASKS.index(31)
HASH = 0x9e3779b9
MASK32 = (1 << 32) - 1
TABLE = 1 << 26


def probability(score):
    """Integer approximation of 65536 / (1 + 2**(-score/65536))."""
    mag = min(abs(score), 0xfffff)
    odds = (256 + ((mag >> 8) & 255)) << (mag >> 16)
    p = (1 << 24) // (odds + 256)
    return 65536 - p if score > 0 else p


def encode(data):
    buf = bytes(32) + data
    counts = bytearray(TABLE)
    log = [(3*i + 1).bit_length() for i in range(256)]
    votes = [log[i >> 8] - log[i & 255] for i in range(65536)]
    weights = [0] * (len(MASKS) + 2)
    last = [0] * (1 << 18)
    target = run = 0
    # Postpone carry handling by maintaining the lower endpoint as a Python
    # integer. The native reader only needs a sliding 32-bit window.
    base, width, nbytes = 0, MASK32, 4
    for pos in range(32, len(buf)):
        keys = []
        for mask in MASKS:
            h, j = mask, pos
            while mask:
                j -= 1
                if mask & 1:
                    h = (h * 317 + buf[j]) & MASK32
                mask >>= 1
            keys.append((h * 257) & MASK32)

        # Besides the bit counts, vote for continuing the current match.
        slot = (keys[MATCH] * HASH & MASK32) >> 14
        if not target:
            target = last[slot]
        last[slot] = pos
        prefix = 1
        for shift in range(7, -1, -1):
            bit = (buf[pos] >> shift) & 1
            indexes = [(((k + prefix) * HASH & MASK32) >> 6) & ~1 for k in keys]
            features = [votes[counts[i] + 256*counts[i+1]] for i in indexes]
            if target:
                guess = (buf[target] >> shift) & 1
                sign = 2*guess - 1
                features.extend([sign * (run+1).bit_length(), sign * 3])
                if guess != bit:
                    target = run = 0

            p = probability(sum(x*w for x, w in zip(features, weights)))
            split = (width >> 16) * p
            if bit:
                width = split
            else:
                base += split
                width -= split
            while width < 1 << 24:
                base <<= 8
                width <<= 8
                nbytes += 1

            # Online logistic regression. Keep the two outcomes in one word.
            error = ((bit << 16) - p + 256) >> 9
            for j, x in enumerate(features):
                weights[j] += x * error
            for i in indexes:
                if counts[i+bit] < 255:
                    counts[i+bit] += 1
                other = i + 1 - bit
                if counts[other] > 3:
                    counts[other] >>= 1
            prefix = 2*prefix + bit
        if target:
            target += 1
            run += 1
    return base.to_bytes(nbytes, 'big')
