#!/usr/bin/env python3
"""Pixel art for the Frost Escalation blizzard: particle sprites, the frost overlay and the blizzard snow sheet.

Usage: python tools/blizzard_art.py [resources_dir]
Default resources_dir: mods/frost-escalation/src/main/resources
Everything is deterministic (fixed seeds), so re-running reproduces the same PNGs.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

# ---------------------------------------------------------------- palette
# Snow: white core, cold blue shadows, soft translucent edges.
SNOW = {
    "W": (255, 255, 255, 255),
    "w": (236, 244, 252, 255),
    "s": (210, 226, 243, 235),
    "b": (172, 196, 228, 215),
    "f": (224, 236, 250, 150),
    "g": (212, 228, 246, 80),
}
# Ice crystals: pale cyan to deep glacier blue, pure white glint.
ICE = {
    "*": (255, 255, 255, 255),
    "C": (226, 248, 255, 255),
    "c": (168, 222, 246, 250),
    "i": (112, 182, 232, 240),
    "I": (70, 128, 200, 230),
    "h": (206, 240, 255, 120),
    "f": (224, 236, 250, 150),
}

# ---------------------------------------------------------------- hand-drawn 8x8 sprites
SPRITES = {
    # Distant / small flakes, picked at random per particle.
    "snow_0": """
........
........
...gg...
..gWwg..
..gwsg..
...gg...
........
........""",
    "snow_1": """
........
...f....
..fWf...
.fWwWf..
..fWf...
...f....
........
........""",
    "snow_2": """
........
........
..f.f...
...W....
..fwf...
...s....
........
........""",
    "snow_3": """
........
..g.g...
...w....
.gwWwg..
...w....
..g.g...
........
........""",
    # A big flake tumbling in the wind: face-on, tilted, edge-on, tilted.
    "flake_0": """
...f....
.f.w.f..
..sWs...
fwWWWwf.
..sWs...
.f.w.f..
...f....
........""",
    "flake_1": """
........
........
.f.w.f..
..sWs...
fwWWWwf.
..sWs...
.f.w.f..
........""",
    "flake_2": """
........
........
........
.gswWsg.
fwWWWWwf
........
........
........""",
    "flake_3": """
..f.f...
...w....
f.sWs.f.
.wWWWw..
f.sWs.f.
...w....
..f.f...
........""",
    # Fast close flakes, drawn as streaks; the particle rolls them along its screen-space velocity.
    "streak_0": """
........
........
........
.gffswW.
...ggfs.
........
........
........""",
    "streak_1": """
........
........
........
gffsswWW
.ggffssw
........
........
........""",
}

ICE_SPRITES = {
    # Ice grit: a tiny shard that catches the light now and then.
    "crystal_0": """
........
....c...
...cCi..
..cCiI..
..ciI...
...I....
........
........""",
    "crystal_1": """
....h...
...h*h..
...cCi..
..cCiI..
..ciI...
...I....
........
........""",
    "crystal_2": """
....*...
....*...
..**C**.
...cCi..
..cCiI..
..ciI...
...I....
........""",
    "crystal_3": """
