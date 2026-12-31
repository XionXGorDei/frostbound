#!/usr/bin/env python3
"""Подлёдник (Underice Lurker): an ambush predator of the hummocks that lies under thin ice.

Usage: python tools/mobs/lurker.py   (writes geo, textures, glow mask, animations; see mobkit.write)

Look: a monkfish-wide flat head with an underbite of fangs and a glowing lure on a rod over the mouth (the light a
player sees through thin ice), small bulging eyes on top, crocodile scutes along the back with old ice crystals grown
on the shoulders, three-part fins, a body tapering into a two-lobed fluke. About 3.5 blocks long.
"""
import mobkit as mk
from mobkit import keys, wave

m = mk.Model("lurker", 128, 128, bounds=(5, 3))

root = m.bone("rig_root", None, [0, 0, 0])
body = m.bone("body", "rig_root", [0, 4, 0])
body.cube("torso", [-7, 0, -6], [7, 7, 6], "flank")
body.cube("ridge", [-1, 7, -5], [1, 9, 5], "plate")
for z in (-5, -1, 3):
    body.cube(f"scute_{z}_l", [3, 7, z], [6, 8, z + 3], "scute", mirror=True)
body.cube("crystal_a", [2, 7, -5], [5, 14, -2], "crystal", rot=[10, 0, -15], piv=[3.5, 7, -3.5])
body.cube("crystal_b", [4, 7, -2], [6, 11, 0], "crystal", rot=[0, 0, -35], piv=[5, 7, -1])
body.cube("crystal_c", [3, 7, 1], [5, 10, 3], "crystal", rot=[25, 0, -10], piv=[4, 7, 2])
body.cube("crystal_d", [-5, 7, -3], [-2, 13, 0], "crystal", rot=[5, 0, 20], piv=[-3.5, 7, -1.5])
body.cube("crystal_e", [-6, 7, 1], [-4, 10, 3], "crystal", rot=[-15, 0, 35], piv=[-5, 7, 2])

head = m.bone("head", "body", [0, 4, -6])
head.cube("skull", [-8, 1, -17], [8, 6, -6], "skull")
head.cube("upper_lip", [-7, 1, -20], [7, 5, -17], "lip")
head.cube("head_ridge", [-2, 6, -16], [2, 7, -8], "plate")
head.cube("brow_l", [3, 6, -11], [7, 7, -7], "plate", mirror=True)
head.cube("eye_l", [4, 6, -14], [7, 8, -11], "eye", mirror=True)
for x in (-6, -3, 2, 5):
    head.cube(f"tooth_up_{x}", [x, -1, -19], [x + 1, 1, -18], "tooth")

jaw = m.bone("jaw", "head", [0, 2, -7])
jaw.cube("lower_jaw", [-8, -1, -21], [8, 2, -7], "jaw")
for x in (-7, -4, 3, 6):
    jaw.cube(f"fang_{x}", [x, 2, -21.5], [x + 1, 5, -20.5], "tooth")
jaw.cube("barbel_l", [3, -4, -19], [4, -1, -18], "barbel", mirror=True)

lure = m.bone("lure", "head", [0, 6, -12])
lure.cube("stalk", [-0.5, 6, -12.5], [0.5, 15, -11.5], "stalk", rot=[-12, 0, 0], piv=[0, 6, -12])
lure_tip = m.bone("lure_tip", "lure", [0, 14.5, -13.5])
lure_tip.cube("rod", [-0.5, 14, -23], [0.5, 15, -13], "stalk", rot=[-14, 0, 0], piv=[0, 14.5, -13.5])
bulb = m.bone("lure_bulb", "lure_tip", [0, 16.5, -22.5])
bulb.cube("filament", [-0.5, 13, -23], [0.5, 16, -22], "stalk")
bulb.cube("bulb", [-1.5, 10, -24], [1.5, 13, -21], "glow")
bulb.cube("bulb_halo", [-1.5, 10, -24], [1.5, 13, -21], "halo", inflate=0.5)

fin_l = m.bone("fin_l", "body", [7, 2, -3], rot=[0, 0, -12])
fin_l.cube("fin_l_in", [7, 2, -6], [13, 3, 1], "fin")
fin_l.cube("fin_l_mid", [13, 2, -5], [18, 3, 0], "fin")
fin_l.cube("fin_l_tip", [18, 2, -4], [20, 3, -1], "fin")
m.mirror_bone(fin_l)

tail1 = m.bone("tail1", "body", [0, 4, 6])
tail1.cube("tail1_geo", [-6, 0, 6], [6, 6, 16], "flank")
tail1.cube("ridge_t1", [-1, 6, 7], [1, 8, 15], "plate")
for z in (7, 11):
    tail1.cube(f"scute_t{z}_l", [2, 6, z], [5, 7, z + 3], "scute", mirror=True)
