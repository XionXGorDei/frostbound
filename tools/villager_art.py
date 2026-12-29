#!/usr/bin/env python3
"""Pixel art of the winter villagers: the three villager types, the profession overlays, zombie villagers and the
wandering trader. 64x64 skins on the vanilla villager model.

Usage: python tools/villager_art.py [repo_dir] [--preview dir]
Deterministic (fixed seeds). Writes into mods/frost-escalation/src/main/resources/assets:
  frostescalation/textures/entity/villager/type/<taiga|tundra|settler>.png (+ zombie_villager/type)
  minecraft/textures/entity/villager/profession/<profession>.png            (+ zombie_villager/profession)
  immersiveengineering|ae2|iceandfire/textures/entity/villager/profession/... (+ zombie_villager)
  minecraft/textures/entity/wandering_trader.png
Every texture gets a .png.mcmeta with its villager.hat (none / partial / full).
The zombie wandering trader of The Hordes (zombie villager layout, a whole skin) goes into the pack instead:
pack/config/hordes/assets/hordes/textures/entity/zombie_wandering_trader.png. The Hordes reads it from the pack it keeps
in config/hordes, which sits above the mods' resources. The pack ships that whole folder with data_version -1 in
hordes-info.json, so The Hordes never regenerates it (compare it with config_defaults in the jar when updating the mod).
--preview renders every look on the model (front, three quarters, back, child, zombie) over the vanilla base skin read
from the Minecraft resources jar in mods/frost-escalation/build/moddev/artifacts (preview only, nothing of it is written
into the mod).

How the layers work (VillagerProfessionLayer): the game draws the base skin (face, bare body), then the type layer,
then the profession layer and the level badge, all on the same boxes. A profession with a full hat hides the head,
hat and brim of the type layer; with none, the type headwear stays and the profession may still paint on it (goggles,
a feather). Children get the type layer only. Zombie villagers use the same layout with 4x12x4 arms held forward.

Style, learnt from vanilla 1.14+ villagers and the modern mods the pack sits next to:
- every material is a ramp of eight tones from dark to light, shadows leaning cold or red, lights leaning warm;
  outlines are the darkest tones of the material, never black;
- big calm areas: a coat is a coat, with seams, hems, a belt and one or two details, never noise all over;
- each type has its own silhouette and colours that read from afar: taiga = tan sheepskin coat with cream fleece and a
  red sash, tundra = pale hooded reindeer parka with red and blue ornament bands, settler = dark quilted jacket with a
  mustard scarf and brass goggles;
- professions add what names them (apron, tools, hat, glasses, a book in the hands) and leave the coat visible, so
  nobody looks dressed for summer;
- the level badge sits on the belt at the right of the coat front (x 10-13, y 54-57): keep that spot plain.
"""
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

S = 64

# ---------------------------------------------------------------------------------------------------------- ramps
RAMPS = {
    # taiga: sheepskin coat (suede outside, fleece inside), brown fur hat, red sash, grey felt boots
    "suede": "2c1a12 47291b 684026 87582f a1703b bb8a4d d2a568 e6c38f",
    "fleece": "514536 76674f 9a8a6c b9aa8b d2c5a6 e4dac1 f1ead8 fcf8ee",
    "fur": "17100c 27190f 3a2617 4e3420 64452b 7d5a3a 977353 b18f6f",
    "rabbit": "2a2729 3c383a 524c4c 6a6362 837b77 9d948d b6ada3 cec6bb",
    "sash": "2e090d 520f15 7e1a1f a52629 c83a33 e25a46 f0866c f9b9a1",
    "felt": "27272d 3b3b42 515159 68686f 7f7f86 98989e b2b2b6 cbcbce",
    "felt_dark": "17171b 222227 2e2e34 3b3b42 4a4a51 5b5b63 6e6e76 83838b",
    # tundra: reindeer parka, white ruff, ornament colours, kamus boots
    "deer": "231b16 382b23 4f3e33 675244 806956 997f6a b29883 cbb39f",
    "deer_dark": "17110e 241b16 33271f 44352a 564436 6a5444 7f6655 967a69",
    "ruff": "5c5c63 7b7b82 9a9aa0 b5b5ba cbcbcf dedee1 ececee fafafb",
    "orn_red": "3a0b10 5f1118 8a1b22 b0262b cf3a35 e65a4a f2876f f9b8a2",
    "orn_blue": "0e1830 172a4e 213f77 2c569e 3f6fbf 5f8ed6 8cb0e6 bfd5f3",
    # settler: quilted jacket, patches, knitted scarf, leather cap, brass, amber glass, rubber, canvas
    "quilt": "111419 191e26 232a35 2e3644 3b4455 4b5568 5f6a7e 778296",
    "olive": "1b1e11 2a2f1a 3a4124 4b5430 5e683d 74804d 8d995f a5b174",
    "scarf": "391f07 59330c 7c4c12 9f6819 bf8424 d9a134 ebbd55 f6d887",
    "cap": "1c120d 2c1d15 3f2a1e 533828 694830 805a3c 9a6f4c b4875f",
    "brass": "43201a 693a20 91592a ba8236 ddab49 f5d06d ffeca4 fffbe2",
    "amber": "2a1405 4a2508 6f3b0c 965612 bb7520 d99636 eeba5c f9dc94",
    "rubber": "09090b 131316 1d1d21 28282d 35353b 45454c 5a5a62 72727b",
    "canvas": "29251a 3e3827 554d36 6d6446 867c58 a0966d b9b085 d0c89f",
    "wool_gray": "25252a 37373d 4b4b52 606068 76767e 8d8d94 a5a5ab bdbdc2",
    "skin_dark": "3a2418 553424 70452f 8a573a 9f6a48 b27e5a c49270 d4a787",
}

KEYS = ["01234567", "abcdefgh", "ABCDEFGH", "stuvwxyz", "STUVWXYZ", "ijklmnop", "IJKLMNOP"]


def tones(name):
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in RAMPS[name].split()]


TONES = {k: tones(k) for k in RAMPS}


def col(ramp, i):
    t = TONES[ramp]
    return t[int(max(0, min(7, round(i))))]


# ---------------------------------------------------------------------------------------------------------- model
class Box:
    """UV layout of one model box (ModelPart.Cube): top, bottom and the side band west|front|east|back."""

    def __init__(self, u, v, w, h, d):
        self.u, self.v, self.w, self.h, self.d = u, v, w, h, d

    @property
    def band(self):  # x, y, width, height of the side band
        return (self.u, self.v + self.d, 2 * self.w + 2 * self.d, self.h)

    def face(self, name):
        u, v, w, h, d = self.u, self.v, self.w, self.h, self.d
        return {
            "top": (u + d, v, w, d),
            "bottom": (u + d + w, v, w, d),
            "west": (u, v + d, d, h),
            "front": (u + d, v + d, w, h),
            "east": (u + d + w, v + d, d, h),
            "back": (u + 2 * d + w, v + d, w, h),
        }[name]

    def band_x(self, face):
        """Where a face starts inside the band."""
        return {"west": 0, "front": self.d, "east": self.d + self.w, "back": 2 * self.d + self.w}[face]


HEAD = Box(0, 0, 8, 10, 8)
HAT = Box(32, 0, 8, 10, 8)
RIM = Box(30, 47, 16, 16, 1)
BODY = Box(16, 20, 8, 12, 6)
JACKET = Box(0, 38, 8, 20, 6)
ARM = Box(44, 22, 4, 8, 4)
BAR = Box(40, 38, 8, 4, 4)
LEG = Box(0, 22, 4, 12, 4)
ZARM = Box(44, 22, 4, 12, 4)  # zombie villager arms


class Skin:
    """A 64x64 RGBA texture with helpers that paint in the coordinates of a box band or face."""

    def __init__(self):
        self.a = np.zeros((S, S, 4), np.uint8)

    def px(self, x, y, c, alpha=255):
        if 0 <= x < S and 0 <= y < S:
            self.a[y, x, :3] = c
            self.a[y, x, 3] = alpha

    def clear(self, x, y):
        if 0 <= x < S and 0 <= y < S:
            self.a[y, x] = 0

    def get(self, x, y):
        return self.a[y, x]

    def tones(self, x0, y0, t, ramp):
        """Paint an int array of tone indices; -1 leaves a pixel alone, -2 clears it."""
        h, w = t.shape
        for y in range(h):
            for x in range(w):
                v = t[y, x]
                if v == -2:
                    self.clear(x0 + x, y0 + y)
                elif v >= 0:
                    self.px(x0 + x, y0 + y, col(ramp, v))

    def stamp(self, x0, y0, rows, pal):
        """Hand-drawn detail: rows of characters, pal maps a character to (ramp, tone), None (clear) or '.' skip."""
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "." or ch == " ":
                    continue
                p = pal[ch]
                if p is None:
                    self.clear(x0 + x, y0 + y)
                else:
                    self.px(x0 + x, y0 + y, col(*p))

    def image(self):
        return Image.fromarray(self.a, "RGBA")


def band_put(skin, box, bx, by, c):
    """Pixel in band coordinates; bx wraps around the box."""
    x, y, w, h = box.band
    if 0 <= by < h:
        skin.px(x + bx % w, y + by, c)


def band_clear(skin, box, bx, by):
    x, y, w, h = box.band
    if 0 <= by < h:
        skin.clear(x + bx % w, y + by)


def band_get(skin, box, bx, by):
    x, y, w, h = box.band
    return skin.get(x + bx % w, y + by)


def face_put(skin, box, face, fx, fy, c):
    x, y, w, h = box.face(face)
    if 0 <= fx < w and 0 <= fy < h:
        skin.px(x + fx, y + fy, c)


def face_clear(skin, box, face, fx, fy):
    x, y, w, h = box.face(face)
    if 0 <= fx < w and 0 <= fy < h:
        skin.clear(x + fx, y + fy)


# ---------------------------------------------------------------------------------------------------------- materials
def smooth_noise(w, h, rng, scale=3.0):
    """Low frequency noise in -1..1 (bilinear upsampled random grid), for calm large-scale variation."""
    gw, gh = int(w / scale) + 2, int(h / scale) + 2
    g = rng.random((gh, gw)) * 2 - 1
    out = np.zeros((h, w))
    for y in range(h):
        for x in range(w):
            fx, fy = x / scale, y / scale
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            a = g[y0, x0] * (1 - tx) + g[y0, x0 + 1] * tx
            b = g[y0 + 1, x0] * (1 - tx) + g[y0 + 1, x0 + 1] * tx
            out[y, x] = a * (1 - ty) + b * ty
    return out


def mat_leather(w, h, rng, base=4.0, wear=0.0):
    """Suede: a soft cloudy variation and the nap of the hide (sparse lighter and darker specks at low contrast);
    wear lightens a few rubbed patches."""
    t = base + smooth_noise(w, h, rng, 4.0) * 0.3
    r = rng.random((h, w))
    t[r < 0.035] -= 1
    t[r > 0.965] += 1
    if wear:
        t += np.clip(smooth_noise(w, h, rng, 3.0) - 0.4, 0, 1) * wear * 1.6
    return np.round(t).astype(int)


