"""Helpers for the heating machines (furnace II and III, pipes, radiators): procedural textures in the style of
furnace_art.py, and geometry (tiled boxes, octagonal prisms, rings) that goes either into a model_render Scene (pictures)
or into a ModelSink (the JSON models of the game). Coordinates in pixels, 1 block = 16, y up, the front faces north.
Used by heating_model.py; first drawn for the concept board of the three furnaces.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import furnace_art as fa  # noqa: E402
from furnace_art import Canvas, rivet  # noqa: E402
from model_render import Resolver, Scene, translate  # noqa: E402

SQ2 = math.sqrt(2.0)
TAN = math.tan(math.radians(22.5))
IMAGES = {}


def R(src):
    return fa.Ramp(np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) for c in src.split())


RAMP = {name: fa.ramp(name) for name in ("gunmetal", "steel", "brass", "copper", "iron", "fire", "amber", "enamel",
                                          "soot", "rust", "rusty_copper", "blued_steel", "firebrick", "frost",
                                          "ice", "cold_steel", "wool", "glow", "cyan")}
RAMP["lagging"] = R("0c1a12 12271a 193524 214530 2a573c 356b4a 4a8460 6aa07c")
RAMP["frost_steel"] = R("1b2433 273347 35465f 485d7b 5f789a 7d97b7 a3b9d3 cfdcec")
RAMP["cryo"] = R("123a5a 1d5a85 2a7db0 3fa2d4 62c3ec 8edcf7 bfeffc eafcff")
RAMP["felt"] = R("3a3631 4d4842 625c54 777067 8e877c a59e92 bdb7ab d6d1c6")
RAMP["green_copper"] = R("16352c 1f4a3c 2a5f4d 377560 4a8c73 62a48a 85bea4 b0d8c4")


class NS:
    """What furnace_art's helpers read from a tier: ramps and wear."""

    def __init__(self, plate, wear=0.0, base=4, tier=2):
        self.tier = tier
        self.plate = RAMP[plate] if isinstance(plate, str) else plate
        self.rust = RAMP["rust"]
        self.steel = RAMP["gunmetal"]
        self.bright_steel = RAMP["steel"]
        self.brass = RAMP["brass"]
        self.iron = RAMP["iron"]
        self.fire = RAMP["fire"]
        self.brick = RAMP["firebrick"]
        self.soot = RAMP["soot"]
        self.amber = RAMP["amber"]
        self.enamel = RAMP["enamel"]
        self.wear = wear
        self.base = base
        self.rivet = self.brass if tier == 3 else self.plate


NS_TEX = "frostescalation:block/heating/"


def put(name, canvas_or_img):
    """Keeps a drawn texture under its game id (frostescalation:block/heating/<name>); save_textures writes them."""
    img = canvas_or_img if isinstance(canvas_or_img, Image.Image) else \
        Image.fromarray(np.clip(canvas_or_img.a, 0, 255).astype(np.uint8), "RGBA")
    IMAGES[NS_TEX + name] = img
    return NS_TEX + name


def save_textures(repo=REPO):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/block/heating")
    os.makedirs(out, exist_ok=True)
    for key, img in IMAGES.items():
        img.save(os.path.join(out, key[len(NS_TEX):] + ".png"))


def noise(c, rng, r, base, amount=0.12, lo=-1, hi=1, mask=None):
    for y in range(c.h):
        for x in range(c.w):
            if c.a[y, x, 3] == 0:
                continue
            v = rng.random()
            if v < amount:
                c.px(x, y, r[base + lo])
            elif v > 1 - amount * 0.6:
                c.px(x, y, r[base + hi])


# ------------------------------------------------------------------ textures

