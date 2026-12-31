#!/usr/bin/env python3
"""Изгнанник (Exile): a hog-faced wanderer driven out of a frozen bastion, trading what it carries for gold.

Hunched under a heavy white fur coat and hood, a frost-bitten snout with tusks and drooping ears, short thick legs in
fur boots, a walking staff topped with a gold charm in one hand, a warm lantern on the belt (the only warm light you
meet in the Underfrost) and a bundle on the back. Two blocks tall.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("exile", 128, 128, bounds=(2, 3))
root = m.bone("rig_root", None, [0, 0, 0])

leg_l = m.bone("leg_l", "rig_root", [2.5, 10, 0])
leg_l.cube("thigh_l", [0.5, 4, -2], [4.5, 10, 2], "pants")
leg_l.cube("boot_l", [0, 0, -2.5], [5, 4, 2.5], "fur_d")
m.mirror_bone(leg_l)

body = m.bone("body", "rig_root", [0, 10, 0], rot=[12, 0, 0])
body.cube("torso", [-5, 10, -3], [5, 22, 3], "coat")
body.cube("coat_hem", [-5.5, 8, -3.5], [5.5, 12, 3.5], "fur")
body.cube("belt", [-5.5, 12, -3.5], [5.5, 13, 3.5], "leather")
body.cube("buckle", [-1, 11.5, -4], [1, 13.5, -3.5], "gold")
body.cube("mantle", [-6.5, 20, -3.5], [6.5, 23, 3.5], "fur")
body.cube("sack", [-4, 13, 3], [4, 21, 7], "sack")
body.cube("sack_tie", [-1, 20, 3.5], [1, 22, 6.5], "leather")
lantern = m.bone("lantern", "body", [5.5, 12, -1])
lantern.cube("lantern_chain", [5, 10, -1.5], [6, 12, -0.5], "metal")
lantern.cube("lantern_cage", [4, 6, -2.5], [7, 10, 0.5], "lantern")
lantern.cube("lantern_cap", [4.5, 10, -2], [6.5, 10.5, 0], "metal")

head = m.bone("head", "body", [0, 22, -1])
head.cube("head_geo", [-4.5, 22, -6], [4.5, 30, 2], "face")
head.cube("snout", [-2.5, 23, -8], [2.5, 26, -6], "snout")
head.cube("tusk_l", [2, 22, -8], [3, 25, -7], "tusk", rot=[-10, 0, -10], piv=[2.5, 23, -7.5], mirror=True)
head.cube("hood_top", [-5.5, 30, -6.5], [5.5, 32, 3], "fur")
head.cube("hood_back", [-5.5, 23, 2], [5.5, 31, 4], "fur")
head.cube("hood_l", [4.5, 24, -6.5], [5.5, 31, 3], "fur", mirror=True)
head.cube("hood_peak", [-1.5, 31, 0], [1.5, 34, 4], "fur", rot=[-30, 0, 0], piv=[0, 32, 2])
head.cube("ear_l", [5, 23, -3], [7, 28, 0], "skin", rot=[0, 0, -25], piv=[5, 27.5, -1.5], mirror=True)

arm_l = m.bone("arm_l", "body", [6, 21, -1])
arm_l.cube("arm_l_geo", [5, 12, -3], [8, 21, 1], "coat")
arm_l.cube("cuff_l", [4.5, 11, -3.5], [8.5, 13, 1.5], "fur")
arm_l.cube("mitt_l", [5, 9, -3], [8, 11, 1], "leather")
arm_r = m.bone("arm_r", "body", [-6, 21, -1], rot=[-35, 0, 0])
arm_r.cube("arm_r_geo", [-8, 12, -3], [-5, 21, 1], "coat")
arm_r.cube("cuff_r", [-8.5, 11, -3.5], [-4.5, 13, 1.5], "fur")
arm_r.cube("mitt_r", [-8, 9, -3], [-5, 11, 1], "leather")
staff = m.bone("staff", "arm_r", [-6.5, 10, -1], rot=[35, 0, 0])
staff.cube("staff_pole", [-7, -2, -1.5], [-6, 28, -0.5], "wood")
staff.cube("staff_charm", [-8, 27, -3], [-5, 30, 0], "gold")
staff.cube("staff_ring", [-7.5, 25, -2], [-5.5, 26, 0], "gold")
staff.cube("staff_fetish", [-7, 22, -2.5], [-6, 25, -1.5], "bone_charm")

m.anim("idle", 3.2, {
    "body": {"rotation": [wave(2, 3.2), 0, 0]},
    "head": {"rotation": [wave(3, 3.2, 90), wave(10, 6.4), 0]},
    "arm_l": {"rotation": [wave(4, 3.2, 45), 0, wave(3, 3.2)]},
    "arm_r": {"rotation": [wave(3, 3.2, 120), 0, 0]},
    "lantern": {"rotation": [wave(4, 2.0, 30), 0, wave(8, 2.0)]},
})
m.anim("move", 1.0, {
    "leg_l": {"rotation": [wave(28, 1.0), 0, 0]},
    "leg_r": {"rotation": [wave(-28, 1.0), 0, 0]},
    "arm_l": {"rotation": [wave(-22, 1.0), 0, 0]},
    "arm_r": {"rotation": [wave(12, 1.0), 0, 0]},
    "body": {"position": [0, wave(0.5, 0.5, 90), 0], "rotation": [0, wave(4, 1.0), 0]},
    "head": {"rotation": [wave(2, 0.5), wave(-4, 1.0), 0]},
    "lantern": {"rotation": [wave(18, 1.0, 90), 0, wave(10, 1.0)]},
})
m.anim("attack", 0.8, {
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.25, [-110, 0, -10]), (0.45, [55, 0, 5]), (0.8, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.25, [-8, 0, 0]), (0.45, [14, 0, 0]), (0.8, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.25, [-6, 0, 0]), (0.45, [8, 0, 0]), (0.8, [0, 0, 0])])},
}, loop=False)

# death: staggers and falls on its back, the staff flung aside
m.anim("death", 1.0, {
    "rig_root": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-8, 0, 4]), (0.65, [86, 0, 6]), (0.8, [80, 0, 6]), (1.0, [84, 0, 6])]),
                 "position": keys([(0, [0, 0, 0]), (0.65, [0, 2, 3]), (1.0, [0, 2, 3])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.4, [-70, 0, -30]), (1.0, [-90, 0, -40])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.4, [-50, 0, 30]), (1.0, [-70, 0, 35])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.3, [20, 0, 0]), (1.0, [-10, 20, 0])])},
}, loop=False)

PAL = {
    "fur": "#d9d3c6", "fur_d": "#8f877a", "fur_l": "#f3efe6",
    "coat": "#b9b1a2", "coat_d": "#6f675b", "coat_l": "#d8d1c3",
    "pants": "#4b3a2c", "leather": "#6b4a2f", "leather_d": "#3e2a1a", "leather_l": "#8f6a46",
    "skin": "#c08a84", "skin_d": "#8a5c58", "skin_l": "#ddb0a9", "frost": "#e9eef5",
    "snout": "#cf9790", "nostril": "#4a2626", "tusk": "#efe8d6", "eye": "#1b1412", "eye_l": "#f6efe0",
    "gold": "#f1c232", "gold_d": "#b7860f", "gold_l": "#fff09a",
    "metal": "#5e636b", "wood": "#5b4128", "wood_l": "#7d5c3a", "bone": "#e8e0cc",
    "flame": "#ffb347", "flame_l": "#fff3c4", "flame_d": "#d4621f", "sack": "#a08a69", "sack_d": "#6d5a40",
}


def face(p, c):
    """Frost-bitten hog face: pale frost on the brow, small dark eyes with a glint, heavy brows."""
    f = p.faces(c)
    S, D, L, Fr = p.c("skin"), p.c("skin_d"), p.c("skin_l"), p.c("frost")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = mk.mix(L, S, y / max(1, h - 1) * 0.8)
            if y <= 1 and k != "down":
                col = mk.mix(col, Fr, 0.35)
            if k == "north":
                if y == 3 and x in (2, w - 3):
                    return p.c("eye")
                if y == 3 and x in (1, w - 2):
                    return p.c("eye_l")
                if y == 2 and x in (1, 2, w - 3, w - 2):
                    return D
            return p.jit(col, 3)
        p.fill(rect, px)


def snout(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "north" and y == h // 2 and x in (1, w - 2):
                return p.c("nostril")
            return p.jit(mk.mix(p.c("snout"), p.c("skin_d"), y / max(1, h - 1) * 0.5), 3)
        p.fill(rect, px)


def lantern(p, c):
    """Lantern: dark iron cage bars around a warm flame (the glow)."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k in ("up", "down") or x in (0, w - 1) or y in (0, h - 1):
                return p.c("metal")
            col = mk.mix(p.c("flame_l"), p.c("flame"), y / max(1, h - 1))
            return (col, col)
        p.fill(rect, px)


