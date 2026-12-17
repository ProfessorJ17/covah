#!/usr/bin/env python3
"""
spectrogram.py — hex <-> audio spectrogram codec (stdlib only).

Encode:  python spectrogram.py encode share_b.hex share_b.wav
Decode:  python spectrogram.py decode share_b.wav

Default scheme ("art"): the hex string is DRAWN as pixel text in the
spectrogram — open share_b.wav in Audacity/Sonic Visualiser (FFT 4096+,
view 14-20 kHz) and the characters appear literally. Each hex char is a
5x7 glyph; '1' pixels are tone bursts.

  glyph grid   ->  5 time columns x 7 frequency rows per character
  frequency    ->  14500 + row*380 Hz   (rows land 14.5-16.8 kHz)
  char slot    ->  0.42 s  (5 cols of 84 ms, 75 ms tone per pixel)
  bed          ->  faint filtered static for the dead-channel vibe

Legacy scheme ("nibbles"): each hex nibble -> one tone burst at
14000 + n*375 Hz. Use `encode --nibbles` for that format; `decode`
auto-detects both.
"""

import math
import os
import random
import struct
import sys
import wave

SR = 44100

# ---------------- legacy nibble codec ----------------

BASE_HZ = 14000.0
STEP_HZ = 375.0
TONE_S = 0.14
GAP_S = 0.06
AMP = 0.55


def nibble_freq(n):
    return BASE_HZ + n * STEP_HZ


def encode_nibbles(hex_str, wav_path):
    if len(hex_str) > 64 or (os.path.exists(hex_str) and not all(c in "0123456789abcdefABCDEF " for c in hex_str.strip())):
        hex_str = open(hex_str).read()
    clean = "".join(c for c in hex_str.lower() if c in "0123456789abcdef")
    frames = []
    for ch in clean:
        f = nibble_freq(int(ch, 16))
        n_tone = int(SR * TONE_S)
        n_gap = int(SR * GAP_S)
        for i in range(n_tone):
            t = i / SR
            frames.append(int(AMP * 32767 * math.sin(2 * math.pi * f * t)))
        frames.extend([0] * n_gap)
    _write_wav(wav_path, frames)
    dur = len(frames) / SR
    print(f"wrote {wav_path}: {len(clean)} nibbles, {dur:.1f}s "
          f"(legacy nibble scheme)")


def _decode_nibbles(samples):
    win = int(SR * (TONE_S + GAP_S))
    tone_len = int(SR * TONE_S)
    out = []
    pos = 0
    while pos + win <= len(samples):
        seg = samples[pos:pos + tone_len]
        best_n, best_mag = 0, -1.0
        for n in range(16):
            f = nibble_freq(n)
            re = sum(s * math.cos(2 * math.pi * f * i / SR) for i, s in enumerate(seg))
            im = -sum(s * math.sin(2 * math.pi * f * i / SR) for i, s in enumerate(seg))
            mag = re * re + im * im
            if mag > best_mag:
                best_mag, best_n = mag, n
        rms = math.sqrt(sum(s * s for s in seg) / max(1, len(seg)))
        if rms > 500:
            out.append(format(best_n, "x"))
        pos += win
    return "".join(out)


# ---------------- spectrogram-art codec ----------------
#
# Each hex char is drawn as a 5x7 pixel glyph in the spectrogram.
# '1' pixels -> tone bursts; the whole string reads as literal text
# when the file is viewed as a spectrogram (FFT 4096+).

FONT = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
}

ART_COLS = 5
ART_ROWS = 7
F0_HZ = 14500.0
ROW_STEP_HZ = 380.0
CHAR_S = 0.42
COL_S = CHAR_S / ART_COLS          # 84 ms per glyph column
TONE_S_ART = 0.075                 # tone length inside each column
ART_AMP = 0.50
BED_AMP = 0.012                    # static bed — dead-channel vibe


def _row_freq(r):
    return F0_HZ + r * ROW_STEP_HZ


def _clean_hex(hex_str):
    if len(hex_str) > 64 or (os.path.exists(hex_str)
                             and not all(c in "0123456789abcdefABCDEF "
                                         for c in hex_str.strip())):
        hex_str = open(hex_str).read()
    return "".join(c for c in hex_str.upper() if c in "0123456789ABCDEF")


def _static_bed(n, seed=3301):
    """Faint filtered noise — the dead channel under the transmission."""
    rng = random.Random(seed)
    out = []
    lp = 0.0
    for _ in range(n):
        w = rng.uniform(-1, 1)
        lp = w - lp * 0.90
        out.append(lp * BED_AMP)
    return out


