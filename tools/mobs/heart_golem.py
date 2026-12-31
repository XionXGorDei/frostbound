#!/usr/bin/env python3
"""Тело Сердца Зимы (Heart of Winter, phase 2): the wendigo of the deep cold the heart raises around itself.

Gaunt and hunched, taller than a frostmaw with its antlers: beast legs bent backwards at the hock, a spine that arches
into a hump bristling with ice, a cage of bare ribs with the frozen heart of phase 1 beating in the dark behind them,
arms so long that their black claws drag in the snow, and on a crooked neck the skull of a giant elk with deep-set
burning eyes, a jaw full of ice fangs and huge branching antlers whose tines end in glowing crystal. Rags of frozen
hide hang from its shoulders. Everything is laid out in its final pose with mobkit.bar between joint points; bones
only give the joints to turn about.

Rotation signs (Blockbench x): parts that point forward from their joint (head, jaw) lift with +x and drop with -x,
so the jaw opens with -x; parts that hang (arms, legs, claws) swing forward with +x; the hunched body leans back with +x.
"""
import math

import mobkit as mk
from mobkit import bar, keys, wave
from winter_heart import flesh, vessel

m = mk.Model("heart_golem", 256, 256, bounds=(7, 8))
root = m.bone("rig_root", None, [0, 0, 0])
hips = m.bone("hips", "rig_root", [0, 40, 5])
hips.cube("pelvis", [-7, 37, 1], [7, 44.5, 9.5], "bone")
hips.cube("pelvis_crest_l", [4, 41, 0], [8, 45, 7], "bone", rot=[0, 0, -20], piv=[6, 43, 4], mirror=True)

# ------------------------------------------------------------------ legs: digitigrade, the hock bent backwards
H, K, A, T = (5, 40, 5), (6, 27, -2), (6, 12, 7), (6, 2, 3)
leg_l = m.bone("leg_l", "hips", list(H))
bar(leg_l, "thigh_l", H, K, 7, 6.5, mat="flesh_dark", extend=1.5)
leg_l.cube("thigh_rags_l", [8.5, 27, -2], [9.5, 41, 7], "hide", rot=[-20, 0, -6], piv=[9, 41, 3])
shin_l = m.bone("shin_l", "leg_l", list(K))
shin_l.cube("knee_l", [K[0] - 2.5, K[1] - 2.5, K[2] - 2.5], [K[0] + 2.5, K[1] + 2.5, K[2] + 2.5], "bone")
bar(shin_l, "shin_l_geo", K, A, 4.6, mat="flesh_dark", extend=1.0)
bar(shin_l, "knee_spike_l", K, (K[0] + 1, K[1] + 5, K[2] - 6), 1.8, mat="crystal_tip")
foot_l = m.bone("foot_l", "shin_l", list(A))
foot_l.cube("hock_l", [A[0] - 2, A[1] - 2, A[2] - 2], [A[0] + 2, A[1] + 2, A[2] + 2], "bone")
bar(foot_l, "cannon_l", A, T, 3.2, mat="bone", extend=1.0)
for i, (tx, tz) in enumerate(((-1.6, -6), (0, -6.6), (1.6, -6))):
    bar(foot_l, f"toe_{i}_l", T, (T[0] + tx, 0.6, T[2] + tz), 1.4, mat="claw", extend=0.4)
bar(foot_l, "dewclaw_l", T, (T[0], 1.2, T[2] + 4), 1.2, mat="claw")
m.mirror_bone(leg_l)
m.mirror_bone(shin_l, parent="leg_r")
m.mirror_bone(foot_l, parent="shin_r")

# ------------------------------------------------------------------ the body: spine, ribs, the heart
body = m.bone("body", "hips", [0, 43, 6])
SPINE = [(0, 44, 8), (0, 52, 9.5), (0, 60, 8), (0, 66, 4), (0, 70, -2)]
bar(body, "belly", (0, 43, 4.5), (0, 52, 3), 8, 6.5, mat="flesh_dark", extend=1)
for i in range(len(SPINE) - 1):
    bar(body, f"spine_{i}", SPINE[i], SPINE[i + 1], 2.6, mat="bone", extend=0.8)
