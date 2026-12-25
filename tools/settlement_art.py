#!/usr/bin/env python3
"""Pixel art for the settlement furnace and the old-world ruins: block textures, the old map and the furnace GUI.

Usage: python tools/settlement_art.py [resources_dir] [--furnace]
Default resources_dir: mods/frost-escalation/src/main/resources. Without --furnace only the ruin blocks the mod
uses today are written. The loot items are drawn by item_art.py.
Deterministic (fixed seeds). 16x16 textures in a modern-vanilla style; the GUI is a 256x256 container sheet.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

from item_art import draw

T = 16


def rgb(*c):
    return np.array(c, dtype=np.float32)


def img(a):
    """float RGBA array (0..255) -> PIL image."""
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def blank(w=T, h=T):
    return np.zeros((h, w, 4), np.float32)


def solid(color, w=T, h=T):
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = color
    a[..., 3] = 255
    return a


def put(a, x, y, color, alpha=255):
    if 0 <= x < a.shape[1] and 0 <= y < a.shape[0]:
        a[y, x, :3] = color
        a[y, x, 3] = alpha


def rect(a, x0, y0, x1, y1, color, alpha=255):
    """Filled rectangle, inclusive corners."""
    a[y0:y1 + 1, x0:x1 + 1, :3] = color
    a[y0:y1 + 1, x0:x1 + 1, 3] = alpha


def jitter(a, rng, amount, mask=None):
    """Per-pixel brightness noise, the vanilla way of making flat colours feel like material."""
    n = (rng.random(a.shape[:2]) - 0.5) * 2 * amount
    if mask is not None:
        n *= mask
    a[..., :3] = np.clip(a[..., :3] * (1 + n[..., None]), 0, 255)


# ------------------------------------------------------------------ furnace blocks
FIRE = [rgb(255, 236, 150), rgb(255, 184, 72), rgb(236, 112, 36), rgb(170, 58, 22)]


def firebrick(rng_seed=3, soot=0.0):
    """Refractory brick: warm orange-brown bricks, dark mortar, a little scorching."""
    rng = np.random.default_rng(rng_seed)
    a = solid(rgb(60, 52, 50))
    tones = [rgb(156, 78, 48), rgb(172, 92, 56), rgb(140, 66, 42), rgb(164, 84, 50)]
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for col in range(-1, 3):
            x0 = col * 8 + off
            tone = tones[rng.integers(0, len(tones))]
            for y in range(y0, y0 + 3):
                for x in range(x0, x0 + 7):
                    if 0 <= x < T:
                        c = tone.copy()
                        if y == y0:
                            c = c * 1.12  # lit top edge of each brick
                        if x == x0 + 6 or y == y0 + 2:
                            c = c * 0.86
                        put(a, x, y, c)
    jitter(a, rng, 0.06)
    if soot:
        grad = np.linspace(soot, 0, T)[:, None]
        a[..., :3] *= (1 - grad[..., None] * 0.6)
    return a


def brass_casing(rng_seed=5):
    """Riveted brass panel with a bevelled edge and brushed rows."""
    rng = np.random.default_rng(rng_seed)
    base, mid, dark, hi = rgb(196, 146, 70), rgb(174, 124, 56), rgb(122, 82, 36), rgb(236, 196, 116)
    a = solid(base)
    for y in range(T):
        if y % 3 == 1:
            a[y, :, :3] = mid  # brushed rows
    rect(a, 0, 0, 15, 0, hi)
    rect(a, 0, 0, 0, 15, hi)
    rect(a, 0, 15, 15, 15, dark)
    rect(a, 15, 0, 15, 15, dark)
    rect(a, 1, 1, 14, 1, rgb(214, 170, 92))
    rect(a, 4, 4, 11, 11, mid)  # recessed centre plate
    rect(a, 4, 4, 11, 4, dark)
    rect(a, 4, 4, 4, 11, dark)
    rect(a, 4, 11, 11, 11, rgb(214, 170, 92))
    rect(a, 11, 4, 11, 11, rgb(214, 170, 92))
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        put(a, x, y, rgb(92, 60, 28))
        put(a, x - 1, y - 1, hi)
        put(a, x + 1, y + 1, dark)
    jitter(a, rng, 0.04)
    return a


def grate(lit=True, rng_seed=7):
    """Iron grate with the fire glowing behind the bars."""
    rng = np.random.default_rng(rng_seed)
    a = solid(rgb(46, 48, 54))
    if lit:
        for y in range(2, 14):
            for x in range(2, 14):
                v = (y - 2) / 11.0 + (rng.random() - 0.5) * 0.35
                put(a, x, y, FIRE[min(3, max(0, int(v * 4)))])
    else:
        rect(a, 2, 2, 13, 13, rgb(34, 30, 30))
        for _ in range(14):
            put(a, int(rng.integers(2, 14)), int(rng.integers(8, 14)), rgb(70, 62, 58))
    for x in (1, 4, 7, 10, 13):  # bars
        rect(a, x, 1, x + 1 if x < 13 else x, 14, rgb(64, 66, 74))
        rect(a, x, 1, x, 14, rgb(88, 90, 100))
    rect(a, 0, 0, 15, 1, rgb(78, 80, 90))
    rect(a, 0, 14, 15, 15, rgb(36, 38, 44))
    rect(a, 0, 0, 1, 15, rgb(70, 72, 82))
    rect(a, 14, 0, 15, 15, rgb(40, 42, 48))
    return a


def core_front(lit=True, rng_seed=9):
    """The furnace heart: brass frame, a round pressure gauge above a firebox door with a glowing slot."""
    a = brass_casing(rng_seed)
    # gauge: cream dial with a dark rim and one red needle
    for y in range(1, 8):
        for x in range(4, 12):
            d = math.hypot(x - 7.5, y - 4)
            if d < 2.6:
                put(a, x, y, rgb(236, 226, 200))
            elif d < 3.6:
                put(a, x, y, rgb(70, 52, 30))
    put(a, 8, 3, rgb(200, 40, 30))
    put(a, 9, 2, rgb(200, 40, 30))
    put(a, 7, 4, rgb(70, 52, 30))
    # firebox door
    rect(a, 2, 8, 13, 14, rgb(52, 54, 60))
    rect(a, 2, 8, 13, 8, rgb(86, 88, 98))
    rect(a, 2, 14, 13, 14, rgb(32, 34, 40))
    rect(a, 2, 8, 2, 14, rgb(76, 78, 88))
    for y, row in ((10, 1), (11, 2), (12, 3)):
        for x in range(4, 11):
            put(a, x, y, FIRE[min(3, row - 1 + (1 if x in (4, 10) else 0))] if lit else rgb(26, 24, 26))
    rect(a, 4, 9, 10, 9, rgb(30, 30, 34))
    put(a, 12, 11, rgb(226, 182, 104))
    put(a, 12, 12, rgb(122, 82, 36))
    return a


def chimney_side(rng_seed=11):
    """Dark iron flue with brass bands."""
    rng = np.random.default_rng(rng_seed)
    a = blank()
    for x in range(3, 13):
        shade = 0.7 + 0.5 * math.sin((x - 3) / 9 * math.pi)
        for y in range(T):
            put(a, x, y, rgb(62, 62, 70) * shade)
    for y in (2, 9):
        for x in range(2, 14):
            shade = 0.75 + 0.45 * math.sin((x - 2) / 11 * math.pi)
            put(a, x, y, rgb(196, 146, 70) * shade)
            put(a, x, y + 1, rgb(150, 104, 48) * shade)
    jitter(a, rng, 0.05, (a[..., 3] > 0).astype(np.float32))
    return a


def chimney_top():
    a = blank()
    for y in range(T):
        for x in range(T):
            d = math.hypot(x - 7.5, y - 7.5)
            if d < 5.2:
                put(a, x, y, rgb(18, 16, 18) if d < 3.6 else rgb(70, 70, 78))
            elif d < 6.4:
                put(a, x, y, rgb(196, 146, 70))
    return a


# ------------------------------------------------------------------ ruin blocks
# Drawn by hand and painted like the items, see item_art.py for the way a sprite is written. These blocks come as walls
# and rows, so that is how to judge them, in the game:
# - the middle of a plate is calm bare steel with a soft sheen; the rust comes out of the seams and from under the
#   rivets and runs down. Rust all over turns a wall into camouflage;
# - a pipe is bare steel or enamel with patches of rust. Brown bands from edge to edge read as planks;
# - a name with a number is one more look of the same block. The game picks one for every place, how often is up to
#   LOOKS in ruins_datagen.py, so the outer columns of the pipes have to fit each other.
RUIN_RAMPS = {
    "rust": "231314 3a201b 543024 693d2b 7b4a33 8d593c a4704c cf9f72",
    "fresh_rust": "271413 42231a 5f331f 754023 8a4e2b 9f6036 bb7b48 e2b07c",
    "sheet": "1f1d20 312e31 474143 5a5251 696160 766d6a 8b827c c9c0b5",
    "bare": "1d1b1e 2d2a2d 403b3c 544d4c 675f5c 7a716c 958b85 c9bfb4",
    "steel": "211f22 343033 4a4445 5f5756 716865 837a75 a09790 cfc6ba",
    "dark": "0d0a0c 151113 1e191b 2a2426 3a3333 4d4443 645957 85776f",
    "enamel": "141b1b 212d2d 30413f 415853 547067 698679 88a396 becfc2",
    "glass": "0b1211 101c19 172822 1f362d 2c4b3e 456b5a 7fa391 d5e8dc",
    "safe_paint": "0e1513 18231f 24332d 324840 435c51 567265 7b9786 b4c8ba",
    "red": "2b0a10 4f0f17 7f1a20 a82a28 c94236 e4664c ffad93 ffe2d3",
    "valve": "2b0a10 4a1118 74201f 98302a b8473a d2684f ee9c84 ffdccb",
    "frost": "26364a 3d5672 5c7c98 7fa3ba a3c5d4 c4dfe7 e0f1f4 f7fdfd",
    "bronze": "2b1a12 48301c 6b4a27 8f6a35 b08a49 cda968 e6cb91 f7e8c0",
}

RUINS = {
    "rusty_casing": ("sheet rust fresh_rust", """
