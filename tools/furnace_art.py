#!/usr/bin/env python3
"""Pixel art of the settlement furnace: one 128x128 atlas per tier for the formed machine.

Usage: python tools/furnace_art.py [repo_dir] [--preview out.png]
Writes assets/frostescalation/textures/block/settlement_furnace/t1.png, t2.png, t3.png. The model (furnace_model.py)
maps its faces onto the regions of LAYOUT at one texel per pixel of the model. Deterministic.

Style, after the drill of the reference and the copper of Create (looked at, nothing copied):
- light from the top left: a bright top edge, shade at the bottom, a few near-white glints on rivets and glass;
- big calm plates; rust only at seams, rivets and the lower corners, streaks run down from rivets;
- outlines are the darkest tones of the material itself, never black;
- round parts (porthole, gauge, wheel) are computed from distances, so they are symmetric;
- T1 rusty patched copper, T2 cleaned copper with brass trim, T3 polished copper with bright brass.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from item_art import RAMPS  # noqa: E402

ATLAS_SIZE = 128

# name: (width, height) in texels. Order matters only for packing.
REGIONS = {
    "plate_front": (16, 32), "plate_a": (16, 32), "plate_b": (16, 32), "plate_c": (16, 32),
    "drum_top": (40, 40), "lid_top": (36, 36), "dome_top": (24, 24),
    "chimney": (8, 24), "pipe_v": (5, 27), "fin": (4, 17), "fin_edge": (1, 17), "leg": (3, 11),
    "brick_side": (24, 12), "collar_top": (12, 12), "cap_top": (11, 11), "door": (14, 10), "door_glow": (14, 10),
    "porthole": (10, 10), "porthole_glow": (10, 10), "pipe_thin": (1, 9), "gauge": (8, 8), "foot_top": (8, 8),
    "mesh_top": (7, 7), "ash_door": (10, 6), "wheel": (6, 6), "foot_side": (8, 5), "pipe": (4, 4),
    "needle": (1, 4), "crystal": (4, 12), "crystal_glow": (4, 12), "header": (16, 3), "band": (16, 2),
    "lid_side": (15, 3), "dome_side": (10, 3), "collar": (12, 3), "bracket": (8, 3), "mesh": (7, 3),
    "dome_brass": (12, 4), "valve": (3, 7), "red_flat": (2, 2), "plate_c_glow": (16, 32),
    "pipe_end": (3, 3), "crystal_top": (2, 2), "chimney_band": (9, 2), "cap": (11, 2), "pipe_ring": (6, 2),
    "hinge": (2, 2), "brass_trim": (16, 1), "steel_flat": (2, 2), "band_flat": (2, 2), "brass_flat": (2, 2),
    "band_brass": (16, 4), "drum_flat": (2, 2), "socket": (6, 2), "crystal_tip": (2, 3),
}


def pack(regions, size):
    """Shelf packing, tallest first; deterministic."""
    order = sorted(regions, key=lambda n: (-regions[n][1], -regions[n][0], list(regions).index(n)))
    layout, x, y, shelf = {}, 0, 0, 0
    for name in order:
        w, h = regions[name]
        if x + w > size:
            x, y, shelf = 0, y + shelf + 1, 0
        layout[name] = (x, y, w, h)
        x += w + 1
        shelf = max(shelf, h)
    assert y + shelf <= size, "atlas overflow"
    return layout


LAYOUT = pack(REGIONS, ATLAS_SIZE)

EXTRA_RAMPS = {
    # cast iron of the doors: a cold dark grey with a slight blue
    "iron": "141519 1d1f25 282b33 353943 454a56 5b6170 7a8191 a3aab8",
    # the fire behind the grate and the heart, dark to white-hot
    "fire": "5a1408 8c240c c0400f e2661a f48f2a fbb848 ffdf86 fff6d2",
    # amber thermal crystal
    "amber": "4a1d06 7a3209 a8500f d07418 eb9a2a f8c050 ffe08e fff6d8",
    # cream enamel of the gauge face
    "enamel": "4a4436 6e6652 958c74 b8ae94 d4cbb0 e6dfc8 f3eedf fdfbf4",
    "soot": "0e0d0f 17161a 211f24 2b292f 37343b 46424a 58535c 6d6871",
    # T1: dull rust-brown copper of an old patched boiler
    "rusty_copper": "2c150f 47210f 683119 864326 9f5530 b86c40 cf8c5c e5b386",
    # T3: blued steel, dark and cold, so the amber glow of the vents and crystals stands out
    "blued_steel": "121620 1c222d 283040 364054 46526a 5d6b85 7f8ea6 a9b6c9",
}


class Ramp(list):
    """Eight tones, dark to light. Out-of-range indices clamp instead of wrapping round to the other end."""

    def __getitem__(self, i):
        return list.__getitem__(self, max(0, min(len(self) - 1, int(i))))


def ramp(name):
    src = EXTRA_RAMPS.get(name) or RAMPS[name]
    return Ramp(np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) for c in src.split())


class Tier:
    """Materials of one tier."""

    def __init__(self, tier):
        self.tier = tier
        self.plate = ramp({1: "rusty_copper", 2: "copper", 3: "blued_steel"}[tier])
        self.rust = ramp("rust")
        self.steel = ramp("gunmetal")
        self.bright_steel = ramp("steel")
        self.brass = ramp("brass")
        self.iron = ramp("iron")
        self.fire = ramp("fire")
        self.brick = ramp("firebrick")
        self.soot = ramp("soot")
        self.amber = ramp("amber")
        self.enamel = ramp("enamel")
        # how much rust and wear: T1 a lot, T3 almost none
        self.wear = {1: 1.0, 2: 0.35, 3: 0.08}[tier]
        # base tone index of the plates: polished T3 is a step brighter
        # base tone index of the plates
        self.base = {1: 4, 2: 3, 3: 4}[tier]
        # rivets: copper on T1 and T2, brass on the steel of T3
        self.rivet = self.brass if tier == 3 else self.plate


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), dtype=np.float32)

    def px(self, x, y, col, alpha=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = col
            self.a[y, x, 3] = alpha

    def get(self, x, y):
        return self.a[y, x, :3].copy()

    def fill(self, x0, y0, x1, y1, col, alpha=255):
        """Inclusive rectangle."""
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w - 1, x1), min(self.h - 1, y1)
        if x0 <= x1 and y0 <= y1:
            self.a[y0:y1 + 1, x0:x1 + 1, :3] = col
            self.a[y0:y1 + 1, x0:x1 + 1, 3] = alpha

    def clear(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = 0


def rivet(c, x, y, ramp_, base_index):
    """A 2x2 rivet head: glint top-left, body, dark rim bottom-right, the plate darkened under it."""
    hi = min(7, base_index + 2)
    c.px(x, y, ramp_[hi])
    c.px(x + 1, y, ramp_[base_index])
    c.px(x, y + 1, ramp_[base_index - 1])
    c.px(x + 1, y + 1, ramp_[max(0, base_index - 3)])


def rust_streak(c, rng, x, y, t, length):
    """A thin streak of rust running down from (x, y)."""
    for k in range(length):
        if 0 <= y + k < c.h:
            cur = c.get(x, y + k)
            tone = t.rust[3 if k < length - 1 else 4]
            mix = 0.75 - 0.15 * k
            c.px(x, y + k, cur * (1 - mix) + tone * mix)


def rust_patch(c, rng, cx, cy, radius, t, strength):
    """Mottled rust around a point: dithered, densest in the middle."""
    for y in range(c.h):
        for x in range(c.w):
            d = math.hypot(x - cx, y - cy) / radius
            if d < 1 and rng.random() < (1 - d) * strength:
                cur = c.get(x, y)
                tone = t.rust[3] if rng.random() < 0.6 else t.rust[2]
                c.px(x, y, cur * 0.35 + tone * 0.65)


# ------------------------------------------------------------------ drum plates (16 x 32)
# Rows 1-3 and 26-28 hide behind the bands; the visible field is rows 4-25 with a seam at 14/15, plus the top edge
# (row 0) and the skirt under the lower band (rows 29-31).

VENT_ROWS = (8, 10, 19, 21)


def plate_glow(t):
    """T3 only: the slits of the vents glow amber (drawn full bright over plate_c)."""
    c = Canvas(16, 32)
    if t.tier >= 3:
        for y in VENT_ROWS:
            for x in range(4, 12):
                c.px(x, y, t.amber[6] if 6 <= x <= 9 else t.amber[5])
    return c


def plate(t, variant, seed):
    rng = np.random.default_rng(seed + 101 * t.tier)
    p = t.plate
    b = t.base
    c = Canvas(16, 32)
    c.fill(0, 0, 15, 31, p[b])
    # shade under the two bands, which stick out by a pixel
    c.fill(0, 4, 15, 4, p[b - 1])
    c.fill(0, 29, 15, 29, p[b - 2])
    c.fill(0, 30, 15, 31, p[b - 1])
    c.fill(0, 0, 15, 0, p[b + 1])
    # seam between the upper and the lower plate: the upper overlaps and throws a thin shadow
    c.fill(0, 14, 15, 14, p[b - 2])
    c.fill(0, 15, 15, 15, p[b - 1])
    c.fill(1, 13, 14, 13, p[b] * 0.6 + p[b + 1] * 0.4)
    # facets of the octagon: a lit left edge and a dark right edge, so neighbouring plates read apart
    for y in list(range(5, 14)) + list(range(16, 26)):
        c.px(0, y, p[b] * 0.5 + p[b + 1] * 0.5)
    c.fill(15, 0, 15, 31, p[b - 2])
    # rivets: a pair under the upper band, a row on the lap of the seam, a pair above the lower band
    rv, rb = (t.rivet, 4) if t.tier == 3 else (p, b)
    for x in (3, 11):
        rivet(c, x, 6, rv, rb)
        rivet(c, x, 23, rv, rb)
    for x in (2, 7, 12):
        rivet(c, x, 17, rv, rb)
    if variant == "b" and t.tier == 1:
        # a riveted patch bolted over a burn-through, slightly darker copper
        c.fill(4, 7, 11, 11, p[b - 1])
        c.fill(4, 7, 11, 7, p[b])
        c.fill(4, 7, 4, 11, p[b] * 0.6 + p[b - 1] * 0.4)
        c.fill(4, 11, 11, 11, p[b - 2])
        c.fill(11, 7, 11, 11, p[b - 2])
        for (x, y) in ((5, 8), (9, 8), (5, 10), (9, 10)):
            c.px(x, y, p[b + 1])
    elif variant == "b":
        # a small brass name plate
        br = t.brass
        c.fill(5, 8, 10, 10, br[4])
        c.fill(5, 8, 10, 8, br[5])
        c.fill(5, 10, 10, 10, br[2])
        c.fill(10, 8, 10, 10, br[3])
        for x in (6, 8):
            c.px(x, 9, br[2])
    if variant == "c":
        # louvres of a vent in the upper and the lower plate
        for y in VENT_ROWS:
            c.fill(4, y, 11, y, p[b - 3])
            c.fill(4, y + 1, 11, y + 1, p[b] * 0.4 + p[b + 1] * 0.6)
    if t.wear > 0.1:
        # rust: corners and the skirt, one or two streaks from rivets
        rust_patch(c, rng, 0.5, 25, 3.0, t, 0.5 * t.wear)
        rust_patch(c, rng, 15.5, 25.5, 2.5, t, 0.45 * t.wear)
        rust_patch(c, rng, 8 + int(rng.integers(-4, 5)), 31, 5, t, 0.5 * t.wear)
        rust_patch(c, rng, 15, 14.5, 2.0, t, 0.6 * t.wear)
        for x, y in ((3, 8), (11, 8), (7, 19), (12, 19)):
            if rng.random() < 0.3 * t.wear:
                rust_streak(c, rng, x, y, t, int(rng.integers(2, 4)))
    else:
        # polished: a soft diagonal glint on each plate
        for k in range(4):
            c.px(4 + k, 10 - k, p[b] * 0.45 + p[b + 1] * 0.55)
            c.px(9 + k, 24 - k, p[b] * 0.6 + p[b + 1] * 0.4)
    return c


# ------------------------------------------------------------------ steel and small parts

def strip(t, w, h, r, base, bolts=(), bolt_row=1):
    """A horizontal strip: lit top row, dark bottom row, optional bolts."""
    c = Canvas(w, h)
    c.fill(0, 0, w - 1, h - 1, r[base])
    c.fill(0, 0, w - 1, 0, r[base + 1])
    if h > 2:
        c.fill(0, h - 1, w - 1, h - 1, r[base - 2])
    for x in bolts:
        c.px(x, bolt_row, r[min(7, base + 3)])
        if x + 1 < w:
            c.px(x + 1, bolt_row, r[base - 2])
    return c


def flat(col, w=2, h=2):
    c = Canvas(w, h)
    c.fill(0, 0, w - 1, h - 1, col)
    return c


def column(w, h, r, base, seam=None):
    """Vertical part shaded like a cylinder or a post: lit left, dark right."""
    c = Canvas(w, h)
    for x in range(w):
        k = x / max(1, w - 1)
        idx = base + 1 if k < 0.25 else (base if k < 0.7 else base - 1)
        c.fill(x, 0, x, h - 1, r[idx])
    if w > 2:
        c.fill(w - 1, 0, w - 1, h - 1, r[base - 2])
    if seam is not None:
        c.fill(seam, 0, seam, h - 1, r[base - 2])
    return c


def disc(t, size, r, base, rivet_radius=None, ring=None, rivets=8, inner_hole=None, rng_seed=0):
    """Top of an octagonal lid: octagon cut out, lit from the north-west, an optional seam ring and rivets."""
    assert 2 <= base <= 5, base  # base - 2 and base + 2 must stay inside the ramp
    c = Canvas(size, size)
    a = size / 2
    rng = np.random.default_rng(rng_seed)
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - a, y + 0.5 - a
            if not inside_octagon(dx, dy, a):
                continue
            light = -(dx + dy) / (2 * a)  # +0.7 at the north-west edge, -0.7 at the south-east
            idx = base + (1 if light > 0.35 else (-1 if light < -0.45 else 0))
            c.px(x, y, r[idx])
            # the octagon rim: lit on the north-west half, dark on the south-east
            if not inside_octagon(dx, dy, a - 1):
                c.px(x, y, r[base + 1] if light > -0.05 else r[base - 2])
    if ring:
        for y in range(size):
            for x in range(size):
                dx, dy = x + 0.5 - a, y + 0.5 - a
                if inside_octagon(dx, dy, ring) and not inside_octagon(dx, dy, ring - 1):
                    c.px(x, y, r[base - 2] if (dx + dy) < 0 else r[base + 1] * 0.5 + r[base] * 0.5)
    if rivet_radius:
        for k in range(rivets):
            ang = math.pi * 2 * k / rivets + math.pi / rivets
            rx = int(round(a + rivet_radius * math.cos(ang) - 1))
            ry = int(round(a + rivet_radius * math.sin(ang) - 1))
            rivet(c, rx, ry, r, base)
    if inner_hole:
        for y in range(size):
            for x in range(size):
                dx, dy = x + 0.5 - a, y + 0.5 - a
                if abs(dx) < inner_hole and abs(dy) < inner_hole:
                    c.px(x, y, t.soot[1])
    if t.wear > 0.1:
        for _ in range(int(size * size * 0.02 * t.wear)):
            x, y = int(rng.integers(0, size)), int(rng.integers(0, size))
            if c.a[y, x, 3] > 0 and rng.random() < 0.7:
                c.px(x, y, c.get(x, y) * 0.4 + t.rust[3] * 0.6)
    return c


def inside_octagon(px, py, apothem):
    """|px|, |py| from the centre; a regular octagon with flats at `apothem` along the axes and the diagonals."""
    px, py = abs(px), abs(py)
    return px <= apothem and py <= apothem and px + py <= apothem * 2 ** 0.5


def round_part(size, rings, bolts=(), bolt_r=None, bolt_ramp=None, bolt_base=None):
    """Round sprite from rings: [(outer radius, ramp, base index, lighting strength)], lit from the top left."""
    c = Canvas(size, size)
    m = size / 2
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            d = math.hypot(dx, dy)
            for outer, r, base, lit in rings:
                if d <= outer:
                    ang = math.atan2(dy, dx)
                    # light from the top left: brightest at -135 degrees
                    l = math.cos(ang + math.radians(135)) * lit
                    idx = int(round(base + l))
                    c.px(x, y, r[max(0, min(7, idx))])
                    break
    for k, ang in enumerate(bolts):
        bx = int(round(m + bolt_r * math.cos(math.radians(ang)) - 0.5))
        by = int(round(m + bolt_r * math.sin(math.radians(ang)) - 0.5))
        c.px(bx, by, bolt_ramp[bolt_base + 2])
    return c


def door(t):
    """Cast-iron fire door: bevelled frame, three slots of the grate (the glow shows through them)."""
    ir = t.iron
    c = Canvas(14, 10)
    c.fill(0, 0, 13, 9, ir[3])
    c.fill(0, 0, 13, 0, ir[5])
    c.fill(0, 0, 0, 9, ir[4])
    c.fill(0, 9, 13, 9, ir[1])
    c.fill(13, 0, 13, 9, ir[1])
    # inner panel, sunk
    c.fill(2, 2, 11, 7, ir[2])
    c.fill(2, 2, 11, 2, ir[1])
    c.fill(2, 7, 11, 7, ir[4])
    c.fill(11, 2, 11, 7, ir[4])
    # slots of the grate: dark gaps between bars
    for y in (3, 5):
        for x in range(3, 11):
            c.px(x, y, t.soot[0] if x % 3 != 0 else ir[3])
    for x in range(3, 11):
        c.px(x, 4, ir[3] if x % 3 != 0 else ir[4])
        c.px(x, 6, ir[3] if x % 3 != 0 else ir[4])
    # bolts in the frame corners
    for (x, y) in ((1, 1), (12, 1), (1, 8), (12, 8)):
        c.px(x, y, ir[6])
    if t.tier >= 2:
        # brass rim on the frame
        br = t.brass
        c.fill(0, 0, 13, 0, br[5])
        c.fill(0, 9, 13, 9, br[2])
        c.fill(0, 0, 0, 9, br[4])
        c.fill(13, 0, 13, 9, br[2])
    return c


def door_glow(t):
    """The fire in the slots of the door: only these pixels are drawn, full bright."""
    f = t.fire
    c = Canvas(14, 10)
    for y, base in ((3, 5), (5, 4)):
        for x in range(3, 11):
            if x % 3 != 0:
                hot = 1 if 5 <= x <= 8 else 0
                c.px(x, y, f[min(7, base + hot)])
    return c


def porthole(t):
    """Brass ring with four bolts around dark glass; the heart glows through it when lit."""
    br = t.brass
    glass = t.soot
    c = round_part(10, [(2.9, glass, 2, 0.8), (3.9, br, 4, 1.4), (5.0, br, 3, 1.2)],
                   bolts=(-135, -45, 45, 135), bolt_r=4.25, bolt_ramp=br, bolt_base=4)
    # glint on the glass
    c.px(3, 3, glass[6])
    c.px(4, 3, glass[5])
    c.px(3, 4, glass[5])
    return c


def porthole_glow(t):
    """The thermal element behind the glass: a glowing coil, white-hot core."""
    f = t.amber if t.tier >= 3 else t.fire
    c = Canvas(10, 10)
    m = 5.0
    for y in range(10):
        for x in range(10):
            d = math.hypot(x + 0.5 - m, y + 0.5 - m)
            if d <= 2.9:
                idx = 7 if d < 1.0 else (6 if d < 1.8 else (5 if d < 2.4 else 4))
                c.px(x, y, f[idx])
    # coil turns: darker arcs across the glow
    for (x, y) in ((3, 4), (4, 4), (5, 5), (6, 5), (3, 6), (4, 6)):
        c.px(x, y, f[4])
    c.px(3, 3, f[7])
    return c


def gauge(t):
    br = t.brass
    en = t.enamel
    c = round_part(8, [(2.7, en, 6, 0.6), (4.0, br, 4, 1.4)])
    # ticks: dark marks at the top, a red zone on the right
    for (x, y) in ((2, 3), (3, 2), (4, 2), (5, 3)):
        c.px(x, y, en[2])
    c.px(5, 4, (196, 40, 32))
    c.px(5, 5, (150, 30, 26))
    # centre cap
    c.px(3, 4, br[5])
    c.px(4, 4, br[3])
    return c


def wheel(t):
    """Brass hand wheel: rim and four spokes."""
    br = t.brass
    c = Canvas(6, 6)
    m = 3.0
    for y in range(6):
        for x in range(6):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            d = math.hypot(dx, dy)
            light = -(dx + dy) / 4
            if 2.0 <= d <= 3.0:
                c.px(x, y, br[int(round(4 + light * 1.5))])
            elif d < 2.0 and (abs(dx) < 0.6 or abs(dy) < 0.6):
                c.px(x, y, br[3])
    c.px(2, 2, br[6])
    return c


def bricks(t, w, h):
    """Cream refractory bricks, 7x3 with mortar, staggered courses, sooty under the drum."""
    rng = np.random.default_rng(17 + t.tier)
    bk = t.brick
    c = Canvas(w, h)
    c.fill(0, 0, w - 1, h - 1, bk[2])  # mortar
    for row in range(h // 4 + 1):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for col in range(-1, w // 8 + 2):
            x0 = col * 8 + off
            tone = 4 + int(rng.integers(-1, 1))
            for y in range(y0, y0 + 3):
                for x in range(x0, x0 + 7):
                    if 0 <= x < w and 0 <= y < h:
                        idx = tone + (1 if y == y0 else 0) - (1 if (x == x0 + 6 or y == y0 + 2) else 0)
                        c.px(x, y, bk[max(0, min(7, idx))])
    # soot from the firebox above: darkest at the top
    for y in range(h):
        k = max(0.0, 1 - y / (h * 0.7)) * 0.55
        for x in range(w):
            c.px(x, y, c.get(x, y) * (1 - k) + t.soot[2] * k)
    return c


def ash_door(t):
    ir = t.iron
    c = Canvas(10, 6)
    c.fill(0, 0, 9, 5, ir[3])
    c.fill(0, 0, 9, 0, ir[5])
    c.fill(0, 5, 9, 5, ir[1])
    c.fill(9, 0, 9, 5, ir[1])
    c.fill(2, 2, 7, 3, ir[1])
    c.fill(2, 2, 7, 2, t.soot[0])
    c.px(4, 1, ir[6])
    c.px(5, 1, ir[5])
    return c


def foot_side(t):
    p, s = t.plate, t.steel
    c = Canvas(8, 5)
    c.fill(0, 0, 7, 4, p[t.base - 1])
    c.fill(0, 0, 7, 0, p[t.base])
    c.fill(0, 2, 7, 3, s[3])
    c.fill(0, 2, 7, 2, s[4])
    c.fill(0, 4, 7, 4, p[t.base - 3])
    c.px(2, 3, s[6])
    c.px(5, 3, s[6])
    if t.wear > 0.1:
        c.px(0, 4, t.rust[2])
        c.px(7, 1, t.rust[3])
    return c


def foot_top(t):
    p = t.plate
    c = Canvas(8, 8)
    c.fill(0, 0, 7, 7, p[t.base - 1])
    c.fill(0, 0, 7, 0, p[t.base])
    c.fill(0, 0, 0, 7, p[t.base])
    c.fill(0, 7, 7, 7, p[t.base - 2])
    c.fill(7, 0, 7, 7, p[t.base - 2])
    c.fill(2, 2, 5, 5, t.steel[2])  # where the leg stands
    c.fill(2, 2, 5, 2, t.steel[1])
    return c


def mesh(t, w, h):
    s = t.steel
    c = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            c.px(x, y, s[4] if (x + y) % 2 == 0 else t.soot[1])
    return c


def crystal(t, glow=False, w=4, h=12):
    """A face of an amber crystal: a lit edge, a bright vein inside, a dark edge; the glow layer is the vein."""
    a = t.amber
    c = Canvas(w, h)
    for y in range(h):
        if glow:
            # full-bright vein and flecks over the crystal: they make it read as lit from inside
            c.px(1, y, a[7] if y % 5 in (1, 2) else a[6])
            if y % 4 == 3:
                c.px(2, y, a[6])
        else:
            c.px(0, y, a[5])
            c.px(1, y, a[4])
            c.px(2, y, a[3])
            c.px(3, y, a[2])
    if not glow:
        c.px(0, 0, a[7])
        c.px(1, 0, a[6])
        c.px(3, h - 1, a[1])
    return c


def draw_region(t, name):
    s, p, br = t.steel, t.plate, t.brass
    w, h = REGIONS[name]
    if name.startswith("plate_"):
        variant = name.split("_")[1]
        return plate(t, {"front": "a", "a": "a", "b": "b", "c": "c"}[variant],
                     seed={"front": 3, "a": 11, "b": 23, "c": 37}[variant])
    if name == "band":
        c = Canvas(16, 2)
        c.fill(0, 0, 15, 0, s[4])
        c.fill(0, 1, 15, 1, s[2])
        for x in (3, 11):
            c.px(x, 0, s[6])
        return c
    if name == "plate_c_glow":
        return plate_glow(t)
    if name == "dome_brass":
        return strip(t, 12, 4, br, 4, bolts=(2, 8), bolt_row=2)
    if name == "valve":
        return column(3, 7, br, 4)
    if name == "red_flat":
        return flat((196, 40, 32))
    if name == "band_flat":
        return flat(s[3])
    if name == "steel_flat":
        return flat(s[3])
    if name == "brass_flat":
        return flat(br[4])
    if name == "brass_trim":
        return strip(t, 16, 1, br, 4)
    if name == "lid_side":
        return strip(t, 15, 3, p, t.base - 1, bolts=(3, 10))
    if name == "dome_side":
        return strip(t, 10, 3, p, t.base - 1)
    if name == "lid_top":
        return disc(t, 36, p, t.base - 1, rivet_radius=15.2, ring=13, rivets=8, rng_seed=5)
    if name == "drum_top":
        return disc(t, 40, p, t.base - 1, rng_seed=6)
    if name == "dome_top":
        return disc(t, 24, p, t.base - 1, rivet_radius=9.0, rivets=8, rng_seed=7)
    if name == "chimney":
        c = column(8, 24, t.soot, 4, seam=5)
        for y in range(6):  # soot thicker at the top
            for x in range(8):
                c.px(x, y, c.get(x, y) * (0.75 + y * 0.04))
        return c
    if name == "chimney_band":
        return strip(t, 9, 2, p, t.base, bolts=())
    if name == "collar":
        return strip(t, 12, 3, s, 3, bolts=(2, 9))
    if name == "collar_top":
        c = Canvas(12, 12)
        c.fill(0, 0, 11, 11, s[3])
        c.fill(0, 0, 11, 0, s[4])
        c.fill(0, 0, 0, 11, s[4])
        c.fill(0, 11, 11, 11, s[1])
        c.fill(11, 0, 11, 11, s[1])
        for (x, y) in ((1, 1), (10, 1), (1, 10), (10, 10)):
            c.px(x, y, s[6])
        return c
    if name == "cap":
        return strip(t, 11, 2, s, 3)
    if name == "cap_top":
        c = Canvas(11, 11)
        c.fill(0, 0, 10, 10, s[2])
        c.fill(0, 0, 10, 0, s[4])
        c.fill(0, 0, 0, 10, s[4])
        c.fill(2, 2, 8, 8, t.soot[0])
        return c
    if name == "mesh":
        return mesh(t, 7, 3)
    if name == "mesh_top":
        return mesh(t, 7, 7)
    if name == "pipe_v":
        return column(5, 27, s, 4)
    if name == "pipe":
        return column(4, 4, s, 4)
    if name == "pipe_ring":
        return strip(t, 6, 2, s, 4)
    if name == "pipe_end":
        c = Canvas(3, 3)
        c.fill(0, 0, 2, 2, s[4])
        c.px(1, 1, t.soot[1])
        return c
    if name == "pipe_thin":
        return flat(p[t.base + 1], 1, 9)
    if name == "header":
        return strip(t, 16, 3, s, 4)
    if name == "fin":
        c = Canvas(4, 17)
        c.fill(0, 0, 3, 16, s[4])
        c.fill(0, 0, 3, 0, s[6])
        c.fill(3, 0, 3, 16, s[3])
        c.fill(0, 16, 3, 16, s[2])
        return c
    if name == "fin_edge":
        return flat(s[5], 1, 17)
    if name == "leg":
        return column(3, 11, s, 3)
    if name == "bracket":
        return strip(t, 8, 3, s, 3, bolts=(1,))
    if name == "brick_side":
        return bricks(t, 24, 12)
    if name == "ash_door":
        return ash_door(t)
    if name == "door":
        return door(t)
    if name == "door_glow":
        return door_glow(t)
    if name == "porthole":
        return porthole(t)
    if name == "porthole_glow":
        return porthole_glow(t)
    if name == "gauge":
        return gauge(t)
    if name == "needle":
        c = Canvas(1, 4)
        c.fill(0, 0, 0, 2, (200, 36, 28))
        c.px(0, 3, (60, 50, 40))
        return c
    if name == "wheel":
        return wheel(t)
    if name == "foot_side":
        return foot_side(t)
    if name == "foot_top":
        return foot_top(t)
    if name == "hinge":
        return flat(t.iron[4])
    if name == "crystal":
        return crystal(t)
    if name == "crystal_glow":
        return crystal(t, glow=True)
    if name == "crystal_top":
        return flat(t.amber[6])
    if name == "crystal_tip":
        c = Canvas(2, 3)
        c.fill(0, 0, 0, 2, t.amber[6])
        c.fill(1, 0, 1, 2, t.amber[4])
        return c
    if name == "socket":
        return strip(t, 6, 2, br, 4)
    if name == "band_brass":
        return strip(t, 16, 4, br, 4, bolts=(2, 7, 12), bolt_row=2)
    if name == "drum_flat":
        return flat(p[t.base - 2])
    raise KeyError(name)


# ------------------------------------------------------------------ the blocks the player builds the furnace from
# 16x16, judged as a wall of them before it is formed. They share the materials of T1.

def block_firebrick(t):
    """Cream refractory bricks, clean (the soot comes once the furnace burns)."""
    rng = np.random.default_rng(41)
    bk = t.brick
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, bk[2])
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for col in range(-1, 3):
            x0 = col * 8 + off
            tone = 4 + int(rng.integers(-1, 1))
            for y in range(y0, y0 + 3):
                for x in range(x0, x0 + 7):
                    if 0 <= x < 16:
                        idx = tone + (1 if y == y0 else 0) - (1 if (x == x0 + 6 or y == y0 + 2) else 0)
                        c.px(x, y, bk[idx])
            if 0 <= x0 + 2 < 16 and rng.random() < 0.35:
                c.px(x0 + 2, y0 + 1, bk[tone - 1])  # a pit in the brick
    return c


def block_casing(t, top=False):
    """Copper boiler plate in a dark steel frame with four bolts: the shell of the furnace. Calm in the middle,
    so a wall of it reads as plating and not as drawers."""
    rng = np.random.default_rng(43 + (1 if top else 0))
    p, s = t.plate, t.steel
    b = t.base
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, s[3])
    c.fill(0, 0, 15, 0, s[4])
    c.fill(0, 0, 0, 15, s[4])
    c.fill(0, 15, 15, 15, s[1])
    c.fill(15, 0, 15, 15, s[1])
    c.fill(2, 2, 13, 13, p[b])
    c.fill(2, 2, 13, 2, p[b + 1])
    c.fill(2, 3, 2, 13, p[b] * 0.5 + p[b + 1] * 0.5)
    c.fill(2, 13, 13, 13, p[b - 2])
    c.fill(13, 2, 13, 13, p[b - 2])
    c.fill(3, 12, 12, 12, p[b] * 0.8 + p[b - 1] * 0.2)
    for (x, y) in ((1, 1), (13, 1), (1, 13), (13, 13)):
        c.px(x, y, s[6])
        c.px(x + 1, y, s[4])
        c.px(x, y + 1, s[2])
        c.px(x + 1, y + 1, s[1])
    if not top:
        # a soft glint across the plate
        for k in range(3):
            c.px(5 + k, 6 - k, p[b] * 0.5 + p[b + 1] * 0.5)
    rust_patch(c, rng, 3, 12.5, 2.5, t, 0.55)
    rust_patch(c, rng, 12.5, 4, 1.6, t, 0.4)
    return c


def block_grate(t):
    """Cast-iron grate of the firebox: a heavy frame with bars, darkness behind."""
    ir = t.iron
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, ir[3])
    c.fill(0, 0, 15, 0, ir[5])
    c.fill(0, 0, 0, 15, ir[4])
    c.fill(0, 15, 15, 15, ir[1])
    c.fill(15, 0, 15, 15, ir[1])
    c.fill(2, 2, 13, 13, t.soot[0])
    c.fill(2, 13, 13, 13, t.soot[2])
    for x in (3, 6, 9, 12):
        c.fill(x, 2, x, 13, ir[4])
        c.px(x, 2, ir[6])
        c.fill(x + 1, 2, x + 1, 13, ir[2])
    c.fill(2, 7, 13, 7, ir[3])
    c.fill(2, 8, 13, 8, ir[1])
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        c.px(x, y, ir[6])
    # embers left in the ash at the bottom
    for x in (4, 8, 11):
        c.px(x, 12, t.fire[3])
    c.px(7, 12, t.fire[2])
    return c


def block_flue_side(t):
    """Black iron pipe, 8 px wide, centred, with a copper band: the side of the flue block."""
    c = Canvas(16, 16)
    pipe = column(8, 16, t.soot, 4, seam=5)
    c.a[:, 4:12] = pipe.a
    for x in range(3, 13):
        c.px(x, 5, t.plate[t.base + 1] if x < 6 else t.plate[t.base])
        c.px(x, 6, t.plate[t.base - 1])
    return c


def block_flue_top(t):
    c = Canvas(16, 16)
    c.fill(4, 4, 11, 11, t.soot[4])
    c.fill(4, 4, 11, 4, t.soot[5])
    c.fill(5, 5, 10, 10, t.soot[0])
    return c


def block_heart_front(t, lit=False):
    """The heart: a copper plate with the porthole of the thermal element and a small gauge."""
    c = block_casing(t)
    ph = porthole(t)
    c.a[3:13, 3:13] = np.where(ph.a[..., 3:4] > 0, ph.a, c.a[3:13, 3:13])
    if lit:
        g = porthole_glow(t)
        c.a[3:13, 3:13] = np.where(g.a[..., 3:4] > 0, g.a, c.a[3:13, 3:13])
    return c


COMPONENTS = {
    "furnace_firebrick": lambda t: block_firebrick(t),
    "furnace_casing": lambda t: block_casing(t),
    "furnace_casing_top": lambda t: block_casing(t, top=True),
    "furnace_grate": lambda t: block_grate(t),
    "furnace_flue_side": lambda t: block_flue_side(t),
    "furnace_flue_top": lambda t: block_flue_top(t),
    "furnace_heart_front": lambda t: block_heart_front(t),
    "furnace_heart_front_lit": lambda t: block_heart_front(t, lit=True),
}


# ------------------------------------------------------------------ the window (textures/gui/settlement_furnace.png)
# After the board "Окно печи": a brass frame, a dark panel, dark slots. Text, bars and the thermometer fill are drawn
# by SettlementFurnaceScreen; this is the static part plus the three looks of the upgrade button below the window.

GUI_W, GUI_H = 176, 206
FLAME = ["......o.......", ".....oo.......", ".....oyo......", "....oyyo..o...", "...oyyyoo.o...", "...oyywyooo...",
         "..oyywwyyoo...", "..oyywwwyyo...", ".ooyyywwyyoo..", ".oyyyywwyyyo..", ".oyyywwwwyyo..", "..oyyywwyyo...",
         "...ooyyyyoo...", ".....oooo....."]
GEAR = ["...aaa...", ".aaaaaaa.", ".aabbbaa.", "aab...baa", "aab...baa", "aab...baa", ".aabbbaa.", ".aaaaaaa.", "...aaa..."]
CUBE = ["...xxx...", ".xx...xx.", "x..xxx..x", "x...x...x", "x...x...x", "x...x...x", "x...x...x", ".xx.x.xx.", "...xxx..."]
WIND = [".........", "xxxxxx...", "......x..", "xxxxxxx..", ".........", "xxxx.....", "....xx...", "xxxxxx...", "........."]


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def gui():
    c = Canvas(256, 256)
    brass, brass_row, hi, sh, line = hexc("C9963F"), hexc("BE8C39"), hexc("F0CF7E"), hexc("7A5524"), hexc("3B2614")
    panel, p_dark, p_light = hexc("2B2622"), hexc("15110F"), hexc("4E443B")
    slot_fill, slot_dark, slot_light = hexc("1F1B18"), hexc("15110F"), hexc("57504A")
    rng = np.random.default_rng(61)

    def bevel(x0, y0, x1, y1, fill, light, dark, inset=False):
        c.fill(x0, y0, x1, y1, fill)
        tl, br = (dark, light) if inset else (light, dark)
        c.fill(x0, y0, x1, y0, tl)
        c.fill(x0, y0, x0, y1, tl)
        c.fill(x0, y1, x1, y1, br)
        c.fill(x1, y0, x1, y1, br)

    def slot(x, y):
        bevel(x, y, x + 17, y + 17, slot_fill, slot_light, slot_dark, inset=True)

    def sprite(rows, colours, x, y):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colours:
                    c.px(x + i, y + j, colours[ch])

    # brass frame with faint brushed rows and a dark outline
    c.fill(0, 0, GUI_W - 1, GUI_H - 1, brass)
    for y in range(2, GUI_H - 2, 3):
        c.fill(2, y, GUI_W - 3, y, brass_row)
    c.fill(0, 0, GUI_W - 1, 0, line)
    c.fill(0, GUI_H - 1, GUI_W - 1, GUI_H - 1, line)
    c.fill(0, 0, 0, GUI_H - 1, line)
    c.fill(GUI_W - 1, 0, GUI_W - 1, GUI_H - 1, line)
    c.fill(1, 1, GUI_W - 2, 1, hi)
    c.fill(1, 1, 1, GUI_H - 2, hi)
    c.fill(1, GUI_H - 2, GUI_W - 2, GUI_H - 2, sh)
    c.fill(GUI_W - 2, 1, GUI_W - 2, GUI_H - 2, sh)
    for (x, y) in ((3, 3), (GUI_W - 5, 3), (3, GUI_H - 5), (GUI_W - 5, GUI_H - 5), (3, 110), (GUI_W - 5, 110)):
        c.px(x, y, hi)
        c.px(x + 1, y, brass)
        c.px(x, y + 1, sh)
        c.px(x + 1, y + 1, line)
    sprite(GEAR, {"a": hexc("7A5524"), "b": hexc("5C3E1A")}, 134, 4)

    # dark panel of the machine
    bevel(6, 16, 169, 109, panel, p_light, p_dark, inset=True)
    noise = rng.random((92, 162))
    for j in range(92):
        for i in range(162):
            if noise[j, i] < 0.08:
                c.px(7 + i, 17 + j, panel * 0.92)
            elif noise[j, i] > 0.95:
                c.px(7 + i, 17 + j, panel * 1.08)
    sprite(FLAME, {"o": hexc("C9461C"), "y": hexc("F59A3A"), "w": hexc("FFE08A")}, 10, 20)
    for k in range(3):
        slot(8, 37 + k * 18)
    c.fill(28, 37, 31, 90, p_dark)
    # two bars beside their icons: the air against the tier's limit, the heat lost against the power
    c.fill(40, 56, 143, 56, hexc("3D352E"))
    sprite(CUBE, {"x": hexc("8FD0F2")}, 40, 61)
    c.fill(51, 63, 144, 68, hexc("3D352E"))
    c.fill(52, 64, 143, 67, p_dark)
    sprite(WIND, {"x": hexc("C9B9A0")}, 40, 76)
    c.fill(51, 78, 144, 83, hexc("3D352E"))
    c.fill(52, 79, 143, 82, p_dark)
    # thermometer: a dark tube in brass, ticks every 10 degrees, the cold zone in blue, the target in bright brass
    c.fill(150, 20, 159, 105, sh)
    c.fill(151, 21, 158, 104, p_dark)
    for t in range(-30, 41, 10):
        y = int(round(105 - (t + 30) / 70 * 84))
        c.fill(147, y, 148, y, hexc("A89A88"))
    c.fill(146, 57, 146, 104, hexc("7FC4F0"))
    c.fill(161, 44, 163, 46, hi)
    c.px(161, 45, line)

    # player inventory
    for row in range(3):
        for col in range(9):
            slot(7 + col * 18, 123 + row * 18)
    for col in range(9):
        slot(7 + col * 18, 181)

    # the upgrade button: normal, hovered, disabled
    for y0, fill, light, dark in ((208, "D9B26A", "F6DE9C", "8A6326"), (221, "E8C77E", "FFF0B8", "9A7230"),
                                  (234, "8A7A5E", "A89878", "5E5040")):
        c.fill(0, y0, 101, y0 + 12, line)
        bevel(1, y0 + 1, 100, y0 + 11, hexc(fill), hexc(light), hexc(dark))
    return c


def atlas(tier):
    t = Tier(tier)
    img = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.float32)
    for name, (x, y, w, h) in LAYOUT.items():
        c = draw_region(t, name)
        assert (c.w, c.h) == (w, h), (name, c.w, c.h, w, h)
        img[y:y + h, x:x + w] = c.a
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")


def write_textures(repo):
    blocks = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/block")
    out = os.path.join(blocks, "settlement_furnace")
    os.makedirs(out, exist_ok=True)
    images = {}
    for tier in (1, 2, 3):
        im = atlas(tier)
        im.save(os.path.join(out, f"t{tier}.png"))
        images[tier] = im
    gui_dir = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/gui")
    os.makedirs(gui_dir, exist_ok=True)
    g = gui()
    Image.fromarray(np.clip(g.a, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(gui_dir, "settlement_furnace.png"))
    t1 = Tier(1)
    for name, fn in COMPONENTS.items():
        c = fn(t1)
        Image.fromarray(np.clip(c.a, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(blocks, name + ".png"))
    return images


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i:i + 2]
    repo = args[0] if args else os.path.dirname(HERE)
    images = write_textures(repo)
    if preview:
        row = Image.new("RGBA", (ATLAS_SIZE * 3 * 4 + 16, ATLAS_SIZE * 4), (40, 44, 52, 255))
        for k, tier in enumerate((1, 2, 3)):
            big = images[tier].resize((ATLAS_SIZE * 4, ATLAS_SIZE * 4), Image.NEAREST)
            row.paste(big, (k * (ATLAS_SIZE * 4 + 8), 0), big)
        row.save(preview)


if __name__ == "__main__":
    main()