spikes = m.bone("spikes", "body", [0, 62, 7])
for i, (t, ln, w, lean_deg) in enumerate(((0.15, 5, 2.0, 30), (0.4, 8, 2.6, 25), (0.6, 10, 3.0, 15), (0.78, 9, 2.8, 5), (0.92, 6, 2.2, -10))):
    seg = t * (len(SPINE) - 1)
    k = min(int(seg), len(SPINE) - 2)
    fr = seg - k
    p = [SPINE[k][j] + (SPINE[k + 1][j] - SPINE[k][j]) * fr for j in range(3)]
    body.cube(f"vertebra_{i}", [p[0] - 1.8, p[1] - 1.2, p[2] - 1.2], [p[0] + 1.8, p[1] + 1.2, p[2] + 2.2], "bone")
    a = math.radians(lean_deg)
    bar(spikes, f"spike_{i}", (p[0], p[1], p[2] + 1.5), (p[0], p[1] + ln * math.cos(a), p[2] + 1.5 + ln * math.sin(a)), w, mat="crystal")
    for side in (-1, 1):
        bar(spikes, f"spike_{i}_{'l' if side > 0 else 'r'}", (p[0], p[1], p[2] + 1.0),
            (p[0] + side * ln * 0.45, p[1] + ln * 0.55, p[2] + 1.0 + ln * 0.35), w * 0.6, mat="crystal_tip")

# the ribcage, leaning with the body: frame U (up the chest), FW (out of its front)
C = (0.0, 58.0, 1.0)
LEAN = math.radians(23)
U = (0.0, math.cos(LEAN), -math.sin(LEAN))
FW = (0.0, -math.sin(LEAN), -math.cos(LEAN))


def chest(h, side, x, back):
    """A point of the chest h along its height, x to the side, `back` towards the spine (negative: out of the front)."""
    return tuple(C[j] + h * U[j] - back * FW[j] + (side * x if j == 0 else 0) for j in range(3))


body.cube("cavity", [-8.5, 50, -5.5], [8.5, 66, 6.5], "void", rot=[23, 0, 0], piv=list(C))
for r, h in enumerate((-6, -3, 0, 3, 6)):
    wide = 11.5 * (1 - (h / 9.5) ** 2 * 0.4)
    for side, tag in ((1, "l"), (-1, "r")):
        pts = [chest(h, side, wide * math.sin(ph), 8.2 * math.cos(ph)) for ph in (0.12 * math.pi, 0.38 * math.pi, 0.64 * math.pi, 0.9 * math.pi)]
        for i in range(3):
            bar(body, f"rib_{r}_{i}_{tag}", pts[i], pts[i + 1], 1.7, mat="rib", extend=0.6)
bar(body, "sternum", chest(-7.5, 1, 0, -8.6), chest(7, 1, 0, -8.6), 2.6, 1.8, mat="rib")
for side, tag in ((1, "l"), (-1, "r")):
    bar(body, f"clavicle_{tag}", chest(7, 1, 0, -8.4), (side * 13, 66, 1), 2.4, mat="bone")
    body.cube(f"scapula_{tag}", [side * 11 - 4.5, 60, 3.5], [side * 11 + 4.5, 69, 7], "bone", rot=[-20, 0, side * -12], piv=[side * 11, 64, 5])
for i, (x, ln) in enumerate(((-5, 4), (-2, 6), (2.5, 5), (5.5, 3))):
    body.cube(f"rib_icicle_{i}", [x - 0.6, 49.5 - ln, -2.6], [x + 0.6, 49.5, -1.4], "icicle")

hc = chest(0.5, 1, 0, -4.5)
heart = m.bone("heart", "body", list(hc))
heart.cube("heart_main", [hc[0] - 3.8, hc[1] - 3.8, hc[2] - 3], [hc[0] + 3.8, hc[1] + 4.2, hc[2] + 3], "flesh", rot=[23, 0, -15], piv=list(hc))
heart.cube("heart_apex", [hc[0] - 2.6, hc[1] - 6.2, hc[2] - 2.4], [hc[0] + 2.6, hc[1] - 3.2, hc[2] + 2.4], "flesh", rot=[23, 0, -15], piv=list(hc))
heart.cube("heart_aorta", [hc[0] - 1.3, hc[1] + 3, hc[2] - 1.2], [hc[0] + 1.2, hc[1] + 6, hc[2] + 1.2], "vessel_end", rot=[23, 0, 0], piv=list(hc))

