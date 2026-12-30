#!/usr/bin/env python3
"""Сердце Зимы (Heart of Winter), phase 1: a frozen heart in its shell of ice.

A real heart, frozen blue-violet with rime on top and glowing veins of cold under the skin, its great vessels torn
off at the top, ice crystals grown through it in every direction. It beats (a double "lub-dub" pulse), turns slowly
and bobs in the air; six ice shards and four floating ice gems circle it in opposite directions, and torn frozen
arteries hang under it in two joints, ending in icicles of frozen blood. In phase 2 the heart sits in the chest of the body of ice (heart_golem.py paints the same flesh).
About 1.6 blocks across without the rings, 2.6 with them (renderer scale 1.2).
"""
import math

import mobkit as mk
from mobkit import keys, wave

m = mk.Model("winter_heart", 128, 128, bounds=(4, 4))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 16, 0])
heart = m.bone("heart", "body", [0, 15, 0])
K = 1.2


def S(v):
    """A point of the heart scaled by K around its centre (0, 15, 0)."""
    return [round(v[0] * K, 2), round(15 + (v[1] - 15) * K, 2), round(v[2] * K, 2)]


_cube = heart.cube
heart.cube = lambda name, frm, to, mat, rot=None, piv=None, **kw: _cube(name, S(frm), S(to), mat, rot, S(piv) if piv else None, **kw)

# the heart: ventricles tilted to one side with a narrowing apex, two atria at the top, great vessels torn off
tilt = dict(rot=[0, 0, -15], piv=[0, 14, 0])
heart.cube("ventricles", [-6, 9, -5], [6, 20, 5], "flesh", **tilt)
heart.cube("apex", [-4, 5, -4], [4, 9, 4], "flesh", **tilt)
heart.cube("apex_tip", [-2, 3, -2.5], [2, 5, 2.5], "flesh", **tilt)
heart.cube("atrium_a", [3, 17, -4], [8, 22, 3], "flesh", rot=[0, 0, 10], piv=[5, 19, 0])
heart.cube("atrium_b", [-8, 16, -3], [-3, 21, 4], "flesh", rot=[0, 0, -8], piv=[-5, 19, 0])
heart.cube("aorta", [-2.5, 20, -3], [2.5, 27, 2], "vessel", rot=[-10, 0, 0], piv=[0, 20, 0])
heart.cube("aorta_arch", [-2.5, 26, -2], [7, 30, 2.5], "vessel", rot=[0, 0, -15], piv=[0, 27, 0])
heart.cube("aorta_branch_a", [4.5, 29, -1], [6.5, 32, 1], "vessel_end", rot=[0, 0, -15], piv=[0, 27, 0])
heart.cube("aorta_branch_b", [1, 29.5, -1], [3, 32.5, 1], "vessel_end", rot=[0, 0, -15], piv=[0, 27, 0])
heart.cube("pulmonary", [-6, 20, -4.5], [-2, 26, -0.5], "vessel", rot=[-12, 0, 18], piv=[-3, 20, -2])
heart.cube("vena", [-6.5, 21, 0.5], [-3, 27, 4], "vessel", rot=[8, 0, -8], piv=[-4, 21, 2])

# ice crystals grown through the heart: (base point, width, length, rotation about the base)
CRYSTALS = (
    ((3, 25, 1), 3.5, 10, [10, 0, -25]),
    ((-4, 22, 2), 3.0, 8, [15, 0, 35]),
    ((7, 13, 1), 3.5, 9, [0, 0, -72]),
    ((-7, 11, 1), 3.0, 7, [5, 0, 78]),
    ((0, 18, 5), 3.5, 9, [58, 0, 8]),
    ((0, 5, 0), 3.0, 6, [0, 0, 168]),
)
crystals = m.bone("crystals", "heart", [0, 15, 0])
for i, (base, w, ln, rot) in enumerate(CRYSTALS):
    bx, by, bz = S(base)
    crystals.cube(f"crystal_{i}", [bx - w / 2, by - 1, bz - w / 2], [bx + w / 2, by + ln, bz + w / 2], "crystal",
                  rot=rot, piv=[bx, by, bz])
    t = round(w / 4, 2)
    crystals.cube(f"crystal_{i}_tip", [bx - t, by + ln, bz - t], [bx + t, by + ln + round(w * 0.9), bz + t], "crystal_tip",
                  rot=rot, piv=[bx, by, bz])

# frozen arteries torn loose, hanging under the heart in two joints, each ending in an icicle of frozen blood
ARTERIES = ((-3.5, 6, -1, 7, 6), (3, 5, 1.5, 9, 7), (0.5, 4, -3, 6, 5), (-1.5, 5, 3, 8, 6))
for i, (x, y, z, la, lb) in enumerate(ARTERIES):
    a = m.bone(f"tendril_{i}", "body", [x, y, z])
    a.cube(f"artery_{i}_a", [x - 1, y - la, z - 1], [x + 1, y, z + 1], "vessel")
    b = m.bone(f"tendril_{i}_b", f"tendril_{i}", [x, y - la, z])
    b.cube(f"artery_{i}_b", [x - 0.75, y - la - lb, z - 0.75], [x + 0.75, y - la, z + 0.75], "vessel")
    b.cube(f"artery_{i}_tip", [x - 0.4, y - la - lb - 3, z - 0.4], [x + 0.4, y - la - lb, z + 0.4], "icicle")

