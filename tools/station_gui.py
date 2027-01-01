#!/usr/bin/env python3
"""Window backgrounds of the station machines, in the style of the furnace windows (tools/heating_gui.py: brass frame,
dark panel) but illustrated: the machine itself is drawn in the middle of its window, and the screen fills its
parts (snow in the bowl, water behind the glass, fire in the door) from the machine's state.

Usage: python tools/station_gui.py [repo_dir] [--preview out_dir] -> textures/gui/snow_melter.png (256x256).
Coordinates of everything the screen fills are the constants at the top of each function; the screens
(client/station) repeat them.
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heating_gui as G  # noqa: E402

# copper, firebrick, iron, glass: tones dark to light
CU = ["#451a1a", "#6e2b22", "#9a422b", "#c4603a", "#e48858", "#f8b484"]
BRICK = ["#3a2620", "#5e4133", "#8d6d54", "#af8f6e", "#ccad89"]
IRON = ["#141519", "#1d1f25", "#282b33", "#353943", "#454a56", "#5b6170", "#7a8191"]
GLASS = ["#0f1f2e", "#16324f", "#1f4466"]
MORTAR = "#4a3a30"

CLOUD = ["..xxx....", ".xxxxx.x.", "xxxxxxxxx", ".xxxxxxx.", "..x.x.x..", ".x.x.x...", "..x.x.x.."]
HOUSE = ["...xx...", "..xxxx..", ".xxxxxx.", "xxxxxxxx", ".x....x.", ".x.xx.x.", ".x.xx.x.", ".xxxxxx."]
ARROW_R = ["x....", "xx...", "xxx..", "xxxx.", "xxx..", "xx...", "x...."]
ARROW_D = ["xxxxxxx", ".xxxxx.", "..xxx..", "...x..."]


def melter():
    """Snow melter: 176 x 166 with the player's inventory; the melter drawn in the middle (x 58..118, y 16..76)."""
    w = G.Win(176, 166, (6, 15, 169, 79))
    d = w.d
    # -- the bowl (trapezoid, iron), its inside dark: the screen fills snow from y 25 up to y 18
    d.polygon([(58, 16), (117, 16), (112, 26), (63, 26)], fill=IRON[1])
    d.line((58, 16, 117, 16), fill=IRON[6])
    d.line((58, 16, 63, 26), fill=IRON[4])
    d.line((117, 16, 112, 26), fill=IRON[2])
    d.polygon([(61, 18), (114, 18), (110, 25), (65, 25)], fill="#0c0d10")
    # -- collar
    d.rectangle((61, 26, 114, 27), fill=IRON[5])
    d.line((61, 28, 114, 28), fill=IRON[2])
    # -- the copper vat with two iron hoops and a window; the screen fills water in the window (x 80..95, y 33..52)
    d.rectangle((63, 29, 112, 56), fill=CU[3])
    d.rectangle((63, 29, 65, 56), fill=CU[4])
    d.rectangle((110, 29, 112, 56), fill=CU[2])
    for y in (33, 46):
        d.rectangle((62, y, 113, y + 2), fill=IRON[3])
        d.line((62, y, 113, y), fill=IRON[5])
        d.line((62, y + 2, 113, y + 2), fill=IRON[1])
    for x in range(67, 110, 6):
        for y in (30, 43, 53):
            d.point((x, y), fill=CU[5])
            d.point((x + 1, y + 1), fill=CU[1])
    d.rectangle((78, 31, 97, 54), fill="#7a5524")
    d.rectangle((79, 32, 96, 53), fill="#c9963f")
    d.rectangle((80, 33, 95, 52), fill=GLASS[0])
    d.line((81, 34, 81, 51), fill=GLASS[2])
    # gauge on the vat
    d.ellipse((101, 36, 108, 43), fill="#7a5524")
    d.ellipse((102, 37, 107, 42), fill="#e6dfc8")
    d.line((104, 40, 106, 38), fill="#c9461c")
    # outlet pipe from the vat to the bucket slots
    d.rectangle((113, 48, 124, 51), fill=CU[3])
    d.line((113, 48, 124, 48), fill=CU[5])
    d.line((113, 51, 124, 51), fill=CU[1])
    d.rectangle((121, 44, 125, 47), fill="#a8341c")
    d.line((121, 44, 125, 44), fill="#e0573a")
    # -- the firebox: bricks and a door; the screen draws the fire in the door (x 83..92, y 64..71)
    d.rectangle((58, 57, 117, 76), fill=MORTAR)
    for row, y in enumerate(range(57, 77, 5)):
        off = 0 if row % 2 == 0 else 6
        for x in range(58 - off, 118, 12):
            x0, x1 = max(58, x + 1), min(117, x + 11)
            if x1 > x0:
                d.rectangle((x0, y + 1, x1, y + 4), fill=BRICK[3])
                d.line((x0, y + 1, x1, y + 1), fill=BRICK[4])
    d.rectangle((57, 56, 118, 57), fill=IRON[4])
    d.rectangle((80, 61, 95, 74), fill=IRON[1])
    d.rectangle((81, 62, 94, 73), fill=IRON[3])
    d.rectangle((83, 64, 92, 71), fill="#0c0d10")
    for y in (66, 69):
        d.line((83, y, 92, y), fill=IRON[2])
    d.point((93, 67), fill="#f5d06d")
    # -- slots: snow (left of the bowl), fuel (left of the door), buckets (right of the vat)
    w.slot(35, 18)
    w.sprite(54, 23, ARROW_R, {"x": "#8e877c"})
    w.slot(35, 58)
    w.sprite(54, 63, ARROW_R, {"x": "#8e877c"})
    w.slot(127, 21)
    w.sprite(133, 41, ARROW_D, {"x": "#8e877c"})
    w.slot(127, 53)
    # -- icons: snow from the sky (lit by the screen when it catches snow), warmth of the room, flame for the fuel
    w.sprite(15, 21, CLOUD, {"x": "#4e5766"})
    w.sprite(16, 39, HOUSE, {"x": "#4e5766"})
    w.sprite(15, 60, G.FLAME, {"o": "#5a3a2a", "y": "#6e4a34", "w": "#7e5a40"})
    # -- thermometer of the vat: -30 .. +70 C
    w.thermometer(157, 18, 75, lo=-30, hi=70, cold=0)
    w.inventory(83)
    return w.img


