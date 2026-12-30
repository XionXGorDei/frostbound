#!/usr/bin/env python3
"""Тело Сердца Зимы (Heart of Winter, phase 2): a giant torn out of the arena's ice around the heart.

Thick legs of dark old ice with crystal knee spikes, a huge chest with a dark cavity where the frozen heart of phase 1
beats (the same flesh as winter_heart.py) and glowing frost veins spread from it, boulder shoulders crusted with crystal clusters, spikes down the back, long arms ending in
fists the size of a block, a small head sunk between the shoulders with burning eyes. About four blocks tall with the
renderer's scale.
"""
import mobkit as mk
from mobkit import keys, wave
from winter_heart import flesh, vessel

m = mk.Model("heart_golem", 256, 128, bounds=(6, 6))
root = m.bone("rig_root", None, [0, 0, 0])

leg_l = m.bone("leg_l", "rig_root", [6, 16, 0])
leg_l.cube("thigh_l", [3, 8, -4], [9, 16, 4], "ice_dark")
leg_l.cube("shin_l", [2.5, 0, -4.5], [9.5, 8, 4.5], "ice")
leg_l.cube("knee_spike_l", [5, 9, -6], [7, 14, -4], "crystal", rot=[-25, 0, 0], piv=[6, 10, -5])
m.mirror_bone(leg_l)

body = m.bone("body", "rig_root", [0, 16, 0])
body.cube("pelvis", [-8, 14, -5], [8, 18, 5], "ice_dark")
body.cube("torso", [-12, 18, -7], [12, 36, 7], "chest")
body.cube("cavity", [-4, 23, -7.5], [4, 31, -7], "void")
body.cube("belly_plate", [-7, 18, -7.5], [7, 22, -7], "ice_dark")
body.cube("shoulder_l", [11, 30, -6], [19, 38, 6], "ice_rough", mirror=True)
for i, (x, y, z, h, rx, rz) in enumerate(((13, 38, -3, 8, -10, -15), (16, 37, 1, 6, 10, -30), (12, 38, 2, 5, 15, -5),
                                          (18, 35, -4, 5, -20, -40))):
    body.cube(f"shoulder_crystal_{i}_l", [x - 1.5, y, z - 1.5], [x + 1.5, y + h, z + 1.5], "crystal", rot=[rx, 0, rz],
              piv=[x, y, z], mirror=True)
for i, (x, y, h, rx) in enumerate(((-6, 30, 9, 25), (-1, 32, 12, 30), (4, 30, 8, 20), (-3, 24, 7, 35), (3, 25, 6, 40))):
    body.cube(f"back_crystal_{i}", [x - 1.5, y, 7], [x + 1.5, y + h, 10], "crystal", rot=[rx, 0, 0], piv=[x, y, 8.5])
heart = m.bone("heart", "body", [0, 27, -8])
heart.cube("heart_main", [-3, 24.5, -10], [3, 30, -6], "flesh", rot=[0, 0, -15], piv=[0, 27, -8])
heart.cube("heart_apex", [-2, 22.5, -9.5], [2, 24.5, -6.5], "flesh", rot=[0, 0, -15], piv=[0, 27, -8])
heart.cube("heart_aorta", [-1.5, 29.5, -9], [1, 32, -7], "vessel_end", rot=[-10, 0, 0], piv=[0, 30, -8])
heart.cube("heart_vena", [1.5, 29, -8.5], [3.5, 31, -6.5], "vessel_end", rot=[0, 0, -20], piv=[2.5, 29, -7.5])

head = m.bone("head", "body", [0, 36, -3])
head.cube("head_geo", [-4, 35, -9], [4, 42, -1], "head")
head.cube("brow", [-5, 40, -10], [5, 42, -6], "ice_dark")
head.cube("head_spike", [-1, 42, -6], [1, 47, -4], "crystal", rot=[-20, 0, 0], piv=[0, 42, -5])

arm_l = m.bone("arm_l", "body", [14, 33, 0])
arm_l.cube("upper_l", [12, 22, -4], [18, 34, 4], "ice")
fore_l = m.bone("forearm_l", "arm_l", [15, 22, 0])
fore_l.cube("forearm_l_geo", [11, 10, -5], [19, 22, 5], "ice_rough")
fore_l.cube("fist_l", [10.5, 2, -5.5], [19.5, 10, 5.5], "ice_dark")
fore_l.cube("knuckle_l", [11, 6, -7], [19, 9, -5.5], "crystal")
m.mirror_bone(arm_l)
m.mirror_bone(fore_l, parent="arm_r")

