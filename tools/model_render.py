#!/usr/bin/env python3
"""Software renderer for Minecraft JSON block models: pictures of our models without starting the game.

Used by furnace_model.py for the concept board and to check a model before it goes into the game. It reads the same
JSON (elements, faces, uv, face rotation, element rotation with rescale) and the same textures the game uses, so a
picture shows what the block entity renderer will draw. It is not the game: no smooth light, no ambient occlusion
(after-effects may fake some), shadows only from one far light. Say so when a picture of it is shown to anybody.

    scene = Scene(resolver)
    scene.add(model, matrix)                     # a model dict, a 4x4 matrix in pixels (1 block = 16)
    scene.add_light((x, y, z), (r, g, b), radius)
    image = scene.render(1200, 900, yaw=35, pitch=30, scale=6, center=(24, 30, 24))

Camera: orthographic by default, perspective with fov= and distance=; `yaw` is where the camera stands (0 = north of
the scene and seeing north faces, 90 = east, -45 = north-west), `pitch` how high it looks down from. Faces are shaded
like Minecraft: up 1.0, north/south 0.8, east/west 0.6, down 0.5, blended by the normal for rotated faces. Alpha below
0.5 is cut out. Light: `ambient`, point lights (add_light) and one far light with a shadow map (set_sun). A `post`
function gets the picture's buffers (Frame) before it is shrunk, for fog, beams, glow and the like.
"""
import io
import json
import math
import os
import zipfile

import numpy as np
from PIL import Image

VANILLA_JAR = os.path.expanduser("~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar")


class Resolver:
    """Finds textures: images given in memory first, then the mod's assets, then the vanilla client jar."""

    def __init__(self, assets_dir=None, images=None, vanilla_jar=VANILLA_JAR):
        self.assets_dir = assets_dir
        self.images = dict(images or {})
        self.cache = {}
        self.jar = zipfile.ZipFile(vanilla_jar) if vanilla_jar and os.path.exists(vanilla_jar) else None

    def __call__(self, name):
        if name in self.cache:
            return self.cache[name]
        img = self.images.get(name)
        ns, _, path = name.partition(":") if ":" in name else ("minecraft", "", name)
        if img is None and self.assets_dir:
            f = os.path.join(self.assets_dir, ns, "textures", path + ".png")
            if os.path.exists(f):
                img = Image.open(f)
        if img is None and self.jar is not None and ns == "minecraft":
            try:
                img = Image.open(io.BytesIO(self.jar.read(f"assets/minecraft/textures/{path}.png")))
            except KeyError:
                img = None
        if img is None:
            raise KeyError(f"texture not found: {name}")
        img = img.convert("RGBA")
        w, h = img.size
        if h > w:  # animated strip: first frame
            img = img.crop((0, 0, w, w))
        arr = np.asarray(img, dtype=np.float32) / 255.0
        self.cache[name] = arr
        return arr


# Corners of each face as (top-left, top-right, bottom-right, bottom-left) seen from outside, f = from, t = to.
FACE_CORNERS = {
    "north": lambda f, t: [(t[0], t[1], f[2]), (f[0], t[1], f[2]), (f[0], f[1], f[2]), (t[0], f[1], f[2])],
    "south": lambda f, t: [(f[0], t[1], t[2]), (t[0], t[1], t[2]), (t[0], f[1], t[2]), (f[0], f[1], t[2])],
    "west": lambda f, t: [(f[0], t[1], f[2]), (f[0], t[1], t[2]), (f[0], f[1], t[2]), (f[0], f[1], f[2])],
    "east": lambda f, t: [(t[0], t[1], t[2]), (t[0], t[1], f[2]), (t[0], f[1], f[2]), (t[0], f[1], t[2])],
    "up": lambda f, t: [(f[0], t[1], f[2]), (t[0], t[1], f[2]), (t[0], t[1], t[2]), (f[0], t[1], t[2])],
    "down": lambda f, t: [(f[0], f[1], t[2]), (t[0], f[1], t[2]), (t[0], f[1], f[2]), (f[0], f[1], f[2])],
}


