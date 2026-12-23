#!/usr/bin/env python3
"""Pixel art for the settlement furnace and the old-world ruins: block textures, loot items and the furnace GUI.

Usage: python tools/settlement_art.py [resources_dir] [--furnace]
Default resources_dir: mods/frost-escalation/src/main/resources. Without --furnace only the ruin textures the mod
uses today are written.
Deterministic (fixed seeds). 16x16 textures in a modern-vanilla style; the GUI is a 256x256 container sheet.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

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
RUST = [rgb(186, 104, 52), rgb(160, 84, 42), rgb(128, 64, 34), rgb(92, 46, 26)]
PAINT = [rgb(92, 112, 116), rgb(76, 94, 98)]


def rusty_casing(rng_seed=21):
    """Riveted steel sheets gone to rust: two plates with a seam, rivet rows, rust running down from the rivets,
    a few scraps of old teal paint. Calm enough to tile across a wall."""
    rng = np.random.default_rng(rng_seed)
    a = solid(RUST[1])
    for y in range(T):
        for x in range(T):
            n = rng.random()
            c = RUST[0] if n > 0.86 else RUST[2] if n < 0.16 else RUST[1]
            put(a, x, y, c)
    for (x0, y0, w, h) in ((1, 2, 4, 3), (10, 9, 4, 4), (6, 12, 3, 2)):  # old paint left in patches
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if rng.random() < 0.7:
                    put(a, x, y, PAINT[(x + y) % 2])
    rect(a, 0, 7, 15, 7, rgb(84, 42, 26))  # plate seam
    rect(a, 0, 8, 15, 8, rgb(170, 100, 58))
    rect(a, 0, 0, 15, 0, rgb(172, 102, 60))
    rect(a, 0, 15, 15, 15, rgb(80, 40, 24))
    for y0 in (2, 10):  # rivet rows with rust running down from them
        for x in (2, 6, 10, 14):
            put(a, x, y0, rgb(66, 36, 24))
            put(a, x - 1, y0 - 1, rgb(214, 140, 84))
            for dy in range(1, int(rng.integers(2, 5))):
                if y0 + dy < 15 and y0 + dy != 7:
                    put(a, x, y0 + dy, RUST[3] if dy == 1 else RUST[2])
    return a


def broken_plating(rng_seed=23):
    """Torn sheet metal with dark holes punched through."""
    rng = np.random.default_rng(rng_seed)
    a = rusty_casing(rng_seed + 1)
    for (cx, cy, r) in ((5, 6, 2.6), (11, 11, 2.1), (11, 3, 1.3)):
        for y in range(T):
            for x in range(T):
                d = math.hypot(x - cx, y - cy) + (rng.random() - 0.5) * 0.9
                if d < r:
                    put(a, x, y, rgb(20, 14, 12))
                elif d < r + 1:
                    put(a, x, y, rgb(214, 140, 78))
    return a


def pipe_debris(rng_seed=25):
    """Two corroded pipes with a flange, packed in ice."""
    rng = np.random.default_rng(rng_seed)
    a = solid(rgb(176, 206, 232))
    jitter(a, rng, 0.05)
    for (y0, h) in ((1, 6), (9, 6)):
        for y in range(y0, y0 + h):
            shade = 0.65 + 0.55 * math.sin((y - y0) / (h - 1) * math.pi)
            for x in range(T):
                put(a, x, y, RUST[1] * shade if (x + y) % 5 else RUST[2] * shade)
        fx = int(rng.integers(5, 11))
        rect(a, fx, y0 - 1, fx + 1, y0 + h, rgb(110, 116, 122))
        rect(a, fx, y0 - 1, fx, y0 + h, rgb(150, 156, 164))
    return a


def dead_machine(rng_seed=27):
    """A machine face: cracked dial, dead lamp, stuck switches."""
    a = rusty_casing(rng_seed)
    rect(a, 2, 2, 13, 13, rgb(70, 76, 80))
    rect(a, 2, 2, 13, 2, rgb(96, 104, 108))
    rect(a, 2, 13, 13, 13, rgb(48, 52, 56))
    for y in range(3, 9):
        for x in range(3, 9):
            if math.hypot(x - 5.5, y - 5.5) < 2.9:
                put(a, x, y, rgb(222, 214, 190))
    for (x, y) in ((5, 5), (6, 4), (7, 3)):
        put(a, x, y, rgb(40, 30, 26))
    put(a, 4, 7, rgb(120, 116, 104))
    put(a, 3, 6, rgb(120, 116, 104))  # crack
    rect(a, 10, 4, 11, 5, rgb(96, 30, 26))  # dead lamp
    for i, x in enumerate((3, 6, 9)):
        rect(a, x, 10, x + 1, 11, rgb(40, 42, 46))
        put(a, x, 10 if i % 2 else 11, rgb(170, 170, 176))
    return a


SAFE = [rgb(78, 92, 84), rgb(64, 76, 70), rgb(50, 60, 56), rgb(36, 44, 42)]  # old army-green paint


def safe_body(rng_seed=31):
    """Worn green paint over steel: scuffed edges show bare metal, rust creeps from the bottom."""
    rng = np.random.default_rng(rng_seed)
    a = solid(SAFE[1])
    noise = rng.random((T, T))
    for y in range(T):
        for x in range(T):
            n = noise[y, x]
            put(a, x, y, SAFE[0] if n > 0.82 else SAFE[2] if n < 0.12 else SAFE[1])
    for y in range(11, 16):  # rust from the floor up
        for x in range(T):
            if rng.random() < (y - 10) / 7:
                put(a, x, y, RUST[1] if rng.random() < 0.6 else RUST[2])
    for x in range(T):  # bevelled edges, paint worn through to steel
        put(a, x, 0, rgb(138, 146, 150) if rng.random() < 0.5 else SAFE[0])
        put(a, x, 15, SAFE[3])
    for y in range(T):
        put(a, 0, y, rgb(120, 128, 132) if rng.random() < 0.35 else SAFE[0])
        put(a, 15, y, SAFE[3])
    return a


def safe_side(rng_seed=33):
    a = safe_body(rng_seed)
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13), (7, 2), (7, 13)):
        put(a, x, y, rgb(36, 40, 40))
        put(a, x, y - 1, rgb(150, 158, 160))
    return a


def safe_top(rng_seed=35):
    a = safe_body(rng_seed)
    rect(a, 3, 3, 12, 12, SAFE[2])
    rect(a, 4, 4, 11, 11, SAFE[1])
    return a


def safe_front(rng_seed=37):
    """Door with a combination dial, a lever handle and a brass maker's plate."""
    a = safe_body(rng_seed)
    rect(a, 2, 2, 13, 13, SAFE[3])  # door seam
    rect(a, 3, 3, 12, 12, SAFE[1])
    for y in range(3, 13):
        put(a, 3, y, SAFE[0])
    for y in range(4, 11):  # dial
        for x in range(4, 11):
            d = math.hypot(x - 7, y - 7)
            if d < 3.2:
                put(a, x, y, rgb(196, 200, 204) if d < 2.2 else rgb(110, 116, 120))
    for (x, y) in ((7, 4), (10, 7), (7, 10), (4, 7)):
        put(a, x, y, rgb(40, 42, 44))
    put(a, 7, 7, rgb(60, 62, 64))
    put(a, 7, 6, rgb(200, 40, 30))
    rect(a, 10, 9, 11, 12, rgb(150, 156, 160))  # handle
    rect(a, 11, 9, 11, 12, rgb(96, 102, 106))
    rect(a, 5, 12, 9, 12, rgb(196, 160, 80))  # brass plate
    put(a, 6, 12, rgb(150, 116, 52))
    put(a, 8, 12, rgb(150, 116, 52))
    return a


