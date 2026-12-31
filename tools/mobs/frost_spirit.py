#!/usr/bin/env python3
"""Морозный дух (Frost Spirit): a hooded soul light of the frozen soul valley.

An ice mask with glowing slit eyes under a tattered frost hood, a robe that thins into a curling three-part tail of
cold soul flame, long thin arms with three claws, wisps of blue flame on the shoulders. See-through and glowing.
About one block tall; flies.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("frost_spirit", 128, 64, bounds=(2, 2))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 12, 0])
body.cube("chest", [-3.5, 9, -2.5], [3.5, 15, 2.5], "robe")
body.cube("robe_low", [-4, 5, -3], [4, 9, 3], "robe")
body.cube("collar", [-4.5, 14, -3.5], [4.5, 16, 3.5], "cloth")
for i, (x, z, h) in enumerate(((-3, -3, 4), (0, -3, 5), (3, -3, 3), (-4, 0, 4), (4, 0, 5), (-2, 2.5, 5), (2, 2.5, 4))):
    body.cube(f"tatter_{i}", [x - 0.5, 5 - h, z - 0.5], [x + 0.5, 5, z + 0.5], "tatter")
body.cube("wisp_l", [3, 15, -1.5], [6, 20, 1.5], "flame", rot=[0, 0, -20], piv=[4.5, 15, 0], mirror=True)
body.cube("wisp_tip_l", [4, 19, -0.5], [5, 23, 0.5], "flame", rot=[0, 0, -30], piv=[4.5, 19, 0], mirror=True)

head = m.bone("head", "body", [0, 16, 0])
head.cube("hood_top", [-4.5, 23, -4.5], [4.5, 24, 4.5], "cloth")
head.cube("hood_l", [3.5, 16, -4.5], [4.5, 23, 4.5], "cloth", mirror=True)
head.cube("hood_back", [-4.5, 15, 3.5], [4.5, 23, 4.5], "cloth")
head.cube("hood_void", [-3.5, 16, -3], [3.5, 23, 3.5], "void")
head.cube("mask", [-2.5, 17, -4], [2.5, 22, -1], "mask")
head.cube("hood_tip", [-1, 21, 4], [1, 25, 8], "cloth", rot=[-40, 0, 0], piv=[0, 23, 4])
head.cube("crown_flame", [-1, 24, -1], [1, 28, 1], "flame", rot=[10, 0, 0], piv=[0, 24, 0])

arm_l = m.bone("arm_l", "body", [4, 14, 0], rot=[-30, 0, -15])
arm_l.cube("arm_l_upper", [4, 8, -0.5], [5, 14, 0.5], "bone_arm")
fore_l = m.bone("forearm_l", "arm_l", [4.5, 8, 0], rot=[-35, 0, 0])
fore_l.cube("forearm_l_geo", [4, 2, -0.5], [5, 8, 0.5], "bone_arm")
fore_l.cube("claw_l_a", [3.5, -2, -1.5], [4.5, 2, -0.5], "claw", rot=[-15, 0, 10], piv=[4, 2, -1])
fore_l.cube("claw_l_b", [4, -2.5, -0.5], [5, 2, 0.5], "claw")
fore_l.cube("claw_l_c", [4.5, -2, 0.5], [5.5, 2, 1.5], "claw", rot=[15, 0, -10], piv=[5, 2, 1])
m.mirror_bone(arm_l)
m.mirror_bone(fore_l, parent="arm_r")

tail1 = m.bone("tail1", "body", [0, 5, 0])
tail1.cube("tail1_geo", [-2.5, 0, -1.5], [2.5, 5, 2.5], "flame_robe")
tail2 = m.bone("tail2", "tail1", [0, 0, 0.5])
tail2.cube("tail2_geo", [-1.5, -4, -0.5], [1.5, 0, 2.5], "flame")
tail3 = m.bone("tail3", "tail2", [0, -4, 1])
tail3.cube("tail3_geo", [-1, -8, 0], [1, -4, 2], "flame")
tail3.cube("tail_tip", [-0.5, -11, 0.5], [0.5, -8, 1.5], "flame")

m.anim("idle", 3.0, {
    "body": {"position": [0, wave(1.2, 3.0), 0], "rotation": [wave(3, 3.0, 90), 0, 0]},
    "head": {"rotation": [wave(4, 3.0, 45), wave(6, 4.0), 0]},
    "arm_l": {"rotation": [wave(10, 3.0), 0, wave(5, 3.0, 90)]},
    "arm_r": {"rotation": [wave(-10, 3.0), 0, wave(-5, 3.0, 90)]},
    "forearm_l": {"rotation": [wave(12, 3.0, 60), 0, 0]},
    "forearm_r": {"rotation": [wave(-12, 3.0, 60), 0, 0]},
    "tail1": {"rotation": [wave(8, 1.5), wave(10, 3.0), 0]},
    "tail2": {"rotation": [wave(12, 1.5, 60), wave(14, 3.0, 60), 0]},
    "tail3": {"rotation": [wave(16, 1.5, 120), wave(18, 3.0, 120), 0]},
})
m.anim("move", 1.0, {
    "body": {"rotation": [20, 0, 0], "position": [0, wave(0.6, 1.0), 0]},
    "head": {"rotation": [-15, 0, 0]},
    "arm_l": {"rotation": [35, 0, -15]},
    "arm_r": {"rotation": [35, 0, 15]},
    "tail1": {"rotation": [25, wave(12, 1.0), 0]},
    "tail2": {"rotation": [20, wave(18, 1.0, 70), 0]},
    "tail3": {"rotation": [15, wave(24, 1.0, 140), 0]},
})
m.anim("attack", 0.6, {
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-15, 0, 0]), (0.35, [25, 0, 0]), (0.6, [0, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-140, 0, -20]), (0.35, [-40, 0, -5]), (0.6, [0, 0, 0])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-140, 0, 20]), (0.35, [-40, 0, 5]), (0.6, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.35, [10, 0, 0]), (0.6, [0, 0, 0])])},
}, loop=False)

# death: comes apart into the cold, spinning, rising and shrinking away
m.anim("death", 1.0, {
    "rig_root": {"rotation": keys([(0, [0, 0, 0]), (1.0, [0, 540, 0])]),
                 "position": keys([(0, [0, 0, 0]), (1.0, [0, 12, 0])]),
                 "scale": keys([(0, [1, 1, 1]), (0.3, [1.15, 0.85, 1.15]), (1.0, [0.05, 0.05, 0.05])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.4, [-60, 0, 70]), (1.0, [-80, 0, 90])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.4, [-60, 0, -70]), (1.0, [-80, 0, -90])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.4, [30, 0, 0]), (1.0, [40, 0, 0])])},
}, loop=False)

PAL = {
    "cloth": "#8fb0dc", "cloth_d": "#45628f", "cloth_l": "#d3e6fa",
    "mask": "#d8eefc", "mask_d": "#7fa6c6", "eye": "#59f0ff", "eye_l": "#e6ffff",
    "flame": "#6fd6ff", "flame_l": "#e9fdff", "flame_d": "#2a6fbf",
    "bone": "#c9dcec", "claw": "#eef6fc",
}


def cloth(p, c):
    """Tattered frost cloth: see-through, darker folds, a frayed lower edge."""
    f = p.faces(c)
    C, D, L = p.c("cloth"), p.c("cloth_d"), p.c("cloth_l")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = mk.mix(L, C, y / max(1, h - 1))
            if x % 3 == 2:
                col = mk.mix(col, D, 0.45)
            if k not in ("up", "down") and y == h - 1 and x % 2 == 0:
                return (0, 0, 0, 0)
            return p.jit(col, 3) + (205,)
        p.fill(rect, px)


def mask(p, c):
    """Ice mask: cracked pale face, two slanted glowing eye slits and a dark mouth line on the front."""
    f = p.faces(c)
    M, D, E, EL = p.c("mask"), p.c("mask_d"), p.c("eye"), p.c("eye_l")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            col = mk.mix(M, D, y / max(1, h - 1) * 0.5)
            if (x * 2 + y) % 9 == 0:
                col = mk.mix(col, D, 0.6)
            if k == "north":
                if y in (1, 2) and x in (1, w - 2):
                    return (EL if y == 1 else E, E)
                if y == h - 2 and 1 <= x <= w - 2:
                    return mk.mix(D, (10, 20, 40), 0.6)
            return p.jit(col, 2) + (235,)
        p.fill(rect, px)


def robe(p, c):
    cloth(p, c)


def flame_robe(p, c):
    """Robe turning into cold flame: cloth at the top, glowing flame at the bottom."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            t = y / max(1, h - 1)
            if t < 0.4:
                return p.c("cloth") + (200,)
            col = mk.mix(p.c("flame_l"), p.c("flame"), (t - 0.4) / 0.6)
            return (col, col)
        p.fill(rect, px)


def void(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: (8, 14, 30))


def tatter(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.jit(mk.mix(p.c("cloth"), p.c("cloth_d"), y / max(1, h - 1)), 3) + (190,))


MATS = {
    "void": void, "tatter": tatter,
    "cloth": cloth, "robe": robe, "mask": mask, "flame_robe": flame_robe,
    "flame": lambda p, c: mk.flame(p, c),
    "bone_arm": lambda p, c: mk.solid(p, c, "bone"),
    "claw": lambda p, c: mk.solid(p, c, "claw"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=71), MATS)
