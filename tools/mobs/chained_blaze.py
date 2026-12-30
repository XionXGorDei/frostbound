#!/usr/bin/env python3
"""Скованный ифрит (Chained Blaze): the fire spirit frozen into a block of ice in the ice fortress keep.

A molten core under a cracked charcoal mask with burning eye slits, a crown of flame tongues, two rings of ember shards
turning in opposite directions and a smouldering tail, all inside a clear block of old ice hung on four chains. When
it breaks free the renderer hides the "ice" and "chains" bones. The block is 1.25 blocks wide.
"""
import math

import mobkit as mk
from mobkit import keys, wave

m = mk.Model("chained_blaze", 128, 128, bounds=(3, 4))
root = m.bone("rig_root", None, [0, 0, 0])
core = m.bone("core", "rig_root", [0, 14, 0])
core.cube("molten", [-5, 10, -5], [5, 20, 5], "magma")
core.cube("mask", [-4.5, 11, -5.5], [4.5, 19, -5], "mask")
core.cube("jaw_plate", [-4, 9, -5.25], [4, 11, -4.75], "char")
core.cube("tail", [-3, 4, -3], [3, 10, 3], "ember_tail")
core.cube("tail_tip", [-1.5, 1, -1.5], [1.5, 4, 1.5], "ember_tail")
crown = m.bone("crown", "core", [0, 20, 0])
for i, (x, z, rx, rz, h) in enumerate(((0, -3, -15, 0, 6), (-3.5, 0, 0, 20, 5), (3.5, 0, 0, -20, 5), (0, 3.5, 15, 0, 4),
                                        (-2, -2, -10, 15, 4), (2, -2, -10, -15, 4))):
    crown.cube(f"flame_{i}", [x - 1, 20, z - 1], [x + 1, 20 + h, z + 1], "flame", rot=[rx, 0, rz], piv=[x, 20, z])
for ring, y0, phase in (("ring_top", 15, 0), ("ring_low", 4, 60)):
    b = m.bone(ring, "core", [0, y0 + 3, 0])
    for i in range(3):
        a = math.radians(phase + i * 120)
        x, z = round(math.sin(a) * 7.5, 1), round(-math.cos(a) * 7.5, 1)
        b.cube(f"{ring}_shard_{i}", [x - 1, y0, z - 1], [x + 1, y0 + 7, z + 1], "ember", rot=[0, -(phase + i * 120), 15],
               piv=[x, y0 + 3, z])
ice = m.bone("ice", "rig_root", [0, 0, 0])
ice.cube("ice_block", [-10, 0, -10], [10, 26, 10], "ice")
chains = m.bone("chains", "ice", [0, 26, 0])
for i, (x, z) in enumerate(((-9, -9), (9, -9), (-9, 9), (9, 9))):
    chains.cube(f"chain_{i}_a", [x - 0.5, 26, z - 0.5], [x + 0.5, 34, z + 0.5], "chain")
    chains.cube(f"chain_{i}_b", [x - 0.5, 34, z - 0.5], [x + 0.5, 42, z + 0.5], "chain")

spin = {"ring_top": {"rotation": [0, "query.anim_time * 60", 0]}, "ring_low": {"rotation": [0, "query.anim_time * -45", 0]}}
m.anim("idle", 3.0, dict(spin, **{
    "core": {"position": [wave(0.3, 0.7), wave(0.5, 3.0), 0], "rotation": [wave(3, 1.5), 0, wave(4, 0.9)]},
    "crown": {"rotation": [wave(6, 1.0), 0, wave(6, 1.3)]},
    "chains": {"rotation": [wave(1.5, 0.7), 0, wave(1.5, 0.9)]},
}))
m.anim("move", 1.0, {
    "ring_top": {"rotation": [0, "query.anim_time * 240", 0]},
    "ring_low": {"rotation": [0, "query.anim_time * -200", 0]},
    "core": {"position": [0, wave(1.0, 1.0), 0], "rotation": [10, 0, wave(5, 1.0)]},
    "crown": {"rotation": [wave(10, 0.5), 0, wave(8, 0.7)]},
})
m.anim("attack", 0.8, dict(spin, **{
    "ring_top": {"rotation": [0, "query.anim_time * 360", 0], "scale": keys([(0, [1, 1, 1]), (0.3, [1.6, 1, 1.6]), (0.8, [1, 1, 1])])},
    "ring_low": {"rotation": [0, "query.anim_time * -360", 0], "scale": keys([(0, [1, 1, 1]), (0.3, [1.6, 1, 1.6]), (0.8, [1, 1, 1])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.25, [1.2, 1.2, 1.2]), (0.8, [1, 1, 1])])},
}), loop=False)
m.anim("break_free", 1.0, {
    "ice": {"scale": keys([(0, [1, 1, 1]), (0.4, [1.08, 1.05, 1.08]), (0.6, [1.2, 1.15, 1.2]), (1.0, [0.01, 0.01, 0.01])])},
    "core": {"scale": keys([(0, [1, 1, 1]), (0.5, [0.9, 0.9, 0.9]), (0.7, [1.3, 1.3, 1.3]), (1.0, [1, 1, 1])])},
}, loop=False)

PAL = {
    "magma": "#ff9a2e", "magma_l": "#fff0a8", "magma_d": "#b8380f",
    "char": "#2a1d1a", "char_d": "#140d0b", "char_l": "#4a3530",
    "flame": "#ff8a1f", "flame_l": "#fff4b0", "flame_d": "#c2370f",
    "ember": "#ffb03a", "ember_d": "#8a2a0c",
    "ice": "#a9dcf5", "ice_l": "#e3f6ff", "ice_d": "#5b9cc8", "ice_w": "#ffffff",
    "chain": "#4a4f58", "chain_l": "#7d848f",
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


def chain(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.c("chain_l") if y % 3 == 0 else (p.c("chain") if y % 3 == 1 else (20, 22, 26, 0)))


MATS = {
    "magma": magma, "mask": mask, "chain": chain,
    "char": lambda p, c: mk.solid(p, c, "char", "char_d", "char_l"),
    "flame": lambda p, c: mk.flame(p, c),
    "ember": lambda p, c: mk.flame(p, c, hot="flame_l", base="ember", dark="ember_d"),
    "ember_tail": lambda p, c: mk.flame(p, c, hot="ember", base="flame_d", dark="char"),
    "ice": lambda p, c: mk.ice_block(p, c, alpha=110),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=211), MATS)
