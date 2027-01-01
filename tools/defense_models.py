#!/usr/bin/env python3
"""Block models and 16x16 textures for the base defence ideas (Frost Escalation): concept now, assets later.

Usage: python tools/defense_models.py [out_dir] [--preview sheet.png]
Writes assets/frostescalation/models/block/defense/*.json and textures/block/defense/*.png under out_dir (default:
build/defense_assets, not the mod), so the board pictures and the later implementation use the same files. Pictures
are drawn by defense_preview.py with model_render.py (not the game). Deterministic.

Models are vanilla JSON: elements in pixels (1 block = 16, within -16..32), one rotation axis per element, angles
-45/-22.5/0/22.5/45 only (checked). A part that turns in the game (a turret head, a barrel, a bell) is its own model
around a pivot noted in PIVOTS; the block entity renderer turns it, the previews do the same with a matrix.

Textures follow item_art.py: ramps of eight tones from dark to light, the outline in the darkest tones of the
material (never black), light from the top left (bright top/left edges, shade bottom/right), shadows lean cold and
lights warm. What the furnace and ruin work taught applies here too:
- big calm areas, detail at seams, corners and bolts; rust and soot come out of seams, not all over a plate;
- a round thing (gear, drum top, lens) is drawn symmetric;
- every texture has to read at real size on a wall of blocks, not only enlarged.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

NS = "frostescalation"
TEX_DIR = "block/defense"

RAMPS = {
    # metals
    "andesite": "1c201f 2a302e 3b423f 4f5753 666f6a 808984 9ea69f c3c9c1",
    "brass": "3f1f17 63381e 8a5628 b47f34 d8a946 f2cc68 fde89f fffade",
    "gunmetal": "15161c 20222a 2c2f38 3a3e49 4a4f5b 5e6472 7a8190 9aa1ae",
    "steel": "22242c 363a45 515764 6e7583 9098a5 b5bdc7 d8dee3 f7fafa",
    "copper": "40191a 66281f 933f29 bc5c38 dd8354 f4ad7f fdd8b8 fff5e6",
    "iron": "1c1a1d 2b282b 3d393a 524c4b 665e5b 797069 958b83 c8beb2",
    "frost_steel": "19213a 283658 3d5079 56709c 7691ba 9db6d4 c6d8e9 eef6fc",
    "rust": "231314 3a201b 543024 693d2b 7b4a33 8d593c a4704c cf9f72",
    # wood and rope
    "spruce": "1e130d 2f1f16 432d20 573b2a 6c4b35 845d42 a07552 bf9468",
    "log": "1a120c 2a1c13 3b281b 4d3524 5f432e 73533a 8a6649 a68062",
    "rope": "2c2115 463622 624d31 7e6640 9a7f52 b49968 cdb384 e6d1a8",
    "leather": "2a130c 461f12 66301b 874425 a65b33 c27a48 daa06a f0c896",
    # stone and the like
    "stone": "1d1d22 2c2c32 3d3d44 515158 67666d 7e7d83 9a989d bbb9bc",
    "mortar": "2e2a26 423d37 57514a 6d665e 837c72 9a9387 b2ac9f ccc7bb",
    "field": "221d1b 332b27 463b35 5b4d44 716055 887466 a18c7b bfab97",
    "concrete": "26272a 36383b 4a4c50 5e6165 74777b 8b8e92 a5a8ab c4c6c8",
    "snow": "5f6f86 7788a0 90a1b8 a9b9cc c1cfdd d7e2ec e9f0f6 f9fcfe",
    "ice": "16324f 24557f 3a82b0 5fafd6 8fd3ec bfeaf7 e4f9fd ffffff",
    # paint, glass, glow
    "red": "2a0a0f 4d0f17 7b1a20 a52a28 c64235 e0664b f8a58c ffdccb",
    "hazard": "3a2806 5c420a 876210 b4861a d9a82a eec546 f9df79 fff2b6",
    "glass": "1a2230 2c384a 45576c 6a8296 93afc0 bcd5df e0f0f4 ffffff",
    "amber": "3a0f12 6b1a14 a3301a d4531f f07f2a fbb040 ffdc74 fff6c4",
    "cyan": "0b2745 0f4a75 157cae 22b0da 5adaf4 a2f0fb dcfbff ffffff",
    "rubber": "0f0f12 18181c 222227 2c2c32 38383f 46464e 57575f 6b6b73",
}


def tones(name):
    return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in RAMPS[name].split()]


def _hash(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


class Tex:
    """A 16x16 (or bigger) canvas painted with ramp tones: paint(ramp, index) everywhere, index 0 = darkest."""

    def __init__(self, w=16, h=16):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), dtype=np.uint8)
        self.idx = np.full((h, w), -1, dtype=np.int16)  # tone index last painted (for shading passes)
        self.ramp = np.empty((h, w), dtype=object)

    def px(self, x, y, ramp, i, alpha=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = max(0, min(7, int(i)))
            self.a[y, x, :3] = tones(ramp)[i]
            self.a[y, x, 3] = alpha
            self.idx[y, x] = i
            self.ramp[y, x] = ramp

    def clear(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = 0
            self.idx[y, x] = -1
            self.ramp[y, x] = None

    def rect(self, x0, y0, x1, y1, ramp, i, alpha=255):
        """Filled rectangle, corners inclusive."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, ramp, i, alpha)

    def hline(self, x0, x1, y, ramp, i):
        self.rect(x0, y, x1, y, ramp, i)

    def vline(self, x, y0, y1, ramp, i):
        self.rect(x, y0, x, y1, ramp, i)

    def frame(self, x0, y0, x1, y1, ramp, light, dark, corner=None):
        """Outline of a rectangle lit from the top left: light top and left, dark bottom and right."""
        self.hline(x0, x1, y0, ramp, light)
        self.vline(x0, y0, y1, ramp, light)
        self.hline(x0, x1, y1, ramp, dark)
        self.vline(x1, y0, y1, ramp, dark)
        if corner is not None:
            self.px(x1, y0, ramp, corner)
            self.px(x0, y1, ramp, corner)

    def panel(self, x0, y0, x1, y1, ramp, base, raised=True, step=2):
        """A panel with a one pixel bevel: raised = lit top/left edge, sunk = shaded top/left edge."""
        self.rect(x0, y0, x1, y1, ramp, base)
        hi, lo = (base + step, base - step) if raised else (base - step, base + 1)
        self.frame(x0, y0, x1, y1, ramp, hi, lo, corner=base)

    def rivet(self, x, y, ramp, base=4):
        """A round rivet head, 2x2: lit top left, shaded bottom right, a soft shadow under it."""
        self.px(x, y, ramp, base + 3)
        self.px(x + 1, y, ramp, base + 1)
        self.px(x, y + 1, ramp, base + 1)
        self.px(x + 1, y + 1, ramp, base - 1)

    def bolt(self, x, y, ramp, base=4):
        """A one pixel bolt head with a highlight, for tight spots."""
        self.px(x, y, ramp, base + 2)
        self.px(x + 1, y + 1, ramp, base - 2)

    def grain(self, x0, y0, x1, y1, ramp, base, seed, amount=0.18, spread=1):
        """Sparse darker and lighter pixels (wear, casting grain), deterministic; keeps big areas calm."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                r = _hash(x, y, seed)
                if r < amount / 2:
                    self.px(x, y, ramp, base - spread)
                elif r > 1 - amount / 2:
                    self.px(x, y, ramp, base + spread)

    def shade_rows(self, x0, y0, x1, y1, ramp, tones_by_row):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, ramp, tones_by_row[(y - y0) % len(tones_by_row)])

    def shade_cols(self, x0, y0, x1, y1, ramp, tones_by_col):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, ramp, tones_by_col[(x - x0) % len(tones_by_col)])

    def sprite(self, rows, palette, x0=0, y0=0):
        """Hand-drawn pixels: rows of characters, palette char -> (ramp, index) or None for transparent; '.' skips."""
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "." or ch == " ":
                    continue
                v = palette[ch]
                if v is None:
                    self.clear(x0 + x, y0 + y)
                else:
                    self.px(x0 + x, y0 + y, v[0], v[1])

    def image(self):
        return Image.fromarray(self.a, "RGBA")


def symmetric(img, name):
    """Round parts must be the same when flipped both ways and turned (alpha shape), like ROUND in item_art.py."""
    a = np.asarray(img)[..., 3] > 0
    assert (a == a[:, ::-1]).all() and (a == a[::-1, :]).all() and (a == a.T).all(), name + " is not symmetric"


TEXTURES = {}


def texture(fn):
    TEXTURES[fn.__name__] = fn
    return fn


def ref(name):
    return f"{NS}:{TEX_DIR}/{name}"


# ------------------------------------------------------------------ textures: shared kit
@texture
def andesite_plate():
    """Plain andesite alloy plate: calm middle, lit top/left edge, darker bottom/right edge, a little cast grain."""
    t = Tex()
    t.rect(0, 0, 15, 15, "andesite", 4)
    t.grain(1, 1, 14, 14, "andesite", 4, seed=11, amount=0.14)
    t.frame(0, 0, 15, 15, "andesite", 6, 2, corner=4)
    t.hline(1, 14, 1, "andesite", 5)
    t.vline(1, 1, 14, "andesite", 5)
    return t


@texture
def steel_dark():
    """Plain dark steel for small parts: collars, brackets, rods."""
    t = Tex()
    t.rect(0, 0, 15, 15, "gunmetal", 3)
    t.grain(0, 0, 15, 15, "gunmetal", 3, seed=7, amount=0.1)
    t.hline(0, 15, 0, "gunmetal", 5)
    t.vline(0, 0, 15, "gunmetal", 4)
    return t


# ------------------------------------------------------------------ textures: nailgun
UV = {}  # atlas regions: UV[texture][region] = [u0, v0, u1, v1]


def region(tex_name, name, x0, y0, w, h):
    UV.setdefault(tex_name, {})[name] = [x0, y0, x0 + w, y0 + h]


def plate_region(t, x0, y0, w, h, ramp, base=4, lit=2, dark=2):
    """A small plate face: lit top and left edge, shaded bottom and right edge (a raised panel at real size)."""
    x1, y1 = x0 + w - 1, y0 + h - 1
    t.rect(x0, y0, x1, y1, ramp, base)
    t.hline(x0, x1, y0, ramp, base + lit)
    t.vline(x0, y0 + 1, y1, ramp, base + 1)
    t.vline(x1, y0 + 1, y1, ramp, base - 1)
    t.hline(x0, x1, y1, ramp, base - dark)
    t.px(x1, y0, ramp, base + 1)


def disc(t, x0, y0, d, paint):
    """Octagon-shaped disc d x d at (x0, y0): paint(x, y, r) with r = distance from the centre in pixels, for every
    pixel inside; the cut corners stay transparent (flat faces of round parts)."""
    c = (d - 1) / 2
    cut = max(1, round(d * 0.2))
    for y in range(d):
        for x in range(d):
            if min(x, d - 1 - x) + min(y, d - 1 - y) < cut:
                continue
            paint(x0 + x, y0 + y, x - c, y - c)


@texture
def nailgun_gun():
    """Atlas of the gun: receiver side 8x7, top 7x8, back 7x7, barrel strip, barrel end, rod, lever."""
    t = Tex()
    n = "nailgun_gun"
    # receiver side (z along u, y along v): dark steel, lit top edge, two vents with lit lips, brass rivets
    region(n, "side", 0, 0, 8, 7)
    t.sprite([
        "66666665",
        "5B4444b3",
        "54000043",
        "54666643",
        "54000043",
        "5B6666b2",
        "22222221",
    ], {"6": ("gunmetal", 6), "5": ("gunmetal", 5), "4": ("gunmetal", 4), "3": ("gunmetal", 3),
        "2": ("gunmetal", 2), "1": ("gunmetal", 1), "0": ("gunmetal", 0), "B": ("brass", 6), "b": ("brass", 3)})
    # top (x along u, z along v): plate, a seam across, the canister seat darker
    region(n, "top", 0, 7, 7, 8)
    plate_region(t, 0, 7, 7, 8, "gunmetal", 4)
    t.rect(2, 9, 4, 11, "gunmetal", 2)
    t.hline(1, 5, 13, "gunmetal", 2)
    # back (x along u, y along v): plate with a bearing boss for the cog axle
    region(n, "back", 8, 0, 7, 7)
    plate_region(t, 8, 0, 7, 7, "gunmetal", 4)
    t.rect(10, 2, 12, 4, "steel", 4)
    t.px(10, 2, "steel", 6)
    t.px(12, 4, "steel", 2)
    t.px(11, 3, "gunmetal", 0)
    # barrel strip: lit and shaded column, a darker band every five pixels, bright at the muzzle
    region(n, "barrel", 14, 0, 2, 16)
    for y in range(16):
        ring = y % 5 == 4
        t.px(14, y, "steel", 3 if ring else 5)
        t.px(15, y, "steel", 1 if ring else 3)
    t.px(14, 0, "steel", 6)
    t.px(15, 0, "steel", 4)
    region(n, "barrel_end", 8, 8, 2, 2)
    t.px(8, 8, "steel", 4)
    t.px(9, 8, "steel", 2)
    t.px(8, 9, "steel", 2)
    t.px(9, 9, "gunmetal", 0)
    region(n, "rod", 12, 8, 1, 8)
    t.vline(12, 8, 15, "steel", 4)
    region(n, "lever", 10, 8, 1, 6)
    t.vline(10, 8, 13, "red", 4)
    t.px(10, 8, "red", 6)
    return t


@texture
def nailgun_clamp():
    """Round clamps of the barrel cluster (6x6, symmetric): dark steel with a brass rim and the four barrels passing
    through; and a band for the clamp rims."""
    t = Tex()

    def face(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        lit = dx + dy < 0
        if r > 2.0:
            t.px(x, y, "brass", 5 if lit else 3)
        else:
            t.px(x, y, "gunmetal", 4 if lit else 3)
        if 0.4 <= abs(dx) <= 1.6 and 0.4 <= abs(dy) <= 1.6:
            t.px(x, y, "steel", 5 if (dx < 0 and dy < 0) else 3)

    disc(t, 0, 0, 6, face)
    region("nailgun_clamp", "front", 0, 0, 6, 6)
    symmetric(_crop_alpha(t, 0, 0, 6), "nailgun_clamp front")
    region("nailgun_clamp", "band", 0, 8, 16, 1)
    t.hline(0, 15, 8, "brass", 4)
    t.hline(0, 15, 9, "brass", 3)
    return t


def _crop_alpha(t, x0, y0, d):
    return Image.fromarray(t.a[y0:y0 + d, x0:x0 + d], "RGBA")


@texture
def nail_canister():
    """The nail coil canister on top: lid 6x6 (symmetric) with a brass rim and a knob, side band with a window on
    the copper coil of nails."""
    t = Tex()

    def lid(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        tone = 5 if dx + dy < 0 else 3
        if r > 2.0:
            t.px(x, y, "brass", tone + 1)
        else:
            t.px(x, y, "steel", 5 if dx + dy < 0 else 3)
        if abs(dx) <= 0.5 and abs(dy) <= 0.5:
            t.px(x, y, "brass", 6 if dx < 0 and dy < 0 else 4)

    disc(t, 0, 0, 6, lid)
    region("nail_canister", "lid", 0, 0, 6, 6)
    symmetric(_crop_alpha(t, 0, 0, 6), "nail_canister lid")
    # side band: 3 rows (brass lip, steel with coil window, brass lip) along 16 px
    region("nail_canister", "side", 0, 8, 16, 3)
    t.hline(0, 15, 8, "brass", 5)
    for x in range(16):
        if 3 <= x % 8 <= 5:
            t.px(x, 9, "copper", 5 if x % 2 else 4)
        else:
            t.px(x, 9, "steel", 4)
    t.hline(0, 15, 10, "brass", 3)
    return t


@texture
def nailgun_yoke():
    """The yoke that carries the gun: andesite side plates with a small brass trunnion boss and two bolts."""
    t = Tex()
    region("nailgun_yoke", "side", 0, 0, 6, 8)
    t.sprite([
        "776665",
        "7b4444",
        "644443",
        "64BBb3",
        "64BCb3",
        "64bbb3",
        "6b4443",
        "333332",
    ], {"7": ("andesite", 7), "6": ("andesite", 6), "5": ("andesite", 5), "4": ("andesite", 4),
        "3": ("andesite", 2), "2": ("andesite", 1), "b": ("andesite", 2), "B": ("brass", 6), "C": ("brass", 3)})
    t.px(1, 1, "andesite", 6)
    t.px(1, 6, "andesite", 6)
    t.px(2, 2, "andesite", 2)
    t.px(2, 7, "andesite", 2)
    region("nailgun_yoke", "edge", 8, 0, 2, 8)
    t.vline(8, 0, 7, "andesite", 6)
    t.vline(9, 0, 7, "andesite", 4)
    region("nailgun_yoke", "bridge", 0, 8, 8, 6)
    plate_region(t, 0, 8, 8, 6, "andesite", 4)
    t.px(1, 9, "andesite", 7)
    t.px(6, 12, "andesite", 2)
    return t


@texture
def nailgun_cog():
    """Brass for the little drive cog and the ring gear: plain shaded brass, and a teeth strip (16 x 2) for gear
    rims: a lit tooth, a dark gap."""
    t = Tex()
    t.shade_rows(0, 0, 15, 13, "brass", [6, 5, 4, 3])
    region("nailgun_cog", "teeth", 0, 14, 16, 2)
    for x in range(16):
        t.px(x, 14, "brass", 6 if x % 2 == 0 else 2)
        t.px(x, 15, "brass", 4 if x % 2 == 0 else 2)
    return t


# ------------------------------------------------------------------ model builder
ANGLES = (-45.0, -22.5, 0.0, 22.5, 45.0)
FACES = ("north", "south", "east", "west", "up", "down")


def _r(v):
    return round(float(v), 4)


class Model:
    """Vanilla block model with named texture slots. box() takes faces as {face: spec}; a spec is a texture slot
    name, (slot, uv) or (slot, uv, rotation). Without uv the face gets the element's own extent inside 0..16."""

    def __init__(self, textures, particle=None):
        self.textures = dict(textures)
        self.textures["particle"] = ref(particle) if particle else next(iter(self.textures.values()))
        self.elements = []

    def box(self, frm, to, faces, rot=None, shade=True, name=None):
        frm, to = [_r(v) for v in frm], [_r(v) for v in to]
        for v in frm + to:
            assert -16 <= v <= 32, (name, frm, to)
        el = {"from": frm, "to": to, "faces": {}}
        if name:
            el["name"] = name
        if rot:
            axis, angle, origin = rot[:3]
            assert float(angle) in ANGLES, (name, angle)
            el["rotation"] = {"angle": angle, "axis": axis, "origin": [_r(v) for v in origin]}
            if len(rot) > 3 and rot[3]:
                el["rotation"]["rescale"] = True
        if not shade:
            el["shade"] = False
        if isinstance(faces, (str, tuple)):
            faces = {f: faces for f in FACES}
        for face, spec in faces.items():
            if spec is None:
                continue
            if isinstance(spec, str):
                spec = (spec,)
            slot = spec[0]
            uv = spec[1] if len(spec) > 1 and spec[1] is not None else self.auto_uv(face, frm, to)
            f = {"uv": [_r(v) for v in uv], "texture": "#" + slot}
            if len(spec) > 2 and spec[2]:
                f["rotation"] = spec[2]
            el["faces"][face] = f
        self.elements.append(el)
        return el

    @staticmethod
    def auto_uv(face, f, t):
        """The face's own size, placed at the texture's top left corner and clamped into it (a long barrel side
        samples the texture along its first 16 px)."""
        sx, sy, sz = (abs(t[i] - f[i]) for i in range(3))
        w, h = {"north": (sx, sy), "south": (sx, sy), "east": (sz, sy), "west": (sz, sy),
                "up": (sx, sz), "down": (sx, sz)}[face]
        w, h = min(16.0, w), min(16.0, h)
        # centre small faces in the texture (on whole texels) so edges keep their bevel
        u0, v0 = math.floor((16 - w) / 2), math.floor((16 - h) / 2)
        return [u0, v0, u0 + w, v0 + h]

    def octagon(self, axis, center, radius, start, end, side, caps=None, name=None):
        """An eight-sided prism along `axis` ('x', 'y' or 'z') from start to end: two crossed boxes for the four flat
        sides and two boxes turned +-45 degrees for the diagonal ones. center = the other two coordinates, radius =
        distance from the axis to a side. caps = {end face: slot}: a flat square just outside that end, for a disc
        texture with transparent corners (the boxes' own ends would flicker where they overlap)."""
        a = "xyz".index(axis)
        o1, o2 = [i for i in range(3) if i != a]
        hs = radius * math.tan(math.radians(22.5))
        ends = ("west", "east") if axis == "x" else (("down", "up") if axis == "y" else ("north", "south"))
        sides = {f: side for f in FACES if f not in ends}
        origin = [0.0, 0.0, 0.0]
        origin[a], origin[o1], origin[o2] = start, center[0], center[1]

        def part(w1, w2, rot=None):
            frm, to = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            frm[a], to[a] = start, end
            frm[o1], to[o1] = center[0] - w1, center[0] + w1
            frm[o2], to[o2] = center[1] - w2, center[1] + w2
            self.box(frm, to, sides, rot=rot, name=name)

        part(radius, hs)
        part(hs, radius)
        part(hs, radius, (axis, 45.0, origin))
        part(hs, radius, (axis, -45.0, origin))
        for face, spec in (caps or {}).items():
            at = end + 0.01 if face == ends[1] else start - 0.01
            frm, to = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            frm[a] = to[a] = at
            frm[o1], to[o1] = center[0] - radius, center[0] + radius
            frm[o2], to[o2] = center[1] - radius, center[1] + radius
            if isinstance(spec, str):
                d = 2 * radius
                u0 = math.floor((16 - d) / 2)
                spec = (spec, [u0, u0, u0 + d, u0 + d])
            self.box(frm, to, {face: spec}, name=name)

    def rod(self, frm, to, axis, slot, strip, ends=None, name=None):
        """A long box along `axis` wearing a strip texture on its four long faces: strip = [u0, v0, u1, v1] runs
        along v from the rod's start (north, west or top end) with its lit column at u0, laid so that the lit column
        is on top or on the left of every face. ends = {face: spec} for the end faces."""
        u0, v0, u1, v1 = strip
        if axis == "z":
            faces = {"up": (slot, [u0, v0, u1, v1]), "down": (slot, [u0, v1, u1, v0]),
                     "east": (slot, [u0, v0, u1, v1], 90), "west": (slot, [u1, v0, u0, v1], 270)}
        elif axis == "x":
            faces = {"up": (slot, [u0, v0, u1, v1], 270), "down": (slot, [u1, v0, u0, v1], 270),
                     "north": (slot, [u1, v0, u0, v1], 90), "south": (slot, [u0, v0, u1, v1], 270)}
        else:
            faces = {f: (slot, [u0, v0, u1, v1]) for f in ("north", "south", "east", "west")}
        faces.update(ends or {})
        return self.box(frm, to, faces, name=name)

    def json(self):
        return {"textures": {k: (v if ":" in v or k == "particle" else v) for k, v in self.textures.items()},
                "elements": self.elements}


