#!/usr/bin/env python3
"""Synthesise the sounds of the Underfrost portal (no samples): a cold hum, the swell when you step in, the arrival
and the lighting of a cryo frame. Ice is the theme: deep drones, airy hiss as through a glass pipe, and struck-ice
pings built from the inharmonic modes of a free bar (1, 2.76, 5.40, 8.93), which is what makes them ring like ice
and not like a bell.

Usage: python tools/underfrost_sound.py [resources_dir]
Default resources_dir: mods/frost-escalation/src/main/resources. Needs ffmpeg with libvorbis (see blizzard_sound.py).
Deterministic (fixed seeds). Also merges the sound events into assets/frostescalation/sounds.json.
"""
import json
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blizzard_sound import SR, band, shaped_noise, write_ogg  # noqa: E402

BAR = [(1.0, 1.0), (2.756, 0.5), (5.404, 0.28), (8.933, 0.14)]


def ping(t, t0, f, decay, amp=1.0):
    """One struck piece of ice at time t0: bar modes of f, the higher ones dying faster."""
    x = np.zeros_like(t)
    dt = t - t0
    on = dt >= 0
    for ratio, a in BAR:
        fr = f * ratio
        if fr > SR / 2.2:
            continue
        x[on] += a * np.sin(2 * np.pi * fr * dt[on]) * np.exp(-dt[on] / (decay / ratio ** 0.7))
    attack = np.clip(dt / 0.002, 0, 1)
    return amp * x * attack


def envelope(t, attack, release, total):
    up = np.clip(t / attack, 0, 1)
    down = np.clip((total - t) / release, 0, 1)
    return (up * up * (3 - 2 * up)) * (down * down * (3 - 2 * down))


def glide_band(t, rng, lo, hi, centre):
    """Hiss whose brightness follows centre(t): a crossfade of noise bands, like a resonant tube changing length."""
    edges = np.geomspace(lo, hi, 9)
    out = np.zeros_like(t)
    lc = np.log2(centre)
    for a, b in zip(edges[:-1], edges[1:]):
        mid = np.sqrt(a * b)
        w = np.exp(-0.5 * ((lc - np.log2(mid)) / 0.45) ** 2)
        out += w * shaped_noise(len(t), rng, band(a, b, -0.3))
    return out / np.max(np.abs(out))


def drone(t, freqs, beat=0.25):
    return sum(np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * (f + beat) * t + 1.3) for f in freqs) / (1.6 * len(freqs))


def normalise(x, level):
    x = np.tanh(1.3 * x)
    return level * x / np.max(np.abs(x))


def ambient(seconds=6.0):
    """The hum of a lit frame, heard from a few blocks away: low and slow, with a ping of ice now and then."""
    rng = np.random.default_rng(301)
    t = np.arange(int(SR * seconds)) / SR
    hum = drone(t, [55.0, 82.4, 110.0]) * (0.75 + 0.25 * np.sin(2 * np.pi * t / seconds * 2))
    air = shaped_noise(len(t), rng, band(250, 1100, -0.8)) * (0.5 + 0.5 * np.sin(2 * np.pi * t / seconds * 3 + 0.7))
    pings = sum(ping(t, t0, f, 0.7, 0.18) for t0, f in [(0.6, 1760), (1.7, 2637), (2.9, 2093), (3.8, 3136), (4.9, 2349)])
    x = envelope(t, 1.2, 1.5, seconds) * (0.8 * hum + 0.35 * air) + pings * envelope(t, 0.3, 0.6, seconds)
    return normalise(x, 0.6)


def trigger(seconds=4.6):
    """Stepping in: the hum climbs an octave, the hiss brightens, the ice rings faster and faster."""
    rng = np.random.default_rng(302)
    t = np.arange(int(SR * seconds)) / SR
    u = t / seconds
    f = 55.0 * 2 ** (u * u * (3 - 2 * u))
    phase = 2 * np.pi * np.cumsum(f) / SR
    hum = (np.sin(phase) + 0.5 * np.sin(1.5 * phase + 0.4) + 0.35 * np.sin(2 * phase + 1.1)) / 1.85
    hiss = glide_band(t, rng, 180, 6000, 300 * (2500 / 300) ** (u ** 1.4))
    x = (0.3 + 0.7 * u) * (0.8 * hum + 0.55 * hiss * (0.2 + 0.8 * u))
    t0 = 0.4
    notes = [1568, 1760, 2093, 2349, 2637, 3136, 3520]
    i = 0
    while t0 < seconds - 0.4:
        x += ping(t, t0, notes[i % len(notes)] * (1 + 0.5 * (t0 / seconds)), 0.45, 0.12 + 0.2 * t0 / seconds)
        t0 += 0.55 * (1 - 0.8 * t0 / seconds)
        i += 1
    x *= envelope(t, 0.6, 0.35, seconds)
    return normalise(x, 0.8)


