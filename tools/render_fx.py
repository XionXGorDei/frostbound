#!/usr/bin/env python3
"""After-effects and props for concept pictures drawn with model_render.py: sky, fog, ambient occlusion, glow,
light beams, particles (snow, steam, sparks, flashes) and the vanilla mobs of the Frost Night as box models.

Pictures made with it are concept art, not the game: say so when they are shown. Everything is deterministic
(fixed seeds) so a picture can be drawn again after a model changes.

    fx = Post(sky=NIGHT_SKY, fog=(color, density, start), ao=1.0, bloom=0.8)
    fx.beam(apex, axis, half_angle_deg, length, color, strength)
    fx.sprites.append(Sprite(pos, size, image, additive=False))
    img = scene.render(..., post=fx)
"""
import io
import math
import os
import zipfile

import numpy as np
from PIL import Image, ImageFilter

import model_render as mr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _mods_dir():
    """server/mods of the main checkout (worktrees sit in .claude/worktrees/<name>)."""
    for cand in (os.path.join(ROOT, "server", "mods"),
                 os.path.join(ROOT, "..", "..", "..", "server", "mods")):
        if os.path.isdir(cand):
            return os.path.abspath(cand)
    return None


class JarResolver(mr.Resolver):
    """Textures from memory, then loose asset folders, then mod jars (Create, IE...), then the vanilla jar."""

    def __init__(self, images=None, asset_dirs=(), jars=()):
        super().__init__(None, images)
        self.asset_dirs = list(asset_dirs)
        self.jars = [zipfile.ZipFile(j) for j in jars if j and os.path.exists(j)]

    def __call__(self, name):
        if name in self.cache:
            return self.cache[name]
        if name not in self.images:
            ns, _, path = name.partition(":") if ":" in name else ("minecraft", "", name)
            rel = f"assets/{ns}/textures/{path}.png"
            for d in self.asset_dirs:
                f = os.path.join(d, rel)
                if os.path.exists(f):
                    self.images[name] = Image.open(f)
                    break
            else:
                for z in self.jars:
                    try:
                        self.images[name] = Image.open(io.BytesIO(z.read(rel)))
                        break
                    except KeyError:
                        continue
        return super().__call__(name)

    def model(self, name):
        """A block model from the jars or asset folders with its parents merged (textures and elements)."""
        def find(n):
            ns, _, path = n.partition(":") if ":" in n else ("minecraft", "", n)
            rel = f"assets/{ns}/models/{path}.json"
            for d in self.asset_dirs:
                f = os.path.join(d, rel)
                if os.path.exists(f):
                    with open(f, encoding="utf-8") as fh:
                        return __import__("json").load(fh)
            for z in self.jars + ([self.jar] if self.jar else []):
                try:
                    return __import__("json").loads(z.read(rel))
                except KeyError:
                    continue
            return None
        m = find(name)
        if m is None:
            raise KeyError(name)
        textures, elements, parent = dict(m.get("textures", {})), m.get("elements"), m.get("parent")
        while parent and not parent.startswith("builtin"):
            p = find(parent)
            if p is None:
                break
            for k, v in p.get("textures", {}).items():
                textures.setdefault(k, v)
            if elements is None:
                elements = p.get("elements")
            parent = p.get("parent")
        return {"textures": textures, "elements": elements or []}


def mod_jar(prefix):
    d = _mods_dir()
    if not d:
        return None
    for f in sorted(os.listdir(d)):
        if f.lower().startswith(prefix.lower()) and f.endswith(".jar"):
            return os.path.join(d, f)
    return None


# ------------------------------------------------------------------ colours
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


NIGHT_SKY = (rgb("060a16"), rgb("18223e"))          # zenith, horizon
FROST_NIGHT_SKY = (rgb("07061a"), rgb("2d2350"))    # violet murk of the Frost Night
FROST_FOG = rgb("2a2450")
NIGHT_FOG = rgb("16203a")


class Sprite:
    """A camera-facing square at a scene point: size in model pixels, image RGBA (pixel art scaled up crisply).
    additive sprites add light (flashes, sparks, embers); others are alpha blended (steam, snow, smoke)."""

    def __init__(self, pos, size, image, additive=False, opacity=1.0, glow=False, soft=False, max_px=None):
        self.max_px = max_px
        self.pos = np.array(pos, dtype=np.float64)
        self.size = float(size)
        self.image = image if isinstance(image, np.ndarray) else np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
        self.additive, self.opacity, self.glow, self.soft = additive, opacity, glow, soft