MODELS = {}
PIVOTS = {}  # model name -> pivot in block pixels the renderer turns it around


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


def slots(**names):
    return {k: ref(v) for k, v in names.items()}


# ------------------------------------------------------------------ nailgun (Т1, Create)
@texture
def nailgun_casing():
    """Half-height casing of the base (16 x 8 faces): andesite frame with corner bolts round spruce boards; the front
    region has the nail intake, the back region the brass bushing for the Create shaft."""
    t = Tex()

    def casing(y0):
        t.rect(0, y0, 15, y0 + 7, "andesite", 4)
        t.hline(0, 15, y0, "andesite", 6)
        t.vline(0, y0, y0 + 7, "andesite", 5)
        t.vline(15, y0, y0 + 7, "andesite", 2)
        t.hline(0, 15, y0 + 7, "andesite", 1)
        t.px(15, y0, "andesite", 4)
        for y in range(y0 + 2, y0 + 6):
            for x in range(2, 14):
                t.px(x, y, "spruce", 4 if (y - y0) in (2, 3) else 3)
        t.hline(2, 13, y0 + 4, "spruce", 1)
        t.hline(2, 13, y0 + 2, "spruce", 2)
        t.vline(2, y0 + 2, y0 + 5, "spruce", 2)
        t.grain(3, y0 + 3, 13, y0 + 5, "spruce", 3, seed=y0 + 5, amount=0.22)
        t.hline(1, 14, y0 + 1, "andesite", 3)
        t.hline(1, 14, y0 + 6, "andesite", 5)
        t.vline(1, y0 + 1, y0 + 6, "andesite", 3)
        t.vline(14, y0 + 1, y0 + 6, "andesite", 5)
        for x in (1, 13):
            t.rivet(x, y0 + 1, "andesite", 4)
            t.rivet(x, y0 + 5, "andesite", 4)

    casing(0)
    region("nailgun_casing", "side", 0, 0, 16, 8)
    casing(8)
    region("nailgun_casing", "front", 0, 8, 16, 8)
    t.rect(3, 10, 12, 13, "brass", 4)
    t.hline(3, 12, 10, "brass", 6)
    t.vline(3, 10, 13, "brass", 5)
    t.hline(3, 12, 13, "brass", 2)
    t.vline(12, 11, 13, "brass", 3)
    t.hline(4, 11, 11, "gunmetal", 0)
    t.hline(4, 11, 12, "gunmetal", 1)
    for x in (5, 8, 10):
        t.px(x, 11, "steel", 2)
    return t


@texture
def nailgun_casing_back():
    """Back of the base (16 x 8): the casing with the round brass bushing of the Create shaft."""
    t = Tex()
    src = nailgun_casing()
    t.a[:8] = src.a[:8]
    region("nailgun_casing_back", "back", 0, 0, 16, 8)

    def bush(x, y, dx, dy):
        r = math.hypot(dx, dy)
        if r <= 1.6:
            t.px(x, y, "gunmetal", 0)
        else:
            t.px(x, y, "brass", 6 if dx + dy < -1 else (2 if dx + dy > 1 else 4))

    disc(t, 5, 1, 6, bush)
    return t


@model
def nailgun_base():
    """Fixed part: a half-height andesite casing (nail intake in front, the shaft bushing at the back), a top plate
    and the brass ring gear the head turns on."""
    m = Model(slots(casing="nailgun_casing", back="nailgun_casing_back", plate="andesite_plate",
                    teeth="nailgun_cog"), particle="andesite_plate")
    c = UV["nailgun_casing"]
    m.box((0, 0, 0), (16, 8, 16), {"north": ("casing", c["front"]), "south": ("back", UV["nailgun_casing_back"]["back"]),
                                   "east": ("casing", c["side"]), "west": ("casing", c["side"]),
                                   "up": "plate", "down": "plate"}, name="casing")
    m.box((1, 8, 1), (15, 9, 15), {"north": ("plate", [1, 14, 15, 15]), "south": ("plate", [1, 14, 15, 15]),
                                   "east": ("plate", [1, 14, 15, 15]), "west": ("plate", [1, 14, 15, 15]),
                                   "up": ("plate", [1, 1, 15, 15])}, name="top plate")
    tu = UV["nailgun_cog"]["teeth"]
    m.octagon("y", (8, 8), 6.0, 9, 10.5, ("teeth", [tu[0], tu[1], tu[0] + 5, tu[1] + 1.5]),
              caps={"up": ("teeth", [0, 0, 12, 12])}, name="ring gear")
    return m


