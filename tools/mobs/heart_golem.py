#!/usr/bin/env python3
"""Тело Сердца Зимы (Heart of Winter, phase 2): the abomination the heart raises from frozen flesh and old ice.

A hunched giant that walks on its knuckles like a great ape: short thick legs, a huge back hump bristling with
glowing crystals, shoulders under ice pauldrons, arms down to the ground ending in clawed fists. Its chest is torn
open: a cage of ice ribs, and behind the ribs the frozen heart of phase 1 beats in a dark cavity, glowing veins
spreading from it under the hide. The head hangs low and forward, a heavy brow over deep burning eyes, crystal horns
swept back, a jutting underbite with tusks and an icicle beard. About five blocks tall with the renderer's scale.
"""
import mobkit as mk
from mobkit import keys, wave
from winter_heart import flesh, vessel

# Rotation signs (Blockbench x): parts that point forward from their pivot (head, jaw) lift with +x and drop with
# -x, so the jaw opens with -x; parts that hang (arms, legs) swing forward with +x; the upright body leans back with +x.
m = mk.Model("heart_golem", 256, 256, bounds=(7, 7))
root = m.bone("rig_root", None, [0, 0, 0])
hips = m.bone("hips", "rig_root", [0, 25, 4])
hips.cube("pelvis", [-10, 21, -4], [10, 28, 10], "hide_dark")
hips.cube("flap_front", [-6, 13, -5], [6, 22, -4], "tatter")
hips.cube("flap_back", [-7, 12, 10], [7, 22, 11], "tatter")

# legs: short, thick, an ice plate over the thigh, a crystal on the knee, clawed feet
leg_l = m.bone("leg_l", "hips", [8, 24, 4])
leg_l.cube("thigh_l", [3, 12, -1], [14, 26, 10], "hide")
leg_l.cube("thigh_plate_l", [2.5, 15, -2], [14.5, 24, 1], "ice")
shin_l = m.bone("shin_l", "leg_l", [8.5, 13, 4])
shin_l.cube("shin_l_geo", [4, 3, 0], [13, 14, 9], "ice_rough")
shin_l.cube("knee_spike_l", [7, 11, -2], [10, 17, 1], "crystal", rot=[-30, 0, 0], piv=[8.5, 13, -0.5])
shin_l.cube("foot_l", [2.5, 0, -5], [14.5, 4, 10], "hide_dark")
for i, x in enumerate((3.5, 7.25, 11)):
    shin_l.cube(f"toe_claw_{i}_l", [x, 0, -8.5], [x + 2.5, 3, -5], "claw")
m.mirror_bone(leg_l)
m.mirror_bone(shin_l, parent="leg_r")

# the body, built upright and leaned forward at the hips
body = m.bone("body", "hips", [0, 25, 4], rot=[-22, 0, 0])
body.cube("belly", [-11, 25, -6], [11, 36, 9], "hide")
body.cube("chest", [-15, 35, -8], [15, 51, 10], "chest")
body.cube("chest_plate_l", [13, 37, -6], [16, 50, 8], "ice", mirror=True)
body.cube("shoulder_l", [11, 41, -9], [22, 54, 9], "hide", rot=[0, 0, -12], piv=[16, 47, 0], mirror=True)
body.cube("pauldron_l", [12, 50, -10], [24, 56, 8], "ice_rough", rot=[0, 0, -18], piv=[18, 52, 0], mirror=True)
body.cube("hump", [-11, 42, 6], [11, 56, 14], "hide")
body.cube("neck", [-6, 47, -12], [6, 55, -4], "hide_dark")
# torn-open chest: a dark cavity, the heart in it, ice ribs and a sternum in front
body.cube("cavity", [-7, 37, -8.6], [7, 49, -8.1], "void")
for i, y in enumerate((38, 41, 44, 47)):
    body.cube(f"rib_{i}_l", [1, y, -10.5], [9.5, y + 1.6, -9], "bone", rot=[0, -16, 0], piv=[1, y, -9.75], mirror=True)
