#!/usr/bin/env python3
"""Азотный слизень (Nitrogen Slime): a blob of liquid nitrogen around a frozen crystal heart.

Not a cube: a stepped dome of see-through cold liquid with a frost rim, a slowly turning crystal core inside, two
glossy eyes in the front, frost spikes growing from the crown and a spreading cold puddle under it. The model is one
block wide (a size-2 slime); the renderer scales it with the slime's size.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("nitrogen_slime", 128, 128, bounds=(2, 2))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 0, 0])
# a rounded blob: each layer is two crossed slabs (an octagon in plan), the upper ones sagging a little forward
body.cube("jelly_base_x", [-8, 0, -6], [8, 5, 6], "jelly")
body.cube("jelly_base_z", [-6, 0, -8], [6, 5, 8], "jelly")
body.cube("jelly_mid_x", [-7, 5, -5.5], [7, 9, 4.5], "jelly")
body.cube("jelly_mid_z", [-5, 5, -7.5], [5, 9, 6.5], "jelly")
body.cube("jelly_top_x", [-5, 9, -4], [5, 12, 2], "jelly")
body.cube("jelly_top_z", [-3, 9, -6], [3, 12, 4], "jelly")
body.cube("jelly_cap", [-2, 12, -3], [2, 14, 1], "jelly")
body.cube("rim", [-8.5, 0, -6.5], [8.5, 1, 6.5], "rim")
body.cube("drip_a", [5, 0, -8.5], [7, 2, -6.5], "jelly")
body.cube("drip_b", [-7, 0, 5], [-4, 1, 8], "jelly")
face = m.bone("face", "body", [0, 6, -7])
face.cube("eye_l", [1.5, 5, -8.5], [4.5, 9, -7.5], "eye", mirror=True)
face.cube("mouth", [-3, 2, -8.5], [3, 3, -7.5], "mouth")
face.cube("mouth_corner_l", [3, 3, -8.5], [4, 4, -7.5], "mouth", mirror=True)
core = m.bone("core", "body", [0, 7, 0])
core.cube("core_gem", [-2.5, 4, -2.5], [2.5, 9, 2.5], "core", rot=[0, 45, 0], piv=[0, 6.5, 0])
core.cube("core_shard_a", [-1, 8, -1], [1, 12, 1], "core", rot=[25, 0, 20], piv=[0, 8, 0])
core.cube("core_shard_b", [-1, 3, -1], [1, 6, 1], "core", rot=[-20, 0, -25], piv=[0, 6, 0])
crown = m.bone("crown", "body", [0, 13, -1])
crown.cube("spike_a", [-1, 13, -2], [1, 18, 0], "spike", rot=[10, 0, 8], piv=[0, 13, -1])
crown.cube("spike_b", [2, 11, -1], [4, 15, 1], "spike", rot=[0, 0, -30], piv=[3, 11, 0])
crown.cube("spike_c", [-4, 11, -3], [-2, 14, -1], "spike", rot=[-20, 0, 30], piv=[-3, 11, -2])
puddle = m.bone("puddle", "rig_root", [0, 0, 0])
puddle.cube("puddle", [-11, 0, -11], [11, 0.5, 11], "puddle")

m.anim("idle", 2.4, {
    "body": {"scale": [f"1 + {wave(0.035, 2.4)}", f"1 - {wave(0.05, 2.4)}", f"1 + {wave(0.035, 2.4)}"]},
    "core": {"rotation": [0, "query.anim_time * 60", 0], "position": [0, wave(0.4, 2.4, 90), 0]},
    "crown": {"rotation": [wave(4, 2.4, 45), 0, wave(4, 2.4, 135)]},
    "face": {"position": [0, wave(0.3, 2.4, 180), 0]},
})
m.anim("move", 0.8, {
    "body": {"scale": keys([(0, [1.12, 0.82, 1.12]), (0.2, [0.92, 1.18, 0.92]), (0.5, [1.0, 1.0, 1.0]), (0.8, [1.12, 0.82, 1.12])]),
             "position": keys([(0, [0, 0, 0]), (0.2, [0, 3, 0]), (0.5, [0, 1, 0]), (0.8, [0, 0, 0])])},
    "core": {"rotation": [0, "query.anim_time * 180", 0]},
    "crown": {"rotation": keys([(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.5, [6, 0, 0]), (0.8, [0, 0, 0])])},
})
m.anim("attack", 0.6, {
    "body": {"scale": keys([(0, [1, 1, 1]), (0.15, [0.85, 1.2, 1.15]), (0.3, [1.2, 0.85, 0.9]), (0.6, [1, 1, 1])]),
             "position": keys([(0, [0, 0, 0]), (0.15, [0, 1, -3]), (0.6, [0, 0, 0])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.2, [1.3, 1.3, 1.3]), (0.6, [1, 1, 1])])},
}, loop=False)

PAL = {
    "jelly": "#5fc9ec", "jelly_l": "#bff0ff", "jelly_d": "#2b7fb0", "rime": "#eefaff",
    "eye": "#0d1c2b", "eye_l": "#ffffff", "mouth": "#123247",
    "ice_l": "#d9f7ff", "ice": "#8fe2ff", "ice_d": "#3f9fd0", "ice_w": "#ffffff",
    "glow": "#9ff3ff", "glow_l": "#ffffff",
}


def jelly(p, c):
    """See-through liquid: pale highlight on the upper left, deeper colour low, a frosted top edge."""
    f = p.faces(c)
    J, L, D, R = p.c("jelly"), p.c("jelly_l"), p.c("jelly_d"), p.c("rime")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                n = mk.vnoise(x + rect[0], y + rect[1], 3.0, 5)
                col = mk.mix(L, J, 0.35 + n * 0.4)
                if (x + y) % 7 == 0:
                    col = R
                return col + (165,)
            if k == "down":
                return D + (170,)
            t = y / max(1, h - 1)
            col = mk.mix(L, D, t)
            if x <= 1 and y <= 2:
                col = mk.mix(col, (255, 255, 255), 0.6)
            if y == 0:
                col = mk.mix(col, R, 0.5)
            return col + (150,)
        p.fill(rect, px)


def rim(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.c("rime") + (200,) if (x + y) % 3 else p.c("jelly_l") + (200,))


def puddle(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            cx, cy = (w - 1) / 2, (h - 1) / 2
            r = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / max(cx, 1)
            if r > 1:
                return (0, 0, 0, 0)
            a = int(150 * (1 - r) + 40)
            col = p.c("rime") if (x * 7 + y * 3) % 9 == 0 else p.c("jelly_l")
            return col + (a,)
        p.fill(rect, px)


def eye(p, c):
    """Big glossy eye: dark, a white glint top left, a smaller one low right."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            if (x, y) in ((0, 0), (1, 0), (0, 1)):
                return p.c("eye_l")
            if (x, y) == (w - 1, h - 1):
                return mk.mix(p.c("eye"), p.c("eye_l"), 0.5)
            return p.c("eye")
        p.fill(rect, px)


MATS = {
    "jelly": jelly, "rim": rim, "puddle": puddle, "eye": eye,
    "mouth": lambda p, c: mk.solid(p, c, "mouth"),
    "core": lambda p, c: mk.crystal(p, c, alpha=255),
    "spike": lambda p, c: mk.crystal(p, c),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=33), MATS)