666yfggggf666662
65ewxxwedxe55442
yw7e4w5x5555x7e2
f4cc4555f5555cc2
f5w555555555x552
65x5555555666552
6555555556665552
6555555566655562
6455555666555662
6455556665556652
g4555566655566x2
gx555666555665xd
gxw5666555565xxd
gw7e665555555x7d
gxccwx5555555ccd
ddddvvvddd222221
"""),
    "rusty_casing_2": ("sheet rust fresh_rust", """
66gfgggggf666662
6e5exxdxewx55442
657e55wxd5xx57e2
65ccx5wxe5w45cc2
65f5x5wxe5445552
65x554ww54455552
65x5545w44555662
f5w5544455566662
f5w5544455666552
f5x5555566665552
gx55555666655552
gx55556666555552
gx55556665555552
fw7e6655555557e2
g5cc65555555wcc2
dddvvd2222222221
"""),
    "rusty_casing_3": ("sheet rust fresh_rust", """
6666fgggggf66662
6544xeffexw55442
657e5wxx55x557e2
65cc5x5x55555cc2
6555555w55555552
65555555555666x2
65555555556665xd
6555555566665xed
645555566665xxed
645555666655wfed
6455566655xxffev
6555666555xwefev
6555665555wxfdev
6x7e55555xxef7ed
6xcc555xwxffdccc
22222dvvdddddddb
"""),
    "broken_plating": ("sheet rust fresh_rust dark", """
