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
WEATHER_OFFSET, WEATHER_SCALE = (16.0, 16.0, 0.0), 3.0
PART_OFFSET = (-8.0, 0.0, -8.0)
RADIO_OFFSET, RADIO_SCALE = (16.0, 16.0, 0.0), 3.0
PANEL_OFFSET, PANEL_SCALE = (16.0, 16.0, 16.0), 2.0
OLIVE = C.R("262a1b 343a25 454c30 57603d 6b754c 838d60 a2ab7e c3c9a0")
SIGNAL = C.R("3a0c0a 5e1410 8a1c16 b0261c cc3a2a e0604a f09a84 fac8bc")
CONCRETE = C.R("3e3f42 55575b 6c6e73 83858a 9a9ca0 b0b2b5 c6c7c9 dcdddf")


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
    # ---- weather station
    en, gr = R["enamel"], R["steel"]
    # cream enamel cabinet panel: dark outline, lit top-left, four screw heads
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, en[2])
    bevel(c, 1, 1, 14, 14, en, 5, outline=False)
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(x, y, en[2])
    T["enamel"] = put("ws_enamel", c)

    # dark trim (plinth, desk top)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, so[3])
    c.fill(0, 0, 15, 1, so[5])
    c.fill(0, 14, 15, 15, so[1])
    T["trim"] = put("ws_trim", c)

    # CRT screen: dark green glass, grid, a bright curve, an amber "now" line - the glowing version is the same picture
    def screen(lit):
        c = Canvas(16, 16)
        g = [(8, 24, 14), (12, 40, 22), (20, 70, 36), (60, 200, 90), (150, 250, 170)]
        base = g[1] if lit else (14, 24, 18)
        c.fill(0, 0, 15, 15, base)
        for k in (4, 8, 12):
            for t in range(16):
                c.px(t, k, g[2] if lit else (20, 32, 24))
                c.px(k, t, g[2] if lit else (20, 32, 24))
        pts = [(0, 11), (2, 10), (4, 10), (6, 8), (8, 6), (10, 7), (12, 5), (14, 4), (15, 4)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for t in range(x1 - x0 + 1):
                y = y0 + (y1 - y0) * t // max(1, x1 - x0)
                c.px(x0 + t, y, g[4] if lit else (40, 70, 48))
        if lit:
            for t in range(16):
                c.px(3, t, (240, 190, 80))
        return c
    T["screen"] = put("ws_screen", screen(False))
    T["screen_glow"] = put("ws_screen_glow", screen(True))

    # barograph paper: cream with a purple ink trace
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, en[6])
    for y in (3, 7, 11):
        c.fill(0, y, 15, y, en[5])
    for x in range(16):
        c.px(x, 8 + int(2 * math.sin(x / 2.5)), (120, 60, 160))
    T["paper"] = put("ws_paper", c)

    # steel pole seen from the side
    c = Canvas(16, 16)
    for x in range(16):
        k = x / 15
        c.fill(x, 0, x, 15, gr[5] if k < 0.2 else (gr[4] if k < 0.5 else (gr[3] if k < 0.8 else gr[2])))
    T["pole"] = put("ws_pole", c)

    # white louvres of the instrument shelter: slats with a shadow under each
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, en[7])
    for y in range(1, 16, 3):
        c.fill(0, y, 15, y, en[4])
        c.fill(0, y + 1, 15, y + 1, en[5])
    c.fill(0, 0, 0, 15, en[5])
    c.fill(15, 0, 15, 15, en[3])
    T["louver"] = put("ws_louver", c)

    # white painted boards (shelter roof)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, en[6])
    for x in (0, 5, 10, 15):
        c.fill(x, 0, x, 15, en[4])
    c.fill(0, 15, 15, 15, en[3])
    T["roof"] = put("ws_roof", c)

    # red aviation lamp (drawn full bright)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, (200, 30, 20))
    c.fill(3, 3, 12, 12, (255, 80, 60))
    c.fill(5, 5, 9, 9, (255, 200, 180))
    T["lamp"] = put("ws_lamp", c)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, (90, 20, 16))
    c.fill(3, 3, 12, 12, (130, 32, 26))
    T["lamp_off"] = put("ws_lamp_off", c)

    # black anemometer cup and the red vane fin
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, so[2])
    c.fill(0, 0, 15, 3, so[4])
    c.fill(2, 5, 13, 13, so[0])
    T["cup"] = put("ws_cup", c)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, R["fire"][2])
    c.fill(0, 0, 15, 2, R["fire"][4])
    c.fill(0, 13, 15, 15, R["fire"][1])
    T["fin"] = put("ws_fin", c)

    # ---- radio mast
    ol, sg, cc = OLIVE, SIGNAL, CONCRETE
    # olive steel of the radio set: a panel with bevelled edges and four screws
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, ol[1])
    bevel(c, 1, 1, 14, 14, ol, 3, outline=False)
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.px(x, y, ol[6])
    T["olive"] = put("rd_olive", c)

    # front of the radio set: a tuning scale (dark glass), two knobs, toggles, a speaker grille
    def front(lit):
        c = Canvas(16, 16)
        c.fill(0, 0, 15, 15, ol[1])
        bevel(c, 1, 1, 14, 14, ol, 3, outline=False)
        c.fill(2, 2, 13, 6, so[0] if not lit else (60, 30, 8))
        for x in range(3, 13, 2):
            c.px(x, 3, (255, 200, 110) if lit else so[3])
        c.fill(2, 5, 13, 5, (255, 210, 120) if lit else so[2])
        c.px(8, 2, R["fire"][3])
        c.px(8, 3, R["fire"][3])
        c.px(8, 4, R["fire"][3])
        for cx in (4, 11):
            c.fill(cx - 1, 8, cx + 1, 10, so[1])
            c.px(cx - 1, 8, so[4])
            c.px(cx, 8, (230, 230, 220))
        for x in (6, 8):
            c.px(x, 9, R["steel"][6])
            c.px(x, 10, so[1])
        for y in (12, 13):
            for x in range(3, 13, 2):
                c.px(x, y, so[0])
        return c
    T["radio_front"] = put("rd_front", front(False))
    T["radio_front_glow"] = put("rd_front_glow", front(True))

    # black bakelite (headphones, key base)
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, so[1])
    c.fill(0, 0, 15, 2, so[3])
    T["bakelite"] = put("rd_bakelite", c)

    # clean concrete: big calm area, a seam, a chipped corner
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, cc[4])
    c.fill(0, 0, 15, 0, cc[6])
    c.fill(0, 0, 0, 15, cc[5])
    c.fill(0, 15, 15, 15, cc[2])
    c.fill(15, 0, 15, 15, cc[3])
    c.fill(0, 8, 15, 8, cc[3])
    c.px(13, 13, cc[3])
    c.px(12, 14, cc[3])
    c.px(3, 4, cc[5])
    T["concrete"] = put("rd_concrete", c)

    # mast paint: signal red and white, lit on top
    for name, r in (("red", sg), ("white", en)):
        c = Canvas(16, 16)
        base = 4 if name == "red" else 6
        for x in range(16):
            k = x / 15
            c.fill(x, 0, x, 15, r[base + 1] if k < 0.3 else (r[base] if k < 0.75 else r[base - 1]))
        c.fill(0, 0, 15, 0, r[min(7, base + 2)])
        T["mast_" + name] = put("rd_mast_" + name, c)

    # white porcelain insulator
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, en[6])
    for y in (3, 8, 13):
        c.fill(0, y, 15, y, en[4])
    T["insulator"] = put("rd_insulator", c)

    # ---- base control panel (late: frost steel and graphite)
    fs = R["frost_steel"]
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, fs[0])
    bevel(c, 1, 1, 14, 14, fs, 2, outline=False)
    for y in (10, 12):
        c.fill(4, y, 11, y, fs[0])
    T["graphite"] = put("cp_graphite", c)

    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, fs[4])
    c.fill(0, 0, 15, 1, fs[6])
    c.fill(0, 14, 15, 15, fs[2])
    for x in (3, 11):
        rivet(c, x, 6, fs, 4)
    T["cp_trim"] = put("cp_trim", c)

    # keyboard: rows of pale keys, a few lit ones
    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, fs[1])
    for row, y in enumerate((2, 6, 10)):
        for x in range(1, 15, 3):
            c.fill(x, y, x + 1, y + 1, fs[5])
            c.px(x, y, fs[6])
    c.fill(13, 13, 14, 14, (240, 180, 60))
    c.fill(1, 13, 2, 14, (90, 220, 240))
    c.fill(4, 13, 9, 14, fs[4])
    T["keys"] = put("cp_keys", c)

    # screen glass: dark navy with a faint grid; the glowing version is brighter
    def screen(lit):
        c = Canvas(16, 16)
        base = (10, 22, 40) if lit else (8, 14, 24)
        c.fill(0, 0, 15, 15, base)
        for k in (5, 10):
            for t in range(16):
                c.px(t, k, (18, 40, 66) if lit else (12, 20, 32))
                c.px(k, t, (18, 40, 66) if lit else (12, 20, 32))
        return c
    T["cp_screen"] = put("cp_screen", screen(False))
    T["cp_screen_glow"] = put("cp_screen_glow", screen(True))

    c = Canvas(16, 16)
    c.fill(0, 0, 15, 15, R["amber"][4])
    c.fill(2, 2, 13, 13, R["amber"][5])
    c.fill(4, 4, 8, 8, R["amber"][7])
    T["beacon"] = put("cp_beacon", c)
    return T