# a shaggy mane of frozen hide round the neck, over the shoulders and the hump: (centre, size, rotation)
mane = m.bone("mane", "body", [0, 68, 3])
for i, ((x, y, z), (w, h, d), rot) in enumerate((
        ((0, 70, 8), (18, 15, 3), [24, 0, 0]), ((0, 72, 4), (14, 10, 3), [40, 0, 0]),
        ((10, 69, 3), (11, 13, 3), [10, 18, -38]), ((-10, 69, 3), (11, 13, 3), [10, -18, 38]),
        ((7, 66, -4), (9, 11, 2), [-28, -20, -16]), ((-7, 66, -4), (9, 11, 2), [-28, 20, 16]),
        ((14, 64, 1), (7, 12, 2.5), [0, 30, -55]), ((-14, 64, 1), (7, 12, 2.5), [0, -30, 55]),
        ((4, 73, 6), (9, 9, 2.5), [50, 10, -20]), ((-4, 73, 6), (9, 9, 2.5), [50, -10, 20]))):
    mane.cube(f"mane_{i}", [x - w / 2, y - h, z - d / 2], [x + w / 2, y, z + d / 2], "fur", rot=rot, piv=[x, y, z])

# rags of frozen hide hanging from the shoulders down the back
for i, (x, w, ln, ry, rz) in enumerate(((-7, 7, 30, 14, 6), (0, 8, 34, 0, 0), (7, 7, 28, -14, -6), (-3.5, 5, 24, 6, 3), (4, 5, 22, -8, -4))):
    rag = m.bone(f"rag_{i}", "body", [x, 67, 7.5])
    rag.cube(f"rag_{i}_geo", [x - w / 2, 67 - ln, 7.5 + i * 0.25], [x + w / 2, 67, 8 + i * 0.25], "hide", rot=[0, ry, rz], piv=[x, 67, 7.5])

# ------------------------------------------------------------------ neck and skull
NECK = [(0, 70, -2), (0, 72, -6), (0, 73, -10)]
for i in range(len(NECK) - 1):
    bar(body, f"neck_{i}", NECK[i], NECK[i + 1], 4.0, mat="bone", extend=1.0)
head = m.bone("head", "body", [0, 73, -10])
NJ, HK = (0, 73, -10), 1.3


def big(cube):
    """Scale a head cube about the neck joint."""
    cube.frm = [round(NJ[i] + (cube.frm[i] - NJ[i]) * HK, 3) for i in range(3)]
    cube.to = [round(NJ[i] + (cube.to[i] - NJ[i]) * HK, 3) for i in range(3)]
    if cube.piv:
        cube.piv = [round(NJ[i] + (cube.piv[i] - NJ[i]) * HK, 3) for i in range(3)]
head.cube("cranium", [-4.5, 71, -16], [4.5, 79, -8], "skull")
head.cube("snout", [-3.5, 69.5, -24], [3.5, 75, -16], "skull")
head.cube("nose", [-2.5, 69.5, -28], [2.5, 73.5, -24], "skull")
head.cube("nasal_ridge", [-1.5, 75, -23], [1.5, 76, -16], "skull")
head.cube("socket_l", [1.4, 75, -16.5], [4.3, 77.8, -16], "void", mirror=True)
head.cube("eye_l", [1.8, 75.3, -16.8], [4.0, 77.4, -16.4], "eye", mirror=True)
for i, x in enumerate((-2.6, -1.1, 0.4, 1.8)):
    head.cube(f"fang_{i}", [x, 67.3, -27.6], [x + 0.9, 69.5, -26.7], "tooth")
head.cube("fang_big_l", [2.3, 66.2, -23.5], [3.4, 69.5, -22.4], "tooth", mirror=True)
for c in head.cubes:
    big(c)
jaw = m.bone("jaw", "head", [round(NJ[0], 3), round(NJ[1] + (70.5 - NJ[1]) * HK, 3), round(NJ[2] + (-14 - NJ[2]) * HK, 3)])
jaw.cube("lower_jaw", [-3, 67, -27.5], [3, 69.5, -14], "skull")
for i, x in enumerate((-2.4, -0.9, 0.6, 2.0)):
    jaw.cube(f"tooth_{i}", [x - 0.4, 69.5, -27.3], [x + 0.4, 71, -26.5], "tooth")
for i, (x, ln) in enumerate(((-2, 5), (0, 7), (2, 4))):
    jaw.cube(f"beard_{i}", [x - 0.6, 67 - ln, -22], [x + 0.6, 67, -20.8], "icicle")
for c in jaw.cubes:
    big(c)
