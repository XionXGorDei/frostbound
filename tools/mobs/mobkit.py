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


def face_uv(c):
    """Per-face UV of a cube: the same layout as box UV, but on whole pixels (sizes rounded up, at least 1), exactly the
    rectangles Painter.faces() paints. Plain box UV would not do: GeckoLib rounds box UV sizes DOWN, so on a cube
    1.5 wide every face after the first would sample half a pixel off, into its neighbour's paint."""
    x, y, z = (max(1, math.ceil(v)) for v in c.size)
    u, v = c.uv
    return {"north": {"uv": [u + z, v + z], "uv_size": [x, y]},
            "east": {"uv": [u, v + z], "uv_size": [z, y]},
            "south": {"uv": [u + 2 * z + x, v + z], "uv_size": [x, y]},
            "west": {"uv": [u + z + x, v + z], "uv_size": [z, y]},
            "up": {"uv": [u + z, v], "uv_size": [x, z]},
            "down": {"uv": [u + z + x, v + z], "uv_size": [x, -z]}}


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


def bar(bone, name, p0, p1, w, d=None, mat="bone", extend=0.0):
    """A long cube from point p0 to point p1 (a bone, a rib, an antler beam, a claw), w wide and d deep, turned so that
    its length runs along the line; extend lengthens it at both ends so joints overlap."""
    d = w if d is None else d
    dx, dy, dz = (p1[i] - p0[i] for i in range(3))
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    rx = math.degrees(math.acos(max(-1.0, min(1.0, dy / length))))
    ry = math.degrees(math.atan2(dx, dz)) if abs(dx) + abs(dz) > 1e-6 else 0.0
    cx, cy, cz = ((p0[i] + p1[i]) / 2 for i in range(3))
    half = length / 2 + extend
    return bone.cube(name, [round(cx - w / 2, 3), round(cy - half, 3), round(cz - d / 2, 3)],
                     [round(cx + w / 2, 3), round(cy + half, 3), round(cz + d / 2, 3)], mat,
                     rot=[round(rx, 2), round(ry, 2), 0], piv=[round(cx, 3), round(cy, 3), round(cz, 3)])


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
                    ce = {"origin": [-c.to[0], c.frm[1], c.frm[2]], "size": [w, h, d], "uv": face_uv(c)}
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


def bbmodel(model, ids=None):
    """The rest pose as a minimal Blockbench project (cubes and groups only), for the overlap check. ids, when given,
    is filled with element uuid -> Cube."""
    import uuid as _uuid
    elements = []
    nodes = {}
    for b in model.bones:
        nodes[b.name] = {"uuid": str(_uuid.uuid4()), "name": b.name, "origin": b.pivot, "rotation": b.rot or [0, 0, 0],
                         "children": []}
    for b in model.bones:
        for c in b.cubes:
            e = {"uuid": str(_uuid.uuid4()), "name": c.name, "type": "cube", "from": c.frm, "to": c.to,
                 "origin": c.piv or b.pivot, "rotation": c.rot or [0, 0, 0], "inflate": c.inflate,
                 "faces": {k: {"texture": 0} for k in ("north", "east", "south", "west", "up", "down")}}
            elements.append(e)
            nodes[b.name]["children"].append(e["uuid"])
            if ids is not None:
                ids[e["uuid"]] = c
    roots = []
    for b in model.bones:
        (nodes[b.parent]["children"] if b.parent else roots).append(nodes[b.name])
    return {"meta": {"format_version": "4.10", "model_format": "free", "box_uv": False}, "name": model.name,
            "elements": elements, "outliner": roots}


def _euler(rot):
    """Blockbench rotation (degrees, Euler order ZYX: x first, then y, then z) as a 3x3 matrix."""
    rx, ry, rz = (math.radians(a) for a in (rot or (0, 0, 0)))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    rxm = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    rym = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rzm = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))

    def mul(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mul(rzm, mul(rym, rxm))


def _turn(v, rot, piv):
    m = _euler(rot)
    d = [v[i] - piv[i] for i in range(3)]
    return [piv[i] + sum(m[i][k] * d[k] for k in range(3)) for i in range(3)]


def world_bounds(model, bones=None):
    """Rest-pose bounds of the model (or of the given bones and their children) in model pixels, every cube and bone
    rotation applied: ([min x, y, z], [max x, y, z]). For checking that feet and knuckles touch y = 0."""
    by = {b.name: b for b in model.bones}

    def chain(b):
        out = []
        while b is not None:
            out.append(b)
            b = by.get(b.parent)
        return out

    def under(b):
        return bones is None or any(x.name in bones for x in chain(b))
    lo, hi = [1e9] * 3, [-1e9] * 3
    for b in model.bones:
        if not under(b):
            continue
        for c in b.cubes:
            f = [v - c.inflate for v in c.frm]
            t = [v + c.inflate for v in c.to]
            for corner in ((x, y, z) for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])):
                v = list(corner)
                if c.rot:
                    v = _turn(v, c.rot, c.piv)
                for bb in chain(b):
                    if bb.rot:
                        v = _turn(v, bb.rot, bb.pivot)
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], v[i]), max(hi[i], v[i])
    return [round(v, 2) for v in lo], [round(v, 2) for v in hi]