def tex_plate(name, ramp_name, base=4, wear=0.0, seed=1, rivet_ramp=None, seam=True, size=16):
    """Riveted boiler plate: a lap seam with rivets across the middle, rivets at the edges, rust if worn."""
    r = RAMP[ramp_name]
    rr = RAMP[rivet_ramp] if rivet_ramp else r
    rb = 4 if rivet_ramp else base
    rng = np.random.default_rng(seed)
    c = Canvas(size, size)
    c.fill(0, 0, size - 1, size - 1, r[base])
    noise(c, rng, r, base, 0.10)
    c.fill(0, 0, size - 1, 0, r[base + 1])
    c.fill(0, size - 1, size - 1, size - 1, r[base - 2])
    c.fill(size - 1, 0, size - 1, size - 1, r[base - 1])
    if seam:
        c.fill(0, 7, size - 1, 7, r[base - 2])
        c.fill(0, 8, size - 1, 8, r[base - 1])
        for x in range(3, size, 6):
            rivet(c, x, 10, rr, rb)
    if wear > 0:
        t = NS(ramp_name, wear)
        fa.rust_patch(c, rng, 1, size - 2, 3.0, t, 0.6 * wear)
        fa.rust_patch(c, rng, size - 2, 6, 2.5, t, 0.5 * wear)
        fa.rust_patch(c, rng, rng.integers(4, 12), size - 1, 4, t, 0.5 * wear)
        for x, y in ((3, 4), (12, 11)):
            if rng.random() < 0.6 * wear:
                fa.rust_streak(c, rng, x, y, t, int(rng.integers(2, 5)))
    else:
        for k in range(4):
            c.px(3 + k, 6 - k, r[base] * 0.5 + r[base + 1] * 0.5)
    return put(name, c)


def tex_lagging(name, ramp_name="lagging", band="brass"):
    """Boiler lagging: long enamel boards with a brass band strap at one edge."""
    r, b = RAMP[ramp_name], RAMP[band]
    rng = np.random.default_rng(7)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, r[4])
    for y in range(0, 16, 4):
        c.fill(0, y, 15, y, r[2])
        c.fill(0, y + 1, 15, y + 1, r[5])
    noise(c, rng, r, 4, 0.06)
    for x in range(0, 16, 7):
        c.px(x, 2, r[6])
    c.fill(14, 0, 15, 15, b[4])
    c.fill(14, 0, 14, 15, b[6])
    c.fill(15, 0, 15, 15, b[2])
    return put(name, c)


def tex_strip(name, ramp_name, base=4, bolts=True):
    r = RAMP[ramp_name]
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, r[base])
    c.fill(0, 0, 15, 1, r[base + 1])
    c.fill(0, 14, 15, 15, r[base - 2])
    c.fill(0, 7, 15, 8, r[base - 1])
    if bolts:
        for x in range(2, 16, 6):
            c.px(x, 4, r[min(7, base + 3)])
            c.px(x + 1, 5, r[base - 2])
            c.px(x, 11, r[min(7, base + 3)])
            c.px(x + 1, 12, r[base - 2])
    return put(name, c)


def tex_column(name, ramp_name, base=3, bands=True):
    """A pipe or a chimney seen from the side: lit left, dark right, bands."""
    r = RAMP[ramp_name]
    c = Canvas(16, 16)
    for x in range(16):
        k = x / 15
        idx = base + 1 if k < 0.25 else (base if k < 0.7 else base - 1)
        c.fill(x, 0, x, 15, r[idx])
    c.fill(15, 0, 15, 15, r[base - 2])
    if bands:
        c.fill(0, 0, 15, 1, r[base + 2])
        c.fill(0, 2, 15, 2, r[base - 2])
    rng = np.random.default_rng(3)
    noise(c, rng, r, base, 0.05)
    return put(name, c)


def tex_octagon_end(name, ramp_name, base=4, door=None, rivets=True, ring=True):
    """End cap of an octagonal drum, the octagon cut out; door = (ramp, radius) for a round door in the middle."""
    r = RAMP[ramp_name]
    c = Canvas(32, 32)
    a = 16
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - a, y + 0.5 - a
            if not fa.inside_octagon(dx, dy, a):
                continue
            d = math.hypot(dx, dy)
            k = 0.5 + 0.5 * (-(dx + dy) / (a * 1.5))
            idx = base + (1 if k > 0.75 else 0) - (1 if k < 0.3 else 0)
            c.px(x, y, r[idx])
            if ring and 12.5 < d < 13.6:
                c.px(x, y, r[base - 2])
    if rivets:
        for k in range(12):
            ang = k * math.tau / 12
            rivet(c, int(a + 14.2 * math.cos(ang)) - 1, int(a + 14.2 * math.sin(ang)) - 1, r, base)
    if door:
        dr, rad = door
        dr = RAMP[dr]
        for y in range(32):
            for x in range(32):
                dx, dy = x + 0.5 - a, y + 0.5 - a
                d = math.hypot(dx, dy)
                if d < rad:
                    k = -(dx + dy) / (rad * 2)
                    c.px(x, y, dr[3 + (1 if k > 0.25 else 0) - (1 if k < -0.3 else 0)])
                    if rad - 1.2 < d:
                        c.px(x, y, dr[1])
        for k in range(8):
            ang = k * math.tau / 8
            c.px(int(a + (rad - 2.2) * math.cos(ang)), int(a + (rad - 2.2) * math.sin(ang)), dr[6])
        c.fill(a - 1, a - 2, a, a + 1, dr[6])  # handle
        c.fill(int(a - rad) - 1, a - 4, int(a - rad), a - 2, dr[2])  # hinges
        c.fill(int(a - rad) - 1, a + 2, int(a - rad), a + 4, dr[2])
    return put(name, c)