body.cube("sternum", [-1.2, 37, -11], [1.2, 49.5, -9.5], "bone")
# icicles under the chest and shoulders, tatters of frozen hide under the belly
for i, (x, z, h) in enumerate(((-12, -7, 5), (-8, -7.5, 3), (9, -7.5, 4), (13, -7, 6), (-4, -6.5, 3))):
    body.cube(f"icicle_{i}", [x - 0.75, 35 - h, z - 0.75], [x + 0.75, 35, z + 0.75], "icicle")
body.cube("belly_tatter", [-9, 19, -6.6], [9, 26, -5.6], "tatter")

heart = m.bone("heart", "body", [0, 43, -7])
heart.cube("heart_main", [-3.5, 39.5, -10], [3.5, 46, -5], "flesh", rot=[0, 0, -15], piv=[0, 43, -7])
heart.cube("heart_apex", [-2.5, 37.5, -9.5], [2.5, 40, -6], "flesh", rot=[0, 0, -15], piv=[0, 43, -7])
heart.cube("heart_aorta", [-1.5, 45.5, -9], [1, 48.5, -7], "vessel_end", rot=[-10, 0, 0], piv=[0, 46, -8])
heart.cube("heart_vena", [1.5, 45, -8.5], [3.5, 47.5, -6.5], "vessel_end", rot=[0, 0, -20], piv=[2.5, 45, -7.5])

# crystals bristling from the hump: (base, width, length, rotation about the base)
spines = m.bone("spines", "body", [0, 52, 10])
for i, ((bx, by, bz), w, ln, rot) in enumerate((
        ((0, 55, 10), 4.0, 12, [35, 0, 0]), ((-6, 54, 9), 3.0, 9, [30, 0, 20]), ((6, 54, 9), 3.0, 10, [30, 0, -20]),
        ((-3, 50, 13), 3.0, 8, [60, 0, 10]), ((4, 49, 13), 2.5, 7, [65, 0, -15]), ((-9, 49, 11), 2.5, 6, [45, 0, 35]),
        ((9, 48, 11), 2.5, 6, [45, 0, -35]), ((15, 55, 0), 3.0, 7, [10, 0, -30]), ((-15, 55, 0), 3.0, 7, [10, 0, 30]),
        ((19, 55, -3), 2.5, 5, [-15, 0, -45]), ((-19, 55, -3), 2.5, 5, [-15, 0, 45]))):
    spines.cube(f"spine_{i}", [bx - w / 2, by - 1, bz - w / 2], [bx + w / 2, by + ln, bz + w / 2], "crystal", rot=rot, piv=[bx, by, bz])
    t = round(w / 4, 2)
    spines.cube(f"spine_{i}_tip", [bx - t, by + ln, bz - t], [bx + t, by + ln + round(w * 0.9), bz + t], "crystal_tip",
                rot=rot, piv=[bx, by, bz])

# the head hangs low and forward; the jaw hinges under it
head = m.bone("head", "body", [0, 53, -8], rot=[18, 0, 0])
head.cube("skull", [-6.5, 51, -18], [6.5, 61, -6], "hide")
head.cube("brow", [-7.5, 58, -19], [7.5, 61.5, -12], "ice")
head.cube("snout", [-5.5, 51, -21], [5.5, 56, -17], "hide_dark")
head.cube("eye_l", [2, 56.2, -18.3], [5, 57.6, -18], "eye", mirror=True)
for i, x in enumerate((-4.5, -2.2, 1, 3.3)):
    head.cube(f"fang_{i}", [x, 49, -20.5], [x + 1.2, 51, -19.3], "tooth")
head.cube("horn_l", [3.5, 60, -12], [6.5, 68, -9], "crystal", rot=[40, 0, -15], piv=[5, 60, -10.5], mirror=True)
head.cube("horn_tip_l", [4.25, 68, -11.25], [5.75, 71, -9.75], "crystal_tip", rot=[40, 0, -15], piv=[5, 60, -10.5], mirror=True)
head.cube("cheek_spike_l", [6, 53, -15], [10, 55, -13], "crystal_tip", rot=[0, 25, -10], piv=[6, 54, -14], mirror=True)
jaw = m.bone("jaw", "head", [0, 52, -8])
jaw.cube("lower_jaw", [-7, 46.5, -22], [7, 51.5, -8], "hide_dark")
jaw.cube("tusk_l", [4, 51.5, -21.5], [6.5, 57, -19], "bone", rot=[-10, 0, -8], piv=[5.25, 51.5, -20.25], mirror=True)
for i, x in enumerate((-3, -1, 1, 2.5)):
    jaw.cube(f"tooth_{i}", [x - 0.5, 51.5, -21.6], [x + 0.5, 53, -20.6], "tooth")
