#!/usr/bin/env python3
"""Pixel art of the Underfrost (Нижняя Стужа).

Usage: python tools/underfrost_art.py [resources_dir] [--preview DIR --vanilla MINECRAFT_RESOURCES_JAR]
Default resources_dir: mods/frost-escalation/src/main/resources.

Most Underfrost blocks are vanilla textures under a tint plus one of our overlays (see the models in
tools/underfrost_datagen.py): permafrost = tuff + frost flecks, frost slate = deepslate + frost seams, relic ice = dark
blue ice + ancient bubbles, cryo frame = obsidian + glowing runes, frozen blaze = packed ice + a blaze under the ice.
That keeps them in the vanilla style and lets resource packs restyle them. This script draws only what is ours: the
overlays (hand-placed pixel maps, 4-6 tones, light from the top left like vanilla), frostlight, the animated portal,
the bucket and igniter layers, the frost skeleton's ice crust and the glowing eyes of both mobs.

--preview composes the overlays on the real vanilla textures (read from the Minecraft resources jar, tinted as the
game does) into enlarged images for the design board. Nothing from that jar is written into the mod.
"""
import io
import json
import math
import os
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = 16


def hexc(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def from_map(rows, palette, size=(16, 16)):
    """Pixel map: one character per pixel, '.' transparent; palette char -> '#rrggbb' or ('#rrggbb', alpha)."""
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        assert len(row) == w, f"row {y} has {len(row)} chars: {row!r}"
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            c = palette[ch]
            a = 255
            if isinstance(c, tuple):
                c, a = c
            img.putpixel((x, y), hexc(c) + (a,))
    return img


# ------------------------------------------------------------------ block overlays
ICE = {"w": "#eef9ff", "i": "#c4e6f8", "c": "#8fc7ea", "b": "#5e93c6", "n": ("#2c4466", 200)}

PERMAFROST_OVERLAY = from_map([
    "................",
    "..wi............",
    "..icb......w....",
    "...b......icb...",
    "...........b....",
    "................",
    "......wi........",
    ".....wicc.......",
    "......cbb...wi..",
    ".............cb.",
    "................",
    ".wi.............",
    ".icb......wic...",
    "..b........cbb..",
    "................",
    "........i.......",
], ICE)

FROST_SLATE_OVERLAY = from_map([
    "................",
    "................",
    "................",
    "......w.........",
    "..ici.icc...wi..",
    "...........ibb..",
    "................",
    "................",
    "................",
    "................",
    "........w.......",
    ".wiic..icci.....",
    "..........bb..ic",
    "................",
    "................",
    "................",
], ICE)

FROST_SLATE_TOP_OVERLAY = from_map([
    "................",
    "................",
    "....wi..........",
    "....cb.......i..",
    "................",
    "................",
    "..........wi....",
    "..........icb...",
    "................",
    ".i..............",
    "................",
    "......wic.......",
    ".......bb.......",
    "................",
    "...........i....",
    "................",
], ICE)

QUARTZ = {"o": "#46546b", "w": "#f8f6fb", "l": "#dcd4ea", "s": "#a99dc4", "g": "#9fe6ff"}
CRYO_QUARTZ_OVERLAY = from_map([
    "................",
    "..o.............",
    ".owo.......oo...",
    ".owlo.....owwo..",
    "..olso....owlso.",
    "...oso.....olso.",
    "....o.......oo..",
    "................",
    "......oo........",
    ".....owwo.......",
    ".....owgso......",
    "......olso..oo..",
    ".......oo..owwo.",
    "...........olso.",
    "............oo..",
    "................",
], QUARTZ)

RELIC = {"d": "#16204a", "e": "#22306a", "w": "#e9f5ff", "b": "#9cc3ee", "o": "#86afe0"}
# Ancient layers pressed into the ice and bubbles frozen in them; no frame, so it tiles like a natural block.
RELIC_SIDE_OVERLAY = from_map([
    "dd..eedd....deee",
    "..dd....ddd.....",
    "................",
    "...w............",
    "...b........o...",
    "................",
    ".eedd.....eed...",
    "....eddd.....ee.",
    "..........w.....",
    "..o.......b.....",
    "................",
    "......o.........",
    "eed.........edde",
    "...ddee...dde...",
    "................",
    ".........o......",
], RELIC)

RELIC_TOP_OVERLAY = from_map([
    "................",
    "....eedd........",
    "..ed....de......",
    ".e........d.....",
    ".d...w.....e....",
    "e....b......d...",
    "d...........e...",
    "e.......o...d...",
    ".d..........e...",
    ".e.........d..w.",
    "..de......e...b.",
    "....ddeeed......",
    "................",
    "..........o.....",
    "................",
    "................",
], RELIC)

# The blaze seen through ice: drawn half transparent (translucent model), embers a bit stronger, cracks over it.
BLAZE = {"Y": ("#fff07a", 215), "y": ("#ffd24a", 210), "O": ("#f5a12e", 210), "R": ("#d4621f", 210), "e": ("#6a3410", 225),
         "r": ("#f08a2a", 230), "w": ("#f2fbff", 235)}
FROZEN_BLAZE_OVERLAY = from_map([
    "................",
    "................",
    "..r.............",
    "..R.OYYYYYYO....",
    "....YYYYYYYYw...",
    "....YeeYYeeY..r.",
    "....yYYwYYYy..R.",
    "....OyYYwYyO....",
    "....ROOOOwOR....",
    "....RyYYYYwR....",
    ".....ROOOOOw....",
    "...r............",
    "...R.........r..",
    "..............R.",
    "................",
    "................",
], BLAZE)


def cryo_frame_overlay():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    main, bright, dim = hexc("#5fd8ff"), hexc("#c4f6ff"), hexc("#2f8fc8")
    frost, frost2 = hexc("#cfe9f7"), hexc("#86b4d3")

    def put(x, y, c):
        img.putpixel((x, y), c + (255,))

    for i in range(3, 13):
        if i in (7, 8):
            continue
        for (x, y) in ((i, 3), (i, 12), (3, i), (12, i)):
            put(x, y, main if i not in (4, 11) else dim)
    for k in range(4):
        for (x, y) in ((7 - k, 4 + k), (8 + k, 4 + k), (7 - k, 11 - k), (8 + k, 11 - k)):
            if 3 < x < 12 and 3 < y < 12:
                put(x, y, dim if k in (1, 2) else main)
    for (x, y) in ((3, 3), (12, 3), (3, 12), (12, 12), (7, 4), (8, 4), (7, 11), (8, 11), (4, 7), (4, 8), (11, 7), (11, 8)):
        put(x, y, bright)
    for (x, y) in ((0, 0), (1, 0), (0, 1), (15, 0), (14, 0), (15, 1), (0, 15), (0, 14), (1, 15), (15, 15), (14, 15), (15, 14)):
        put(x, y, frost)
    for (x, y) in ((2, 0), (0, 2), (13, 0), (15, 2), (0, 13), (2, 15), (13, 15), (15, 13)):
        put(x, y, frost2)
    return img


GEYSER = {"w": "#f2fbff", "i": "#cdeefc", "c": "#9fd3ef", "b": "#6aa3cf"}
GEYSER_SIDE_OVERLAY = from_map([
    "iwiiwiiiwiiiwiwi",
    "ci.cib.ic.ic.bic",
    ".c..c...b..c..c.",
    ".b..c......b..b.",
    "....b.........b.",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
], GEYSER)


def geyser_top(active):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ring_hi, ring, ring_lo = hexc("#eef9ff"), hexc("#c4e6f8"), hexc("#8fbfdf")
    hole = hexc("#8cecff") if active else hexc("#0e1b2e")
    hole_edge = hexc("#bff6ff") if active else hexc("#1d3550")
    core = hexc("#ffffff") if active else hexc("#7fe8ff")
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            c = None
            if d < 1.6:
                c = core
            elif d < 2.7:
                c = hole
            elif d < 3.4:
                c = hole_edge
            elif d < 4.6:
                c = ring_hi if (x + y) % 5 == 0 or (x < 8 and y < 8 and d < 4.0) else ring
            elif d < 5.4 and (x * 3 + y * 5) % 4 == 0:
                c = ring_lo
            if c:
                img.putpixel((x, y), c + (255,))
    return img


# ------------------------------------------------------------------ own full textures
def frostlight():
    """Glowstone of the cold: lit cells with dark seams, six tones."""
    tones = [hexc("#245079"), hexc("#3a7fb0"), hexc("#6cbde6"), hexc("#a8e6fa"), hexc("#e2f9ff"), hexc("#ffffff")]
    rng = np.random.default_rng(7)
    sites = rng.random((7, 2)) * 16
    img = Image.new("RGBA", (16, 16))
    for y in range(16):
        for x in range(16):
            ds = []
            for sx, sy in sites:
                dx = min(abs(x + 0.5 - sx), 16 - abs(x + 0.5 - sx))
                dy = min(abs(y + 0.5 - sy), 16 - abs(y + 0.5 - sy))
                ds.append(math.hypot(dx, dy))
            ds.sort()
            if ds[1] - ds[0] < 0.85:
                c = tones[0]
            else:
                t = 1.0 - min(ds[0] / 4.6, 1.0)
                c = tones[1 + min(4, int(t * 5))]
            img.putpixel((x, y), c + (255,))
    return img


def portal_frames(n=32):
    """The classic swirling portal algorithm, in cold colours: two counter-rotating spirals per tile."""
    rng = np.random.default_rng(100)
    frames = []
    for f in range(n):
        img = Image.new("RGBA", (16, 16))
        for x in range(16):
            for y in range(16):
                v = 0.0
                for i in range(2):
                    ox = oy = i * 8
                    dx = (x - ox) / 16.0 * 2.0
                    dy = (y - oy) / 16.0 * 2.0
                    if dx < -1.0:
                        dx += 2.0
                    if dx >= 1.0:
                        dx -= 2.0
                    if dy < -1.0:
                        dy += 2.0
                    if dy >= 1.0:
                        dy -= 2.0
                    r2 = dx * dx + dy * dy
                    a = math.atan2(dy, dx) + (f / n * math.pi * 2.0 - r2 * 10.0 + i * 2) * (i * 2 - 1)
                    a = (math.sin(a) + 1.0) / 2.0
                    a = a / (r2 + 1.0)
                    v += a * 0.5
                v += rng.random() * 0.1
                r = int(min(255, v ** 4 * 255 * 1.6 + 40))
                g = int(min(255, v * v * 200 + 85))
                b = int(min(255, v * 90 + 165))
                alpha = int(min(255, v * 100 + 150))
                img.putpixel((x, y), (r, g, b, alpha))
        frames.append(img)
    return frames


# ------------------------------------------------------------------ items (layers over vanilla where possible)
IGNITER = {"O": "#1f4f8c", "B": "#3d8bd9", "L": "#7cc7f5", "W": "#d2f3ff", "k": "#e8fbff",
           "d": "#3b414d", "m": "#6c7686", "l": "#a3adbb", "h": "#dce3ec"}
CRYO_IGNITER = from_map([
    "................",
    "............OO..",
    "...........OWLO.",
    "..........OWLBO.",
    ".........OWLBO..",
    "........OWLBO...",
    ".......OWLBO....",
    ".......OLBO.....",
    "...dddd.OO......",
    "..dhllld.k......",
    ".dhmddmld.......",
    ".dld..dld.k.....",
    ".dmd..dmd.......",
    ".dmmddmld.......",
    "..dmmmmd........",
    "...dddd.........",
], IGNITER)

# Aligned with vanilla item/bucket: rim on rows 1-2, felt band on rows 8-9 inside the outline.
BAND = {"r": "#4b8bd6", "R": "#3a74be", "f": "#f3ede1", "F": "#e4dccb", "s": "#c3b8a5", "S": "#ab9f8a"}
BUCKET_BAND = from_map([
    "................",
    ".....rrrrrr.....",
    "...RR......RR...",
    "................",
    "................",
    "................",
    "................",
    "................",
    "...fFFFFFFFs....",
    "...FsssssssS....",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
], BAND)

FILL = {"L": "#c8f5ff", "B": "#8ee3f8", "D": "#5bbce0", "W": "#f2feff"}
NITROGEN_FILL = from_map([
    "................",
    "................",
    ".....LLBBBBB....",
    "...LLBBWBBBBD...",
    "...BBBBBBBDDD...",
    ".....BDDDDD.....",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
], FILL)


# ------------------------------------------------------------------ entities
def box_faces(u, v, w, h, d):
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + d + d + w, v + d, w, h)}