tail1.cube("crystal_f", [1, 6, 9], [3, 10, 11], "crystal", rot=[20, 0, -15], piv=[2, 6, 10])
tail1.cube("pelvic_l", [6, 0, 10], [10, 1, 14], "fin", rot=[0, 0, -20], piv=[6, 0.5, 12], mirror=True)

tail2 = m.bone("tail2", "tail1", [0, 4, 16])
tail2.cube("tail2_geo", [-4, 1, 16], [4, 5, 25], "flank")
tail2.cube("ridge_t2", [-1, 5, 17], [1, 6, 24], "plate")
tail3 = m.bone("tail3", "tail2", [0, 4, 25])
tail3.cube("tail3_geo", [-2, 2, 25], [2, 5, 32], "hide")
tail3.cube("ridge_t3", [-0.5, 5, 26], [0.5, 6, 31], "plate")
fluke = m.bone("fluke", "tail3", [0, 3.5, 32])
fluke.cube("lobe_l", [0, 3, 31], [8, 4, 37], "fin", rot=[0, -25, 0], piv=[0, 3.5, 32], mirror=True)

# ------------------------------------------------------------------ animations (Blockbench degrees)
m.anim("idle", 3.0, {
    "body": {"position": [0, wave(0.3, 3.0), 0]},
    "head": {"rotation": [wave(1.5, 3.0, 90), 0, 0]},
    "jaw": {"rotation": [wave(3, 3.0, 180, -3), 0, 0]},
    "lure": {"rotation": [wave(6, 2.0), 0, wave(4, 3.0)]},
    "lure_bulb": {"rotation": [0, 0, wave(10, 2.0, 90)]},
    "fin_l": {"rotation": [0, 0, wave(6, 3.0)]},
    "fin_r": {"rotation": [0, 0, wave(-6, 3.0)]},
    "tail1": {"rotation": [0, wave(4, 3.0), 0]},
    "tail2": {"rotation": [0, wave(6, 3.0, 40), 0]},
    "tail3": {"rotation": [0, wave(8, 3.0, 80), 0]},
    "fluke": {"rotation": [0, wave(10, 3.0, 120), 0]},
})
m.anim("move", 1.2, {
    "body": {"rotation": [0, wave(5, 1.2), 0]},
    "head": {"rotation": [0, wave(-5, 1.2), 0]},
    "lure": {"rotation": [wave(10, 0.6), 0, 0]},
    "fin_l": {"rotation": [wave(10, 1.2), 0, wave(18, 1.2, 90)]},
    "fin_r": {"rotation": [wave(-10, 1.2), 0, wave(-18, 1.2, 90)]},
    "tail1": {"rotation": [0, wave(10, 1.2, 50), 0]},
    "tail2": {"rotation": [0, wave(14, 1.2, 100), 0]},
    "tail3": {"rotation": [0, wave(18, 1.2, 150), 0]},
    "fluke": {"rotation": [0, wave(22, 1.2, 200), 0]},
})
m.anim("attack", 0.7, {
    "body": {"position": keys([(0, [0, 0, 0]), (0.2, [0, 1, -5]), (0.45, [0, 0, -2]), (0.7, [0, 0, 0])])},
    "head": {"rotation": keys([(0, [0, 0, 0]), (0.15, [18, 0, 0]), (0.3, [-6, 0, 0]), (0.7, [0, 0, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.15, [-40, 0, 0]), (0.28, [0, 0, 0]), (0.7, [0, 0, 0])])},
    "lure": {"rotation": keys([(0, [0, 0, 0]), (0.15, [-25, 0, 0]), (0.4, [8, 0, 0]), (0.7, [0, 0, 0])])},
}, loop=False)

# ------------------------------------------------------------------ paint
# death: rolls over onto its back, jaw hanging, fins and tail limp
m.anim("death", 1.0, {
    "rig_root": {"rotation": keys([(0, [0, 0, 0]), (0.25, [0, 0, -40]), (0.6, [0, 0, -175]), (0.8, [0, 0, -168]), (1.0, [0, 0, -172])]),
                 "position": keys([(0, [0, 0, 0]), (0.3, [0, 6, 0]), (0.6, [0, 10, 0]), (1.0, [0, 9, 0])])},
    "jaw": {"rotation": keys([(0, [0, 0, 0]), (0.3, [-35, 0, 0]), (1.0, [-28, 0, 0])])},
    "fin_l": {"rotation": keys([(0, [0, 0, 0]), (0.6, [0, 0, 40]), (1.0, [0, 0, 30])])},
    "fin_r": {"rotation": keys([(0, [0, 0, 0]), (0.6, [0, 0, -40]), (1.0, [0, 0, -30])])},
    "tail1": {"rotation": keys([(0, [0, 0, 0]), (0.5, [0, 20, 0]), (1.0, [0, 12, 0])])},
}, loop=False)

PAL = {
    "d": "#111a27", "s": "#1d2c41", "b": "#28405a", "m": "#355270", "l": "#5a7fa3",
    "belly": "#8aa2b9", "plate": "#2f4863", "plate_d": "#1a2a3d", "plate_l": "#4b6a8c", "rime": "#e3f2fc",
    "ice_l": "#bfe9fb", "ice": "#6fc0e6", "ice_d": "#2f6f9f", "ice_w": "#f4fcff",
    "eye_d": "#0b2f3b", "eye": "#3fe3f5", "eye_l": "#c9fdff", "pupil": "#062028",
    "mouth": "#2a1b38", "mouth_d": "#140e21", "gum": "#4d2a4c", "tooth": "#edf2f4", "tooth_d": "#b6c2cb",
    "fin": "#6489ad", "fin_d": "#3a5778", "fin_l": "#a6c4de",
    "glow": "#6ff4ff", "glow_l": "#f0ffff", "stalk": "#22344a", "stalk_l": "#7fa3c3", "spot": "#7af2ff",
}


def eye_mat(p, c):
    """Bulging eye: glowing all over the top and the outer sides, a dark slit pupil along the top."""
    f = p.faces(c)
    for k, rect in f.items():
        def px(x, y, w, h, k=k):
            if k in ("down", "south"):
                return p.c("eye_d")
            if k == "up":
                if x == w // 2:
                    return (p.c("pupil"), p.c("pupil"))
                col = p.c("eye_l") if (x, y) == (0, 0) else p.c("eye")
                return (col, col)
            if y == h - 1:
                return p.c("eye_d")
            return (p.c("eye"), p.c("eye"))
        p.fill(rect, px)


def spots(p, c, frac=0.45, step=3):
    """Bioluminescent dots along the flanks (into the glow mask) - a lateral line that shows in the dark."""
    f = p.faces(c)
    for k in ("east", "west"):
        x0, y0, w, h = f[k]
        yy = y0 + max(1, int(h * frac))
        for xx in range(1, w - 1, step):
            p.px(x0 + xx, yy, p.c("spot"), glow=p.c("spot"))


def gills(p, c):
    f = p.faces(c)
    for k in ("east", "west"):
        x0, y0, w, h = f[k]
        mid = w // 2
        for gx in (mid - 2, mid, mid + 2):
            for gy in range(1, h - 1):
                p.px(x0 + gx, y0 + gy, p.c("d"))


def flank(p, c):
    mk.hide(p, c)
    spots(p, c)


def skull(p, c):
    mk.hide(p, c)
    gills(p, c)


def halo(p, c):
    """A faint shell around the lure bulb: mostly clear, glowing rim pixels."""
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: (p.c("glow"), p.c("glow")) if (x + y) % 2 == 0 and min(x, y, w - 1 - x, h - 1 - y) == 0
               else (0, 0, 0, 0))