def tex_octagon_top(name, ramp_name, base=4, rivets=True):
    return tex_octagon_end(name, ramp_name, base, None, rivets, ring=True)


def tex_glass(name, frame_ramp, base=4, glint=True):
    """Greenhouse glass: a frame of the tier's material, clear middle with two glints and frost in a corner."""
    r = RAMP[frame_ramp]
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 0, r[base + 1])
    c.fill(0, 0, 0, 15, r[base + 1])
    c.fill(0, 15, 15, 15, r[base - 1])
    c.fill(15, 0, 15, 15, r[base - 1])
    w = np.array([226, 240, 250], dtype=np.float32)
    if glint:
        for k in range(5):
            c.px(3 + k, 8 - k, w)
        for k in range(3):
            c.px(5 + k, 11 - k, w * 0.92)
    f = np.array([236, 246, 255], dtype=np.float32)
    for (x, y) in ((1, 14), (2, 14), (1, 13), (3, 14), (14, 1), (13, 1)):
        c.px(x, y, f)
    return put(name, c)


def tex_from(name, canvas):
    return put(name, canvas)


def tex_coil(name, ramp_name="copper", gap="soot"):
    r, g = RAMP[ramp_name], RAMP[gap]
    c = Canvas(16, 16)
    for y in range(16):
        k = y % 4
        col = [r[5], r[4], r[3], g[2]][k]
        c.fill(0, y, 15, y, col)
    for x in range(0, 16, 5):
        c.px(x, 1, r[6])
    return put(name, c)


def tex_plasma(name, ramp_name="fire", seed=5):
    """Emissive core: hot bands moving up."""
    r = RAMP[ramp_name]
    rng = np.random.default_rng(seed)
    c = Canvas(16, 16)
    for y in range(16):
        for x in range(16):
            v = 0.5 + 0.35 * math.sin(y * 0.9 + x * 0.35) + rng.uniform(-0.2, 0.2)
            c.px(x, y, r[int(np.clip(3 + v * 5, 2, 7))])
    return put(name, c)


def tex_panel(name, ramp_name, base=4, seed=2, glow_line=None):
    """Smooth machine panel: a recessed border, bolts in the corners."""
    r = RAMP[ramp_name]
    rng = np.random.default_rng(seed)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, r[base])
    noise(c, rng, r, base, 0.06)
    c.fill(0, 0, 15, 0, r[base + 1])
    c.fill(0, 0, 0, 15, r[base + 1])
    c.fill(15, 0, 15, 15, r[base - 2])
    c.fill(0, 15, 15, 15, r[base - 2])
    c.fill(2, 2, 13, 2, r[base - 1])
    c.fill(2, 2, 2, 13, r[base - 1])
    c.fill(13, 3, 13, 13, r[base + 1])
    c.fill(3, 13, 13, 13, r[base + 1])
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        c.px(x, y, r[min(7, base + 2)])
    if glow_line is not None:
        g = RAMP[glow_line]
        c.fill(7, 3, 8, 12, g[6])
    return put(name, c)


def tex_mesh(name, ramp_name="gunmetal", base=3):
    r = RAMP[ramp_name]
    c = Canvas(16, 16)
    for y in range(16):
        for x in range(16):
            if x % 4 == 0 or y % 4 == 0:
                c.px(x, y, r[base + (1 if (x + y) % 8 == 0 else 0)])
    c.fill(0, 0, 15, 0, r[base + 1])
    c.fill(0, 15, 15, 15, r[base - 1])
    return put(name, c)