# antlers: a beam sweeping up, out and back, tines rising forward from it, crystal at every tip
BEAM = [(4.5, 80, -12), (10.5, 86.5, -10), (17, 93, -6.5), (22.5, 99.5, -2), (26, 105, 4)]
TINES = [((6, 82, -12), (8.5, 84, -20)), ((10.5, 86.5, -10), (11.5, 95.5, -16)), ((17, 93, -6.5), (18.5, 103, -11)), ((22.5, 99.5, -2), (25, 109.5, -5.5))]
antler_l = m.bone("antler_l", "head", [4.5, 80, -12])
for i in range(len(BEAM) - 1):
    bar(antler_l, f"beam_{i}_l", BEAM[i], BEAM[i + 1], 3.2 - i * 0.4, mat="antler", extend=0.7)
bar(antler_l, "beam_tip_l", BEAM[-1], (28, 108.5, 9.5), 1.5, mat="crystal_tip")
for i, (p0, p1) in enumerate(TINES):
    mid = tuple(p0[j] + (p1[j] - p0[j]) * 0.65 for j in range(3))
    bar(antler_l, f"tine_{i}_l", p0, mid, 2.0, mat="antler", extend=0.5)
    bar(antler_l, f"tine_{i}_tip_l", mid, p1, 1.4, mat="crystal_tip", extend=0.3)
m.mirror_bone(antler_l)

# ------------------------------------------------------------------ arms down to the snow, black claws
SH, EL, WR = (13, 65, 1), (17, 42, -5), (16.5, 21, -11)
arm_l = m.bone("arm_l", "body", list(SH))
arm_l.cube("shoulder_l", [SH[0] - 3.5, SH[1] - 3.5, SH[2] - 3.5], [SH[0] + 3.5, SH[1] + 3.5, SH[2] + 3.5], "bone")
bar(arm_l, "upper_l", SH, EL, 6, 5.5, mat="flesh", extend=1.0)
arm_l.cube("upper_rags_l", [19, 44, -4], [19.8, 63, 4], "hide", rot=[0, 0, -8], piv=[19.4, 63, 0])
forearm_l = m.bone("forearm_l", "arm_l", list(EL))
forearm_l.cube("elbow_l", [EL[0] - 3, EL[1] - 3, EL[2] - 3], [EL[0] + 3, EL[1] + 3, EL[2] + 3], "bone")
bar(forearm_l, "elbow_spike_l", EL, (EL[0] + 2, EL[1] + 4, EL[2] + 9), 2.4, mat="crystal_tip")
bar(forearm_l, "forearm_l_geo", EL, WR, 4.8, 4.4, mat="flesh", extend=0.8)
hand_l = m.bone("hand_l", "forearm_l", list(WR))
hand_l.cube("palm_l", [WR[0] - 3.2, WR[1] - 5, WR[2] - 3.5], [WR[0] + 3.2, WR[1] + 0.5, WR[2] + 2]  , "flesh_dark")
claws_l = m.bone("claws_l", "hand_l", [WR[0], WR[1] - 3.5, WR[2] - 1])
for i, (dx, spread) in enumerate(((-2.4, -2.0), (-0.8, -0.7), (0.8, 0.7), (2.4, 2.0))):
    kn = (WR[0] + dx, WR[1] - 4.5, WR[2] - 2)
    j1 = (kn[0] + spread * 0.5, kn[1] - 7.5, kn[2] - 4.5)
    tip = (j1[0] + spread, 0.8, j1[2] - 1.0)
    bar(claws_l, f"finger_{i}_l", kn, j1, 2.0, mat="flesh_dark", extend=0.5)
    bar(claws_l, f"claw_{i}_l", j1, tip, 1.7, 1.4, mat="claw", extend=0.4)
bar(claws_l, "thumb_l", (WR[0] - 3, WR[1] - 2.5, WR[2] - 1), (WR[0] - 5.5, WR[1] - 9, WR[2] - 5), 1.6, mat="claw")
m.mirror_bone(arm_l)
m.mirror_bone(forearm_l, parent="arm_r")
m.mirror_bone(hand_l, parent="forearm_r")
m.mirror_bone(claws_l, parent="hand_r")


# ------------------------------------------------------------------ animations
def beat(length, period):
    pts = []
    t = 0.0
    while t < length - 1e-6:
        for dt, s in ((0, 1.0), (0.08, 1.16), (0.2, 0.96), (0.3, 1.09), (0.45, 1.0)):
            pts.append((round(t + dt, 3), [s, s, s]))
        t += period
    pts.append((length, [1, 1, 1]))
    return keys(pts)


