#!/usr/bin/env python3
"""Prepare a period music file for the web (see research/topics/music.md).

  python3 -I tools/music.py <source> <audio/name.m4a> [<end s>]

Decodes the source (FLAC, WAV and MP3 with macOS afconvert; Ogg Vorbis/Opus with Blender's
`aud`), mixes to mono at 44.1 kHz, removes DC, trims silence at the ends to 0.6 s, normalises to a
gated loudness of -20 dB RMS (less gain when that would need more than 6 dB of limiting on the highest peak), limits
peaks at -1 dBFS (5 ms look-ahead, 150 ms release), fades 0.4 s at both ends, and encodes mono
AAC-LC 48 kbps with afconvert. <end s> drops what follows it in the source, such as a spoken announcement.
Without afconvert (not a Mac) ffmpeg decodes any source and encodes at 64 kbps, as its encoder is weaker. Then record the file in audio/LOCK.json (tests/music.test.mjs).
Needs numpy and either ffmpeg or macOS afconvert with, for Ogg sources, Blender on PATH.
"""
import os, shutil, subprocess, sys, tempfile, wave
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

SR, TARGET_DB, CEIL_DB, MAX_CUT_DB, KEEP_S, FADE_S, BITRATE = 44100, -20.0, -1.0, 6.0, 0.6, 0.4, 48000

DECODE_OGG = """
import aud, sys, wave, numpy as np
src, dst = sys.argv[sys.argv.index("--") + 1:]
x = aud.Sound(src).resample(44100, True).data().astype(np.float64).mean(1)  # high-quality resample, mono
w = wave.open(dst, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
"""

def decode(src, dst):
    if not shutil.which("afconvert"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", dst], check=True)
    elif src.lower().endswith((".ogg", ".oga", ".opus", ".webm")):
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(DECODE_OGG)
        subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", f.name,
                        "--", src, dst], check=True, capture_output=True)
        os.unlink(f.name)
    else:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", src, dst], check=True)

def load(p):
    w = wave.open(p)
    assert w.getnchannels() == 1 and w.getframerate() == SR and w.getsampwidth() == 2
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768

def save(p, x):
    w = wave.open(p, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()

def blocks_db(x, blk):
    m = len(x) // blk
    r = np.sqrt((x[: m * blk].reshape(m, blk) ** 2).mean(1) + 1e-12)
    return r, 20 * np.log10(r)

def process(x):
    x = x - x.mean()
    blk = SR // 10
    _, db = blocks_db(x, blk)
    act = np.where(db > max(-50, db.max() - 45))[0]
    a = max(0, act[0] * blk - int(KEEP_S * SR)); b = min(len(x), (act[-1] + 1) * blk + int(KEEP_S * SR))
    x = x[a:b]
    r, db = blocks_db(x, blk)
    loud = 20 * np.log10(np.sqrt((r[db > db.max() - 40] ** 2).mean()))
    peak = 20 * np.log10(np.abs(x).max())
    gain = min(TARGET_DB - loud, CEIL_DB + MAX_CUT_DB - peak)
    x = x * 10 ** (gain / 20)
    need = np.minimum(1.0, 10 ** (CEIL_DB / 20) / np.maximum(np.abs(x), 1e-9))
    w = int(0.005 * SR)
    g = sliding_window_view(np.concatenate([need, np.ones(w)]), w + 1).min(1)[: len(x)]
    rel = np.exp(-1 / (0.15 * SR)); env = np.empty_like(g); cur = 1.0
    for i in range(len(g)):  # instant attack (look-ahead), one-pole release
        cur = g[i] if g[i] < cur else g[i] + (cur - g[i]) * rel
        env[i] = cur
    x = x * env
    f = int(FADE_S * SR); ramp = np.linspace(0, 1, f); x[:f] *= ramp; x[-f:] *= ramp[::-1]
    print(f"{len(x) / SR:.1f} s, gain {gain:+.1f} dB, loudness {loud + gain:.1f} dB, "
          f"max limiting {-20 * np.log10(env.min()):.1f} dB")
    return x

def encode(src, dst):
    if shutil.which("afconvert"):
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(BITRATE), "-s", "2", "-q", "127",
                        "-c", "1", src, dst], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-c:a", "aac", "-b:a", str(BITRATE * 4 // 3), "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", "-movflags", "+faststart", dst], check=True)

def main(src, out, end=None):
    with tempfile.TemporaryDirectory() as tmp:
        raw, proc = os.path.join(tmp, "raw.wav"), os.path.join(tmp, "proc.wav")
        decode(src, raw)
        x = load(raw)
        save(proc, process(x[: int(float(end) * SR)] if end else x))
        encode(proc, out)
    print(out, os.path.getsize(out), "bytes")

if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