def frost_skeleton_ice():
    """Ice crust for the stray outer layer (64x32): a crown of icicles, frozen shoulders and chest, iced feet."""
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    hi, light, base, dark = hexc("#f4fbff"), hexc("#d4eefc"), hexc("#9fd4f3"), hexc("#6aa7d9")

    def put(x, y, c):
        img.putpixel((x, y), c + (255,))

    head = box_faces(0, 0, 8, 8, 8)
    x0, y0, w, h = head["top"]
    cap = ["llbllbll", "lhllbllb", "bllhllbl", "llbllllh", "lbllhllb", "llllbllb", "hllbllll", "lbllllbl"]
    for y in range(8):
        for x in range(8):
            ch = cap[y][x]
            put(x0 + x, y0 + y, {"l": light, "b": base, "h": hi}[ch])
    drips = [3, 1, 2, 4, 2, 3, 1, 3]
    for name in ("front", "right", "left", "back"):
        fx, fy, w, h = head[name]
        for x in range(w):
            depth = drips[(x + len(name)) % 8]
            for y in range(depth):
                put(fx + x, fy + y, hi if y == 0 else (light if y == 1 else (base if y < depth - 1 else dark)))
    body = box_faces(16, 16, 8, 12, 4)
    for name in ("front", "back"):
        fx, fy, w, h = body[name]
        rows = ["hlllllll", "lb.bllb.", ".b..b..b"]
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    put(fx + x, fy + y, {"l": light, "b": base, "h": hi}[ch])
    tx, ty, w, h = body["top"]
    for y in range(h):
        for x in range(w):
            put(tx + x, ty + y, light if (x + y) % 3 else hi)
    for (u, v) in ((40, 16),):
        arm = box_faces(u, v, 2, 12, 2)
        for name in ("front", "right", "left", "back"):
            fx, fy, w, h = arm[name]
            for x in range(w):
                for y in range(3 + (x % 2)):
                    put(fx + x, fy + y, hi if y == 0 else (light if y < 2 else base))
        ax, ay, w, h = arm["top"]
        for y in range(h):
            for x in range(w):
                put(ax + x, ay + y, hi)
    leg = box_faces(0, 16, 2, 12, 2)
    for name in ("front", "right", "left", "back"):
        fx, fy, w, h = leg[name]
        for x in range(w):
            for y in range(9 + (x % 2), 12):
                put(fx + x, fy + y, base if y < 11 else dark)
    return img


