#!/usr/bin/env python3
"""Models and textures of the station machines: the snow melter (and later the weather station, the radio mast, the
base control panel), formed; plus the textures of their loose blocks.

Usage: python tools/station_model.py [repo_dir] [--preview out_dir]
Writes textures/block/station/*.png and models/block/station/<machine>[_glow].json; with --preview also renders
pictures with model_render.py (not the game: no smooth light, no shadows).

Style (after the reference pass over Create and Immersive Engineering, 2027-01-01): clean planes in two to four
tones, a dark outline at every panel edge, a bright lip on the top and left edges, rivets and bolts as 2x2 with a lit
corner, almost no noise. Geometry is in pixels of the whole structure like tools/heating_model.py (x and z from its
north-west corner, y up from its floor, the front faces north); stored at 1/SCALE around OFFSET and drawn back by the
heart's renderer (client/station/StationRenderer).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heating_lib as C  # noqa: E402
from heating_lib import box, octo  # noqa: E402
from furnace_art import Canvas  # noqa: E402

NS = "frostescalation:block/station/"
FIRE = "frostescalation:block/furnace_firebrick"
SNOW = "minecraft:block/snow"
WARM = (1.25, 0.62, 0.26)
R = C.RAMP
MELTER_OFFSET, MELTER_SCALE = (16.0, 16.0, 16.0), 2.0


def put(name, c):
    img = c if isinstance(c, Image.Image) else Image.fromarray(np.clip(c.a, 0, 255).astype(np.uint8), "RGBA")
    C.IMAGES[NS + name] = img
    return NS + name


def rivet(c, x, y, r, base):
    """2x2 rivet: lit top-left, dark bottom-right."""
    c.px(x, y, r[base + 3])
    c.px(x + 1, y, r[base + 1])
    c.px(x, y + 1, r[base + 1])
    c.px(x + 1, y + 1, r[base - 2])


def bevel(c, x0, y0, x1, y1, r, base, outline=True):
    """A flat panel: base fill, lit top/left edge, dark bottom/right edge, optional dark outline around it."""
    c.fill(x0, y0, x1, y1, r[base])
    c.fill(x0, y0, x1, y0, r[base + 2])
    c.fill(x0, y0, x0, y1, r[base + 1])
    c.fill(x0, y1, x1, y1, r[base - 2])
    c.fill(x1, y0, x1, y1, r[base - 1])
    if outline:
        for x in range(x0, x1 + 1):
            for y in (y0 - 1, y1 + 1):
                if 0 <= y < c.h:
                    c.px(x, y, r[max(0, base - 3)])
        for y in range(y0, y1 + 1):
            for x in (x0 - 1, x1 + 1):
                if 0 <= x < c.w:
                    c.px(x, y, r[max(0, base - 3)])


def disc(c, cx, cy, rad, col):
    for y in range(c.h):
        for x in range(c.w):
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rad:
                c.px(x, y, col)


# ------------------------------------------------------------------ textures

def textures():
    T = {}
    cu, ir, br, st, so = R["copper"], R["iron"], R["brass"], R["steel"], R["soot"]

    # copper cladding of the vat: a lap seam on top with a rivet row, lit left edge, shaded right edge
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, cu[3])
    c.fill(0, 0, 1, 15, cu[4])
    c.fill(14, 0, 15, 15, cu[2])
    c.fill(0, 0, 15, 0, cu[1])
    c.fill(0, 1, 15, 1, cu[5])
    for x in (2, 7, 12):
        rivet(c, x, 3, cu, 3)
    for k in range(3):
        c.px(5 + k, 10 - k, cu[4])
    c.px(10, 12, cu[4])
    T["copper"] = put("melter_copper", c)

    # loose tank wall block: the same sheet framed as a panel with four corner rivets
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, cu[1])
    bevel(c, 1, 1, 14, 14, cu, 3, outline=False)
    c.fill(2, 7, 13, 7, cu[2])
    c.fill(2, 8, 13, 8, cu[4])
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rivet(c, x, y, cu, 3)
    for k in range(3):
        c.px(4 + k, 5 - k, cu[4])
    T["tank_block"] = put("melter_tank", c)

    # iron hoop with bolts
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, ir[3])
    c.fill(0, 0, 15, 2, ir[5])
    c.fill(0, 3, 15, 3, ir[4])
    c.fill(0, 13, 15, 15, ir[1])
    for x in (3, 11):
        rivet(c, x, 7, ir, 3)
    T["band"] = put("melter_band", c)

    # iron plate of the hopper rim: bevelled panel with corner bolts
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, ir[1])
    bevel(c, 1, 1, 14, 14, ir, 3, outline=False)
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12)):
        rivet(c, x, y, ir, 3)
    T["iron"] = put("melter_iron", c)

    # one iron bar of the grate, lit on top
    c = Canvas(16, 16)
    for y in range(16):
        k = y / 15
        c.fill(0, y, 15, y, ir[5] if k < 0.3 else (ir[3] if k < 0.75 else ir[2]))
    T["bar"] = put("melter_bar", c)

    # loose hopper block top: an iron frame around a grate, dark funnel below
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, so[1])
    for x in range(0, 16):
        for y in range(0, 16):
            if x in (0, 15) or y in (0, 15):
                c.px(x, y, ir[1])
            elif x in (1, 14) or y in (1, 14):
                c.px(x, y, ir[4] if (x == 1 or y == 1) else ir[2])
    for k in (4, 7, 10):
        c.fill(2, k, 13, k, ir[4])
        c.fill(2, k + 1, 13, k + 1, ir[2])
        c.fill(k, 2, k, 13, ir[4])
        c.fill(k + 1, 2, k + 1, 13, ir[2])
    T["hopper_top"] = put("melter_hopper_top", c)

    # cast-iron fire door: frame, hinge pins on the left, a brass latch on the right, three vent slots
    def door(glow):
        c = Canvas(16, 16)
        if not glow:
            c.fill(0, 0, 15, 15, ir[1])
            bevel(c, 1, 1, 14, 14, ir, 3, outline=False)
            c.fill(3, 3, 12, 12, ir[2])
            c.fill(3, 3, 12, 3, ir[4])
            for y in (5, 8, 11):
                c.fill(4, y - 1, 11, y, so[0])
            c.fill(1, 3, 1, 4, ir[6])
            c.fill(1, 11, 1, 12, ir[6])
            c.fill(13, 7, 14, 8, br[5])
            c.px(14, 8, br[3])
        else:
            f = R["fire"]
            for y, tone in ((5, 6), (8, 5), (11, 4)):
                for x in range(4, 12):
                    c.px(x, y - 1, f[tone + (1 if 6 <= x <= 9 else 0)])
                    c.px(x, y, f[tone - 1])
        return c
    T["door"] = put("melter_door", door(False))
    T["door_glow"] = put("melter_door_glow", door(True))

    # sight glass: brass caps, glass tube with a glint; the water inside is drawn by the renderer
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, R["ice"][1])
    for x in range(16):
        k = x / 15
        c.fill(x, 3, x, 12, R["ice"][4] if 0.2 < k < 0.35 else (R["ice"][2] if k < 0.8 else R["ice"][1]))
    c.fill(4, 4, 4, 11, R["ice"][6])
    c.fill(0, 0, 15, 2, br[4])
    c.fill(0, 0, 15, 0, br[6])
    c.fill(0, 13, 15, 15, br[3])
    c.fill(0, 15, 15, 15, br[1])
    T["sight"] = put("melter_sight", c)

    # round gauge: brass bezel, enamel face, ticks, red needle, glass glint - strictly symmetric face
    c = Canvas(16, 16)
    disc(c, 8, 8, 7.5, br[2])
    disc(c, 8, 8, 6.8, br[4])
    disc(c, 8, 8, 5.6, R["enamel"][6])
    for a in range(-135, 136, 45):
        t = math.radians(a - 90)
        x, y = 8 + math.cos(t) * 4.6, 8 + math.sin(t) * 4.6
        c.px(int(x), int(y), so[2])
    for k in range(5):
        c.px(8 - k // 2 - 1, 8 - k + 1, R["fire"][2])
    c.px(7, 7, so[1])
    c.px(8, 8, so[1])
    c.px(5, 4, R["enamel"][7])
    c.px(4, 5, R["enamel"][7])
    T["gauge"] = put("melter_gauge", c)

    # red valve hand wheel, seen from above: rim, four spokes, brass hub
    c = Canvas(16, 16)
    red = R["fire"]
    for y in range(16):
        for x in range(16):
            d = math.hypot(x + 0.5 - 8, y + 0.5 - 8)
            if 5.6 <= d <= 7.4:
                c.px(x, y, red[3] if (x + y) < 15 else red[1])
    for k in range(2, 14):
        if not 6 <= k <= 9:
            c.px(k, 7, red[2])
            c.px(k, 8, red[1])
            c.px(7, k, red[2])
            c.px(8, k, red[1])
    c.fill(6, 6, 9, 9, br[4])
    c.fill(6, 6, 7, 7, br[6])
    T["wheel"] = put("melter_wheel", c)

    # copper pipe seen from the side: lit left, dark right
    c = Canvas(16, 16)
    for x in range(16):
        k = x / 15
        c.fill(x, 0, x, 15, cu[5] if k < 0.2 else (cu[4] if k < 0.45 else (cu[3] if k < 0.8 else cu[2])))
    c.fill(15, 0, 15, 15, cu[1])
    T["pipe"] = put("melter_pipe", c)

    # top of the bowl rim: a bright bevelled lip
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, ir[4])
    c.fill(0, 0, 15, 1, ir[6])
    c.fill(0, 14, 15, 15, ir[2])
    for x in (3, 11):
        rivet(c, x, 6, ir, 4)
    T["rim"] = put("melter_rim", c)

    # fine grate: thin bars every 4 px, see-through between them
    c = Canvas(16, 16)
    for k in (0, 4, 8, 12):
        for t in range(16):
            c.px(t, k, ir[4])
            c.px(t, k + 1, ir[2])
            c.px(k, t, ir[5])
            c.px(k + 1, t, ir[3])
    T["grate"] = put("melter_grate", c)

    # iron flue pipe: dark, lit left edge, soot at the seams
    c = Canvas(16, 16)
    for x in range(16):
        k = x / 15
        c.fill(x, 0, x, 15, so[5] if k < 0.2 else (so[4] if k < 0.5 else (so[3] if k < 0.8 else so[2])))
    c.fill(0, 0, 15, 0, so[1])
    T["flue"] = put("melter_flue", c)

    # brass fitting
    c = Canvas(16, 16)
    for x in range(16):
        k = x / 15
        c.fill(x, 0, x, 15, br[6] if k < 0.2 else (br[5] if k < 0.5 else (br[4] if k < 0.8 else br[2])))
    c.fill(0, 0, 15, 0, br[6])
    T["brass"] = put("melter_brass", c)

    # steel angle on the firebox corners and the ledge on top of it
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, st[3])
    c.fill(0, 0, 15, 1, st[5])
    c.fill(0, 14, 15, 15, st[1])
    for x in (3, 11):
        rivet(c, x, 6, st, 3)
    T["angle"] = put("melter_angle", c)

    # loose heart block: the firebrick with the fire door in the middle
    brick = Image.open(os.path.join(C.REPO, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/block/"
                                    "furnace_firebrick.png")).convert("RGBA").crop((0, 0, 16, 16))
    d = Image.fromarray(np.clip(door(False).a, 0, 255).astype(np.uint8), "RGBA").resize((10, 10), Image.NEAREST)
    front = brick.copy()
    frame = Image.new("RGBA", (12, 12), tuple(int(v) for v in ir[1]) + (255,))
    front.paste(frame, (2, 3))
    front.paste(d, (3, 4), d)
    T["heart_front"] = put("melter_heart_front", front)
    g = Image.fromarray(np.clip(door(True).a, 0, 255).astype(np.uint8), "RGBA").resize((10, 10), Image.NEAREST)
    glow = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    glow.paste(g, (3, 4), g)
    T["heart_front_glow"] = put("melter_heart_front_glow", glow)
    lit = front.copy()
    lit.paste(glow, (0, 0), glow)
    T["heart_front_on"] = put("melter_heart_front_on", lit)
    return T


TEX = textures()
OFF = {TEX["door_glow"]: None}


class GameSink(C.ModelSink):
    """Glow elements go to the glow model (drawn full bright while the fire burns)."""

    def add(self, model, matrix=None, emissive=False, tint=(1, 1, 1)):
        if not emissive:
            self.main.extend(model["elements"])
            return
        for el in model["elements"]:
            g = dict(el, shade=False)
            if "rotation" not in el:
                g["from"] = [v - 0.05 for v in el["from"]]
                g["to"] = [v + 0.05 for v in el["to"]]
            self.glow.append(g)


# ------------------------------------------------------------------ the snow melter, 3 x 3 x 3

def melter(sc, lit=True, snow=0.6, water=0.5):
    """The heart is the fire door in the middle of the front of the firebox (x 16..32, z 0..16)."""
    T = TEX
    # firebox
    box(sc, (0, 0, 0), (48, 16, 48), FIRE)
    for x0, z0 in ((0, 0), (46, 0), (0, 46), (46, 46)):
        box(sc, (x0 - 0.3, 0, z0 - 0.3), (x0 + 2.3, 16, z0 + 2.3), T["angle"], mode="fit")
    box(sc, (-0.6, 14.5, -0.6), (48.6, 17, 48.6), {"side": T["angle"], "up": T["angle"], "down": T["angle"]}, mode="fit")
    # fire door with a lintel and a sill
    box(sc, (17, 2, -0.8), (31, 13, 0), {"north": T["door"], "side": T["angle"], "up": T["angle"]},
        faces=("north", "east", "west", "up"), mode="fit")
    if lit:
        box(sc, (17, 2, -0.85), (31, 13, -0.85), T["door_glow"], faces=("north",), mode="fit", emissive=True)
        sc.add_light((24, 8, -6), WARM, 60)
    box(sc, (15.5, 13, -1.4), (32.5, 14.5, 0), T["angle"], mode="fit")
    box(sc, (16.5, 0.5, -1.2), (31.5, 2, 0), T["angle"], mode="fit")
    # the vat: an octagon of copper with three iron hoops
    octo(sc, "y", (24, 24), 17, 41, 44, T["copper"], seg=12)
    for y in (18.5, 28.5, 38.5):
        octo(sc, "y", (24, 24), y, y + 2.5, 45.2, T["band"], seg=2.5)
    # sight glass on the front flat (z = 2): brass caps, glass, the water level drawn by the renderer
    box(sc, (27.5, 20, 0.9), (31.5, 38, 2.4), {"north": T["sight"], "side": T["band"]}, faces=("north", "east", "west"),
        mode="fit")
    box(sc, (27, 37.5, 0.5), (32, 39.5, 2.6), T["band"], mode="fit")
    box(sc, (27, 18.5, 0.5), (32, 20.5, 2.6), T["band"], mode="fit")
    # gauge on a stub pipe, left of the glass
    box(sc, (18, 33, 1.2), (20, 35, 3), T["band"], mode="fit")
    box(sc, (15.5, 30.5, 0.2), (22.5, 37.5, 1.4), {"north": T["gauge"], "side": T["band"]},
        faces=("north", "east", "west", "up", "down"), mode="fit")
    # outlet on the east flat (x = 46): stub, valve body, red wheel on top, spout down
    box(sc, (45.5, 22, 22), (50, 26, 26), T["pipe"], mode="fit")
    box(sc, (49.5, 20.5, 20.5), (54, 27.5, 27.5), {"side": T["band"], "up": T["band"], "down": T["band"]}, mode="fit")
    box(sc, (51, 27.5, 23), (52.5, 30, 24.5), T["band"], mode="fit")
    box(sc, (47.5, 30, 19.5), (56, 31, 28), {"up": T["wheel"], "down": T["wheel"]}, faces=("up", "down"), mode="fit")
    box(sc, (50.5, 15, 22.5), (53, 20.5, 25.5), T["band"], mode="fit")
    # hopper on top, stepped like a vanilla hopper: a collar on the vat, a wide bowl, a fine grate inside
    box(sc, (-0.4, 39.5, -0.4), (48.4, 41.5, 48.4), T["angle"], mode="fit")
    for frm, to in (((2, 41.5, 2), (46, 44, 4)), ((2, 41.5, 44), (46, 44, 46)), ((2, 41.5, 4), (4, 44, 44)),
                    ((44, 41.5, 4), (46, 44, 44))):
        box(sc, frm, to, T["iron"])
    for frm, to in (((0, 44, 0), (48, 49, 2.5)), ((0, 44, 45.5), (48, 49, 48)), ((0, 44, 2.5), (2.5, 49, 45.5)),
                    ((45.5, 44, 2.5), (48, 49, 45.5))):
        box(sc, frm, to, {"side": T["iron"], "up": T["rim"], "down": T["iron"]})
    box(sc, (2.5, 43.6, 2.5), (45.5, 43.6, 45.5), T["grate"], faces=("up", "down"))
    # smoke stub of the firebox on the back-east corner of the rim (smoke comes out while the fire burns)
    octo(sc, "y", (45.5, 45.5), 49, 56, 4.2, T["flue"], seg=7)
    octo(sc, "y", (45.5, 45.5), 55.5, 57, 5.4, T["band"], seg=1.5)
    # steam vent on the back of the vat with a small brass whistle
    box(sc, (14, 33, 45.6), (18, 37, 49), T["pipe"], mode="fit")
    box(sc, (14.5, 37, 46.5), (17.5, 41, 48.5), {"side": T["brass"], "up": T["brass"]}, mode="fit")
    # preview only: snow in the hopper and water in the glass (the game draws these from the machine's state)
    if snow > 0 and isinstance(sc, C.Scene):
        box(sc, (4, 43.7, 4), (44, 43.7 + 4.5 * snow, 44), SNOW, faces=("up", "north", "south", "east", "west"))
    if water > 0 and isinstance(sc, C.Scene):
        box(sc, (28.6, 21, 0.85), (30.4, 21 + 15 * water, 0.85), "minecraft:block/blue_ice", faces=("north",), mode="fit",
            emissive=True)


# ------------------------------------------------------------------ writing and previews

def write_models(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/models/block/station")
    os.makedirs(out, exist_ok=True)
    stats = {}
    for name, fn, offset, scale, particle in (("snow_melter", melter, MELTER_OFFSET, MELTER_SCALE, TEX["copper"]),):
        sink = GameSink()
        fn(sink, lit=True)
        for suffix, elements in (("", sink.main), ("_glow", sink.glow)):
            model = C.model_json(elements, offset, scale, particle)
            with open(os.path.join(out, f"{name}{suffix}.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(model, fh, separators=(",", ":"))
                fh.write("\n")
            stats[name + suffix] = len(elements)
    return stats


def save_textures(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/block/station")
    os.makedirs(out, exist_ok=True)
    for key, img in C.IMAGES.items():
        if key.startswith(NS):
            img.save(os.path.join(out, key[len(NS):] + ".png"))


def preview(out_dir):
    import furnace_preview as FP
    from model_render import Scene
    os.makedirs(out_dir, exist_ok=True)
    for tag, ambient, bg, yaw in (("night", (0.36, 0.42, 0.58), (17, 23, 38, 255), -34),
                                  ("day", (0.95, 0.97, 1.0), (170, 196, 226, 255), -34),
                                  ("back", (0.95, 0.97, 1.0), (170, 196, 226, 255), 146)):
        sc = Scene(C.resolver())
        C.ground(sc, -24, 80, -24, 72)
        melter(sc, lit=True)
        img = sc.render(900, 760, yaw=yaw, pitch=24, scale=9.0, center=(26, 26, 22), ambient=ambient, background=bg)
        img = FP.bloom(img, sc.last_glow) if tag == "night" else img.convert("RGB")
        img.save(os.path.join(out_dir, f"snow_melter_{tag}.png"))


def main():
    args = sys.argv[1:]
    out = None
    if "--preview" in args:
        i = args.index("--preview")
        out = args[i + 1]
        del args[i:i + 2]
    repo = args[0] if args else os.path.dirname(HERE)
    print(write_models(repo))
    save_textures(repo)
    if out:
        preview(out)


if __name__ == "__main__":
    main()