for i, (x, h) in enumerate(((-5, 4.5), (-2.5, 3), (0.5, 5), (3, 3.5))):
    jaw.cube(f"beard_{i}", [x, 46.5 - h, -18], [x + 1.5, 46.5, -16.5], "icicle")

# arms: hanging to the ground, ice over the shoulder and biceps, crystals along the forearm, clawed fists
arm_l = m.bone("arm_l", "body", [17, 50, 0], rot=[16, 0, 8])
arm_l.cube("upper_l", [12.5, 37, -5], [21.5, 51, 5], "hide")
arm_l.cube("bicep_plate_l", [21, 39, -4], [23, 49, 4], "ice")
fore_l = m.bone("forearm_l", "arm_l", [17, 38, 0], rot=[12, 0, 0])
fore_l.cube("forearm_l_geo", [12.5, 26, -5.5], [21.5, 38, 5.5], "hide")
fore_l.cube("forearm_crust_l", [11, 15, -7], [23, 28, 7], "ice_rough")
for i, (y, ln) in enumerate(((33, 6), (26, 7), (19, 5))):
    fore_l.cube(f"forearm_spike_{i}_l", [20.5, y, 4], [23, y + ln, 6.5], "crystal_tip", rot=[55, 0, -35], piv=[21.75, y, 5.25])
hand_l = m.bone("hand_l", "forearm_l", [17, 16, 0])
hand_l.cube("fist_l", [10.5, 6, -8], [23.5, 16, 6], "hide_dark")
hand_l.cube("knuckles_l", [11, 10, -9.5], [23, 14, -8], "crystal_tip")
for i, x in enumerate((11, 14, 17, 20.3)):
    hand_l.cube(f"claw_{i}_l", [x, 3, -11], [x + 2.2, 8, -8.5], "claw", rot=[-20, 0, 0], piv=[x + 1.1, 7, -9.75])
m.mirror_bone(arm_l)
m.mirror_bone(fore_l, parent="arm_r")
m.mirror_bone(hand_l, parent="forearm_r")

beat = keys([(t + dt, [s, s, s]) for t in (0.0, 1.5) for dt, s in ((0, 1.0), (0.08, 1.14), (0.2, 0.97), (0.3, 1.08), (0.45, 1.0))] + [(3.0, [1, 1, 1])])