def frost_skeleton_eyes():
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    for (x, y) in ((9, 12), (10, 12), (13, 12), (14, 12)):
        img.putpixel((x, y), hexc("#7fe8ff") + (255,))
    return img


def frost_wraith_eyes():
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    for x in list(range(19, 23)) + list(range(25, 29)):
        img.putpixel((x, 20), hexc("#c4f8ff") + (255,))
        img.putpixel((x, 21), hexc("#5fd8ff") + (255,))
    return img


# ------------------------------------------------------------------ write
ICICLE = {"w": "#f4fcff", "i": "#d3eefb", "c": "#a8d6f0", "b": "#79abd6", "n": "#5a86b8"}


def icicle(widths):
    """A hanging icicle as a cross texture: one width per row from the top, light from the left, a cold right edge
    and a broken highlight down the lit side, like the ice textures of vanilla."""
    rows = []
    for y, w in enumerate(widths + [0] * (16 - len(widths))):
        if w == 0:
            rows.append("." * 16)
            continue
        x0 = 8 - (w + 1) // 2
        px = []
        for i in range(w):
            if w == 1:
                ch = "c" if y < len(widths) - 1 else "b"
            elif i == 0:
                ch = "i" if y % 4 == 3 else "w"
            elif i == w - 1:
                ch = "n" if w > 3 else "b"
            elif i == 1 and w > 3:
                ch = "w" if y % 5 in (0, 1) else "i"
            elif i < w * 0.55:
                ch = "i" if (y + i) % 6 else "c"
            else:
                ch = "c" if (y * 3 + i) % 7 else "b"
            px.append(ch)
        rows.append("." * x0 + "".join(px) + "." * (16 - x0 - w))
    return from_map(rows, ICICLE)