TEX = textures()
OFF = {TEX["door_glow"]: None, TEX["screen_glow"]: TEX["screen"], TEX["lamp"]: TEX["lamp_off"],
       TEX["radio_front_glow"]: TEX["radio_front"], TEX["cp_screen_glow"]: TEX["cp_screen"]}


class GameSink(C.ModelSink):
    """Glow elements go to the glow model (drawn full bright while the fire burns)."""

    def add(self, model, matrix=None, emissive=False, tint=(1, 1, 1)):
        if not emissive:
            self.main.extend(model["elements"])
            return
        for el in model["elements"]:
            dark = {f: dict(spec, texture=OFF[spec["texture"]]) for f, spec in el["faces"].items() if OFF.get(spec["texture"])}
            if dark:
                self.main.append(dict(el, faces=dark))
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


# ------------------------------------------------------------------ the weather station, 3 x 2, a mast 5 high

def console(sc, ox=0.0, oz=0.0, lit=True):
    """The console (heart): an enamel cabinet with two dials, a screen housing, a barograph drum and a key."""
    T = TEX
    X, Z = (lambda v: ox + v), (lambda v: oz + v)
    box(sc, (X(1), 0, Z(1)), (X(15), 1.5, Z(15)), T["trim"], mode="fit")
    box(sc, (X(1.5), 1.5, Z(1.5)), (X(14.5), 11, Z(14.5)), T["enamel"], mode="fit")
    for gx in (3, 9):
        box(sc, (X(gx), 5.5, Z(1.0)), (X(gx + 4), 9.5, Z(1.5)), {"north": T["gauge"], "side": T["band"]}, faces=("north", "east", "west", "up", "down"), mode="fit")
    box(sc, (X(5), 2.5, Z(1.1)), (X(11), 4, Z(1.5)), T["brass"], mode="fit")
    box(sc, (X(1), 11, Z(1)), (X(15), 12, Z(15)), T["trim"], mode="fit")
    box(sc, (X(2), 12, Z(6)), (X(14), 21, Z(14)), T["enamel"], mode="fit")
    box(sc, (X(1.6), 20.5, Z(5.6)), (X(14.4), 21.5, Z(14.4)), T["trim"], mode="fit")
    box(sc, (X(3.5), 13.5, Z(5.9)), (X(12.5), 19.5, Z(6)), T["screen"], faces=("north",), mode="fit")
    if lit:
        box(sc, (X(3.5), 13.5, Z(5.85)), (X(12.5), 19.5, Z(5.85)), T["screen_glow"], faces=("north",), mode="fit", emissive=True)
    octo(sc, "x", (13.6, Z(3.2)), X(2.5), X(8), 3.4, T["paper"], end0=T["band"], end1=T["band"], seg=5.5)
    box(sc, (X(2.5), 12, Z(2.5)), (X(3.2), 13, Z(4)), T["band"], mode="fit")
    box(sc, (X(10), 12, Z(2)), (X(13.5), 12.8, Z(4.5)), T["trim"], mode="fit")
    box(sc, (X(10.8), 12.8, Z(2.6)), (X(12.8), 13.5, Z(3.4)), T["brass"], mode="fit")