beat = "1 + math.abs(math.sin(query.anim_time * 120)) * 0.1"
m.anim("idle", 3.0, {
    "body": {"position": [0, wave(0.4, 3.0), 0], "rotation": [wave(1.5, 3.0, 90), 0, 0]},
    "heart": {"scale": [beat, beat, beat]},
    "head": {"rotation": [wave(3, 3.0), wave(12, 6.0), 0]},
    "arm_l": {"rotation": [wave(4, 3.0), 0, wave(2, 3.0)]},
    "arm_r": {"rotation": [wave(4, 3.0, 60), 0, wave(-2, 3.0)]},
    "forearm_l": {"rotation": [wave(5, 3.0, 120), 0, 0]},
    "forearm_r": {"rotation": [wave(5, 3.0, 180), 0, 0]},
})
m.anim("move", 1.6, {
    "leg_l": {"rotation": [wave(20, 1.6), 0, 0]},
    "leg_r": {"rotation": [wave(-20, 1.6), 0, 0]},
    "arm_l": {"rotation": [wave(-18, 1.6), 0, 0]},
    "arm_r": {"rotation": [wave(18, 1.6), 0, 0]},
    "body": {"position": [0, wave(1.2, 0.8, 90), 0], "rotation": [6, wave(5, 1.6), wave(3, 1.6)]},
    "head": {"rotation": [0, wave(-5, 1.6), 0]},
    "heart": {"scale": [beat, beat, beat]},
})
m.anim("attack", 1.2, {
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.45, [-160, 0, -15]), (0.7, [15, 0, -5]), (1.2, [0, 0, 0])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.45, [-160, 0, 15]), (0.7, [15, 0, 5]), (1.2, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.45, [-12, 0, 0]), (0.7, [25, 0, 0]), (1.2, [0, 0, 0])]),
             "position": keys([(0, [0, 0, 0]), (0.45, [0, 2, 0]), (0.7, [0, -2, -2]), (1.2, [0, 0, 0])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.7, [1.4, 1.4, 1.4]), (1.2, [1, 1, 1])])},
}, loop=False)

PAL = {
    "ice": "#8db4e2", "ice_d": "#4a74ab", "ice_l": "#cfe6ff", "ice_w": "#f4fbff",
    "deep": "#2b4f86", "deep_d": "#18325e", "deep_l": "#5f86bf",
    "crack": "#e8f6ff", "void": "#081428",
    "glow": "#d7fbff", "glow_l": "#ffffff", "vein": "#8ff1ff",
    "eye": "#bff7ff",
    "cr_l": "#d2f3ff", "cr": "#8cd1f4", "cr_d": "#4c92cf", "cr_dd": "#2a5ea5",
    "flesh": "#5a6cc2", "flesh_d": "#2e3a82", "flesh_l": "#9babf0", "rime": "#e4f2ff", "rime_d": "#b4cdee",
    "vein_d": "#2a9fd6", "vessel": "#3c4a92", "vessel_d": "#1f275c", "vessel_l": "#7584cc", "vessel_in": "#10152f",
}


def ice(p, c, base="ice", dark="ice_d", light="ice_l"):
    """Old packed ice: lit top, blue body, white cracks wandering across."""
    f = p.faces(c)
    B, D, L, C = p.c(base), p.c(dark), p.c(light), p.c("crack")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = L if k == "up" else (D if k == "down" else mk.mix(L, B, min(1.0, y / max(1, h - 1) + 0.3)))
            n = mk.vnoise(x + rect[0], y + rect[1], 3.0, 17)
            col = mk.mix(col, D, max(0.0, n - 0.6) * 1.5)
            if abs(n - 0.45) < 0.025:
                col = C
            return p.jit(col, 3)
        p.fill(rect, px)


def chest(p, c):
    """The chest: old ice with glowing frost veins running out from the heart cavity."""
    ice(p, c)
    f = p.faces(c)
    x0, y0, w, h = f["north"]
    cx, cy = w // 2, h // 2
    import random
    rnd = random.Random(5)
    for _ in range(7):
        x, y = cx, cy
        dx, dy = rnd.choice((-1, 1)), rnd.choice((-1, 0, 1))
        for _ in range(rnd.randint(5, 11)):
            if 0 <= x < w and 0 <= y < h:
                p.px(x0 + x, y0 + y, p.c("vein"), glow=p.c("vein"))
            x += dx
            if rnd.random() < 0.5:
                y += dy if dy else rnd.choice((-1, 1))


def head(p, c):
    ice(p, c)
    f = p.faces(c)
    x0, y0, w, h = f["north"]
    for x in (1, 2, w - 3, w - 2):
        p.px(x0 + x, y0 + 2, p.c("eye"), glow=p.c("eye"))
    for x in range(2, w - 2):
        p.px(x0 + x, y0 + h - 2, p.c("void"))


MATS = {
    "ice": ice, "chest": chest, "head": head,
    "flesh": flesh, "vessel_end": lambda p, c: vessel(p, c, end=True),
    "ice_dark": lambda p, c: ice(p, c, "deep", "deep_d", "deep_l"),
    "ice_rough": lambda p, c: ice(p, c, "ice", "deep", "ice_l"),
    "crystal": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd"),
    "void": lambda p, c: mk.solid(p, c, "void", noise=1),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=99), MATS)