def textures():
    portal = portal_frames()
    strip = Image.new("RGBA", (16, 16 * len(portal)))
    for i, fr in enumerate(portal):
        strip.paste(fr, (0, i * 16))
    return {
        "block/permafrost_overlay": PERMAFROST_OVERLAY,
        "block/frost_slate_overlay": FROST_SLATE_OVERLAY,
        "block/frost_slate_top_overlay": FROST_SLATE_TOP_OVERLAY,
        "block/cryo_quartz_overlay": CRYO_QUARTZ_OVERLAY,
        "block/relic_ice_side_overlay": RELIC_SIDE_OVERLAY,
        "block/relic_ice_top_overlay": RELIC_TOP_OVERLAY,
        "block/frozen_blaze_overlay": FROZEN_BLAZE_OVERLAY,
        "block/cryo_frame_overlay": cryo_frame_overlay(),
        "block/cryo_geyser_side_overlay": GEYSER_SIDE_OVERLAY,
        "block/cryo_geyser_top_overlay": geyser_top(False),
        "block/cryo_geyser_top_active_overlay": geyser_top(True),
        "block/frostlight": frostlight(),
        "block/underfrost_portal": strip,
        "block/icicle_base": icicle([10, 10, 10, 9, 9, 9, 8, 8, 8, 8, 7, 7, 7, 7, 6, 6]),
        "block/icicle_middle": icicle([6, 6, 6, 6, 6, 5, 5, 5, 5, 5, 5, 4, 4, 4, 4, 4]),
        "block/icicle_tip": icicle([4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1]),
        "item/icicle": icicle([6, 6, 5, 5, 5, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1]),
        "item/cryo_igniter": CRYO_IGNITER,
        "item/insulated_bucket_band": BUCKET_BAND,
        "item/nitrogen_fill": NITROGEN_FILL,
        "entity/frost_skeleton_ice": frost_skeleton_ice(),
        "entity/frost_skeleton_eyes": frost_skeleton_eyes(),
        "entity/frost_wraith_eyes": frost_wraith_eyes(),
    }