m.anim("idle", 3.0, {
    "body": {"rotation": [wave(1.5, 3.0, 90), 0, 0], "position": [0, wave(0.5, 3.0), 0]},
    "heart": {"scale": beat},
    "head": {"rotation": [wave(3, 3.0), wave(10, 6.0), 0]},
    "jaw": {"rotation": [f"-6 + {wave(4, 3.0, 45)}", 0, 0]},
    "arm_l": {"rotation": [wave(2, 3.0), 0, wave(1.5, 3.0)]},
    "arm_r": {"rotation": [wave(2, 3.0, 60), 0, wave(-1.5, 3.0)]},
    "spines": {"scale": [1, f"1 + {wave(0.02, 3.0)}", 1]},
})
m.anim("move", 1.6, {
    "hips": {"position": [0, wave(1.0, 0.8, 90), 0]},
    "leg_l": {"rotation": [wave(18, 1.6), 0, 0]},
    "leg_r": {"rotation": [wave(-18, 1.6), 0, 0]},
    "shin_l": {"rotation": [f"{wave(10, 1.6, 90)} - 10", 0, 0]},
    "shin_r": {"rotation": [f"{wave(-10, 1.6, 90)} - 10", 0, 0]},
    "arm_l": {"rotation": [wave(-24, 1.6), 0, 0]},
    "arm_r": {"rotation": [wave(24, 1.6), 0, 0]},
    "forearm_l": {"rotation": [f"{wave(-12, 1.6, 90)} - 6", 0, 0]},
    "forearm_r": {"rotation": [f"{wave(12, 1.6, 90)} - 6", 0, 0]},
    "body": {"rotation": [wave(3, 0.8), wave(5, 1.6), wave(4, 1.6)]},
    "head": {"rotation": [wave(-3, 0.8), wave(-5, 1.6), 0]},
    "jaw": {"rotation": [-8, 0, 0]},
    "heart": {"scale": beat},
})
m.anim("attack", 1.3, {
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-150, 0, -25]), (0.72, [20, 0, -8]), (1.3, [0, 0, 0])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-150, 0, 25]), (0.72, [20, 0, 8]), (1.3, [0, 0, 0])])},
    "forearm_l": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-30, 0, 0]), (0.72, [0, 0, 0]), (1.3, [0, 0, 0])])},
    "forearm_r": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-30, 0, 0]), (0.72, [0, 0, 0]), (1.3, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.5, [18, 0, 0]), (0.72, [-14, 0, 0]), (1.3, [0, 0, 0])]),
             "position": keys([(0, [0, 0, 0]), (0.5, [0, 3, 2]), (0.72, [0, -2, -3]), (1.3, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.5, [15, 0, 0]), (0.72, [-10, 0, 0]), (1.3, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.45, [-30, 0, 0]), (0.72, [-10, 0, 0]), (1.3, [0, 0, 0])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.72, [1.45, 1.45, 1.45]), (1.3, [1, 1, 1])])},
}, loop=False)

# rises out of the arena's ice (the Java side keeps it still and unhurt meanwhile), then roars
m.anim("spawn", 2.5, {
    "rig_root": {"position": keys([(0, [0, -44, 0]), (1.2, [0, -9, 0]), (1.5, [0, 0, 0]), (2.5, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [-40, 0, 0]), (1.3, [-12, 0, 0]), (1.8, [24, 0, 0]), (2.2, [20, 0, 0]), (2.5, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [-30, 0, 0]), (1.5, [0, 0, 0]), (1.8, [34, 0, 0]), (2.2, [30, 0, 0]), (2.5, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (1.6, [0, 0, 0]), (1.85, [-42, 0, 0]), (2.25, [-38, 0, 0]), (2.5, [-6, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [-10, 0, 0]), (1.4, [10, 0, 10]), (1.8, [35, 0, 60]), (2.2, [30, 0, 55]), (2.5, [0, 0, 0])])},
    "arm_r": {"rotation": keys([(0, [-10, 0, 0]), (1.4, [10, 0, -10]), (1.8, [35, 0, -60]), (2.2, [30, 0, -55]), (2.5, [0, 0, 0])])},
    "spines": {"scale": keys([(0, [0.2, 0.2, 0.2]), (1.2, [0.6, 0.6, 0.6]), (1.8, [1.15, 1.15, 1.15]), (2.5, [1, 1, 1])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (1.85, [1.5, 1.5, 1.5]), (2.1, [1, 1, 1]), (2.3, [1.3, 1.3, 1.3]), (2.5, [1, 1, 1])])},
}, loop=False)
# staggers, falls forward on its fists and collapses; the heart goes out last
m.anim("death", 3.0, {
    "hips": {"position": keys([(0, [0, 0, 0]), (0.6, [0, 1, 2]), (1.4, [0, -8, -4]), (2.2, [0, -17, -7]), (3.0, [0, -18, -7])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.6, [16, 0, 10]), (1.4, [-40, 0, -4]), (2.2, [-62, 0, 0]), (3.0, [-64, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.6, [28, 0, 0]), (1.4, [-24, 12, 0]), (2.2, [-34, 18, 8]), (3.0, [-36, 18, 8])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-38, 0, 0]), (1.4, [-20, 0, 0]), (2.2, [-30, 0, 0]), (3.0, [-30, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.6, [-38, 0, 35]), (1.4, [55, 0, 25]), (2.2, [70, 0, 40]), (3.0, [70, 0, 40])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.6, [-20, 0, -30]), (1.4, [50, 0, -20]), (2.2, [75, 0, -45]), (3.0, [75, 0, -45])])},
    "shin_l": {"rotation": keys([(0, [0, 0, 0]), (1.4, [-20, 0, 0]), (2.2, [-45, 0, 0]), (3.0, [-45, 0, 0])])},
    "shin_r": {"rotation": keys([(0, [0, 0, 0]), (1.4, [-25, 0, 0]), (2.2, [-50, 0, 0]), (3.0, [-50, 0, 0])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.3, [1.4, 1.4, 1.4]), (1.0, [1.1, 1.1, 1.1]), (2.2, [0.9, 0.9, 0.9]), (2.8, [0.01, 0.01, 0.01]), (3.0, [0.01, 0.01, 0.01])])},
    "spines": {"scale": keys([(0, [1, 1, 1]), (2.2, [1, 1, 1]), (3.0, [0.7, 0.7, 0.7])])},
}, loop=False)