class Post:
    """The after-effects of one picture, applied in this order: ambient occlusion, fog, sky under everything,
    sprites (particles and beams, far to near), glow (bloom), vignette."""

    def __init__(self, sky=NIGHT_SKY, fog=None, ao=0.9, ao_radius=5.0, bloom=0.7, bloom_radius=14, vignette=0.35,
                 stars=0):
        self.sky, self.fog, self.ao, self.ao_radius = sky, fog, ao, ao_radius
        self.bloom, self.bloom_radius, self.vignette, self.stars = bloom, bloom_radius, vignette, stars
        self.sprites = []

    def beam(self, apex, axis, half_angle, length, color, strength=1.0, slices=90, start_radius=4.0):
        """A light beam in murk as additive soft discs along its axis (camera-facing, depth tested), widening with
        the cone and fading with distance: reads as a smooth volumetric cone from any side."""
        a = np.array(axis, dtype=np.float64)
        a /= np.linalg.norm(a)
        apex = np.array(apex, dtype=np.float64)
        col = np.array(color, dtype=np.float32)
        tan = math.tan(math.radians(half_angle))
        disc = soft_disc(32)
        for i in range(slices):
            t = (i + 0.5) / slices
            d = length * t ** 1.3
            r = start_radius + d * tan
            fall = (1 - t) ** 1.6
            img = disc.copy()
            img[..., :3] = col
            self.sprites.append(Sprite(apex + a * d, 2 * r, img, additive=True, soft=True,
                                       opacity=strength * fall * 6.0 / slices * (1.0 + 2.0 * (1 - t) ** 6)))

    def __call__(self, f):
        H, W = f.alpha.shape
        solid = f.alpha > 0
        if self.ao:
            f.color *= ambient_occlusion(f, self.ao_radius, self.ao)[..., None]
        sky = sky_image(W, H, self.sky, f.cam, self.stars)
        depth = np.where(solid, f.depth, np.float32(1e5))
        if self.fog is not None:
            col, dens, start = self.fog
            k = 1.0 - np.exp(-dens * np.maximum(0.0, depth - start))
            k = np.where(solid, k, 0.0).astype(np.float32)
            f.color = f.color * (1 - k[..., None]) + col * k[..., None]
        # sky under everything that was not drawn
        f.color = np.where(solid[..., None], f.color, sky)
        f.alpha = np.ones_like(f.alpha)
        glow_extra = np.zeros((H, W), dtype=np.float32)
        for s in sorted(self.sprites, key=lambda s: -float(f.cam.depth(s.pos[None])[0])):
            draw_sprite(f, depth, s, glow_extra)
        if self.bloom:
            f.color = bloom(f.color, np.maximum(f.glow, glow_extra), self.bloom, self.bloom_radius * f.ss)
        if self.vignette:
            yy, xx = np.mgrid[0:H, 0:W]
            r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / math.sqrt(2)
            f.color *= (1 - self.vignette * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]


def sky_image(W, H, sky, cam, stars=0):
    zen, hor = sky
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = zen * (1 - yy) + hor * yy
    img = np.broadcast_to(img, (H, W, 3)).copy()
    if stars:
        rng = np.random.default_rng(7)
        n = stars
        xs, ys = rng.integers(0, W, n), rng.integers(0, int(H * 0.7), n)
        b = rng.uniform(0.25, 0.8, n).astype(np.float32)
        for x, y, v in zip(xs, ys, b):
            img[y:y + 2, x:x + 2] += v * 0.6
    return img