66ggfgggfggf6662
6xewxxeeffxw5442
6e7exx5xccw5x7e2
6xccw55dABB6xcc2
65wx555dABC65wx2
655w55dABCC655x2
65555dABCCC6w552
6555xdABgfff6552
f55xdABedddd7552
fx5xdABbbbbb6552
6xwdABCCCCC7655d
gfxdABCCC67x56xd
gw7dABC667x5x7ed
fxcc7667xxw5fccd
64xwxxwxx5x5wxxd
222ddvvddvvv2221
"""),
    "pipe_debris": ("enamel sheet fresh_rust steel rust valve frost", """
4444444vDEBDE244
66767666FHCFGu66
56666565FGCFFv56
55555554EFBEEx45
4454444xEEBEDw44
33333w3vDDADCv33
222222vuCCACBt22
1111111tBBABA111
eeeeeeeeexyeeeee
ggfgggggfxyxgggg
gfggggfgggyxgfgg
fffffffffffxffff
eeexeeeexeewxeee
ddwwxddwwxdwvddd
ccvvwvvvuvvcvvcc
bbbtuuututubbtbb
"""),
    "pipe_debris_2": ("enamel sheet fresh_rust steel rust valve frost", """
44444nnm44444444
677nm2m2ml666666
56n323m233l56566
55m322l223l55555
4nmmllpllkkj4444
33m211l112k13333
22l101k001k02222
111lk0k0kj011111
eeeeekjjeeDEBDEe
ggggfcccgfFHCFGw
gfggggggfgFGCFFx
fffxyffffxEFBEEw
eexyxweeexEEBEDv
ddwxwvdddwDDADCd
ccvwvccccvCCACBc
bbbuubbbbtBBABAb
"""),
    "pipe_debris_3": ("enamel sheet fresh_rust steel rust valve frost", """