def weather(sc, lit=True, parts=False):
    """The console at x 16..32, z 0..16 (the heart's centre at (24, 8)); the mast at (24, 24); the snow gauge west of it,
    the instrument shelter east. parts=True also draws the moving parts in a fixed pose (pictures only)."""
    T = TEX
    console(sc, 16, 0, lit)
    # the mast: a flange, a thin steel pole with bands and step bolts, a side arm for the vane, a hub on top, a lamp
    box(sc, (20, 0, 20), (28, 1.5, 28), T["angle"], mode="fit")
    octo(sc, "y", (24, 24), 1.5, 76, 3.4, T["pole"], seg=9.3)
    for y in (16, 32, 48, 64):
        octo(sc, "y", (24, 24), y, y + 1.2, 4.4, T["band"], seg=1.2)
    for k, y in enumerate(range(6, 62, 7)):
        if k % 2 == 0:
            box(sc, (25.6, y, 23.5), (27.6, y + 0.8, 24.5), T["band"], mode="fit")
        else:
            box(sc, (20.4, y, 23.5), (22.4, y + 0.8, 24.5), T["band"], mode="fit")
    box(sc, (25.5, 67, 23.4), (31.5, 68.2, 24.6), T["pole"], mode="fit")
    box(sc, (30.9, 66, 23.5), (31.9, 70, 24.5), T["band"], mode="fit")
    octo(sc, "y", (24, 24), 76, 77.5, 3, T["band"], seg=1.5)
    box(sc, (23, 81, 23), (25, 83, 25), T["lamp"], mode="fit", emissive=lit)
    box(sc, (23.4, 79, 23.4), (24.6, 81, 24.6), T["pole"], mode="fit")
    if lit:
        sc.add_light((24, 82, 24), (1.0, 0.25, 0.2), 30)
    # the instrument shelter: four legs, a louvred box, a white roof, a brass latch
    for lx, lz in ((34, 18), (45, 18), (34, 29), (45, 29)):
        box(sc, (lx, 0, lz), (lx + 1.2, 9, lz + 1.2), T["roof"], mode="fit")
    box(sc, (33, 9, 17), (47, 21, 31), {"side": T["louver"], "up": T["roof"], "down": T["roof"]}, mode="fit")
    box(sc, (32.4, 21, 16.4), (47.6, 22.6, 31.6), T["roof"], mode="fit")
    box(sc, (44.5, 14, 16.6), (45.5, 16, 17), T["brass"], mode="fit")
    # the snow gauge: a post, a steel cylinder, a flared wind shield, a funnel lip
    box(sc, (7.2, 0, 23.2), (8.8, 8, 24.8), T["pole"], mode="fit")
    octo(sc, "y", (8, 24), 8, 16, 5, T["pole"], seg=8)
    octo(sc, "y", (8, 24), 15.2, 16.4, 11, T["band"], seg=1.2)
    octo(sc, "y", (8, 24), 16, 17, 6.2, T["angle"], seg=1)
    for sx, sz in ((3.6, 24), (12.4, 24), (8, 19.6), (8, 28.4)):
        box(sc, (sx - 0.4, 11, sz - 0.4), (sx + 0.4, 15.4, sz + 0.4), T["band"], mode="fit")
    if parts:
        for el in cups_elements():
            el = dict(el, **{"from": [el["from"][0] + 24, el["from"][1] + 77.5, el["from"][2] + 24],
                             "to": [el["to"][0] + 24, el["to"][1] + 77.5, el["to"][2] + 24]})
            sc.add({"elements": [el]})
        for el in vane_elements():
            el = dict(el, **{"from": [el["from"][0] + 31.4, el["from"][1] + 70, el["from"][2] + 24],
                             "to": [el["to"][0] + 31.4, el["to"][1] + 70, el["to"][2] + 24]})
            if "rotation" in el:
                o = el["rotation"]["origin"]
                el["rotation"] = dict(el["rotation"], origin=[o[0] + 31.4, o[1] + 70, o[2] + 24])
            sc.add({"elements": [el]})


