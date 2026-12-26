#!/usr/bin/env python3
"""Software renderer for Minecraft JSON block models: pictures of our models without starting the game.

Used by furnace_model.py for the concept board and to check a model before it goes into the game. It reads the same
JSON (elements, faces, uv, face rotation, element rotation with rescale) and the same textures the game uses, so a
picture shows what the block entity renderer will draw. It is not the game: no ambient occlusion, no smooth light,
no shadows. Say so when a picture of it is shown to anybody.

    scene = Scene(resolver)
    scene.add(model, matrix)                     # a model dict, a 4x4 matrix in pixels (1 block = 16)
    scene.add_light((x, y, z), (r, g, b), radius)
    image = scene.render(1200, 900, yaw=35, pitch=30, scale=6, center=(24, 30, 24))

Camera: orthographic; `yaw` is where the camera stands (0 = north of the scene and seeing north faces, 90 = east,
-45 = north-west), `pitch` how high it looks down from. Faces are shaded like Minecraft:
up 1.0, north/south 0.8, east/west 0.6, down 0.5, blended by the normal for rotated faces. Alpha below 0.5 is cut out.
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


class Scene:
    def __init__(self, resolver):
        self.resolver = resolver
        self.items = []   # (quads, emissive, tint color, light multiplier)
        self.lights = []  # (position, color, radius)

    def add(self, model, matrix=None, emissive=False, tint=(1.0, 1.0, 1.0)):
        self.items.append((model_quads(model, np.eye(4) if matrix is None else matrix), emissive, np.array(tint)))

    def add_light(self, pos, color, radius):
        self.lights.append((np.array(pos, dtype=np.float64), np.array(color, dtype=np.float64), float(radius)))

    def render(self, width, height, yaw=35.0, pitch=30.0, scale=6.0, center=(0, 0, 0), ambient=(1.0, 1.0, 1.0),
               background=(0, 0, 0, 0), supersample=2):
        ss = supersample
        W, H = width * ss, height * ss
        color = np.zeros((H, W, 3), dtype=np.float32)
        alpha = np.zeros((H, W), dtype=np.float32)
        depth = np.full((H, W), np.inf, dtype=np.float32)
        glow = np.zeros((H, W), dtype=np.float32)
        # The camera sits at azimuth `yaw` (0 = north of the scene, 90 = east, -45 = north-west), `pitch` degrees up.
        yr, pr = math.radians(yaw), math.radians(pitch)
        to_camera = np.array([math.sin(yr) * math.cos(pr), math.sin(pr), -math.cos(yr) * math.cos(pr)])
        forward = -to_camera
        right = np.cross(forward, [0.0, 1.0, 0.0])
        right /= np.linalg.norm(right)
        up = np.cross(right, forward)
        view = np.array([right, up, forward])
        c = np.array(center, dtype=np.float64)
        px = scale * ss
        ambient = np.array(ambient, dtype=np.float32)
        for quads, emissive, tint in self.items:
            for corners, uvs, tex_name, shade, tintindex in quads:
                n = np.cross(corners[3] - corners[0], corners[1] - corners[0])
                ln = np.linalg.norm(n)
                if ln < 1e-9:
                    continue
                n = n / ln
                if np.dot(n, to_camera) <= 1e-6:
                    continue
                v = (corners - c) @ view.T
                sx = v[:, 0] * px + W / 2
                sy = -v[:, 1] * px + H / 2
                sz = v[:, 2]
                x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max())))
                y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
                if x0 > x1 or y0 > y1:
                    continue
                ax, ay = sx[1] - sx[0], sy[1] - sy[0]
                bx, by = sx[3] - sx[0], sy[3] - sy[0]
                det = ax * by - ay * bx
                if abs(det) < 1e-9:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                qx, qy = gx - sx[0], gy - sy[0]
                s = (qx * by - qy * bx) / det
                t = (ax * qy - ay * qx) / det
                inside = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
                if not inside.any():
                    continue
                z = sz[0] + s * (sz[1] - sz[0]) + t * (sz[3] - sz[0])
                tex = self.resolver(tex_name)
                th, tw = tex.shape[:2]
                u = uvs[0, 0] + s * (uvs[1, 0] - uvs[0, 0]) + t * (uvs[3, 0] - uvs[0, 0])
                vv = uvs[0, 1] + s * (uvs[1, 1] - uvs[0, 1]) + t * (uvs[3, 1] - uvs[0, 1])
                tx = np.clip((u / 16.0 * tw).astype(np.int32), 0, tw - 1)
                ty = np.clip((vv / 16.0 * th).astype(np.int32), 0, th - 1)
                texel = tex[ty, tx]
                region = (slice(y0, y1 + 1), slice(x0, x1 + 1))
                mask = inside & (texel[..., 3] >= 0.5) & (z < depth[region])
                if not mask.any():
                    continue
                rgb = texel[..., :3] * tint
                if not emissive:
                    if shade:
                        up = 1.0 if n[1] > 0 else 0.5
                        rgb = rgb * float(n[0] ** 2 * 0.6 + n[1] ** 2 * up + n[2] ** 2 * 0.8)
                    light = np.broadcast_to(ambient, rgb.shape).copy()
                    if self.lights:
                        wx = corners[0][0] + s * (corners[1][0] - corners[0][0]) + t * (corners[3][0] - corners[0][0])
                        wy = corners[0][1] + s * (corners[1][1] - corners[0][1]) + t * (corners[3][1] - corners[0][1])
                        wz = corners[0][2] + s * (corners[1][2] - corners[0][2]) + t * (corners[3][2] - corners[0][2])
                        for lpos, lcol, lrad in self.lights:
                            dx, dy, dz = lpos[0] - wx, lpos[1] - wy, lpos[2] - wz
                            d = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
                            lam = np.clip((dx * n[0] + dy * n[1] + dz * n[2]) / d, 0, 1) * 0.7 + 0.3
                            fall = np.clip(1 - d / lrad, 0, 1) ** 2
                            light = light + (lam * fall)[..., None] * lcol
                    rgb = rgb * light
                cur = color[region]
                cur[mask] = rgb[mask]
                color[region] = cur
                a = alpha[region]
                a[mask] = 1.0
                alpha[region] = a
                d = depth[region]
                d[mask] = z[mask]
                depth[region] = d
                g = glow[region]
                g[mask] = 1.0 if emissive else 0.0
                glow[region] = g
        out = np.clip(color, 0, 1)
        bg = np.array(background[:3], dtype=np.float32) / 255.0
        bga = background[3] / 255.0 if len(background) > 3 else 1.0
        rgb = out * alpha[..., None] + bg * (1 - alpha[..., None])
        a = np.maximum(alpha, bga)
        img = Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA")
        gimg = Image.fromarray((glow * 255).astype(np.uint8), "L")
        if ss > 1:
            img = img.resize((width, height), Image.LANCZOS)
            gimg = gimg.resize((width, height), Image.BILINEAR)
        self.last_glow = gimg
        self.last_depth = depth
        self.last_camera = (view, c, scale, width, height)
        return img

    def project(self, point):
        """Screen position (x, y) of a scene point in the last rendered picture, and its depth."""
        view, c, scale, width, height = self.last_camera
        v = view @ (np.array(point, dtype=np.float64) - c)
        return v[0] * scale + width / 2, -v[1] * scale + height / 2, v[2]


def load_model(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