m.anim("idle", 4.0, {
    "body": {"rotation": [wave(1.8, 4.0, 90), 0, 0], "scale": [f"1 + {wave(0.025, 4.0)}", 1, f"1 + {wave(0.03, 4.0)}"]},
    "heart": {"scale": beat(4.0, 1.0)},
    # the head drifts, then jerks into a crooked tilt and slowly rights itself: the creepy bit
    "head": {"rotation": keys([(0, [0, 0, 0]), (1.4, [4, 6, 0]), (1.55, [-6, -4, 24]), (2.6, [-4, -2, 18]), (3.6, [0, 3, 2]), (4.0, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [-4, 0, 0]), (1.5, [-6, 0, 0]), (1.6, [-18, 0, 0]), (2.2, [-14, 0, 0]), (3.2, [-5, 0, 0]), (4.0, [-4, 0, 0])])},
    "arm_l": {"rotation": [wave(3, 4.0), 0, wave(2, 4.0)]},
    "arm_r": {"rotation": [wave(3, 4.0, 70), 0, wave(-2, 4.0)]},
    "claws_l": {"rotation": keys([(0, [0, 0, 0]), (0.9, [0, 0, 0]), (1.0, [14, 0, 0]), (1.2, [0, 0, 0]), (4.0, [0, 0, 0])])},
    "claws_r": {"rotation": keys([(0, [0, 0, 0]), (2.9, [0, 0, 0]), (3.0, [14, 0, 0]), (3.2, [0, 0, 0]), (4.0, [0, 0, 0])])},
    **{f"rag_{i}": {"rotation": [wave(5, 4.0, i * 70), 0, wave(4, 2.0, i * 50)]} for i in range(5)},
})
m.anim("move", 1.6, {
    "hips": {"position": [0, wave(1.2, 0.8, 90), 0], "rotation": [0, wave(6, 1.6), 0]},
    "leg_l": {"rotation": [wave(24, 1.6), 0, 0]},
    "leg_r": {"rotation": [wave(-24, 1.6), 0, 0]},
    "shin_l": {"rotation": [wave(16, 1.6, 90), 0, 0]},
    "shin_r": {"rotation": [wave(-16, 1.6, 90), 0, 0]},
    "foot_l": {"rotation": [wave(-12, 1.6, 140), 0, 0]},
    "foot_r": {"rotation": [wave(12, 1.6, 140), 0, 0]},
    "arm_l": {"rotation": [wave(-28, 1.6), 0, 0]},
    "arm_r": {"rotation": [wave(28, 1.6), 0, 0]},
    "forearm_l": {"rotation": [f"{wave(-14, 1.6, 90)} + 8", 0, 0]},
    "forearm_r": {"rotation": [f"{wave(14, 1.6, 90)} + 8", 0, 0]},
    "body": {"rotation": [wave(3, 0.8), wave(-6, 1.6), wave(3, 1.6)]},
    "head": {"rotation": [wave(-4, 0.8), wave(6, 1.6), 0]},
    "jaw": {"rotation": [-8, 0, 0]},
    "heart": {"scale": beat(1.6, 0.8)},
    **{f"rag_{i}": {"rotation": [f"10 + {wave(8, 0.8, i * 60)}", 0, wave(6, 1.6, i * 40)]} for i in range(5)},
})
# a raking swipe with the right claw, the body twisting into it, the jaw snapping
m.anim("attack", 1.1, {
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.35, [-60, -20, -70]), (0.55, [70, 30, 30]), (0.75, [50, 20, 20]), (1.1, [0, 0, 0])])},
    "forearm_r": {"rotation": keys([(0, [0, 0, 0]), (0.35, [-40, 0, 0]), (0.55, [10, 0, 0]), (1.1, [0, 0, 0])])},
    "claws_r": {"rotation": keys([(0, [0, 0, 0]), (0.35, [-30, 0, 0]), (0.5, [40, 0, 0]), (1.1, [0, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.35, [20, 0, 20]), (0.6, [-10, 0, 5]), (1.1, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.35, [8, -25, 0]), (0.55, [-14, 30, 0]), (1.1, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.35, [12, 15, 0]), (0.55, [-10, -15, 0]), (1.1, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [-4, 0, 0]), (0.3, [-38, 0, 0]), (0.55, [0, 0, 0]), (1.1, [-4, 0, 0])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.55, [1.35, 1.35, 1.35]), (1.1, [1, 1, 1])])},
}, loop=False)
m.anim("hurt", 0.45, {
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.07, [12, 0, 4]), (0.25, [-3, 0, 0]), (0.45, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.07, [16, 8, 10]), (0.3, [-4, 0, 0]), (0.45, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.07, [-30, 0, 0]), (0.45, [0, 0, 0])])},
}, loop=False)
# claws first out of the ice, then it drags itself up, stands, throws its head back and screams
m.anim("spawn", 2.5, {
    "rig_root": {"position": keys([(0, [0, -70, 0]), (0.5, [0, -48, 0]), (1.3, [0, -12, 0]), (1.6, [0, 0, 0]), (2.5, [0, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [-150, 0, 20]), (0.6, [-130, 0, 25]), (1.2, [-40, 0, 20]), (1.6, [0, 0, 0]), (1.85, [-40, 0, 50]),
                                (2.2, [-35, 0, 45]), (2.5, [0, 0, 0])])},
    "arm_r": {"rotation": keys([(0, [-150, 0, -20]), (0.6, [-130, 0, -25]), (1.2, [-40, 0, -20]), (1.6, [0, 0, 0]), (1.85, [-40, 0, -50]),
                                (2.2, [-35, 0, -45]), (2.5, [0, 0, 0])])},
    "body": {"rotation": keys([(0, [-30, 0, 0]), (1.3, [-15, 0, 0]), (1.8, [28, 0, 0]), (2.2, [24, 0, 0]), (2.5, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [-20, 0, 0]), (1.5, [0, 0, 0]), (1.85, [42, 0, 0]), (2.2, [38, 0, 6]), (2.5, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (1.7, [0, 0, 0]), (1.9, [-45, 0, 0]), (2.25, [-42, 0, 0]), (2.5, [-4, 0, 0])])},
    "spikes": {"scale": keys([(0, [0.3, 0.3, 0.3]), (1.3, [0.7, 0.7, 0.7]), (1.9, [1.2, 1.2, 1.2]), (2.5, [1, 1, 1])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (1.9, [1.5, 1.5, 1.5]), (2.1, [1, 1, 1]), (2.3, [1.3, 1.3, 1.3]), (2.5, [1, 1, 1])])},
}, loop=False)
# a last scream, it sinks to its knees, topples forward, the antlers crack, the heart goes out
m.anim("death", 3.0, {
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.5, [40, 0, 0]), (1.4, [-20, 10, 0]), (2.3, [-30, 25, 15]), (3.0, [-30, 25, 15])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.4, [-48, 0, 0]), (1.4, [-25, 0, 0]), (3.0, [-34, 0, 0])])},
    "body": {"rotation": keys([(0, [0, 0, 0]), (0.5, [25, 0, 0]), (1.4, [-10, 0, 6]), (2.3, [-55, 0, 4]), (3.0, [-58, 0, 4])])},
    "hips": {"position": keys([(0, [0, 0, 0]), (0.5, [0, 2, 0]), (1.4, [0, -14, -2]), (2.3, [0, -24, -8]), (3.0, [0, -25, -8])])},
    "leg_l": {"rotation": keys([(0, [0, 0, 0]), (1.4, [55, 0, 0]), (3.0, [65, 0, 0])])},
    "leg_r": {"rotation": keys([(0, [0, 0, 0]), (1.4, [50, 0, 0]), (3.0, [60, 0, 0])])},
    "shin_l": {"rotation": keys([(0, [0, 0, 0]), (1.4, [-60, 0, 0]), (3.0, [-70, 0, 0])])},
    "shin_r": {"rotation": keys([(0, [0, 0, 0]), (1.4, [-55, 0, 0]), (3.0, [-65, 0, 0])])},
    "arm_l": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-50, 0, 40]), (1.4, [20, 0, 15]), (2.3, [60, 0, 30]), (3.0, [62, 0, 30])])},
    "arm_r": {"rotation": keys([(0, [0, 0, 0]), (0.5, [-45, 0, -40]), (1.4, [15, 0, -15]), (2.3, [65, 0, -35]), (3.0, [66, 0, -35])])},
    "antler_l": {"rotation": keys([(0, [0, 0, 0]), (2.3, [0, 0, 0]), (2.45, [20, 0, -25]), (3.0, [22, 0, -28])])},
    "heart": {"scale": keys([(0, [1, 1, 1]), (0.4, [1.5, 1.5, 1.5]), (1.2, [1.1, 1.1, 1.1]), (2.4, [0.9, 0.9, 0.9]), (2.9, [0.01, 0.01, 0.01]),
                             (3.0, [0.01, 0.01, 0.01])])},
    "spikes": {"scale": keys([(0, [1, 1, 1]), (2.3, [1, 1, 1]), (3.0, [0.6, 0.6, 0.6])])},
}, loop=False)