def mat_tufts(w, h, rng, base=4.0, contrast=1.0, step=2, jitter=1):
    """Fur in tufts lying downwards on a staggered grid: each tuft lit along its body, a dark shadow under its tip."""
    t = base + smooth_noise(w, h, rng, 4.0) * 0.25
    for gy in range(-4, h + 4, 3):
        shift = (gy // 3) % 2
        for gx in range(-2 + shift, w + 2, step):
            x = gx + int(rng.integers(-jitter, jitter + 1))
            y = gy + int(rng.integers(0, 2))
            n = int(rng.integers(2, 4))
            for k, d in enumerate([0.6] + [1.0] * (n - 1) + [-1.0]):
                if 0 <= x < w and 0 <= y + k < h:
                    t[y + k, x] = base + d * contrast
    return np.round(t).astype(int)


def folds(skin, box, creases, ramp, dark=3, light=5):
    """Folds of a heavy coat: short dark creases of uneven length, each with one lit pixel above it (even spacing and
    long lines turn a coat into planks)."""
    for c, top, length in creases:
        band_put(skin, box, c, top - 1, col(ramp, light))
        for by in range(top, top + length):
            band_put(skin, box, c, by, col(ramp, dark))


def gradient(t, top=0.4, bottom=-0.4):
    """Light from above: a garment is a little lighter at the shoulders and darker towards the hem."""
    h = t.shape[0]
    ramp = np.linspace(top, bottom, h)[:, None]
    return np.round(t + ramp).astype(int)


def mat_fleece(w, h, rng, base=5.0):
    """Curly sheep fleece: small light curls with a shadow under them on a mid tone."""
    t = np.full((h, w), base, float)
    for y in range(h):
        for x in range(w):
            k = (x * 2 + y * 3 + (y // 2) * 5) % 4
            if k == 0:
                t[y, x] += 1
            elif k == 2:
                t[y, x] -= 1
    t += (rng.random((h, w)) < 0.12) * rng.choice([-1, 1], (h, w))
    return np.round(t).astype(int)


def mat_fur(w, h, rng, base=4.0, contrast=1.0, density=0.11):
    """Fur lying downwards: an even pile with a few short vertical strokes, lighter ones more than darker ones."""
    t = base + smooth_noise(w, h, rng, 4.0) * 0.3
    for _ in range(int(w * h * density / 2.5)):
        x, y = int(rng.integers(0, w)), int(rng.integers(-1, h))
        d = (1 if rng.random() < 0.65 else -1) * contrast
        n = int(rng.integers(2, 4))
        for k in range(n):
            if 0 <= y + k < h:
                t[y + k, x] += d * (1.0 if k < n - 1 else 0.6)
    return np.round(t).astype(int)


def mat_felt(w, h, rng, base=4.0):
    """Felt: soft matte mottling, almost flat."""
    t = base + smooth_noise(w, h, rng, 2.0) * 0.55 + (rng.random((h, w)) - 0.5) * 0.5
    return np.round(t).astype(int)


def mat_knit(w, h, base=4.0, phase=0):
    """Stockinette knit: chains of V stitches, two pixels wide."""
    t = np.zeros((h, w), int)
    for y in range(h):
        for x in range(w):
            p = (x + phase) % 2
            t[y, x] = base + (1 if (p == 0) == (y % 2 == 0) else 0) - (1 if (x + phase) % 4 == 3 and y % 2 else 0)
    return t


def mat_quilt(w, h, rng, base=4.0, pitch=4, vertical=True, offset=0):
    """Quilted cotton jacket: puffy channels, lit in the middle, with a stitched seam between them."""
    t = np.zeros((h, w), float)
    for y in range(h):
        for x in range(w):
            a = (x if vertical else y) + offset
            b = y if vertical else x
            k = a % pitch
            if k == 0:
                t[y, x] = base - 1.4 - (0.6 if b % 2 else 0)  # seam with stitches
            elif k == pitch // 2:
                t[y, x] = base + 0.7
            else:
                t[y, x] = base
    t += smooth_noise(w, h, rng, 4.0) * 0.3
    return np.round(t).astype(int)


# ---------------------------------------------------------------------------------------------------------- shared parts
def coat_band(skin, box, mat, ramp, shade_bottom=True):
    """Fill a whole box band with a material; the lowest row a step darker (the hem turns under)."""
    x, y, w, h = box.band
    t = mat(w, h)
    if shade_bottom:
        t[-1] -= 1
    skin.tones(x, y, t, ramp)


def fill_face(skin, box, face, t, ramp):
    x, y, w, h = box.face(face)
    skin.tones(x, y, t[:h, :w], ramp)


def hline(skin, box, by, ramp, t, x0=0, x1=None):
    """A band row (belt, ornament line) all around or between band columns."""
    w = box.band[2]
    for bx in range(x0, w if x1 is None else x1):
        band_put(skin, box, bx, by, col(ramp, t[bx % len(t)] if isinstance(t, (list, tuple)) else t))


def mittens(skin, bar, ramp_sleeve, sleeve_t, cuff, mitt, zombie=False):
    """Crossed forearms: sleeves from both sides, cuffs, two mittens meeting in the middle (bar front, top, bottom)."""
    # front face 8x4: s c m m m m c s (the two mittens side by side read as hands, not as a tie)
    fx, fy, fw, fh = bar.face("front")
    for y in range(fh):
        for x in range(fw):
            if x in (0, 7):
                skin.px(fx + x, fy + y, col(ramp_sleeve, sleeve_t[y, x]))
            elif x in (1, 6):
                skin.px(fx + x, fy + y, col(*cuff(x, y)))
            else:
                skin.px(fx + x, fy + y, col(*mitt(x, y)))
    for face in ("top", "bottom"):
        x0, y0, w, h = bar.face(face)
        for y in range(h):
            for x in range(w):
                if x in (0, 7):
                    skin.px(x0 + x, y0 + y, col(ramp_sleeve, sleeve_t[min(y, fh - 1), x] + (1 if face == "top" else -1)))
                elif x in (1, 6):
                    skin.px(x0 + x, y0 + y, col(*cuff(x, y)))
                else:
                    skin.px(x0 + x, y0 + y, col(*mitt(x, y)))
    # back and ends: sleeve colour, they hide against the body and the arms
    for face in ("back", "west", "east"):
        x0, y0, w, h = bar.face(face)
        for y in range(h):
            for x in range(w):
                skin.px(x0 + x, y0 + y, col(ramp_sleeve, sleeve_t[min(y, fh - 1), min(x, fw - 1)] - 1))


def boots(skin, leg, top_row, mat_t, ramp, sole_ramp, sole_t=1, cuff_t=None, snow=True):
    """Lower leg: boots from top_row down, a darker sole row, a lighter cuff on top, a dusting of snow at the toes."""
    x, y, w, h = leg.band
    for by in range(top_row, h):
        for bx in range(w):
            t = mat_t[by, bx]
            if cuff_t is not None and by == top_row:
                t = cuff_t
            band_put(skin, leg, bx, by, col(ramp, t))
    for bx in range(w):
        band_put(skin, leg, bx, h - 1, col(sole_ramp, sole_t + (1 if bx % 4 in (1, 2) else 0)))
    bx0, by0, bw, bh = leg.face("bottom")
    for yy in range(bh):
        for xx in range(bw):
            skin.px(bx0 + xx, by0 + yy, col(sole_ramp, sole_t))
    if snow:
        fx = leg.band_x("front")
        for k in (0, 2):
            band_put(skin, leg, fx + k + 1, h - 2, col("ruff", 6))


def trousers(skin, leg, rows, ramp, rng, base=2.5):
    x, y, w, h = leg.band
    t = mat_felt(w, rows, rng, base)
    skin.tones(x, y, t, ramp)
    tx, ty, tw, th = leg.face("top")
    skin.tones(tx, ty, np.full((th, tw), int(base)), ramp)


def patch(skin, box, bx0, by0, w, h, ramp, rng, stitches=True):
    """A sewn-on patch of another cloth, with light stitches at its corners."""
    for by in range(h):
        for bx in range(w):
            t = 4 + (1 if by == 0 else 0) - (1 if by == h - 1 else 0) + (1 if rng.random() < 0.15 else 0)
            band_put(skin, box, bx0 + bx, by0 + by, col(ramp, t))
    if stitches:
        for bx, by in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
            band_put(skin, box, bx0 + bx, by0 + by, col("canvas", 7))


def cuff_rows(skin, arm, by0, ramp, t):
    """Zombie arms: a cuff band near the end of the sleeve."""
    x, y, w, h = arm.band
    for by in range(by0, by0 + 2):
        for bx in range(w):
            band_put(skin, arm, bx, by, col(ramp, t[by % t.shape[0], bx % t.shape[1]]))


# ---------------------------------------------------------------------------------------------------------- headwear
def ear_flaps(skin, hat, ramp, mat_t, rows=range(3, 9), edge=None, ties=None):
    """Flaps hanging over the ears on both sides, rounded at the bottom, wrapping one pixel onto the front face."""
    last = rows[-1]
    for by in rows:
        for bx in list(range(2, 8)) + list(range(16, 22)):  # front six columns of west (2..7) and east (16..21)
            if by == last and bx in (2, 21):
                continue
            band_put(skin, hat, bx, by, col(ramp, mat_t[by, bx]))
        for bx in (8, 15):  # the flaps seen from the front: one column at each cheek
            if by >= 4:
                band_put(skin, hat, bx, by, col(ramp, mat_t[by, bx] - 1))
    if edge:
        for by in rows:
            band_put(skin, hat, 7, by, col(*edge))
            band_put(skin, hat, 16, by, col(*edge))
    if ties:
        band_put(skin, hat, 5, last + 1, col(*ties))
        band_put(skin, hat, 18, last + 1, col(*ties))


def hat_top(skin, hat, t, ramp):
    x, y, w, h = hat.face("top")
    skin.tones(x, y, t[:h, :w], ramp)


# ---------------------------------------------------------------------------------------------------------- types
def ushanka(skin, rng, ramp="rabbit", crown="cap", ties=("cap", 1)):
    """Ushanka with the flaps down: a darker fur crown band, the folded front flap light across the forehead with a
    shadow line above it, flaps over the ears with a lit edge, a back flap to the nape, a leather crown on top."""
    H = HAT
    hw = H.band[2]
    fur = mat_tufts(hw, 10, rng, 3.7, 0.9)
    for bx in range(hw):  # crown band round the head, lit along its top
        for by in range(3):
            band_put(skin, H, bx, by, col(ramp, fur[by, bx] + (1 if by == 0 else 0)))
    flap_t = mat_tufts(8, 4, rng, 5.2, 0.8)
    for bx in range(8, 16):  # the folded-up front flap, a shadow line where it meets the crown
        band_put(skin, H, bx, 0, col(ramp, 3))
        for by in range(1, 4):
            band_put(skin, H, bx, by, col(ramp, flap_t[by, bx - 8] + (1 if by == 3 and bx % 2 == 0 else 0)))
    for bx in range(24, 32):  # back flap down to the nape, tips at its edge
        for by in range(3, 7):
            band_put(skin, H, bx, by, col(ramp, fur[by, bx] + 1 + (1 if by == 6 and bx % 2 else 0)))
    for bx in list(range(0, 2)) + list(range(22, 24)):
        for by in range(3, 6):
            band_put(skin, H, bx, by, col(ramp, fur[by, bx]))
    flap = fur + 1
    ear_flaps(skin, H, ramp, flap, edge=(ramp, 6), ties=ties)
    for bx in list(range(3, 7)) + list(range(17, 21)):  # lit lower edge of the flaps
        band_put(skin, H, bx, 8, col(ramp, 6 if bx % 2 else 5))
    top = mat_tufts(8, 8, rng, 4.2, 0.8)
    top[7, :] = 5  # the front flap seen from above
    top[3, 1:7] -= 1  # seam of the crown
    hat_top(skin, H, top, ramp)


def taiga(skin, rng, zombie=False):
    """Taiga: tan sheepskin coat (тулуп) with the cream fleece out at the collar and the hem, a red sash knotted at the
    side, a dark fur ushanka with the flaps down, red knitted mittens and grey felt boots (валенки)."""
    arm = ZARM if zombie else ARM
    for box in (BODY, JACKET):
        x, y, w, h = box.band
        skin.tones(x, y, gradient(mat_leather(w, h, rng, 4.3, wear=0.5).astype(float)), "suede")
    J = JACKET
    W = J.band[2]
    fx = J.band_x("front")
    fleece = mat_fleece(W, 20, rng, 5.0)
    # shawl collar round the neck, deeper at the back, a shallow V at the chest, a shadow under it
    for bx in range(W):
        depth = 3 if bx >= J.band_x("back") else 2
        for by in range(depth):
            band_put(skin, J, bx, by, col("fleece", fleece[by, bx] - (1 if by == depth - 1 else 0)))
        if not (fx + 2 <= bx < fx + 6):
            band_put(skin, J, bx, depth, col("suede", 3))
    for by, cols in ((2, range(2, 6)), (3, range(3, 5))):
        for c in cols:
            band_put(skin, J, fx + c, by, col("fleece", fleece[by, fx + c] - 1))
    for c in (2, 5):
        band_put(skin, J, fx + c, 3, col("suede", 3))
    # the overlapping edge of the coat: a lit edge and a dark line beside it
    for by in range(4, 18):
        band_put(skin, J, fx + 3, by, col("suede", 5))
        band_put(skin, J, fx + 4, by, col("suede", 2))
    # side seams, the back seam with its vent, two soft folds on the skirt
    for face in ("west", "east"):
        for by in range(4, 18):
            band_put(skin, J, J.band_x(face) + 3, by, col("suede", 3))
    for by in range(12, 18):
        band_put(skin, J, J.band_x("back") + 4, by, col("suede", 2))
        band_put(skin, J, J.band_x("back") + 3, by, col("suede", 5))
    folds(skin, J, ((fx + 1, 15, 3), (fx + 6, 13, 2), (J.band_x("back") + 2, 14, 3), (J.band_x("back") + 6, 15, 2),
                    (J.band_x("west") + 1, 15, 2), (J.band_x("east") + 4, 14, 3)), "suede")
    for face in ("west", "east"):  # decorative stitching beside the side seams
        for by in range(4, 17, 2):
            band_put(skin, J, J.band_x(face) + 2, by, col("suede", 6))
    # slanted pocket welts
    for c, by in ((0, 15), (1, 15), (2, 14), (5, 14), (6, 15), (7, 15)):
        band_put(skin, J, fx + c, by, col("suede", 1))
        band_put(skin, J, fx + c, by + 1, col("suede", 5))
    # hem: fleece turned out
    for bx in range(W):
        band_put(skin, J, bx, 18, col("fleece", fleece[18, bx]))
        band_put(skin, J, bx, 19, col("fleece", fleece[19, bx] - 1))
    # red sash round the waist, knotted on the left hip, the ends hanging down the side
    for bx in range(W):
        band_put(skin, J, bx, 10, col("sash", 4 if bx % 4 else 5))
        band_put(skin, J, bx, 11, col("sash", 3 if bx % 4 != 2 else 2))
    k = J.band_x("west") + 3
    skin.stamp(J.band[0] + k, J.band[1] + 9, [
        ".bc.",
        "bdeb",
        "acba",
        ".bc.",
        ".cb.",
        ".bc.",
        ".ff.",
    ], {"a": ("sash", 1), "b": ("sash", 3), "c": ("sash", 4), "d": ("sash", 5), "e": ("sash", 6), "f": ("fleece", 6)})
    # sleeves: suede, lit at the shoulder, lining at the opening
    x, y, w, h = arm.band
    skin.tones(x, y, gradient(mat_leather(w, h, rng, 4.1, wear=0.4).astype(float), 0.6, -0.3), "suede")
    fill_face(skin, arm, "top", np.full((4, 4), 5), "suede")
    fill_face(skin, arm, "bottom", mat_fleece(4, 4, rng, 5), "fleece")
    if zombie:
        cuff_rows(skin, arm, 9, "fleece", fleece)
    else:
        mittens(skin, BAR, "suede", mat_leather(8, 4, rng, 4.0), lambda x, y: ("fleece", 4 + (y == 0)),
                lambda x, y: ("sash", (3 if (x + y) % 2 else 2) + (1 if y == 0 else 0)))
    ushanka(skin, rng)
    trousers(skin, LEG, 5, "felt_dark", rng)
    boots(skin, LEG, 5, mat_felt(16, 12, rng, 4.4), "felt", "felt_dark", 2, cuff_t=6)


def ornament(skin, box, by0, w):
    """The northern hem: a white line, a blue line, a red band with a white zigzag, a blue line."""
    for bx in range(w):
        band_put(skin, box, bx, by0, col("ruff", 6))
        band_put(skin, box, bx, by0 + 1, col("orn_blue", 3 + (bx % 2)))
        for k in range(3):
            zig = (bx % 4 == 0 and k == 0) or (bx % 4 in (1, 3) and k == 1) or (bx % 4 == 2 and k == 2)
            band_put(skin, box, bx, by0 + 2 + k, col("ruff", 7) if zig else col("orn_red", 4 - (k == 2)))
        band_put(skin, box, bx, by0 + 5, col("orn_blue", 3))


def tundra(skin, rng, zombie=False):
    """Tundra: pale reindeer parka worn over the head (малица) with a thick white ruff round the face, a red, blue and
    white ornament above a white fur hem, a belt with a bone-handled knife, fur mittens and striped fur boots."""
    arm = ZARM if zombie else ARM
    J = JACKET
    W = J.band[2]
    fx = J.band_x("front")
    for box in (BODY, JACKET):
        x, y, w, h = box.band
        t = mat_tufts(w, h, rng, 4.2, 0.7).astype(float)
        f = box.band_x("front")
        t[:, f + 2:f + box.w - 2] += 1  # the lighter belly of the hide down the front
        b = box.band_x("back")
        t[:, b + 2:b + box.w - 2] -= 1  # darker back stripe
        skin.tones(x, y, gradient(t, 0.3, -0.3), "deer")
    for bx in range(W):  # shadow of the hood at the neck, a dotted yoke over the shoulders
        band_put(skin, J, bx, 0, col("deer", 2))
        band_put(skin, J, bx, 3, col("ruff", 6) if bx % 2 else col("orn_red", 4))
        band_put(skin, J, bx, 4, col("deer", 3))
    # belt with a bone buckle; knife with a bone handle on the right hip
    for bx in range(W):
        band_put(skin, J, bx, 11, col("cap", 2 if bx % 3 else 1))
    skin.stamp(J.band[0] + fx + 1, J.band[1] + 10, ["ab", "bc", "ab"], {"a": ("ruff", 4), "b": ("ruff", 6), "c": ("ruff", 2)})
    ex = J.band_x("east")
    skin.stamp(J.band[0] + ex + 2, J.band[1] + 10, ["ab", "bc", "de", "de", "ed", ".e"],
               {"a": ("ruff", 7), "b": ("ruff", 5), "c": ("ruff", 3), "d": ("cap", 3), "e": ("cap", 2)})
    ornament(skin, J, 13, W)
    ruff = mat_fur(W, 20, rng, 5.3, 0.7)
    for bx in range(W):
        if bx % 3 != 1:
            band_put(skin, J, bx, 19, col("ruff", ruff[19, bx]))
        else:
            band_clear(skin, J, bx, 19)
    # sleeves of fur, ornament cuffs, white fur mittens
    x, y, w, h = arm.band
    skin.tones(x, y, gradient(mat_tufts(w, h, rng, 4.0, 0.9).astype(float), 0.5, -0.3), "deer")
    for bx in range(w):
        band_put(skin, arm, bx, 0, col("ruff", 6) if bx % 2 else col("orn_red", 4))
    fill_face(skin, arm, "top", np.full((4, 4), 5), "deer")
    fill_face(skin, arm, "bottom", np.full((4, 4), 5), "ruff")
    if zombie:
        for bx in range(w):
            band_put(skin, arm, bx, 8, col("ruff", 6))
            band_put(skin, arm, bx, 9, col("orn_red", 4 + bx % 2))
    else:
        mittens(skin, BAR, "deer", mat_fur(8, 4, rng, 4.0, 0.8),
                lambda x, y: ("orn_red", 4) if y in (1, 2) else ("ruff", 6),
                lambda x, y: ("ruff", 5 + (1 if (x + y) % 3 == 0 else 0) - (1 if y == 3 else 0)))
    # the hood: deer fur, a white ruff ringing the face, a seam down the back
    H = HAT
    hw = H.band[2]
    hood = gradient(mat_tufts(hw, 10, rng, 4.0, 0.9).astype(float), 0.5, -0.2)
    for bx in range(hw):
        for by in range(10):
            if not (8 <= bx < 16 and by >= 3):
                band_put(skin, H, bx, by, col("deer", hood[by, bx]))
    ruff_t = mat_tufts(hw, 10, rng, 5.5, 1.1, step=2)
    for bx in range(6, 18):
        for by in range(10):
            side = bx < 8 or bx >= 16
            if not side and 3 <= by and 10 <= bx <= 13:
                continue
            band_put(skin, H, bx, by, col("ruff", ruff_t[by, bx] - (1 if side else 0) + (1 if by == 0 else 0)))
    for bx in range(8, 16):  # the ruff's inner edge casts a shadow on its lower row
        band_put(skin, H, bx, 2, col("ruff", 4))
    for by in range(10):
        band_put(skin, H, 28, by, col("deer", 2))
    top = mat_fur(8, 8, rng, 4.2, 0.8)
    top[:, 3] -= 1
    top[6:, :] = 6  # the ruff seen from above at the front
    hat_top(skin, H, top, "deer")
    tx, ty, _, _ = H.face("top")
    for x in range(8):
        skin.px(tx + x, ty + 6, col("ruff", 5))
        skin.px(tx + x, ty + 7, col("ruff", 6))
    # legs: fur trousers, boots of vertical strips with a red and white garter
    x, y, w, h = LEG.band
    skin.tones(x, y, mat_fur(w, 5, rng, 2.8, 0.6), "deer_dark")
    strips = np.zeros((12, 16), int)
    for bx in range(16):
        for by in range(12):
            strips[by, bx] = (5 if bx % 4 in (0, 1) else 3) + (1 if (by + bx) % 5 == 0 else 0)
    boots(skin, LEG, 5, strips, "deer", "cap", 1, snow=True)
    for bx in range(16):
        band_put(skin, LEG, bx, 5, col("orn_red" if bx % 2 else "ruff", 4 if bx % 2 else 6))


def settler(skin, rng, zombie=False):
    """Settler: dark quilted jacket (ватник) worn thin and patched, a thick mustard scarf, a leather flap cap with
    brass goggles on the forehead, canvas work mittens, felt boots in black rubber galoshes."""
    arm = ZARM if zombie else ARM
    J = JACKET
    W = J.band[2]
    fx = J.band_x("front")
    for box in (BODY, JACKET):
        x, y, w, h = box.band
        t = mat_quilt(w, h, rng, 3.6, 3, False, offset=1).astype(float)
        t[-2:] -= 0.8  # soot and wear at the hem
        skin.tones(x, y, gradient(t, 0.3, -0.3), "quilt")
    # closure with buttons (the badge spot left plain)
    for by in range(4, 20):
        band_put(skin, J, fx + 3, by, col("quilt", 1))
    for by in (6, 15, 18):
        band_put(skin, J, fx + 4, by, col("rubber", 1))
        band_put(skin, J, fx + 4, by - 1, col("rubber", 4))
    # belt with a brass buckle
    for bx in range(W):
        band_put(skin, J, bx, 11, col("cap", 2 if bx % 4 else 1))
    skin.stamp(J.band[0] + fx + 2, J.band[1] + 10, ["ab", "b.", "ab"], {"a": ("brass", 5), "b": ("brass", 3)})
    patch(skin, J, fx + 5, 15, 3, 3, "olive", rng)
    patch(skin, J, J.band_x("back") + 1, 5, 3, 3, "suede", rng)
    # the scarf: four rows wound round the neck, knotted at the left, one end hanging with a fringe
    scarf = mat_knit(W, 20, 4.0)
    for bx in range(W):
        for by in range(4):
            band_put(skin, J, bx, by, col("scarf", scarf[by, bx] + (1 if by == 0 else 0) - (1 if by == 3 else 0)))
        band_put(skin, J, bx, 4, col("quilt", 1))
    skin.stamp(J.band[0] + fx - 1, J.band[1] + 2, [
        "abb",
        "bcb",
        "bba",
        "ab.",
        "ba.",
        "ab.",
        "ba.",
        "ab.",
        "ba.",
        "ab.",
        "dd.",
        "d.d",
    ], {"a": ("scarf", 3), "b": ("scarf", 5), "c": ("scarf", 6), "d": ("scarf", 6)})
    # sleeves quilted across, an olive elbow patch; mittens of canvas with knitted cuffs
    x, y, w, h = arm.band
    skin.tones(x, y, gradient(mat_quilt(w, h, rng, 3.6, 4, False).astype(float), 0.5, -0.2), "quilt")
    patch(skin, arm, 1, 3, 2, 2, "olive", rng, stitches=False)
    fill_face(skin, arm, "top", np.full((4, 4), 4), "quilt")
    fill_face(skin, arm, "bottom", np.full((4, 4), 3), "wool_gray")
    if zombie:
        for bx in range(w):
            band_put(skin, arm, bx, 9, col("wool_gray", 4 + bx % 2))
    else:
        mittens(skin, BAR, "quilt", mat_quilt(8, 4, rng, 3.6, 4, False), lambda x, y: ("wool_gray", 4 + (x + y) % 2),
                lambda x, y: ("canvas", 4 + (1 if y == 0 else 0) - (1 if (x == 3 and y == 2) else 0)))
    # leather flap cap with a fleece edge, goggles strapped on the forehead
    H = HAT
    hw = H.band[2]
    cap = mat_leather(hw, 10, rng, 4.2)
    for bx in range(hw):
        for by in range(3):
            band_put(skin, H, bx, by, col("cap", cap[by, bx] + (1 if by == 0 else 0)))
    for bx in range(24, 32):
        for by in range(3, 7):
            band_put(skin, H, bx, by, col("cap", cap[by, bx]))
        band_put(skin, H, bx, 6, col("fleece", 5))
    for bx in list(range(0, 2)) + list(range(22, 24)):
        for by in range(3, 6):
            band_put(skin, H, bx, by, col("cap", cap[by, bx] - 1))
    ear_flaps(skin, H, "cap", cap, edge=("fleece", 5), ties=("cap", 1))
    for bx in list(range(2, 8)) + list(range(16, 22)):
        band_put(skin, H, bx, 8, col("fleece", 4))
    for bx in range(hw):  # goggle strap round the cap
        band_put(skin, H, bx, 2, col("rubber", 3 if bx % 2 else 2))
    skin.stamp(H.band[0] + 8, H.band[1] + 1, [
        ".ab..ba.",
        "acdaadca",
        "bccbbccb",
    ], {"a": ("brass", 6), "b": ("brass", 4), "c": ("amber", 4), "d": ("amber", 7)})
    top = mat_leather(8, 8, rng, 3.8)
    top[3, :] -= 1
    top[:, 3] -= 1
    top[3, 3] = 6
    hat_top(skin, H, top, "cap")
    # legs: quilted trousers, felt boots in rubber galoshes
    x, y, w, h = LEG.band
    skin.tones(x, y, mat_quilt(w, 5, rng, 2.8, 4, True), "quilt")
    boots(skin, LEG, 5, mat_felt(16, 12, rng, 3.6), "felt_dark", "rubber", 2, cuff_t=5, snow=True)
    for bx in range(16):
        band_put(skin, LEG, bx, 10, col("rubber", 5 if bx % 4 == 1 else 3))
        band_put(skin, LEG, bx, 11, col("rubber", 2))


TYPES = {"taiga": taiga, "tundra": tundra, "settler": settler}


# ---------------------------------------------------------------------------------------------------------- professions
# A profession layer is drawn over the type layer: it adds what names the trade and leaves the warm coat around it.
# Front of the coat seen past the crossed arms: rows 0-3 (chest) and 10-19 (waist and skirt); the arms hide 4-9.
# Face rows on the head front: 5 brow, 6 eyes, 7-9 cheeks and nose.

PROF_RAMPS = {
    "black_leather": "0e0c0c 1a1616 272120 352d2b 453b37 574b45 6b5d55 817067",
    "canvas_white": "4d4a44 6e6a62 8f8a80 aba59a c4bfb3 d8d4c8 e8e5db f6f4ee",
    "iron": "1f2226 33373d 4a4f57 646a73 7f868f 9aa1a9 b6bcc3 d3d8dd",
    "smoked": "0b1210 132019 1c2f24 274031 345340 456a52 5d8569 7aa185",
    "purple": "1e0e2a 321545 4a1f63 642b80 7f3b9c 9a52b5 b672cb d39be0",
    "ochre": "3b2a10 5a4119 7a5a22 9a742d b48d3b cba652 dfbf70 eed893",
    "oilskin": "3a2a06 5e440a 86630e ad8314 cfa21f e8bf38 f5d861 fdec97",
    "carrot": "4a1b06 74300b 9f470f c76216 e47f22 f39e3d fbbd63 ffdb94",
    "leaf": "12240f 1f3d18 2f5a22 437a2e 5f9c3e 86bd56 b4dc80 dff5b8",
    "paper": "4f473a 726753 958a72 b5ab91 cec5ab e2dbc4 f0ebd9 fbf8ee",
    "wheat": "4a3a12 6e571b 927426 b39235 cdac48 e0c463 eed985 f8ecb3",
    "cod": "3a2c22 574234 765c49 94765d ae8f73 c6a88c d9c0a7 eadacb",
    "book_red": "2a0a0c 4a1014 6e171c 922126 b02f30 c9473f dc6a5a ec9a87",
    "white_wool": "5a5853 7d7a73 a09c93 bfbbb1 d6d2c8 e7e4dc f3f1eb fdfcf8",
    "green_knit": "102012 1a3420 254a2c 316138 3f7a46 549358 70ad6f 93c78d",
    "hiviz": "4a1a04 772a06 a33f0a cb5811 e8731d f6923a fcb466 ffd59e",
    "hardhat": "4a3504 735208 9c720c c4930f e2b11c f2c93e fadd6e fdeea6",
    "ie_green": "0f1a10 18291a 223a25 2d4d30 3a603d 4c754e 628b63 7ca27b",
    "glove": "4a1b05 78300a b04a10 d9641a ef822d f8a153 fcc282 ffe0b8",
    "copper": "451a1a 6e2b22 9a422b c4603a e48858 f8b484 ffe0be fff8ea",
    "magenta": "2c0a22 4a1239 6b1c52 8e2a6c ad3c86 c757a0 dc7dbb ecaad6",
    "fluix": "1b0f33 2c1955 3f2678 54369a 6b4cbb 8768d4 a78ce6 cbb6f4",
    "ink": "0c1022 141b38 1e2850 2a376a 394883 4d5d9b 6676b3 8593cb",
    "ice_blue": "1b3a5e 2a5a86 3f7fae 5ea4d0 86c3e6 b0dcf3 d6eefa f4fbfe",
    "brick": "2e1410 4a2219 6b3322 8c4630 a85a3d c07152 d48d6d e4ae92",
}
for _k, _v in PROF_RAMPS.items():
    RAMPS[_k] = _v
    TONES[_k] = tones(_k)

JF = JACKET.band_x("front")  # 6: first column of the coat front inside the jacket band
JB = JACKET.band_x("back")   # 20
JW = JACKET.band_x("west")   # 0
JE = JACKET.band_x("east")   # 14


def jacket(skin, c, r, color):
    """Pixel on the coat front by front column (0-7) and row (0-19); the body under it gets the same."""
    band_put(skin, JACKET, JF + c, r, color)
    if r < 12:
        band_put(skin, BODY, BODY.band_x("front") + c, r, color)


def jacket_back(skin, c, r, color):
    band_put(skin, JACKET, JB + c, r, color)
    if r < 12:
        band_put(skin, BODY, BODY.band_x("back") + c, r, color)


def jacket_side(skin, face, c, r, color):
    band_put(skin, JACKET, JACKET.band_x(face) + c, r, color)


def apron(skin, rng, ramp, top=2, bottom=19, c0=1, c1=6, base=4.0, straps=True, back_straps=True, wear=0.4):
    """An apron over the coat front: a bib from row top, the skirt to row bottom, a lit top edge, a darker hem and
    side edges, straps over the shoulders crossing on the back."""
    t = gradient(mat_leather(8, 20, rng, base, wear=wear).astype(float), 0.3, -0.3)
    for r in range(top, bottom + 1):
        for c in range(c0, c1 + 1):
            v = t[r, c]
            if r == top:
                v += 1
            if r == bottom or c in (c0, c1):
                v -= 1
            jacket(skin, c, r, col(ramp, v))
    if straps:
        tx, ty, tw, th = JACKET.face("top")
        for y in range(th):
            for c in (c0, c1):
                skin.px(tx + c, ty + y, col(ramp, base))
        for r in range(0, top):
            for c in (c0, c1):
                jacket(skin, c, r, col(ramp, base - 0.5))
        if back_straps:
            for r in range(0, 10):  # an X on the back
                a = min(7, r * 7 // 9)
                jacket_back(skin, a, r, col(ramp, base - 0.5))
                jacket_back(skin, 7 - a, r, col(ramp, base - 0.5))
            for bx in range(JACKET.band[2]):  # the apron strings round the waist
                if not (JF + c0 <= bx <= JF + c1):
                    band_put(skin, JACKET, bx, 10, col(ramp, base - 0.5))


def eye_goggles(skin, lens, frame, strap="black_leather", glint=True):
    """Goggles over the eyes (head rows 5-6 on the hat layer) with a strap round the head."""
    H = HAT
    rows = ["abbaabba", "acdaacda"]
    pal = {"a": (frame, 4), "b": (frame, 6), "c": (lens, 3), "d": (lens, 6 if glint else 3)}
    skin.stamp(H.band[0] + 8, H.band[1] + 5, rows, pal)
    for bx in list(range(0, 8)) + list(range(16, 32)):
        band_put(skin, H, bx, 5, col(strap, 3 if bx % 2 else 2))


def brow_goggles(skin, lens, frame, strap="black_leather"):
    """Goggles pushed up on the forehead (hat rows 1-3) with a strap round the head."""
    H = HAT
    skin.stamp(H.band[0] + 8, H.band[1] + 1, [
        ".ab..ba.",
        "acdaadca",
        "bccbbccb",
    ], {"a": (frame, 6), "b": (frame, 4), "c": (lens, 4), "d": (lens, 7)})
    for bx in list(range(0, 8)) + list(range(16, 32)):
        band_put(skin, H, bx, 2, col(strap, 3 if bx % 2 else 2))


def bar_center(skin, rows, pal, top=None):
    """Something held in the crossed hands: the middle of the forearm bar (front 8x4, columns 1-6)."""
    fx, fy, fw, fh = BAR.face("front")
    skin.stamp(fx, fy, rows, pal)
    if top:
        tx, ty, tw, th = BAR.face("top")
        skin.stamp(tx, ty, top, pal)


def hood_full(skin, rng, ramp, trim, trim_t=5, base=4.0):
    """A full hood (the profession hides the type's headwear): cloth over head, sides and back, a trimmed edge
    framing the face, a point at the back."""
    H = HAT
    hw = H.band[2]
    t = gradient(mat_leather(hw, 10, rng, base).astype(float), 0.5, -0.4)
    for bx in range(hw):
        for by in range(10):
            if 8 <= bx < 16 and by >= 3 and 9 <= bx <= 14:
                continue
            band_put(skin, H, bx, by, col(ramp, t[by, bx]))
    for bx in range(8, 16):
        band_put(skin, H, bx, 2, col(*trim) if not isinstance(trim, str) else col(trim, trim_t))
    for by in range(3, 10):
        for bx in (8, 15):
            band_put(skin, H, bx, by, col(*trim) if not isinstance(trim, str) else col(trim, trim_t - (by % 2)))
    top = mat_leather(8, 8, rng, base + 0.8)
    top[:, 3] -= 1
    hat_top(skin, H, top, ramp)


def armorer(skin, rng):
    """Armourer: smoked welding goggles over the eyes, a heavy scorched leather apron with an iron breastplate and
    rivets, leather gauntlets, a smith's hammer on the hip."""
    eye_goggles(skin, "smoked", "iron")
    apron(skin, rng, "cap", top=1, base=3.2, wear=0.8)
    for r in range(1, 4):  # riveted iron plate over the chest
        for c in range(2, 6):
            jacket(skin, c, r, col("iron", 5 if r == 1 else (4 if c in (2, 3) else 3)))
    for c, r in ((1, 1), (6, 1), (1, 12), (6, 12), (1, 18), (6, 18), (2, 3), (5, 3)):
        jacket(skin, c, r, col("iron", 6))
    for r in range(14, 19):  # scorch marks on the skirt
        if rng.random() < 0.6:
            jacket(skin, 2 + int(rng.integers(0, 4)), r, col("black_leather", 2))
    for bx in range(ARM.band[2]):  # gauntlet cuffs
        for by in (6, 7):
            band_put(skin, ARM, bx, by, col("black_leather", 3 if by == 6 else 2))
    fx, fy, _, _ = BAR.face("front")
    for y in range(4):
        for x in (0, 7):
            skin.px(fx + x, fy + y, col("black_leather", 3))
    # hammer hanging from the apron string on the left hip
    skin.stamp(JACKET.band[0] + JW + 2, JACKET.band[1] + 10, [
        "aaa",
        "bcb",
        ".d.",
        ".d.",
        ".e.",
    ], {"a": ("iron", 5), "b": ("iron", 3), "c": ("iron", 6), "d": ("cap", 4), "e": ("cap", 2)})


def butcher(skin, rng):
    """Butcher: a long off-white apron with blood stains, a red kerchief knotted at the neck, a cleaver on the hip."""
    apron(skin, rng, "canvas_white", top=1, base=4.6, wear=0.2)
    stains = [(2, 13), (3, 13), (3, 14), (5, 16), (5, 17), (4, 17), (2, 18), (6, 11), (1, 15), (4, 2), (5, 2)]
    for c, r in stains:
        jacket(skin, c, r, col("sash", 2 if (c + r) % 3 else 1))
    for c in range(1, 7):  # red kerchief at the neck
        jacket(skin, c, 0, col("sash", 4 if c % 2 else 3))
    jacket(skin, 3, 1, col("sash", 5))
    jacket(skin, 4, 1, col("sash", 3))
    for bx in range(JACKET.band[2]):
        if not (JF <= bx < JF + 8):
            band_put(skin, JACKET, bx, 0, col("sash", 3 if bx % 2 else 4))
    # cleaver on the right hip
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 11, [
        "aab",
        "aab",
        "cab",
        ".d.",
        ".e.",
    ], {"a": ("iron", 6), "b": ("iron", 4), "c": ("iron", 3), "d": ("cap", 4), "e": ("cap", 2)})
    for bx in range(ARM.band[2]):  # rolled-up oversleeves
        band_put(skin, ARM, bx, 6, col("canvas_white", 5))
        band_put(skin, ARM, bx, 7, col("canvas_white", 4))


def cartographer(skin, rng):
    """Cartographer: a gold monocle on a chain, a leather map case across the back with rolled maps sticking out,
    its strap across the chest, a brass compass on the belt."""
    H = HAT
    skin.stamp(H.band[0] + 8 + 4, H.band[1] + 4, [
        ".aa.",
        "abca",
        ".aa.",
        "...d",
        "...d",
    ], {"a": ("brass", 5), "b": ("ice_blue", 6), "c": ("ice_blue", 4), "d": ("brass", 3)})
    # strap from the left shoulder down to the right hip, seen above and below the arms
    for c, r in ((0, 0), (1, 1), (2, 2), (3, 3), (5, 10), (6, 11), (7, 12)):
        jacket(skin, c, r, col("cap", 3))
    for r in range(0, 3):
        jacket_side(skin, "west", 5, r, col("cap", 3))
    # map case on the back, slanting, with paper rolls at the top
    for r in range(1, 15):
        c = 1 + (r * 4) // 14
        jacket_back(skin, c, r, col("cap", 4))
        jacket_back(skin, c + 1, r, col("cap", 5))
        jacket_back(skin, c + 2, r, col("cap", 3))
    for c, r in ((1, 0), (2, 0), (3, 1)):
        jacket_back(skin, c, r, col("paper", 6))
    for c in range(1, 5):
        jacket_back(skin, c, 4, col("brass", 4))
    tx, ty, tw, th = JACKET.face("top")  # the map rolls seen from above
    skin.px(tx + 1, ty + th - 1, col("paper", 7))
    skin.px(tx + 2, ty + th - 1, col("paper", 5))
    # compass on the belt
    jacket(skin, 1, 11, col("brass", 5))
    jacket(skin, 2, 11, col("brass", 4))
    jacket(skin, 1, 12, col("brass", 3))
    jacket(skin, 2, 12, col("sash", 4))
    # a rolled map held in the crossed hands, tied with a red string
    bar_center(skin, [
        ".abccba.",
        ".bcddcb.",
        ".bcedcb.",
        ".abccba.",
    ], {"a": ("paper", 3), "b": ("paper", 5), "c": ("paper", 6), "d": ("paper", 7), "e": ("sash", 4)},
        top=[".abccba.", ".bcddcb.", ".bcddcb.", ".abccba."])


def cleric(skin, rng):
    """Cleric: a purple hood with a gold edge over a white fur lining, a short purple mantle over the shoulders with a
    gold hem, a gold amulet on the chest."""
    hood_full(skin, rng, "purple", ("brass", 5))
    H = HAT
    for by in range(3, 10):  # white fur lining just inside the gold edge
        band_put(skin, H, 9, by, col("white_wool", 6))
        band_put(skin, H, 14, by, col("white_wool", 6))
    for bx in range(9, 15):
        band_put(skin, H, bx, 3, col("white_wool", 6))
    t = gradient(mat_leather(28, 20, rng, 4.0).astype(float), 0.5, -0.2)
    for bx in range(JACKET.band[2]):
        depth = 7 if JB <= bx else 4 if JF <= bx < JF + 8 else 6
        for r in range(depth):
            band_put(skin, JACKET, bx, r, col("purple", t[r, bx]))
        band_put(skin, JACKET, bx, depth, col("brass", 5 if bx % 2 else 4))
    tx, ty, tw, th = JACKET.face("top")
    skin.tones(tx, ty, np.full((th, tw), 5), "purple")
    for c, r, tt in ((3, 2, 5), (4, 2, 5), (3, 3, 6), (4, 3, 4)):  # amulet
        jacket(skin, c, r, col("brass", tt))
    for c in (2, 5):
        jacket(skin, c, 1, col("brass", 4))
    for bx in range(ARM.band[2]):  # mantle over the shoulders
        for by in range(3):
            band_put(skin, ARM, bx, by, col("purple", 4 + (1 if by == 0 else 0)))
        band_put(skin, ARM, bx, 3, col("brass", 5 if bx % 2 else 4))
    fill_face(skin, ARM, "top", np.full((4, 4), 5), "purple")
    skin.stamp(JACKET.band[0] + JB + 2, JACKET.band[1] + 1, [  # gold embroidery on the back of the mantle
        ".ab.",
        "bccb",
        ".ab.",
        "..a.",
    ], {"a": ("brass", 4), "b": ("brass", 5), "c": ("brass", 6)})
    for by in range(0, 10):  # seam and a gold piping down the back of the hood
        band_put(skin, H, 28, by, col("purple", 2))
    for bx in range(24, 32):
        band_put(skin, H, bx, 0, col("purple", 6))


def farmer(skin, rng):
    """Farmer: a broad-brimmed brown felt hat with a band of grey fur and wheat tucked in it, fleece ear warmers under
    the brim, a sacking apron with carrots in its pocket."""
    H = HAT
    hw = H.band[2]
    felt = gradient(mat_felt(hw, 10, rng, 4.0).astype(float), 0.6, -0.3)
    fur = mat_tufts(hw, 10, rng, 4.6, 0.8)
    for bx in range(hw):
        for by in range(2):
            band_put(skin, H, bx, by, col("cap", felt[by, bx] + (1 if by == 0 else 0)))
        band_put(skin, H, bx, 2, col("rabbit", fur[2, bx]))  # fur band round the crown
        band_put(skin, H, bx, 3, col("rabbit", fur[3, bx] - 1))
    for bx, by, tt in ((17, 1, 6), (18, 0, 7), (18, 1, 6), (19, 1, 5), (20, 0, 6), (17, 0, 5)):  # wheat in the band
        band_put(skin, H, bx, by, col("wheat", tt))
    fleece = mat_fleece(hw, 10, rng, 5.0)
    for by in range(4, 9):  # ear warmers of fleece under the brim
        for bx in list(range(1, 8)) + list(range(16, 23)):
            if by == 8 and bx in (1, 22):
                continue
            band_put(skin, H, bx, by, col("fleece", fleece[by, bx]))
        for bx in (8, 15):
            band_put(skin, H, bx, by, col("fleece", fleece[by, bx] - 1))
    for bx in range(24, 32):
        for by in range(4, 7):
            band_put(skin, H, bx, by, col("fleece", fleece[by, bx] - 1))
    top = mat_felt(8, 8, rng, 4.6)
    for i in range(1, 7):  # the pinched crown
        top[i, 1] -= 1
        top[i, 6] -= 1
        top[1, i] -= 1
        top[6, i] -= 1
    hat_top(skin, H, top, "cap")
    # the brim: a 16x16 plane round the head; its top face (31,48) and underside (48,48)
    top_x, top_y = RIM.face("front")[:2]
    under_x, under_y = RIM.face("back")[:2]
    bt = mat_felt(16, 16, rng, 4.2)
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5), abs(y - 7.5))
            if d > 7.5:
                continue
            edge = d > 6.5
            skin.px(top_x + x, top_y + y, col("cap", bt[y, x] - (1 if edge else 0)))
            skin.px(under_x + x, under_y + y, col("cap", bt[y, x] - 2))
    # sacking apron on the skirt with a pocket of carrots
    apron(skin, rng, "canvas", top=10, base=4.2, straps=False)
    for c in range(1, 7):
        jacket(skin, c, 10, col("cap", 3))
    for r in range(14, 18):
        for c in range(1, 4):
            jacket(skin, c, r, col("canvas", 3 if r == 14 else 4))
    for c, r, ramp, tt in ((1, 13, "carrot", 5), (2, 12, "carrot", 4), (2, 13, "carrot", 5), (1, 12, "leaf", 5),
                           (2, 11, "leaf", 6), (3, 13, "wheat", 6), (3, 12, "wheat", 5)):
        jacket(skin, c, r, col(ramp, tt))


def fisherman(skin, rng):
    """Fisherman of the ice holes: a yellow oilskin sou'wester with a long back brim over a fleece lining, an oilskin bib
    with braces, a cod hanging from the belt."""
    H = HAT
    hw = H.band[2]
    oil = gradient(mat_leather(hw, 10, rng, 4.5).astype(float), 0.6, -0.4)
    for bx in range(hw):
        for by in range(3):
            band_put(skin, H, bx, by, col("oilskin", oil[by, bx] + (1 if by == 0 else 0)))
        if bx % 8 == 3:
            for by in range(3):
                band_put(skin, H, bx, by, col("oilskin", 3))  # stitched panels of the crown
    for bx in list(range(0, 8)) + list(range(16, 32)):  # the brim turned down over ears and nape
        for by in range(3, 8 if bx >= 24 or bx < 2 or bx > 21 else 7):
            band_put(skin, H, bx, by, col("oilskin", oil[by, bx] - (1 if by > 4 else 0)))
    for bx in (8, 15):
        for by in range(3, 7):
            band_put(skin, H, bx, by, col("fleece", 5))  # fleece lining at the cheeks
    top = mat_leather(8, 8, rng, 5.0)
    top[:, 3] -= 1
    top[3, :] -= 1
    hat_top(skin, H, top, "oilskin")
    # brim plane: narrow at the front, wide at the back (row 0 of the rim face is the back)
    tx, ty = RIM.face("front")[:2]
    ux, uy = RIM.face("back")[:2]
    for y in range(16):
        for x in range(16):
            inside = 4 <= x <= 11 and 4 <= y <= 11
            back = y < 4 and 1 <= x <= 14
            sides = 4 <= y <= 12 and (1 <= x <= 3 or 12 <= x <= 14)
            front = 12 <= y <= 13 and 2 <= x <= 13
            if inside or back or sides or front:
                edge = (y == 0 or x in (1, 14) or y == 13)
                skin.px(tx + x, ty + y, col("oilskin", 5 - (1 if edge else 0)))
                skin.px(ux + x, uy + y, col("oilskin", 3))
    apron(skin, rng, "oilskin", top=1, base=4.6, wear=0.2)
    for c in range(2, 6):  # bib pocket
        jacket(skin, c, 2, col("oilskin", 3))
    jacket(skin, 1, 11, col("iron", 5))
    jacket(skin, 6, 11, col("iron", 5))
    # cod hanging from the belt on the left hip
    skin.stamp(JACKET.band[0] + JW + 2, JACKET.band[1] + 10, [
        "a.",
        "bc",
        "cd",
        "cd",
        "bc",
        "e.",
        "fe",
    ], {"a": ("cap", 2), "b": ("cod", 5), "c": ("cod", 4), "d": ("cod", 6), "e": ("cod", 2), "f": ("cod", 3)})


def fletcher(skin, rng):
    """Fletcher and hunter: a long white feather in the hat, a quiver of fletched arrows across the back with its
    strap over the chest, a leather bracer on the arm."""
    H = HAT
    for bx, by, ramp, tt in ((14, 0, "white_wool", 7), (15, 0, "white_wool", 6), (15, 1, "white_wool", 7), (16, 0, "white_wool", 5),
                             (16, 1, "white_wool", 6), (16, 2, "white_wool", 7), (17, 1, "white_wool", 4), (17, 2, "white_wool", 6),
                             (17, 3, "sash", 5), (18, 3, "sash", 4), (18, 4, "sash", 3), (15, 2, "cap", 2)):
        band_put(skin, H, bx, by, col(ramp, tt))
    tx, ty = H.face("top")[:2]
    skin.px(tx + 7, ty + 3, col("white_wool", 7))
    skin.px(tx + 7, ty + 4, col("white_wool", 5))
    # strap from the right shoulder to the left hip
    for c, r in ((7, 0), (6, 1), (5, 2), (4, 3), (2, 10), (1, 11), (0, 12)):
        jacket(skin, c, r, col("cap", 3))
    for r in range(0, 3):
        jacket_side(skin, "east", 1, r, col("cap", 3))
    # quiver on the back, slanting from the right shoulder, fletchings showing at the top
    for r in range(1, 15):
        c = 4 - (r * 3) // 14
        jacket_back(skin, c, r, col("cap", 3))
        jacket_back(skin, c + 1, r, col("cap", 5))
        jacket_back(skin, c + 2, r, col("cap", 4))
    for c in range(2, 7):
        jacket_back(skin, c - 1 + (c > 4), 8, col("brass", 4))
    for c, tt, ramp in ((4, 7, "white_wool"), (5, 4, "sash"), (6, 6, "white_wool")):
        jacket_back(skin, c, 0, col(ramp, tt))
    tx, ty, tw, th = JACKET.face("top")
    for x, ramp, tt in ((4, "white_wool", 7), (5, "sash", 4), (6, "leaf", 5)):
        skin.px(tx + x, ty + th - 1, col(ramp, tt))
        skin.px(tx + x, ty + th - 2, col(ramp, tt - 1))
    for r in range(1, 17):  # the bow on the left half of the back, its string straight beside it
        c = 0 if r in (1, 2, 15, 16) else (1 if r in (3, 4, 13, 14) else 2)
        jacket_back(skin, 2 - c, r, col("suede", 3 if r in (8, 9) else 5))
        jacket_back(skin, 2, r, col("white_wool", 5)) if c != 2 else None
    # leather bracer on the left forearm (outer face of the arm)
    for by in range(3, 7):
        for bx in range(0, 3):
            band_put(skin, ARM, bx, by, col("cap", 4 if by in (3, 6) else 3))
    band_put(skin, ARM, 1, 4, col("brass", 5))


def leatherworker(skin, rng):
    """Furrier: a long tan leather apron laced at the sides, a fox pelt over the left shoulder with its white-tipped
    tail down the back, an awl and a knife on the belt."""
    apron(skin, rng, "suede", top=2, base=5.0, wear=0.3)
    for r in range(3, 19, 2):  # lacing down both edges
        jacket(skin, 1, r, col("cap", 2))
        jacket(skin, 6, r, col("cap", 2))
    fox = "carrot"
    t = mat_tufts(28, 20, rng, 4.0, 0.8)
    for bx in range(JW, JW + 6):  # the pelt over the left shoulder
        for r in range(0, 4 + (bx % 2)):
            band_put(skin, JACKET, bx, r, col(fox, t[r, bx]))
    for c in range(0, 3):
        for r in range(0, 3 - c // 2):
            jacket(skin, c, r, col(fox, t[r, c] + 1))
    tx, ty, tw, th = JACKET.face("top")
    for y in range(th):
        for x in range(0, 3):
            skin.px(tx + x, ty + y, col(fox, 5))
    for r in range(0, 10):  # the tail down the back, white at the tip
        for c in (6, 7):
            jacket_back(skin, c, r, col("white_wool", 6) if r >= 8 else col(fox, t[r, c + 20] + (1 if c == 6 else 0)))
    for c, r in ((7, 0), (6, 0)):
        jacket_back(skin, c, r, col(fox, 3))
    jacket(skin, 1, 1, col("black_leather", 1))  # the fox's nose and eye at the front
    jacket(skin, 2, 0, col("black_leather", 2))
    # awl and knife on the right hip
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 10, [
        "a.b",
        "c.d",
        "e.d",
        "..e",
    ], {"a": ("iron", 6), "b": ("iron", 5), "c": ("cap", 5), "d": ("iron", 4), "e": ("cap", 3)})


def librarian(skin, rng):
    """Librarian: round spectacles, a long knitted scarf in red and cream stripes, a red book held in the hands."""
    H = HAT
    skin.stamp(H.band[0] + 8, H.band[1] + 5, [
        "abbaabba",
        "acda.dca",
    ], {"a": ("brass", 3), "b": ("brass", 5), "c": ("ice_blue", 7), "d": ("ice_blue", 5)})
    stripes = lambda r: ("book_red", 5) if (r // 2) % 2 == 0 else ("white_wool", 6)
    for bx in range(JACKET.band[2]):  # wound round the neck
        for r in range(0, 2):
            band_put(skin, JACKET, bx, r, col(*stripes(bx // 2 + r)))
    for r in range(2, 19):  # both ends hanging down the front, fringed
        for c in (1, 2):
            jacket(skin, c, r, col(*stripes(r)) if r < 17 else col("white_wool", 6 if (c + r) % 2 else 5))
    jacket(skin, 1, 18, col("white_wool", 6))
    tx, ty, tw, th = JACKET.face("top")
    for x in range(tw):
        for y in range(th):
            skin.px(tx + x, ty + y, col(*stripes(x)))
    # the red book held flat in the hands, gold corners, pages on top
    bar_center(skin, [
        ".abbbba.",
        ".bccccb.",
        ".bcddcb.",
        ".abbbba.",
    ], {"a": ("brass", 5), "b": ("book_red", 4), "c": ("book_red", 3), "d": ("brass", 6)})
    tx, ty = BAR.face("top")[:2]
    for x in range(1, 7):
        for y in range(4):
            skin.px(tx + x, ty + y, col("paper", 6 if (x + y) % 2 else 5) if 0 < y < 3 and 1 < x < 6 else col("book_red", 4))


def mason(skin, rng):
    """Stove maker and mason: a grey canvas apron white with stone dust and smudged with brick red, a mallet and a
    chisel on the belt."""
    apron(skin, rng, "iron", top=1, base=4.2, wear=0.3)
    for _ in range(14):  # stone dust
        jacket(skin, int(rng.integers(1, 7)), int(rng.integers(10, 19)), col("white_wool", 6))
    for c, r in ((2, 15), (3, 15), (5, 12), (4, 17), (2, 2)):
        jacket(skin, c, r, col("suede", 2))
    # mallet and chisel hanging on the left hip
    skin.stamp(JACKET.band[0] + JW + 1, JACKET.band[1] + 10, [
        "aab.",
        "aab.",
        ".c.d",
        ".c.d",
        ".e.f",
    ], {"a": ("suede", 5), "b": ("suede", 3), "c": ("cap", 4), "d": ("iron", 5), "e": ("cap", 2), "f": ("iron", 3)})
    for bx in range(ARM.band[2]):  # dusty sleeves
        if bx % 3 == 0:
            band_put(skin, ARM, bx, 6, col("white_wool", 5))
    bar_center(skin, [  # a brick held in the hands
        "..abba..",
        "..cddc..",
        "..eeee..",
        "..cddc..",
    ], {"a": ("brick", 6), "b": ("brick", 5), "c": ("brick", 3), "d": ("brick", 4), "e": ("white_wool", 4)},
        top=["..abba..", "..bbbb..", "..bbbb..", "..abba.."])


def shepherd(skin, rng):
    """Shepherd and felt maker: a tall white curly sheepskin hat (папаха) over the ears, a white fleece vest over the
    coat with leather edges, a felting bow string over the shoulder."""
    H = HAT
    hw = H.band[2]
    wool = mat_fleece(hw, 10, rng, 5.4)
    for bx in range(hw):
        for by in range(10):
            if 8 <= bx < 16 and by >= 3:
                continue
            if by >= 8 and not (bx < 2 or bx > 21):
                continue
            band_put(skin, H, bx, by, col("white_wool", wool[by, bx] - (1 if by >= 6 else 0)))
    for bx in range(8, 16):
        band_put(skin, H, bx, 2, col("white_wool", 4 if bx % 2 else 5))  # curls over the brow
    for by in range(3, 8):
        band_put(skin, H, 8, by, col("white_wool", 5))
        band_put(skin, H, 15, by, col("white_wool", 5))
    top = mat_fleece(8, 8, rng, 5.6)
    hat_top(skin, H, top, "white_wool")
    # fleece vest: open at the front (two panels), whole on the back, a leather edge
    fl = mat_fleece(28, 20, rng, 5.2)
    for r in range(0, 12):
        for bx in range(JACKET.band[2]):
            front_c = bx - JF
            if 0 <= front_c < 8 and 2 <= front_c <= 5:
                continue
            band_put(skin, JACKET, bx, r, col("white_wool", fl[r, bx]))
        for c in (2, 5):
            jacket(skin, c, r, col("cap", 3))
    for bx in range(JACKET.band[2]):
        band_put(skin, JACKET, bx, 12, col("cap", 3))
    tx, ty, tw, th = JACKET.face("top")
    skin.tones(tx, ty, mat_fleece(tw, th, rng, 5.5), "white_wool")
    for bx in range(ARM.band[2]):  # fleece over the shoulders
        band_put(skin, ARM, bx, 0, col("white_wool", 6))
        band_put(skin, ARM, bx, 1, col("white_wool", 5))
    fill_face(skin, ARM, "top", mat_fleece(4, 4, rng, 5.6), "white_wool")


def toolsmith(skin, rng):
    """Mechanic: a wide tool belt with a wrench, a hammer and pliers, a short canvas apron with a folding rule in the
    pocket, leather work gloves."""
    apron(skin, rng, "canvas", top=11, base=3.8, straps=False)
    for bx in range(JACKET.band[2]):  # the tool belt
        band_put(skin, JACKET, bx, 10, col("black_leather", 4))
        band_put(skin, JACKET, bx, 11, col("black_leather", 3 if bx % 3 else 5))
    jacket(skin, 0, 10, col("iron", 6))
    for r in range(13, 17):  # pocket with a yellow folding rule
        for c in range(4, 7):
            jacket(skin, c, r, col("canvas", 3 if r == 13 else 2))
    jacket(skin, 5, 12, col("oilskin", 6))
    jacket(skin, 5, 13, col("oilskin", 5))
    # wrench on the left hip, hammer on the right
    skin.stamp(JACKET.band[0] + JW + 2, JACKET.band[1] + 11, [
        "a.a",
        "aba",
        ".c.",
        ".c.",
        ".b.",
    ], {"a": ("iron", 5), "b": ("iron", 3), "c": ("iron", 4)})
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 11, [
        "aab",
        ".c.",
        ".c.",
        ".d.",
    ], {"a": ("iron", 6), "b": ("iron", 3), "c": ("suede", 4), "d": ("suede", 2)})
    # pliers hanging at the front left
    jacket(skin, 1, 12, col("iron", 5))
    jacket(skin, 1, 13, col("iron", 4))
    jacket(skin, 0, 14, col("sash", 4))
    jacket(skin, 2, 14, col("sash", 4))
    # leather gloves over the mittens
    bar_center(skin, [
        "..abba..",
        "..bccb..",
        "..bccb..",
        "..abba..",
    ], {"a": ("cap", 3), "b": ("cap", 4), "c": ("cap", 5)})


def weaponsmith(skin, rng):
    """Weaponsmith: a black eyepatch with its strap across the brow, a black leather apron with iron studs, a sword in
    its scabbard on the left hip."""
    H = HAT
    skin.stamp(H.band[0] + 8, H.band[1] + 3, [
        "......ab",
        "....ab..",
        ".aab....",
        ".cca....",
    ], {"a": ("black_leather", 2), "b": ("black_leather", 3), "c": ("black_leather", 1)})
    for bx in list(range(0, 8)):
        band_put(skin, H, bx, 5, col("black_leather", 2))
    for bx in range(16, 32):
        band_put(skin, H, bx, 3, col("black_leather", 2))
    apron(skin, rng, "black_leather", top=1, base=3.4, wear=0.6)
    for c, r in ((1, 2), (6, 2), (1, 12), (6, 12), (1, 17), (6, 17)):
        jacket(skin, c, r, col("iron", 6))
    # sword on the left hip: the hilt at the belt, the scabbard down the side
    skin.stamp(JACKET.band[0] + JE + 2, JACKET.band[1] + 8, [
        ".a.",
        "bcb",
        ".d.",
        ".e.",
        ".e.",
        ".f.",
        ".e.",
        ".e.",
        ".f.",
        ".g.",
    ], {"a": ("brass", 5), "b": ("brass", 4), "c": ("iron", 6), "d": ("cap", 3), "e": ("black_leather", 4),
        "f": ("brass", 4), "g": ("iron", 5)})


def nitwit(skin, rng):
    """Nitwit: a green knitted bobble hat pulled over the ears, a green blanket wrapped round the shoulders, a scarf far
    too long, one red and one blue mitten."""
    H = HAT
    hw = H.band[2]
    knit = mat_knit(hw, 10, 4.2)
    for bx in range(hw):
        for by in range(9):
            if 8 <= bx < 16 and by >= 3:
                continue
            band_put(skin, H, bx, by, col("green_knit", knit[by, bx] + (1 if by == 0 else 0)))
        band_put(skin, H, bx, 2, col("green_knit", 6 if bx % 2 else 2))  # turned-up band with a stripe
    for by in range(3, 8):
        band_put(skin, H, 8, by, col("green_knit", 3))
        band_put(skin, H, 15, by, col("green_knit", 3))
    top = mat_knit(8, 8, 4.4)
    for x, y, tt in ((3, 3, 7), (4, 3, 6), (3, 4, 6), (4, 4, 5)):
        top[y, x] = tt  # the bobble
    hat_top(skin, H, top, "green_knit")
    # blanket round the shoulders, frayed at its edge
    t = mat_knit(28, 20, 3.8)
    for bx in range(JACKET.band[2]):
        depth = 5 + (bx % 3 == 0)
        for r in range(depth):
            band_put(skin, JACKET, bx, r, col("green_knit", t[r, bx] - (1 if (bx // 4) % 2 else 0)))
    tx, ty, tw, th = JACKET.face("top")
    skin.tones(tx, ty, np.full((th, tw), 5), "green_knit")
    for bx in range(ARM.band[2]):
        for by in range(3):
            band_put(skin, ARM, bx, by, col("green_knit", t[by, bx] - 1))
    fill_face(skin, ARM, "top", np.full((4, 4), 5), "green_knit")
    # the endless scarf: yellow and green stripes down to the knees
    for r in range(0, 20):
        for c in (5, 6):
            jacket(skin, c, r, col("oilskin", 5) if (r // 2) % 2 else col("green_knit", 5))
    # odd mittens
    bar_center(skin, [
        "..aabb..",
        "..aabb..",
        "..aabb..",
        "..cddc..",
    ], {"a": ("sash", 4), "b": ("orn_blue", 4), "c": ("white_wool", 5), "d": ("white_wool", 6)})


def engineer(skin, rng):
    """Engineer (Immersive Engineering): a yellow hard hat over a knitted balaclava, an orange high-visibility vest
    with reflective stripes, the engineer's hammer on the hip."""
    H = HAT
    hw = H.band[2]
    for bx in range(hw):
        side = bx < 8 or 16 <= bx < 24
        for by in range(4):
            tt = 5 + (1 if by == 0 else 0) - (1 if by == 3 else 0) - (1 if side and by > 0 else 0)
            band_put(skin, H, bx, by, col("hardhat", tt))
    for bx in (11, 12, 27, 28):  # the ridge over the crown
        for by in range(3):
            band_put(skin, H, bx, by, col("hardhat", 7 if by == 0 else 6))
    for bx in range(8, 16):
        band_put(skin, H, bx, 3, col("hardhat", 3))
    knit = mat_felt(hw, 10, rng, 2.8)
    for bx in list(range(0, 8)) + list(range(16, 32)):  # balaclava under the hat
        for by in range(4, 9):
            band_put(skin, H, bx, by, col("wool_gray", knit[by, bx]))
    for by in range(4, 9):
        band_put(skin, H, 8, by, col("wool_gray", 3))
        band_put(skin, H, 15, by, col("wool_gray", 3))
    top = np.full((8, 8), 6)
    top[:, 3] = 7
    top[:, 4] = 7
    hat_top(skin, H, top, "hardhat")
    tx, ty = RIM.face("front")[:2]  # a short peak at the front
    for y in (12, 13):
        for x in range(4, 12):
            skin.px(tx + x, ty + y, col("hardhat", 5 if y == 12 else 4))
    ux, uy = RIM.face("back")[:2]
    for y in (12, 13):
        for x in range(4, 12):
            skin.px(ux + x, uy + y, col("hardhat", 2))
    vest_panels(skin, "hiviz", reflect=(3, 11))
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 10, [  # engineer's hammer
        "aab",
        ".c.",
        ".c.",
        ".d.",
    ], {"a": ("iron", 5), "b": ("iron", 3), "c": ("suede", 3), "d": ("suede", 2)})


def vest_panels(skin, ramp, reflect=(), rows=12, open_front=True):
    """A vest over the coat: two front panels (the middle left open), the whole back and sides, down to row rows."""
    for r in range(rows):
        for bx in range(JACKET.band[2]):
            c = bx - JF
            if open_front and 0 <= c < 8 and 2 < c < 5:
                continue
            tt = 4 + (1 if r == 0 else 0) - (1 if r == rows - 1 else 0)
            if r in reflect:
                band_put(skin, JACKET, bx, r, col("white_wool", 7 if bx % 2 else 6))
            else:
                band_put(skin, JACKET, bx, r, col(ramp, tt))
    tx, ty, tw, th = JACKET.face("top")
    skin.tones(tx, ty, np.full((th, tw), 5), ramp)
    for bx in range(ARM.band[2]):
        band_put(skin, ARM, bx, 0, col(ramp, 5))


def machinist(skin, rng):
    """Machinist (Immersive Engineering): a dark green work cap with fur ear flaps, oil-stained green bib overalls with
    brass buckles, a big wrench in the pocket."""
    H = HAT
    hw = H.band[2]
    cap = mat_felt(hw, 10, rng, 4.0)
    for bx in range(hw):
        for by in range(3):
            band_put(skin, H, bx, by, col("ie_green", cap[by, bx] + (1 if by == 0 else 0)))
    fur = mat_tufts(hw, 10, rng, 4.4, 0.8)
    for bx in list(range(0, 8)) + list(range(16, 32)):
        for by in range(3, 8):
            band_put(skin, H, bx, by, col("rabbit", fur[by, bx]))
    for bx in range(8, 16):
        band_put(skin, H, bx, 3, col("rabbit", fur[3, bx] + 1))
    for by in range(4, 8):
        band_put(skin, H, 8, by, col("rabbit", 4))
        band_put(skin, H, 15, by, col("rabbit", 4))
    top = mat_felt(8, 8, rng, 4.6)
    top[3, :] -= 1
    hat_top(skin, H, top, "ie_green")
    tx, ty = RIM.face("front")[:2]  # the cap's peak
    for y in (12, 13):
        for x in range(4, 12):
            skin.px(tx + x, ty + y, col("ie_green", 3))
    apron(skin, rng, "ie_green", top=1, c0=0, c1=7, base=3.6, wear=0.3)
    for c in (1, 6):
        jacket(skin, c, 1, col("brass", 5))
    for _ in range(6):  # oil stains
        jacket(skin, int(rng.integers(1, 7)), int(rng.integers(12, 19)), col("black_leather", 2))
    for r in (13, 14, 15):  # wrench in the bib pocket
        jacket(skin, 2, r, col("iron", 5 if r > 13 else 6))
    jacket(skin, 1, 13, col("iron", 5))
    jacket(skin, 3, 13, col("iron", 5))


def electrician(skin, rng):
    """Electrician (Immersive Engineering): orange goggles pushed up on the forehead, thick orange rubber gloves, a coil
    of copper wire slung across the chest."""
    brow_goggles(skin, "glove", "iron")
    for r in range(0, 20):  # the coil across the chest from the left shoulder, seen above and below the arms
        c = r * 7 // 13
        if r <= 3 or 10 <= r <= 13:
            jacket(skin, min(7, c), r, col("copper", 4 + (r % 2)))
            if c + 1 <= 7:
                jacket(skin, c + 1, r, col("copper", 3))
    for r in range(0, 9):
        band_put(skin, JACKET, JW + 4, r, col("copper", 4 + (r % 2)))
        band_put(skin, JACKET, JW + 5, r, col("copper", 3))
    for r in range(0, 12):
        c = 7 - r * 7 // 11
        jacket_back(skin, c, r, col("copper", 4 + (r % 2)))
    bar_center(skin, [
        ".abbbba.",
        ".bccccb.",
        ".bccccb.",
        ".abbbba.",
    ], {"a": ("glove", 3), "b": ("glove", 4), "c": ("glove", 5)})
    jacket(skin, 5, 2, col("hardhat", 6))  # lightning badge
    jacket(skin, 6, 2, col("hardhat", 4))
    jacket(skin, 5, 3, col("hardhat", 4))


def outfitter(skin, rng):
    """Outfitter (Immersive Engineering): a tailor's tape measure round the neck, a magenta sash, a pincushion on the
    wrist and shears on the belt."""
    for r in range(0, 14):  # tape measure hanging down both sides
        for c in (2, 5):
            jacket(skin, c, r, col("hardhat", 6 if r % 2 else 5) if r % 3 else col("black_leather", 3))
    for bx in range(JACKET.band[2]):
        band_put(skin, JACKET, bx, 0, col("hardhat", 6 if bx % 2 else 4))
    for bx in range(JACKET.band[2]):  # magenta sash
        band_put(skin, JACKET, bx, 10, col("magenta", 4 if bx % 3 else 5))
        band_put(skin, JACKET, bx, 11, col("magenta", 3))
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 11, [  # shears
        "a.a",
        ".b.",
        "c.c",
        "c.c",
    ], {"a": ("iron", 6), "b": ("iron", 4), "c": ("magenta", 4)})
    fx, fy = BAR.face("front")[:2]
    for x, y, ramp, tt in ((0, 0, "sash", 5), (0, 1, "sash", 4), (0, 2, "sash", 3), (1, 1, "iron", 6), (1, 0, "iron", 7)):
        skin.px(fx + x, fy + y, col(ramp, tt))


def gunsmith(skin, rng):
    """Gunsmith (Immersive Engineering): blue-tinted goggles on the forehead, a bandolier of brass cartridges across
    the chest, a revolver in a holster on the hip."""
    brow_goggles(skin, "ice_blue", "iron")
    for r in range(0, 20):  # bandolier from the right shoulder to the left hip
        c = 7 - r * 7 // 13
        if r <= 3 or 10 <= r <= 14:
            jacket(skin, max(0, c), r, col("cap", 3))
            if c - 1 >= 0:
                jacket(skin, c - 1, r, col("brass", 6) if r % 2 else col("brass", 4))
    for r in range(0, 12):
        c = r * 7 // 11
        jacket_back(skin, c, r, col("cap", 3))
        if c + 1 <= 7:
            jacket_back(skin, c + 1, r, col("brass", 5) if r % 2 else col("cap", 4))
    skin.stamp(JACKET.band[0] + JE + 1, JACKET.band[1] + 10, [  # holster with the revolver grip
        "ab.",
        "cdd",
        "cdd",
        "cd.",
        ".d.",
    ], {"a": ("cap", 2), "b": ("iron", 4), "c": ("suede", 3), "d": ("cap", 3)})


def fluix_researcher(skin, rng):
    """Fluix researcher (AE2): goggles with violet fluix lenses over the eyes, a white lab apron with violet piping,
    a glowing fluix crystal on a cord at the chest."""
    eye_goggles(skin, "fluix", "iron")
    apron(skin, rng, "canvas_white", top=1, base=5.0, wear=0.1)
    for r in range(1, 20):
        jacket(skin, 1, r, col("fluix", 4))
        jacket(skin, 6, r, col("fluix", 4))
    for c in range(1, 7):
        jacket(skin, c, 19, col("fluix", 3))
    for c, r, tt in ((3, 2, 7), (4, 2, 6), (3, 3, 5), (4, 3, 4), (3, 1, 2), (4, 1, 2)):
        jacket(skin, c, r, col("fluix", tt))
    for c, r in ((5, 14), (5, 15), (2, 16)):  # a pen and a smear of fluix dust
        jacket(skin, c, r, col("fluix", 5))


def scribe(skin, rng):
    """Scribe (Ice and Fire): a quill behind the ear, an ink-blue apron with an ink pot on the belt, a written sheet
    hanging from the hands."""
    H = HAT
    for bx, by, ramp, tt in ((17, 2, "white_wool", 7), (17, 3, "white_wool", 6), (18, 1, "white_wool", 6), (18, 2, "white_wool", 5),
                             (16, 4, "black_leather", 3), (16, 3, "white_wool", 5)):
        band_put(skin, H, bx, by, col(ramp, tt))
    apron(skin, rng, "ink", top=2, base=3.4, wear=0.3)
    for _ in range(5):
        jacket(skin, int(rng.integers(1, 7)), int(rng.integers(12, 19)), col("ink", 1))
    jacket(skin, 6, 10, col("ice_blue", 5))  # ink pot
    jacket(skin, 6, 11, col("ink", 2))
    jacket(skin, 7, 11, col("ink", 1))
    bar_center(skin, [
        "..bccb..",
        "..cddc..",
        "..cddc..",
        "..bccb..",
    ], {"b": ("paper", 4), "c": ("paper", 6), "d": ("paper", 7)})
    for r in range(10, 16):  # the sheet hangs down over the coat
        for c in range(2, 6):
            jacket(skin, c, r, col("paper", 6 if c in (3, 4) else 5) if r < 15 else col("paper", 4))
    for c in (3, 4):
        jacket(skin, c, 11, col("paper", 3))
    jacket(skin, 3, 13, col("paper", 3))
    jacket(skin, 4, 14, col("sash", 4))  # wax seal


# name: (painter, villager.hat, namespace of the texture)
PROFESSIONS = {
    "armorer": (armorer, "none", "minecraft"),
    "butcher": (butcher, "none", "minecraft"),
    "cartographer": (cartographer, "none", "minecraft"),
    "cleric": (cleric, "full", "minecraft"),
    "farmer": (farmer, "full", "minecraft"),
    "fisherman": (fisherman, "full", "minecraft"),
    "fletcher": (fletcher, "none", "minecraft"),
    "leatherworker": (leatherworker, "none", "minecraft"),
    "librarian": (librarian, "none", "minecraft"),
    "mason": (mason, "none", "minecraft"),
    "shepherd": (shepherd, "full", "minecraft"),
    "toolsmith": (toolsmith, "none", "minecraft"),
    "weaponsmith": (weaponsmith, "none", "minecraft"),
    "nitwit": (nitwit, "full", "minecraft"),
    "engineer": (engineer, "full", "immersiveengineering"),
    "machinist": (machinist, "full", "immersiveengineering"),
    "electrician": (electrician, "none", "immersiveengineering"),
    "outfitter": (outfitter, "none", "immersiveengineering"),
    "gunsmith": (gunsmith, "none", "immersiveengineering"),
    "fluix_researcher": (fluix_researcher, "none", "ae2"),
    "scribe": (scribe, "none", "iceandfire"),
}


def build_professions(names=None):
    out = {}
    for i, (name, (fn, hat, ns)) in enumerate(PROFESSIONS.items()):
        if names and name not in names:
            continue
        skin = Skin()
        fn(skin, np.random.default_rng(1000 + i))
        out[name] = (skin.image(), hat, ns)
    return out


# ---------------------------------------------------------------------------------------------------------- zombies
def zombify(img, rng, frost=True, holes=True, hands=None):
    """The same clothes on a zombie villager: arms of 4x12x4 held forward (no crossed forearms), the cloth greyed and
    darkened, a ragged hem, a few holes, rime on the shoulders and the hat. Bare green hands show through."""
    a = np.array(img).astype(np.float32)
    out = a.copy()
    out[38:46, 40:64] = 0  # the forearm bar does not exist on zombies
    x, y, w, h = ZARM.band
    old = a[ARM.band[1]:ARM.band[1] + 8, x:x + w].copy()
    out[y:y + 12, x:x + w] = 0
    out[y:y + 8, x:x + w] = old
    out[y + 8:y + 10, x:x + w] = old[6:8]  # the sleeve goes on to the wrist; the hands stay bare
    bx, by, bw, bh = ZARM.face("bottom")
    out[by:by + bh, bx:bx + bw] = 0
    if hands:  # a full texture (no base skin under it) paints the bare hands itself
        for yy in range(y + 10, y + 12):
            for xx in range(x, x + w):
                out[yy, xx, :3] = col(hands, 3 + (xx + yy) % 2)
                out[yy, xx, 3] = 255
        out[by:by + bh, bx:bx + bw, :3] = col(hands, 2)
        out[by:by + bh, bx:bx + bw, 3] = 255
    # grey, darker, colder
    rgb = out[..., :3]
    grey = rgb.mean(axis=2, keepdims=True)
    rgb[:] = (rgb * 0.72 + grey * 0.28) * 0.86 + np.array([0, 2, 6], np.float32)
    # ragged hem and holes
    jx, jy, jw, jh = JACKET.band
    for bxx in range(jw):
        for k in range(int(rng.integers(0, 3))):
            out[jy + jh - 1 - k, jx + bxx] = 0
    if holes:
        for box, n in ((JACKET, 5), (BODY, 3)):
            bx0, by0, bw0, bh0 = box.band
            for _ in range(n):
                hx, hy = int(rng.integers(0, bw0)), int(rng.integers(3, bh0 - 3))
                out[by0 + hy, bx0 + hx] = 0
                if rng.random() < 0.5:
                    out[by0 + hy, bx0 + (hx + 1) % bw0] = 0
    if frost:
        rime = np.array([214, 232, 242], np.float32)
        tops = [HAT.face("top"), JACKET.face("top"), ZARM.face("top")]
        for fx, fy, fw, fh in tops:
            for yy in range(fh):
                for xx in range(fw):
                    if out[fy + yy, fx + xx, 3] > 0 and rng.random() < 0.55:
                        out[fy + yy, fx + xx, :3] = out[fy + yy, fx + xx, :3] * 0.4 + rime * 0.6
        hx, hy, hw, hh = HAT.band
        for xx in range(hw):
            if out[hy, hx + xx, 3] > 0 and rng.random() < 0.6:
                out[hy, hx + xx, :3] = out[hy, hx + xx, :3] * 0.45 + rime * 0.55
        for xx in range(jw):  # rime along the shoulders
            if out[jy, jx + xx, 3] > 0 and rng.random() < 0.4:
                out[jy, jx + xx, :3] = out[jy, jx + xx, :3] * 0.5 + rime * 0.5
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------------------------------------------------- wandering trader
TRADER_RAMPS = {
    "skin": "4a2a1c 6b3d2a 8a5038 a3644a b57858 c78c6c d6a283 e3b89c",
    "trader_blue": "0d1630 15224a 1f3266 2b4485 3a58a3 4f70bd 6e8dd2 97b0e3",
    "beard": "4c4b4f 69686d 87868b a3a2a6 bdbcbf d2d1d3 e4e3e5 f3f3f4",
    "pack": "241509 3a230f 523316 6b4520 85592c 9f6f3b b8874f d0a167",
    "zombie_skin": "18291a 233b25 2f4f30 3c633c 4c784a 5e8d59 73a36c 8cb985",
}
for _k, _v in TRADER_RAMPS.items():
    RAMPS[_k] = _v
    TONES[_k] = tones(_k)


def face(skin, rng, ramp="skin", eye=("leaf", 5)):
    """A villager head of our own: warm skin, the brow ridge, white and green eyes, the big nose, a frosted grey beard."""
    t = mat_felt(32, 18, rng, 4.6)
    hx, hy, hw, hh = HEAD.band
    for yy in range(hh):
        for xx in range(hw):
            skin.px(hx + xx, hy + yy, col(ramp, t[yy, xx] - (1 if yy >= 7 else 0)))
    for face_name in ("top", "bottom"):
        fx, fy, fw, fh = HEAD.face(face_name)
        for yy in range(fh):
            for xx in range(fw):
                skin.px(fx + xx, fy + yy, col(ramp, 4 if face_name == "top" else 3))
    fx, fy, fw, fh = HEAD.face("front")
    skin.stamp(fx, fy + 4, [
        "abbbbbba",
        "cdddddda".replace("a", "c"),
        "cefggfec",
        "chhhhhhc",
        "ciijjiic",
        "ciiiiiic",
    ], {"a": (ramp, 3), "b": (ramp, 4), "c": (ramp, 3), "d": ("cap", 1), "e": ("beard", 7), "f": eye,
        "g": (ramp, 4), "h": ("beard", 5), "i": ("beard", 6), "j": ("beard", 4)})
    nx, ny = 24, 0  # the nose box 2x4x2: lit on top, a step darker on the sides and underneath
    for yy in range(6):
        for xx in range(8):
            skin.px(nx + xx, ny + yy, col(ramp, 4 if yy < 2 else (3 if xx in (2, 3) else 2)))
    for xx in (4, 5):
        skin.px(nx + xx, ny, col(ramp, 2))


def wandering_trader(skin, rng, zombie=False):
    """The wandering trader of the winter: a blue hood with a white fur edge, a frosted beard, a long blue coat with a
    red sash and patches of fur, a heavy pack on the back with a rolled blanket and a lantern, felt boots."""
    face(skin, rng, "zombie_skin" if zombie else "skin", ("sash", 2) if zombie else ("leaf", 5))
    H = HAT
    hw = H.band[2]
    hood = gradient(mat_leather(hw, 10, rng, 4.2).astype(float), 0.5, -0.3)
    for bx in range(hw):
        for by in range(10):
            if 8 <= bx < 16 and by >= 3 and 9 <= bx <= 14:
                continue
            band_put(skin, H, bx, by, col("trader_blue", hood[by, bx]))
    ruff = mat_tufts(hw, 10, rng, 5.4, 1.0)
    for bx in range(7, 17):
        for by in range(10):
            if 9 <= bx <= 14 and by >= 3:
                continue
            band_put(skin, H, bx, by, col("ruff", ruff[by, bx] - (1 if bx in (7, 16) else 0)))
    top = mat_leather(8, 8, rng, 4.8)
    top[:, 3] -= 1
    top[6:, :] = 6
    hat_top(skin, H, top, "trader_blue")
    for box in (BODY, JACKET):
        x, y, w, h = box.band
        skin.tones(x, y, gradient(mat_leather(w, h, rng, 3.8, wear=0.4).astype(float)), "trader_blue")
    J = JACKET
    W = J.band[2]
    for bx in range(W):  # red sash, fur hem, a fur collar
        band_put(skin, J, bx, 10, col("sash", 4 if bx % 3 else 5))
        band_put(skin, J, bx, 11, col("sash", 3))
        band_put(skin, J, bx, 19, col("rabbit", 5 if bx % 2 else 4))
        band_put(skin, J, bx, 18, col("rabbit", 4))
        band_put(skin, J, bx, 0, col("ruff", 6 if bx % 2 else 5))
    patch(skin, J, JF + 5, 14, 3, 3, "deer", rng)
    patch(skin, J, JE + 1, 4, 3, 4, "suede", rng)
    for r in range(1, 18):  # the closure, edged with fur
        band_put(skin, J, JF + 3, r, col("rabbit", 5 if r % 2 else 6))
        band_put(skin, J, JF + 4, r, col("trader_blue", 1))
    skin.stamp(J.band[0] + JF + 2, J.band[1] + 10, ["abba", "bccb"], {"a": ("brass", 4), "b": ("brass", 6), "c": ("brass", 3)})
    skin.stamp(J.band[0] + JF, J.band[1] + 12, ["ab", "bc", "bc"], {"a": ("pack", 6), "b": ("pack", 4), "c": ("pack", 3)})
    # the pack on the back: frame, bundle, a rolled blanket on top, a lantern hanging at its side
    for r in range(1, 16):
        for c in range(1, 7):
            edge = c in (1, 6) or r in (1, 15)
            jacket_back(skin, c, r, col("pack", 3 if edge else 5 - (1 if r % 4 == 0 else 0)))
    for c in range(0, 8):
        jacket_back(skin, c, 0, col("sash", 4 if c % 2 else 3))
        jacket_back(skin, c, 1, col("sash", 3))
    for r in (5, 10):
        for c in range(1, 7):
            jacket_back(skin, c, r, col("cap", 2))
    for r, (ramp, tt) in ((7, ("brass", 5)), (8, ("hardhat", 6)), (9, ("brass", 4))):
        jacket_back(skin, 7, r, col(ramp, tt))
    for face_name, c in (("west", 4), ("east", 1)):  # the pack straps over the shoulders
        for r in range(0, 4):
            jacket_side(skin, face_name, c, r, col("cap", 3))
    for c in (1, 6):
        for r in range(0, 4):
            jacket(skin, c, r, col("cap", 3))
    x, y, w, h = ARM.band
    skin.tones(x, y, gradient(mat_leather(w, h, rng, 3.8).astype(float), 0.5, -0.3), "trader_blue")
    fill_face(skin, ARM, "top", np.full((4, 4), 5), "trader_blue")
    fill_face(skin, ARM, "bottom", np.full((4, 4), 4), "rabbit")
    mittens(skin, BAR, "trader_blue", mat_leather(8, 4, rng, 3.8), lambda xx, yy: ("rabbit", 5),
            lambda xx, yy: ("pack", 4 + (1 if yy == 0 else 0)))
    trousers(skin, LEG, 5, "felt_dark", rng)
    boots(skin, LEG, 5, mat_felt(16, 12, rng, 4.2), "felt", "felt_dark", 2, cuff_t=6)
    for bx in range(16):  # leg wraps over the boots
        band_put(skin, LEG, bx, 6 + (bx % 2), col("canvas", 4))


# ---------------------------------------------------------------------------------------------------------- preview
class Cube:
    def __init__(self, u, v, x, y, z, w, h, d, inflate=0.0, mirror=False):
        self.u, self.v, self.x, self.y, self.z, self.w, self.h, self.d = u, v, x, y, z, w, h, d
        self.inflate, self.mirror = inflate, mirror


# part, group (hidden together), pivot, rotation, cubes: the vanilla VillagerModel and ZombieVillagerModel
VILLAGER_MODEL = [
    ("head", (0, 0, 0), (0, 0, 0), [Cube(0, 0, -4, -10, -4, 8, 10, 8)]),
    ("head", (0, 0, 0), (0, 0, 0), [Cube(32, 0, -4, -10, -4, 8, 10, 8, 0.51)]),
    ("head", (0, 0, 0), (-math.pi / 2, 0, 0), [Cube(30, 47, -8, -8, -6, 16, 16, 1)]),
    ("head", (0, -2, 0), (0, 0, 0), [Cube(24, 0, -1, -1, -6, 2, 4, 2)]),
    ("body", (0, 0, 0), (0, 0, 0), [Cube(16, 20, -4, 0, -3, 8, 12, 6), Cube(0, 38, -4, 0, -3, 8, 20, 6, 0.5)]),
    ("arms", (0, 3, -1), (-0.75, 0, 0), [Cube(44, 22, -8, -2, -2, 4, 8, 4), Cube(44, 22, 4, -2, -2, 4, 8, 4, 0, True),
                                         Cube(40, 38, -4, 2, -2, 8, 4, 4)]),
    ("legs", (-2, 12, 0), (0, 0, 0), [Cube(0, 22, -2, 0, -2, 4, 12, 4)]),
    ("legs", (2, 12, 0), (0, 0, 0), [Cube(0, 22, -2, 0, -2, 4, 12, 4, 0, True)]),
]
ZOMBIE_MODEL = [
    ("head", (0, 0, 0), (0, 0, 0), [Cube(0, 0, -4, -10, -4, 8, 10, 8), Cube(24, 0, -1, -3, -6, 2, 4, 2)]),
    ("head", (0, 0, 0), (0, 0, 0), [Cube(32, 0, -4, -10, -4, 8, 10, 8, 0.5)]),
    ("head", (0, 0, 0), (-math.pi / 2, 0, 0), [Cube(30, 47, -8, -8, -6, 16, 16, 1)]),
    ("body", (0, 0, 0), (0, 0, 0), [Cube(16, 20, -4, 0, -3, 8, 12, 6), Cube(0, 38, -4, 0, -3, 8, 20, 6, 0.05)]),
    ("arms", (-5, 2, 0), (-math.pi / 2 + 0.1, 0, 0), [Cube(44, 22, -3, -2, -2, 4, 12, 4)]),
    ("arms", (5, 2, 0), (-math.pi / 2 + 0.1, 0, 0), [Cube(44, 22, -1, -2, -2, 4, 12, 4, 0, True)]),
    ("legs", (-2, 12, 0), (0, 0, 0), [Cube(0, 22, -2, 0, -2, 4, 12, 4)]),
    ("legs", (2, 12, 0), (0, 0, 0), [Cube(0, 22, -2, 0, -2, 4, 12, 4, 0, True)]),
]


def _rot(p, r):
    x, y, z = p
    rx, ry, rz = r
    if rx:
        c, s = math.cos(rx), math.sin(rx)
        y, z = y * c - z * s, y * s + z * c
    if ry:
        c, s = math.cos(ry), math.sin(ry)
        x, z = x * c + z * s, -x * s + z * c
    if rz:
        c, s = math.cos(rz), math.sin(rz)
        x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def _quads(cube):
    """The six faces of a cube with their UVs, as ModelPart.Cube builds them (mirror flips them)."""
    i = cube.inflate
    x0, y0, z0 = cube.x - i, cube.y - i, cube.z - i
    x1, y1, z1 = cube.x + cube.w + i, cube.y + cube.h + i, cube.z + cube.d + i
    if cube.mirror:
        x0, x1 = x1, x0
    v0, v1, v2, v3 = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    v4, v5, v6, v7 = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
    u, v, w, h, d = cube.u, cube.v, cube.w, cube.h, cube.d
    f0, f1, f2, f3, f4, f5 = u, u + d, u + d + w, u + d + w + w, u + d + w + d, u + d + w + d + w
    f6, f7, f8 = v, v + d, v + d + h
    polys = [([v5, v1, v2, v6], (f2, f7, f4, f8)), ([v0, v4, v7, v3], (f0, f7, f1, f8)),
             ([v5, v4, v0, v1], (f1, f6, f2, f7)), ([v2, v3, v7, v6], (f2, f7, f3, f6)),
             ([v1, v0, v3, v2], (f1, f7, f2, f8)), ([v4, v5, v6, v7], (f4, f7, f5, f8))]
    out = []
    for verts, (ua, va, ub, vb) in polys:
        uvs = [(ub, va), (ua, va), (ua, vb), (ub, vb)]
        if cube.mirror:
            verts, uvs = verts[::-1], uvs[::-1]
        out.append((verts, uvs))
    return out


def render(model, layers, yaw=0.45, pitch=0.22, scale=6, baby=False, size=None):
    """Orthographic software render. layers: [(rgba array, hidden groups)], drawn in order like the game's layers."""
    s = scale * (0.5 if baby else 1.0)
    W = size or int(40 * scale)
    H = int(W * 1.25)
    img = np.zeros((H, W, 4), np.float32)
    zbuf = np.full((H, W), np.inf, np.float32)
    cx, cy = W / 2, H * (0.42 if not baby else 0.66)
    quads = []
    for group, pivot, r, cubes in model:
        for cube in cubes:
            for verts, uvs in _quads(cube):
                pts = [tuple(a + b for a, b in zip(_rot(p, r), pivot)) for p in verts]
                quads.append((group, pts, uvs))
    for tex, hidden in layers:
        tex = np.asarray(tex)
        for group, world, uvs in quads:
            if group in hidden:
                continue
            a = np.array(world)
            n = np.cross(a[1] - a[0], a[3] - a[0])
            ln = np.linalg.norm(n)
            if ln < 1e-9:
                continue
            n = n / ln
            light = 0.62 * n[0] ** 2 + 0.82 * n[2] ** 2 + (1.0 if n[1] < 0 else 0.5) * n[1] ** 2
            pts = []
            for p in world:
                q = _rot(_rot(p, (0, yaw, 0)), (pitch, 0, 0))
                pts.append((cx + q[0] * s, cy + (q[1] + 7) * s, q[2]))
            for tri in ((0, 1, 2), (0, 2, 3)):
                _raster(img, zbuf, tex, [pts[k] for k in tri], [uvs[k] for k in tri], uvs, light)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")


def _raster(img, zbuf, tex, P, UV, quad_uvs, light):
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = P
    minx, maxx = max(0, int(math.floor(min(x0, x1, x2)))), min(img.shape[1] - 1, int(math.ceil(max(x0, x1, x2))))
    miny, maxy = max(0, int(math.floor(min(y0, y1, y2)))), min(img.shape[0] - 1, int(math.ceil(max(y0, y1, y2))))
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if minx > maxx or miny > maxy or abs(den) < 1e-9:
        return
    xs, ys = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
    l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den
    l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den
    l2 = 1 - l0 - l1
    inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not inside.any():
        return
    us, vs = [q[0] for q in quad_uvs], [q[1] for q in quad_uvs]
    umin, umax, vmin, vmax = min(us), max(us), min(vs), max(vs)
    if umax - umin < 1e-6 or vmax - vmin < 1e-6:
        return
    u = l0 * UV[0][0] + l1 * UV[1][0] + l2 * UV[2][0]
    v = l0 * UV[0][1] + l1 * UV[1][1] + l2 * UV[2][1]
    z = l0 * z0 + l1 * z1 + l2 * z2
    ui = np.clip(np.floor(np.clip(u, umin, umax - 1e-3)), 0, tex.shape[1] - 1).astype(int)
    vi = np.clip(np.floor(np.clip(v, vmin, vmax - 1e-3)), 0, tex.shape[0] - 1).astype(int)
    texel = tex[vi, ui].astype(np.float32)
    sub = zbuf[miny:maxy + 1, minx:maxx + 1]
    ok = inside & (texel[..., 3] >= 26) & (z <= sub + 1e-4)
    if ok.any():
        region = img[miny:maxy + 1, minx:maxx + 1]
        region[ok, :3] = texel[ok, :3] * light
        region[ok, 3] = 255
        sub[ok] = z[ok]


def vanilla(path):
    """A vanilla texture from the Minecraft resources jar, for previews only (never written into the mod)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    art = os.path.join(root, "mods", "frost-escalation", "build", "moddev", "artifacts")
    cands = [os.path.join(art, f) for f in os.listdir(art)] if os.path.isdir(art) else []
    main = os.path.normpath(os.path.join(root, "..", "..", "..", "mods", "frost-escalation", "build", "moddev", "artifacts"))
    if os.path.isdir(main):
        cands += [os.path.join(main, f) for f in os.listdir(main)]
    for jar in cands:
        if jar.endswith("client-extra-aka-minecraft-resources.jar"):
            with zipfile.ZipFile(jar) as z:
                name = "assets/minecraft/textures/" + path
                if name in z.namelist():
                    with z.open(name) as f:
                        return np.array(Image.open(f).convert("RGBA"))
    return np.zeros((S, S, 4), np.uint8)


def hidden_type_groups(type_hat, prof_hat):
    show = prof_hat == "none" or (prof_hat == "partial" and type_hat != "full")
    return set() if show else {"head"}


def sheet(cells, path, cols):
    """cells: [(label, image)] laid out in a grid with labels."""
    cw = max(im.size[0] for _, im in cells)
    ch = max(im.size[1] for _, im in cells)
    rows = -(-len(cells) // cols)
    out = Image.new("RGB", (cols * cw, rows * (ch + 16)), (112, 130, 150))
    d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(cells):
        x, y = (i % cols) * cw, (i // cols) * (ch + 16)
        out.paste(im, (x + (cw - im.size[0]) // 2, y + 16), im)
        d.text((x + 4, y + 2), label, fill=(255, 255, 255))
    out.save(path)


# ---------------------------------------------------------------------------------------------------------- output
RES = os.path.join("mods", "frost-escalation", "src", "main", "resources", "assets")
HORDES = os.path.join("pack", "config", "hordes", "assets", "hordes", "textures", "entity", "zombie_wandering_trader.png")
SEED = {"taiga": 11, "tundra": 23, "settler": 37}


def build_types(zombie=False):
    out = {}
    for name, fn in TYPES.items():
        skin = Skin()
        fn(skin, np.random.default_rng(SEED[name] + (100 if zombie else 0)), zombie=zombie)
        out[name] = skin.image()
    return out


def write(img, root, rel, hat):
    path = os.path.join(root, RES, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    with open(path + ".mcmeta", "w", encoding="utf-8", newline="\n") as f:
        f.write('{\n  "villager": {\n    "hat": "%s"\n  }\n}\n' % hat)


def preview_types(types, path):
    base = vanilla("entity/villager/villager.png")
    cells = []
    for name, img in types.items():
        tex = np.array(img)
        layers = [(base, set()), (tex, set())]
        for label, yaw, baby in ((name, 0.45, False), ("back", math.pi + 0.45, False), ("side", 1.45, False), ("child", 0.6, True)):
            cells.append((label, render(VILLAGER_MODEL, layers, yaw=yaw, scale=6, baby=baby)))
        small = render(VILLAGER_MODEL, layers, yaw=0.45, scale=2)
        cells.append(("real size", small))
        flat = Image.new("RGBA", (S * 4, S * 4), (60, 60, 66, 255))
        big = img.resize((S * 4, S * 4), Image.NEAREST)
        flat.alpha_composite(big)
        cells.append(("texture", flat))
    sheet(cells, path, 6)


def preview_professions(types, profs, path):
    base = vanilla("entity/villager/villager.png")
    badge = vanilla("entity/villager/profession_level/iron.png")
    cells = []
    for name, (img, hat, ns) in profs.items():
        for tname, timg in types.items():
            layers = [(base, set()), (np.array(timg), hidden_type_groups("full", hat)), (np.array(img), set()), (badge, set())]
            cells.append((f"{name} / {tname}", render(VILLAGER_MODEL, layers, yaw=0.4, scale=5)))
        layers = [(base, set()), (np.array(types["tundra"]), hidden_type_groups("full", hat)), (np.array(img), set()), (badge, set())]
        cells.append(("back", render(VILLAGER_MODEL, layers, yaw=math.pi + 0.5, scale=5)))
        cells.append(("real size", render(VILLAGER_MODEL, layers, yaw=0.4, scale=2)))
    sheet(cells, path, 5)


def preview_zombies(ztypes, zprofs, trader, path):
    base = vanilla("entity/zombie_villager/zombie_villager.png")
    badge = vanilla("entity/zombie_villager/profession_level/iron.png")
    cells = []
    for name, img in ztypes.items():
        layers = [(base, set()), (np.array(img), set())]
        cells.append((f"zombie {name}", render(ZOMBIE_MODEL, layers, yaw=0.45, scale=5)))
        cells.append(("back", render(ZOMBIE_MODEL, layers, yaw=math.pi + 0.45, scale=5)))
    for i, (name, (img, hat, ns)) in enumerate(zprofs.items()):
        t = list(ztypes)[i % 3]
        layers = [(base, set()), (np.array(ztypes[t]), hidden_type_groups("full", hat)), (np.array(img), set()), (badge, set())]
        cells.append((f"{name}/{t}", render(ZOMBIE_MODEL, layers, yaw=0.45, scale=5)))
    tr = np.array(trader)
    for label, yaw in (("wandering trader", 0.45), ("back", math.pi + 0.45), ("side", 1.45)):
        cells.append((label, render(VILLAGER_MODEL, [(tr, set())], yaw=yaw, scale=5)))
    sheet(cells, path, 6)


def build_zombies(types, profs):
    ztypes = {n: zombify(img, np.random.default_rng(SEED[n] + 500)) for n, img in types.items()}
    zprofs = {n: (zombify(img, np.random.default_rng(2000 + i), holes=False), hat, ns)
              for i, (n, (img, hat, ns)) in enumerate(profs.items())}
    return ztypes, zprofs


def build_trader():
    skin = Skin()
    wandering_trader(skin, np.random.default_rng(77))
    return skin.image()


def build_zombie_trader():
    """The wandering trader that The Hordes infects into a zombie villager with a texture of its own (the layers of type
    and profession are skipped for it, so this one is the whole skin)."""
    skin = Skin()
    wandering_trader(skin, np.random.default_rng(77), zombie=True)
    return zombify(skin.image(), np.random.default_rng(78), holes=False, hands="zombie_skin")


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i:i + 2]
    root = args[0] if args else "."
    types = build_types()
    for name, img in types.items():
        write(img, root, f"frostescalation/textures/entity/villager/type/{name}.png", "full")
    print(f"wrote {len(types)} villager types")
    profs = build_professions()
    for name, (img, hat, ns) in profs.items():
        write(img, root, f"{ns}/textures/entity/villager/profession/{name}.png", hat)
    print(f"wrote {len(profs)} professions")
    ztypes, zprofs = build_zombies(types, profs)
    for name, img in ztypes.items():
        write(img, root, f"frostescalation/textures/entity/zombie_villager/type/{name}.png", "full")
    for name, (img, hat, ns) in zprofs.items():
        write(img, root, f"{ns}/textures/entity/zombie_villager/profession/{name}.png", hat)
    print(f"wrote {len(ztypes)} zombie types and {len(zprofs)} zombie professions")
    trader = build_trader()
    path = os.path.join(root, RES, "minecraft", "textures", "entity", "wandering_trader.png")
    trader.save(path)
    print("wrote the wandering trader")
    hordes = os.path.join(root, HORDES)
    os.makedirs(os.path.dirname(hordes), exist_ok=True)
    build_zombie_trader().save(hordes)
    print("wrote the zombie wandering trader of The Hordes into the pack")
    if preview:
        os.makedirs(preview, exist_ok=True)
        preview_types(types, os.path.join(preview, "types.png"))
        preview_professions(types, profs, os.path.join(preview, "professions.png"))
        preview_zombies(ztypes, zprofs, trader, os.path.join(preview, "zombies.png"))
        print("preview in", preview)


if __name__ == "__main__":
    main()