def encode_art(hex_str, wav_path):
    clean = _clean_hex(hex_str)
    bad = [c for c in clean if c not in FONT]
    if bad:
        raise SystemExit(f"art scheme only encodes hex chars, got: {bad}")

    col_n = int(SR * COL_S)
    tone_n = int(SR * TONE_S_ART)
    char_n = int(SR * CHAR_S)

    # precompute one column's worth of sines per row (reused for every pixel)
    sines = []
    for r in range(ART_ROWS):
        f = _row_freq(r)
        sines.append([math.sin(2 * math.pi * f * i / SR) for i in range(tone_n)])
    # 8 ms raised-cosine-ish edge ramp so bursts don't click
    edge = int(0.008 * SR)
    ramp = [0.5 - 0.5 * math.cos(math.pi * i / edge) for i in range(edge)]

    n_chars = len(clean)
    total = n_chars * char_n
    bed = _static_bed(total)
    frames = [0] * total

    pos = 0
    for ch in clean:
        glyph = FONT[ch]
        for c in range(ART_COLS):
            col_start = pos + c * col_n
            for r in range(ART_ROWS):
                if glyph[r][c] != "1":
                    continue
                base = col_start
                sine = sines[r]
                for i in range(tone_n):
                    g = ramp[i] if i < edge else (ramp[tone_n - 1 - i] if i >= tone_n - edge else 1.0)
                    frames[base + i] += sine[i] * g * ART_AMP
            # gap between columns is silence (plus bed)
        pos += char_n

    out = []
    for i in range(total):
        v = frames[i] + bed[i]
        out.append(int(max(-1.0, min(1.0, v)) * 32767))
    _write_wav(wav_path, out)
    print(f"wrote {wav_path}: spectrogram-art, {n_chars} chars, "
          f"{total / SR:.1f}s — open as spectrogram (FFT 4096+, 14-20 kHz)")


def _goertzel_mag(seg, f):
    re = sum(s * math.cos(2 * math.pi * f * i / SR) for i, s in enumerate(seg))
    im = -sum(s * math.sin(2 * math.pi * f * i / SR) for i, s in enumerate(seg))
    return re * re + im * im


def decode_art(samples):
    """Rebuild the 5x7 bitmap per char slot and match against FONT."""
    char_n = int(SR * CHAR_S)
    col_n = char_n // ART_COLS
    tone_n = int(SR * TONE_S_ART)

    # reverse lookup: tuple of 7 row-strings -> char
    rev = {}
    for ch, glyph in FONT.items():
        rev[tuple(glyph)] = ch

    out = []
    pos = 0
    while pos + char_n <= len(samples):
        bits = [["0"] * ART_COLS for _ in range(ART_ROWS)]
        mags = []
        for c in range(ART_COLS):
            cstart = pos + c * col_n
            for r in range(ART_ROWS):
                seg = samples[cstart:cstart + tone_n]
                if len(seg) < tone_n // 2:
                    continue
                mags.append((_goertzel_mag(seg, _row_freq(r)), c, r))
        if not mags:
            break
        # threshold: real pixels ~300k-580k mag, spectral leaks ~15k —
        # 8% of the char's peak cleanly separates them
        mags.sort(reverse=True)
        cutoff = mags[0][0] * 0.08
        for m, c, r in mags:
            if m > cutoff:
                bits[r][c] = "1"
        glyph = tuple("".join(row) for row in bits)
        ch = rev.get(glyph)
        if ch is None:
            # tolerate a single flipped pixel
            best, best_d = None, 99
            for g, gc in rev.items():
                d = sum(1 for a, b in zip(glyph, g) for x, y in zip(a, b) if x != y)
                if d < best_d:
                    best, best_d = gc, d
            if best_d <= 2:
                ch = best
        if ch is None:
            break
        out.append(ch)
        pos += char_n
    return "".join(out)


# ---------------- shared ----------------

def _read_samples(wav_path):
    with wave.open(wav_path, "rb") as w:
        sr = w.getframerate()
        data = w.readframes(w.getnframes())
    if sr != SR:
        raise SystemExit(f"expected {SR} Hz wav, got {sr}")
    return struct.unpack(f"<{len(data)//2}h", data)


def _write_wav(wav_path, frames):
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", max(-32768, min(32767, s))) for s in frames))


def decode(wav_path):
    samples = _read_samples(wav_path)
    art = decode_art(samples)
    if art and all(c in "0123456789ABCDEF" for c in art):
        return art
    return _decode_nibbles(samples)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "decode":
        print(decode(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[1] == "encode":
        if "--nibbles" in sys.argv:
            encode_nibbles(sys.argv[2], sys.argv[-1])
        else:
            encode_art(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