# ------------------------------------------------------------------ the radio mast: the station, the footing, three anchors

def radio_console(sc, ox=0.0, oz=0.0, lit=True):
    """The radio station: an olive steel desk, the radio set on it with a glowing tuning scale, headphones, a key."""
    T = TEX
    X, Z = (lambda v: ox + v), (lambda v: oz + v)
    box(sc, (X(1), 0, Z(2)), (X(15), 1.2, Z(15)), T["trim"], mode="fit")
    box(sc, (X(1.5), 1.2, Z(2.5)), (X(14.5), 8.5, Z(14.5)), T["olive"], mode="fit")
    for dx in (2, 11):
        box(sc, (X(dx), 2, Z(2.2)), (X(dx + 3), 7.5, Z(2.5)), T["trim"], mode="fit")
    box(sc, (X(1), 8.5, Z(1.5)), (X(15), 9.5, Z(15)), T["trim"], mode="fit")
    box(sc, (X(2.5), 9.5, Z(6)), (X(13.5), 18, Z(14)), {"north": T["radio_front"], "side": T["olive"], "up": T["olive"]},
        mode="fit")
    if lit:
        box(sc, (X(2.5), 9.5, Z(5.95)), (X(13.5), 18, Z(5.95)), T["radio_front_glow"], faces=("north",), mode="fit",
            emissive=True)
    box(sc, (X(2), 18, Z(5.5)), (X(14), 18.8, Z(14.5)), T["trim"], mode="fit")
    # headphones on top: a band and two cups
    box(sc, (X(5), 18.8, Z(9.5)), (X(11), 19.5, Z(10.5)), T["bakelite"], mode="fit")
    for cx in (4.5, 10.5):
        box(sc, (X(cx), 18.8, Z(8.5)), (X(cx + 1.6), 21, Z(11.5)), T["bakelite"], mode="fit")
    # the key on the desk in front of the set
    box(sc, (X(9), 9.5, Z(2.5)), (X(13), 10.2, Z(5)), T["bakelite"], mode="fit")
    box(sc, (X(10.2), 10.2, Z(3.2)), (X(11.8), 10.8, Z(4.6)), T["brass"], mode="fit")
    box(sc, (X(10.6), 10.8, Z(3.6)), (X(11.4), 11.6, Z(4.2)), T["bakelite"], mode="fit")
    # a logbook
    box(sc, (X(3), 9.5, Z(2.5)), (X(7), 10.2, Z(5)), T["paper"], mode="fit")


