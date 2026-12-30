"""Building blocks for the Underfrost mobs (GeckoLib): geometry in Blockbench coordinates, box UV packing, painted
textures with a glow mask, and animation files.

A mob script builds a Model (bones with cubes, each cube tagged with a material), paints it with material functions
over a palette, adds animations and calls write(). Conventions: model pixels (16 = 1 block), the creature faces -Z
(north), ground at y = 0. Cube rotations and pivots are given as Blockbench shows them; geo() converts them to the
Bedrock geometry GeckoLib reads (x mirrored, rotation x/y negated), the same way Blockbench's own codec does.
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, "mods", "frost-escalation", "src", "main", "resources", "assets", "frostescalation")


# ------------------------------------------------------------------ geometry
class Cube:
    def __init__(self, name, frm, to, mat, rot=None, piv=None, inflate=0.0, **params):
        self.name, self.frm, self.to, self.mat = name, list(frm), list(to), mat
        self.rot, self.piv, self.inflate, self.params = rot, piv, inflate, params
        self.uv = None

    @property
    def size(self):
        return [b - a for a, b in zip(self.frm, self.to)]

    def mirrored(self, name=None):
        """The same cube on the other side of x = 0 (rotations about y and z flip)."""
        rot = [self.rot[0], -self.rot[1], -self.rot[2]] if self.rot else None
        piv = [-self.piv[0], self.piv[1], self.piv[2]] if self.piv else None
        return Cube(name or self.name.replace("_l", "_r"), [-self.to[0], self.frm[1], self.frm[2]],
                    [-self.frm[0], self.to[1], self.to[2]], self.mat, rot, piv, self.inflate, **self.params)


class Bone:
    def __init__(self, model, name, parent, pivot, rot=None):
        self.model, self.name, self.parent, self.pivot, self.rot = model, name, parent, list(pivot), rot
        self.cubes = []

    def cube(self, name, frm, to, mat, rot=None, piv=None, inflate=0.0, mirror=False, **params):
        c = Cube(name, frm, to, mat, rot, piv, inflate, **params)
        self.cubes.append(c)
        if mirror:
            self.cubes.append(c.mirrored())
        return c


class Model:
    def __init__(self, name, tw=128, th=128, bounds=(4, 3)):
        self.name, self.tw, self.th, self.bounds = name, tw, th, bounds
        self.bones = []
        self.animations = {}

    def bone(self, name, parent, pivot, rot=None):
        b = Bone(self, name, parent, pivot, rot)
        self.bones.append(b)
        return b

    def mirror_bone(self, src, name=None, parent=None):
        """A left bone copied to the right side (pivot, rotation and cubes mirrored)."""
        rot = [src.rot[0], -src.rot[1], -src.rot[2]] if src.rot else None
        b = self.bone(name or src.name.replace("_l", "_r"), parent or src.parent, [-src.pivot[0], src.pivot[1], src.pivot[2]], rot)
        b.cubes = [c.mirrored() for c in src.cubes]
        return b

    def cubes(self):
        return [c for b in self.bones for c in b.cubes]

    # -------------------------------------------------------------- uv
    def pack(self):
        def net(c):
            w, h, d = (max(1, math.ceil(v)) for v in c.size)
            return 2 * (w + d), d + h
        order = sorted(self.cubes(), key=lambda c: (-net(c)[1], -net(c)[0]))
        x = y = shelf = 0
        for c in order:
            nw, nh = net(c)
            if x + nw > self.tw:
                x, y, shelf = 0, y + shelf, 0
            if y + nh > self.th:
                raise SystemExit(f"{self.name}: texture {self.tw}x{self.th} full at {c.name}")
            c.uv = [x, y]
            x += nw
            shelf = max(shelf, nh)
        return y + shelf

    def geo(self):
        bones = []
        for b in self.bones:
            e = {"name": b.name, "pivot": [-b.pivot[0], b.pivot[1], b.pivot[2]]}
            if b.parent:
                e["parent"] = b.parent
            if b.rot:
                e["rotation"] = [-b.rot[0], -b.rot[1], b.rot[2]]
            if b.cubes:
                e["cubes"] = []
                for c in b.cubes:
                    w, h, d = c.size
                    ce = {"origin": [-c.to[0], c.frm[1], c.frm[2]], "size": [w, h, d], "uv": c.uv}
                    if c.inflate:
                        ce["inflate"] = c.inflate
                    if c.rot:
                        ce["rotation"] = [-c.rot[0], -c.rot[1], c.rot[2]]
                        ce["pivot"] = [-c.piv[0], c.piv[1], c.piv[2]]
                    e["cubes"].append(ce)
            bones.append(e)
        bw, bh = self.bounds
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{self.name}", "texture_width": self.tw, "texture_height": self.th,
                            "visible_bounds_width": bw, "visible_bounds_height": bh,
                            "visible_bounds_offset": [0, bh / 2, 0]},
            "bones": bones}]}

    # -------------------------------------------------------------- animation
    def anim(self, name, length, bones, loop=True):
        """bones: {bone: {"rotation"|"position"|"scale": value}}, value = [x, y, z] (numbers or molang strings) or
        {time: [x, y, z]}. Rotations in degrees as Blockbench shows them."""
        self.animations[f"animation.{self.name}.{name}"] = {"loop": loop, "animation_length": length, "bones": bones}


def wave(amp, period, phase=0.0, offset=0.0):
    """Molang: a sine wave over the animation time, in degrees; period in seconds, phase in degrees."""
    s = f"math.sin(query.anim_time * {360.0 / period:.4f} + {phase:.1f}) * {amp}"
    return s if not offset else f"{offset} + {s}"


def keys(points):
    """{time: [x, y, z]} with time keys as strings, the way animation files write them."""
    return {f"{t:g}": v for t, v in points}


# ------------------------------------------------------------------ painting
def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _hash(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, y, scale, seed):
    """Smooth value noise in 0..1 for mottled skin."""
    fx, fy = x / scale, y / scale
    x0, y0 = math.floor(fx), math.floor(fy)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = _hash(x0, y0, seed), _hash(x0 + 1, y0, seed)
    c, d = _hash(x0, y0 + 1, seed), _hash(x0 + 1, y0 + 1, seed)
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


class Painter:
    def __init__(self, model, palette, seed=1):
        self.m = model
        self.pal = {k: hexc(v) for k, v in palette.items()}
        self.img = Image.new("RGBA", (model.tw, model.th), (0, 0, 0, 0))
        self.glow = Image.new("RGBA", (model.tw, model.th), (0, 0, 0, 0))
        self.rnd = random.Random(seed)
        self.seed = seed

    def c(self, key):
        return self.pal[key] if isinstance(key, str) else key

    def px(self, x, y, col, alpha=255, glow=None):
        if 0 <= x < self.m.tw and 0 <= y < self.m.th:
            self.img.putpixel((x, y), tuple(col) + (alpha,))
            if glow is not None:
                self.glow.putpixel((x, y), tuple(glow) + (255,))

    def jit(self, col, amt=4):
        k = self.rnd.randint(-amt, amt)
        return tuple(max(0, min(255, v + k)) for v in col)

    @staticmethod
    def faces(c):
        """Box UV faces of a cube: name -> (x, y, w, h). north is the front (-Z), up the top."""
        w, h, d = (max(1, math.ceil(v)) for v in c.size)
        u, v = c.uv
        return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
                "east": (u, v + d, d, h), "north": (u + d, v + d, w, h),
                "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}

    def fill(self, rect, fn):
        x0, y0, w, h = rect
        for yy in range(h):
            for xx in range(w):
                r = fn(xx, yy, w, h)
                if r is None:
                    continue
                if len(r) == 2 and isinstance(r[0], tuple):
                    col, glow = r
                    self.px(x0 + xx, y0 + yy, col, glow=glow)
                elif len(r) == 4:
                    self.px(x0 + xx, y0 + yy, r[:3], alpha=r[3])
                else:
                    self.px(x0 + xx, y0 + yy, r)

    def paint(self, materials):
        for c in self.m.cubes():
            materials[c.mat](self, c)


# ------------------------------------------------------------------ materials
def hide(p, c, top="m", side="b", low="s", belly="belly", dark="d", hi="l", spots=0.35, scale_px=True, belly_rows=2):
    """Reptile/fish skin: mottled darker blotches (value noise), staggered scales, back lighter than flanks, a pale
    belly with scute lines. Faces share world-ish noise coordinates so blotches run across edges a little."""
    f = p.faces(c)
    T, S, L, B, D, H = (p.c(k) for k in (top, side, low, belly, dark, hi))

    def skin(base, xx, yy, ox, oy):
        n = vnoise(xx + ox, yy + oy, 4.0, p.seed)
        col = mix(base, D, max(0.0, (n - (1 - spots)) * 2.2)) if spots else base
        if scale_px:
            sx = (xx + (yy // 2) % 2 * 2) % 4
            if yy % 2 == 0 and sx == 0:
                col = mix(col, H, 0.35)
            elif yy % 2 == 1 and sx >= 2:
                col = mix(col, D, 0.18)
        return p.jit(col, 3)

    ox = c.uv[0] * 0.7
    oy = c.uv[1] * 0.7
    p.fill(f["up"], lambda x, y, w, h: skin(mix(T, H, 0.15 if min(x, w - 1 - x) > 1 else 0.0), x, y, ox, oy))
    for k in ("east", "west", "north", "south"):
        def side_px(x, y, w, h, k=k):
            if y >= h - belly_rows:
                return p.jit(mix(L, B, (y - (h - belly_rows) + 1) / belly_rows), 3)
            return skin(mix(S, L, y / max(1, h - belly_rows)), x, y, ox + 31, oy + 17)
        p.fill(f[k], side_px)
    p.fill(f["down"], lambda x, y, w, h: p.jit(mix(B, L, 0.35) if y % 3 == 0 else (mix(B, (255, 255, 255), 0.12) if y % 3 == 1 else B), 3))


def plate(p, c, base="plate", dark="plate_d", light="plate_l", rime="rime", frost=0.2):
    """Armour scute: a lit ridge, dark seams at the ends, rime crust on top."""
    f = p.faces(c)
    B, D, L, R = (p.c(k) for k in (base, dark, light, rime))

    def top(x, y, w, h):
        if y == 0 or y == h - 1 or x == 0 or x == w - 1:
            return p.jit(D, 3)
        col = L if y == 1 else B
        if frost and p.rnd.random() < frost:
            col = mix(col, R, 0.8)
        return p.jit(col, 3)
    p.fill(f["up"], top)
    for k in ("north", "south", "east", "west", "down"):
        p.fill(f[k], lambda x, y, w, h: p.jit(L if y == 0 else (D if y == h - 1 else B), 3))


def crystal(p, c, light="ice_l", base="ice", dark="ice_d", white="ice_w", glow=True, alpha=235):
    """Ice crystal: glassy faces with a bright lit edge, a darker inner core band and a white tip; the core glows."""
    f = p.faces(c)
    L, B, D, W = (p.c(k) for k in (light, base, dark, white))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return W
            if k == "down":
                return D
            t = y / max(1, h - 1)
            col = mix(L, B, t * 0.8)
            core = w >= 3 and x == w // 2
            if core:
                col = mix(col, D, 0.45)
            if x == 0:
                col = mix(col, W, 0.6)
            elif x == w - 1:
                col = mix(col, D, 0.35)
            if y == 0:
                col = mix(col, W, 0.5)
            col = p.jit(col, 2)
            if glow and core and y < h * 0.7:
                return (col, mix(B, L, 0.4))
            return col + (alpha,) if alpha < 255 else col
        p.fill(rect, px)


def facet(p, c, light="ice_l", mid="ice", dark="ice_d", deep="ice_dd", white="ice_w", glow=True):
    """Faceted crystal: every side split into a lit and a shaded facet, the four sides in different tones so the prism
    reads from any angle, a white highlight on the lit edge, a frosty white tip on top and a glowing streak inside
    (glow="tip": the whole crystal glows faintly, for small tips and shards)."""
    f = p.faces(c)
    L, M, D, Dd, W = (p.c(k) for k in (light, mid, dark, deep, white))
    tones = {"north": (L, M), "east": (M, L), "south": (M, D), "west": (L, D)}
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return p.jit(mix(W, L, 0.3 if (x + y) % 2 else 0.0), 2)
            if k == "down":
                return p.jit(Dd, 2)
            a, b = tones[k]
            col = a if x < (w + 1) // 2 else b
            col = mix(col, W, max(0.0, 0.2 - y / max(1, h - 1) * 0.4))
            if x == 0 and k in ("north", "east"):
                col = mix(col, W, 0.55)
            if y == 0:
                col = mix(col, W, 0.4)
            col = p.jit(col, 2)
            if glow == "tip":
                return (col, mix(D, L, 0.5))
            if glow and w >= 3 and abs(x - (w - 1) / 2) <= 0.5 and h * 0.2 <= y <= h * 0.85:
                g = mix(L, W, 0.5)
                return (mix(col, g, 0.6), g)
            return col
        p.fill(rect, px)


def eye(p, c, rim="eye_d", iris="eye", hot="eye_l", pupil=None, slit=True):
    """Glowing eye: dark rim, glowing iris, a slit pupil; the iris goes into the glow mask."""
    f = p.faces(c)
    R, I, Hh = (p.c(k) for k in (rim, iris, hot))
    P_ = p.c(pupil) if pupil else None
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k in ("down", "south"):
                return R
            if w <= 2 and h <= 2:
                return (I, I)
            if x in (0, w - 1) or y in (0, h - 1):
                return R
            if P_ and slit and x == w // 2:
                return (P_, P_)
            col = Hh if (x == 1 and y == 1) else I
            return (col, col)
        p.fill(rect, px)


def glow_mat(p, c, base="glow", hot="glow_l", dark=None):
    """Something that shines by itself (a lure, a heart, embers): all into the glow mask, hot centre."""
    f = p.faces(c)
    B, Hh = p.c(base), p.c(hot)
    D = p.c(dark) if dark else mix(B, (0, 0, 0), 0.3)
    for k, rect in f.items():
        def px(x, y, w, h):
            edge = min(x, w - 1 - x, y, h - 1 - y)
            col = Hh if edge >= 1 and (w > 2 and h > 2) else (B if edge >= 0 else D)
            if w > 2 and h > 2 and edge == 0:
                col = mix(B, D, 0.3)
            return (p.jit(col, 2), col)
        p.fill(rect, px)


def tooth(p, c, base="tooth", dark="tooth_d"):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.c(base) if y < h - 1 or h == 1 else p.c(dark))


def mouth(p, c, inside="mouth", deep="mouth_d", gum="gum", teeth="tooth", outer=None, which="up"):
    """A jaw part: the face 'which' is the inside of the mouth (gums, a tooth row on the rim); the rest is outer."""
    f = p.faces(c)
    M, Dd, G, Tt = (p.c(k) for k in (inside, deep, gum, teeth))
    if outer:
        outer(p, c)

    def inner(x, y, w, h):
        ring = min(x, w - 1 - x, y, h - 1 - y)
        if ring == 0:
            return Tt if (x + y) % 2 == 0 else mix(Tt, G, 0.4)
        if ring == 1:
            return G
        return Dd if (x * 3 + y) % 4 == 0 else M
    p.fill(f[which], inner)


def membrane(p, c, base="fin", dark="fin_d", light="fin_l", alpha=225):
    """Fin or wing membrane: rays fanning along its length, a pale trailing edge, slightly see-through."""
    f = p.faces(c)
    B, D, L = (p.c(k) for k in (base, dark, light))
    for k in ("up", "down"):
        def px(x, y, w, h, k=k):
            col = B if k == "up" else mix(B, D, 0.4)
            if x % 3 == 0:
                col = mix(col, D, 0.55)
            if y == h - 1 or x == w - 1:
                col = mix(col, L, 0.7)
            return p.jit(col, 3) + (alpha,)
        p.fill(f[k], px)
    for k in ("north", "south", "east", "west"):
        p.fill(f[k], lambda x, y, w, h: p.jit(D, 3))


def solid(p, c, base, dark=None, light=None, noise=4):
    """Plain shaded material: lighter top edge, darker bottom edge on the sides."""
    f = p.faces(c)
    B = p.c(base)
    D = p.c(dark) if dark else mix(B, (0, 0, 0), 0.3)
    L = p.c(light) if light else mix(B, (255, 255, 255), 0.18)
    p.fill(f["up"], lambda x, y, w, h: p.jit(L, noise))
    p.fill(f["down"], lambda x, y, w, h: p.jit(D, noise))
    for k in ("north", "south", "east", "west"):
        p.fill(f[k], lambda x, y, w, h: p.jit(L if y == 0 else (D if y == h - 1 and h > 2 else B), noise))


def fur(p, c, base="fur", dark="fur_d", light="fur_l"):
    """Fur or felt: streaks running down, light tips at the top edge, darker roots below."""
    f = p.faces(c)
    B, D, L = (p.c(k) for k in (base, dark, light))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            n = _hash(x + rect[0], 0, p.seed) if k != "up" else _hash(x + rect[0], y + rect[1], p.seed)
            col = mix(B, L, n * 0.6) if n > 0.5 else mix(B, D, (0.5 - n) * 0.9)
            if k not in ("up", "down"):
                col = mix(col, D, y / max(1, h - 1) * 0.35)
                if y == 0:
                    col = mix(col, L, 0.4)
            return p.jit(col, 3)
        p.fill(rect, px)


def metal(p, c, base="metal", dark="metal_d", light="metal_l", patina="patina", patina_amt=0.3, rivets=True):
    """Old copper or iron: lit top, dark lower edge, green patina blotches, rivets in the corners."""
    f = p.faces(c)
    B, D, L, Pa = (p.c(k) for k in (base, dark, light, patina))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = L if k == "up" else (D if k == "down" else B)
            if k not in ("up", "down"):
                if y == 0:
                    col = mix(col, L, 0.5)
                elif y == h - 1:
                    col = mix(col, D, 0.6)
            n = vnoise(x + rect[0], y + rect[1], 3.0, p.seed + 7)
            if n > 1 - patina_amt:
                col = mix(col, Pa, min(1.0, (n - (1 - patina_amt)) * 3))
            if rivets and w >= 4 and h >= 4 and (x, y) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
                col = mix(L, (255, 255, 255), 0.25)
            return p.jit(col, 3)
        p.fill(rect, px)


def ice_block(p, c, base="ice", light="ice_l", dark="ice_d", white="ice_w", alpha=150):
    """Clear old ice: see-through, white cracks, frosted edges."""
    f = p.faces(c)
    B, L, D, W = (p.c(k) for k in (base, light, dark, white))
    for k, rect in f.items():
        def px(x, y, w, h):
            edge = min(x, w - 1 - x, y, h - 1 - y)
            if edge == 0:
                return mix(L, W, 0.5) + (220,)
            crack = (x + 2 * y) % 11 == 0 or (2 * x - y) % 13 == 0
            if crack and _hash(x, y, p.seed) > 0.35:
                return W + (200,)
            col = mix(B, L, vnoise(x + rect[0], y + rect[1], 5.0, p.seed))
            return col + (alpha,)
        p.fill(rect, px)


def flame(p, c, hot="flame_l", base="flame", dark="flame_d"):
    """Fire or embers: bright core rising to dark tips, all glowing."""
    f = p.faces(c)
    Hh, B, D = (p.c(k) for k in (hot, base, dark))
    for k, rect in f.items():
        def px(x, y, w, h):
            t = 1 - y / max(1, h - 1)
            n = _hash(x + rect[0], y + rect[1], p.seed)
            col = mix(Hh, B, t * 0.8 + n * 0.2) if t < 0.7 else mix(B, D, (t - 0.7) / 0.3)
            return (col, col)
        p.fill(rect, px)


# ------------------------------------------------------------------ output
def _neg(v):
    if isinstance(v, str):
        return f"-({v})"
    return -v if v else v


def _flip(vec, channel):
    """Blockbench editor values -> Bedrock animation file values (as Blockbench's own export writes them)."""
    x, y, z = vec
    if channel == "rotation":
        return [_neg(x), _neg(y), z]
    if channel == "position":
        return [_neg(x), y, z]
    return [x, y, z]


def _anim_file(model):
    out = {}
    for name, a in model.animations.items():
        bones = {}
        for bone, chans in a["bones"].items():
            bones[bone] = {}
            for ch, val in chans.items():
                if isinstance(val, dict):
                    bones[bone][ch] = {t: _flip(v, ch) for t, v in val.items()}
                else:
                    bones[bone][ch] = _flip(val, ch)
        out[name] = {"loop": a["loop"], "animation_length": a["animation_length"], "bones": bones}
    return {"format_version": "1.8.0", "animations": out}


def write(model, painter, materials):
    used = model.pack()
    painter.paint(materials)
    geo_path = os.path.join(ASSETS, "geo", "entity", f"{model.name}.geo.json")
    anim_path = os.path.join(ASSETS, "animations", "entity", f"{model.name}.animation.json")
    tex_dir = os.path.join(ASSETS, "textures", "entity")
    for d in (os.path.dirname(geo_path), os.path.dirname(anim_path), tex_dir):
        os.makedirs(d, exist_ok=True)
    with open(geo_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(model.geo(), fh, indent=2)
        fh.write("\n")
    with open(anim_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(_anim_file(model), fh, indent=2)
        fh.write("\n")
    painter.img.save(os.path.join(tex_dir, f"{model.name}.png"))
    if painter.glow.getbbox():
        painter.glow.save(os.path.join(tex_dir, f"{model.name}_glowmask.png"))
    print(f"{model.name}: {len(model.bones)} bones, {len(model.cubes())} cubes, texture rows {used}/{model.th}, "
          f"{len(model.animations)} animations")
