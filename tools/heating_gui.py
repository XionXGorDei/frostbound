#!/usr/bin/env python3
"""Window backgrounds of furnace II (boiler house) and furnace III (thaw reactor), in the style of the settlement
furnace window (furnace_art.gui): a brass frame, a dark panel, troughs for the bars, icons, button sprites.

Usage: python tools/heating_gui.py [repo_dir] -> textures/gui/boiler.png, textures/gui/reactor.png (256x256).
Everything that moves (fills, numbers, chips, the needle) is drawn by the screens (client/heating).
"""
import os
import sys

from PIL import Image, ImageDraw

BRASS, BRASS_ROW, HI, SH, LINE = "#C9963F", "#BE8C39", "#F0CF7E", "#7A5524", "#3B2614"
PANEL, P_DARK, P_LIGHT = "#2B2622", "#15110F", "#4E443B"
SLOT, SLOT_D, SLOT_L = "#1F1B18", "#15110F", "#57504A"
TROUGH_EDGE = "#3D352E"

FLAME = ["......o.......", ".....oo.......", ".....oyo......", "....oyyo..o...", "...oyyyoo.o...", "...oyywyooo...",
         "..oyywwyyoo...", "..oyywwwyyo...", ".oyyywwwyyo...", ".oyywwwwwyo...", ".oyywwwwyyo...", "..oyywwyyo....",
         "...oyyyyo.....", "....oooo......"]
DROP = ["...x...", "..xxx..", ".xxxxx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx.."]
BOLT = ["....xx", "...xx.", "..xx..", ".xxxx.", "...xx.", "..xx..", ".xx...", "xx...."]
FLAKE = ["..x.x..", "x..x..x", ".xxxxx.", "xxx.xxx", ".xxxxx.", "x..x..x", "..x.x.."]
GEAR = ["...aaa...", ".aaaaaaa.", ".aabbbaa.", "aab...baa", "aab...baa", "aab...baa", ".aabbbaa.", ".aaaaaaa.", "...aaa..."]


class Win:
    def __init__(self, w, h, panel):
        self.img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        d = self.d
        d.rectangle((0, 0, w - 1, h - 1), fill=BRASS)
        for y in range(2, h - 2, 3):
            d.line((2, y, w - 3, y), fill=BRASS_ROW)
        d.rectangle((0, 0, w - 1, h - 1), outline=LINE)
        d.line((1, 1, w - 2, 1), fill=HI)
        d.line((1, 1, 1, h - 2), fill=HI)
        d.line((1, h - 2, w - 2, h - 2), fill=SH)
        d.line((w - 2, 1, w - 2, h - 2), fill=SH)
        for (x, y) in ((3, 3), (w - 5, 3), (3, h - 5), (w - 5, h - 5)):
            d.point((x, y), fill=HI)
            d.point((x + 1, y + 1), fill=LINE)
        self.sprite(134, 4, GEAR, {"a": "#7A5524", "b": "#5C3E1A"})
        x0, y0, x1, y1 = panel
        self.bevel(x0, y0, x1, y1, PANEL, P_LIGHT, P_DARK, inset=True)

    def bevel(self, x0, y0, x1, y1, fill, light, dark, inset=False):
        d = self.d
        d.rectangle((x0, y0, x1, y1), fill=fill)
        tl, br = (dark, light) if inset else (light, dark)
        d.line((x0, y0, x1, y0), fill=tl)
        d.line((x0, y0, x0, y1), fill=tl)
        d.line((x0, y1, x1, y1), fill=br)
        d.line((x1, y0, x1, y1), fill=br)

    def slot(self, x, y):
        self.bevel(x, y, x + 17, y + 17, SLOT, SLOT_L, SLOT_D, inset=True)

    def trough(self, x, y, w, h):
        self.d.rectangle((x - 1, y - 1, x + w, y + h), fill=TROUGH_EDGE)
        self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=P_DARK)

    def sprite(self, x, y, rows, colours):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in colours:
                    self.d.point((x + i, y + j), fill=colours[ch])

    def dial(self, cx, cy, r):
        d = self.d
        d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=SH)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#E6DFC8")
        import math
        for k in range(9):
            a = math.radians(225 - k * 270 / 8)
            p0 = (cx + math.cos(a) * (r - 1), cy - math.sin(a) * (r - 1))
            p1 = (cx + math.cos(a) * (r - 3), cy - math.sin(a) * (r - 3))
            d.line((p0, p1), fill="#6E6652" if k < 7 else "#C9461C")

    def inventory(self, top):
        for row in range(3):
            for col in range(9):
                self.slot(7 + col * 18, top + row * 18)
        for col in range(9):
            self.slot(7 + col * 18, top + 58)

    def buttons(self, w, y0=208):
        for k, (fill, light, dark) in enumerate((("#D9B26A", "#F6DE9C", "#8A6326"), ("#E8C77E", "#FFF0B8", "#9A7230"),
                                                 ("#8A7A5E", "#A89878", "#5E5040"))):
            y = y0 + k * 13
            self.d.rectangle((0, y, w - 1, y + 12), fill=LINE)
            self.bevel(1, y + 1, w - 2, y + 11, fill, light, dark)

    def thermometer(self, x, y0, y1, lo=-30, hi=40, cold=10):
        d = self.d
        d.rectangle((x - 1, y0 - 1, x + 8, y1), fill=SH)
        d.rectangle((x, y0, x + 7, y1 - 1), fill=P_DARK)
        for t in range(lo, hi + 1, 10):
            yy = int(round(y1 - (t - lo) / (hi - lo) * (y1 - y0)))
            d.line((x - 4, yy, x - 3, yy), fill="#A89A88")
        cy = int(round(y1 - (cold - lo) / (hi - lo) * (y1 - y0)))
        d.line((x - 5, cy, x - 5, y1 - 1), fill="#7FC4F0")
        ty = int(round(y1 - (20 - lo) / (hi - lo) * (y1 - y0)))
        d.rectangle((x + 10, ty - 1, x + 12, ty + 1), fill=HI)