def anchor(sc, cx, cz, towards, lit=False):
    """A concrete guy anchor with an eye bolt and a turnbuckle leaning to the mast (towards = unit (x, z))."""
    T = TEX
    box(sc, (cx - 5, 0, cz - 5), (cx + 5, 7, cz + 5), T["concrete"], mode="fit")
    box(sc, (cx - 3, 7, cz - 3), (cx + 3, 7.6, cz + 3), T["angle"], mode="fit")
    ex, ez = cx + towards[0] * 1.5, cz + towards[1] * 1.5
    box(sc, (ex - 1, 7.6, ez - 1), (ex + 1, 9.6, ez + 1), T["band"], mode="fit")


def footing(sc, cx, cz):
    T = TEX
    box(sc, (cx - 8, 0, cz - 8), (cx + 8, 13, cz + 8), T["concrete"], mode="fit")
    box(sc, (cx - 5.5, 13, cz - 5.5), (cx + 5.5, 14.5, cz + 5.5), T["angle"], mode="fit")
    for bx, bz in ((-4.2, -4.2), (3.2, -4.2), (-4.2, 3.2), (3.2, 3.2)):
        box(sc, (cx + bx, 14.5, cz + bz), (cx + bx + 1, 15.5, cz + bz + 1), T["band"], mode="fit")


def radio(sc, lit=True):
    """The formed station: the console at x 48..64, z 0..16 (the heart's centre at (56, 8)), the footing at (56, 24),
    anchors at (8, 24), (104, 24) and (56, 72). The sections and the antenna are their own blocks; the guy wires are
    drawn by the renderer."""
    radio_console(sc, 48, 0, lit)
    footing(sc, 56, 24)
    anchor(sc, 8, 24, (1, 0))
    anchor(sc, 104, 24, (-1, 0))
    anchor(sc, 56, 72, (0, -1))


def mast_section(sc, paint):
    """A lattice section: four corner posts, frames at the foot and the middle, X braces on every face."""
    T = TEX
    t = T["mast_" + paint]
    for x0, z0 in ((2, 2), (12, 2), (2, 12), (12, 12)):
        box(sc, (x0, 0, z0), (x0 + 2, 16, z0 + 2), t, mode="fit")
    for y in (0, 8):
        box(sc, (4, y, 2.5), (12, y + 1, 3.5), t, mode="fit")
        box(sc, (4, y, 12.5), (12, y + 1, 13.5), t, mode="fit")
        box(sc, (2.5, y, 4), (3.5, y + 1, 12), t, mode="fit")
        box(sc, (12.5, y, 4), (13.5, y + 1, 12), t, mode="fit")
    for yc in (4.4, 12.4):
        for ang in (45, -45):
            for z in (3, 13):
                box(sc, (3.2, yc - 0.4, z - 0.4), (12.8, yc + 0.4, z + 0.4), t, mode="fit", rot=("z", ang, (8, yc, z)))
            for x in (3, 13):
                box(sc, (x - 0.4, yc - 0.4, 3.2), (x + 0.4, yc + 0.4, 12.8), t, mode="fit", rot=("x", ang, (x, yc, 8)))


def antenna(sc):
    """The antenna on top of the mast: a base plate, a whip, two crossbars with insulators, a red lamp."""
    T = TEX
    box(sc, (3, 0, 3), (13, 1, 13), T["angle"], mode="fit")
    box(sc, (7.2, 1, 7.2), (8.8, 14, 8.8), T["pole"], mode="fit")
    box(sc, (1.5, 6, 7.5), (14.5, 6.8, 8.5), T["pole"], mode="fit")
    box(sc, (7.5, 10, 1.5), (8.5, 10.8, 14.5), T["pole"], mode="fit")
    for x, z, y in ((1, 7.2, 5.6), (13.6, 7.2, 5.6), (7.2, 1, 9.6), (7.2, 13.6, 9.6)):
        box(sc, (x, y, z), (x + 1.6, y + 1.6, z + 1.6), T["insulator"], mode="fit")
    box(sc, (6.5, 14, 6.5), (9.5, 16, 9.5), T["lamp"], mode="fit")