def lip(p, c):
    mk.hide(p, c)
    mk.mouth(p, c, which="down")
    f = p.faces(c)
    x, y, w, h = f["north"]
    p.px(x + 2, y + 1, p.c("d"))
    p.px(x + w - 3, y + 1, p.c("d"))


def jaw_mat(p, c):
    mk.hide(p, c, top="s", side="s", low="belly", spots=0.2, belly_rows=1)
    mk.mouth(p, c, which="up")


def stalk(p, c):
    f = p.faces(c)
    for k, rect in f.items():
        p.fill(rect, lambda x, y, w, h: p.c("stalk_l") if (x + y) % 3 == 0 else p.c("stalk"))


MATS = {
    "hide": lambda p, c: mk.hide(p, c),
    "plate": lambda p, c: mk.plate(p, c),
    "scute": lambda p, c: mk.plate(p, c, frost=0.35),
    "crystal": lambda p, c: mk.crystal(p, c),
    "eye": eye_mat,
    "flank": flank,
    "skull": skull,
    "halo": halo,
    "tooth": lambda p, c: mk.tooth(p, c),
    "lip": lip,
    "jaw": jaw_mat,
    "barbel": lambda p, c: mk.solid(p, c, "s", "d", "l"),
    "stalk": stalk,
    "glow": lambda p, c: mk.glow_mat(p, c),
    "fin": lambda p, c: mk.membrane(p, c),
}

if __name__ == "__main__":
    mk.write(m, mk.Painter(m, PAL, seed=1907), MATS)