....h...
...hCh..
...cCi..
..cCiI..
..ciI...
...I....
........
........""",
}


def from_ascii(art, palette):
    rows = [r for r in art.strip("\n").split("\n")]
    h, w = len(rows), max(len(r) for r in rows)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                img.putpixel((x, y), palette[ch])
    return img


# ---------------------------------------------------------------- procedural helpers
def value_noise(shape, cell, rng, octaves=3):
    """Tileable fractal value noise in 0..1."""
    h, w = shape
    out = np.zeros(shape)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        c = max(1, cell >> o)
        gh, gw = max(1, h // c), max(1, w // c)
        grid = rng.random((gh + 1, gw + 1))
        grid[-1, :] = grid[0, :]
        grid[:, -1] = grid[:, 0]
        ys = np.linspace(0, gh, h, endpoint=False)
        xs = np.linspace(0, gw, w, endpoint=False)
        y0 = ys.astype(int); x0 = xs.astype(int)
        fy = ys - y0; fx = xs - x0
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = grid[y0][:, x0]; b = grid[y0][:, x0 + 1]
        c_ = grid[y0 + 1][:, x0]; d = grid[y0 + 1][:, x0 + 1]
        top = a + (b - a) * fx[None, :]
        bot = c_ + (d - c_) * fx[None, :]
        out += amp * (top + (bot - top) * fy[:, None])
        total += amp
        amp *= 0.5
    return out / total


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def dither_levels(v, levels, ox=0, oy=0):
    """Ordered-dither a 0..1 field to `levels` steps: the pixel-art way to show soft gradients."""
    h, w = v.shape
    ox, oy = ox % 4, oy % 4
    th = np.tile(BAYER4, (h // 4 + 2, w // 4 + 2))[oy:oy + h, ox:ox + w]
    q = np.floor(v * (levels - 1) + th)
    return np.clip(q, 0, levels - 1) / (levels - 1)


def to_image(rgb, alpha):
    a = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    c = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([c, a]), "RGBA")


def snow_tint(a):
    """Colour by density: thin parts are colder blue, dense parts near white."""
    lo = np.array([186, 206, 232.0]); hi = np.array([246, 250, 255.0])
    return lo + (hi - lo) * np.clip(a, 0, 1)[..., None]


# ---------------------------------------------------------------- drift (ground gusts), 16x16 x 6
def drift_frames():
    rng = np.random.default_rng(7)
    streaks = value_noise((16, 64), 8, rng, 2)
    yy, xx = np.mgrid[0:16, 0:16].astype(float)
    frames = []
    params = [(3.0, 1.2, 0.55), (5.0, 1.8, 0.8), (7.0, 2.3, 0.95), (7.5, 2.7, 0.8), (7.8, 3.0, 0.55), (8.0, 3.2, 0.3)]
    for i, (sx, sy, a) in enumerate(params):
        cx, cy = 7.5 + i * 0.3, 9.0 - i * 0.25
        body = np.exp(-((xx - cx) / sx) ** 2 - ((yy - cy) / sy) ** 2)
        s = streaks[:, (np.arange(16) + i * 5) % 64]
        field = body * (0.55 + 0.75 * s) * a
        alpha = dither_levels(np.clip(field * 1.15, 0, 1), 6, i, i * 2) * 0.92
        frames.append(to_image(snow_tint(alpha * 0.6 + 0.5), alpha))
    return frames


# ---------------------------------------------------------------- breath vapour, 8x8 x 5
def breath_frames():
    rng = np.random.default_rng(11)
    yy, xx = np.mgrid[0:8, 0:8].astype(float)
    frames = []
    for i, (r, a) in enumerate([(1.5, 0.95), (2.1, 0.8), (2.7, 0.62), (3.2, 0.45), (3.6, 0.28)]):
        d = np.hypot(xx - 3.5, yy - 3.5)
        field = np.clip(1.25 - d / r, 0, 1) * a
        field *= 0.85 + 0.3 * rng.random((8, 8))
        alpha = dither_levels(np.clip(field, 0, 1), 5, i, 0)
        rgb = np.zeros((8, 8, 3)) + np.array([244, 248, 252.0])
        frames.append(to_image(rgb, alpha))
    return frames


# ---------------------------------------------------------------- blizzard snow sheet, 64x256 (like vanilla environment/snow.png)
def snow_sheet():
    """Tileable flakes for the wind-driven snow walls. U scrolls with the wind, V with the fall.
    Crisp and opaque like vanilla snow.png, about 2.5 times as many flakes: translucent dots read as static noise."""
    rng = np.random.default_rng(23)
    w, h = 64, 256
    rgba = np.zeros((h, w, 4))

    def put(x, y, col, a):
        x %= w; y %= h
        if a > rgba[y, x, 3]:
            rgba[y, x, :3] = col; rgba[y, x, 3] = a

    white = np.array([255, 255, 255.0]); light = np.array([228, 238, 250.0])
    for _ in range(120):  # single dots
        put(rng.integers(0, w), rng.integers(0, h), white if rng.random() < 0.6 else light, 1.0)
    for _ in range(34):  # 2x2 flakes
        x, y = rng.integers(0, w), rng.integers(0, h)
        put(x, y, white, 1.0); put(x + 1, y, light, 1.0); put(x, y + 1, light, 1.0)
    for _ in range(16):  # tiny snowflakes, + and x
        x, y = rng.integers(0, w), rng.integers(0, h)
        put(x, y, white, 1.0)
        arms = ((1, 0), (-1, 0), (0, 1), (0, -1)) if rng.random() < 0.6 else ((1, 1), (-1, -1), (1, -1), (-1, 1))
        for dx, dy in arms:
            put(x + dx, y + dy, light, 1.0)
    return to_image(rgba[..., :3], rgba[..., 3])


# ---------------------------------------------------------------- frost overlay, 256x256
def frost_overlay():
    """Rime creeping in from the screen edges: dendritic ferns over a dithered frost haze, clear centre."""
    n = 256
    rng = np.random.default_rng(1337)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    u = (xx + 0.5) / n * 2 - 1
    v = (yy + 0.5) / n * 2 - 1
    r = (np.abs(u) ** 5 + np.abs(v) ** 5) ** 0.2  # superellipse: 1 at edge midpoints, ~1.15 at corners
    noise = value_noise((n, n), 32, rng, 4)
    r2 = r + 0.16 * (noise - 0.5)

    def smooth(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1)
        return t * t * (3 - 2 * t)

    haze = smooth(0.68, 1.04, r2)
    alpha = dither_levels(haze * 0.84, 7)
    tint = np.clip(haze, 0, 1)[..., None]
    rgb = np.array([198, 222, 244.0]) * (1 - tint) + np.array([232, 243, 252.0]) * tint

    fern_a = np.zeros((n, n))
    fern_c = np.zeros((n, n))  # 1 = bright stem, lower = side growth

    def plot(x, y, a, c):
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < n and 0 <= yi < n and a > fern_a[yi, xi]:
            fern_a[yi, xi] = a; fern_c[yi, xi] = c

    def grow(x, y, ang, length, depth, a):
        """A frost fern: a slightly curving stem with alternating side branches at about 60 degrees."""
        bend = rng.uniform(-0.012, 0.012)
        side = 1 if rng.random() < 0.5 else -1
        step = 0
        dist = 0.0
        while dist < length:
            fade = 1 - 0.55 * dist / length
            plot(x, y, a * fade, 1.0 - 0.25 * depth)
            if depth == 0 and dist < length * 0.5:  # thicken the base of main stems
                plot(x + math.sin(ang) * 0.7, y - math.cos(ang) * 0.7, a * fade * 0.8, 0.8)
            x += math.cos(ang); y += math.sin(ang)
            ang += bend
            dist += 1
            step += 1
            spacing = 3 if depth == 0 else 2
            if depth < 2 and step % spacing == 0 and dist > 2:
                rem = length - dist
                sub = min(rem, length * 0.5) * (0.5 if depth == 0 else 0.42) * rng.uniform(0.7, 1.1)
                if sub >= 2:
                    grow(x, y, ang + side * math.radians(rng.uniform(52, 68)), sub, depth + 1, a * 0.92)
                side = -side

    # Seeds along every edge, denser and longer near the corners.
    seeds = []
    for _ in range(84):
        t = rng.random()
        t = 0.5 + (t - 0.5) * abs(t - 0.5) * 2 * 1.0 if rng.random() < 0.5 else t
        edge = rng.integers(0, 4)
        p = t * n
        if edge == 0: seeds.append((p, -2))
        elif edge == 1: seeds.append((p, n + 1))
        elif edge == 2: seeds.append((-2, p))
        else: seeds.append((n + 1, p))
    for sx, sy in seeds:
        cxn, cyn = (sx / n) * 2 - 1, (sy / n) * 2 - 1
        corner = min(1.0, (abs(cxn) * abs(cyn)) ** 0.5 * 1.25)
        base = math.atan2(n / 2 - sy, n / 2 - sx)
        ang = base + math.radians(rng.uniform(-28, 28))
        length = rng.uniform(16, 34) + 40 * corner
        grow(sx, sy, ang, length, 0, rng.uniform(0.85, 1.0))

    # Tiny six-point crystals scattered along the inner rim of the frost.
    rim = (r2 > 0.74) & (r2 < 0.9)
    ys, xs = np.nonzero(rim)
    for k in rng.choice(len(xs), 70, replace=False):
        x, y = xs[k], ys[k]
        plot(x, y, 0.95, 1.0)
        if rng.random() < 0.6:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                plot(x + dx, y + dy, 0.55, 0.8)

    fern_alpha = np.round(fern_a * 6) / 6
    stem = np.array([244, 250, 255.0]); branch = np.array([214, 236, 252.0])
    fern_rgb = branch[None, None, :] + (stem - branch)[None, None, :] * fern_c[..., None]
    use = fern_alpha > alpha
    rgb = np.where(use[..., None], fern_rgb, rgb)
    alpha = np.maximum(alpha, fern_alpha)
    alpha[r < 0.5] = 0  # keep the centre of the screen clean
    return to_image(rgb, alpha)


# ---------------------------------------------------------------- output
def all_textures():
    """name -> (relative path under assets/frostescalation/textures, image)."""
    out = {}
    for name, art in SPRITES.items():
        out[name] = ("particle/" + name + ".png", from_ascii(art, SNOW))
    for name, art in ICE_SPRITES.items():
        out[name] = ("particle/" + name + ".png", from_ascii(art, ICE))
    for i, im in enumerate(drift_frames()):
        out["drift_%d" % i] = ("particle/drift_%d.png" % i, im)
    for i, im in enumerate(breath_frames()):
        out["breath_%d" % i] = ("particle/breath_%d.png" % i, im)
    out["blizzard_snow"] = ("environment/blizzard_snow.png", snow_sheet())
    out["frost_overlay"] = ("misc/frost_overlay.png", frost_overlay())
    return out


# particle type -> sprites, in animation order (see client/particle/BlizzardParticle.java)
PARTICLES = {
    "blizzard_snow": ["snow_%d" % i for i in range(4)],
    "blizzard_flake": ["flake_%d" % i for i in range(4)],
    "blizzard_streak": ["streak_0", "streak_1"],
    "ice_crystal": ["crystal_%d" % i for i in range(4)],
    "snow_drift": ["drift_%d" % i for i in range(6)],
    "frost_breath": ["breath_%d" % i for i in range(5)],
}


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join("mods", "frost-escalation", "src", "main", "resources")
    assets = os.path.join(root, "assets")
    textures = all_textures()
    for name, (rel, im) in textures.items():
        path = os.path.join(assets, "frostescalation", "textures", rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path)
    # Mods that draw the vanilla powder snow overlay (Cold Sweat's cold vignette) get the same frost.
    vanilla = os.path.join(assets, "minecraft", "textures", "misc", "powder_snow_outline.png")
    os.makedirs(os.path.dirname(vanilla), exist_ok=True)
    textures["frost_overlay"][1].save(vanilla)
    particles = os.path.join(assets, "frostescalation", "particles")
    os.makedirs(particles, exist_ok=True)
    for name, sprites in PARTICLES.items():
        with open(os.path.join(particles, name + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"textures": ["frostescalation:" + s for s in sprites]}, f, indent=2)
            f.write("\n")
    print("wrote", len(textures), "textures and", len(PARTICLES), "particle definitions under", assets)


if __name__ == "__main__":
    main()