def travel(seconds=3.8):
    """Arrival: a deep thump, a spray of shattering ice, and a cold chord that rings out."""
    rng = np.random.default_rng(303)
    t = np.arange(int(SR * seconds)) / SR
    thump = np.sin(2 * np.pi * (38 + 30 * np.exp(-t / 0.08)) * t) * np.exp(-t / 0.35)
    burst = shaped_noise(len(t), rng, band(400, 9000, -0.2)) * np.exp(-t / 0.12)
    shatter = sum(ping(t, rng.uniform(0.0, 0.35), rng.uniform(2500, 7000), rng.uniform(0.06, 0.2), rng.uniform(0.1, 0.3))
                  for _ in range(26))
    chord = sum(ping(t, 0.05, f, 1.6, a) for f, a in [(392.0, 0.5), (587.3, 0.4), (784.0, 0.32), (1174.7, 0.2)])
    tail = shaped_noise(len(t), rng, band(200, 1500, -0.9)) * np.exp(-t / 1.2) * 0.25
    x = 0.9 * thump + 0.5 * burst + 0.6 * shatter + 0.7 * chord + tail
    x *= envelope(t, 0.003, 0.4, seconds)
    return normalise(x, 0.85)


def ignite(seconds=2.4):
    """Lighting a frame: frost crackles over the obsidian, then the portal opens with a rising chime."""
    rng = np.random.default_rng(304)
    t = np.arange(int(SR * seconds)) / SR
    x = np.zeros_like(t)
    click = shaped_noise(int(SR * 0.012), rng, band(1500, 9000, 0.0))
    t0 = 0.0
    while t0 < 0.9:
        k = int(t0 * SR)
        n = min(len(click), len(t) - k)
        x[k:k + n] += click[:n] * np.hanning(len(click))[:n] * rng.uniform(0.2, 0.6)
        t0 += rng.uniform(0.01, 0.07) * (1 - 0.6 * t0)
    whoosh = glide_band(t, rng, 200, 5000, 400 * (3000 / 400) ** np.clip((t - 0.5) / 0.9, 0, 1))
    whoosh *= np.clip((t - 0.4) / 0.5, 0, 1) * np.exp(-np.maximum(t - 1.1, 0) / 0.5)
    chime = sum(ping(t, 0.8 + 0.09 * i, f, 0.9, 0.35) for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]))
    hum = drone(t, [110.0], 0.4) * np.clip((t - 0.7) / 0.4, 0, 1) * np.exp(-np.maximum(t - 1.2, 0) / 0.7) * 0.5
    x = 0.8 * x + 0.5 * whoosh + chime + hum
    x *= envelope(t, 0.002, 0.3, seconds)
    return normalise(x, 0.8)


SOUNDS = {
    "underfrost_portal_ambient": ("underfrost/portal_ambient", ambient),
    "underfrost_portal_trigger": ("underfrost/portal_trigger", trigger),
    "underfrost_portal_travel": ("underfrost/portal_travel", travel),
    "underfrost_portal_ignite": ("underfrost/portal_ignite", ignite),
}


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                              "mods", "frost-escalation", "src", "main", "resources")
    ffmpeg = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
    assets = os.path.join(root, "assets", "frostescalation")
    for event, (path, make) in SOUNDS.items():
        write_ogg(make(), os.path.join(assets, "sounds", path + ".ogg"), ffmpeg)
    sounds_json = os.path.join(assets, "sounds.json")
    current = json.load(open(sounds_json, encoding="utf-8")) if os.path.exists(sounds_json) else {}
    for event, (path, _) in SOUNDS.items():
        current[event] = {"subtitle": "subtitles.frostescalation." + event, "sounds": ["frostescalation:" + path]}
    with open(sounds_json, "w", encoding="utf-8", newline="\n") as f:
        json.dump(current, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("wrote", len(SOUNDS), "portal sounds to", os.path.join(assets, "sounds", "underfrost"))


if __name__ == "__main__":
    main()
