#!/usr/bin/env python3
"""Старый смотритель (Old Keeper): an automaton of the old world left guarding a cryo station.

A barrel body of copper gone green with patina and a grille in front with the cold blue glow of a frozen reactor
behind it, a glass dome for a head with one lens eye that scans the room and a lightning-rod antenna, a three-fingered
claw on the left arm and an ice-charge cannon for the right, piston legs, a boiler with vent pipes on the back. About
two blocks tall.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("old_keeper", 128, 128, bounds=(3, 3))
root = m.bone("rig_root", None, [0, 0, 0])

leg_l = m.bone("leg_l", "rig_root", [3.5, 12, 0])
leg_l.cube("thigh_l", [2, 8, -2], [5, 12, 2], "iron")
leg_l.cube("shin_l", [2, 2, -2], [5, 8, 2], "copper")
leg_l.cube("piston_l", [2.75, 6, 2], [4.25, 11, 3], "steel")
leg_l.cube("knee_l", [1.5, 7, -2.5], [5.5, 9, -1.5], "copper")
leg_l.cube("foot_l", [1, 0, -4], [6, 2, 3], "iron")
m.mirror_bone(leg_l)

body = m.bone("body", "rig_root", [0, 12, 0])
body.cube("pelvis", [-5, 12, -3], [5, 14, 3], "iron")
body.cube("barrel", [-6, 14, -5], [6, 26, 5], "copper")
body.cube("grille", [-4, 17, -5.5], [4, 23, -5], "grille")
body.cube("side_l", [6, 15, -4], [7, 25, 4], "copper", mirror=True)
body.cube("boiler", [-4, 15, 5], [4, 25, 9], "copper")
body.cube("vent_a", [-3, 25, 6], [-1, 30, 8], "iron")
body.cube("vent_b", [1, 25, 6], [3, 28, 8], "iron")
body.cube("vent_cap_a", [-3.5, 30, 5.5], [-0.5, 31, 8.5], "steel")
body.cube("pauldron_l", [6, 23, -3], [10, 27, 3], "copper", mirror=True)
body.cube("gauge", [2, 23.5, -5.5], [4, 25.5, -5], "gauge")

head = m.bone("head", "body", [0, 26, 0])
head.cube("neck", [-2, 26, -2], [2, 27, 2], "iron")
head.cube("dome_ring", [-4, 27, -4], [4, 28, 4], "copper")
head.cube("dome", [-3.5, 28, -3.5], [3.5, 34, 3.5], "glass")
head.cube("antenna", [2, 34, 1], [3, 40, 2], "copper")
head.cube("antenna_tip", [1.5, 40, 0.5], [3.5, 42, 2.5], "glow")
eye = m.bone("eye", "head", [0, 30, 0])
eye.cube("eye_stalk", [-0.5, 28, -0.5], [0.5, 30, 0.5], "steel")
eye.cube("lens", [-1, 30, -2], [1, 32, 0], "lens")

arm_l = m.bone("arm_l", "body", [8, 25, 0])
arm_l.cube("upper_l", [7, 18, -2], [10, 25, 2], "iron")
arm_l.cube("elbow_l", [6.5, 17, -2.5], [10.5, 19, 2.5], "copper")
fore_l = m.bone("forearm_l", "arm_l", [8.5, 18, 0])
fore_l.cube("forearm_l_geo", [7, 11, -2], [10, 18, 2], "copper")
fore_l.cube("finger_a", [7, 7, -2], [8, 11, -1], "steel", rot=[-15, 0, 0], piv=[7.5, 11, -1.5])
fore_l.cube("finger_b", [9, 7, -2], [10, 11, -1], "steel", rot=[-15, 0, 0], piv=[9.5, 11, -1.5])
fore_l.cube("thumb", [8, 8, 1], [9, 11, 2], "steel", rot=[15, 0, 0], piv=[8.5, 11, 1.5])

arm_r = m.bone("arm_r", "body", [-8, 25, 0])
arm_r.cube("upper_r", [-10, 18, -2], [-7, 25, 2], "iron")
arm_r.cube("elbow_r", [-10.5, 17, -2.5], [-6.5, 19, 2.5], "copper")
cannon = m.bone("cannon", "arm_r", [-8.5, 18, 0], rot=[80, 0, 0])
cannon.cube("barrel_r", [-11, 8, -2.5], [-6, 18, 2.5], "iron")
cannon.cube("muzzle_ring", [-11.5, 6, -3], [-5.5, 8, 3], "copper")
cannon.cube("muzzle_glow", [-10, 5.5, -1.5], [-7, 6, 1.5], "glow")
cannon.cube("coil", [-11.5, 12, -3], [-5.5, 13, 3], "copper")

m.anim("idle", 4.0, {
    "body": {"position": [0, wave(0.3, 2.0), 0]},
    "eye": {"rotation": [wave(10, 2.0, 90), wave(45, 4.0), 0]},
    "head": {"rotation": [0, wave(8, 8.0), 0]},
    "arm_l": {"rotation": [wave(4, 4.0), 0, wave(2, 4.0)]},
    "forearm_l": {"rotation": [wave(6, 4.0, 90), 0, 0]},
    "cannon": {"rotation": [wave(3, 4.0, 45), 0, 0]},
})
m.anim("move", 1.4, {
    "leg_l": {"rotation": [wave(24, 1.4), 0, 0]},
    "leg_r": {"rotation": [wave(-24, 1.4), 0, 0]},
    "body": {"position": [0, wave(0.7, 0.7, 90), 0], "rotation": [0, 0, wave(3, 1.4)]},
    "arm_l": {"rotation": [wave(-14, 1.4), 0, 0]},
    "head": {"rotation": [0, wave(-5, 1.4), 0]},
    "eye": {"rotation": [0, wave(20, 1.4), 0]},
})
m.anim("attack", 0.8, {
    "cannon": {"rotation": keys([(0, [0, 0, 0]), (0.08, [-18, 0, 0]), (0.4, [0, 0, 0]), (0.8, [0, 0, 0])])},
    "body": {"position": keys([(0, [0, 0, 0]), (0.08, [0, 0, 1.2]), (0.4, [0, 0, 0])])},
    "forearm_l": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-40, 0, 0]), (0.5, [0, 0, 0])])},
    "eye": {"rotation": keys([(0, [0, 0, 0]), (0.1, [0, 0, 0]), (0.8, [0, 0, 0])])},
}, loop=False)

# death: the machine gives out: arms drop, it topples forward and the lens goes dark
m.anim("death", 1.0, {
    "rig_root": {"rotation": keys([(0, [0, 0, 0]), (0.25, [6, 0, 0]), (0.7, [-86, 0, 0]), (0.82, [-80, 0, 0]), (1.0, [-84, 0, 0])]),
                 "position": keys([(0, [0, 0, 0]), (0.7, [0, 2, -2]), (1.0, [0, 2, -2])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.3, [20, 0, 10]), (1.0, [60, 0, 20])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.3, [20, 0, -10]), (1.0, [60, 0, -20])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.3, [-20, 0, 0]), (1.0, [-30, 15, 0])])},
    "eye": {"scale": keys([(0, [1, 1, 1]), (0.6, [1, 1, 1]), (1.0, [0.3, 0.3, 0.3])])},
}, loop=False)

PAL = {
    "metal": "#b87333", "metal_d": "#7a4521", "metal_l": "#e0a070", "patina": "#4f9a80",
    "iron": "#5c636c", "iron_d": "#363b42", "iron_l": "#8a929b",
    "steel": "#9aa3ad", "steel_d": "#626a74", "steel_l": "#d0d6dc",
    "glass": "#bfe9ff", "glass_l": "#ffffff",
    "glow": "#5ff0ff", "glow_l": "#e8ffff",
    "grille": "#1d2328", "gauge": "#e8e2cc", "needle": "#c0392b",
}


def grille(p, c):
    """Front grille: dark bars with the cold reactor glow between them."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k != "north":
                return p.c("iron_d")
            if x in (0, w - 1) or y in (0, h - 1) or x % 2 == 0:
                return p.c("grille")
            col = mk.mix(p.c("glow_l"), p.c("glow"), y / max(1, h - 1))
            return (col, col)
        p.fill(rect, px)


def glass(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            if x == 0 and y < h - 1 or y == 0:
                return p.c("glass_l") + (170,)
            if (x + y) % 9 == 0:
                return p.c("glass_l") + (140,)
            return p.c("glass") + (70,)
        p.fill(rect, px)


def gauge(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.c("needle") if (x, y) == (w - 1, 0) else p.c("gauge"))


MATS = {
    "copper": lambda p, c: mk.metal(p, c),
    "iron": lambda p, c: mk.metal(p, c, base="iron", dark="iron_d", light="iron_l", patina_amt=0.0),
    "steel": lambda p, c: mk.solid(p, c, "steel", "steel_d", "steel_l"),
    "grille": grille, "glass": glass, "gauge": gauge,
    "glow": lambda p, c: mk.glow_mat(p, c),
    "lens": lambda p, c: mk.glow_mat(p, c, base="glow", hot="glow_l"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=1985), MATS)