@model
def nailgun_head():
    """Turns about PIVOTS (yaw): swivel collar, a bridge and two andesite yoke plates with brass trunnion bosses."""
    m = Model(slots(yoke="nailgun_yoke", steel="steel_dark", plate="andesite_plate"), particle="nailgun_yoke")
    y = UV["nailgun_yoke"]
    m.octagon("y", (8, 8), 5.0, 10.5, 11.5, ("steel", [0, 0, 4, 1]), caps={"up": ("steel", [0, 0, 10, 10])},
              name="collar")
    m.box((3, 11.5, 5), (13, 12.5, 12), {"up": ("yoke", [0, 8, 8, 14]), "down": ("yoke", [0, 8, 8, 14]),
                                        "north": ("yoke", [0, 13, 8, 14]), "south": ("yoke", [0, 13, 8, 14]),
                                        "east": ("yoke", [0, 13, 6, 14]), "west": ("yoke", [0, 13, 6, 14])},
          name="bridge")
    for x0 in (2.5, 11.5):
        m.box((x0, 12.5, 6), (x0 + 2, 20.5, 12), {"east": ("yoke", y["side"]), "west": ("yoke", y["side"]),
                                                "north": ("yoke", y["edge"]), "south": ("yoke", y["edge"]),
                                                "up": ("yoke", [8, 0, 10, 6])}, name="yoke plate")
    return m


@model
def nailgun_gun():
    """Pitches about PIVOTS inside the yoke: receiver with vents, four barrels round a rod held by two clamps (the
    Create drive spins the cluster through the cog at the back), the nail coil canister on top, a red cocking lever,
    a front sight."""
    m = Model(slots(gun="nailgun_gun", clamp="nailgun_clamp", can="nail_canister", cog="nailgun_cog",
                    steel="steel_dark"), particle="nailgun_gun")
    g, c, k, cg = UV["nailgun_gun"], UV["nailgun_clamp"], UV["nail_canister"], UV["nailgun_cog"]
    m.box((4.5, 12.5, 6.5), (11.5, 19.5, 14.5), {"east": ("gun", g["side"]), "west": ("gun", g["side"]),
                                              "up": ("gun", g["top"]), "down": ("gun", g["top"]),
                                              "south": ("gun", g["back"]), "north": ("gun", g["back"])},
          name="receiver")
    for x0 in (3.5, 11.5):
        m.box((x0, 15.5, 9.5), (x0 + 1, 16.5, 10.5), "cog", name="trunnion")
    for cx in (6.75, 9.25):
        for cy in (14.75, 17.25):
            m.rod((cx - 0.75, cy - 0.75, -9), (cx + 0.75, cy + 0.75, 6.5), "z", "gun", g["barrel"],
                  ends={"north": ("gun", g["barrel_end"])}, name="barrel")
    m.rod((7.5, 15.5, -8.5), (8.5, 16.5, 6.5), "z", "gun", g["rod"], name="rod")
    for z0 in (-8.0, -2.5):
        m.octagon("z", (8, 16), 3.0, z0, z0 + 1, ("clamp", c["band"]),
                  caps={"north": ("clamp", c["front"]), "south": ("clamp", c["front"])}, name="clamp")
    # drive cog at the back, on the axis of the cluster
    m.octagon("z", (8, 16), 1.5, 14.5, 16, "cog", caps={"south": "cog"}, name="cog hub")
    for ang in (0.0, 45.0, -45.0):
        m.box((4.5, 15.5, 14.7), (11.5, 16.5, 15.7), {f: ("cog", cg["teeth"]) for f in FACES},
              rot=("z", ang, (8, 16, 14.7)) if ang else None, name="tooth")
    m.box((7.5, 12.5, 14.7), (8.5, 19.5, 15.7), {f: ("cog", cg["teeth"]) for f in FACES}, name="tooth")
    # canister with a feed chute into the receiver
    m.box((7, 19.5, 9), (9, 20, 12), "steel", name="chute")
    m.octagon("y", (8, 10.5), 3.0, 20, 23, ("can", k["side"]), caps={"up": ("can", k["lid"])}, name="canister")
    # cocking lever on the right, front sight on the front clamp
    m.box((11.5, 17, 12), (12.2, 20.5, 12.7), {f: ("gun", g["lever"]) for f in FACES},
          rot=("x", 22.5, (11.8, 17, 12.3)), name="lever")
    m.box((7.6, 19, -7.9), (8.4, 20.2, -7.3), "cog", name="front sight")
    return m


PIVOTS["nailgun_head"] = (8, 10.5, 8)
PIVOTS["nailgun_gun"] = (8, 16, 10.5)


# ------------------------------------------------------------------ «Кипяток» (Т2, теплосеть)
def strip(t, x0, y0, w, h, ramp, cols, rings=(), ring_dark=2, rivets=None, rivet_ramp=None):
    """A cylinder side laid flat: tones per column (lit to shaded across the width), darker ring rows, optional
    rivet rows (every rivets[1] pixels on row rivets[0])."""
    for y in range(h):
        for x in range(w):
            t.px(x0 + x, y0 + y, ramp, cols[x % len(cols)] - (ring_dark if y in rings else 0))
    if rivets:
        row, step = rivets
        for y in range(1, h - 1, step):
            t.px(x0 + row, y0 + y, rivet_ramp or ramp, 7)


@texture
def steam_copper():
    """Copper of the boiler tank: a side strip 4 x 12 with a seam and rivets, the domed end 8x8 (symmetric) with a
    flange bolt ring, a pipe strip 3 x 16 for the loop pipe."""
    t = Tex()
    n = "steam_copper"
    region(n, "side", 0, 0, 4, 12)
    strip(t, 0, 0, 4, 12, "copper", [5, 6, 5, 4], rings=(0, 11), ring_dark=2, rivets=(0, 3), rivet_ramp="copper")
    for y in range(1, 11, 3):
        t.px(1, y + 1, "copper", 3)

    def end(x, y, dx, dy):
        r = math.hypot(dx, dy)
        lit = dx + dy < 0
        tone = 6 if r < 1.2 else (5 if r < 2.4 else 4)
        if r > 3.0:
            tone = 5 if lit else 3
        if not lit and r >= 1.2:
            tone -= 1
        t.px(x, y, "copper", tone)
        if 2.6 < r < 3.2 and (abs(dx) < 0.6 or abs(dy) < 0.6 or abs(abs(dx) - abs(dy)) < 0.6):
            t.px(x, y, "brass", 6 if lit else 4)

    disc(t, 4, 0, 8, end)
    region(n, "end", 4, 0, 8, 8)
    symmetric(_crop_alpha(t, 4, 0, 8), "steam_copper end")
    region(n, "pipe", 13, 0, 3, 16)
    strip(t, 13, 0, 3, 16, "copper", [6, 5, 3], rings=(0, 7, 15))
    return t