# ------------------------------------------------------------------ the base control panel: a desk 3 wide, three screens

def desk(sc, x0, x1, keys=True, stick=False):
    """A stretch of the desk from x0 to x1: a graphite cabinet, a frost-steel top, a keyboard."""
    T = TEX
    box(sc, (x0 + 0.5, 0, 4.5), (x1 - 0.5, 1, 5.5), T["cp_trim"], mode="fit")
    box(sc, (x0 + 0.5, 0, 5), (x1 - 0.5, 11, 15.5), T["graphite"])
    box(sc, (x0, 11, 2), (x1, 12.5, 15.5), T["cp_trim"])
    if keys:
        box(sc, (x0 + 2, 12.5, 3), (x1 - 2, 13.2, 9), T["keys"])
    if stick:
        cx = (x0 + x1) / 2
        box(sc, (cx + 3, 12.5, 4), (cx + 6, 13.5, 7), T["graphite"], mode="fit")
        box(sc, (cx + 4.1, 13.5, 5.1), (cx + 4.9, 17, 5.9), T["pole"], mode="fit")
        box(sc, (cx + 3.8, 17, 4.8), (cx + 5.2, 18.4, 6.2), T["fin"], mode="fit")


def monitor(sc, x0, lit=True):
    """A monitor on a stand over the desk, its screen facing north at z 9.9 (the renderer draws the bars on it)."""
    T = TEX
    box(sc, (x0 + 6, 12.5, 11.5), (x0 + 10, 14, 13.5), T["cp_trim"], mode="fit")
    box(sc, (x0 + 1.5, 14, 10), (x0 + 14.5, 28, 15), T["graphite"], mode="fit")
    box(sc, (x0 + 2.5, 15.5, 9.9), (x0 + 13.5, 26.5, 10), T["cp_screen"], faces=("north",), mode="fit")
    if lit:
        box(sc, (x0 + 2.5, 15.5, 9.85), (x0 + 13.5, 26.5, 9.85), T["cp_screen_glow"], faces=("north",), mode="fit", emissive=True)


def panel(sc, lit=True):
    """The formed panel: the desk across x 0..48 (the heart's centre at (24, 8)), three monitors, a beacon on the
    middle one, a cable tray behind."""
    T = TEX
    desk(sc, 0, 16)
    desk(sc, 16, 32, stick=True)
    desk(sc, 32, 48)
    for k in range(3):
        monitor(sc, k * 16, lit)
    box(sc, (22, 28, 11.5), (26, 30.5, 13.5), T["beacon"], mode="fit")
    box(sc, (0.5, 24, 15), (47.5, 25.5, 16), T["cp_trim"], mode="fit")


def _els(fn):
    sink = C.ModelSink()
    fn(sink)
    return sink.main


def cups_elements():
    """Four cups on a cross, around (0, 0, 0): a hub, thin arms, black cups (the renderer spins it with the wind)."""
    T = TEX

    def build(sc):
        octo(sc, "y", (0, 0), 0, 2.2, 2.4, T["band"], seg=2.2)
        box(sc, (-8, 1, -0.3), (8, 1.6, 0.3), T["band"], mode="fit")
        box(sc, (-0.3, 1, -8), (0.3, 1.6, 8), T["band"], mode="fit")
        for cx, cz in ((8, 0), (-8, 0), (0, 8), (0, -8)):
            box(sc, (cx - 1.5, 0, cz - 1.5), (cx + 1.5, 2.8, cz + 1.5), T["cup"], mode="fit")
    return _els(build)


def vane_elements():
    """The wind vane on its pivot at (0, 0, 0): an arrow along +x with a red fin at the tail."""
    T = TEX

    def build(sc):
        box(sc, (-0.4, -2, -0.4), (0.4, 1.5, 0.4), T["band"], mode="fit")
        box(sc, (-7, 0.4, -0.35), (6, 1.1, 0.35), T["pole"], mode="fit")
        box(sc, (5.2, -0.4, -0.3), (7.2, 1.6, 0.3), T["band"], mode="fit", rot=("z", 45, (6.2, 0.6, 0)))
        box(sc, (-7.5, -1.6, -0.2), (-3.5, 2.8, 0.2), T["fin"], mode="fit")
    return _els(build)


