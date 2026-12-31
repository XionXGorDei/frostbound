#!/usr/bin/env python3
"""Скованный ифрит (Chained Blaze): a fire spirit frozen into a cocoon of ice and staked to the ground.

A molten core under a cracked charcoal mask with burning eye slits, a crown of flame tongues, two rings of ember shards
turning in opposite directions and a smouldering tail, all locked in a jagged cluster of ice crystals that grew around
it. Four heavy chains run from the cocoon down to iron stakes driven into the ground around it, so it hangs pinned in
place like a captured beast. The ice is drawn in its own pass after the fire (renderer shell "ice"), so the core glows
through it; when the blaze breaks free the ice bursts, the chains drop slack and only the stakes are left.
"""
import math

import mobkit as mk
from mobkit import keys, wave

m = mk.Model("chained_blaze", 256, 128, bounds=(4, 4))
root = m.bone("rig_root", None, [0, 0, 0])
core = m.bone("core", "rig_root", [0, 18, 0])
core.cube("molten", [-5, 14, -5], [5, 24, 5], "magma")
core.cube("mask", [-4.5, 15, -5.5], [4.5, 23, -5], "mask")
core.cube("jaw_plate", [-4, 13, -5.25], [4, 15, -4.75], "char")
core.cube("tail", [-3, 8, -3], [3, 14, 3], "ember_tail")
core.cube("tail_tip", [-1.5, 5, -1.5], [1.5, 8, 1.5], "ember_tail")
crown = m.bone("crown", "core", [0, 24, 0])
for i, (x, z, rx, rz, h) in enumerate(((0, -3, -15, 0, 6), (-3.5, 0, 0, 20, 5), (3.5, 0, 0, -20, 5), (0, 3.5, 15, 0, 4),
                                        (-2, -2, -10, 15, 4), (2, -2, -10, -15, 4))):
    crown.cube(f"flame_{i}", [x - 1, 24, z - 1], [x + 1, 24 + h, z + 1], "flame", rot=[rx, 0, rz], piv=[x, 24, z])
for ring, y0, phase in (("ring_top", 19, 0), ("ring_low", 8, 60)):
    b = m.bone(ring, "core", [0, y0 + 3, 0])
    for i in range(3):
        a = math.radians(phase + i * 120)
        x, z = round(math.sin(a) * 7.5, 1), round(-math.cos(a) * 7.5, 1)
        b.cube(f"{ring}_shard_{i}", [x - 1, y0, z - 1], [x + 1, y0 + 7, z + 1], "ember", rot=[0, -(phase + i * 120), 15],
               piv=[x, y0 + 3, z])

# the cocoon: a cluster of ice crystals grown around the fire, leaning every way: (base, width, height, rotation)
ice = m.bone("ice", "rig_root", [0, 6, 0])
for i, ((x, z), w, h, rot) in enumerate((((0, 0), 15, 27, [0, 45, 0]), ((-4, 2), 9, 23, [8, 20, 18]), ((5, -2), 9, 25, [-10, 65, -16]),
                                         ((1, 5), 8, 19, [22, 10, -6]), ((-2, -5), 8, 21, [-20, 35, 8]), ((4, 4), 6, 15, [15, 80, -25]),
                                         ((-5, -2), 6, 13, [-6, 55, 30]))):
    ice.cube(f"shard_{i}", [x - w / 2, 4, z - w / 2], [x + w / 2, 4 + h, z + w / 2], "ice", rot=rot, piv=[x, 5, z])
    ice.cube(f"shard_{i}_tip", [x - w / 4, 4 + h, z - w / 4], [x + w / 4, 4 + h + round(w * 0.6), z + w / 4], "ice",
             rot=rot, piv=[x, 5, z])