def default_uv(face, f, t):
    """Vanilla's uv for a face without one: the element's own coordinates."""
    if face == "north":
        return [16 - t[0], 16 - t[1], 16 - f[0], 16 - f[1]]
    if face == "south":
        return [f[0], 16 - t[1], t[0], 16 - f[1]]
    if face == "west":
        return [f[2], 16 - t[1], t[2], 16 - f[1]]
    if face == "east":
        return [16 - t[2], 16 - t[1], 16 - f[2], 16 - f[1]]
    if face == "up":
        return [f[0], f[2], t[0], t[2]]
    return [f[0], 16 - t[2], t[0], 16 - f[2]]


def rotation_matrix(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def translate(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def scale(sx, sy=None, sz=None):
    m = np.eye(4)
    m[0, 0], m[1, 1], m[2, 2] = sx, sx if sy is None else sy, sx if sz is None else sz
    return m


def rotate_y(degrees, cx=0.0, cz=0.0):
    """Turn around a vertical line through (cx, cz), like a blockstate y rotation (90 = east-facing for a north model)."""
    m = np.eye(4)
    m[:3, :3] = rotation_matrix("y", -degrees)
    return translate(cx, 0, cz) @ m @ translate(-cx, 0, -cz)


def resolve_texture(textures, ref):
    seen = 0
    while ref.startswith("#") and seen < 10:
        ref = textures.get(ref[1:], ref)
        seen += 1
    return ref


def model_quads(model, matrix):
    """Quads of a model in scene space: list of (corners 4x3, uvs 4x2, texture name, shade, tint)."""
    quads = []
    textures = model.get("textures", {})
    for el in model.get("elements", []):
        f, t = el["from"], el["to"]
        rot = el.get("rotation")
        for face, spec in el.get("faces", {}).items():
            corners = np.array(FACE_CORNERS[face](f, t), dtype=np.float64)
            if rot and rot.get("angle", 0):
                origin = np.array(rot["origin"], dtype=np.float64)
                r = rotation_matrix(rot["axis"], rot["angle"])
                p = corners - origin
                if rot.get("rescale"):
                    k = 1.0 / math.cos(math.radians(abs(rot["angle"])))
                    sc = np.array([k, k, k])
                    sc["xyz".index(rot["axis"])] = 1.0
                    p = p * sc
                corners = p @ r.T + origin
            uv = spec.get("uv") or default_uv(face, f, t)
            base = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
            k = (spec.get("rotation", 0) // 90) % 4
            uvs = np.array([base[(i - k) % 4] for i in range(4)], dtype=np.float64)
            h = np.hstack([corners, np.ones((4, 1))]) @ matrix.T
            tex = resolve_texture(textures, spec["texture"])
            quads.append((h[:, :3], uvs, tex, el.get("shade", True), spec.get("tintindex", -1)))
    return quads


def cube(textures, frm=(0, 0, 0), to=(16, 16, 16)):
    """A model for a plain block, textures per face (keys north/south/east/west/up/down or 'all'/'side'/'end')."""
    def tex(face):
        for key in (face, "side" if face not in ("up", "down") else "end", "all"):
            if key in textures:
                return textures[key]
        raise KeyError(face)
    faces = {face: {"texture": tex(face)} for face in FACE_CORNERS}
    return {"elements": [{"from": list(frm), "to": list(to), "faces": faces}]}


class Camera:
    """Where a picture is taken from. Orthographic by default (`scale` = picture pixels per model pixel); with `fov`
    (vertical, degrees) a perspective camera that stands `distance` model pixels from `center`."""

    def __init__(self, width, height, yaw, pitch, center, scale=6.0, fov=None, distance=None):
        yr, pr = math.radians(yaw), math.radians(pitch)
        self.to_camera = np.array([math.sin(yr) * math.cos(pr), math.sin(pr), -math.cos(yr) * math.cos(pr)])
        self.forward = -self.to_camera
        right = np.cross(self.forward, [0.0, 1.0, 0.0])
        self.right = right / np.linalg.norm(right)
        self.up = np.cross(self.right, self.forward)
        self.view = np.array([self.right, self.up, self.forward])
        self.center = np.array(center, dtype=np.float64)
        self.width, self.height, self.scale, self.fov = width, height, scale, fov
        if fov:
            self.origin = self.center + self.to_camera * float(distance)
            self.focal = (height / 2.0) / math.tan(math.radians(fov) / 2.0)
        else:
            self.origin = self.center

    def project(self, points):
        """Picture x, y and view depth of points (... x 3)."""
        v = (np.asarray(points, dtype=np.float64) - self.origin) @ self.view.T
        if self.fov:
            z = np.maximum(v[..., 2], 1e-6)
            return self.width / 2 + v[..., 0] / z * self.focal, self.height / 2 - v[..., 1] / z * self.focal, v[..., 2]
        return v[..., 0] * self.scale + self.width / 2, -v[..., 1] * self.scale + self.height / 2, v[..., 2]

    def rays(self, gx, gy):
        """Ray origins and unit directions through picture points gx, gy (arrays of the same shape)."""
        if self.fov:
            d = (self.forward * self.focal + self.right * (gx - self.width / 2)[..., None]
                 - self.up * (gy - self.height / 2)[..., None])
            d /= np.linalg.norm(d, axis=-1, keepdims=True)
            return np.broadcast_to(self.origin, d.shape), d
        o = (self.center + self.right * ((gx - self.width / 2) / self.scale)[..., None]
             - self.up * ((gy - self.height / 2) / self.scale)[..., None])
        return o, np.broadcast_to(self.forward, o.shape)

    def facing(self, normal, point):
        if self.fov:
            return float(np.dot(normal, self.origin - point)) > 1e-6
        return float(np.dot(normal, self.to_camera)) > 1e-6

    def depth(self, points):
        return (points - self.origin) @ self.forward


class Frame:
    """Everything a picture knows before it is shrunk to its final size, for after-effects (fog, beams, occlusion).
    Arrays are at the supersampled size: color, albedo, normal, pos (model pixels) are h x w x 3; alpha, depth (view
    depth, inf where nothing was drawn) and glow are h x w."""

    def __init__(self, cam, ss, **buffers):
        self.cam, self.ss = cam, ss
        self.__dict__.update(buffers)


class Scene:
    def __init__(self, resolver):
        self.resolver = resolver
        self.items = []   # (quads, emissive, tint color)
        self.lights = []  # (position, color, radius)
        self.sun = None   # (direction to the light, color, shadow map size or 0)

    def add(self, model, matrix=None, emissive=False, tint=(1.0, 1.0, 1.0)):
        self.items.append((model_quads(model, np.eye(4) if matrix is None else matrix), emissive, np.array(tint)))

    def add_quads(self, quads, emissive=False, tint=(1.0, 1.0, 1.0)):
        """Ready quads (corners 4x3, uvs 4x2, texture name, shade, tint index), e.g. an entity model."""
        self.items.append((list(quads), emissive, np.array(tint)))

    def add_light(self, pos, color, radius):
        self.lights.append((np.array(pos, dtype=np.float64), np.array(color, dtype=np.float64), float(radius)))

    def set_sun(self, direction, color, shadow=2048):
        """A far light (moon or sun) from `direction` with shadows from a map of `shadow` texels (0 = no shadows)."""
        d = np.array(direction, dtype=np.float64)
        self.sun = (d / np.linalg.norm(d), np.array(color, dtype=np.float32), int(shadow))

    def _shadow_map(self, size):
        d = self.sun[0]
        yaw = math.degrees(math.atan2(d[0], -d[2]))
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, d[1]))))
        probe = Camera(1, 1, yaw, pitch, (0, 0, 0))
        pts = np.array([q[0] for quads, _, _ in self.items for q in quads]).reshape(-1, 3)
        if not len(pts):
            return None
        v = pts @ probe.view.T
        lo, hi = v.min(axis=0), v.max(axis=0)
        mid = probe.right * (lo[0] + hi[0]) / 2 + probe.up * (lo[1] + hi[1]) / 2
        ext = max(hi[0] - lo[0], hi[1] - lo[1]) + 4.0
        cam = Camera(size, size, yaw, pitch, mid, scale=size / ext)
        depth = np.full((size, size), np.inf, dtype=np.float32)
        self._raster(cam, size, size, depth=depth)
        return cam, depth

    def _shadow(self, smap, p, n):
        cam, depth = smap
        sx, sy, sz = (np.nan_to_num(v, nan=-1e6) for v in cam.project(p))
        h, w = depth.shape
        texel = 1.0 / cam.scale
        bias = 0.2 + texel * (1.5 + 3.0 * (1.0 - abs(float(np.dot(n, self.sun[0])))))
        vis = np.zeros(sx.shape, dtype=np.float32)
        taps = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))
        for ox, oy in taps:
            ix = np.clip((sx + ox).astype(np.int32), 0, w - 1)
            iy = np.clip((sy + oy).astype(np.int32), 0, h - 1)
            vis += (sz - bias <= depth[iy, ix]).astype(np.float32)
        return vis / len(taps)

    def _raster(self, cam, W, H, depth, color=None, alpha=None, glow=None, normal=None, pos=None, albedo=None,
                ambient=None, smap=None):
        """Draws every quad into the buffers given; with only `depth` it is a depth pass (both sides, for shadows)."""
        depth_only = color is None
        near = 0.5
        for quads, emissive, tint in self.items:
            for corners, uvs, tex_name, shade, tintindex in quads:
                e1, e3 = corners[1] - corners[0], corners[3] - corners[0]
                n = np.cross(e3, e1)
                ln = np.linalg.norm(n)
                if ln < 1e-9:
                    continue
                n = n / ln
                if not depth_only and not cam.facing(n, corners[0]):
                    continue
                sx, sy, sz = cam.project(corners)
                if cam.fov and (sz <= near).any():
                    if (sz <= near).all():
                        continue
                    x0, x1, y0, y1 = 0, W - 1, 0, H - 1
                else:
                    x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max())))
                    y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
                if x0 > x1 or y0 > y1:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                o, d = cam.rays(gx, gy)
                denom = d @ n
                with np.errstate(divide="ignore", invalid="ignore"):
                    th = ((corners[0] - o) @ n) / denom
                p = o + th[..., None] * d
                rel = p - corners[0]
                aa, bb, ab = float(e1 @ e1), float(e3 @ e3), float(e1 @ e3)
                det = aa * bb - ab * ab
                if abs(det) < 1e-12:
                    continue
                ra, rb = rel @ e1, rel @ e3
                s = (ra * bb - rb * ab) / det
                t = (rb * aa - ra * ab) / det
                inside = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1) & np.isfinite(th)
                if cam.fov:
                    inside &= th > near
                if not inside.any():
                    continue
                z = cam.depth(p).astype(np.float32)
                tex = self.resolver(tex_name)
                th_, tw = tex.shape[:2]
                u = uvs[0, 0] + s * (uvs[1, 0] - uvs[0, 0]) + t * (uvs[3, 0] - uvs[0, 0])
                vv = uvs[0, 1] + s * (uvs[1, 1] - uvs[0, 1]) + t * (uvs[3, 1] - uvs[0, 1])
                tx = np.clip((u / 16.0 * tw).astype(np.int32), 0, tw - 1)
                ty = np.clip((vv / 16.0 * th_).astype(np.int32), 0, th_ - 1)
                texel = tex[ty, tx]
                region = (slice(y0, y1 + 1), slice(x0, x1 + 1))
                mask = inside & (texel[..., 3] >= 0.5) & (z < depth[region])
                if not mask.any():
                    continue
                dcur = depth[region]
                dcur[mask] = z[mask]
                depth[region] = dcur
                if depth_only:
                    continue
                rgb = texel[..., :3] * tint
                base = rgb
                if not emissive:
                    if shade:
                        up = 1.0 if n[1] > 0 else 0.5
                        rgb = rgb * float(n[0] ** 2 * 0.6 + n[1] ** 2 * up + n[2] ** 2 * 0.8)
                    light = np.broadcast_to(ambient, rgb.shape).copy()
                    for lpos, lcol, lrad in self.lights:
                        dl = lpos - p
                        dist = np.sqrt((dl * dl).sum(axis=-1)) + 1e-6
                        lam = np.clip((dl @ n) / dist, 0, 1) * 0.7 + 0.3
                        fall = np.clip(1 - dist / lrad, 0, 1) ** 2
                        light = light + (lam * fall)[..., None] * lcol
                    if self.sun is not None:
                        lam = max(0.0, float(np.dot(n, self.sun[0])))
                        if lam > 0:
                            if smap is not None:
                                light = light + (lam * self._shadow(smap, p, n))[..., None] * self.sun[1]
                            else:
                                light = light + lam * self.sun[1]
                    rgb = rgb * light
                for buf, val in ((color, rgb), (albedo, base), (pos, p)):
                    if buf is not None:
                        cur = buf[region]
                        cur[mask] = val[mask]
                        buf[region] = cur
                if normal is not None:
                    cur = normal[region]
                    cur[mask] = n
                    normal[region] = cur
                a = alpha[region]
                a[mask] = 1.0
                alpha[region] = a
                g = glow[region]
                g[mask] = 1.0 if emissive else 0.0
                glow[region] = g

    def render(self, width, height, yaw=35.0, pitch=30.0, scale=6.0, center=(0, 0, 0), ambient=(1.0, 1.0, 1.0),
               background=(0, 0, 0, 0), supersample=2, fov=None, distance=None, post=None):
        """A picture of the scene. Orthographic unless `fov` is given (then `distance` too). `post(frame)` may change
        frame.color, frame.alpha and frame.glow at the supersampled size before the background goes under and the
        picture is shrunk (see Frame)."""
        ss = supersample
        W, H = width * ss, height * ss
        cam = Camera(W, H, yaw, pitch, center, scale=scale * ss, fov=fov, distance=distance)
        color = np.zeros((H, W, 3), dtype=np.float32)
        alpha = np.zeros((H, W), dtype=np.float32)
        depth = np.full((H, W), np.inf, dtype=np.float32)
        glow = np.zeros((H, W), dtype=np.float32)
        extra = {}
        if post is not None:
            extra = {"normal": np.zeros((H, W, 3), dtype=np.float32), "pos": np.zeros((H, W, 3), dtype=np.float32),
                     "albedo": np.zeros((H, W, 3), dtype=np.float32)}
        smap = self._shadow_map(self.sun[2]) if self.sun is not None and self.sun[2] else None
        self._raster(cam, W, H, depth, color=color, alpha=alpha, glow=glow, ambient=np.array(ambient, dtype=np.float32),
                     smap=smap, **extra)
        if post is not None:
            frame = Frame(cam, ss, color=color, alpha=alpha, depth=depth, glow=glow, **extra)
            post(frame)
            color, alpha, glow = frame.color, frame.alpha, frame.glow
        out = np.clip(color, 0, 1)
        bg = np.array(background[:3], dtype=np.float32) / 255.0
        bga = background[3] / 255.0 if len(background) > 3 else 1.0
        rgb = out * alpha[..., None] + bg * (1 - alpha[..., None])
        a = np.maximum(alpha, bga)
        img = Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA")
        gimg = Image.fromarray((np.clip(glow, 0, 1) * 255).astype(np.uint8), "L")
        if ss > 1:
            img = img.resize((width, height), Image.LANCZOS)
            gimg = gimg.resize((width, height), Image.BILINEAR)
        self.last_glow = gimg
        self.last_depth = depth
        self.last_camera = Camera(width, height, yaw, pitch, center, scale=scale, fov=fov, distance=distance)
        return img

    def project(self, point):
        """Screen position (x, y) of a scene point in the last rendered picture, and its depth."""
        x, y, z = self.last_camera.project(np.array([point], dtype=np.float64))
        return float(x[0]), float(y[0]), float(z[0])


def load_model(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