@texture
def steam_brass():
    """Brass of the cannon: nozzle strip 3 x 16 with rings, the mouth 6x6 (a bright rim round a dark throat), a
    band strip 16 x 2, the safety valve cap."""
    t = Tex()
    n = "steam_brass"
    region(n, "nozzle", 0, 0, 3, 16)
    strip(t, 0, 0, 3, 16, "brass", [6, 5, 3], rings=(0, 5, 10, 15), ring_dark=2)

    def mouth(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        lit = dx + dy < 0
        if r > 1.6:
            t.px(x, y, "brass", 6 if lit else 4)
        elif r > 0.6:
            t.px(x, y, "gunmetal", 1)
        else:
            t.px(x, y, "gunmetal", 0)

    disc(t, 4, 0, 6, mouth)
    region(n, "mouth", 4, 0, 6, 6)
    symmetric(_crop_alpha(t, 4, 0, 6), "steam_brass mouth")
    region(n, "band", 0, 14, 16, 2)
    t.hline(0, 15, 14, "brass", 6)
    t.hline(0, 15, 15, "brass", 3)
    for x in range(1, 16, 4):
        t.px(x, 14, "brass", 7)
    region(n, "plain", 10, 0, 6, 6)
    t.shade_rows(10, 0, 15, 5, "brass", [6, 5, 5, 4, 4, 3])
    return t


@texture
def steam_gauge():
    """Pressure gauge 6x6 (round face: cream dial, dark rim, red sector, black needle) and a red hand wheel 6x6."""
    t = Tex()

    # a light face, a brass rim, one red needle from the centre to the upper right: no other dark pixels inside, or
    # the dial turns into a face
    t.sprite([
        "..BB..",
        ".Bccb.",
        "BccrcB",
        "Bcrccb",
        ".bccb.",
        "..bb..",
    ], {"B": ("brass", 6), "b": ("brass", 3), "c": ("rope", 7), "r": ("red", 4)})
    region("steam_gauge", "dial", 0, 0, 6, 6)

    def wheel(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        lit = dx + dy < 0
        if r > 1.6 or abs(dx) < 0.6 or abs(dy) < 0.6:
            t.px(x, y, "red", 5 if lit else 3)
        if r < 0.6:
            t.px(x, y, "brass", 6)

    disc(t, 8, 0, 6, wheel)
    region("steam_gauge", "wheel", 8, 0, 6, 6)
    symmetric(_crop_alpha(t, 8, 0, 6), "steam_gauge wheel")
    region("steam_gauge", "rim", 0, 8, 16, 1)
    t.hline(0, 15, 8, "red", 3)
    return t


@texture
def cast_iron():
    """Cast iron of the swivel base and the yoke: dark plate with a lit edge, a row of bolts along the top and the
    bottom (16 x 6 side), a plain plate region, a yoke plate with a brass boss."""
    t = Tex()
    n = "cast_iron"
    region(n, "side", 0, 0, 16, 6)
    t.rect(0, 0, 15, 5, "iron", 3)
    t.grain(0, 1, 15, 4, "iron", 3, seed=41, amount=0.16)
    t.hline(0, 15, 0, "iron", 6)
    t.hline(0, 15, 5, "iron", 1)
    for x in range(2, 15, 4):
        t.px(x, 1, "iron", 6)
        t.px(x + 1, 2, "iron", 1)
        t.px(x, 3, "iron", 6)
        t.px(x + 1, 4, "iron", 1)
    region(n, "plate", 0, 6, 16, 10)
    plate_region(t, 0, 6, 16, 10, "iron", 3)
    t.grain(1, 7, 14, 14, "iron", 3, seed=43, amount=0.14)
    return t


@model
def steam_cannon_base():
    """Fixed part: a cast iron swivel base (16 x 6 x 16) with a flange at the back for the heat main (a copper
    stub the size of a heat pipe), a brass turntable ring."""
    m = Model(slots(iron="cast_iron", cu="steam_copper", brass="steam_brass"), particle="cast_iron")
    i, c, b = UV["cast_iron"], UV["steam_copper"], UV["steam_brass"]
    m.box((0, 0, 0), (16, 6, 16), {"north": ("iron", i["side"]), "south": ("iron", i["side"]),
                                   "east": ("iron", i["side"]), "west": ("iron", i["side"]),
                                   "up": ("iron", [0, 6, 16, 16]), "down": ("iron", [0, 6, 16, 16])}, name="base")
    m.rod((5, 0, 16), (11, 6, 17.5), "z", "cu", c["pipe"], name="pipe stub")
    m.box((4, -0.5, 15.5), (12, 6.5, 16.5), ("brass", b["plain"]), name="flange")
    m.octagon("y", (8, 8), 6.5, 6, 7, ("brass", b["band"]), caps={"up": ("brass", b["plain"])}, name="turntable")
    return m


@model
def steam_cannon_head():
    """Turns (yaw): a plate on the turntable, two iron saddles and the copper pressure tank lying on them with two
    brass bands, a pressure gauge on the right, a red hand wheel on the left, a safety valve with a weighted lever on
    top, the ball joint of the nozzle in front and the steam feed from below at the back."""
    m = Model(slots(iron="cast_iron", cu="steam_copper", brass="steam_brass", gauge="steam_gauge"),
              particle="steam_copper")
    i, c, b, g = UV["cast_iron"], UV["steam_copper"], UV["steam_brass"], UV["steam_gauge"]
    m.octagon("y", (8, 8), 6.0, 7, 8, ("iron", [0, 6, 5, 7]), caps={"up": ("iron", i["plate"])}, name="plate")
    for z0 in (4.0, 11.0):
        m.box((3, 8, z0), (13, 10.5, z0 + 2), {f: ("iron", [0, 6, 10, 8.5]) for f in FACES}, name="saddle")
        m.box((2.5, 9.5, z0 - 0.2), (4, 12, z0 + 2.2), ("iron", [0, 6, 1.5, 8.5]), name="saddle cheek")
        m.box((12, 9.5, z0 - 0.2), (13.5, 12, z0 + 2.2), ("iron", [0, 6, 1.5, 8.5]), name="saddle cheek")
    # tank along z, radius 4 round (8, 14)
    m.octagon("z", (8, 14), 4.0, 2, 15, ("cu", c["side"]), caps={"north": ("cu", c["end"]), "south": ("cu", c["end"])},
              name="tank")
    for z0 in (6.5, 11.0):
        m.octagon("z", (8, 14), 4.4, z0, z0 + 1.2, ("brass", b["band"]),
                  caps={"north": ("brass", b["plain"]), "south": ("brass", b["plain"])}, name="band")
    # gauge on the right side: a round brass case on a stem, the dial facing out
    m.box((12, 14.5, 12.5), (13, 15.5, 13.5), ("brass", b["plain"]), name="gauge stem")
    m.octagon("x", (16.5, 13), 3.0, 12.8, 14.2, ("brass", b["band"]),
              caps={"east": ("gauge", g["dial"]), "west": ("brass", b["plain"])}, name="gauge")
    # hand wheel on the left on a spindle
    m.box((2.5, 13.5, 8), (4, 14.5, 9), ("brass", b["plain"]), name="spindle")
    m.box((1.8, 11, 5.5), (2.5, 17, 11.5), {"east": ("gauge", g["wheel"]), "west": ("gauge", g["wheel"]),
                                           "north": ("gauge", g["rim"]), "south": ("gauge", g["rim"]),
                                           "up": ("gauge", g["rim"]), "down": ("gauge", g["rim"])}, name="hand wheel")
    # safety valve: a little cylinder and a lever with a weight
    m.octagon("y", (8, 12.5), 1.0, 17.5, 20, ("brass", b["plain"]), caps={"up": ("brass", [10, 0, 12, 2])},
              name="safety valve")
    m.box((7.6, 19.8, 8.5), (8.4, 20.4, 13.5), ("brass", b["plain"]), name="valve lever")
    m.box((7.2, 19.2, 7.8), (8.8, 20.8, 9.2), ("iron", [0, 6, 2, 8]), name="weight")
    # steam feed: from the flange under the back of the tank up into it
    m.rod((7, 7, 14), (9, 10, 16), "y", "cu", c["pipe"], name="feed")
    # ball joint of the nozzle
    m.octagon("z", (8, 14), 2.6, 0, 2, ("brass", b["nozzle"]), caps={"north": ("brass", b["plain"])}, name="joint")
    return m


@model
def steam_cannon_gun():
    """The nozzle, pitching about PIVOTS (the ball joint): a stepped brass nozzle with a band and a flared mouth."""
    m = Model(slots(brass="steam_brass", cu="steam_copper"), particle="steam_brass")
    b = UV["steam_brass"]
    m.octagon("z", (8, 14), 2.0, -6, 0.5, ("brass", b["nozzle"]), name="nozzle")
    m.octagon("z", (8, 14), 2.4, -3, -2, ("brass", b["band"]),
              caps={"north": ("brass", b["plain"]), "south": ("brass", b["plain"])}, name="nozzle band")
    m.octagon("z", (8, 14), 3.0, -8, -6, ("brass", b["band"]), caps={"north": ("brass", b["mouth"]),
                                                                        "south": ("brass", b["plain"])}, name="mouth")
    m.box((7.6, 16, -5.5), (8.4, 17.2, -1.5), ("brass", b["plain"]), name="handle")
    return m


PIVOTS["steam_cannon_head"] = (8, 7, 8)
PIVOTS["steam_cannon_gun"] = (8, 14, 1)


# ------------------------------------------------------------------ прожектор (Т2, энергия FE)
@texture
def searchlight_body():
    """Painted steel of the searchlight: drum side strip 4 x 10 with a lit column, the rear cap 10x10 (symmetric)
    with four vent slots round a hub, the pedestal top 14x14 with corner bolts, a plain strip, a rubber cable strip."""
    t = Tex()
    n = "searchlight_body"
    region(n, "side", 0, 0, 4, 10)
    strip(t, 0, 0, 4, 10, "gunmetal", [5, 6, 5, 4], rings=(0, 9), ring_dark=2)
    t.px(1, 3, "gunmetal", 7)

    def back(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        lit = dx + dy < 0
        t.px(x, y, "gunmetal", 4 if lit else 3)
        if r > 3.6:
            t.px(x, y, "gunmetal", 5 if lit else 2)
        if 1.4 < r < 3.2 and (abs(dx) < 0.6 or abs(dy) < 0.6):
            t.px(x, y, "gunmetal", 0)
        if r < 1.0:
            t.px(x, y, "brass", 6 if lit else 4)

    disc(t, 4, 0, 10, back)
    region(n, "back", 4, 0, 10, 10)
    symmetric(_crop_alpha(t, 4, 0, 10), "searchlight_body back")
    region(n, "cable", 14, 0, 2, 16)
    strip(t, 14, 0, 2, 16, "rubber", [5, 3], rings=(4, 9, 14), ring_dark=1)
    region(n, "plain", 0, 10, 4, 6)
    t.shade_rows(0, 10, 3, 15, "gunmetal", [6, 5, 4, 4, 3, 2])
    return t


@texture
def searchlight_pedestal():
    """The pedestal: a steel plate 14x14 with a bolt in every corner and a darker ring where the column stands."""
    t = Tex()
    region("searchlight_pedestal", "top", 1, 1, 14, 14)
    plate_region(t, 1, 1, 14, 14, "steel", 3)
    t.grain(2, 2, 13, 13, "steel", 3, seed=61, amount=0.12)
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12)):
        t.rivet(x, y, "steel", 3)
    region("searchlight_pedestal", "edge", 0, 0, 16, 1)
    t.hline(0, 15, 0, "steel", 4)
    t.hline(0, 15, 15, "steel", 2)
    region("searchlight_pedestal", "edge2", 0, 15, 16, 1)
    return t


@texture
def searchlight_lens():
    """The lens lit (10x10, symmetric): a white-hot centre and Fresnel rings in warm tones, a dark rim; drawn full
    bright by the renderer."""
    t = Tex()

    def lens(x, y, dx, dy):
        r = math.hypot(dx, dy)
        if r < 1.2:
            t.px(x, y, "amber", 7)
        elif r < 2.4:
            t.px(x, y, "amber", 6 if int(r * 2) % 2 == 0 else 7)
        elif r < 3.6:
            t.px(x, y, "amber", 6 if int(r * 2) % 2 else 5)
        else:
            t.px(x, y, "amber", 5 if dx + dy < 0 else 4)

    disc(t, 0, 0, 10, lens)
    region("searchlight_lens", "on", 0, 0, 10, 10)
    symmetric(_crop_alpha(t, 0, 0, 10), "searchlight_lens")
    return t


@model
def searchlight_base():
    """Fixed part: a bolted steel pedestal, a column with a brass collar, the power cable going out at the back."""
    m = Model(slots(ped="searchlight_pedestal", body="searchlight_body", brass="steam_brass"),
              particle="searchlight_pedestal")
    p, s, b = UV["searchlight_pedestal"], UV["searchlight_body"], UV["steam_brass"]
    m.box((1, 0, 1), (15, 2, 15), {"up": ("ped", p["top"]), "down": ("ped", p["top"]),
                                   "north": ("ped", [1, 13, 15, 15]), "south": ("ped", [1, 13, 15, 15]),
                                   "east": ("ped", [1, 13, 15, 15]), "west": ("ped", [1, 13, 15, 15])}, name="pedestal")
    m.octagon("y", (8, 8), 2.5, 2, 9, ("body", s["side"]), name="column")
    m.octagon("y", (8, 8), 3.2, 8, 9, ("brass", b["band"]), caps={"up": ("brass", b["plain"])}, name="collar")
    m.rod((7, 2, 13.5), (9, 3.5, 17), "z", "body", s["cable"], name="cable out")
    m.box((6.5, 1.5, 12.5), (9.5, 4, 14), ("brass", b["plain"]), name="cable gland")
    return m


@model
def searchlight_yoke():
    """Turns (yaw): the U bracket — a crossbar on the collar and two arms up to the trunnions."""
    m = Model(slots(body="searchlight_body", brass="steam_brass"), particle="searchlight_body")
    s, b = UV["searchlight_body"], UV["steam_brass"]
    m.box((0.5, 9, 6.5), (15.5, 10.5, 9.5), ("body", s["plain"]), name="crossbar")
    for x0 in (0.5, 14):
        m.box((x0, 10.5, 6.5), (x0 + 1.5, 18, 9.5), {"east": ("body", [0, 0, 3, 7.5]), "west": ("body", [0, 0, 3, 7.5]),
                                                   "north": ("body", [0, 0, 1.5, 7.5]), "south": ("body", [0, 0, 1.5, 7.5]),
                                                   "up": ("body", s["plain"])}, name="arm")
        m.box((x0 - 0.3, 15, 7), (x0 + 1.8, 17, 9), ("brass", b["plain"]), name="boss")
    return m


@model
def searchlight_lamp():
    """Pitches about PIVOTS: the lamp drum with a brass front rim, a visor, three cooling fins and a vented rear cap,
    a carrying handle; the lit lens is its own model (searchlight_lens) so it can be drawn full bright."""
    m = Model(slots(body="searchlight_body", brass="steam_brass"), particle="searchlight_body")
    s, b = UV["searchlight_body"], UV["steam_brass"]
    m.octagon("z", (8, 16), 5.0, 1.5, 12, ("body", s["side"]), caps={"south": ("body", s["back"])}, name="drum")
    m.octagon("z", (8, 16), 5.6, 0.5, 2, ("brass", b["band"]), caps={"south": ("brass", b["plain"])}, name="rim")
    for z0 in (7.5, 9.0, 10.5):
        m.octagon("z", (8, 16), 5.7, z0, z0 + 0.6, ("body", s["plain"]),
                  caps={"north": ("body", s["plain"]), "south": ("body", s["plain"])}, name="fin")
    m.box((3, 21.2, -2), (13, 21.8, 4), ("body", s["plain"]), name="visor")
    m.box((3, 20.2, 3.5), (13, 21.3, 4.2), ("body", s["plain"]), name="visor mount")
    m.box((7.2, 21, 7), (8.8, 23.5, 7.8), ("brass", b["plain"]), name="handle post")
    m.box((7.2, 21, 10.2), (8.8, 23.5, 11), ("brass", b["plain"]), name="handle post")
    m.box((7.2, 23, 7), (8.8, 23.8, 11), ("brass", b["plain"]), name="handle")
    m.rod((7.2, 11, 11.5), (8.8, 12.6, 14), "z", "body", s["cable"], name="cable")
    return m


@model
def searchlight_lens():
    """The lens, drawn full bright (same pivot as the lamp)."""
    m = Model(slots(lens="searchlight_lens"), particle="searchlight_lens")
    m.box((3, 11, 0.4), (13, 21, 0.4), {"north": ("lens", UV["searchlight_lens"]["on"])}, name="lens")
    return m


PIVOTS["searchlight_yoke"] = (8, 9, 8)
PIVOTS["searchlight_lamp"] = (8, 16, 8)
PIVOTS["searchlight_lens"] = (8, 16, 8)


# ------------------------------------------------------------------ стены с прочностью (Т0-Т3)
def voronoi_stones(t, seed, count=7, tones_=(3, 4, 5)):
    """Rubble: irregular stones (tileable Voronoi cells, wider than tall like laid field stone) with one pixel of
    pale mortar between them; every stone gets its own ramp (grey or brownish) and tone, a lit top-left rim and a
    shaded bottom-right rim, so a wall reads as stones at real size."""
    import random
    rnd = random.Random(seed)
    pts = [(rnd.uniform(0, 16), rnd.uniform(0, 16), rnd.choice(tones_), rnd.choice(("stone", "stone", "field")))
           for _ in range(count)]

    def cell(x, y):
        ds = []
        for i, (px, py, _, _) in enumerate(pts):
            dx = min(abs(x - px), 16 - abs(x - px))
            dy = min(abs(y - py), 16 - abs(y - py))
            ds.append((math.sqrt(dx * dx * 0.7 + dy * dy * 1.4), i))
        ds.sort()
        return ds[0][1], ds[1][0] - ds[0][0]

    ids = [[cell(x + 0.5, y + 0.5) for x in range(16)] for y in range(16)]

    def mortar(x, y):
        return ids[y % 16][x % 16][1] < 0.75

    for y in range(16):
        for x in range(16):
            i, _ = ids[y][x]
            if mortar(x, y):
                t.px(x, y, "mortar", 5 if not mortar(x, y - 1) else 4)
                continue
            tone, ramp = pts[i][2], pts[i][3]
            if mortar(x, y - 1) or mortar(x - 1, y):
                tone += 1
            if mortar(x, y + 1) or mortar(x + 1, y):
                tone -= 2
            t.px(x, y, ramp, tone)
    t.grain(0, 0, 15, 15, "stone", 4, seed=seed + 100, amount=0.0)


@texture
def rubble_wall():
    """Бутовая кладка: field stones of several greys and browns set in pale mortar."""
    t = Tex()
    voronoi_stones(t, 7, count=8, tones_=(3, 4, 4, 5))
    return t


@texture
def rubble_wall_2():
    t = Tex()
    voronoi_stones(t, 19, count=7, tones_=(3, 4, 5))
    return t


@texture
def concrete_wall():
    """Армобетон: cast concrete with the marks of the formwork boards, four tie holes and a fine speckle."""
    t = Tex()
    t.rect(0, 0, 15, 15, "concrete", 4)
    t.grain(0, 0, 15, 15, "concrete", 4, seed=71, amount=0.22)
    for y in (5, 10):
        t.hline(0, 15, y, "concrete", 3)
        t.hline(0, 15, y + 1, "concrete", 5)
    t.hline(0, 15, 0, "concrete", 5)
    t.hline(0, 15, 15, "concrete", 2)
    for x, y in ((3, 2), (12, 2), (3, 13), (12, 13)):
        t.px(x, y, "concrete", 1)
        t.px(x, y + 1, "concrete", 6)
    return t


@texture
def concrete_wall_chipped():
    """The same with a chipped corner: broken edge, the rusty rebar showing."""
    t = concrete_wall()
    for y in range(11, 16):
        for x in range(10 + (15 - y) // 2, 16):
            t.px(x, y, "concrete", 2)
    t.hline(11, 15, 13, "rust", 5)
    t.hline(11, 15, 14, "rust", 3)
    t.px(12, 12, "concrete", 6)
    t.px(13, 11, "concrete", 6)
    return t


@texture
def frost_plate():
    """Бронеплита морозной стали: a heavy blued plate with a raised border, big rivets at the corners and edges, a
    soft highlight streak, rime on the top edge."""
    t = Tex()
    t.rect(0, 0, 15, 15, "frost_steel", 3)
    t.frame(0, 0, 15, 15, "frost_steel", 5, 1, corner=3)
    t.frame(1, 1, 14, 14, "frost_steel", 4, 2, corner=3)
    t.rect(2, 2, 13, 13, "frost_steel", 3)
    for k in range(10):
        x, y = 3 + k, 12 - k
        if 2 <= x <= 13 and 2 <= y <= 13:
            t.px(x, y, "frost_steel", 4)
            if x + 1 <= 13:
                t.px(x + 1, y, "frost_steel", 4)
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12), (7, 2), (7, 12)):
        t.rivet(x, y, "frost_steel", 3)
    for x in range(16):
        if _hash(x, 0, 9) > 0.35:
            t.px(x, 0, "ice", 6)
        if _hash(x, 1, 9) > 0.75:
            t.px(x, 1, "ice", 5)
    return t