def tex_radiator(name, ramp_name="steel", base=4):
    """Vertical fins of a radiator."""
    r = RAMP[ramp_name]
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, r[base - 2])
    for x in range(1, 16, 3):
        c.fill(x, 1, x + 1, 14, r[base])
        c.fill(x, 1, x, 14, r[base + 1])
    c.fill(0, 0, 15, 1, r[base + 1])
    c.fill(0, 14, 15, 15, r[base - 1])
    return put(name, c)


def tex_controller(name, frame="brass", face="soot"):
    """Front of the greenhouse climate controller: a screen with a growth curve, three lamps (heat, light, water)."""
    b, s = RAMP[frame], RAMP[face]
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, b[4])
    c.fill(0, 0, 15, 0, b[6])
    c.fill(0, 15, 15, 15, b[2])
    c.fill(1, 1, 14, 14, s[2])
    # screen: bevel, dark glass, a green curve going up
    c.fill(2, 2, 13, 8, s[1])
    c.fill(3, 3, 12, 7, RAMP["cryo"][0])
    g = RAMP["green_copper"]
    for x, y in ((3, 7), (4, 7), (5, 6), (6, 6), (7, 5), (8, 5), (9, 4), (10, 4), (11, 3), (12, 3)):
        c.px(x, y, g[6])
        if y < 7:
            c.fill(x, y + 1, x, 7, g[1])
    # three lamps under the screen
    for x, ramp, k in ((3, RAMP["fire"], 2), (7, RAMP["amber"], 5), (11, RAMP["cryo"], 4)):
        c.fill(x - 1, 10, x + 2, 13, s[1])
        c.fill(x, 11, x + 1, 12, ramp[k])
        c.px(x, 11, ramp[k + 2])
    return put(name, c)


# ------------------------------------------------------------------ geometry

def _faces(tex, faces):
    out = {}
    for face in faces:
        if isinstance(tex, dict):
            for key in (face, "side" if face not in ("up", "down") else "end", "all"):
                if key in tex:
                    out[face] = tex[key]
                    break
        else:
            out[face] = tex
    return out


ALL = ("north", "south", "east", "west", "up", "down")


def box(sc, frm, to, tex, faces=ALL, emissive=False, tint=(1, 1, 1), mode="tile", rot=None, shade=True):
    """mode 'tile': textures repeat every block in world space (the box is cut at block lines);
    mode 'fit': each face shows the whole texture once; rot = (axis, angle, origin) for 'fit' boxes."""
    texmap = _faces(tex, faces)
    if mode == "fit":
        el = {"from": list(frm), "to": list(to), "faces": {f: {"texture": t, "uv": [0, 0, 16, 16]} for f, t in texmap.items()}}
        if rot:
            el["rotation"] = {"axis": rot[0], "angle": rot[1], "origin": list(rot[2])}
        if not shade:
            el["shade"] = False
        sc.add({"elements": [el]}, emissive=emissive, tint=tint)
        return
    cuts = []
    for i in range(3):
        a, b = frm[i], to[i]
        pts = [a] + [k * 16 for k in range(int(math.floor(a / 16)) + 1, int(math.ceil(b / 16)))] + [b]
        cuts.append(pts)
    els = []
    for xi in range(len(cuts[0]) - 1):
        for yi in range(len(cuts[1]) - 1):
            for zi in range(len(cuts[2]) - 1):
                f = [cuts[0][xi], cuts[1][yi], cuts[2][zi]]
                t = [cuts[0][xi + 1], cuts[1][yi + 1], cuts[2][zi + 1]]
                base = [math.floor((f[i] + 1e-6) / 16) * 16 for i in range(3)]
                lf = [f[i] - base[i] for i in range(3)]
                lt = [t[i] - base[i] for i in range(3)]
                fc = {}
                for face, tx in texmap.items():
                    edge = {"west": xi == 0, "east": xi == len(cuts[0]) - 2, "down": yi == 0,
                            "up": yi == len(cuts[1]) - 2, "north": zi == 0, "south": zi == len(cuts[2]) - 2}[face]
                    if not edge:
                        continue
                    from model_render import default_uv
                    fc[face] = {"texture": tx, "uv": default_uv(face, lf, lt)}
                if fc:
                    el = {"from": f, "to": t, "faces": fc}
                    if not shade:
                        el["shade"] = False
                    els.append(el)
    if els:
        sc.add({"elements": els}, emissive=emissive, tint=tint)


