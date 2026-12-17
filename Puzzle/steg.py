#!/usr/bin/env python3
"""
steg.py — hide/extract a text message in the LSBs of a 16-bit WAV.

Usage:
    python steg.py embed song_raw.wav song.wav "YOUR SECRET HINT"
    python steg.py extract song.wav

Format: 'STEG1' magic (5 bytes) + 4-byte little-endian length + payload,
each byte spread across 8 audio samples (1 bit per sample LSB).
Works on mono/stereo 16-bit PCM WAV. Extraction needs no key.
"""

import struct
import sys
import wave

MAGIC = b"STEG1"


def read_wav(path):
    w = wave.open(path, "rb")
    params = w.getparams()
    assert params.sampwidth == 2, "needs 16-bit PCM wav"
    data = w.readframes(w.getnframes())
    w.close()
    return params, list(struct.unpack(f"<{len(data)//2}h", data))


def write_wav(path, params, samples):
    with wave.open(path, "wb") as w:
        w.setparams(params)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def embed(src, dst, message):
    params, samples = read_wav(src)
    msg_bytes = message.encode("utf-8")
    payload = MAGIC + struct.pack("<I", len(msg_bytes)) + msg_bytes
    bits = []
    for byte in payload:
        for k in range(7, -1, -1):
            bits.append((byte >> k) & 1)
    need = len(bits)
    if need > len(samples):
        sys.exit("song too short to hide that much")
    for i in range(need):
        if bits[i]:
            samples[i] |= 1
        else:
            samples[i] &= ~1
    write_wav(dst, params, samples)
    print(f"embedded {len(message)} chars ({need} bits) into {dst}")


def extract(path):
    params, samples = read_wav(path)
    bits = [s & 1 for s in samples]
    need_bits = 9 * 8 + 4096 * 8  # header + up to 4KB payload
    byts = []
    for i in range(0, min(len(bits) - 7, need_bits), 8):
        b = 0
        for k in range(8):
            b = (b << 1) | bits[i + k]
        byts.append(b)
    if len(byts) < 9 or bytes(byts[:5]) != MAGIC:
        sys.exit("no embedded message found (missing STEG1 marker)")
    ln = struct.unpack("<I", bytes(byts[5:9]))[0]
    msg = bytes(byts[9:9 + ln]).decode("utf-8", errors="replace")
    print(msg)


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "embed":
        embed(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 3 and sys.argv[1] == "extract":
        extract(sys.argv[2])
    else:
        sys.exit(__doc__)