@texture
def palisade_log():
    """Spruce stake bark: dark furrows running down, lighter ridges, a rope lashing strip and the cut end."""
    t = Tex()
    n = "palisade_log"
    region(n, "bark", 0, 0, 5, 16)
    for y in range(16):
        for x in range(5):
            tone = [4, 5, 3, 4, 2][x]
            if _hash(x, y // 3, 5) > 0.7:
                tone -= 1
            t.px(x, y, "log", tone)
    for y in (3, 9, 14):
        t.px(2, y, "log", 1)
    region(n, "end", 6, 0, 5, 5)
    t.rect(6, 0, 10, 4, "spruce", 5)
    t.frame(6, 0, 10, 4, "log", 3, 2)
    t.px(8, 2, "spruce", 3)
    t.px(7, 1, "spruce", 6)
    region(n, "point", 12, 0, 4, 6)
    for y in range(6):
        for x in range(4):
            t.px(12 + x, y, "spruce", [6, 5, 4, 3][x] - (1 if y > 3 else 0))
    region(n, "rope", 0, 16 - 3, 16, 2)
    for x in range(16):
        t.px(x, 13, "rope", 6 if x % 3 == 0 else 4)
        t.px(x, 14, "rope", 3 if x % 3 == 2 else 4)
    return t


def crack_overlay(stage):
    """Crack stages for the walls (1..3): dark branching lines with a lit pixel on their lower side, growing."""
    t = Tex()
    paths = [
        [(8, 0), (8, 1), (7, 2), (7, 3), (8, 4), (9, 5), (9, 6)],
        [(9, 6), (10, 7), (11, 8), (12, 8), (13, 9)], [(9, 6), (8, 7), (7, 8), (6, 9), (6, 10), (5, 11)],
        [(0, 5), (1, 5), (2, 6), (3, 6), (4, 7)], [(5, 11), (4, 12), (4, 13), (3, 14), (3, 15)],
        [(13, 9), (14, 10), (15, 10)], [(12, 8), (12, 7), (13, 6), (14, 5), (14, 4)], [(6, 10), (7, 11), (8, 12), (8, 13)],
    ]
    use = {1: 1, 2: 4, 3: 8}[stage]
    for path in paths[:use]:
        for (x, y) in path:
            t.px(x, y, "gunmetal", 0, alpha=255)
            if y + 1 < 16:
                if t.a[y + 1, x, 3] == 0:
                    t.px(x, y + 1, "snow", 2, alpha=255)
    return t


@texture
def crack_1():
    return crack_overlay(1)


@texture
def crack_2():
    return crack_overlay(2)


@texture
def crack_3():
    return crack_overlay(3)


@texture
def repair_hammer():
    """Item: the repair hammer (ремонтный молоток), lying at an angle like vanilla tools: a steel head with a lit
    face, a wooden handle wrapped with leather."""
    t = Tex()
    t.sprite([
        "................",
        "......12........",
        ".....1565.......",
        "....15765.......",
        "...157653.......",
        "..15765432......",
        "...3653aab3.....",
        "....332bcb......",
        ".......bcb......",
        "......bcb.......",
        ".....LML........",
        "....LML.........",
        "...bcb..........",
        "..bcb...........",
        "..bb............",
        "................",
    ], {"1": ("steel", 1), "2": ("steel", 2), "3": ("steel", 3), "4": ("steel", 4), "5": ("steel", 5),
        "6": ("steel", 6), "7": ("steel", 7), "a": ("spruce", 3), "b": ("spruce", 4), "c": ("spruce", 6),
        "L": ("leather", 3), "M": ("leather", 5)})
    return t


@model
def wall_rubble():
    m = Model(slots(all="rubble_wall"))
    m.box((0, 0, 0), (16, 16, 16), "all", name="block")
    return m


@model
def wall_rubble_2():
    """The second look of the rubble wall: the game picks one per place so a long wall does not repeat."""
    m = Model(slots(all="rubble_wall_2"))
    m.box((0, 0, 0), (16, 16, 16), "all", name="block")
    return m


@model
def wall_concrete():
    m = Model(slots(all="concrete_wall", chip="concrete_wall_chipped"))
    m.box((0, 0, 0), (16, 16, 16), {"north": "chip", "south": "all", "east": "all", "west": "all", "up": "all",
                                    "down": "all"}, name="block")
    return m


@model
def wall_frost_plate():
    m = Model(slots(all="frost_plate"))
    m.box((0, 0, 0), (16, 16, 16), "all", name="block")
    return m


def _palisade(top):
    m = Model(slots(log="palisade_log"), particle="palisade_log")
    u = UV["palisade_log"]
    for i, x0 in enumerate((0.25, 5.5, 10.75)):
        h = 16
        m.box((x0, 0, 5.5), (x0 + 5, h, 10.5), {"north": ("log", u["bark"]), "south": ("log", u["bark"]),
                                             "east": ("log", u["bark"]), "west": ("log", u["bark"]),
                                             "up": ("log", u["end"]), "down": ("log", u["end"])}, name="stake")
        if top:
            # the point: two boxes turned 45 degrees about x and about z meet in a ridge and read as a sharp tip
            cx = x0 + 2.5
            m.box((x0 + 0.6, 14.5, 6.1), (x0 + 4.4, 18.3, 9.9), {f: ("log", u["point"]) for f in FACES},
                  rot=("x", 45.0, (cx, 16.4, 8)), name="tip")
            m.box((x0 + 0.6, 14.5, 6.1), (x0 + 4.4, 18.3, 9.9), {f: ("log", u["point"]) for f in FACES},
                  rot=("z", 45.0, (cx, 16.4, 8)), name="tip")
    y = 11 if top else 5
    m.box((0, y, 5.2), (16, y + 1.5, 10.8), {f: ("log", u["rope"]) for f in FACES}, name="lashing")
    return m


@model
def wall_palisade():
    return _palisade(False)


@model
def wall_palisade_top():
    return _palisade(True)


# ------------------------------------------------------------------ тепловой пилон (Т3, Оттепель)
@texture
def pylon_steel():
    """Blued steel of the pylon: plinth side 16 x 5 with vents, a column strip, a plain plate, bus bar copper."""
    t = Tex()
    n = "pylon_steel"
    region(n, "plinth", 0, 0, 16, 5)
    t.rect(0, 0, 15, 4, "frost_steel", 3)
    t.hline(0, 15, 0, "frost_steel", 6)
    t.hline(0, 15, 4, "frost_steel", 1)
    for x in range(2, 14, 3):
        t.vline(x, 1, 3, "frost_steel", 0)
        t.vline(x + 1, 1, 3, "frost_steel", 5)
    region(n, "column", 0, 6, 4, 10)
    strip(t, 0, 6, 4, 10, "frost_steel", [5, 6, 4, 3], rings=(0, 9))
    region(n, "plate", 5, 6, 8, 8)
    plate_region(t, 5, 6, 8, 8, "frost_steel", 3)
    t.rivet(6, 7, "frost_steel", 3)
    t.rivet(10, 11, "frost_steel", 3)
    region(n, "bus", 14, 6, 2, 10)
    strip(t, 14, 6, 2, 10, "copper", [6, 4], rings=(3, 7))
    return t


@texture
def pylon_coil():
    """The heating coil, lit (drawn full bright): amber windings with hot lines, a dark gap between turns."""
    t = Tex()
    for x in range(16):
        t.px(x, 0, "amber", 7 if x % 4 == 1 else 6)
        t.px(x, 1, "amber", 4)
    for y in range(2, 16):
        for x in range(16):
            t.px(x, y, "amber", [6, 5, 5, 3][y % 4])
    region("pylon_coil", "band", 0, 0, 16, 2)
    region("pylon_coil", "block", 0, 2, 16, 14)
    return t


@texture
def pylon_crystal():
    """The crystal on top (drawn full bright): a faceted amber-white prism, lit face and shaded face."""
    t = Tex()
    for y in range(16):
        for x in range(16):
            t.px(x, y, "amber", 7 if x < 2 else (6 if x < 5 else 5))
    for y in range(0, 16, 5):
        t.hline(0, 15, y, "amber", 7)
    return t


@model
def heat_pylon():
    """Two blocks tall: a vented blued plinth, a column, four copper bus bars, a cap plate and a crystal cage on top;
    the glowing coils and crystal are heat_pylon_glow."""
    m = Model(slots(st="pylon_steel"), particle="pylon_steel")
    s = UV["pylon_steel"]
    m.box((0, 0, 0), (16, 5, 16), {"north": ("st", s["plinth"]), "south": ("st", s["plinth"]),
                                   "east": ("st", s["plinth"]), "west": ("st", s["plinth"]),
                                   "up": ("st", [0, 0, 16, 16]), "down": ("st", [0, 0, 16, 16])}, name="plinth")
    m.box((1, 5, 1), (15, 6.5, 15), ("st", s["plate"]), name="plinth cap")
    m.octagon("y", (8, 8), 3.0, 6.5, 27, ("st", s["column"]), name="column")
    for x0, z0 in ((2, 2), (12.5, 2), (2, 12.5), (12.5, 12.5)):
        m.box((x0, 6.5, z0), (x0 + 1.5, 26, z0 + 1.5), ("st", s["bus"]), name="bus bar")
    m.box((1, 26, 1), (15, 27.5, 15), ("st", s["plate"]), name="top plate")
    for x0, z0 in ((3, 3), (11.5, 3), (3, 11.5), (11.5, 11.5)):
        m.box((x0, 27.5, z0), (x0 + 1.5, 32, z0 + 1.5), ("st", s["bus"]), name="cage post")
    m.box((3, 31, 3), (13, 32, 13), ("st", s["plate"]), name="cage ring")
    return m


@model
def heat_pylon_glow():
    """Full bright parts of the pylon: three coils round the column and the crystal in the cage."""
    m = Model(slots(coil="pylon_coil", cr="pylon_crystal"), particle="pylon_coil")
    c = UV["pylon_coil"]
    for y0 in (8.5, 14.5, 20.5):
        for k in range(3):
            y1 = y0 + k * 1.2
            m.octagon("y", (8, 8), 4.6 if k != 1 else 4.9, y1, y1 + 0.8, ("coil", c["band"]),
                      caps={"up": ("coil", [0, 2, 10, 12]), "down": ("coil", [0, 2, 10, 12])}, name="winding")
    m.box((6, 27.5, 6), (10, 31, 10), {f: ("cr", [0, 0, 4, 3.5]) for f in FACES}, rot=("y", 45.0, (8, 28, 8)),
          name="crystal")
    m.box((6.8, 29, 6.8), (9.2, 31.6, 9.2), {f: ("cr", [0, 0, 2.4, 2.6]) for f in FACES},
          rot=("y", 45.0, (8, 29, 8)), name="crystal tip")
    return m


# ------------------------------------------------------------------ сторожевая вышка: блок «пост» (Т1)
@texture
def post_wood():
    """Wood of the watch post: a spruce panel 8 x 8 with a lit frame, a stripped log strip for the corner posts,
    an iron bracket strip, the desk top 14 x 12."""
    t = Tex()
    n = "post_wood"
    region(n, "panel", 0, 0, 8, 8)
    for y in range(8):
        for x in range(8):
            t.px(x, y, "spruce", 4 if y % 4 else 3)
    t.grain(0, 0, 7, 7, "spruce", 4, seed=81, amount=0.2)
    t.frame(0, 0, 7, 7, "spruce", 6, 1, corner=4)
    region(n, "post", 9, 0, 2, 12)
    t.vline(9, 0, 11, "rope", 6)
    t.vline(10, 0, 11, "rope", 4)
    region(n, "iron", 12, 0, 2, 12)
    t.vline(12, 0, 11, "iron", 5)
    t.vline(13, 0, 11, "iron", 3)
    for y in (1, 10):
        t.px(12, y, "iron", 7)
    region(n, "desk", 0, 8, 16, 8)
    for y in range(8, 16):
        for x in range(16):
            t.px(x, y, "spruce", 5 if (y - 8) % 4 else 4)
    t.hline(0, 15, 8, "spruce", 6)
    t.hline(0, 15, 15, "spruce", 2)
    return t


@texture
def compass_rose():
    """The brass compass of the post (10x10, symmetric): a cream card with four dark ticks and a red north tick
    inside a brass ring. The needle is its own part, turned by the block entity towards the coming wave."""
    t = Tex()

    def card(x, y, dx, dy):
        r = math.hypot(dx, dy)
        lit = dx + dy < 0
        if r > 3.9:
            t.px(x, y, "brass", 6 if lit else 3)
        elif r > 3.1:
            t.px(x, y, "brass", 5 if (abs(dx) < 0.6 or abs(dy) < 0.6 or abs(abs(dx) - abs(dy)) < 0.8) else 3)
        else:
            t.px(x, y, "rope", 7 if lit else 6)

    disc(t, 0, 0, 10, card)
    region("compass_rose", "card", 0, 0, 10, 10)
    symmetric(_crop_alpha(t, 0, 0, 10), "compass_rose")
    t.px(4, 0, "red", 5)
    t.px(5, 0, "red", 4)
    region("compass_rose", "needle", 11, 0, 1, 8)
    t.vline(11, 0, 3, "red", 5)
    t.vline(11, 4, 7, "steel", 6)
    region("compass_rose", "tube", 13, 0, 2, 16)
    strip(t, 13, 0, 2, 16, "brass", [6, 4], rings=(0, 5, 11, 15), ring_dark=2)
    return t


@model
def watch_post():
    """«Пост» of the watchtower: a spruce cabinet on stripped log corner posts with iron brackets, a desk tilted
    towards the watchman with the brass compass, a brass spyglass on a swivel to the side."""
    m = Model(slots(wood="post_wood", rose="compass_rose", brass="steam_brass"), particle="post_wood")
    w, r, b = UV["post_wood"], UV["compass_rose"], UV["steam_brass"]
    for x0, z0 in ((2, 2), (12, 2), (2, 12), (12, 12)):
        m.box((x0, 0, z0), (x0 + 2, 11, z0 + 2), ("wood", w["post"]), name="corner post")
        m.box((x0 - 0.2, 8.5, z0 - 0.2), (x0 + 2.2, 9.5, z0 + 2.2), ("wood", w["iron"]), name="bracket")
    m.box((3, 1, 3), (13, 10, 13), {"north": ("wood", [0, 0, 8, 8]), "south": ("wood", [0, 0, 8, 8]),
                                    "east": ("wood", [0, 0, 8, 8]), "west": ("wood", [0, 0, 8, 8]),
                                    "up": ("wood", [0, 0, 8, 8]), "down": ("wood", [0, 0, 8, 8])}, name="cabinet")
    m.box((1, 0, 1), (15, 1, 15), ("wood", w["desk"]), name="foot")
    # desk tilted towards the south (the watchman stands there)
    m.box((1, 11, 1.5), (15, 12.5, 14.5), {"up": ("wood", w["desk"]), "down": ("wood", w["desk"]),
                                          "north": ("wood", [0, 8, 14, 9.5]), "south": ("wood", [0, 8, 14, 9.5]),
                                          "east": ("wood", [0, 8, 13, 9.5]), "west": ("wood", [0, 8, 13, 9.5])},
          rot=("x", 22.5, (8, 11, 8)), name="desk")
    m.box((3, 12.6, 3), (13, 12.6, 13), {"up": ("rose", r["card"])}, rot=("x", 22.5, (8, 11, 8)), name="compass")
    # spyglass on a swivel at the east side
    m.box((13.6, 9, 11.2), (14.8, 14.5, 12.4), ("wood", w["post"]), name="spyglass post")
    m.box((13.3, 14.3, 10.9), (15.1, 15.3, 12.7), ("brass", b["plain"]), name="swivel")
    m.rod((13.5, 15.3, 6), (14.9, 16.7, 16), "z", "rose", r["tube"], name="spyglass")
    m.rod((13.3, 15.1, 5), (15.1, 16.9, 6.5), "z", "brass", b["nozzle"], name="spyglass lens end")
    return m


@model
def watch_post_needle():
    """The compass needle: red half to the coming wave; turned about PIVOTS by the block entity."""
    m = Model(slots(rose="compass_rose"), particle="compass_rose")
    r = UV["compass_rose"]
    m.box((7.6, 12.7, 4.5), (8.4, 13.1, 11.5), {"up": ("rose", [11, 0, 12, 7]), "north": ("rose", [11, 0, 12, 1]),
                                              "south": ("rose", [11, 7, 12, 8]), "east": ("rose", [11, 0, 12, 7], 90),
                                              "west": ("rose", [11, 0, 12, 7], 90)}, name="needle")
    return m


PIVOTS["watch_post_needle"] = (8, 12.7, 8)


# ------------------------------------------------------------------ баллиста (Т2-Т3, мультиблок 3x3)
@texture
def ballista_wood():
    """Timber of the ballista: a beam strip 4 x 16 (dark spruce, lit edge, iron band), a beam end 4x4, a plank
    deck strip, rope skein strip (wound rope), a bow arm strip (laminated: wood with a dark glue line)."""
    t = Tex()
    n = "ballista_wood"
    region(n, "beam", 0, 0, 4, 16)
    for y in range(16):
        for x in range(4):
            t.px(x, y, "spruce", [5, 4, 4, 2][x] - (1 if _hash(x, y // 2, 13) > 0.78 else 0))
    for y in (5, 11):
        t.hline(0, 3, y, "iron", 3)
        t.px(0, y, "iron", 6)
    region(n, "end", 4, 0, 4, 4)
    t.rect(4, 0, 7, 3, "spruce", 5)
    t.frame(4, 0, 7, 3, "spruce", 6, 2)
    t.px(5, 1, "spruce", 3)
    region(n, "deck", 4, 4, 8, 12)
    for y in range(4, 16):
        for x in range(4, 12):
            t.px(x, y, "spruce", 4 if (x - 4) % 4 else 2)
    t.grain(4, 4, 11, 15, "spruce", 4, seed=91, amount=0.18)
    region(n, "skein", 12, 0, 4, 12)
    for y in range(12):
        for x in range(12, 16):
            t.px(x, y, "rope", ([6, 5, 4, 3][x - 12]) - (1 if (y + x) % 3 == 0 else 0))
    region(n, "arm", 12, 12, 4, 4)
    for y in range(12, 16):
        for x in range(12, 16):
            t.px(x, y, "log", 5 if y != 14 else 2)
    return t


@texture
def ballista_iron():
    """Iron fittings: a plate with rivets, a strap strip, the bolt (shaft strip, iron head, red fletching)."""
    t = Tex()
    n = "ballista_iron"
    region(n, "plate", 0, 0, 8, 8)
    plate_region(t, 0, 0, 8, 8, "iron", 3)
    for x, y in ((1, 1), (5, 1), (1, 5), (5, 5)):
        t.rivet(x, y, "iron", 3)
    region(n, "strap", 8, 0, 8, 2)
    t.hline(8, 15, 0, "iron", 6)
    t.hline(8, 15, 1, "iron", 3)
    region(n, "shaft", 8, 2, 2, 14)
    strip(t, 8, 2, 2, 14, "spruce", [6, 4])
    region(n, "head", 10, 2, 2, 4)
    strip(t, 10, 2, 2, 4, "steel", [6, 3])
    region(n, "fletch", 12, 2, 4, 3)
    t.rect(12, 2, 15, 4, "red", 4)
    t.hline(12, 15, 2, "red", 6)
    t.hline(12, 15, 4, "red", 2)
    region(n, "string", 0, 8, 16, 1)
    t.hline(0, 15, 8, "rope", 6)
    return t


@model
def ballista_base():
    """Fixed: a square timber platform over the 3x3 footprint (corner posts, frame beams, a plank deck) with iron
    corner plates and the turntable in the middle."""
    m = Model(slots(wood="ballista_wood", iron="ballista_iron", brass="steam_brass"), particle="ballista_wood")
    w, i, b = UV["ballista_wood"], UV["ballista_iron"], UV["steam_brass"]
    m.box((-14, 0, -14), (30, 3, 30), {"up": ("wood", w["deck"]), "down": ("wood", w["deck"]),
                                       "north": ("wood", [0, 0, 16, 3]), "south": ("wood", [0, 0, 16, 3]),
                                       "east": ("wood", [0, 0, 16, 3]), "west": ("wood", [0, 0, 16, 3])}, name="deck")
    for x0 in (-15, 27):
        m.rod((x0, 3, -15), (x0 + 4, 6, 31), "z", "wood", w["beam"], ends={"north": ("wood", w["end"]),
                                                                            "south": ("wood", w["end"])}, name="beam")
    for z0 in (-15, 27):
        m.rod((-11, 3, z0), (27, 6, z0 + 4), "x", "wood", w["beam"], name="beam")
    for x0, z0 in ((-15.5, -15.5), (26.5, -15.5), (-15.5, 26.5), (26.5, 26.5)):
        m.box((x0, 2.5, z0), (x0 + 5, 6.5, z0 + 5), {f: ("iron", i["plate"]) for f in FACES}, name="corner plate")
    m.octagon("y", (8, 8), 10.0, 3, 5, ("brass", b["band"]), caps={"up": ("iron", i["plate"])}, name="turntable")
    return m


@model
def ballista_mount():
    """Turns (yaw): two cheek timbers carrying the bow on its axle, a seat at the back for the gunner and the
    windlass with a Create cog on its end."""
    m = Model(slots(wood="ballista_wood", iron="ballista_iron", cog="nailgun_cog", brass="steam_brass"),
              particle="ballista_wood")
    w, i, cg, b = UV["ballista_wood"], UV["ballista_iron"], UV["nailgun_cog"], UV["steam_brass"]
    m.octagon("y", (8, 8), 8.0, 5, 7, ("wood", w["beam"]), caps={"up": ("wood", w["deck"])}, name="mount plate")
    for x0 in (-1, 14):
        m.rod((x0, 7, 0), (x0 + 3, 24, 3), "y", "wood", w["beam"], name="cheek")
        m.box((x0, 7, 3), (x0 + 3, 9, 10), ("wood", w["beam"]), name="foot")
        m.box((x0 - 0.3, 20.5, -0.3), (x0 + 3.3, 23.5, 3.3), ("iron", i["plate"]), name="axle plate")
        m.box((x0, 9, 3), (x0 + 3, 16, 5), ("wood", w["beam"]), rot=("x", -45.0, (x0 + 1.5, 9, 3)), name="brace")
    # seat and footrest at the back
    m.rod((7, 7, 16), (9, 14, 18), "y", "wood", w["beam"], name="seat post")
    m.box((4, 14, 14.5), (12, 15.5, 20), ("wood", w["deck"]), name="seat")
    m.box((4, 15.5, 19), (12, 20, 20.5), ("wood", w["deck"]), name="backrest")
    # windlass across the back of the mount, a crank on the left, a Create cog on the right
    m.octagon("x", (12, 12), 1.6, -2, 18, ("wood", w["skein"]), name="windlass")
    m.box((-3.5, 11, 11), (-2, 13, 13), ("iron", i["plate"]), name="crank hub")
    m.box((-3.5, 8, 11.5), (-2.5, 12, 12.5), ("iron", i["strap"]), name="crank")
    for ang in (0.0, 45.0, -45.0):
        m.box((18, 11.5, 8.5), (19, 12.5, 15.5), {f: ("cog", cg["teeth"]) for f in FACES},
              rot=("x", ang, (18, 12, 12)) if ang else None, name="cog tooth")
    m.box((18, 8.5, 11.5), (19, 15.5, 12.5), {f: ("cog", cg["teeth"]) for f in FACES}, name="cog tooth")
    m.octagon("x", (12, 12), 1.8, 18.2, 19.4, "cog", caps={"east": ("cog", [0, 0, 4, 4])}, name="cog hub")
    return m


@model
def ballista_bow():
    """Pitches about PIVOTS: the front frame with its two rope skeins (torsion springs), the laminated arms swept
    back, the string drawn to the claw, the stock with a slider and iron straps."""
    m = Model(slots(wood="ballista_wood", iron="ballista_iron"), particle="ballista_wood")
    w, i = UV["ballista_wood"], UV["ballista_iron"]
    # stock along z
    m.rod((5.5, 20, -12), (10.5, 23, 26), "z", "wood", w["beam"], ends={"north": ("wood", w["end"]),
                                                                          "south": ("wood", w["end"])}, name="stock")
    for z0 in (-10, 4, 20):
        m.box((5.3, 19.8, z0), (10.7, 23.2, z0 + 1), ("iron", i["strap"]), name="strap")
    # front frame: top and bottom beams across, two skeins, iron corners
    for y0 in (15, 28):
        m.rod((-4, y0, -4), (20, y0 + 3, 0), "x", "wood", w["beam"], ends={"east": ("wood", w["end"]),
                                                                            "west": ("wood", w["end"])}, name="frame")
    for x0 in (-2, 14):
        m.octagon("y", (x0 + 2, -2), 2.2, 18, 28, ("wood", w["skein"]), name="skein")
        m.box((x0 - 0.5, 14.5, -4.5), (x0 + 4.5, 18.5, 0.5), ("iron", i["plate"]), name="washer")
        m.box((x0 - 0.5, 27.5, -4.5), (x0 + 4.5, 31.5, 0.5), ("iron", i["plate"]), name="washer")
    for x0 in (4.5, 9.5):
        m.rod((x0, 18, -3.5), (x0 + 2, 28, -1.5), "y", "wood", w["beam"], name="stanchion")
    # arms: out of the skeins, swept back 22.5 degrees
    m.box((-15, 21.5, -3), (0, 24.5, 0), {f: ("wood", w["arm"]) for f in FACES}, rot=("y", 22.5, (0, 23, -1.5)),
          name="arm")
    m.box((16, 21.5, -3), (31, 24.5, 0), {f: ("wood", w["arm"]) for f in FACES}, rot=("y", -22.5, (16, 23, -1.5)),
          name="arm")
    m.box((-14.9, 21, 3.2), (-12.9, 25, 5.2), ("iron", i["plate"]), name="arm tip")
    m.box((28.9, 21, 3.2), (30.9, 25, 5.2), ("iron", i["plate"]), name="arm tip")
    # the string drawn back to the claw: two straight runs at 22.5 degrees from the arm tips
    m.box((-15.7, 22.7, 13), (8, 23.3, 13.6), ("iron", i["string"]), rot=("y", -22.5, (8, 23, 13.3)), name="string")
    m.box((8, 22.7, 13), (31.7, 23.3, 13.6), ("iron", i["string"]), rot=("y", 22.5, (8, 23, 13.3)), name="string")
    m.box((6, 23, 12.3), (10, 25, 14.3), ("iron", i["plate"]), name="claw")
    return m


@model
def ballista_bolt():
    """The heavy bolt (its own model: loaded on the stock, flying as an entity): an ash shaft, a long iron head,
    red fletching."""
    m = Model(slots(iron="ballista_iron"), particle="ballista_iron")
    i = UV["ballista_iron"]
    m.rod((7.3, 23, -10), (8.7, 24.4, 22), "z", "iron", i["shaft"], name="shaft")
    m.octagon("z", (8, 23.7), 1.4, -14, -9.5, ("iron", i["head"]), caps={"north": ("iron", [10, 2, 12, 4])},
              name="head")
    m.box((7.4, 23.4, -16), (8.6, 24, -13.5), ("iron", i["head"]), name="tip")
    m.box((7.7, 24.4, 17), (8.3, 26.5, 21.5), ("iron", i["fletch"]), name="fletching")
    m.box((5.2, 23.4, 17), (7.3, 24, 21.5), ("iron", i["fletch"]), name="fletching")
    m.box((8.7, 23.4, 17), (10.8, 24, 21.5), ("iron", i["fletch"]), name="fletching")
    return m


PIVOTS["ballista_mount"] = (8, 5, 8)
PIVOTS["ballista_bow"] = (8, 22, 1.5)
PIVOTS["ballista_bolt"] = (8, 22, 1.5)


# ------------------------------------------------------------------ ловушки (Т0-Т1)
@texture
def trap_iron():
    """Dark forged iron of the traps: jaw strip with teeth, a plain strip, the pan 6x6, a chain link strip."""
    t = Tex()
    n = "trap_iron"
    region(n, "jaw", 0, 0, 16, 2)
    for x in range(16):
        t.px(x, 0, "iron", 6 if x % 2 == 0 else 4)
        t.px(x, 1, "iron", 3)
    region(n, "plain", 0, 2, 8, 6)
    t.shade_rows(0, 2, 7, 7, "iron", [6, 5, 4, 4, 3, 2])
    t.grain(0, 2, 7, 7, "iron", 4, seed=101, amount=0.16)

    def pan(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        t.px(x, y, "iron", 5 if dx + dy < 0 else 3)
        if r < 1.1:
            t.px(x, y, "rust", 5)

    disc(t, 8, 2, 6, pan)
    region(n, "pan", 8, 2, 6, 6)
    region(n, "tooth", 14, 2, 1, 2)
    t.px(14, 2, "steel", 7)
    t.px(14, 3, "steel", 4)
    region(n, "chain", 0, 8, 2, 8)
    for y in range(8, 16):
        t.px(0, y, "iron", 6 if y % 2 else 3)
        t.px(1, y, "iron", 4 if y % 2 else 2)
    return t


@texture
def coals():
    """Glowing coals under the brazier grate (drawn full bright): lumps of hot orange with yellow cracks and dark
    crusts."""
    t = Tex()
    import random
    rnd = random.Random(5)
    for y in range(16):
        for x in range(16):
            t.px(x, y, "amber", 3)
    for _ in range(22):
        cx, cy = rnd.randrange(16), rnd.randrange(16)
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if abs(dx) + abs(dy) < 2:
                    t.px((cx + dx) % 16, (cy + dy) % 16, "amber", 5 if (dx, dy) != (0, 0) else 7)
    for _ in range(10):
        t.px(rnd.randrange(16), rnd.randrange(16), "iron", 1)
    return t


@texture
def grate():
    """The brazier grate: heavy iron bars across, lit top edge, with gaps (cut out) to see the coals."""
    t = Tex()
    for y in range(16):
        for x in range(16):
            if x % 4 == 0 or y % 4 == 0:
                t.px(x, y, "iron", 5 if (x % 4 == 0 and y % 4 != 0) else 4)
                if y % 4 == 0 and x % 4 != 0:
                    t.px(x, y, "iron", 6)
            else:
                t.clear(x, y)
    t.frame(0, 0, 15, 15, "iron", 6, 2)
    return t


@model
def trap_bear():
    """Капкан, open: a pan on a cross spring, the two serrated jaws laid flat round it as an eight-sided ring, a
    chain to a stake."""
    m = Model(slots(iron="trap_iron"), particle="trap_iron")
    i = UV["trap_iron"]
    m.box((2, 0, 7), (14, 0.8, 9), ("iron", i["plain"]), name="spring")
    m.box((7, 0, 2), (9, 0.8, 14), ("iron", i["plain"]), name="spring")
    m.box((5, 0.8, 5), (11, 1.6, 11), {"up": ("iron", i["pan"]), "north": ("iron", i["plain"]),
                                       "south": ("iron", i["plain"]), "east": ("iron", i["plain"]),
                                       "west": ("iron", i["plain"])}, name="pan")
    r, hs = 6.5, 6.5 * math.tan(math.radians(22.5))
    for (x0, z0, x1, z1) in ((8 - hs, 8 - r, 8 + hs, 8 - r + 1), (8 - hs, 8 + r - 1, 8 + hs, 8 + r),
                             (8 - r, 8 - hs, 8 - r + 1, 8 + hs), (8 + r - 1, 8 - hs, 8 + r, 8 + hs)):
        m.box((x0, 0.3, z0), (x1, 1.5, z1), {f: ("iron", i["jaw"]) for f in FACES}, name="jaw")
    for ang in (45.0, -45.0):
        for side in (-1, 1):
            z0 = 8 + side * (r - 0.5)
            m.box((8 - hs, 0.3, z0 - 0.5), (8 + hs, 1.5, z0 + 0.5), {f: ("iron", i["jaw"]) for f in FACES},
                  rot=("y", ang, (8, 0.3, 8)), name="jaw")
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = 8 + math.cos(a) * (r - 1.6), 8 + math.sin(a) * (r - 1.6)
        m.box((x - 0.4, 1.2, z - 0.4), (x + 0.4, 2.4, z + 0.4), ("iron", i["tooth"]), name="tooth")
    m.box((14, 0.2, 7.6), (16, 1, 8.4), ("iron", i["chain"]), name="chain")
    return m


@model
def trap_bear_closed():
    """Капкан, sprung: the two jaws stand up and meet, teeth interlocked."""
    m = Model(slots(iron="trap_iron"), particle="trap_iron")
    i = UV["trap_iron"]
    m.box((2, 0, 7), (14, 0.8, 9), ("iron", i["plain"]), name="spring")
    m.box((5, 0.8, 7), (11, 1.6, 9), ("iron", i["plain"]), name="pan")
    for z0 in (6.8, 8.2):
        m.box((2.5, 0.8, z0), (3.5, 6, z0 + 1), ("iron", i["plain"]), name="jaw post")
        m.box((12.5, 0.8, z0), (13.5, 6, z0 + 1), ("iron", i["plain"]), name="jaw post")
        m.box((3.5, 7, z0), (12.5, 8, z0 + 1), {f: ("iron", i["jaw"]) for f in FACES}, name="jaw top")
        m.box((2.5, 5.5, z0), (5, 6.5, z0 + 1), ("iron", i["plain"]), rot=("z", 45.0, (3.5, 6, z0)), name="jaw corner")
        m.box((11, 5.5, z0), (13.5, 6.5, z0 + 1), ("iron", i["plain"]), rot=("z", -45.0, (12.5, 6, z0)),
              name="jaw corner")
    for x in range(4, 13, 2):
        m.box((x, 5.8, 7.6), (x + 0.8, 7, 8.4), ("iron", i["tooth"]), name="tooth")
    return m


@model
def trap_stakes():
    """Колья: five sharpened spruce stakes driven in at angles, a lashing rope between two of them."""
    m = Model(slots(log="palisade_log"), particle="palisade_log")
    u = UV["palisade_log"]
    stakes = ((3, 3, 11, "x", 22.5), (8, 2.5, 13, "z", -22.5), (12.5, 4, 10, "x", -22.5), (5, 11, 12, "z", 22.5),
              (11.5, 12, 11, None, 0.0))
    for x, z, h, axis, ang in stakes:
        rot = (axis, ang, (x, 0, z)) if axis else None
        m.box((x - 1.2, -1, z - 1.2), (x + 1.2, h, z + 1.2), {"north": ("log", [0, 0, 2.4, 16]),
                                                             "south": ("log", [0, 0, 2.4, 16]),
                                                             "east": ("log", [0, 0, 2.4, 16]),
                                                             "west": ("log", [0, 0, 2.4, 16]),
                                                             "up": ("log", u["end"])}, rot=rot, name="stake")
        m.box((x - 0.7, h - 0.5, z - 0.7), (x + 0.7, h + 2.2, z + 0.7), {f: ("log", u["point"]) for f in FACES},
              rot=rot, name="stake tip")
    return m


@model
def trap_brazier():
    """Жаровня-решётка: a sunk pit with glowing coals (trap_brazier_glow) under a heavy iron grate flush with the
    ground, iron rim."""
    m = Model(slots(iron="trap_iron", grate="grate"), particle="trap_iron")
    i = UV["trap_iron"]
    m.box((0, 0, 0), (16, 13, 16), {"north": ("iron", i["plain"]), "south": ("iron", i["plain"]),
                                    "east": ("iron", i["plain"]), "west": ("iron", i["plain"]),
                                    "down": ("iron", i["plain"])}, name="pit")
    m.box((0.01, 15.5, 0.01), (15.99, 16, 15.99), {"up": "grate", "down": "grate"}, name="grate")
    for x0, z0, x1, z1 in ((0, 0, 16, 1), (0, 15, 16, 16), (0, 1, 1, 15), (15, 1, 16, 15)):
        m.box((x0, 13, z0), (x1, 16, z1), ("iron", i["plain"]), name="rim")
    return m


@model
def trap_brazier_glow():
    m = Model(slots(c="coals"), particle="coals")
    m.box((1, 13, 1), (15, 14, 15), {"up": ("c", [1, 1, 15, 15])}, name="coals")
    return m


@model
def trap_cauldron():
    """Котёл с кипятком: a copper cauldron hung on an iron bracket over the gate, tipping on its axle; a spout
    towards the gate, a heat pipe coil under it keeps the water boiling."""
    m = Model(slots(cu="steam_copper", iron="cast_iron", brass="steam_brass"), particle="steam_copper")
    c, i, b = UV["steam_copper"], UV["cast_iron"], UV["steam_brass"]
    m.octagon("y", (8, 8), 6.0, 2, 10, ("cu", c["side"]), caps={"down": ("cu", c["end"])}, name="pot")
    m.octagon("y", (8, 8), 6.6, 9, 10.5, ("brass", b["band"]), name="rim")
    m.box((3, 9.9, 3), (13, 9.9, 13), {"up": ("brass", b["mouth"])}, name="water")
    m.box((6.5, 7, -1.5), (9.5, 9.5, 2.5), ("cu", c["pipe"]), rot=("x", -22.5, (8, 8, 2)), name="spout")
    for x0 in (0.5, 14):
        m.box((x0, 5, 7), (x0 + 1.5, 7, 9), ("brass", b["plain"]), name="axle")
        m.box((x0, 5.5, 7.5), (x0 + 1.5, 16, 8.5), ("iron", [0, 6, 1.5, 16]), name="hanger")
    m.box((0.5, 15, 7), (15.5, 16, 9), ("iron", [0, 6, 15, 7]), name="yoke")
    m.rod((7, 16, 7), (9, 16.5, 16), "z", "iron", [0, 6, 2, 16], name="bracket arm")
    m.octagon("y", (8, 8), 4.0, 0.5, 2, ("cu", c["pipe"]), name="heating coil")
    return m


# ------------------------------------------------------------------ геотермальная скважина (Т3): буровая и устье
@texture
def well_steel():
    """Steel of the drilling rig: lattice beam strip 2 x 16 (painted rig yellow, worn to steel at the edges), a dark
    brace strip, the drill floor plate 16x16 with a tread pattern, the rotary table (10x10, symmetric), the kelly
    strip, a cable strip, a casing pipe strip, a hazard stripe."""
    t = Tex()
    n = "well_steel"
    region(n, "beam", 0, 0, 2, 16)
    for y in range(16):
        t.px(0, y, "hazard", 6 if y % 7 else 4)
        t.px(1, y, "hazard", 4 if y % 7 else 2)
    region(n, "brace", 2, 0, 1, 16)
    t.vline(2, 0, 15, "steel", 3)
    region(n, "kelly", 3, 0, 2, 16)
    strip(t, 3, 0, 2, 16, "gunmetal", [6, 3], rings=(0, 15))
    region(n, "cable", 5, 0, 1, 16)
    t.vline(5, 0, 15, "steel", 5)
    region(n, "casing", 6, 0, 4, 16)
    strip(t, 6, 0, 4, 16, "steel", [4, 5, 3, 2], rings=(7, 15), ring_dark=2)
    region(n, "hazard", 10, 0, 6, 4)
    for y in range(4):
        for x in range(6):
            t.px(10 + x, y, "hazard" if (x + y) % 4 < 2 else "rubber", 5 if (x + y) % 4 < 2 else 3)

    def table(x, y, dx, dy):
        r = max(abs(dx), abs(dy))
        lit = dx + dy < 0
        t.px(x, y, "gunmetal", 5 if lit else 3)
        if r > 3.6:
            t.px(x, y, "hazard", 5 if lit else 3)
        if r < 1.2:
            t.px(x, y, "gunmetal", 0)
        elif r < 2.0:
            t.px(x, y, "steel", 6 if lit else 4)

    disc(t, 0, 4, 10, table)
    region(n, "table", 0, 4, 10, 10)
    symmetric(_crop_alpha(t, 0, 4, 10), "well_steel table")
    region(n, "plate", 10, 4, 6, 12)
    for y in range(4, 16):
        for x in range(10, 16):
            t.px(x, y, "gunmetal", 4 if (x + y) % 3 else 5)
    return t


@texture
def well_floor():
    """Drill floor: steel tread plate with raised diamonds, a lit edge."""
    t = Tex()
    t.rect(0, 0, 15, 15, "gunmetal", 3)
    for y in range(16):
        for x in range(16):
            if (x + 2 * y) % 6 == 0 and (x - 2 * y) % 6 == 0:
                t.px(x, y, "gunmetal", 6)
                t.px(x + 1, y, "gunmetal", 2)
    t.hline(0, 15, 0, "gunmetal", 5)
    t.hline(0, 15, 15, "gunmetal", 1)
    return t


@texture
def wellhead_paint():
    """The wellhead («фонтанная арматура»): red painted valve bodies, the heat exchanger shell, a hot pipe (red) and
    a cold one (blue) — the loop down and up."""
    t = Tex()
    n = "wellhead_paint"
    region(n, "red", 0, 0, 6, 6)
    plate_region(t, 0, 0, 6, 6, "red", 3)
    region(n, "shell", 6, 0, 4, 12)
    strip(t, 6, 0, 4, 12, "steel", [5, 6, 4, 3], rings=(0, 5, 11))
    region(n, "hot", 10, 0, 3, 16)
    strip(t, 10, 0, 3, 16, "red", [5, 4, 2], rings=(5, 11))
    region(n, "cold", 13, 0, 3, 16)
    strip(t, 13, 0, 3, 16, "cyan", [4, 3, 1], rings=(5, 11))
    region(n, "flange", 0, 6, 6, 2)
    t.hline(0, 5, 6, "steel", 6)
    t.hline(0, 5, 7, "steel", 3)
    return t


@model
def derrick_floor():
    """The drill floor of the rig (3x3): a tread plate deck on steel sills, the rotary table in the middle with the
    kelly bushing, handrail posts, the drawworks drum at the back."""
    m = Model(slots(st="well_steel", floor="well_floor", cu="steam_copper", brass="steam_brass"), particle="well_floor")
    s, b = UV["well_steel"], UV["steam_brass"]
    m.box((-16, 0, -16), (32, 6, 32), {"up": "floor", "down": "floor", "north": ("st", s["plate"]),
                                       "south": ("st", s["plate"]), "east": ("st", s["plate"]),
                                       "west": ("st", s["plate"])}, name="deck")
    m.box((-16, 5, -16), (32, 6.5, -15), ("st", s["hazard"]), name="toe board")
    m.box((-3, 6, -3), (19, 7.5, 19), ("st", [0, 4, 10, 14]), name="table base")
    m.box((3, 7.51, 3), (13, 7.51, 13), {"up": ("st", s["table"])}, name="rotary table")
    # drawworks at the back: a drum with cable and a motor housing
    m.octagon("x", (12, 26), 3.5, -12, 12, ("st", s["casing"]), caps={"west": ("brass", b["plain"]),
                                                                        "east": ("brass", b["plain"])},
              name="drawworks drum")
    m.box((14, 6, 20), (30, 16, 31), ("st", s["plate"]), name="motor")
    m.box((15, 16, 21), (29, 17, 30), ("st", s["hazard"]), name="motor top")
    for x0, z0 in ((-15, -15), (30, -15), (-15, 30), (30, 30)):
        m.box((x0, 6, z0), (x0 + 1, 18, z0 + 1), ("st", s["beam"]), name="rail post")
    m.box((-15, 17, -15), (31, 18, -14), ("st", s["beam"]), name="rail", rot=None)
    return m


@model
def derrick_section():
    """One storey (16 high) of the derrick mast, 2 blocks wide over the middle of the 3x3: four legs and an X brace in
    each of the two squares of every face."""
    m = Model(slots(st="well_steel"), particle="well_steel")
    s = UV["well_steel"]
    lo, hi = -8, 24
    for x0 in (lo, hi - 2):
        for z0 in (lo, hi - 2):
            m.box((x0, 0, z0), (x0 + 2, 16, z0 + 2), ("st", s["beam"]), name="leg")
    for k in range(2):
        c = lo + 8 + 16 * k
        for z in (lo + 1, hi - 1):
            for ang in (45.0, -45.0):
                m.box((c - 10.6, 7.5, z - 0.5), (c + 10.6, 8.5, z + 0.5), ("st", s["brace"]),
                      rot=("z", ang, (c, 8, z)), name="brace")
        for x in (lo + 1, hi - 1):
            for ang in (45.0, -45.0):
                m.box((x - 0.5, 7.5, c - 10.6), (x + 0.5, 8.5, c + 10.6), ("st", s["brace"]),
                      rot=("x", ang, (x, 8, c)), name="brace")
    m.box((lo, 15, lo), (hi, 16, lo + 1), ("st", s["beam"]), name="girt")
    m.box((lo, 15, hi - 1), (hi, 16, hi), ("st", s["beam"]), name="girt")
    m.box((lo, 15, lo), (lo + 1, 16, hi), ("st", s["beam"]), name="girt")
    m.box((hi - 1, 15, lo), (hi, 16, hi), ("st", s["beam"]), name="girt")
    return m


@model
def derrick_crown():
    """The crown: a platform on the mast top with the crown block (sheaves) and a lamp."""
    m = Model(slots(st="well_steel", brass="steam_brass", floor="well_floor"), particle="well_steel")
    s, b = UV["well_steel"], UV["steam_brass"]
    m.box((-10, 0, -10), (26, 2, 26), {"up": "floor", "down": "floor", "north": ("st", s["hazard"]),
                                       "south": ("st", s["hazard"]), "east": ("st", s["hazard"]),
                                       "west": ("st", s["hazard"])}, name="crown deck")
    m.box((2, 2, 4), (14, 8, 12), ("st", s["plate"]), name="crown block")
    for x0 in (3, 7, 11):
        m.octagon("x", (6, 8), 3.0, x0, x0 + 1.5, ("brass", b["band"]), caps={"west": ("brass", b["plain"]),
                                                                               "east": ("brass", b["plain"])},
                  name="sheave")
    for x0, z0 in ((-10, -10), (25, -10), (-10, 25), (25, 25)):
        m.box((x0, 2, z0), (x0 + 1, 9, z0 + 1), ("st", s["beam"]), name="rail post")
    return m


@model
def derrick_hook():
    """The travelling block and hook hanging on the drilling line, with the swivel and the top of the kelly."""
    m = Model(slots(st="well_steel", brass="steam_brass"), particle="well_steel")
    s, b = UV["well_steel"], UV["steam_brass"]
    for x in (6.5, 9):
        m.box((x, 14, 7.5), (x + 0.5, 32, 8), ("st", s["cable"]), name="line")
    m.box((4, 6, 5), (12, 14, 11), ("st", s["hazard"]), name="travelling block")
    m.box((6.5, 3, 6.5), (9.5, 6, 9.5), ("brass", b["plain"]), name="swivel")
    m.box((7, 0, 7), (9, 3, 9), ("st", s["plate"]), name="hook")
    return m


@model
def well_kelly():
    """The kelly: the square drill pipe turned by the rotary table (the renderer spins it and lowers it as the well
    deepens)."""
    m = Model(slots(st="well_steel"), particle="well_steel")
    s = UV["well_steel"]
    m.rod((7, 0, 7), (9, 16, 9), "y", "st", s["kelly"], name="kelly")
    return m


@model
def wellhead():
    """The well in production (1 block): a flanged casing head, a stack of red gate valves with hand wheels, a tee
    with the hot line out and the cold line in, a pressure gauge, a heat exchanger beside it feeding the heat main."""
    m = Model(slots(paint="wellhead_paint", st="well_steel", gauge="steam_gauge", brass="steam_brass",
                    cu="steam_copper"), particle="wellhead_paint")
    w, s, g, b, c = UV["wellhead_paint"], UV["well_steel"], UV["steam_gauge"], UV["steam_brass"], UV["steam_copper"]
    m.octagon("y", (8, 8), 4.0, 0, 3, ("st", s["casing"]), caps={"up": ("st", s["table"])}, name="casing head")
    m.box((3.5, 3, 3.5), (12.5, 4, 12.5), ("paint", w["flange"]), name="flange")
    for y0 in (4.0, 8.5):
        m.box((5, y0, 5), (11, y0 + 3.5, 11), ("paint", w["red"]), name="gate valve")
        m.box((4.5, y0 + 3.5, 4.5), (11.5, y0 + 4.5, 11.5), ("paint", w["flange"]), name="valve flange")
        m.box((7.5, y0 + 1, 11), (8.5, y0 + 2, 13), ("brass", b["plain"]), name="stem")
        m.box((5.5, y0 - 0.5, 13), (10.5, y0 + 4.5, 13.7), {"south": ("gauge", g["wheel"]),
                                                          "north": ("gauge", g["wheel"]),
                                                          "east": ("gauge", g["rim"]), "west": ("gauge", g["rim"]),
                                                          "up": ("gauge", g["rim"]), "down": ("gauge", g["rim"])},
              name="hand wheel")
    m.box((6, 13, 6), (10, 16, 10), ("paint", w["red"]), name="tee")
    m.rod((10, 13.5, 6.5), (16, 16.5, 9.5), "x", "paint", w["hot"], name="hot line")
    m.rod((0, 13.5, 6.5), (6, 16.5, 9.5), "x", "paint", w["cold"], name="cold line")
    m.box((7.3, 16, 7.3), (8.7, 17.5, 8.7), ("brass", b["plain"]), name="gauge stem")
    m.octagon("z", (8, 19.5), 2.0, 6.8, 8.2, ("brass", b["band"]), caps={"north": ("gauge", [1, 1, 5, 5])},
              name="gauge")
    return m


@model
def casing_cut():
    """A piece of the well column cut open for the pictures: the back half of the steel casing, the cold water going
    down on the left and the hot water coming up on the right."""
    m = Model(slots(st="well_steel", paint="wellhead_paint"), particle="well_steel")
    s, w = UV["well_steel"], UV["wellhead_paint"]
    m.box((3, 0, 8), (13, 16, 9.5), ("st", s["casing"]), name="casing back")
    m.box((3, 0, 4.5), (4.5, 16, 8), ("st", s["casing"]), name="casing side")
    m.box((11.5, 0, 4.5), (13, 16, 8), ("st", s["casing"]), name="casing side")
    m.rod((5, 0, 5.5), (7, 16, 7.5), "y", "paint", w["cold"], name="down pipe")
    m.rod((9, 0, 5.5), (11, 16, 7.5), "y", "paint", w["hot"], name="up pipe")
    return m


# ------------------------------------------------------------------ output
def build():
    images = {ref(name): fn().image() for name, fn in TEXTURES.items()}
    models = {name: fn().json() for name, fn in MODELS.items()}
    return images, models


def write(out_dir):
    images, models = build()
    tex_root = os.path.join(out_dir, "assets", NS, "textures", TEX_DIR)
    mod_root = os.path.join(out_dir, "assets", NS, "models", TEX_DIR)
    for d in (tex_root, mod_root):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith((".png", ".json")):
                os.remove(os.path.join(d, f))
    for name, img in images.items():
        img.save(os.path.join(tex_root, name.split("/")[-1] + ".png"))
    for name, m in models.items():
        with open(os.path.join(mod_root, name + ".json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(m, fh, indent=1)
    with open(os.path.join(mod_root, "_pivots.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(PIVOTS, fh, indent=1)
    return images, models


def preview_sheet(images, path, scale=8, cols=8):
    names = sorted(images)
    rows = (len(names) + cols - 1) // cols
    cell = 16 * scale + 8
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (34, 38, 48, 255))
    for i, n in enumerate(names):
        img = images[n].resize((16 * scale, 16 * scale), Image.NEAREST)
        sheet.paste(img, ((i % cols) * cell + 4, (i // cols) * cell + 4), img)
    sheet.save(path)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0] if args else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build",
                                            "defense_assets")
    images, models = write(out)
    if "--preview" in sys.argv:
        preview_sheet(images, sys.argv[sys.argv.index("--preview") + 1])
    print(f"{len(images)} textures, {len(models)} models -> {out}")


if __name__ == "__main__":
    main()