def ambient_occlusion(f, radius, strength, samples=16):
    """Screen-space occlusion from the position and normal buffers: how much of the half space above each point is
    blocked by nearby drawn surfaces (radius in model pixels)."""
    H, W = f.alpha.shape
    pos, nrm = f.pos, f.normal
    solid = f.alpha > 0
    # screen radius from the median depth of what is drawn
    if f.cam.fov:
        med = float(np.median(f.depth[solid])) if solid.any() else 100.0
        rpx = radius * f.cam.focal / max(med, 1.0)
    else:
        rpx = radius * f.cam.scale
    rpx = max(2.0, min(rpx, 60.0 * f.ss))
    occ = np.zeros((H, W), dtype=np.float32)
    golden = math.pi * (3 - math.sqrt(5))
    for k in range(samples):
        ang = k * golden
        rr = rpx * math.sqrt((k + 0.5) / samples)
        dx, dy = int(round(math.cos(ang) * rr)), int(round(math.sin(ang) * rr))
        if dx == 0 and dy == 0:
            continue
        sp = np.zeros_like(pos)
        sv = np.zeros_like(solid)
        ys0, ys1 = max(0, dy), min(H, H + dy)
        xs0, xs1 = max(0, dx), min(W, W + dx)
        sp[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = pos[ys0:ys1, xs0:xs1]
        sv[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = solid[ys0:ys1, xs0:xs1]
        v = sp - pos
        dist = np.sqrt((v * v).sum(axis=-1)) + 1e-4
        cosang = (v * nrm).sum(axis=-1) / dist
        o = np.clip(cosang - 0.15, 0, 1) * np.clip(1.0 - dist / (radius * 2.2), 0, 1)
        occ += np.where(sv & solid, o, 0.0)
    occ /= samples
    ao = 1.0 - strength * np.clip(occ * 2.2, 0, 1)
    img = Image.fromarray((np.clip(ao, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(f.ss * 1.2))
    ao = np.asarray(img, dtype=np.float32) / 255.0
    return np.where(f.glow > 0.5, 1.0, ao)


def draw_sprite(f, depth, s, glow_extra):
    H, W = depth.shape
    x, y, z = f.cam.project(s.pos[None])
    x, y, z = float(x[0]), float(y[0]), float(z[0])
    if f.cam.fov:
        if z <= 1:
            return
        size_px = s.size * f.cam.focal / z
    else:
        size_px = s.size * f.cam.scale
    if size_px < 1 or (s.max_px and size_px > s.max_px * f.ss):
        return
    x0, y0 = int(round(x - size_px / 2)), int(round(y - size_px / 2))
    n = max(1, int(round(size_px)))
    x1, y1 = min(W, x0 + n), min(H, y0 + n)
    cx0, cy0 = max(0, x0), max(0, y0)
    if cx1_invalid(cx0, x1) or cx1_invalid(cy0, y1):
        return
    if s.soft:
        yy, xx = np.mgrid[cy0:y1, cx0:x1].astype(np.float32)
        d = np.hypot(xx + 0.5 - x, yy + 0.5 - y) / (size_px / 2)
        tex = np.zeros(d.shape + (4,), dtype=np.float32)
        tex[..., :3] = s.image[0, 0, :3]
        tex[..., 3] = np.clip(1 - d, 0, 1) ** 1.5
    else:
        ih, iw = s.image.shape[:2]
        ys = ((np.arange(cy0, y1) - y0) / n * ih).astype(int).clip(0, ih - 1)
        xs = ((np.arange(cx0, x1) - x0) / n * iw).astype(int).clip(0, iw - 1)
        tex = s.image[ys][:, xs]
    vis = (z < depth[cy0:y1, cx0:x1]).astype(np.float32)
    a = tex[..., 3] * s.opacity * vis
    region = f.color[cy0:y1, cx0:x1]
    if s.additive:
        region += tex[..., :3] * a[..., None]
    else:
        region[:] = region * (1 - a[..., None]) + tex[..., :3] * a[..., None]
    if s.glow:
        glow_extra[cy0:y1, cx0:x1] = np.maximum(glow_extra[cy0:y1, cx0:x1], a)


def cx1_invalid(a, b):
    return b <= a


def bloom(color, glow, strength, radius):
    """Glow: bright emissive pixels and everything above 1.0 bleed into their surroundings (three blur sizes)."""
    H, W = glow.shape
    bright = color * glow[..., None] + np.clip(color - 0.85, 0, None)
    out = np.zeros_like(color)
    small = max(1, int(radius / 4))
    for r, w in ((radius * 0.35, 0.5), (radius, 0.35), (radius * 2.5, 0.25)):
        k = max(1, int(r / small))
        img = Image.fromarray((np.clip(bright / 2.0, 0, 1) * 255).astype(np.uint8), "RGB")
        img = img.resize((max(1, W // small), max(1, H // small)), Image.BILINEAR)
        img = img.filter(ImageFilter.GaussianBlur(k))
        img = img.resize((W, H), Image.BILINEAR)
        out += np.asarray(img, dtype=np.float32) / 255.0 * 2.0 * w
    return color + out * strength


# ------------------------------------------------------------------ particle images (pixel art)
def soft_disc(n):
    """A round additive blob: bright middle, smooth falloff to the edge."""
    a = np.zeros((n, n, 4), dtype=np.float32)
    c = (n - 1) / 2
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - c, yy - c) / (n / 2)
    a[..., 3] = np.clip(1 - d, 0, 1) ** 1.5
    a[..., :3] = 1.0
    return a


def snowflake():
    a = np.zeros((2, 2, 4), dtype=np.float32)
    a[..., :3] = (0.93, 0.96, 1.0)
    a[..., 3] = 1.0
    return a


def steam_puff(seed=1, tint=(0.93, 0.95, 1.0)):
    """A puff of steam as pixel art: a round blob (two or three overlapping discs), solid in the middle with a
    stepped soft edge and a shaded underside, like the vanilla cloud particle."""
    rng = np.random.default_rng(seed)
    n = 12
    a = np.zeros((n, n, 4), dtype=np.float32)
    blobs = [(n / 2 + rng.uniform(-1, 1), n / 2 + rng.uniform(-1, 1), rng.uniform(3.6, 4.6))]
    for _ in range(2):
        blobs.append((n / 2 + rng.uniform(-2.2, 2.2), n / 2 + rng.uniform(-2.2, 1.5), rng.uniform(2.4, 3.4)))
    for y in range(n):
        for x in range(n):
            v = 0.0
            for cx, cy, r in blobs:
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / r
                if d < 1:
                    v = max(v, 1.0 if d < 0.6 else (0.7 if d < 0.85 else 0.4))
            a[y, x, 3] = v
    shade = np.linspace(1.0, 0.78, n)[:, None]
    a[..., 0] = tint[0] * shade
    a[..., 1] = tint[1] * shade
    a[..., 2] = tint[2] * shade
    return a


def flash(n=9, core=(1.0, 0.97, 0.8), edge=(1.0, 0.6, 0.15)):
    """Muzzle flash: a four-pointed star with a hot core, additive."""
    a = np.zeros((n, n, 4), dtype=np.float32)
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            dx, dy = abs(x - c), abs(y - c)
            star = (dx < 0.6 and dy <= c) or (dy < 0.6 and dx <= c) or (dx + dy <= c * 0.55)
            if star:
                t = max(dx, dy) / c
                col = np.array(core) * (1 - t) + np.array(edge) * t
                a[y, x, :3] = col
                a[y, x, 3] = 1.0 - 0.5 * t
    return a


def spark(col=(1.0, 0.75, 0.3)):
    a = np.zeros((1, 1, 4), dtype=np.float32)
    a[..., :3] = col
    a[..., 3] = 1
    return a


def snowfall(post, lo, hi, count, seed=3, size=0.6):
    """Snowflakes spread through a box (lo, hi) of the scene."""
    rng = np.random.default_rng(seed)
    img = snowflake()
    for _ in range(count):
        p = [rng.uniform(lo[i], hi[i]) for i in range(3)]
        post.sprites.append(Sprite(p, size * rng.uniform(0.7, 1.3), img, opacity=rng.uniform(0.55, 0.95), max_px=7))


# ------------------------------------------------------------------ vanilla mobs as box models
def _box_quads(frm, to, uvs, tex, matrix, texsize, mirror=False):
    """Quads of an entity box (world space, y up) with box-UV rectangles per face: uvs = {face: (u0, v0, u1, v1)} in
    texture pixels; texsize (w, h) converts to the model_render uv space 0..16."""
    quads = []
    tw, th = texsize
    for face, (u0, v0, u1, v1) in uvs.items():
        corners = np.array(mr.FACE_CORNERS[face](frm, to), dtype=np.float64)
        if mirror:
            u0, u1 = u1, u0
        uv = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], dtype=np.float64)
        uv[:, 0] *= 16.0 / tw
        uv[:, 1] *= 16.0 / th
        h = np.hstack([corners, np.ones((4, 1))]) @ matrix.T
        quads.append((h[:, :3], uv, tex, True, -1))
    return quads


def box_uv(u, v, w, h, d):
    """Vanilla box UV for an entity cube w x h x d at texture offset (u, v), per world face of a mob facing south."""
    return {"up": (u + d, v, u + d + w, v + d),
            "down": (u + d + w, v + d, u + d + 2 * w, v),
            "west": (u, v + d, u + d, v + d + h),           # the mob's right side
            "south": (u + d, v + d, u + d + w, v + d + h),  # its front
            "east": (u + d + w, v + d, u + 2 * d + w, v + d + h),
            "north": (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h)}


def _rot(axis, deg, pivot):
    m = np.eye(4)
    m[:3, :3] = mr.rotation_matrix(axis, deg)
    return mr.translate(*pivot) @ m @ mr.translate(*[-v for v in pivot])


HUMANOID = {
    # part: (box from, size, uv offset, pivot) in model pixels of a mob standing at the origin facing south (+z),
    # y up from its feet; the mob's right is -x
    "head": ((-4, 24, -4), (8, 8, 8), (0, 0), (0, 24, 0)),
    "body": ((-4, 12, -2), (8, 12, 4), (16, 16), (0, 24, 0)),
    "right_arm": ((-8, 12, -2), (4, 12, 4), (40, 16), (-5, 22, 0)),
    "left_arm": ((4, 12, -2), (4, 12, 4), (40, 16), (5, 22, 0)),
    "right_leg": ((-3.9, 0, -2), (4, 12, 4), (0, 16), (-1.9, 12, 0)),
    "left_leg": ((-0.1, 0, -2), (4, 12, 4), (0, 16), (1.9, 12, 0)),
}
SKELETAL = {
    "head": ((-4, 24, -4), (8, 8, 8), (0, 0), (0, 24, 0)),
    "body": ((-4, 12, -2), (8, 12, 4), (16, 16), (0, 24, 0)),
    "right_arm": ((-6, 12, -1), (2, 12, 2), (40, 16), (-5, 22, 0)),
    "left_arm": ((4, 12, -1), (2, 12, 2), (40, 16), (5, 22, 0)),
    "right_leg": ((-3, 0, -1), (2, 12, 2), (0, 16), (-2, 12, 0)),
    "left_leg": ((1, 0, -1), (2, 12, 2), (0, 16), (2, 12, 0)),
}


def mob(kind, pose=None, at=(0, 0, 0), yaw=0.0, scale_=1.0):
    """Quads of a vanilla Frost Night mob: 'zombie', 'husk', 'skeleton' or 'stray' (with its ragged overlay).
    pose: {part: (x, y, z) degrees} (x lifts arms forward when negative). yaw turns the whole mob (0 = faces south,
    +z; 180 = faces north)."""
    pose = pose or {}
    if kind in ("zombie", "husk"):
        parts, tex, size = HUMANOID, f"minecraft:entity/zombie/{kind}", (64, 64)
        layers = [(tex, 0.0)]
    else:
        parts, size = SKELETAL, (64, 32)
        tex = f"minecraft:entity/skeleton/{kind}"
        layers = [(tex, 0.0)] + ([("minecraft:entity/skeleton/stray_overlay", 0.25)] if kind == "stray" else [])
    world = mr.translate(*at) @ _rot("y", -yaw, (0, 0, 0)) @ mr.scale(scale_)
    quads = []
    for layer_tex, inflate in layers:
        for name, (frm, sz, (u, v), pivot) in parts.items():
            m = world
            rx, ry, rz = pose.get(name, (0, 0, 0))
            for axis, ang in (("z", rz), ("y", ry), ("x", rx)):
                if ang:
                    m = m @ _rot(axis, ang, pivot)
            f = [frm[i] - inflate for i in range(3)]
            t = [frm[i] + sz[i] + inflate for i in range(3)]
            quads += _box_quads(f, t, box_uv(u, v, *sz), layer_tex, m, size)
        # the hat layer of humanoids
        if kind in ("zombie", "husk") and inflate == 0.0:
            frm, sz, _, pivot = parts["head"]
            m = world
            rx, ry, rz = pose.get("head", (0, 0, 0))
            for axis, ang in (("z", rz), ("y", ry), ("x", rx)):
                if ang:
                    m = m @ _rot(axis, ang, pivot)
            f = [frm[i] - 0.5 for i in range(3)]
            t = [frm[i] + sz[i] + 0.5 for i in range(3)]
            quads += _box_quads(f, t, box_uv(32, 0, *sz), layer_tex, m, size)
    return quads


ZOMBIE_WALK = {"right_arm": (-85, 0, 4), "left_arm": (-95, 0, -4), "right_leg": (25, 0, 0), "left_leg": (-25, 0, 0),
               "head": (5, 0, 0)}
ARCHER = {"right_arm": (-90, -10, 0), "left_arm": (-90, 35, 0), "head": (0, 10, 0), "right_leg": (-10, 0, 0),
          "left_leg": (12, 0, 0)}