PAL = {
    "hide": "#4a5a80", "hide_d": "#252e4c", "hide_l": "#8193bd", "frost": "#e2eefb", "frost_d": "#b3c6e2",
    "hdark": "#33405f", "hdark_d": "#1a2138", "hdark_l": "#5d6d93",
    "ice": "#a7cff0", "ice_d": "#5f8fc4", "ice_l": "#e3f4ff", "ice_w": "#f7fcff", "crack": "#f4fbff",
    "bone": "#dbe6f0", "bone_d": "#93a8c0", "bone_l": "#f6fbff",
    "void": "#060a15", "glow": "#9df3ff", "vein": "#86f4ff", "vein_d": "#2a9fd6", "eye": "#d4fdff", "eye_c": "#5ee6ff",
    "cr_l": "#c4f1ff", "cr": "#7ed4fb", "cr_d": "#3f9de0", "cr_dd": "#2a6cc0",
    "flesh": "#5a6cc2", "flesh_d": "#2e3a82", "flesh_l": "#9babf0", "rime": "#e4f2ff", "rime_d": "#b4cdee",
    "vessel": "#3c4a92", "vessel_d": "#1f275c", "vessel_l": "#7584cc", "vessel_in": "#10152f",
}


def hide(p, c, base="hide", dark="hide_d", light="hide_l"):
    """Frozen hide: mottled slate blue, frost crusted on top and on the upper rows, dark scars and old cracks."""
    f = p.faces(c)
    B, D, L, F, Fd = (p.c(k) for k in (base, dark, light, "frost", "frost_d"))
    for k, rect in f.items():
        ox, oy = rect[0] * 1.7, rect[1] * 1.3

        def px(x, y, w, h, k=k):
            n = mk.vnoise(x + ox, y + oy, 3.0, 41)
            col = mk.mix(D, B, 0.3 + n * 0.9)
            if k != "down":
                col = mk.mix(col, L, max(0.0, 0.35 - y / max(1, h) * 0.9))
            ridge = abs(mk.vnoise(x + ox + 17, y * 0.7 + oy, 5.0, 43) - 0.5)
            if ridge < 0.025:
                col = mk.mix(col, D, 0.7)
            frost = mk.vnoise(x + ox + 5, y + oy + 9, 3.5, 47) + (0.45 if k == "up" else (0.3 if y == 0 else (0.12 if y == 1 else -0.2)))
            if frost > 0.92:
                return p.jit(F, 2)
            if frost > 0.84:
                return p.jit(mk.mix(col, Fd, 0.6), 2)
            return p.jit(col, 2)
        p.fill(rect, px)


def chest(p, c):
    """The chest: hide with glowing veins of cold branching out from the torn cavity in front."""
    hide(p, c)
    f = p.faces(c)
    x0, y0, w, h = f["north"]
    cx, cy = w // 2, int(h * 0.45)
    import random
    rnd = random.Random(7)
    for _ in range(14):
        x, y = cx + rnd.randint(-6, 6), cy + rnd.randint(-5, 5)
        dx = rnd.choice((-1, 1))
        dy = rnd.choice((-1, 0, 0, 1))
        for step in range(rnd.randint(6, 13)):
            if 0 <= x < w and 0 <= y < h and not (abs(x - cx) < 7 and abs(y - cy) < 6):
                g = p.c("vein") if step < 7 else mk.mix(p.c("vein"), p.c("vein_d"), 0.6)
                p.px(x0 + x, y0 + y, g, glow=g)
            x += dx
            if rnd.random() < 0.45:
                y += dy if dy else rnd.choice((-1, 1))


