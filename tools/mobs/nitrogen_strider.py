#!/usr/bin/env python3
"""Азотный бродяга (Nitrogen Strider): the mount that walks over the nitrogen sea.

A round body of thick frost-grey fur with a crest of ice spines, a wide flat face with two glowing eyes on short
stalks and a broad mouth plate, two long two-jointed legs ending in wide webbed feet that spread on the liquid, a
saddle (shown only when saddled). About two blocks tall.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("nitrogen_strider", 128, 128, bounds=(2, 3))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 20, 0])
body.cube("body_core", [-7, 16, -7], [7, 28, 7], "fur")
body.cube("body_belly", [-6, 14, -6], [6, 16, 6], "fur_belly")
body.cube("face_plate", [-6, 18, -7.5], [6, 25, -7], "face")
body.cube("mouth_plate", [-5, 16, -8], [5, 18, -6], "mouth")
body.cube("tuft_l", [7, 17, -5], [8.5, 27, 5], "fur", mirror=True)
body.cube("tuft_back", [-5, 17, 7], [5, 27, 8.5], "fur")
body.cube("tuft_top", [-6, 28, -6], [6, 29, 6], "fur")
for i, (x, z) in enumerate(((-6, -6), (-2, -6.5), (2, -6.5), (6, -6), (-6.5, 0), (6.5, 0), (-6, 6), (0, 6.5), (6, 6))):
    body.cube(f"fringe_{i}", [x - 1, 12, z - 1], [x + 1, 15, z + 1], "fur_belly")
for i, (x, z, h, rx, rz) in enumerate(((0, -4, 7, -15, 0), (-3, -1, 6, -5, 15), (3, -1, 6, -5, -15), (0, 2, 8, 10, 0),
                                        (-4, 4, 5, 20, 20), (4, 4, 5, 20, -20))):
    body.cube(f"spine_{i}", [x - 1, 28, z - 1], [x + 1, 28 + h, z + 1], "crystal", rot=[rx, 0, rz], piv=[x, 28, z])
stalk_l = m.bone("eye_stalk_l", "body", [3.5, 26, -5], rot=[-10, 0, -15])
stalk_l.cube("stalk_l_geo", [3, 26, -5.5], [4, 30, -4.5], "fur_belly")
stalk_l.cube("eye_l", [2, 30, -6.5], [5, 33, -3.5], "eye")
m.mirror_bone(stalk_l)

saddle = m.bone("saddle", "body", [0, 28, 0])
saddle.cube("saddle_seat", [-5, 28, -3], [5, 29, 5], "leather")
saddle.cube("saddle_back", [-5, 29, 4], [5, 31, 5], "leather")
saddle.cube("saddle_strap_l", [6.5, 18, -1], [7.5, 28, 1], "leather", mirror=True)

for side, x in (("l", 4), ("r", -4)):
    sgn = 1 if side == "l" else -1
    thigh = m.bone(f"thigh_{side}", "body", [x, 16, 0])
    thigh.cube(f"thigh_{side}_geo", [x - 1.5, 7, -1.5], [x + 1.5, 16, 1.5], "leg")
    thigh.cube(f"knee_{side}", [x - 2, 6, -2], [x + 2, 8, 2], "leg_joint")
    shin = m.bone(f"shin_{side}", f"thigh_{side}", [x, 7, 0])
    shin.cube(f"shin_{side}_geo", [x - 1, 1, -1], [x + 1, 7, 1], "leg")
    shin.cube(f"foot_{side}", [x - 2.5, 0, -3.5], [x + 2.5, 1, 2.5], "foot")
    shin.cube(f"toe_{side}_a", [x - 2.5, 0, -5.5], [x - 1.5, 1, -3.5], "foot")
    shin.cube(f"toe_{side}_b", [x + 1.5, 0, -5.5], [x + 2.5, 1, -3.5], "foot")

m.anim("idle", 3.0, {
    "body": {"position": [0, wave(0.4, 3.0), 0], "rotation": [wave(2, 3.0, 90), 0, wave(2, 6.0)]},
    "eye_stalk_l": {"rotation": [wave(8, 2.0), 0, wave(6, 3.0)]},
    "eye_stalk_r": {"rotation": [wave(8, 2.0, 120), 0, wave(-6, 3.0, 60)]},
    "thigh_l": {"rotation": [wave(2, 3.0), 0, 0]},
    "thigh_r": {"rotation": [wave(-2, 3.0), 0, 0]},
})
m.anim("move", 1.2, {
    "thigh_l": {"rotation": [wave(32, 1.2), 0, 0]},
    "thigh_r": {"rotation": [wave(-32, 1.2), 0, 0]},
    "shin_l": {"rotation": [wave(22, 1.2, 90, 18), 0, 0]},
    "shin_r": {"rotation": [wave(-22, 1.2, 90, 18), 0, 0]},
    "body": {"position": [0, wave(1.0, 0.6, 90), 0], "rotation": [0, 0, wave(5, 1.2)]},
    "eye_stalk_l": {"rotation": [wave(10, 0.6), 0, 0]},
    "eye_stalk_r": {"rotation": [wave(10, 0.6, 60), 0, 0]},
})
m.anim("attack", 0.6, {
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-15, 0, 0]), (0.35, [18, 0, 0]), (0.6, [0, 0, 0])])},
    "eye_stalk_l": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-25, 0, 0]), (0.6, [0, 0, 0])])},
    "eye_stalk_r": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-25, 0, 0]), (0.6, [0, 0, 0])])},
}, loop=False)

# death: the long legs buckle outwards and the body drops between them
m.anim("death", 1.0, {
    "body": {"position": keys([(0, [0, 0, 0]), (0.25, [0, 2, 0]), (0.7, [0, -15, 0]), (0.85, [0, -13, 0]), (1.0, [0, -14, 0])]),
             "rotation": keys([(0, [0, 0, 0]), (0.7, [8, 0, 12]), (1.0, [6, 0, 10])])},
    "thigh_l": {"rotation": keys([(0, [0, 0, 0]), (0.7, [0, 0, 70]), (1.0, [0, 0, 66])])},
    "thigh_r": {"rotation": keys([(0, [0, 0, 0]), (0.7, [0, 0, -70]), (1.0, [0, 0, -66])])},
    "shin_l": {"rotation": keys([(0, [0, 0, 0]), (0.7, [0, 0, -50]), (1.0, [0, 0, -46])])},
    "shin_r": {"rotation": keys([(0, [0, 0, 0]), (0.7, [0, 0, 50]), (1.0, [0, 0, 46])])},
    "eye_stalk_l": {"rotation": keys([(0, [0, 0, 0]), (1.0, [50, 0, 30])])},
    "eye_stalk_r": {"rotation": keys([(0, [0, 0, 0]), (1.0, [50, 0, -30])])},
}, loop=False)

PAL = {
    "fur": "#9fb4c8", "fur_d": "#5a6f86", "fur_l": "#dce8f2",
    "belly": "#c7d5e2", "face": "#7f97ae", "face_d": "#4e6379",
    "mouth": "#2c3b4d", "lip": "#a9bccd",
    "ice_l": "#d6f3ff", "ice": "#86d4f5", "ice_d": "#3d8fc2", "ice_w": "#ffffff",
    "eye_d": "#0d3346", "eye": "#59ecff", "eye_l": "#e9ffff",
    "leg": "#3f5468", "leg_l": "#6d859c", "joint": "#2b3a4b", "foot": "#556d84",
    "leather": "#6b4a2f", "leather_d": "#3e2a1a", "leather_l": "#8f6a46",
}


def face(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.jit(mk.mix(p.c("face"), p.c("face_d"), y / max(1, h - 1) * 0.6), 3))


def mouth(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "north":
                return p.c("lip") if y == 0 else p.c("mouth")
            return p.jit(p.c("face_d"), 3)
        p.fill(rect, px)


def eye_mat(p, c):
    """Glowing eye ball on its stalk: bright iris all round with a dark pupil on the front."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "down":
                return p.c("eye_d")
            if k == "north" and (x, y) == (w // 2, h // 2):
                return (p.c("eye_d"), p.c("eye_d"))
            col = p.c("eye_l") if (x, y) == (0, 0) else p.c("eye")
            return (col, col)
        p.fill(rect, px)


MATS = {
    "fur": lambda p, c: mk.fur(p, c),
    "fur_belly": lambda p, c: mk.fur(p, c, base="belly", dark="fur", light="fur_l"),
    "face": face, "mouth": mouth,
    "crystal": lambda p, c: mk.crystal(p, c),
    "eye": eye_mat,
    "leg": lambda p, c: mk.solid(p, c, "leg", light="leg_l"),
    "leg_joint": lambda p, c: mk.solid(p, c, "joint"),
    "foot": lambda p, c: mk.membrane(p, c, base="foot", dark="joint", light="leg_l", alpha=255),
    "leather": lambda p, c: mk.solid(p, c, "leather", "leather_d", "leather_l"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=88), MATS)