def octo(sc, axis, centre, a0, a1, D, side, end0=None, end1=None, seg=16.0, across=1, emissive=False,
         tint=(1, 1, 1), ring_only=False):
    """Octagonal prism along `axis` ('x', 'y' or 'z') from a0 to a1, across flats D, centre = the other two coords.
    side: texture of the eight flats (each segment of `seg` px shows it once); end0/end1: octagon end textures."""
    s = D * TAN
    n = max(1, int(math.ceil((a1 - a0) / seg - 1e-6)))
    step = (a1 - a0) / n
    # local frame: u along the axis, (p, q) the cross-section
    def make(u0, u1, p0, p1, q0, q1):
        if axis == "x":
            return (u0, p0, q0), (u1, p1, q1)
        if axis == "y":
            return (p0, u0, q0), (p1, u1, q1)
        return (p0, q0, u0), (p1, q1, u1)
    c1, c2 = centre
    # which faces are the flats of box A (long along p) and box B (long along q)
    face_p = {"x": ("down", "up"), "y": ("west", "east"), "z": ("west", "east")}[axis]
    face_q = {"x": ("north", "south"), "y": ("north", "south"), "z": ("down", "up")}[axis]
    rot_axis = axis
    origin = {"x": lambda u: (u, c1, c2), "y": lambda u: (c1, u, c2), "z": lambda u: (c1, c2, u)}[axis]
    for k in range(n):
        u0, u1 = a0 + k * step, a0 + (k + 1) * step
        for j in range(across):
            w0, w1 = -s / 2 + j * s / across, -s / 2 + (j + 1) * s / across
            # A: flats facing ±p
            frm, to = make(u0, u1, c1 - D / 2, c1 + D / 2, c2 + w0, c2 + w1)
            box(sc, frm, to, side, faces=face_p, mode="fit", emissive=emissive, tint=tint)
            frm, to = make(u0, u1, c1 + w0, c1 + w1, c2 - D / 2, c2 + D / 2)
            box(sc, frm, to, side, faces=face_q, mode="fit", emissive=emissive, tint=tint)
            for ang in (45, -45):
                frm, to = make(u0, u1, c1 - D / 2, c1 + D / 2, c2 + w0, c2 + w1)
                box(sc, frm, to, side, faces=face_p, mode="fit", emissive=emissive, tint=tint,
                    rot=(rot_axis, ang, origin(u0)))
    for u, tex, sign in ((a0, end0, -1), (a1, end1, 1)):
        if not tex:
            continue
        e = 0.02 * sign
        if axis == "x":
            frm, to = (u + e, c1 - D / 2, c2 - D / 2), (u + e, c1 + D / 2, c2 + D / 2)
            face = "east" if sign > 0 else "west"
        elif axis == "y":
            frm, to = (c1 - D / 2, u + e, c2 - D / 2), (c1 + D / 2, u + e, c2 + D / 2)
            face = "up" if sign > 0 else "down"
        else:
            frm, to = (c1 - D / 2, c2 - D / 2, u + e), (c1 + D / 2, c2 + D / 2, u + e)
            face = "south" if sign > 0 else "north"
        box(sc, frm, to, tex, faces=(face,), mode="fit", emissive=emissive, tint=tint)


def ring(sc, y0, y1, cx, cz, D, t, tex, emissive=False):
    """A flat octagonal ring around a vertical axis: eight bars of thickness t (rotations only 0 and 45, as in the game)."""
    s = D * TAN + t * 0.6
    for sgn in (-1, 1):
        off = sgn * (D / 2 - t / 2)
        box(sc, (cx - s / 2, y0, cz + off - t / 2), (cx + s / 2, y1, cz + off + t / 2), tex, mode="fit", emissive=emissive)
        box(sc, (cx + off - t / 2, y0, cz - s / 2), (cx + off + t / 2, y1, cz + s / 2), tex, mode="fit", emissive=emissive)
        for ang in (45, -45):
            box(sc, (cx - s / 2, y0, cz + off - t / 2), (cx + s / 2, y1, cz + off + t / 2), tex, mode="fit", emissive=emissive,
                rot=("y", ang, (cx, y0, cz)))