def ice(p, c, base="ice", dark="ice_d", light="ice_l", cracks=0.018):
    """Old ice armour: lit top and upper edge, deeper blue low, white cracks wandering across."""
    f = p.faces(c)
    B, D, L, C = (p.c(k) for k in (base, dark, light, "crack"))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                col = mk.mix(L, B, 0.25)
            elif k == "down":
                col = D
            else:
                col = mk.mix(L, B, min(1.0, y / max(1, h - 1) * 1.2 + 0.15))
                if x == 0 or y == 0:
                    col = mk.mix(col, L, 0.5)
                if y == h - 1:
                    col = mk.mix(col, D, 0.4)
            n = mk.vnoise(x + rect[0], y + rect[1], 4.5, 17)
            col = mk.mix(col, D, max(0.0, n - 0.66) * 1.2)
            if abs(n - 0.45) < cracks and (x + y) % 2 == 0:
                col = mk.mix(col, C, 0.75)
            return p.jit(col, 2)
        p.fill(rect, px)


def bone(p, c):
    """Ice-white bone: grooves along its length, a lighter lit edge."""
    f = p.faces(c)
    B, D, L = (p.c(k) for k in ("bone", "bone_d", "bone_l"))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = mk.mix(L, B, y / max(1, h - 1)) if k not in ("up", "down") else (L if k == "up" else D)
            if k in ("north", "south") and w > 3 and x % 3 == 2:
                col = mk.mix(col, D, 0.45)
            if x == w - 1:
                col = mk.mix(col, D, 0.3)
            return p.jit(col, 2)
        p.fill(rect, px)


def void(p, c):
    """The cavity behind the ribs: near black, a faint cold glow seeping at its rim."""
    f = p.faces(c)
    V, G = p.c("void"), p.c("glow")
    for k, rect in f.items():
        def px(x, y, w, h):
            edge = min(x, y, w - 1 - x, h - 1 - y)
            if edge == 0 and (x + y) % 2 == 0:
                g = mk.mix(V, G, 0.55)
                return (g, mk.mix((0, 0, 0), G, 0.6))
            return p.jit(V, 2)
        p.fill(rect, px)


def eye(p, c):
    """Deep-set eye: a white-hot slit with a cyan rim, all of it glowing."""
    f = p.faces(c)
    E, C = p.c("eye"), p.c("eye_c")
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: (E, E) if 0 < x < w - 1 else (C, C))


def tatter(p, c):
    """Frozen hide hanging in rags: the lower edge torn into ragged points (cut out)."""
    f = p.faces(c)
    B, D, F = p.c("hdark"), p.c("hdark_d"), p.c("frost_d")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k in ("north", "south", "east", "west"):
                cut = h - 1 - int(3 * mk.vnoise(x * 1.7 + rect[0], 3, 1.5, 51) + (x % 3 == 0))
                if y > cut:
                    return (0, 0, 0, 0)
            col = mk.mix(B, D, y / max(1, h))
            if y == 0:
                col = mk.mix(col, F, 0.5)
            return p.jit(col, 3)
        p.fill(rect, px)


MATS = {
    "hide": hide, "chest": chest, "tatter": tatter, "void": void, "eye": eye, "bone": bone,
    "hide_dark": lambda p, c: hide(p, c, "hdark", "hdark_d", "hdark_l"),
    "ice": ice, "ice_rough": lambda p, c: ice(p, c, "ice_d", "hdark", "ice", cracks=0.025),
    "claw": lambda p, c: mk.facet(p, c, "bone_l", "bone", "bone_d", "hdark", "ice_w", glow=False),
    "tooth": lambda p, c: mk.facet(p, c, "bone_l", "bone", "bone_d", "bone_d", "ice_w", glow=False),
    "icicle": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w", glow=False),
    "crystal": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w"),
    "crystal_tip": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w", glow="tip"),
    "flesh": flesh, "vessel_end": lambda p, c: vessel(p, c, end=True),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=99), MATS)