def safe_front_open(rng_seed=39):
    """Door gone: a dark box with an empty shelf."""
    a = safe_body(rng_seed)
    rect(a, 2, 2, 13, 13, rgb(22, 24, 24))
    rect(a, 3, 3, 12, 12, rgb(30, 33, 33))
    rect(a, 3, 8, 12, 8, rgb(70, 76, 74))
    rect(a, 3, 9, 12, 9, rgb(16, 18, 18))
    for y in range(2, 14):
        put(a, 2, y, rgb(92, 98, 100))
    return a


# ------------------------------------------------------------------ items
def sprite(rows, palette):
    a = blank()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                put(a, x, y, palette[ch])
    return a


ITEM_PAL = {
    "k": rgb(36, 28, 24), "K": rgb(58, 46, 40),
    "r": RUST[0], "R": RUST[1], "d": RUST[2], "D": RUST[3],
    "s": rgb(150, 154, 160), "S": rgb(196, 200, 206), "t": rgb(104, 108, 116), "T": rgb(70, 74, 82),
    "c": rgb(226, 132, 72), "C": rgb(250, 176, 112), "e": rgb(170, 88, 48), "E": rgb(120, 58, 32),
    "g": rgb(56, 128, 76), "G": rgb(80, 164, 98), "h": rgb(36, 90, 54), "y": rgb(232, 196, 96), "Y": rgb(250, 230, 150),
    "b": rgb(196, 146, 70), "B": rgb(236, 196, 116), "n": rgb(122, 82, 36),
    "w": rgb(236, 244, 252), "W": rgb(255, 255, 255), "q": rgb(170, 214, 240), "Q": rgb(120, 176, 220),
    "f": rgb(255, 184, 72), "F": rgb(255, 236, 150), "o": rgb(236, 112, 36),
    "p": rgb(222, 200, 150), "P": rgb(240, 224, 184), "m": rgb(176, 150, 104), "M": rgb(140, 112, 72),
    "x": rgb(200, 40, 30), "X": rgb(150, 24, 20),
}