def crop(sc, x, y, z, tex, h=16, tint=(1, 1, 1), size=16):
    """Cross model at block (x, y, z) in blocks, like vanilla crops and flowers."""
    ox, oy, oz = x * 16, y * 16, z * 16
    els = []
    for ang in (45, -45):
        els.append({"from": [ox + 8 - size * 0.45, oy, oz + 8], "to": [ox + 8 + size * 0.45, oy + h, oz + 8],
                    "rotation": {"axis": "y", "angle": ang, "origin": [ox + 8, oy + 8, oz + 8], "rescale": True},
                    "faces": {"north": {"texture": tex, "uv": [0, 0, 16, 16]},
                              "south": {"texture": tex, "uv": [0, 0, 16, 16]}}})
    sc.add({"elements": els}, tint=tint)


def ground(sc, x0, x1, z0, z1, top="minecraft:block/snow", side="minecraft:block/snow", y=-16):
    box(sc, (x0, y, z0), (x1, 0, z1), {"up": top, "side": side, "down": "minecraft:block/dirt"},
        faces=("up", "north", "west", "east", "south"))


def resolver():
    return Resolver(os.path.join(REPO, "mods/frost-escalation/src/main/resources/assets"), images=IMAGES)


class ModelSink:
    """Collects elements like a Scene collects models: emissive ones go into the glow model."""

    def __init__(self):
        self.main = []
        self.glow = []

    def add(self, model, matrix=None, emissive=False, tint=(1, 1, 1)):
        assert matrix is None
        (self.glow if emissive else self.main).extend(model["elements"])

    def add_light(self, *args):
        pass


def model_json(elements, offset, scale, particle):
    """Elements in pixels -> a vanilla model stored at 1/scale around offset (elements must stay within -16..32)."""
    textures = {}
    out = []

    def conv(p):
        return [round((p[i] - offset[i]) / scale, 4) for i in range(3)]
    for el in elements:
        e = {"from": conv(el["from"]), "to": conv(el["to"]), "faces": {}}
        for v in e["from"] + e["to"]:
            assert -16 <= v <= 32, (v, el)
        rot = el.get("rotation")
        if rot:
            assert rot["angle"] in (-45, -22.5, 0, 22.5, 45), rot
            e["rotation"] = {"angle": rot["angle"], "axis": rot["axis"], "origin": conv(rot["origin"])}
            if rot.get("rescale"):
                e["rotation"]["rescale"] = True
        if el.get("shade") is False:
            e["shade"] = False
        for face, spec in el["faces"].items():
            tex = spec["texture"]
            if tex not in textures:
                textures[tex] = "t%d" % len(textures)
            f = {"texture": "#" + textures[tex]}
            if "uv" in spec:
                f["uv"] = [round(u, 4) for u in spec["uv"]]
            e["faces"][face] = f
        out.append(e)
    tex_map = {v: k for k, v in textures.items()}
    tex_map["particle"] = particle
    return {"textures": tex_map, "elements": out}


def item_model(model):
    """A block model that is also its item: the vanilla block transforms (hand, ground, frame, a 3/4 icon) instead of
    none, which drew the item a whole block big in the hand and its back flat in a slot. A model that sticks out of
    its block gets an icon scaled down and centred to fit the slot, as a full block fits it."""
    model = dict(model, parent="minecraft:block/block")
    els = model.get("elements", [])
    if not els:
        return model
    # the gui transform: 30 degrees down, 225 around, 0.625; the slot is 16 px and a full block takes 14.1 x 15.7
    ax, ay = math.radians(30), math.radians(225)
    rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    rot = rx @ ry
    pts = []
    for e in els:
        lo, hi = e["from"], e["to"]
        for cx in (lo[0], hi[0]):
            for cy in (lo[1], hi[1]):
                for cz in (lo[2], hi[2]):
                    pts.append(rot @ ((np.array([cx, cy, cz]) - 8) * 0.625))
    pts = np.array(pts)
    x0, y0 = pts[:, 0].min(), pts[:, 1].min()
    x1, y1 = pts[:, 0].max(), pts[:, 1].max()
    if x0 >= -8.2 and x1 <= 8.2 and y0 >= -8.2 and y1 <= 8.2:
        return model
    k = min(1.0, 15.7 / (y1 - y0), 15.5 / (x1 - x0))
    model["display"] = {"gui": {"rotation": [30, 225, 0],
                                "translation": [round(-(x0 + x1) / 2 * k, 2) + 0.0, round(-(y0 + y1) / 2 * k, 2) + 0.0, 0],
                                "scale": [round(0.625 * k, 3)] * 3}}
    return model