def block_model(elements, particle):
    """A loose block model from elements already in 0..16 block pixels, with the transforms of its item."""
    return C.item_model(C.model_json(elements, (0, 0, 0), 1.0, particle))


def _lowered(elements, dy):
    """Elements moved down by dy pixels: a part drawn over the block below, stored in its own block above it."""
    out = []
    for el in elements:
        e = dict(el, **{"from": [el["from"][0], el["from"][1] - dy, el["from"][2]],
                        "to": [el["to"][0], el["to"][1] - dy, el["to"][2]]})
        if el.get("rotation"):
            o = el["rotation"]["origin"]
            e["rotation"] = dict(el["rotation"], origin=[o[0], o[1] - dy, o[2]])
        out.append(e)
    return out


def loose_blocks():
    """Models of the weather station's loose blocks (what the player places before forming)."""
    T = TEX
    out = {}

    def mast(sc):
        box(sc, (6, 0, 6), (10, 16, 10), T["pole"], mode="fit")
        box(sc, (5.5, 7, 5.5), (10.5, 8.2, 10.5), T["band"], mode="fit")
        box(sc, (10, 11, 7.5), (12, 11.8, 8.5), T["band"], mode="fit")
    out["weather_mast"] = block_model(_els(mast), T["pole"])

    def anemometer(sc):
        box(sc, (6.5, 0, 6.5), (9.5, 6, 9.5), T["pole"], mode="fit")
        for el in cups_elements():
            sc.add({"elements": [dict(el, **{"from": [el["from"][0] + 8, el["from"][1] + 6, el["from"][2] + 8],
                                             "to": [el["to"][0] + 8, el["to"][1] + 6, el["to"][2] + 8]})]})
    out["anemometer"] = block_model(_els(anemometer), T["cup"])

    def shelter(sc):
        for lx, lz in ((2, 2), (12.8, 2), (2, 12.8), (12.8, 12.8)):
            box(sc, (lx, 0, lz), (lx + 1.2, 5, lz + 1.2), T["roof"], mode="fit")
        box(sc, (1.5, 5, 1.5), (14.5, 14, 14.5), {"side": T["louver"], "up": T["roof"], "down": T["roof"]}, mode="fit")
        box(sc, (1, 14, 1), (15, 15, 15), T["roof"], mode="fit")
    out["instrument_shelter"] = block_model(_els(shelter), T["roof"])

    def gauge(sc):
        box(sc, (7.2, 0, 7.2), (8.8, 7, 8.8), T["pole"], mode="fit")
        box(sc, (5.5, 7, 5.5), (10.5, 14, 10.5), T["pole"], mode="fit")
        box(sc, (4, 13, 4), (12, 14, 12), T["band"], mode="fit")
        box(sc, (5, 14, 5), (11, 15, 11), T["angle"], mode="fit")
    out["snow_gauge"] = block_model(_els(gauge), T["pole"])

    def heart(sc):
        console(sc, 0, 0, lit=False)
    out["weather_station"] = block_model(_els(heart), T["enamel"])

    def radio_heart(sc):
        radio_console(sc, 0, 0, lit=False)
    out["radio_station"] = block_model(_els(radio_heart), T["olive"])

    def foot(sc):
        footing(sc, 8, 8)
    out["mast_footing"] = block_model(_els(foot), T["concrete"])

    def guy(sc):
        anchor(sc, 8, 8, (0, -1))
    out["guy_anchor"] = block_model(_els(guy), T["concrete"])
    out["mast_section_red"] = block_model(_els(lambda sc: mast_section(sc, "red")), T["mast_red"])
    out["mast_section_white"] = block_model(_els(lambda sc: mast_section(sc, "white")), T["mast_white"])
    ant = block_model(_els(antenna), T["pole"])
    # the lamp glows by itself (NeoForge element light)
    for el in ant["elements"]:
        if any(f["texture"] == "#" + k for f in el["faces"].values() for k, v in ant["textures"].items() if v == T["lamp"]):
            el["shade"] = False
            el["neoforge_data"] = {"block_light": 15, "sky_light": 15}
    out["mast_antenna"] = ant
    out["panel_desk"] = block_model(_els(lambda sc: desk(sc, 0, 16)), T["graphite"])
    # the monitor stands on the desk below: its stand reaches down onto the desk top
    out["panel_screen"] = block_model(_lowered(_els(lambda sc: monitor(sc, 0, lit=False)), 16), T["graphite"])
    out["control_panel"] = block_model(_els(lambda sc: desk(sc, 0, 16, stick=True)), T["graphite"])
    return out


# ------------------------------------------------------------------ writing and previews