PAL = {
    "bone": "#c9d1d8", "bone_d": "#7f8b99", "bone_l": "#eef3f6", "bone_dd": "#4e5866",
    "skull": "#d6dde3", "skull_d": "#8a96a4",
    "fl": "#3a4462", "fl_d": "#1d2338", "fl_l": "#5d6a8e", "fl_dark": "#262d45", "fl_dark_d": "#121628", "fl_dark_l": "#3f4a6a",
    "frost": "#e2eefb", "hide": "#2d3446", "hide_d": "#171b26", "hide_l": "#59647c",
    "void": "#05070f", "glow": "#9df3ff", "eye": "#e6feff", "eye_c": "#5ee6ff",
    "claw": "#161a24", "claw_l": "#4a5a78", "claw_tip": "#9fe8ff",
    "cr_l": "#c4f1ff", "cr": "#7ed4fb", "cr_d": "#3f9de0", "cr_dd": "#2a6cc0", "ice_w": "#f4fdff",
    "flesh": "#5a6cc2", "flesh_d": "#2e3a82", "flesh_l": "#9babf0", "rime": "#e4f2ff", "rime_d": "#b4cdee",
    "vein": "#86f4ff", "vein_d": "#2a9fd6", "vessel": "#3c4a92", "vessel_d": "#1f275c", "vessel_l": "#7584cc", "vessel_in": "#10152f",
}