# ------------------------------------------------------------------ preview (design board only)
TINTS = {"permafrost": "#bfcde3", "slate": "#b4c6e2", "relic": "#7d8cb8", "crystal": "#9ec6ff"}


def tinted(img, tint):
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    t = np.array(hexc(tint), np.float32) / 255.0
    a[..., :3] *= t
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def over(base, *layers):
    out = base.convert("RGBA").copy()
    for layer in layers:
        out.alpha_composite(layer)
    return out


def iso(top, left, right, s=7):
    W = 32 * s
    out = Image.new("RGBA", (W + 2, W + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    cx = W // 2
    tp, lp, rp = top.load(), left.load(), right.load()
    for v in range(16):
        for u in range(16):
            c = tp[u, v]
            x0, y0 = cx + (u - v) * s, (u + v) * s // 2
            d.polygon([(x0, y0), (x0 + s, y0 + s // 2), (x0, y0 + s), (x0 - s, y0 + s // 2)], fill=c[:3] + (255,))
    for v in range(16):
        for u in range(16):
            c = lp[u, v]
            x0, y0 = u * s, 8 * s + u * s // 2 + v * s
            d.polygon([(x0, y0), (x0 + s, y0 + s // 2), (x0 + s, y0 + s // 2 + s), (x0, y0 + s)],
                      fill=tuple(int(ch * 0.8) for ch in c[:3]) + (255,))
            c = rp[u, v]
            x0, y0 = cx + u * s, 16 * s - u * s // 2 + v * s
            d.polygon([(x0, y0), (x0 + s, y0 - s // 2), (x0 + s, y0 - s // 2 + s), (x0, y0 + s)],
                      fill=tuple(int(ch * 0.62) for ch in c[:3]) + (255,))
    return out


def preview(out_dir, jar, tex):
    z = zipfile.ZipFile(jar)

    def van(name):
        im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{name}.png"))).convert("RGBA")
        return im.crop((0, 0, 16, 16)) if im.height > 16 and name.startswith("block/") else im

    os.makedirs(out_dir, exist_ok=True)
    tuff = tinted(van("block/tuff"), TINTS["permafrost"])
    perma = over(tuff, tex["block/permafrost_overlay"])
    slate_side = over(tinted(van("block/deepslate"), TINTS["slate"]), tex["block/frost_slate_overlay"])
    slate_top = over(tinted(van("block/deepslate_top"), TINTS["slate"]), tex["block/frost_slate_top_overlay"])
    ore = over(perma, tex["block/cryo_quartz_overlay"])
    relic_side = over(tinted(van("block/blue_ice"), TINTS["relic"]), tex["block/relic_ice_side_overlay"])
    relic_top = over(tinted(van("block/blue_ice"), TINTS["relic"]), tex["block/relic_ice_top_overlay"])
    crystal = tinted(van("block/amethyst_block"), TINTS["crystal"])
    blaze = over(van("block/packed_ice"), tex["block/frozen_blaze_overlay"])
    frame = over(van("block/obsidian"), tex["block/cryo_frame_overlay"])
    geyser_side = over(perma, tex["block/cryo_geyser_side_overlay"])
    geyser_top_img = over(perma, tex["block/cryo_geyser_top_overlay"])
    blocks = {"permafrost": (perma, perma, perma), "frost_slate": (slate_top, slate_side, slate_side),
              "cryo_quartz_ore": (ore, ore, ore), "relic_ice": (relic_top, relic_side, relic_side),
              "frostlight": (tex["block/frostlight"],) * 3, "frost_crystal": (crystal,) * 3, "frozen_blaze": (blaze,) * 3,
              "cryo_frame": (frame,) * 3, "cryo_geyser": (geyser_top_img, geyser_side, geyser_side)}
    for name, (t, l, r) in blocks.items():
        iso(t, l, r).save(os.path.join(out_dir, f"iso_{name}.png"))
        big = t if name not in ("frost_slate", "relic_ice", "cryo_geyser") else l
        big.resize((128, 128), Image.NEAREST).save(os.path.join(out_dir, f"face_{name}.png"))
    cluster = tinted(van("block/amethyst_cluster"), TINTS["crystal"])
    cluster.resize((128, 128), Image.NEAREST).save(os.path.join(out_dir, "face_frost_crystal_cluster.png"))
    bucket = van("item/bucket")
    over(bucket, tex["item/insulated_bucket_band"]).resize((128, 128), Image.NEAREST).save(os.path.join(out_dir, "item_insulated_bucket.png"))
    over(bucket, tex["item/nitrogen_fill"], tex["item/insulated_bucket_band"]).resize((128, 128), Image.NEAREST).save(
        os.path.join(out_dir, "item_liquid_nitrogen_bucket.png"))
    tex["item/cryo_igniter"].resize((128, 128), Image.NEAREST).save(os.path.join(out_dir, "item_cryo_igniter.png"))
    tinted(van("item/snowball"), "#8ed2ff").resize((128, 128), Image.NEAREST).save(os.path.join(out_dir, "item_ice_charge.png"))
    # 3x3 tiles: seams and repetition as the ground would show them
    for name, img in (("permafrost", perma), ("frame", frame)):
        tile = Image.new("RGBA", (48, 48))
        for y in range(3):
            for x in range(3):
                tile.paste(img, (x * 16, y * 16))
        tile.resize((192, 192), Image.NEAREST).save(os.path.join(out_dir, f"tile_{name}.png"))
    portal = tex["block/underfrost_portal"].crop((0, 0, 16, 16))
    tile = Image.new("RGBA", (48, 48))
    for y in range(3):
        for x in range(3):
            tile.paste(portal, (x * 16, y * 16))
    tile.resize((192, 192), Image.NEAREST).save(os.path.join(out_dir, "tile_portal.png"))
    water = tinted(van("block/water_still").crop((0, 0, 16, 16)), "#b4f2ff")
    tile = Image.new("RGBA", (48, 48), (20, 30, 50, 255))
    for y in range(3):
        for x in range(3):
            tile.alpha_composite(water, (x * 16, y * 16))
    tile.resize((192, 192), Image.NEAREST).save(os.path.join(out_dir, "tile_nitrogen.png"))
    print("previews ->", out_dir)


def main():
    argv = sys.argv[1:]
    opts = {}
    for key in ("--preview", "--vanilla"):
        if key in argv:
            i = argv.index(key)
            opts[key] = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
    res = argv[0] if argv else os.path.join(ROOT, "mods", "frost-escalation", "src", "main", "resources")
    base = os.path.join(res, "assets", "frostescalation", "textures")
    tex = textures()
    for name, img in tex.items():
        path = os.path.join(base, name + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save(path)
    with open(os.path.join(base, "block", "underfrost_portal.png.mcmeta"), "w", newline="\n") as f:
        json.dump({"animation": {"frametime": 2}}, f)
        f.write("\n")
    print(f"{len(tex)} textures -> {base}")
    if "--preview" in opts:
        jar = opts.get("--vanilla") or os.path.join(ROOT, "mods", "frost-escalation", "build", "moddev", "artifacts",
                                                     "neoforge-21.1.268-client-extra-aka-minecraft-resources.jar")
        preview(opts["--preview"], jar, tex)


if __name__ == "__main__":
    main()