def sack(p, c):
    mk.fur(p, c, base="sack", dark="sack_d", light="fur_l")
    f = p.faces(c)
    x0, y0, w, h = f["south"]
    for xx in range(w):
        p.px(x0 + xx, y0 + h // 2, p.c("leather"))


MATS = {
    "fur": lambda p, c: mk.fur(p, c),
    "fur_d": lambda p, c: mk.fur(p, c, base="fur_d", dark="leather_d", light="fur"),
    "coat": lambda p, c: mk.fur(p, c, base="coat", dark="coat_d", light="coat_l"),
    "pants": lambda p, c: mk.solid(p, c, "pants"),
    "leather": lambda p, c: mk.solid(p, c, "leather", "leather_d", "leather_l"),
    "gold": lambda p, c: mk.solid(p, c, "gold", "gold_d", "gold_l", noise=2),
    "metal": lambda p, c: mk.solid(p, c, "metal"),
    "wood": lambda p, c: mk.solid(p, c, "wood", light="wood_l"),
    "bone_charm": lambda p, c: mk.solid(p, c, "bone"),
    "tusk": lambda p, c: mk.tooth(p, c, base="tusk", dark="bone"),
    "skin": lambda p, c: mk.solid(p, c, "skin", "skin_d", "skin_l"),
    "face": face, "snout": snout, "lantern": lantern, "sack": sack,
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=404), MATS)