MOON = ["..xxx..", ".xxx...", "xxx....", "xxx....", "xxx....", ".xxx...", "..xxx.."]
WIND = ["xxxxxx..", "......x.", "xxxxx.x.", ".....x..", "xxxxxxx.", ".......x", "xxxxx..x", "......x."]


def weather():
    """Weather station: 176 x 124, no inventory. A strip of the coming 24 hours (x 16..159, y 19..29: 6 px an hour),
    the air as a curve under it (x 16..159, y 36..89), now and the countdowns at the bottom (y 95..118)."""
    w = G.Win(176, 124, (6, 15, 169, 119))
    d = w.d
    w.trough(16, 19, 144, 11)
    for h in range(0, 25, 6):
        x = 16 + h * 6
        d.line((x, 31, x, 33), fill="#8e877c")
    w.trough(16, 36, 144, 54)
    # bottom: compass for the wind, the snowflake and the moon of the countdowns
    d.ellipse((96, 96, 118, 118), fill="#15110f", outline="#3d352e")
    for a, (dx, dy) in ((0, (0, -9)), (1, (9, 0)), (2, (0, 9)), (3, (-9, 0))):
        d.point((107 + dx, 107 + dy), fill="#8e877c")
    d.point((107, 98), fill="#c9461c")
    w.sprite(124, 98, G.FLAKE, {"x": "#8fd0f2"})
    w.sprite(124, 110, MOON, {"x": "#c9a0f0"})
    return w.img


ANTENNA = ["...x...", "x..x..x", ".x.x.x.", "..xxx..", "...x...", "...x...", "..x.x..", ".x...x."]


def radio():
    """Radio station: 176 x 124, no inventory. A round radar scope (centre (52, 64), radius 40), an info box
    (x 100..168, y 18..56) and three buttons (x 100..167, y 62 / 78 / 94, 68 x 13; sprites at v 130 / 143 / 156)."""
    w = G.Win(176, 124, (6, 15, 169, 119))
    d = w.d
    cx, cy, r = 52, 64, 40
    d.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill="#5C3E1A")
    d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill="#C9963F")
    d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill="#15110F")
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#0B1F14")
    for rr, col in ((27, "#1E4A30"), (13, "#1E4A30")):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline="#2F6A45")
    d.line((cx - r + 2, cy, cx + r - 2, cy), fill="#173A26")
    d.line((cx, cy - r + 2, cx, cy + r - 2), fill="#173A26")
    d.point((cx, cy - r - 2), fill="#F0CF7E")
    w.sprite(cx - 3, cy - 3, ["..x..", "..x..", "xxxxx", "..x..", "..x.."], {"x": "#4FA070"})
    w.bevel(100, 18, 167, 56, "#1A1614", G.P_LIGHT, G.P_DARK, inset=True)
    w.sprite(103, 21, ANTENNA, {"x": "#8E877C"})
    for y in (62, 78, 94):
        d.rectangle((100, y, 167, y + 12), fill=G.LINE)
    w.buttons(68, 130)
    return w.img


def panel():
    """Base control panel: 206 x 158, no inventory. Four tabs (x 8 + 18k, y 17, 16 x 12), an energy trough
    (x 138..197, y 20..25), the list (x 8..190, y 31..150, rows of 12) and a scroll trough (x 193..198)."""
    w = G.Win(206, 158, (6, 15, 199, 153))
    d = w.d
    for k in range(4):
        x = 8 + 18 * k
        w.bevel(x, 17, x + 15, 28, "#211C19", G.P_LIGHT, G.P_DARK, inset=True)
    w.trough(138, 20, 60, 6)
    w.bevel(8, 31, 190, 150, "#1A1614", G.P_LIGHT, G.P_DARK, inset=True)
    for y in range(31 + 12, 150, 12):
        d.line((9, y, 189, y), fill="#221D1A")
    w.trough(193, 31, 5, 119)
    return w.img


def preview(img, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    img.crop((0, 0, 176, 166)).resize((176 * 3, 166 * 3), Image.NEAREST).save(os.path.join(out_dir, name + "_x3.png"))


def main():
    args = sys.argv[1:]
    out = None
    if "--preview" in args:
        i = args.index("--preview")
        out = args[i + 1]
        del args[i:i + 2]
    repo = args[0] if args else os.path.dirname(HERE)
    gui = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/gui")
    os.makedirs(gui, exist_ok=True)
    for name, fn in (("snow_melter", melter), ("weather_station", weather), ("radio_station", radio), ("control_panel", panel)):
        img = fn()
        img.save(os.path.join(gui, f"{name}.png"))
        if out:
            preview(img, out, name)
    print("ok")


if __name__ == "__main__":
    main()