ITEMS = {
    "scrap_metal": [
        "................",
        "................",
        "......SS........",
        ".....SsstR......",
        "....Sstr.Rd.....",
        "...SsRrd..d.SS..",
        "..Ssrd.....SsstR",
        ".SsRdd....SsRrdD",
        ".StRrd...SstRd..",
        "..TtdD..StrRdD..",
        "...TT..Ttrd.D...",
        "..SSs.TtdD......",
        ".SsstTtdD.......",
        ".TttdddD........",
        "..TDDD..........",
        "................",
    ],
    "rusty_gear": [
        "................",
        "......rr........",
        "...rr.rR..rr....",
        "...rRrRRrrRd....",
        "....RRddRRd.....",
        "..rrRd..dRRrr...",
        "..rRRd...dRRd...",
        "...RR.....RR....",
        "...RR.....Rd....",
        "..rRRd...dRdD...",
        "..rRRdd.ddRdD...",
        "....RRddddD.....",
        "...rRdRddRdD....",
        "...rd.dD..dD....",
        "......dD........",
        "................",
    ],
    "copper_wire": [
        "................",
        "................",
        "....CCCCCC......",
        "...CceeeecC.....",
        "..Cce....ecC....",
        "..ce.CCCC.ec....",
        ".Cc.Cce.cC.cE...",
        ".ce.ce..ec.eE...",
        ".ce.ce..ec.eE...",
        ".Ce.CcEEcE.eE...",
        "..ce.EEEE.eE..C.",
        "..Ece....eE..Cc.",
        "...EeeeeeeE.Cc..",
        "....EEEEEE.CcE..",
        "..........cE....",
        "................",
    ],
    "old_circuit": [
        "................",
        "................",
        ".hhhhhhhhhhhhhh.",
        ".hGGGgggGGGgggh.",
        ".hGkkkGyyyGKKgh.",
        ".hGkKkGgggGkkgh.",
        ".hgyyyyyGgyyygh.",
        ".hgggGgyGgggGgh.",
        ".hGkkGgyGkkkGkh.",
        ".hGkKGgyykKkg.h.",
        ".hgggyyGgggg.hh.",
        ".hGGgyGGGgg.h...",
        ".hhhhhhhhh.h....",
        "................",
        "................",
        "................",
    ],
    "thermal_element": [
        "................",
        "......BBBB......",
        ".....BbnnbB.....",
        "......qqqq......",
        ".....qwofowq....",
        ".....qfoFofq....",
        ".....qwofowq....",
        ".....qfoFofq....",
        ".....qwofowq....",
        ".....qfoFofq....",
        ".....qwofowq....",
        ".....QqqqqqQ....",
        "......BbbbB.....",
        ".....BbnnnbB....",
        "......nnnnn.....",
        "................",
    ],
    "crowbar": [
        "................",
        "..........TTSS..",
        ".........TSSTTS.",
        ".........T...TS.",
        ".............TS.",
        "............TSS.",
        "...........TSS..",
        "..........TSS...",
        ".........TSS....",
        "........TSS.....",
        ".......XXS......",
        "......XxX.......",
        ".....XxX........",
        "....XxX.........",
        "...XxX..........",
        "...TT...........",
    ],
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
    "firebrick_item": [
        "................",
        "................",
        "................",
        "................",
        "....kkkkkkkkkk..",
        "...kCCCCCCCCCck.",
        "..kCCCCCCCCCcek.",
        ".kkkkkkkkkkkkEk.",
        ".kccccccccccbEk.",
        ".kccecccccccbEk.",
        ".kcccccccceccEk.",
        ".keeeeeeeeeeeE..",
        ".kkkkkkkkkkkkk..",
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
def blocks():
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
        "rusty_casing": rusty_casing(),
        "broken_plating": broken_plating(),
        "pipe_debris": pipe_debris(),
        "dead_machine": dead_machine(),
        "ruin_safe_front": safe_front(),
        "ruin_safe_front_open": safe_front_open(),
        "ruin_safe_side": safe_side(),
        "ruin_safe_top": safe_top(),
    }


# What the mod uses today; the furnace textures wait for the settlement furnace (--furnace writes them too).
RUIN_BLOCKS = {"rusty_casing", "broken_plating", "pipe_debris", "dead_machine",
               "ruin_safe_front", "ruin_safe_front_open", "ruin_safe_side", "ruin_safe_top"}
RUIN_ITEMS = {"scrap_metal": "scrap_metal", "rusty_gear": "rusty_gear", "copper_wire": "copper_wire",
              "old_circuit": "old_circuit", "thermal_element": "thermal_element", "crowbar": "crowbar",
              "firebrick_item": "firebrick"}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    furnace = "--furnace" in sys.argv
    root = args[0] if args else os.path.join("mods", "frost-escalation", "src", "main", "resources")
    tex = os.path.join(root, "assets", "frostescalation", "textures")
    os.makedirs(os.path.join(tex, "block"), exist_ok=True)
    os.makedirs(os.path.join(tex, "item"), exist_ok=True)
    for name, a in blocks().items():
        if furnace or name in RUIN_BLOCKS:
            img(a).save(os.path.join(tex, "block", name + ".png"))
    for name, a in items().items():
        if furnace or name in RUIN_ITEMS:
            img(a).save(os.path.join(tex, "item", RUIN_ITEMS.get(name, name) + ".png"))
    if furnace:
        os.makedirs(os.path.join(tex, "gui"), exist_ok=True)
        img(furnace_gui()).save(os.path.join(tex, "gui", "settlement_furnace.png"))
    print("wrote settlement textures under", tex)


if __name__ == "__main__":
    main()