def bone_mat(p, c, base="bone", dark="bone_d", light="bone_l"):
    """Old bone: pale with a cold cast, grooves along its length, a lit upper edge, darker and stained low down."""
    f = p.faces(c)
    B, D, L, DD = (p.c(k) for k in (base, dark, light, "bone_dd"))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return p.jit(L, 2)
            if k == "down":
                return p.jit(D, 2)
            t = y / max(1, h - 1)
            col = mk.mix(L, B, min(1.0, t * 1.4))
            col = mk.mix(col, D, max(0.0, t - 0.6) * 1.5)
            if w >= 3 and x % 3 == 2:
                col = mk.mix(col, D, 0.35)
            if mk.vnoise(x + rect[0], y + rect[1], 1.6, 81) > 0.86:
                col = mk.mix(col, DD, 0.5)
            return p.jit(col, 2)
        p.fill(rect, px)


def skull(p, c):
    """The elk skull: bone, cracks, darker in the hollows; sutures across the top."""
    bone_mat(p, c, "skull", "skull_d", "bone_l")
    f = p.faces(c)
    x0, y0, w, h = f["up"]
    for x in range(w):
        if (x * 7) % 5 == 0:
            p.px(x0 + x, y0 + h // 2, p.c("skull_d"))


def flesh_mat(p, c, base="fl", dark="fl_d", light="fl_l"):
    """Frostbitten sinew: dark blue, stringy fibres along the limb, rime on top, a few glowing veins of cold."""
    f = p.faces(c)
    B, D, L, F, V = (p.c(k) for k in (base, dark, light, "frost", "vein"))
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k == "up":
                return p.jit(mk.mix(F, L, 0.4), 3)
            fibre = mk.vnoise(x * 2.2 + rect[0], y * 0.25 + rect[1], 1.0, 83)
            col = mk.mix(D, B, 0.4 + fibre * 0.8)
            if x == 0:
                col = mk.mix(col, L, 0.4)
            if abs(mk.vnoise(x * 0.7 + rect[0] + 9, y * 0.15 + rect[1], 4.0, 85) - 0.5) < 0.012 and w >= 4:
                return (V, V)
            if y == 0 or mk.vnoise(x + rect[0], y + rect[1], 2.0, 87) > 0.9:
                col = mk.mix(col, F, 0.55)
            return p.jit(col, 3)
        p.fill(rect, px)


def rib(p, c):
    """A rib: bone going glassy with ice towards its ends."""
    f = p.faces(c)
    B, L, D, I = p.c("bone"), p.c("bone_l"), p.c("bone_d"), p.c("cr_l")
    for k, rect in f.items():
        def px(x, y, w, h):
            t = y / max(1, h - 1)
            col = mk.mix(L, B, 0.5)
            col = mk.mix(col, I, abs(t - 0.5) * 0.9)
            if x == w - 1:
                col = mk.mix(col, D, 0.4)
            return p.jit(col, 2)
        p.fill(rect, px)


def antler(p, c):
    """Antler: dark old bone near the skull, paler and frosted higher up, ridged."""
    f = p.faces(c)
    D, B, L, F = p.c("bone_dd"), p.c("bone_d"), p.c("bone"), p.c("frost")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            t = 1 - y / max(1, h - 1)
            col = mk.mix(D, B, t * 1.3)
            col = mk.mix(col, L, max(0.0, t - 0.5) * 1.4)
            if (y + x) % 3 == 0:
                col = mk.mix(col, D, 0.25)
            if k == "up" or (y == 0 and t > 0.8):
                col = mk.mix(col, F, 0.6)
            return p.jit(col, 3)
        p.fill(rect, px)


def claw(p, c):
    """Black claw with a cold sheen on its edge and a glint of ice at the point."""
    f = p.faces(c)
    K, L, T = p.c("claw"), p.c("claw_l"), p.c("claw_tip")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if y == h - 1 and k not in ("up", "down"):
                return (T, T)
            col = mk.mix(L, K, 0.5 + 0.5 * (x / max(1, w - 1)))
            return p.jit(col, 2)
        p.fill(rect, px)


def hide(p, c):
    """Rags of frozen hide: dark, frost-tipped hair streaks, the lower edge torn into points (cut out), a few holes."""
    f = p.faces(c)
    B, D, L, F = p.c("hide"), p.c("hide_d"), p.c("hide_l"), p.c("frost")
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k in ("north", "south", "east", "west"):
                cut = h - 1 - int(4 * mk.vnoise(x * 1.9 + rect[0], 3, 1.4, 89) + 2 * (x % 2))
                if y > cut:
                    return (0, 0, 0, 0)
                if mk.vnoise(x + rect[0], y + rect[1], 1.5, 91) > 0.9 and 2 < y < h - 4:
                    return (0, 0, 0, 0)
            streak = mk.vnoise(x * 2.5 + rect[0], y * 0.3, 1.0, 93)
            col = mk.mix(D, B, 0.3 + streak)
            if y < 2:
                col = mk.mix(col, F, 0.5)
            elif streak > 0.75:
                col = mk.mix(col, L, 0.4)
            return p.jit(col, 3)
        p.fill(rect, px)


def void(p, c):
    """The dark inside the ribs: near black, a faint cold glow seeping at the rim."""
    f = p.faces(c)
    V, G = p.c("void"), p.c("glow")
    for k, rect in f.items():
        def px(x, y, w, h):
            edge = min(x, y, w - 1 - x, h - 1 - y)
            if edge == 0 and (x + y) % 3 == 0:
                g = mk.mix(V, G, 0.5)
                return (g, mk.mix((0, 0, 0), G, 0.5))
            return p.jit(V, 1)
        p.fill(rect, px)


def eye(p, c):
    f = p.faces(c)
    E, C2 = p.c("eye"), p.c("eye_c")
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: (E, E) if 0 < x < w - 1 or w <= 2 else (C2, C2))


MATS = {
    "fur": lambda p, c: hide(p, c),
    "bone": bone_mat, "skull": skull, "rib": rib, "antler": antler, "claw": claw, "hide": hide, "void": void, "eye": eye,
    "flesh": lambda p, c: flesh_mat(p, c) if c.name.startswith(("upper", "forearm")) else flesh(p, c),
    "flesh_dark": lambda p, c: flesh_mat(p, c, "fl_dark", "fl_dark_d", "fl_dark_l"),
    "vessel_end": lambda p, c: vessel(p, c, end=True),
    "tooth": lambda p, c: mk.facet(p, c, "bone_l", "bone", "bone_d", "bone_d", "ice_w", glow=False),
    "icicle": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w", glow=False),
    "crystal": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w"),
    "crystal_tip": lambda p, c: mk.facet(p, c, "cr_l", "cr", "cr_d", "cr_dd", "ice_w", glow="tip"),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=99), MATS)