def write_models(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/models/block/station")
    os.makedirs(out, exist_ok=True)
    stats = {}
    for name, fn, offset, scale, particle in (("snow_melter", melter, MELTER_OFFSET, MELTER_SCALE, TEX["copper"]),
                                              ("weather_station", weather, WEATHER_OFFSET, WEATHER_SCALE, TEX["enamel"]),
                                              ("radio_station", radio, RADIO_OFFSET, RADIO_SCALE, TEX["olive"]),
                                              ("control_panel", panel, PANEL_OFFSET, PANEL_SCALE, TEX["graphite"])):
        sink = GameSink()
        fn(sink, lit=True)
        for suffix, elements in (("", sink.main), ("_glow", sink.glow)):
            model = C.model_json(elements, offset, scale, particle)
            with open(os.path.join(out, f"{name}{suffix}.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(model, fh, separators=(",", ":"))
                fh.write("\n")
            stats[name + suffix] = len(elements)
    for name, els in (("weather_cups", cups_elements()), ("weather_vane", vane_elements())):
        model = C.model_json(els, PART_OFFSET, 1.0, TEX["band"])
        with open(os.path.join(out, f"{name}.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(model, fh, separators=(",", ":"))
            fh.write("\n")
        stats[name] = len(els)
    blocks = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/models/block")
    for name, model in loose_blocks().items():
        with open(os.path.join(blocks, f"{name}.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(model, fh, separators=(",", ":"))
            fh.write("\n")
    return stats


def save_textures(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/block/station")
    os.makedirs(out, exist_ok=True)
    for key, img in C.IMAGES.items():
        if key.startswith(NS):
            img.save(os.path.join(out, key[len(NS):] + ".png"))


def preview(out_dir, what=("melter", "weather")):
    import furnace_preview as FP
    from model_render import Scene
    os.makedirs(out_dir, exist_ok=True)
    if "weather" in what:
        for tag, ambient, bg, yaw in (("night", (0.36, 0.42, 0.58), (17, 23, 38, 255), -34),
                                      ("day", (0.95, 0.97, 1.0), (170, 196, 226, 255), -34),
                                      ("back", (0.95, 0.97, 1.0), (170, 196, 226, 255), 146)):
            sc = Scene(C.resolver())
            C.ground(sc, -24, 80, -24, 64)
            weather(sc, lit=True, parts=True)
            img = sc.render(760, 900, yaw=yaw, pitch=20, scale=6.4, center=(24, 40, 16), ambient=ambient, background=bg)
            img = FP.bloom(img, sc.last_glow) if tag == "night" else img.convert("RGB")
            img.save(os.path.join(out_dir, f"weather_{tag}.png"))
    if "radio" in what:
        for tag, ambient, bg, yaw in (("night", (0.36, 0.42, 0.58), (17, 23, 38, 255), -34),
                                      ("day", (0.95, 0.97, 1.0), (170, 196, 226, 255), -34)):
            sc = Scene(C.resolver())
            C.ground(sc, -16, 128, -16, 96)
            radio(sc, lit=True)
            from model_render import translate
            for k in range(9):
                sub = Scene(sc.resolver)
                mast_section(sub, "red" if k % 2 == 0 else "white")
                for quads, emissive, tint in sub.items:
                    sc.items.append(([(q[0] + [48, 16 + 16 * k, 16], q[1], q[2], q[3], q[4]) for q in quads], emissive, tint))
            sub = Scene(sc.resolver)
            antenna(sub)
            for i, (quads, emissive, tint) in enumerate(sub.items):
                sc.items.append(([(q[0] + [48, 16 + 16 * 9, 16], q[1], q[2], q[3], q[4]) for q in quads], i == len(sub.items) - 1, tint))
            img = sc.render(760, 1000, yaw=yaw, pitch=16, scale=3.4, center=(56, 88, 40), ambient=ambient, background=bg)
            img = FP.bloom(img, sc.last_glow) if tag == "night" else img.convert("RGB")
            img.save(os.path.join(out_dir, f"radio_{tag}.png"))
    if "panel" in what:
        for tag, ambient, bg in (("night", (0.36, 0.42, 0.58), (17, 23, 38, 255)), ("day", (0.95, 0.97, 1.0), (170, 196, 226, 255))):
            sc = Scene(C.resolver())
            C.ground(sc, -16, 64, -24, 40)
            panel(sc, lit=True)
            img = sc.render(900, 620, yaw=-24, pitch=18, scale=11, center=(24, 16, 8), ambient=ambient, background=bg)
            img = FP.bloom(img, sc.last_glow) if tag == "night" else img.convert("RGB")
            img.save(os.path.join(out_dir, f"panel_{tag}.png"))
    if "melter" not in what:
        return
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
