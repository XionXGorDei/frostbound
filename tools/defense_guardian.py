#!/usr/bin/env python3
"""The mechanical guardian (механический страж) of the base defence ideas: a GeckoLib model, texture and animations.

Usage: python tools/defense_guardian.py [out_dir]
Writes assets/frostescalation/geo/entity/guardian.geo.json, animations/entity/guardian.animation.json and
textures/entity/guardian.png (+ guardian_glowmask.png) under out_dir (default build/defense_assets). defense_preview.py
draws it (poses and a walk cycle) with model_render.py: concept pictures, not the game.

Conventions are those of tools/mobs/mobkit.py (Underfrost branch): model pixels (16 = 1 block), Blockbench
coordinates, the creature faces -Z (north), ground at y = 0, rotations in degrees as Blockbench shows them (right
handed, like three.js: +x tips the top of an upright part back to +z and swings a hanging limb forward); geo()
mirrors x and negates x/y rotations the way Blockbench's Bedrock codec does. UV is per face on whole pixels (box UV
layout), painted face by face.

The design: a steam automaton the size of an iron golem and a half. A copper boiler chest with a fire door that
glows (its own heater: it dims in the cold), a small helmeted head sunk between heavy frost-steel pauldrons with a
lit visor slit, two exhaust stacks on the back, a long right arm ending in a riveted hammer fist (fighting), a
left arm with a three-fingered claw and a rivet gun (mending walls), hydraulic rods at elbows and knees, heavy
toed feet. Materials: blued frost steel armour with rime on top edges, copper, brass trim, dark iron joints.
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = "frostescalation"


# ------------------------------------------------------------------ geometry (mobkit conventions)
class Cube:
    def __init__(self, name, frm, to, mat, rot=None, piv=None, inflate=0.0):
        self.name, self.frm, self.to, self.mat = name, list(frm), list(to), mat
        self.rot, self.piv, self.inflate = rot, piv, inflate
        self.uv = None

    @property
    def size(self):
        return [b - a for a, b in zip(self.frm, self.to)]


class Bone:
    def __init__(self, name, parent, pivot, rot=None):
        self.name, self.parent, self.pivot, self.rot = name, parent, list(pivot), rot
        self.cubes = []

    def cube(self, name, frm, to, mat, rot=None, piv=None, inflate=0.0, mirror=False):
        c = Cube(name, frm, to, mat, rot, piv, inflate)
        self.cubes.append(c)
        if mirror:
            r = [rot[0], -rot[1], -rot[2]] if rot else None
            p = [-piv[0], piv[1], piv[2]] if piv else None
            self.cubes.append(Cube(name + "_m", [-to[0], frm[1], frm[2]], [-frm[0], to[1], to[2]], mat, r, p, inflate))
        return c


class Model:
    def __init__(self, name, tw=128, th=128):
        self.name, self.tw, self.th = name, tw, th
        self.bones = []
        self.animations = {}

    def bone(self, name, parent, pivot, rot=None):
        b = Bone(name, parent, pivot, rot)
        self.bones.append(b)
        return b

    def mirror_bone(self, src, name, parent=None):
        rot = [src.rot[0], -src.rot[1], -src.rot[2]] if src.rot else None
        b = self.bone(name, parent or src.parent, [-src.pivot[0], src.pivot[1], src.pivot[2]], rot)
        for c in src.cubes:
            r = [c.rot[0], -c.rot[1], -c.rot[2]] if c.rot else None
            p = [-c.piv[0], c.piv[1], c.piv[2]] if c.piv else None
            b.cubes.append(Cube(c.name, [-c.to[0], c.frm[1], c.frm[2]], [-c.frm[0], c.to[1], c.to[2]], c.mat, r, p,
                                c.inflate))
        return b

    def cubes(self):
        return [c for b in self.bones for c in b.cubes]

    def pack(self):
        def net(c):
            w, h, d = (max(1, math.ceil(v)) for v in c.size)
            return 2 * (w + d), d + h
        order = sorted(self.cubes(), key=lambda c: (-net(c)[1], -net(c)[0]))
        x = y = shelf = 0
        for c in order:
            nw, nh = net(c)
            if x + nw > self.tw:
                x, y, shelf = 0, y + shelf, 0
            if y + nh > self.th:
                raise SystemExit(f"{self.name}: texture {self.tw}x{self.th} full at {c.name}")
            c.uv = [x, y]
            x += nw
            shelf = max(shelf, nh)
        return y + shelf

    def geo(self):
        bones = []
        for b in self.bones:
            e = {"name": b.name, "pivot": [-b.pivot[0], b.pivot[1], b.pivot[2]]}
            if b.parent:
                e["parent"] = b.parent
            if b.rot:
                e["rotation"] = [-b.rot[0], -b.rot[1], b.rot[2]]
            if b.cubes:
                e["cubes"] = []
                for c in b.cubes:
                    w, h, d = c.size
                    ce = {"origin": [-c.to[0], c.frm[1], c.frm[2]], "size": [w, h, d], "uv": face_uv(c)}
                    if c.inflate:
                        ce["inflate"] = c.inflate
                    if c.rot:
                        ce["rotation"] = [-c.rot[0], -c.rot[1], c.rot[2]]
                        ce["pivot"] = [-c.piv[0], c.piv[1], c.piv[2]]
                    e["cubes"].append(ce)
            bones.append(e)
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.{self.name}", "texture_width": self.tw, "texture_height": self.th,
                            "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 2, 0]},
            "bones": bones}]}

    def anim(self, name, length, bones, loop=True):
        self.animations[f"animation.{self.name}.{name}"] = {"loop": loop, "animation_length": length, "bones": bones}


def face_uv(c):
    x, y, z = (max(1, math.ceil(v)) for v in c.size)
    u, v = c.uv
    return {"north": {"uv": [u + z, v + z], "uv_size": [x, y]},
            "east": {"uv": [u, v + z], "uv_size": [z, y]},
            "south": {"uv": [u + 2 * z + x, v + z], "uv_size": [x, y]},
            "west": {"uv": [u + z + x, v + z], "uv_size": [z, y]},
            "up": {"uv": [u + z, v], "uv_size": [x, z]},
            "down": {"uv": [u + z + x, v + z], "uv_size": [x, -z]}}


def faces(c):
    """Box UV faces of a cube: name -> (x, y, w, h); north is the front (-Z)."""
    w, h, d = (max(1, math.ceil(v)) for v in c.size)
    u, v = c.uv
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h),
            "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}


def bar(bone, name, p0, p1, w, d=None, mat="joint"):
    """A long cube from p0 to p1 (a rod, a piston, a finger), turned so its length runs along the line."""
    d = w if d is None else d
    dx, dy, dz = (p1[i] - p0[i] for i in range(3))
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    rx = math.degrees(math.acos(max(-1.0, min(1.0, dy / length))))
    ry = math.degrees(math.atan2(dx, dz)) if abs(dx) + abs(dz) > 1e-6 else 0.0
    cx, cy, cz = ((p0[i] + p1[i]) / 2 for i in range(3))
    return bone.cube(name, [round(cx - w / 2, 3), round(cy - length / 2, 3), round(cz - d / 2, 3)],
                     [round(cx + w / 2, 3), round(cy + length / 2, 3), round(cz + d / 2, 3)], mat,
                     rot=[round(rx, 2), round(ry, 2), 0], piv=[round(cx, 3), round(cy, 3), round(cz, 3)])


# ------------------------------------------------------------------ the guardian
def build():
    m = Model("guardian", 256, 128)
    root = m.bone("root", None, [0, 0, 0])
    body = m.bone("body", "root", [0, 20, 0])
    # pelvis and waist gear
    body.cube("pelvis", [-6, 18, -3.5], [6, 22, 3.5], "iron")
    body.cube("waist_ring", [-5, 21.5, -4], [5, 23, 4], "brass")
    chest = m.bone("chest", "body", [0, 23, 0], rot=[-8, 0, 0])
    # the boiler: an eight-sided copper drum (a box and a turned box), brass bands, the fire door in front
    chest.cube("boiler", [-6.5, 23, -5.5], [6.5, 35, 5.5], "copper")
    chest.cube("boiler_diag", [-5.5, 23.2, -5.5], [5.5, 34.8, 5.5], "copper", rot=[0, 45, 0], piv=[0, 29, 0])
    chest.cube("band_low", [-7, 25, -6], [7, 26.5, 6], "brass")
    chest.cube("band_high", [-7, 32, -6], [7, 33.5, 6], "brass")
    chest.cube("door_frame", [-3.5, 26.5, -6.6], [3.5, 31.5, -5.4], "iron")
    chest.cube("fire_door", [-2.5, 27.2, -7.0], [2.5, 30.8, -6.2], "glow")
    chest.cube("gauge_l", [3.5, 30, -6.4], [5.5, 32, -5.6], "gauge")
    chest.cube("gauge_r", [-5.5, 30, -6.4], [-3.5, 32, -5.6], "gauge")
    # armour: breast plate over the top, collar, back plate with the stacks
    chest.cube("breastplate", [-7.5, 33, -6.5], [7.5, 37, 5.5], "plate")
    chest.cube("collar", [-4.5, 36.5, -4], [4.5, 38, 3.5], "iron")
    chest.cube("backplate", [-6, 24, 4.5], [6, 35, 7], "plate")
    for sx in (-3.5, 3.5):
        chest.cube(f"stack_{'l' if sx > 0 else 'r'}", [sx - 1.5, 33, 6], [sx + 1.5, 43, 9], "iron",
                   rot=[-12, 0, 0], piv=[sx, 33, 7.5])
        chest.cube(f"stack_cap_{'l' if sx > 0 else 'r'}", [sx - 2, 42, 5.8], [sx + 2, 43.5, 9.6], "brass",
                   rot=[-12, 0, 0], piv=[sx, 33, 7.5])
    chest.cube("pipe_back", [-5, 26, 7], [5, 27.5, 8.5], "copper")
    # head sunk between the pauldrons
    head = m.bone("head", "chest", [0, 37, -1])
    head.cube("helm", [-3.5, 37, -5], [3.5, 43, 2], "plate")
    head.cube("visor", [-3.2, 39, -5.6], [3.2, 40.5, -4.8], "eyes")
    head.cube("jaw", [-3, 36.5, -5.4], [3, 39, -3], "iron")
    head.cube("crest", [-0.75, 42.5, -5.5], [0.75, 45, 2.5], "brass")
    head.cube("brow", [-4, 40.5, -6], [4, 41.5, -4.5], "plate")
    # right arm (the creature's right is +x in Blockbench, it faces -z): the hammer fist
    arm_r = m.bone("arm_r", "chest", [9, 34, 0], rot=[0, 0, 6])
    arm_r.cube("pauldron_r", [6.5, 32.5, -5], [13.5, 37.5, 5], "plate")
    arm_r.cube("pauldron_rim_r", [6.3, 32, -5.3], [13.7, 33, 5.3], "brass")
    arm_r.cube("upper_r", [8, 24, -2.5], [12, 33, 2.5], "iron")
    arm_r.cube("elbow_r", [7.5, 22.5, -3], [12.5, 25, 3], "brass")
    fore_r = m.bone("fore_r", "arm_r", [10, 23.5, 0], rot=[18, 0, 0])
    fore_r.cube("fore_r", [8, 14, -3], [12, 23, 3], "plate")
    bar(fore_r, "piston_r", [12.6, 22.5, 1.5], [12.6, 15, 1.5], 1.2, mat="steel")
    fore_r.cube("hammer_r", [6.5, 7, -4.5], [13.5, 14.5, 4.5], "plate")
    fore_r.cube("hammer_face_r", [6, 6.5, -5], [14, 8, 5], "iron")
    fore_r.cube("hammer_band_r", [6.2, 11, -4.7], [13.8, 12.5, 4.7], "brass")
    # left arm: claw and rivet gun
    arm_l = m.bone("arm_l", "chest", [-9, 34, 0], rot=[0, 0, -6])
    arm_l.cube("pauldron_l", [-13.5, 32.5, -5], [-6.5, 37.5, 5], "plate")
    arm_l.cube("pauldron_rim_l", [-13.7, 32, -5.3], [-6.3, 33, 5.3], "brass")
    arm_l.cube("upper_l", [-12, 24, -2.5], [-8, 33, 2.5], "iron")
    arm_l.cube("elbow_l", [-12.5, 22.5, -3], [-7.5, 25, 3], "brass")
    fore_l = m.bone("fore_l", "arm_l", [-10, 23.5, 0], rot=[30, 0, 0])
    fore_l.cube("fore_l", [-12, 15, -2.5], [-8, 23, 2.5], "plate")
    bar(fore_l, "piston_l", [-12.6, 22.5, 1.5], [-12.6, 16, 1.5], 1.2, mat="steel")
    fore_l.cube("gun_l", [-14.5, 16, -4], [-12, 19, 3], "iron")
    fore_l.cube("gun_muzzle_l", [-14, 16.7, -5.5], [-12.5, 18.3, -4], "brass")
    fore_l.cube("palm_l", [-12.5, 12.5, -2.5], [-7.5, 15, 2.5], "iron")
    for k, (fx, fz, ang) in enumerate(((-11.5, -2, -20), (-8.5, -2, -20), (-10, 2, 20))):
        finger = m.bone(f"finger_l{k}", "fore_l", [fx, 13, fz], rot=[ang, 0, 0])
        finger.cube(f"finger_l{k}", [fx - 0.75, 8, fz - 0.75], [fx + 0.75, 13, fz + 0.75], "steel")
        finger.cube(f"tip_l{k}", [fx - 0.6, 6.5, fz - 1.2], [fx + 0.6, 8.2, fz + 0.2], "brass")
    # legs: thigh, knee with a rod, shin, a heavy toed foot
    leg_r = m.bone("leg_r", "body", [4, 19, 0])
    leg_r.cube("thigh_r", [2, 11, -2.5], [6.5, 19, 2.5], "plate")
    leg_r.cube("hip_r", [1.5, 17.5, -3], [7, 20, 3], "iron")
    shin_r = m.bone("shin_r", "leg_r", [4.25, 11, 0])
    shin_r.cube("knee_r", [1.8, 9.5, -3.2], [6.7, 12, 2.2], "brass")
    shin_r.cube("shin_r", [2.5, 3, -2], [6, 10, 2], "plate")
    bar(shin_r, "rod_r", [4.25, 11, 2.6], [4.25, 4, 2.6], 1.0, mat="steel")
    shin_r.cube("foot_r", [1.5, 0, -5.5], [7, 3, 3], "iron")
    shin_r.cube("toe_r", [1.8, 0, -7.5], [6.7, 1.8, -5.5], "plate")
    shin_r.cube("heel_r", [2.5, 0, 3], [6, 1.5, 4.5], "iron")
    m.mirror_bone(leg_r, "leg_l")
    m.mirror_bone(shin_r, "shin_l", parent="leg_l")
    return m


# ------------------------------------------------------------------ painting
PAL = {
    "plate": "1b2338 2c3a59 43577c 5f789f 8199bc a7bdd6 cddcea f2f8fc",
    "copper": "40191a 66281f 933f29 bc5c38 dd8354 f4ad7f fdd8b8 fff5e6",
    "brass": "3f1f17 63381e 8a5628 b47f34 d8a946 f2cc68 fde89f fffade",
    "iron": "15161c 20222a 2c2f38 3a3e49 4a4f5b 5e6472 7a8190 9aa1ae",
    "steel": "22242c 363a45 515764 6e7583 9098a5 b5bdc7 d8dee3 f7fafa",
    "glow": "3a0f12 6b1a14 a3301a d4531f f07f2a fbb040 ffdc74 fff6c4",
    "eyes": "0b2745 0f4a75 157cae 22b0da 5adaf4 a2f0fb dcfbff ffffff",
    "frost": "5f6f86 7788a0 90a1b8 a9b9cc c1cfdd d7e2ec e9f0f6 f9fcfe",
    "cream": "3a3631 4d4842 625c54 777067 8e877c a59e92 d6d1c6 f2efe6",
    "red": "2a0a0f 4d0f17 7b1a20 a52a28 c64235 e0664b f8a58c ffdccb",
}


def tone(ramp, i):
    h = PAL[ramp].split()[max(0, min(7, int(i)))]
    return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))


def _hash(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def paint(m):
    img = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))
    glow = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))

    def px(x, y, col, g=False):
        if 0 <= x < m.tw and 0 <= y < m.th:
            img.putpixel((x, y), col + (255,))
            if g:
                glow.putpixel((x, y), col + (255,))

    for c in m.cubes():
        f = faces(c)
        mat = c.mat
        for name, (x0, y0, w, h) in f.items():
            for yy in range(h):
                for xx in range(w):
                    x, y = x0 + xx, y0 + yy
                    edge_t, edge_b = yy == 0, yy == h - 1
                    edge_l, edge_r = xx == 0, xx == w - 1
                    n = _hash(x, y, 7)
                    if mat == "plate":
                        t = 4 if name == "up" else (3 if name != "down" else 2)
                        if edge_t and name != "up":
                            t = 6
                        elif edge_b:
                            t = 1
                        elif edge_l:
                            t += 1
                        elif edge_r:
                            t -= 1
                        if name not in ("up", "down") and w >= 4 and h >= 4 and (xx, yy) in ((1, 1), (w - 2, 1),
                                                                                        (1, h - 2), (w - 2, h - 2)):
                            px(x, y, tone("steel", 6))
                            continue
                        col = tone("plate", t + (1 if n > 0.97 else 0) - (1 if n < 0.03 else 0))
                        ring = edge_t or edge_b or edge_l or edge_r
                        if name == "up" and ring and n > 0.35:
                            col = tone("frost", 5 if n > 0.7 else 4)
                        elif edge_t and name != "up" and n > 0.55:
                            col = tone("frost", 6)
                        px(x, y, col)
                    elif mat == "copper":
                        cols = [5, 6, 5, 4, 4, 3, 3, 2]
                        t = cols[xx % 8] if name not in ("up", "down") else 4
                        if edge_t:
                            t += 1
                        if edge_b:
                            t = 2
                        if name not in ("up", "down") and xx % 4 == 0 and yy % 3 == 1:
                            t = 7
                        px(x, y, tone("copper", t - (1 if n < 0.1 else 0)))
                    elif mat == "brass":
                        t = 6 if edge_t else (2 if edge_b else (5 if n > 0.7 else 4))
                        px(x, y, tone("brass", t))
                    elif mat == "iron":
                        t = 5 if edge_t else (1 if edge_b else 3)
                        if name not in ("up", "down") and w >= 3 and h >= 3 and xx % 3 == 1 and yy % 4 == 2:
                            t = 5
                        px(x, y, tone("iron", t + (1 if n > 0.97 else 0)))
                    elif mat == "steel":
                        t = [6, 4, 3][min(2, xx)] if name not in ("up", "down") else 5
                        px(x, y, tone("steel", t))
                    elif mat == "glow":
                        if name == "north":
                            bars = yy % 2 == 1
                            t = 4 if bars else (7 if (xx in (1, 2) and yy in (0, 2)) else 6)
                            px(x, y, tone("glow", t), g=not bars)
                        else:
                            px(x, y, tone("iron", 2))
                    elif mat == "eyes":
                        if name == "north":
                            t = 7 if xx in (1, w - 2) else (5 if 0 < xx < w - 1 else 3)
                            px(x, y, tone("eyes", t), g=True)
                        else:
                            px(x, y, tone("iron", 1))
                    elif mat == "gauge":
                        if name == "north":
                            ring = edge_t or edge_b or edge_l or edge_r
                            px(x, y, tone("brass", 5) if ring else tone("cream", 7))
                        else:
                            px(x, y, tone("brass", 3))
    # the needles of the gauges
    for c in m.cubes():
        if c.mat == "gauge":
            x0, y0, w, h = faces(c)["north"]
            if w >= 2 and h >= 2:
                px(x0 + w - 1 - (w // 2), y0 + h // 2 - 1 if h > 2 else y0, tone("red", 4))
    return img, glow


# ------------------------------------------------------------------ animations
def wave(amp, period, phase=0.0, offset=0.0):
    s = f"math.sin(query.anim_time * {360.0 / period:.4f} + {phase:.1f}) * {amp}"
    return s if not offset else f"{offset} + {s}"


def animations(m):
    """Keyframes are offsets from the rest pose (GeckoLib adds them to the bone's own rotation)."""
    m.anim("idle", 3.0, {
        "chest": {"rotation": [wave(1.5, 3.0), 0, 0]},
        "head": {"rotation": [wave(2, 3.0, 60), wave(6, 6.0), 0]},
        "arm_r": {"rotation": [wave(2, 3.0, 30), 0, 0]},
        "arm_l": {"rotation": [wave(2, 3.0, 90), 0, 0]},
        "body": {"position": [0, wave(0.3, 1.5), 0]},
    })
    m.anim("walk", 1.2, {
        "leg_r": {"rotation": [wave(24, 1.2), 0, 0]},
        "leg_l": {"rotation": [wave(24, 1.2, 180), 0, 0]},
        "shin_r": {"rotation": [f"math.min(0, {wave(30, 1.2, 90)})", 0, 0]},
        "shin_l": {"rotation": [f"math.min(0, {wave(30, 1.2, 270)})", 0, 0]},
        "arm_r": {"rotation": [wave(18, 1.2, 180), 0, 0]},
        "arm_l": {"rotation": [wave(18, 1.2), 0, 0]},
        "body": {"position": [0, f"math.abs({wave(1.2, 1.2)})", 0], "rotation": [0, wave(4, 1.2), wave(2, 1.2)]},
        "chest": {"rotation": [0, wave(-5, 1.2), 0]},
    })
    m.anim("attack", 1.0, {
        "arm_r": {"rotation": {"0": [0, 0, 0], "0.35": [-160, 10, 14], "0.55": [35, 0, 0], "1.0": [0, 0, 0]}},
        "fore_r": {"rotation": {"0": [0, 0, 0], "0.35": [42, 0, 0], "0.55": [-13, 0, 0], "1.0": [0, 0, 0]}},
        "chest": {"rotation": {"0": [0, 0, 0], "0.35": [14, 14, 0], "0.55": [-16, -8, 0], "1.0": [0, 0, 0]}},
        "body": {"position": {"0": [0, 0, 0], "0.55": [0, -1.5, -1], "1.0": [0, 0, 0]}},
    }, loop=False)
    m.anim("repair", 1.6, {
        "arm_l": {"rotation": [wave(6, 0.4, 0, 55), 0, -6]},
        "fore_l": {"rotation": [wave(10, 0.4, 90, 10), 0, 0]},
        "head": {"rotation": [-18, -10, 0]},
    })
    m.anim("hurt", 0.4, {
        "chest": {"rotation": {"0": [0, 0, 0], "0.1": [18, 6, 4], "0.4": [0, 0, 0]}},
        "head": {"rotation": {"0": [0, 0, 0], "0.1": [14, 8, 0], "0.4": [0, 0, 0]}},
    }, loop=False)
    m.anim("death", 2.0, {
        "body": {"rotation": {"0": [0, 0, 0], "1.2": [-60, 0, 8], "2.0": [-86, 0, 10]},
                 "position": {"0": [0, 0, 0], "1.2": [0, -6, -4], "2.0": [0, -14, -10]}},
        "arm_r": {"rotation": {"0": [0, 0, 0], "2.0": [40, 0, 34]}},
        "arm_l": {"rotation": {"0": [0, 0, 0], "2.0": [30, 0, -44]}},
    }, loop=False)


def write(out_dir):
    m = build()
    used = m.pack()
    img, glow = paint(m)
    animations(m)
    base = os.path.join(out_dir, "assets", NS)
    for sub in ("geo/entity", "animations/entity", "textures/entity"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    with open(os.path.join(base, "geo/entity/guardian.geo.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(m.geo(), fh, indent=1)
    with open(os.path.join(base, "animations/entity/guardian.animation.json"), "w", encoding="utf-8",
              newline="\n") as fh:
        json.dump({"format_version": "1.8.0", "animations": m.animations}, fh, indent=1)
    img.save(os.path.join(base, "textures/entity/guardian.png"))
    glow.save(os.path.join(base, "textures/entity/guardian_glowmask.png"))
    return m, img, glow, used


def main():
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "defense_assets")
    m, img, glow, used = write(out)
    print(f"guardian: {len(m.bones)} bones, {len(m.cubes())} cubes, texture rows used {used}/{m.th} -> {out}")


if __name__ == "__main__":
    main()
