#!/usr/bin/env python3
"""The mechanical guardian (механический страж) of the base defence ideas: a GeckoLib model, texture and animations.

Usage: python tools/defense_guardian.py [out_dir]
Writes assets/frostescalation/geo/entity/guardian.geo.json, animations/entity/guardian.animation.json and
textures/entity/guardian.png (+ guardian_glowmask.png) under out_dir (default build/defense_assets). defense_preview.py
draws it with model_render.py for the scenes of the board.

The finished guardian lives in tools/blockbench/guardian/: this geometry and texture were imported into Blockbench
(GeckoLib Animated Model), the animations were made in Blockbench's animator and everything was exported by the
GeckoLib plugin (frost_guardian.bbmodel is the source to edit from now on). The animations below are the first
draft the board's pictures use.

Conventions are those of tools/mobs/mobkit.py (Underfrost branch): model pixels (16 = 1 block), Blockbench
coordinates, the creature faces -Z (north), ground at y = 0, rotations in degrees as Blockbench shows them (right
handed, like three.js: +x tips the top of an upright part back to +z and swings a hanging limb forward); geo()
mirrors x and negates x/y rotations the way Blockbench's Bedrock codec does. UV is per face on whole pixels (box UV
layout), painted face by face.

The design (version 2, assembled and checked in Blockbench): a hunched steam automaton, about two and a half blocks
tall. The chest leans forward over a small helmeted head with a jutting brow, a lit visor slit and a grille jaw;
layered frost-steel pauldrons droop off the shoulders; a copper boiler fills the chest behind a glowing fire door
(its own heater: it dims in the cold) with a gauge either side; a copper tank with two raked stacks and pipes to the
shoulders sits on the back. Arms hang to the knees: a drum hammer on the right (fighting), a three-fingered claw
and a rivet gun with a coil on the left (mending walls); hydraulic rods at elbows and knees; bent legs on heavy
three-toed feet. Materials: blued frost steel with rime on top edges, copper with a little patina, brass trim,
dark iron joints.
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
def prism(bone, name, axis, center, r, a0, a1, mat):
    """An eight-sided prism along `axis` (a drum, a ball joint, a band): two crossed cubes and two turned 45 degrees
    about the axis; `center` are the two other coordinates in x, y, z order."""
    hs = r * math.tan(math.radians(22.5))
    a = "xyz".index(axis)
    o = [i for i in range(3) if i != a]
    piv = [0.0, 0.0, 0.0]
    piv[a], piv[o[0]], piv[o[1]] = (a0 + a1) / 2, center[0], center[1]
    rot = [0.0, 0.0, 0.0]
    for k, (w1, w2, ang) in enumerate(((r, hs, 0), (hs, r, 0), (hs, r, 45), (hs, r, -45))):
        f, t = [0.0] * 3, [0.0] * 3
        # the four cubes end a hair apart, so their end faces never share a plane (z-fighting)
        f[a], t[a] = a0 + 0.05 * k, a1 - 0.05 * k
        f[o[0]], t[o[0]] = center[0] - w1, center[0] + w1
        f[o[1]], t[o[1]] = center[1] - w2, center[1] + w2
        rr = None
        if ang:
            rr = [0.0, 0.0, 0.0]
            rr[a] = ang
        bone.cube(f"{name}_{k}", [round(v, 3) for v in f], [round(v, 3) for v in t], mat, rot=rr,
                  piv=[round(v, 3) for v in piv] if rr else None)


def build():
    """Version 2: a hunched steam automaton. Chest leans forward over a small helmeted head, layered pauldrons droop
    off the shoulders, a copper boiler fills the chest behind a fire door, a tank with two stacks sits on the back,
    arms hang to the knees (hammer on the right, claw and rivet gun on the left), legs stand bent with toed feet."""
    m = Model("guardian", 256, 256)
    root = m.bone("root", None, [0, 0, 0])
    body = m.bone("body", "root", [0, 17, 1])
    body.cube("pelvis", [-5.5, 15, -3], [5.5, 20, 4], "iron")
    body.cube("skirt_front", [-4.8, 12.5, -4.2], [4.8, 18.5, -3.2], "plate", rot=[12, 0, 0], piv=[0, 18.5, -3.7])
    body.cube("skirt_side_r", [5.2, 13, -2.5], [6.2, 18.5, 3.5], "plate", rot=[0, 0, 12], piv=[5.7, 18.5, 0.5])
    body.cube("skirt_side_l", [-6.2, 13, -2.5], [-5.2, 18.5, 3.5], "plate", rot=[0, 0, -12], piv=[-5.7, 18.5, 0.5])
    prism(body, "waist", "y", (0, 0.5), 5.0, 19.6, 21, "brass")

    chest = m.bone("chest", "body", [0, 20, 1], rot=[-14, 0, 0])
    prism(chest, "boiler", "y", (0, 0), 6.0, 21, 32, "copper")
    prism(chest, "band_low", "y", (0, 0), 6.4, 23, 24.2, "brass")
    prism(chest, "band_high", "y", (0, 0), 6.4, 29.3, 30.4, "brass")
    chest.cube("door_frame", [-3, 24.6, -6.95], [3, 29.4, -5.6], "iron")
    chest.cube("fire_door", [-2.2, 25.3, -7.25], [2.2, 28.7, -6.6], "glow")
    chest.cube("gauge_r", [3.6, 26.4, -6.9], [5.4, 28.2, -6.0], "gauge")
    chest.cube("gauge_l", [-5.4, 26.4, -6.9], [-3.6, 28.2, -6.0], "gauge")
    chest.cube("abs_upper", [-4.6, 21.8, -6.7], [4.6, 24.4, -5.2], "plate")
    chest.cube("abs_lower", [-4.2, 19.6, -6.2], [4.2, 22.0, -4.9], "plate")
    chest.cube("pec_r", [0.3, 29.2, -7.6], [7.6, 34.2, 1.0], "plate", rot=[10, 12, 0], piv=[3.9, 31.7, -3.3])
    chest.cube("pec_l", [-7.6, 29.2, -7.6], [-0.3, 34.2, 1.0], "plate", rot=[10, -12, 0], piv=[-3.9, 31.7, -3.3])
    chest.cube("gorget", [-4.4, 33.4, -5.4], [4.4, 35.8, 1.6], "iron")
    chest.cube("spine", [-2.8, 20.5, 3.6], [2.8, 30.5, 6.75], "plate")
    prism(chest, "tank", "x", (29, 7), 4.0, -6.2, 6.2, "copper")
    prism(chest, "tank_band", "x", (29, 7), 4.35, -3.1, -1.9, "brass")
    chest.cube("tank_cap_r", [6.2, 26.2, 4.2], [7.0, 31.8, 9.8], "brass")
    chest.cube("tank_cap_l", [-7.0, 26.2, 4.2], [-6.2, 31.8, 9.8], "brass")
    for s in (1, -1):
        side = "r" if s > 0 else "l"
        bar(chest, f"stack_{side}", [3.4 * s, 31, 8.2], [5.2 * s, 39.5, 14.0], 2.4, mat="iron")
        bar(chest, f"stack_cap_{side}", [5.1 * s, 39.0, 13.7], [5.4 * s, 40.6, 14.6], 3.2, mat="brass")
        bar(chest, f"pipe_{side}", [5.2 * s, 30.2, 5.2], [8.8 * s, 33.4, 2.2], 1.4, mat="copper")

    head = m.bone("head", "chest", [0, 34.5, -4.5])
    head.cube("helm", [-3.5, 32.6, -7.2], [3.5, 38.6, -0.6], "plate")
    head.cube("crest", [-0.8, 38.1, -7.7], [0.8, 40.6, 0.2], "brass")
    head.cube("brow", [-4.1, 36.0, -8.0], [4.1, 37.3, -6.1], "plate")
    head.cube("visor", [-3.0, 34.5, -7.55], [3.0, 35.6, -7.05], "eyes")
    head.cube("jaw", [-3.0, 32.0, -7.8], [3.0, 34.4, -5.0], "grille")
    head.cube("cheek_r", [3.3, 33.0, -6.6], [4.3, 37.2, -1.0], "plate", rot=[0, -10, 0], piv=[3.8, 35, -3.8])
    head.cube("cheek_l", [-4.3, 33.0, -6.6], [-3.3, 37.2, -1.0], "plate", rot=[0, 10, 0], piv=[-3.8, 35, -3.8])
    head.cube("ear_r", [4.1, 34.6, -4.2], [5.1, 36.0, -2.6], "brass")
    head.cube("ear_l", [-5.1, 34.6, -4.2], [-4.1, 36.0, -2.6], "brass")
    for c in head.cubes:  # the head sits a little higher and further forward than it was first drawn
        c.frm = [c.frm[0], c.frm[1] + 1, c.frm[2] - 1.5]
        c.to = [c.to[0], c.to[1] + 1, c.to[2] - 1.5]
        if c.piv:
            c.piv = [c.piv[0], c.piv[1] + 1, c.piv[2] - 1.5]

    def arm(s):
        side = "r" if s > 0 else "l"
        a = m.bone(f"arm_{side}", "chest", [10 * s, 31, 1], rot=[0, 0, 10 * s])
        prism(a, f"shoulder_{side}", "x", (31, 1), 3.2, min(7.4 * s, 11.2 * s), max(7.4 * s, 11.2 * s), "iron")
        a.cube(f"pauldron1_{side}", [min(7.0 * s, 15.0 * s), 32.2, -5.2], [max(7.0 * s, 15.0 * s), 36.2, 6.2], "plate",
               rot=[0, 0, -15 * s], piv=[9.5 * s, 34, 0.5])
        a.cube(f"pauldron2_{side}", [min(9.2 * s, 15.6 * s), 29.6, -4.7], [max(9.2 * s, 15.6 * s), 33.0, 5.7], "plate",
               rot=[0, 0, -28 * s], piv=[11.5 * s, 32, 0.5])
        a.cube(f"pauldron3_{side}", [min(11.0 * s, 16.0 * s), 27.6, -4.2], [max(11.0 * s, 16.0 * s), 30.4, 5.2], "brass",
               rot=[0, 0, -40 * s], piv=[13.2 * s, 30, 0.5])
        a.cube(f"upper_{side}", [min(8.0 * s, 12.4 * s), 22, -2.4], [max(8.0 * s, 12.4 * s), 30, 2.4], "iron")
        a.cube(f"upper_plate_{side}", [min(12.2 * s, 13.6 * s), 23, -2.9], [max(12.2 * s, 13.6 * s), 29, 2.9], "plate")
        prism(a, f"elbow_{side}", "x", (21.6, 0.5), 2.8, min(7.8 * s, 12.6 * s), max(7.8 * s, 12.6 * s), "brass")
        f = m.bone(f"fore_{side}", f"arm_{side}", [10.2 * s, 21.6, 0.5], rot=[25, 0, 0])
        f.cube(f"forearm_{side}", [min(7.6 * s, 12.9 * s), 13.2, -3.4], [max(7.6 * s, 12.9 * s), 21.4, 3.4], "plate")
        f.cube(f"cuff_{side}", [min(7.1 * s, 13.4 * s), 12.0, -3.9], [max(7.1 * s, 13.4 * s), 14.4, 3.9], "brass")
        bar(f, f"piston_{side}", [13.5 * s, 21.0, 2.4], [13.5 * s, 14.2, 2.4], 1.0, mat="steel")
        return f

    fr = arm(1)
    prism(fr, "hammer", "z", (10.2, 7.6), 4.4, -6.2, 6.2, "plate")
    prism(fr, "hammer_band_front", "z", (10.2, 7.6), 4.75, -4.4, -3.1, "brass")
    prism(fr, "hammer_band_back", "z", (10.2, 7.6), 4.75, 3.1, 4.4, "brass")
    fr.cube("hammer_face_front", [6.9, 4.3, -6.7], [13.5, 10.9, -6.2], "iron")
    fr.cube("hammer_face_back", [6.9, 4.3, 6.2], [13.5, 10.9, 6.7], "iron")
    fr.cube("wrist_r", [8.6, 11.0, -2.0], [11.8, 12.6, 2.0], "iron")

    fl = arm(-1)
    fl.cube("palm_l", [-12.6, 9.8, -2.6], [-7.8, 12.4, 2.6], "iron")
    bar(fl, "gun_l", [-14.2, 19.5, -0.6], [-14.2, 11.6, -1.6], 2.2, mat="iron")
    bar(fl, "gun_muzzle_l", [-14.2, 11.9, -1.55], [-14.2, 10.4, -1.75], 2.6, mat="brass")
    bar(fl, "gun_coil_l", [-14.2, 18.2, 0.8], [-14.2, 14.2, 0.4], 2.8, mat="copper")
    for k, (fx, fz, curl) in enumerate(((-11.6, -1.8, 24), (-8.9, -1.8, 24), (-10.2, 1.9, -24))):
        fg = m.bone(f"finger_l{k}", "fore_l", [fx, 10, fz], rot=[curl * 0.4, 0, 0])
        bar(fg, f"finger_l{k}_a", [fx, 10.2, fz], [fx, 6.8, fz - 0.9 * (1 if curl > 0 else -1)], 1.3, mat="steel")
        bar(fg, f"finger_l{k}_b", [fx, 7.0, fz - 0.9 * (1 if curl > 0 else -1)], [fx, 4.6, fz - 0.2 * (1 if curl > 0 else -1)],
            1.1, mat="brass")

    def leg(s):
        side = "r" if s > 0 else "l"
        lg = m.bone(f"leg_{side}", "body", [4.5 * s, 17, 1.5], rot=[14, 0, 0])
        prism(lg, f"hip_{side}", "x", (17, 1.5), 2.8, min(2.0 * s, 7.0 * s), max(2.0 * s, 7.0 * s), "iron")
        lg.cube(f"thigh_{side}", [min(2.2 * s, 6.8 * s), 10.2, -1.6], [max(2.2 * s, 6.8 * s), 16.8, 3.2], "plate")
        lg.cube(f"thigh_back_{side}", [min(2.6 * s, 6.4 * s), 10.6, 2.8], [max(2.6 * s, 6.4 * s), 16.2, 4.2], "iron")
        sh = m.bone(f"shin_{side}", f"leg_{side}", [4.5 * s, 10.2, 0.6], rot=[-28, 0, 0])
        sh.cube(f"knee_{side}", [min(2.0 * s, 7.0 * s), 8.6, -2.6], [max(2.0 * s, 7.0 * s), 11.6, 0.8], "brass",
                rot=[16, 0, 0], piv=[4.5 * s, 10.1, -0.9])
        sh.cube(f"shin_{side}", [min(2.5 * s, 6.5 * s), 3.0, -2.0], [max(2.5 * s, 6.5 * s), 9.6, 1.6], "plate")
        sh.cube(f"calf_{side}", [min(3.0 * s, 6.0 * s), 3.8, 1.4], [max(3.0 * s, 6.0 * s), 9.2, 3.4], "iron")
        bar(sh, f"shin_piston_{side}", [4.5 * s, 9.8, 3.9], [4.5 * s, 4.4, 3.9], 1.0, mat="steel")
        ft = m.bone(f"foot_{side}", f"shin_{side}", [4.5 * s, 3.0, 0.6], rot=[14, 0, 0])
        ft.cube(f"ankle_{side}", [min(3.1 * s, 5.9 * s), 1.8, -1.0], [max(3.1 * s, 5.9 * s), 4.0, 2.0], "iron")
        ft.cube(f"foot_{side}", [min(1.8 * s, 7.2 * s), 0.0, -4.6], [max(1.8 * s, 7.2 * s), 2.2, 2.6], "iron")
        for k, (x0, x1, z0) in enumerate(((1.95, 3.4, -7.0), (3.7, 5.3, -7.6), (5.6, 7.05, -7.0))):
            ft.cube(f"toe{k}_{side}", [min(x0 * s, x1 * s), 0.08, z0], [max(x0 * s, x1 * s), 1.7, -4.4], "plate")
        ft.cube(f"heel_{side}", [min(3.5 * s, 5.5 * s), 0.08, 2.4], [max(3.5 * s, 5.5 * s), 1.2, 4.6], "iron")

    leg(1)
    leg(-1)
    ground(m)
    return m


def _euler(rot):
    rx, ry, rz = (math.radians(v) for v in (rot or (0, 0, 0)))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    Ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    Rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))

    def mul(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return mul(Rz, mul(Ry, Rx))


def _turn(v, rot, piv):
    R = _euler(rot)
    d = [v[i] - piv[i] for i in range(3)]
    return [piv[i] + sum(R[i][k] * d[k] for k in range(3)) for i in range(3)]


def world_points(m):
    """Every cube corner in the rest pose with cube and bone rotations applied (for grounding and checks)."""
    by = {b.name: b for b in m.bones}
    out = []
    for b in m.bones:
        chain = []
        x = b
        while x is not None:
            chain.append(x)
            x = by.get(x.parent)
        for c in b.cubes:
            f = [v - c.inflate for v in c.frm]
            t = [v + c.inflate for v in c.to]
            for corner in ((px, py, pz) for px in (f[0], t[0]) for py in (f[1], t[1]) for pz in (f[2], t[2])):
                v = list(corner)
                if c.rot:
                    v = _turn(v, c.rot, c.piv)
                for bb in chain:
                    if bb.rot:
                        v = _turn(v, bb.rot, bb.pivot)
                out.append((b.name, v))
    return out


def ground(m):
    """Shift the whole model so the lowest foot corner stands on y = 0."""
    lo = min(v[1] for name, v in world_points(m) if name.startswith(("foot_", "shin_", "leg_")))
    if abs(lo) < 1e-3:
        return
    for b in m.bones:
        b.pivot[1] -= lo
        for c in b.cubes:
            c.frm[1] -= lo
            c.to[1] -= lo
            if c.piv:
                c.piv[1] -= lo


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
    "green_copper": "16352c 1f4a3c 2a5f4d 377560 4a8c73 62a48a 85bea4 b0d8c4",
}


def tone(ramp, i):
    h = PAL[ramp].split()[max(0, min(7, int(i)))]
    return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))


def _hash(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def paint(m):
    """Face by face, by material. Plates: calm blued steel with a lit top edge and a shaded lower edge, rivets only in
    the corners of big faces, a seam across tall faces, rime on top edges. Copper: lit column down the middle of each
    facet, rivet rows on the seams, a few patina spots. Brass: bright top line. Iron: dark with grease runs. The fire
    door and the visor go into the glow mask."""
    img = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))
    glow = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))

    def px(x, y, col, g=False):
        if 0 <= x < m.tw and 0 <= y < m.th:
            img.putpixel((x, y), col + (255,))
            if g:
                glow.putpixel((x, y), col + (255,))

    def plate(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                n = _hash(x, y, 7)
                if name == "up":
                    ring = xx in (0, w - 1) or yy in (0, h - 1)
                    t = 4 + (1 if n > 0.98 else 0)
                    col = tone("frost", 5 if n > 0.6 else 4) if ring and n > 0.3 else tone("plate", t)
                    px(x, y, col)
                    continue
                if name == "down":
                    px(x, y, tone("plate", 1))
                    continue
                t = 3
                if yy == 0:
                    t = 6
                elif yy == 1 and h > 3:
                    t = 4
                elif yy == h - 1:
                    t = 1
                elif xx == 0:
                    t = 4
                elif xx == w - 1:
                    t = 2
                if t == 3 and n > 0.98:
                    t = 4
                col = tone("plate", t)
                if yy == 0 and n > 0.45:
                    col = tone("frost", 6 if n > 0.75 else 5)
                # a row of rivets under the top edge reads as a riveted seam; two rivets with dark marks under them
                # and a line across the plate read as a face, so no corner rivets and no seam line
                if w >= 6 and h >= 5 and yy == 2 and 1 <= xx <= w - 2 and xx % 3 == 1:
                    col = tone("steel", 6)
                px(x, y, col)

    def copper(name, x0, y0, w, h):
        cols = [4, 5, 6, 5, 4, 3, 3, 4]
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                n = _hash(x, y, 11)
                if name in ("up", "down"):
                    t = 4 if name == "up" else 2
                else:
                    t = cols[(xx * 8 // max(1, w)) % 8] if w > 2 else 4
                    if yy == 0:
                        t = 6
                    elif yy == h - 1:
                        t = 2
                    if xx == 0 and yy % 3 == 1 and 0 < yy < h - 1:
                        t = 7
                col = tone("copper", t)
                if name != "down" and n > 0.965:
                    col = tone("green_copper", 5 if n > 0.985 else 4)
                px(x, y, col)

    def brass(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                n = _hash(x, y, 13)
                if name == "down":
                    t = 2
                elif name == "up":
                    t = 5 if n > 0.2 else 6
                else:
                    t = 6 if yy == 0 else (2 if yy == h - 1 and h > 2 else (5 if yy == 1 else 4))
                    if yy == 1 and n > 0.85:
                        t = 7
                px(x, y, tone("brass", t))

    def iron(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                t = 3
                if name not in ("up", "down"):
                    if yy == 0:
                        t = 5
                    elif yy == h - 1:
                        t = 1
                    elif _hash(x0 + xx, 0, 17) > 0.8 and yy > h // 2:
                        t = 2
                else:
                    t = 4 if name == "up" else 1
                px(x, y, tone("iron", t))

    def steel(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                t = [6, 5, 3, 2][min(3, xx)] if name not in ("up", "down") else 5
                px(x0 + xx, y0 + yy, tone("steel", t))

    def glow_door(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                if name != "north":
                    px(x, y, tone("iron", 2))
                    continue
                if xx % 2 == 1:
                    px(x, y, tone("iron", 2 if yy < h - 1 else 1))
                else:
                    t = 7 if yy >= h - 2 else (6 if yy >= h // 2 else 5)
                    px(x, y, tone("glow", t), g=True)

    def eyes(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                if name != "north":
                    px(x, y, tone("iron", 1))
                    continue
                hot = xx in (1, 2, w - 3, w - 2)
                px(x, y, tone("eyes", 7 if hot else 5), g=True)

    def gauge(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                if name != "north":
                    px(x, y, tone("brass", 3))
                    continue
                ring = xx in (0, w - 1) or yy in (0, h - 1)
                px(x, y, tone("brass", 6 if (ring and xx + yy < w) else 3) if ring else tone("cream", 7))
        if name == "north" and w >= 2 and h >= 2:
            px(x0 + w - 2 if w > 2 else x0, y0 + 1 if h > 2 else y0, tone("red", 4))

    def grille(name, x0, y0, w, h):
        for yy in range(h):
            for xx in range(w):
                x, y = x0 + xx, y0 + yy
                if name == "north" and 0 < xx < w - 1:
                    px(x, y, tone("iron", 0 if yy % 2 == 0 else 5))
                else:
                    px(x, y, tone("iron", 3 if yy else 5))

    paint_fn = {"plate": plate, "copper": copper, "brass": brass, "iron": iron, "steel": steel, "glow": glow_door,
                "eyes": eyes, "gauge": gauge, "grille": grille}
    for c in m.cubes():
        for name, (x0, y0, w, h) in faces(c).items():
            paint_fn[c.mat](name, x0, y0, w, h)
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
        "foot_r": {"rotation": [wave(12, 1.2, 200), 0, 0]},
        "foot_l": {"rotation": [wave(12, 1.2, 20), 0, 0]},
        "body": {"position": [0, f"math.abs({wave(1.2, 1.2)})", 0], "rotation": [0, wave(4, 1.2), wave(2, 1.2)]},
        "chest": {"rotation": [0, wave(-5, 1.2), 0]},
        "head": {"rotation": [0, wave(4, 1.2, 90), 0]},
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
        "finger_l0": {"rotation": [wave(14, 0.4, 0, 10), 0, 0]},
        "finger_l1": {"rotation": [wave(14, 0.4, 40, 10), 0, 0]},
        "finger_l2": {"rotation": [wave(-14, 0.4, 0, -10), 0, 0]},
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