4NNM4444MNNNM444
6ONNM66MNOON6666
56M6656M6MM66566
5555555555555555
444yx44444444444
33yxxw33w333yx33
222wv22xwv222wv2
11111L1vv1111L11
eeeeeMeeexxMeLee
ggfggNggyyxMgggg
gfgggLgfgyyLyggg
fffffKfffxwxffff
exweefeeeewweeee
dwxwddddcddvdddd
ccvvcccccccvcccc
bbbubbbbbbbbbbbb
"""),
    "pipe_debris_4": ("enamel sheet fresh_rust steel rust valve frost", """
4444444444yx4444
6776666666yx6766
5666656666x65666
5555555555555555
44yx444444444x44
3yxxw3333w33xw33
2wwv22222v2wwv22
11v1111111111v11
eeeeexwSaaabyeee
ggfggyxwSaaSzygg
gfggggywSaaaSzgg
ffffxyxSaaabSzxf
eeeexwSaaaMLxyee
dddddvSaLaNMSwdd
ccccvuSLMKMNLTcc
bbbbbtKLLKLMLKbb
"""),
    "dead_machine": ("enamel bare glass rust dark red bronze", """
................
.E6666666666DEF.
.6ccccccccccccD.
.6cxwwvvSvvvuf3.
.6cwwvvSSvSyvf3.
.6cwvvSSSSSyvf3.
.6cvSSSSSSyvvf3.
.6cvyySSSSyvuf3.
.6cvvvySyyvuuf3.
.6dfffffffffffC.
.65555555555553.
.65mk55NL55gd5D.
.D5kj55LK55db5E.
.FE555554555DEE.
.DED3C33333DCCB.
................
"""),
    "ruin_safe_front": ("safe_paint steel rust bronze dark red", """
f666666666666664
6555555555555552
6511111111111152
6516666666665152
6g1655nl55554152
6d165hgfe5hg4152
6516gbaabe5e4152
6516gaHFad5e4152
6516faFDad4d4152
6516ebaabc4c4152
6g165eddc4434152
6d16554445534152
65165EFED5554152
6w15444444443152
6vx6666666666u52
4uv222222222vu21
"""),
    "ruin_safe_front_open": ("safe_paint steel rust bronze dark", """
f666666666666664
6555555555555552
6511111111111152
65SSSSSSSSSSSS52
6gSTTTTTTTTTT152
6dSTTUUUUUUUU152
65STTUUUUUUUU252
6516666666666352
6512222222222252
65SSSSSSSSSSS152
6gSTTTTTTTTTT152
6dSTTUUUUUUUU252
65STTUUUUUUUU252
6w13333333333352
6vx6666666666u52
4uv222222222vu21
"""),
    "ruin_safe_side": ("safe_paint steel rust", """