# the shell: six ice shards circling the heart, and four floating ice gems on a tilted inner ring
outer = m.bone("ring_outer", "rig_root", [0, 16, 0])
for i in range(6):
    ang = i * 60
    a = math.radians(ang)
    x, z = round(math.sin(a) * 17, 1), round(-math.cos(a) * 17, 1)
    lean = 28 if i % 2 else -28
    outer.cube(f"shard_{i}", [x - 1.25, 12.5, z - 1.25], [x + 1.25, 19, z + 1.25], "crystal_tip", rot=[0, 45 - ang, lean], piv=[x, 16, z])
    outer.cube(f"shard_{i}_tip", [x - 0.6, 19, z - 0.6], [x + 0.6, 21.5, z + 0.6], "crystal_tip", rot=[0, 45 - ang, lean], piv=[x, 16, z])
    outer.cube(f"shard_{i}_foot", [x - 0.5, 10.5, z - 0.5], [x + 0.5, 12.5, z + 0.5], "crystal_tip", rot=[0, 45 - ang, lean], piv=[x, 16, z])
inner = m.bone("ring_inner", "rig_root", [0, 16, 0], rot=[15, 0, -10])
for i in range(4):
    a = math.radians(i * 90 + 45)
    x, z = round(math.sin(a) * 12.5, 1), round(-math.cos(a) * 12.5, 1)
    inner.cube(f"gem_{i}", [x - 1.75, 14.25, z - 1.75], [x + 1.75, 17.75, z + 1.75], "gem", rot=[45, 0, 35], piv=[x, 16, z])


def beats(length, period):
    """A double heartbeat (lub-dub) every period seconds, as scale keys over the whole loop."""
    pts = []
    t = 0.0
    while t < length - 1e-6:
        for dt, s in ((0, 1.0), (0.08, 1.11), (0.2, 0.98), (0.3, 1.06), (0.45, 1.0)):
            pts.append((round(t + dt, 3), [s, s, s]))
        t += period
    pts.append((length, [1, 1, 1]))
    return keys(pts)


def tendrils(speed):
    """The arteries sway, the lower joints trailing behind the upper ones (periods divide both loop lengths)."""
    out = {}
    for i, (px, pz, ph) in enumerate(((3, 6, 0), (6, 9, 120), (2, 6, 240), (9, 18, 300))):
        out[f"tendril_{i}"] = {"rotation": [wave(8, px / speed, ph), 0, wave(6, pz / speed, ph + 40)]}
        out[f"tendril_{i}_b"] = {"rotation": [wave(14, px / speed, ph - 60), 0, wave(10, pz / speed, ph - 20)]}
    return out


m.anim("idle", 18.0, dict(tendrils(1), **{
    "body": {"position": [0, wave(1.2, 9.0), 0], "rotation": [0, "query.anim_time * 20", 0]},
    "heart": {"scale": beats(18.0, 1.2)},
    "ring_outer": {"rotation": [0, "query.anim_time * 40", 0]},
    "ring_inner": {"rotation": [0, "query.anim_time * -60", 0]},
}))
m.anim("move", 9.0, dict(tendrils(2), **{
    "body": {"position": [0, wave(1.0, 4.5), 0], "rotation": [0, "query.anim_time * 40", 0]},
    "heart": {"scale": beats(9.0, 0.75)},
    "ring_outer": {"rotation": [0, "query.anim_time * 80", 0]},
    "ring_inner": {"rotation": [0, "query.anim_time * -120", 0]},
}))
m.anim("attack", 1.0, {
    "ring_outer": {"scale": keys([(0, [1, 1, 1]), (0.3, [1.4, 1.15, 1.4]), (1.0, [1, 1, 1])])},
    "ring_inner": {"scale": keys([(0, [1, 1, 1]), (0.25, [1.55, 1.25, 1.55]), (1.0, [1, 1, 1])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.15, [1.35, 1.35, 1.35]), (0.4, [0.92, 0.92, 0.92]), (1.0, [1, 1, 1])])},
    "crystals": {"scale": keys([(0, [1, 1, 1]), (0.2, [1.18, 1.18, 1.18]), (1.0, [1, 1, 1])])},
}, loop=False)

