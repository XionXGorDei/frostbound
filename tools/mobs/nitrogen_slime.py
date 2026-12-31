#!/usr/bin/env python3
"""Азотный слизень (Nitrogen Slime): a cube of jellied liquid nitrogen around a frozen crystal heart.

The slime shape everyone knows (a see-through cube with something inside), made cold: a pale cyan jelly with a frosted
rim on every edge and little bubbles of vapour, inside it a slowly turning crystal that glows and two dark eyes with a
glint and a smile on its front face; clusters of frost crystals have grown out of its upper corners. The jelly is drawn in its
own pass after the glow (renderer shell "jelly"), so the core shines through it. The model is one block wide (a size-2
slime); the renderer scales it with the slime's size.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("nitrogen_slime", 128, 64, bounds=(2, 2))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 0, 0])
jelly = m.bone("jelly", "body", [0, 0, 0])
jelly.cube("jelly_cube", [-8, 0, -8], [8, 16, 8], "jelly")
core = m.bone("core", "body", [0, 7, 0])
core.cube("core_gem", [-3, 4, -3], [3, 10, 3], "core", rot=[35, 45, 0], piv=[0, 7, 0])
core.cube("core_heart", [-1.5, 5.5, -1.5], [1.5, 8.5, 1.5], "core_hot", rot=[35, 45, 0], piv=[0, 7, 0])
face = m.bone("face", "body", [0, 8, -8])
face.cube("eye_l", [1.2, 7.5, -8.35], [4.2, 11.5, -8.05], "eye", mirror=True)
face.cube("mouth", [-2, 4.5, -8.35], [2, 5.5, -8.05], "mouth")
face.cube("mouth_corner_l", [2, 5.5, -8.35], [3, 6.5, -8.05], "mouth", mirror=True)
frost = m.bone("frost", "body", [0, 16, 0])
# thin frost spikes grown out of three of the upper corners, two to a corner, leaning outwards (never on top of the middle)
for i, ((x, z), rot, h) in enumerate((((-7, -7), [-25, 0, 25], 6), ((7, -6.5), [-20, 0, -30], 5), ((6.5, 7), [25, 0, -25], 6))):
    frost.cube(f"crystal_{i}", [x - 0.8, 14, z - 0.8], [x + 0.8, 14 + h, z + 0.8], "crystal_tip", rot=rot, piv=[x, 15, z])
    frost.cube(f"crystal_{i}_b", [x - 0.6, 14, z - 0.6], [x + 0.6, 13 + h * 0.6, z + 0.6], "crystal_tip",
               rot=[rot[0] * 0.3, 30, rot[2] * 1.7], piv=[x, 15, z])

blink = keys([(0, [1, 1, 1]), (2.2, [1, 1, 1]), (2.27, [1, 0.1, 1]), (2.34, [1, 1, 1]), (2.4, [1, 1, 1])])
m.anim("idle", 2.4, {
    "body": {"scale": [f"1 + {wave(0.035, 2.4)}", f"1 - {wave(0.045, 2.4)}", f"1 + {wave(0.035, 2.4)}"]},
    "core": {"rotation": [0, "query.anim_time * 75", 0], "position": [0, wave(0.5, 2.4, 90), 0]},
    "face": {"position": [0, wave(0.3, 2.4, 180), 0], "scale": blink},
    "frost": {"rotation": [wave(2, 2.4, 45), 0, wave(2, 2.4, 135)]},
})
m.anim("move", 0.8, {
    "body": {"scale": keys([(0, [1.15, 0.8, 1.15]), (0.2, [0.9, 1.2, 0.9]), (0.5, [1.0, 1.0, 1.0]), (0.8, [1.15, 0.8, 1.15])]),
             "position": keys([(0, [0, 0, 0]), (0.2, [0, 3, 0]), (0.5, [0, 1, 0]), (0.8, [0, 0, 0])])},
    "core": {"rotation": [0, "query.anim_time * 225", 0], "position": keys([(0, [0, -1, 0]), (0.2, [0, 1.5, 0]), (0.8, [0, -1, 0])])},
    "face": {"position": keys([(0, [0, -1, 0]), (0.2, [0, 1, 0]), (0.8, [0, -1, 0])])},
})
m.anim("attack", 0.6, {
    "body": {"scale": keys([(0, [1, 1, 1]), (0.15, [0.85, 1.2, 1.15]), (0.3, [1.2, 0.85, 0.9]), (0.6, [1, 1, 1])]),
             "position": keys([(0, [0, 0, 0]), (0.15, [0, 1, -3]), (0.6, [0, 0, 0])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.2, [1.35, 1.35, 1.35]), (0.6, [1, 1, 1])])},
}, loop=False)
m.anim("hurt", 0.4, {
    "body": {"scale": keys([(0, [1, 1, 1]), (0.06, [1.18, 0.78, 1.18]), (0.16, [0.9, 1.12, 0.9]), (0.26, [1.05, 0.96, 1.05]),
                             (0.4, [1, 1, 1])])},
    "face": {"scale": keys([(0, [1, 1, 1]), (0.06, [1.2, 0.3, 1]), (0.25, [1, 1, 1])])},
}, loop=False)
# death: flattens into a frozen puddle, the core cracks and goes out
m.anim("death", 1.0, {
    "body": {"scale": keys([(0, [1, 1, 1]), (0.15, [0.85, 1.25, 0.85]), (0.45, [1.55, 0.18, 1.55]), (1.0, [1.6, 0.12, 1.6])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.3, [1.3, 1.3, 1.3]), (0.6, [0.01, 0.01, 0.01]), (1.0, [0.01, 0.01, 0.01])])},
    "face": {"scale": keys([(0, [1, 1, 1]), (0.3, [1, 0.2, 1]), (1.0, [1, 0.2, 1])])},
    "frost": {"rotation": keys([(0, [0, 0, 0]), (0.45, [15, 0, -10]), (1.0, [15, 0, -10])])},
}, loop=False)

PAL = {
    "jelly": "#5cc6ef", "jelly_l": "#b9ecff", "jelly_d": "#2f86c0", "rime": "#eaf8ff",
    "eye": "#05090f", "eye_l": "#ffffff", "mouth": "#0b2233",
    "ice_l": "#d2f3ff", "ice": "#8cd1f4", "ice_d": "#4c92cf", "ice_dd": "#2a5ea5", "ice_w": "#f4fdff",
    "core": "#9ff2ff", "core_l": "#ffffff", "core_d": "#3fb8e6",
}


def jelly_mat(p, c):
    """See-through nitrogen jelly: clear in the middle, a frosted rim along every edge, a glint up on the left, deeper
    colour low down, a few bubbles of vapour."""
    f = p.faces(c)
    J, L, D, R = p.c("jelly"), p.c("jelly_l"), p.c("jelly_d"), p.c("rime")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            edge = min(x, y, w - 1 - x, h - 1 - y)
            if edge == 0:
                return R + (205,)
            if edge == 1:
                return mk.mix(R, J, 0.55) + (170,)
            t = y / max(1, h - 1) if k not in ("up", "down") else 0.3
            col = mk.mix(L, D, 0.25 + t * 0.6)
            a = 88 + int(t * 34)
            if k not in ("up", "down") and 1 < x < 5 and 1 < y < 4:
                return mk.mix(col, (255, 255, 255), 0.65) + (190,)
            n = mk.vnoise(x + rect[0], y + rect[1], 1.3, 61)
            if n > 0.88:
                return mk.mix(col, L, 0.7) + (160,)
            if k == "up" and (x * 3 + y * 5) % 11 == 0:
                return R + (180,)
            return col + (a,)
        p.fill(rect, px)


def eye(p, c):
    """Glossy dark eye: a white glint up on the left, a smaller one low on the right."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            if (x, y) == (0, 0) and w > 1 and h > 1:
                return p.c("eye_l")
            return p.c("eye")
        p.fill(rect, px)


MATS = {
    "jelly": jelly_mat, "eye": eye,
    "mouth": lambda p, c: mk.solid(p, c, "mouth"),
    "core": lambda p, c: mk.facet(p, c, "core_l", "core", "core_d", "ice_dd", "core_l"),
    "core_hot": lambda p, c: mk.glow_mat(p, c, "core", "core_l"),
    "crystal": lambda p, c: mk.facet(p, c),
    "crystal_tip": lambda p, c: mk.facet(p, c, glow="tip"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=33), MATS)