# stakes driven into the ground around it, and the chains from their rings up to the cocoon
STAKES = ((-19, -17), (19, -18), (18, 19), (-18, 18))
ATTACH = ((-7, 19, -6), (7, 20, -6), (6, 17, 7), (-6, 18, 6))
stakes = m.bone("stakes", "rig_root", [0, 0, 0])
chains = m.bone("chains", "rig_root", [0, 18, 0])
for i, ((sx, sz), (ax, ay, az)) in enumerate(zip(STAKES, ATTACH)):
    stakes.cube(f"mound_{i}", [sx - 3, 0, sz - 3], [sx + 3, 1, sz + 3], "mound")
    stakes.cube(f"stake_{i}", [sx - 1.25, 0, sz - 1.25], [sx + 1.25, 4, sz + 1.25], "iron")
    stakes.cube(f"stake_cap_{i}", [sx - 1.75, 4, sz - 1.75], [sx + 1.75, 5, sz + 1.75], "iron")
    stakes.cube(f"stake_ring_{i}", [sx - 1.5, 5, sz - 0.4], [sx + 1.5, 7.5, sz + 0.4], "link")
    # links along the chain, every other one turned a quarter (wide and thin swapped) so they look interlocked
    dx, dy, dz = ax - sx, ay - 6.5, az - sz
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    rx = math.degrees(math.acos(dy / length))
    ry = math.degrees(math.atan2(dx, dz))
    n = int(length / 2.6)
    for k in range(n):
        t = (k + 0.5) / n
        cx, cy, cz = sx + dx * t, 6.5 + dy * t, sz + dz * t
        w, d = (2.4, 0.7) if k % 2 == 0 else (0.7, 2.4)
        chains.cube(f"link_{i}_{k}", [cx - w / 2, cy - 1.7, cz - d / 2], [cx + w / 2, cy + 1.7, cz + d / 2], "link",
                    rot=[round(rx, 2), round(ry, 2), 0], piv=[round(cx, 3), round(cy, 3), round(cz, 3)])

spin = {"ring_top": {"rotation": [0, "query.anim_time * 60", 0]}, "ring_low": {"rotation": [0, "query.anim_time * -45", 0]}}
m.anim("idle", 3.0, dict(spin, **{
    "core": {"position": [wave(0.3, 0.75), wave(0.4, 3.0), 0], "rotation": [wave(3, 1.5), 0, wave(3, 1.0)]},
    "crown": {"rotation": [wave(7, 1.0), 0, wave(7, 0.75)]},
}))
m.anim("move", 1.0, {
    "ring_top": {"rotation": [0, "query.anim_time * 240", 0]},
    "ring_low": {"rotation": [0, "query.anim_time * -200", 0]},
    "core": {"position": [0, wave(1.0, 1.0), 0], "rotation": [10, 0, wave(5, 1.0)]},
    "crown": {"rotation": [wave(10, 0.5), 0, wave(8, 0.5)]},
})
m.anim("attack", 0.8, dict(spin, **{
    "ring_top": {"rotation": [0, "query.anim_time * 360", 0], "scale": keys([(0, [1, 1, 1]), (0.3, [1.6, 1, 1.6]), (0.8, [1, 1, 1])])},
    "ring_low": {"rotation": [0, "query.anim_time * -360", 0], "scale": keys([(0, [1, 1, 1]), (0.3, [1.6, 1, 1.6]), (0.8, [1, 1, 1])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.25, [1.2, 1.2, 1.2]), (0.8, [1, 1, 1])])},
}), loop=False)
# a blow: the fire jerks inside the ice, the ice and the stakes stay put
m.anim("hurt", 0.35, {
    "core": {"position": keys([(0, [0, 0, 0]), (0.05, [1.2, 0.5, 1]), (0.12, [-0.8, -0.3, -0.5]), (0.22, [0.4, 0, 0.2]), (0.35, [0, 0, 0])]),
             "scale": keys([(0, [1, 1, 1]), (0.05, [1.12, 0.9, 1.12]), (0.35, [1, 1, 1])])},
}, loop=False)
# breaking free: the ice swells and bursts, the chains whip and drop slack, the fire flares
m.anim("break_free", 1.0, {
    "ice": {"scale": keys([(0, [1, 1, 1]), (0.4, [1.08, 1.05, 1.08]), (0.6, [1.25, 1.2, 1.25]), (0.8, [0.01, 0.01, 0.01]),
                           (1.0, [0.01, 0.01, 0.01])])},
    "chains": {"rotation": keys([(0, [0, 0, 0]), (0.55, [6, 0, -4]), (0.7, [-10, 0, 8]), (1.0, [30, 0, 0])]),
               "position": keys([(0, [0, 0, 0]), (0.6, [0, 1, 0]), (1.0, [0, -12, 0])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.5, [0.9, 0.9, 0.9]), (0.7, [1.35, 1.35, 1.35]), (1.0, [1, 1, 1])])},
}, loop=False)
# death: the fire gutters out: the rings fly apart, the crown sinks, the core shrinks to embers and drops
m.anim("death", 1.0, {
    "ring_top": {"scale": keys([(0, [1, 1, 1]), (0.4, [2.0, 1, 2.0]), (0.8, [0.01, 0.01, 0.01]), (1.0, [0.01, 0.01, 0.01])]),
                 "rotation": [0, "query.anim_time * 500", 0]},
    "ring_low": {"scale": keys([(0, [1, 1, 1]), (0.4, [2.2, 1, 2.2]), (0.8, [0.01, 0.01, 0.01]), (1.0, [0.01, 0.01, 0.01])]),
                 "rotation": [0, "query.anim_time * -500", 0]},
    "crown": {"scale": keys([(0, [1, 1, 1]), (0.6, [1, 0.3, 1]), (1.0, [0.5, 0.1, 0.5])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.2, [1.25, 1.25, 1.25]), (1.0, [0.35, 0.35, 0.35])]),
             "position": keys([(0, [0, 0, 0]), (1.0, [0, -10, 0])])},
}, loop=False)