def boiler():
    w = Win(176, 206, (6, 16, 169, 109))
    w.sprite(10, 20, FLAME, {"o": "#C9461C", "y": "#F59A3A", "w": "#FFE08A"})
    for k in range(3):
        w.slot(8, 37 + k * 18)
    w.trough(28, 37, 4, 54)
    w.sprite(34, 28, DROP, {"x": "#C9A23A"})
    w.trough(34, 37, 6, 54)
    w.d.line((46, 48, 141, 48), fill=TROUGH_EDGE)
    # eight chips for the radiators on the main
    for k in range(8):
        x, y = 46 + (k % 4) * 24, 52 + (k // 4) * 18
        w.bevel(x, y, x + 21, y + 14, "#211C19", P_LIGHT, P_DARK, inset=True)
    w.dial(156, 32, 9)
    w.thermometer(151, 50, 105)
    w.inventory(123)
    w.buttons(96)
    return w.img


def reactor():
    w = Win(176, 110, (6, 16, 169, 103))
    w.sprite(9, 20, BOLT, {"x": "#F0C83C"})
    w.trough(9, 30, 7, 66)
    w.sprite(19, 21, FLAKE, {"x": "#8FD0F2"})
    w.trough(19, 30, 7, 66)
    w.trough(29, 30, 4, 66)
    w.d.line((40, 48, 141, 48), fill=TROUGH_EDGE)
    for k in range(24):
        x, y = 40 + (k % 8) * 13, 52 + (k // 8) * 11
        w.bevel(x, y, x + 11, y + 9, "#211C19", P_LIGHT, P_DARK, inset=True)
    w.dial(156, 32, 9)
    w.buttons(102)
    return w.img


HOUSE = ["....x....", "...xxx...", "..xxxxx..", ".xxxxxxx.", "xxxxxxxxx", ".x.....x.", ".x.xx..x.", ".x.xx..x.", ".xxxxxxx."]
SUN = ["x..x..x", ".x.x.x.", "..xxx..", "xxxxxxx", "..xxx..", ".x.x.x.", "x..x..x"]
SPROUT = ["..xx.xx", ".xxx.x.", "..x.x..", "...x...", "...x...", "..xxx..", ".xxxxx."]


def greenhouse():
    """Climate controller window, 176x114: the air big, four bars (closure, light, humidity, growth), a map of the beds."""
    w = Win(176, 114, (6, 16, 169, 109))
    for k, (spr, col) in enumerate(((HOUSE, "#C9B9A0"), (SUN, "#F2D04A"), (DROP, "#5AA6E8"), (SPROUT, "#9CD67A"))):
        y = 44 + k * 12
        w.sprite(10, y, spr, {"x": col})
        w.trough(22, y + 3, 62, 4)
    w.bevel(90, 20, 139, 96, "#1B1714", P_LIGHT, P_DARK, inset=True)
    w.thermometer(152, 21, 105)
    w.buttons(52)
    return w.img


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/gui")
    os.makedirs(out, exist_ok=True)
    boiler().save(os.path.join(out, "boiler.png"))
    reactor().save(os.path.join(out, "reactor.png"))
    greenhouse().save(os.path.join(out, "greenhouse.png"))


if __name__ == "__main__":
    main()
