#!/usr/bin/env python3
"""Synthesise the Frost Escalation blizzard sounds from noise (no samples): a seamless howling wind loop and three gusts.

Usage: python tools/blizzard_sound.py [resources_dir]
Default resources_dir: mods/frost-escalation/src/main/resources. Needs ffmpeg with libvorbis.
Deterministic (fixed seeds): re-running reproduces the same sounds.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 44100


def shaped_noise(n, rng, gain):
    """Noise of n samples whose spectrum follows gain(freqs). Built in the frequency domain, so it loops seamlessly."""
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec = gain(np.maximum(freqs, 1.0)) * np.exp(1j * rng.uniform(0, 2 * np.pi, len(freqs)))
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    return x / np.max(np.abs(x))


def band(lo, hi, tilt=0.0):
    """Soft band-pass between lo and hi Hz with a spectral tilt (negative = darker)."""
    def gain(f):
        lf = np.log2(f)
        return f ** tilt / (1 + np.exp(-(lf - np.log2(lo)) * 6)) / (1 + np.exp((lf - np.log2(hi)) * 6))
    return gain


def peak(f0, width):
    """Narrow resonance around f0 Hz: noise through it sounds like a whistle."""
    return lambda f: np.exp(-0.5 * ((f - f0) / width) ** 2)


def glide(t, centre, partials, rng, spread=0.22, width=0.03):
    """Noise bands at the partials whose loudness follows a gliding centre frequency centre(t), in Hz.
    Narrow bands (small width) whistle, wide ones hiss."""
    out = np.zeros_like(t)
    lc = np.log2(centre)
    for f in partials:
        w = np.exp(-0.5 * ((lc - np.log2(f)) / spread) ** 2)
        out += w * shaped_noise(len(t), rng, peak(f, f * width))
    return out / np.max(np.abs(out))


def cycles(t, period, *terms):
    """Periodic modulation: sum of a*sin(2*pi*k*t/period + phase) for (k, a, phase); integer k keeps loops seamless."""
    return sum(a * np.sin(2 * np.pi * k * t / period + ph) for k, a, ph in terms)


def wind_loop(seconds=24.0):
    rng = np.random.default_rng(2026)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    rumble = shaped_noise(n, rng, band(35, 420, -0.6))
    body = shaped_noise(n, rng, band(160, 1800, -0.9))
    centre = 470 * 2 ** cycles(t, seconds, (2, 0.55, 0.0), (5, 0.25, 1.1), (9, 0.1, 2.3))
    howl = glide(t, centre, [240, 300, 370, 450, 540, 650, 780, 930], rng, width=0.035)
    swell = 0.64 + cycles(t, seconds, (3, 0.2, 0.5), (7, 0.11, 2.0), (13, 0.05, 0.3))
    hiss = 0.55 + cycles(t, seconds, (4, 0.25, 1.7), (11, 0.12, 0.9))
    whistle = np.clip(0.3 + cycles(t, seconds, (3, 0.35, 2.4), (8, 0.15, 0.2)), 0, 1)
    x = swell * (0.6 * rumble + 0.32 * body * hiss) + 0.3 * whistle * howl * swell
    x = np.tanh(1.6 * x)
    return 0.7 * x / np.max(np.abs(x))


def gust(seed, seconds, attack, rise, fall):
    """A whoosh: swells, the hiss climbs from rise[0] to rise[1] Hz, then dies down to fall Hz."""
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    up = np.clip(t / attack, 0, 1)
    env = up * up * (3 - 2 * up) * np.exp(-np.maximum(t - attack, 0) / (seconds - attack) * 3.2)
    env[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    lo = rise[0] * (rise[1] / rise[0]) ** (up * up * (3 - 2 * up))
    centre = lo * (fall / rise[1]) ** np.clip((t - attack) / (seconds - attack), 0, 1)
    hiss = glide(t, centre, [220, 330, 480, 700, 1000, 1400, 2000, 2800], rng, spread=0.45, width=0.3)
    whistle = glide(t, centre * 0.8, [300, 380, 470, 590, 740, 920], rng, spread=0.2, width=0.03)
    rumble = shaped_noise(n, rng, band(40, 300, -0.5))
    x = env * (0.75 * hiss + 0.15 * whistle * env + 0.3 * rumble * env)
    x = np.tanh(1.4 * x)
    return 0.85 * x / np.max(np.abs(x))


def write_ogg(samples, path, ffmpeg):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "sound.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4", "-ac", "1", path], check=True)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join("mods", "frost-escalation", "src", "main", "resources")
    ffmpeg = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
    out = os.path.join(root, "assets", "frostescalation", "sounds", "blizzard")
    write_ogg(wind_loop(), os.path.join(out, "wind_loop.ogg"), ffmpeg)
    write_ogg(gust(11, 3.2, 0.7, (260, 1100), 420), os.path.join(out, "gust_1.ogg"), ffmpeg)
    write_ogg(gust(12, 3.8, 1.0, (220, 900), 360), os.path.join(out, "gust_2.ogg"), ffmpeg)
    write_ogg(gust(13, 2.8, 0.5, (320, 1400), 520), os.path.join(out, "gust_3.ogg"), ffmpeg)
    print("wrote blizzard sounds to", out)


if __name__ == "__main__":
    main()