CHECKER = os.environ.get("BB_COPLANAR", os.path.expanduser("~/.claude/skills/blockbench-modeling/scripts/find_coplanar_faces.mjs"))
_SHRINK = {"east": (0, "to"), "west": (0, "frm"), "up": (1, "to"), "down": (1, "frm"), "south": (2, "to"), "north": (2, "frm")}


def overlaps(model):
    """Face pairs of different cubes that lie in one plane and overlap (z-fighting), from the Blockbench skill's
    checker; None when the checker or Node is missing."""
    import subprocess
    import tempfile
    if not os.path.exists(CHECKER):
        return None
    ids = {}
    path = os.path.join(tempfile.gettempdir(), f"mobkit_{model.name}.bbmodel")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(bbmodel(model, ids), fh)
    try:
        res = subprocess.run(["node", CHECKER, path], capture_output=True, text=True)
    except OSError:
        return None
    if res.returncode != 0:
        return None
    out = []
    for c in json.loads(res.stdout).get("conflicts", []):
        a, b = ids.get(c["a"]["uuid"]), ids.get(c["b"]["uuid"])
        if a is not None and b is not None:
            out.append((a, b, c.get("faces", [])))
    return out


def _volume(c):
    return c.size[0] * c.size[1] * c.size[2]


def fix_overlaps(model, step=0.15, passes=4):
    """Pull the smaller cube of every z-fighting pair in by `step` pixels on the shared face, so the two faces no longer
    lie in one plane (a step this small does not show; the flicker does). Returns the pairs still left."""
    left = None
    for _ in range(passes):
        left = overlaps(model)
        if not left:
            return left
        done = set()
        for a, b, faces in left:
            for f in faces:
                # shrink the smaller cube; on a tie the one whose name sorts later
                first, second = sorted([(a, f.get("a_face")), (b, f.get("b_face"))], key=lambda cf: (_volume(cf[0]), cf[0].name))
                if _volume(first[0]) == _volume(second[0]):
                    first, second = second, first
                for small, face in (first, second):
                    axis, end_ = _SHRINK.get(face, (None, None))
                    if axis is not None and small.size[axis] > 2 * step + 0.1:
                        break
                else:
                    continue
                key = (id(small), face)
                if key in done:
                    continue
                done.add(key)
                if end_ == "to":
                    small.to[axis] = round(small.to[axis] - step, 4)
                else:
                    small.frm[axis] = round(small.frm[axis] + step, 4)
    return overlaps(model)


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


# a blow from the front: the whole creature recoils and squashes for a moment (beasts may define their own "hurt")
DEFAULT_HURT = {"rig_root": {
    "rotation": {"0": [0, 0, 0], "0.06": [17, 0, 4], "0.18": [-5, 0, -1], "0.3": [2, 0, 0], "0.4": [0, 0, 0]},
    "position": {"0": [0, 0, 0], "0.06": [0, 1.2, 1.6], "0.2": [0, 0, 0.4], "0.4": [0, 0, 0]},
    "scale": {"0": [1, 1, 1], "0.06": [1.08, 0.9, 1.08], "0.2": [0.97, 1.04, 0.97], "0.4": [1, 1, 1]}}}


def write(model, painter, materials):
    if f"animation.{model.name}.hurt" not in model.animations:
        model.anim("hurt", 0.4, DEFAULT_HURT, loop=False)
    left = fix_overlaps(model)
    if left is None:
        print(f"{model.name}: overlap check skipped (no Node or checker at {CHECKER})")
    elif left:
        print(f"{model.name}: {len(left)} overlapping face pairs left: " + ", ".join(f"{a.name}~{b.name}" for a, b, _ in left[:8]))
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