# the shell breaks: the rings fly apart, the crystals burst, the heart flutters, sinks and freezes still; the body of
# ice rises where it falls (the Java side spawns it when this ends)
m.anim("death", 2.0, {
    "ring_outer": {"scale": keys([(0, [1, 1, 1]), (0.5, [1.6, 1.3, 1.6]), (1.2, [2.6, 2.0, 2.6]), (1.6, [0.01, 0.01, 0.01]), (2.0, [0.01, 0.01, 0.01])]),
                   "rotation": [0, "query.anim_time * 260", 0]},
    "ring_inner": {"scale": keys([(0, [1, 1, 1]), (0.4, [1.8, 1.5, 1.8]), (1.0, [2.8, 2.2, 2.8]), (1.4, [0.01, 0.01, 0.01]), (2.0, [0.01, 0.01, 0.01])]),
                   "rotation": [0, "query.anim_time * -320", 0]},
    "crystals": {"scale": keys([(0, [1, 1, 1]), (0.3, [1.3, 1.3, 1.3]), (0.9, [1.1, 1.1, 1.1]), (1.3, [0.01, 0.01, 0.01]), (2.0, [0.01, 0.01, 0.01])])},
    "heart": {"scale": keys([(t, [s_, s_, s_]) for t, s_ in ((0, 1.0), (0.1, 1.2), (0.2, 0.95), (0.3, 1.18), (0.4, 0.95), (0.55, 1.12),
                                                              (0.7, 0.96), (0.95, 1.05), (1.3, 0.98), (2.0, 0.9))])},
    "body": {"position": keys([(0, [0, 0, 0]), (0.6, [0, 2, 0]), (1.6, [0, -10, 0]), (2.0, [0, -14, 0])]),
             "rotation": keys([(0, [0, 0, 0]), (0.6, [0, 90, 0]), (1.4, [25, 150, 10]), (2.0, [35, 170, 15])])},
}, loop=False)

PAL = {
    "flesh": "#5a6cc2", "flesh_d": "#2e3a82", "flesh_l": "#9babf0", "rime": "#e4f2ff", "rime_d": "#b4cdee",
    "vein": "#86f4ff", "vein_d": "#2a9fd6",
    "vessel": "#3c4a92", "vessel_d": "#1f275c", "vessel_l": "#7584cc", "vessel_in": "#10152f",
    "ice_l": "#c4f1ff", "ice": "#7ed4fb", "ice_d": "#3f9de0", "ice_dd": "#2a6cc0", "ice_w": "#f4fdff",
}


def flesh(p, c, base="flesh", dark="flesh_d", light="flesh_l"):
    """Frozen heart muscle: mottled blue-violet, rime crust on top, glowing veins of cold branching under the skin."""
    f = p.faces(c)
    B, D, L, R, Rd, V, Vd = (p.c(k) for k in (base, dark, light, "rime", "rime_d", "vein", "vein_d"))
    for k, rect in f.items():
        ox, oy = rect[0] * 1.3, rect[1] * 1.3

        def px(x, y, w, h, k=k):
            n = mk.vnoise(x + ox, y + oy, 3.0, 11)
            col = mk.mix(D, B, 0.35 + n)
            if k != "down" and y == 0:
                col = mk.mix(col, L, 0.45)
            ridge = abs(mk.vnoise(x + ox + 50, y + oy * 0.6, 4.5, 23) - 0.5)
            if ridge < 0.05:
                return (V, V)
            if ridge < 0.08:
                return (mk.mix(col, Vd, 0.6), mk.mix(Vd, V, 0.3))
            frost = mk.vnoise(x + ox + 9, y + oy + 4, 2.5, 37) + (0.3 if k == "up" else (0.12 if y < 2 else 0.0))
            if frost > 0.86:
                return p.jit(R, 3)
            if frost > 0.78:
                return p.jit(Rd, 3)
            return p.jit(col, 3)
        p.fill(rect, px)


def vessel(p, c, end=False):
    """Great vessel: ribbed frozen wall with rime rings; a torn end shows the dark hollow inside on top."""
    f = p.faces(c)
    B, D, L, R, I = (p.c(k) for k in ("vessel", "vessel_d", "vessel_l", "rime", "vessel_in"))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                if 0 < x < w - 1 and 0 < y < h - 1:
                    return I
                return p.jit(R, 3)
            if end and y == 0:
                return p.jit(R, 3)
            col = mk.mix(L, B, 0.3 + 0.7 * min(1, x / max(1, w - 1) * 1.5))
            if (y + (2 if k in ("east", "west") else 0)) % 4 == 0:
                col = mk.mix(col, R, 0.55)
            if x == w - 1:
                col = mk.mix(col, D, 0.4)
            return p.jit(col, 3)
        p.fill(rect, px)


MATS = {
    "flesh": flesh,
    "vessel": lambda p, c: vessel(p, c),
    "vessel_end": lambda p, c: vessel(p, c, end=True),
    "crystal": lambda p, c: mk.facet(p, c),
    "crystal_tip": lambda p, c: mk.facet(p, c, glow="tip"),
    "icicle": lambda p, c: mk.facet(p, c, glow=False),
    "gem": lambda p, c: mk.facet(p, c),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=2026), MATS)