PAL = {
    "magma": "#ff9a2e", "magma_l": "#fff0a8", "magma_d": "#b8380f",
    "char": "#2a1d1a", "char_d": "#140d0b", "char_l": "#4a3530",
    "flame": "#ff8a1f", "flame_l": "#fff4b0", "flame_d": "#c2370f",
    "ember": "#ffb03a", "ember_d": "#8a2a0c",
    "ice": "#a9dcf5", "ice_l": "#e3f6ff", "ice_d": "#5b9cc8", "ice_w": "#ffffff",
    "chain": "#4a4f58", "chain_l": "#8a919c", "chain_d": "#25282e",
    "iron": "#3b3f47", "iron_l": "#6d737d", "iron_d": "#1f2227", "rust": "#6b4a36",
    "mound": "#d9e6f2", "mound_d": "#9fb3c8",
}


def magma(p, c):
    """Molten core: bright cracks of light in darker cooling crust; all of it glows."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h):
            n = mk.vnoise(x + rect[0], y + rect[1], 2.0, 9)
            col = mk.mix(p.c("magma_d"), p.c("magma"), n * 1.4)
            if abs(n - 0.5) < 0.07:
                col = p.c("magma_l")
            return (col, col)
        p.fill(rect, px)


def mask(p, c):
    """Charcoal mask: cracked dark plate with two burning eye slits and a glowing seam."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "north":
                if y == 2 and 1 <= x <= 2 or y == 2 and w - 3 <= x <= w - 2:
                    return (p.c("magma_l"), p.c("magma_l"))
                if x == w // 2 and y >= 3:
                    return (p.c("magma"), p.c("magma"))
            col = p.c("char_l") if (x + 2 * y) % 5 == 0 else p.c("char")
            return p.jit(col, 3)
        p.fill(rect, px)


def link(p, c):
    """A chain link: a dark iron ring with a hole through its broad faces (cut out), lit on its upper edge."""
    f = p.faces(c)
    L, B, D = p.c("chain_l"), p.c("chain"), p.c("chain_d")
    for k, rect in f.items():
        def px(x, y, w, h):
            if w >= 3 and h >= 3 and 0 < x < w - 1 and 0 < y < h - 1:
                return (0, 0, 0, 0)
            return p.jit(L if y == 0 else (D if y == h - 1 else B), 3)
        p.fill(rect, px)


def iron(p, c):
    """Old iron of the stakes: dark, rust in the seams, a lit top edge."""
    f = p.faces(c)
    L, B, D, R = p.c("iron_l"), p.c("iron"), p.c("iron_d"), p.c("rust")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return p.jit(L, 3)
            col = mk.mix(B, D, y / max(1, h))
            if y == 0:
                col = L
            if mk.vnoise(x + rect[0], y + rect[1], 1.5, 71) > 0.8:
                col = mk.mix(col, R, 0.6)
            return p.jit(col, 3)
        p.fill(rect, px)


def ice_shard(p, c):
    """Old clear ice of the cocoon: see-through, a white lit edge, faint cracks, bluer low down."""
    f = p.faces(c)
    L, D, W = p.c("ice_l"), p.c("ice_d"), p.c("ice_w")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return W + (200,)
            if x == 0 or y == 0:
                return mk.mix(L, W, 0.5) + (190,)
            t = y / max(1, h - 1)
            col = mk.mix(L, D, 0.2 + 0.6 * t)
            if abs(mk.vnoise(x + rect[0], y * 0.5 + rect[1], 3.0, 73) - 0.5) < 0.03:
                return W + (170,)
            return col + (95 + int(45 * t),)
        p.fill(rect, px)


MATS = {
    "magma": magma, "mask": mask, "link": link, "iron": iron, "ice": ice_shard,
    "mound": lambda p, c: mk.solid(p, c, "mound", "mound_d", "ice_w"),
    "char": lambda p, c: mk.solid(p, c, "char", "char_d", "char_l"),
    "flame": lambda p, c: mk.flame(p, c),
    "ember": lambda p, c: mk.flame(p, c, hot="flame_l", base="ember", dark="ember_d"),
    "ember_tail": lambda p, c: mk.flame(p, c, hot="ember", base="flame_d", dark="char"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=211), MATS)
