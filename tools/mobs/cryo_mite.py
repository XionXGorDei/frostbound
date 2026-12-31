#!/usr/bin/env python3
"""Криоклещ (Cryo Mite): a crystal tick that hides in frost crystals and geodes.

A domed abdomen plated like frost crystal with three glowing shards on its back, a small head with a pair of hooked
mandibles and glowing eye dots, six jointed legs. Half a block long; they come in swarms.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("cryo_mite", 64, 64, bounds=(1, 1))
root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 2, 0])
body.cube("abdomen", [-3, 1, -1], [3, 5, 6], "shell")
body.cube("abdomen_top", [-2, 5, 0], [2, 6, 5], "shell_top")
body.cube("thorax", [-2, 1, -3], [2, 4, -1], "shell")
body.cube("shard_a", [-0.5, 5, 1], [1.5, 9, 3], "crystal", rot=[15, 0, -10], piv=[0.5, 5, 2])
body.cube("shard_b", [1, 5, 3], [2.5, 8, 4.5], "crystal", rot=[25, 0, -30], piv=[1.75, 5, 3.75])
body.cube("shard_c", [-2.5, 5, 2], [-1, 7.5, 3.5], "crystal", rot=[-10, 0, 30], piv=[-1.75, 5, 2.75])
head = m.bone("head", "body", [0, 3, -3])
head.cube("head_geo", [-1.5, 1.5, -5], [1.5, 3.5, -3], "shell")
head.cube("eye_l", [0.5, 3, -5.5], [1.5, 4, -4.5], "eye", mirror=True)
mand_l = m.bone("mandible_l", "head", [1, 2, -5])
mand_l.cube("mandible_l_geo", [0.5, 1.5, -7], [1.5, 2.5, -5], "fang", rot=[0, 20, 0], piv=[1, 2, -5])
m.mirror_bone(mand_l)
for i, z in enumerate((-2, 0, 2)):
    leg = m.bone(f"leg{i}_l", "body", [2, 2, z], rot=[0, (i - 1) * -20, 0])
    leg.cube(f"leg{i}_l_upper", [2, 2, z - 0.5], [5, 3, z + 0.5], "leg", rot=[0, 0, 25], piv=[2, 2.5, z])
    leg.cube(f"leg{i}_l_lower", [4.5, -1, z - 0.5], [5.5, 2.5, z + 0.5], "leg_tip")
    m.mirror_bone(leg)

legs = {}
for i in range(3):
    ph = i * 120
    legs[f"leg{i}_l"] = {"rotation": [0, wave(25, 0.4, ph), wave(12, 0.4, ph + 90)]}
    legs[f"leg{i}_r"] = {"rotation": [0, wave(-25, 0.4, ph + 180), wave(-12, 0.4, ph + 270)]}
m.anim("move", 0.4, dict(legs, body={"position": [0, wave(0.3, 0.2), 0]}))
idle_legs = {}
for i in range(3):
    idle_legs[f"leg{i}_l"] = {"rotation": [0, 0, wave(4, 1.6, i * 90)]}
    idle_legs[f"leg{i}_r"] = {"rotation": [0, 0, wave(-4, 1.6, i * 90 + 45)]}
m.anim("idle", 1.6, dict(idle_legs, **{
    "mandible_l": {"rotation": [0, wave(8, 0.8), 0]},
    "mandible_r": {"rotation": [0, wave(-8, 0.8), 0]},
    "body": {"scale": [1, f"1 + {wave(0.03, 1.6)}", 1]},
}))
m.anim("attack", 0.4, {
    "mandible_l": {"rotation": keys([(0, [0, 0, 0]), (0.1, [0, -35, 0]), (0.2, [0, 20, 0]), (0.4, [0, 0, 0])])},
    "mandible_r": {"rotation": keys([(0, [0, 0, 0]), (0.1, [0, 35, 0]), (0.2, [0, -20, 0]), (0.4, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.1, [-15, 0, 0]), (0.2, [10, 0, 0]), (0.4, [0, 0, 0])])},
    "body": {"position": keys([(0, [0, 0, 0]), (0.12, [0, 0.5, -1.5]), (0.4, [0, 0, 0])])},
}, loop=False)

# death: flips onto its back, legs curling and twitching
m.anim("death", 1.0, {
    "rig_root": {"rotation": keys([(0, [0, 0, 0]), (0.3, [0, 0, 90]), (0.55, [0, 0, 180]), (1.0, [0, 0, 180])]),
                 "position": keys([(0, [0, 0, 0]), (0.3, [0, 5, 0]), (0.55, [0, 6, 0]), (1.0, [0, 6, 0])])},
    **{f"leg{i}_{s}": {"rotation": keys([(0, [0, 0, 0]), (0.55, [0, 0, (50 if s == "l" else -50)]),
                                         (0.7, [0, 0, (30 if s == "l" else -30)]), (0.85, [0, 0, (55 if s == "l" else -55)]),
                                         (1.0, [0, 0, (45 if s == "l" else -45)])])}
       for i in range(3) for s in ("l", "r")},
}, loop=False)

PAL = {
    "shell": "#6a5cc0", "shell_d": "#3a2f7a", "shell_l": "#a796ec", "rime": "#efe9ff",
    "ice_l": "#ece4ff", "ice": "#b6a4ff", "ice_d": "#6b57c9", "ice_w": "#ffffff",
    "eye": "#bdfcff", "leg": "#3d3376", "leg_l": "#8a7bd6", "fang": "#efeaff",
}


def shell(p, c):
    mk.plate(p, c, base="shell", dark="shell_d", light="shell_l", rime="rime", frost=0.12)


MATS = {
    "shell": shell,
    "shell_top": lambda p, c: mk.plate(p, c, base="shell_l", dark="shell", light="rime", rime="rime", frost=0.25),
    "crystal": lambda p, c: mk.crystal(p, c),
    "eye": lambda p, c: mk.glow_mat(p, c, base="eye", hot="eye"),
    "fang": lambda p, c: mk.solid(p, c, "fang"),
    "leg": lambda p, c: mk.solid(p, c, "leg", light="leg_l"),
    "leg_tip": lambda p, c: mk.solid(p, c, "leg_l", dark="leg"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=12), MATS)