6666666gf6666664
6555555555555552
65g5555555555g52
g5c3333333333c52
f553444554444652
6553444444444652
6553544444334652
6553444334445652
6553444445544652
6553455444444652
6553444443444652
6553334444455652
65g6666666666g52
6wc5555555555cv2
6vx4444444444wu2
4uv222222222vu21
"""),
    "ruin_safe_top": ("safe_paint steel", """
6666666gf6666664
6555555555555552
65g5555555555g52
g5c3333333333c52
f553444445544652
6553433444444652
6553444444444652
6553554443344652
6553444444445652
6553444554444652
6553444444433652
6553433444444652
65g6666666666g52
65c5555555555c52
6444444444444442
4222222222222221
"""),
}


def ruin_blocks():
    pics = {name: draw(name, ramps, rows, RUIN_RAMPS) for name, (ramps, rows) in RUINS.items()}
    machine = pics["rusty_casing"].copy()  # the machine is a panel set into the casing
    machine.alpha_composite(pics["dead_machine"])
    pics["dead_machine"] = machine
    return pics


# ------------------------------------------------------------------ items
def sprite(rows, palette):
    a = blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                put(a, x, y, palette[ch])
    return a


ITEM_PAL = {
    "p": rgb(222, 200, 150), "P": rgb(240, 224, 184), "m": rgb(176, 150, 104), "M": rgb(140, 112, 72),
    "x": rgb(200, 40, 30), "X": rgb(150, 24, 20),
}

ITEMS = {
    "old_map": [
        "................",
        "..PPPPPPPPPPPP..",
        "..PppppmpppppP..",
        "..PpMMmpppmmpP..",
        "..Ppp.pmMpppMP..",
        "..PpmppppmpMpP..",
        "..PpMpxpXpmppP..",
        "..PppppXxpppMP..",
        "..PpmMpxpXppmP..",
        "..PppMpppppMpP..",
        "..PpppmMMpppMP..",
        "..PmpppppmpppP..",
        "..PPPPPPPPPPPP..",
        "................",
        "................",
        "................",
    ],
}


def items():
    out = {}
    for name, rows in ITEMS.items():
        out[name] = sprite(rows, ITEM_PAL)
    return out


# ------------------------------------------------------------------ furnace GUI (176x186 on a 256x256 sheet)
GUI_W, GUI_H = 176, 186
# Layout shared with the menu/screen code (top-left corners of 18x18 slot frames, etc.)
LAYOUT = {
    "fuel_slots": [(25, 50), (43, 50), (61, 50)],
    "flame": (44, 30),           # 14x14, drawn from the sheet at FLAME_UV
    "gauge_center": (127, 45),   # radius 20
    "integrity_bar": (24, 76, 128, 6),
    "lamp": (160, 8),
    "title_plate": (44, 4, 88, 14),
    "player_inv": (7, 103),
    "hotbar": (7, 161),
}
FLAME_UV = (176, 0)
NEEDLE_COLOR = (200, 40, 30)


def furnace_gui():
    rng = np.random.default_rng(31)
    a = np.zeros((256, 256, 4), np.float32)
    brass, brass_d, brass_dd, brass_hi = rgb(196, 146, 70), rgb(160, 112, 50), rgb(110, 74, 34), rgb(240, 204, 128)
    panel, panel_d = rgb(52, 40, 32), rgb(38, 30, 24)

    def bevel(x0, y0, x1, y1, fill, light, dark, inset=False):
        rect(a, x0, y0, x1, y1, fill)
        tl, br = (dark, light) if inset else (light, dark)
        rect(a, x0, y0, x1, y0, tl)
        rect(a, x0, y0, x0, y1, tl)
        rect(a, x0, y1, x1, y1, br)
        rect(a, x1, y0, x1, y1, br)

    # brass frame of the machine part
    bevel(0, 0, GUI_W - 1, 94, brass, brass_hi, brass_dd)
    rect(a, 1, 1, GUI_W - 2, 1, rgb(220, 176, 98))
    for y in range(3, 93, 3):
        rect(a, 2, y, GUI_W - 3, y, brass_d)
    # dark machine panel
    bevel(6, 20, GUI_W - 7, 88, panel, panel_d, rgb(96, 74, 54), inset=True)
    noise = rng.random((69, GUI_W - 13))
    sub = a[21:88, 7:GUI_W - 7, :3]
    sub *= (0.94 + 0.12 * noise[:67, :sub.shape[1]])[..., None]
    # rivets along the frame
    for (x, y) in [(3, 3), (GUI_W - 4, 3), (3, 91), (GUI_W - 4, 91)] + [(x, 91) for x in range(20, GUI_W - 10, 22)] + [(3, y) for y in range(24, 90, 22)] + [(GUI_W - 4, y) for y in range(24, 90, 22)]:
        put(a, x, y, brass_dd)
        put(a, x - 1, y - 1, brass_hi)
        put(a, x + 1, y + 1, rgb(80, 52, 24))
    # title plate (text drawn by code)
    tx, ty, tw, th = LAYOUT["title_plate"]
    bevel(tx, ty, tx + tw - 1, ty + th - 1, rgb(220, 178, 100), brass_hi, brass_dd)
    rect(a, tx + 2, ty + th - 2, tx + tw - 3, ty + th - 2, rgb(186, 138, 66))
    # slot frames
    def slot(x, y):
        bevel(x, y, x + 17, y + 17, rgb(64, 52, 44), rgb(30, 24, 20), rgb(132, 104, 76), inset=True)
    for (x, y) in LAYOUT["fuel_slots"]:
        slot(x, y)
    # flame window above the middle slot (flame sprite drawn over it by code)
    fx, fy = LAYOUT["flame"]
    bevel(fx - 2, fy - 2, fx + 15, fy + 15, rgb(28, 22, 20), rgb(20, 16, 14), rgb(110, 84, 60), inset=True)
    # copper pipes from slots to the gauge
    pipe, pipe_hi, pipe_d = rgb(186, 98, 54), rgb(230, 146, 92), rgb(120, 60, 34)
    rect(a, 79, 57, 104, 59, pipe)
    rect(a, 79, 57, 104, 57, pipe_hi)
    rect(a, 79, 59, 104, 59, pipe_d)
    rect(a, 25, 70, 78, 72, pipe)
    rect(a, 25, 70, 78, 70, pipe_hi)
    rect(a, 25, 72, 78, 72, pipe_d)
    # gauge (needle drawn by code)
    cx, cy = LAYOUT["gauge_center"]
    for y in range(cy - 24, cy + 25):
        for x in range(cx - 24, cx + 25):
            d = math.hypot(x - cx, y - cy)
            if d <= 20.5:
                put(a, x, y, rgb(234, 224, 198) if d < 18.5 else rgb(204, 192, 160))
            elif d <= 23.5:
                ang = math.atan2(y - cy, x - cx)
                put(a, x, y, brass_hi if math.sin(ang) < -0.2 else (brass if math.sin(ang) < 0.5 else brass_dd))
    for k in range(9):  # ticks from 225deg to -45deg
        ang = math.radians(225 - k * 33.75)
        for r in range(15, 19 if k % 2 == 0 else 17):
            put(a, int(round(cx + math.cos(ang) * r)), int(round(cy - math.sin(ang) * r)), rgb(60, 44, 30))
    for k in range(7, 9):  # red zone
        ang = math.radians(225 - k * 33.75)
        for r in range(16, 19):
            for da in (-0.08, 0, 0.08):
                put(a, int(round(cx + math.cos(ang + da) * r)), int(round(cy - math.sin(ang + da) * r)), rgb(196, 46, 36))
    put(a, cx, cy, rgb(60, 44, 30))
    # integrity bar frame (fill drawn by code)
    bx, by, bw, bh = LAYOUT["integrity_bar"]
    bevel(bx - 1, by - 1, bx + bw, by + bh, rgb(26, 20, 18), rgb(20, 16, 14), rgb(132, 104, 76), inset=True)
    # status lamp housing
    lx, ly = LAYOUT["lamp"]
    for y in range(ly - 4, ly + 5):
        for x in range(lx - 4, lx + 5):
            d = math.hypot(x - lx, y - ly)
            if d < 3.2:
                put(a, x, y, rgb(40, 34, 30))
            elif d < 4.6:
                put(a, x, y, brass_dd)
    # player inventory plate, a lighter brass-and-iron inset
    bevel(0, 95, GUI_W - 1, GUI_H - 1, rgb(184, 172, 156), rgb(226, 216, 200), rgb(110, 100, 88))
    # a small decorative cog in the panel's lower right corner
    gx, gy = 158, 74
    for y in range(gy - 7, gy + 8):
        for x in range(gx - 7, gx + 8):
            d = math.hypot(x - gx, y - gy)
            ang = math.atan2(y - gy, x - gx)
            r = 5.2 + (1.3 if math.cos(ang * 8) > 0.3 else 0)
            if 2.0 < d < r:
                put(a, x, y, rgb(122, 86, 44) if y < gy else rgb(96, 66, 34))
    rect(a, 2, 96, GUI_W - 3, 97, rgb(196, 146, 70))
    px, py = LAYOUT["player_inv"]
    for row in range(3):
        for col in range(9):
            bevel(px + col * 18, py + row * 18, px + col * 18 + 17, py + row * 18 + 17, rgb(139, 139, 139), rgb(55, 55, 55), rgb(255, 255, 255), inset=True)
    hx, hy = LAYOUT["hotbar"]
    for col in range(9):
        bevel(hx + col * 18, hy, hx + col * 18 + 17, hy + 17, rgb(139, 139, 139), rgb(55, 55, 55), rgb(255, 255, 255), inset=True)
    # flame sprite, 14x14, at FLAME_UV
    ux, uy = FLAME_UV
    flame = [
        "......F.......",
        ".....FF.......",
        ".....FfF......",
        "....FffF..F...",
        "....FffoF.FF..",
        "...FffooF.Ff..",
        "..FffooooFffF.",
        "..FfooooooffF.",
        ".FfooxxoooofF.",
        ".FfoxxxxoooF..",
        ".FfoxxxxxofF..",
        "..FooxxxxoF...",
        "...FFooooF....",
        ".....FFFF.....",
    ]
    pal = {"F": rgb(255, 214, 110), "f": rgb(255, 176, 64), "o": rgb(240, 112, 36), "x": rgb(255, 244, 190)}
    for y, row in enumerate(flame):
        for x, ch in enumerate(row):
            if ch in pal:
                put(a, ux + x, uy + y, pal[ch])
    return a


# ------------------------------------------------------------------ output
def furnace_blocks():
    return {
        "firebrick": firebrick(),
        "firebrick_sooty": firebrick(4, soot=0.6),
        "brass_casing": brass_casing(),
        "hearth_grate": grate(True),
        "hearth_grate_cold": grate(False),
        "hearth_core_front": core_front(True),
        "hearth_core_front_cold": core_front(False),
        "hearth_chimney_side": chimney_side(),
        "hearth_chimney_top": chimney_top(),
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    furnace = "--furnace" in sys.argv
    root = args[0] if args else os.path.join("mods", "frost-escalation", "src", "main", "resources")
    tex = os.path.join(root, "assets", "frostescalation", "textures")
    os.makedirs(os.path.join(tex, "block"), exist_ok=True)
    for name, im in ruin_blocks().items():
        im.save(os.path.join(tex, "block", name + ".png"))
    if furnace:  # these wait for the settlement furnace, the mod does not use them yet
        for name, a in furnace_blocks().items():
            img(a).save(os.path.join(tex, "block", name + ".png"))
        os.makedirs(os.path.join(tex, "item"), exist_ok=True)
        for name, a in items().items():
            img(a).save(os.path.join(tex, "item", name + ".png"))
        os.makedirs(os.path.join(tex, "gui"), exist_ok=True)
        img(furnace_gui()).save(os.path.join(tex, "gui", "settlement_furnace.png"))
    print("wrote settlement textures under", tex)


if __name__ == "__main__":
    main()
