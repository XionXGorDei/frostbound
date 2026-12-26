#!/usr/bin/env python3
"""Models of the settlement furnace (печь поселения): the formed multiblock as one machine, drawn by its block
entity renderer.

Usage: python tools/furnace_model.py [repo_dir] [--preview out_dir]
Writes assets/frostescalation/models/block/settlement_furnace/*.json; with --preview also renders pictures with
model_render.py (not the game: no smooth light, no shadows).

Geometry is written in pixels of the whole 3x3x5 structure (1 block = 16 px, x and z 0..48 from its north-west
corner, y up from its floor, the front faces north). Vanilla model elements must stay within -16..32, so the JSON is
stored at half size around OFFSET and the renderer scales it back by 2: json = (px - OFFSET) / 2.

The look follows the drill of the reference: an octagonal riveted copper drum with dark steel bands on four legs
with copper feet, a brick ash pit under it, a fire door and the porthole of the heart in front, a gauge on the left,
radiator fins on the right, a duct at the back, a lid with a chimney. Tiers add parts:
- T1: rusty patched drum, one chimney, plain gauge;
- T2: brass trim and frame, second band of rivets, radiators on both sides, valve wheel, capped chimney;
- T3: polished drum, cage with amber thermal crystals on the lid, twin chimney, bigger porthole.
Textures (one 128x128 atlas per tier) are drawn by furnace_art.py, which owns the atlas layout.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import furnace_art  # noqa: E402
from furnace_art import LAYOUT  # noqa: E402

OFFSET = (16.0, 32.0, 16.0)
ATLAS = furnace_art.ATLAS_SIZE
SQ2 = math.sqrt(2.0)
CX = CZ = 24.0


def r(v):
    return round(v, 4)


class Model:
    def __init__(self, texture):
        self.texture = texture
        self.elements = []

    def uv(self, region, flip_u=False, flip_v=False, sub=None):
        """Atlas region (name or (x, y, w, h) in texels) as model uv; sub = (x, y, w, h) inside the region."""
        x, y, w, h = LAYOUT[region] if isinstance(region, str) else region
        if sub:
            x, y, w, h = x + sub[0], y + sub[1], sub[2], sub[3]
        k = 16.0 / ATLAS
        u0, v0, u1, v1 = x * k, y * k, (x + w) * k, (y + h) * k
        if flip_u:
            u0, u1 = u1, u0
        if flip_v:
            v0, v1 = v1, v0
        return [r(u0), r(v0), r(u1), r(v1)]

    def box(self, frm, to, faces, rot=None, shade=True, name=None):
        """faces: {face: region | (region, uv_rotation) | dict(region=..., rot=..., sub=..., flip_u=...)}."""
        el = {"from": [r((frm[i] - OFFSET[i]) / 2) for i in range(3)],
              "to": [r((to[i] - OFFSET[i]) / 2) for i in range(3)], "faces": {}}
        for i in range(3):
            assert -16 <= el["from"][i] <= 32 and -16 <= el["to"][i] <= 32, (name, frm, to)
        if name:
            el["name"] = name
        if not shade:
            el["shade"] = False
        if rot:
            axis, angle, origin = rot
            el["rotation"] = {"angle": angle, "axis": axis,
                              "origin": [r((origin[i] - OFFSET[i]) / 2) for i in range(3)]}
        for face, spec in faces.items():
            if spec is None:
                continue
            if isinstance(spec, str):
                spec = {"region": spec}
            elif isinstance(spec, tuple):
                spec = {"region": spec[0], "rot": spec[1]}
            f = {"uv": self.uv(spec["region"], spec.get("flip_u", False), spec.get("flip_v", False), spec.get("sub")),
                 "texture": "#atlas"}
            if spec.get("rot"):
                f["rotation"] = spec["rot"]
            el["faces"][face] = f
        self.elements.append(el)

    def octagon(self, y0, y1, side, faces, top=None, bottom=None, cx=CX, cz=CZ, name=None, top_drop=0.0):
        """Octagonal prism from two crossed boxes and four boxes turned 45 degrees.

        faces: region for the eight sides, or a list of eight regions starting north and going clockwise
        (N, NE, E, SE, S, SW, W, NW). top/bottom: a uniform region for the tops of all six boxes (overlaps are hidden
        or the same colour), or None. top_drop lowers the diagonal boxes' tops so coplanar faces don't flicker.
        """
        h = side * (1 + SQ2) / 2
        sides = faces if isinstance(faces, list) else [faces] * 8
        half = side / 2
        n, ne, e, se, s, sw, w, nw = sides
        # cross box along x: east and west flats
        self.box((cx - h, y0, cz - half), (cx + h, y1, cz + half), {"east": e, "west": w, "up": top, "down": bottom},
                 name=name)
        # cross box along z: north and south flats
        self.box((cx - half, y0, cz - h), (cx + half, y1 - top_drop * 0.5, cz + h),
                 {"north": n, "south": s, "up": top, "down": bottom}, name=name)
        # diagonals: built facing north or south, then turned about the centre
        for face_region, angle, outward in ((nw, 45, "north"), (ne, -45, "north"), (se, 45, "south"), (sw, -45, "south")):
            if outward == "north":
                frm, to = (cx - half, y0, cz - h), (cx + half, y1 - top_drop, cz)
            else:
                frm, to = (cx - half, y0, cz), (cx + half, y1 - top_drop, cz + h)
            self.box(frm, to, {outward: face_region, "up": top, "down": bottom}, rot=("y", angle, (cx, y0, cz)),
                     name=name)

    def disc(self, y, width, region, cx=CX, cz=CZ, down=False, name=None):
        """A flat square face with an octagon (or any shape) cut out of its texture: tops of lids and caps."""
        half = width / 2
        if down:
            self.box((cx - half, y, cz - half), (cx + half, y, cz + half), {"down": region}, name=name)
        else:
            self.box((cx - half, y, cz - half), (cx + half, y, cz + half), {"up": region}, name=name)

    def json(self):
        return {"textures": {"atlas": self.texture, "particle": self.texture}, "elements": self.elements}


def octagon_half(side):
    return side * (1 + SQ2) / 2


# Main dimensions (px). The drum: side 16 so every face is one 16 px plate.
DRUM_SIDE = 16.0
DRUM_H = octagon_half(DRUM_SIDE)            # 19.31: flats at 4.69 / 43.31
DRUM_Y0, DRUM_Y1 = 12.0, 44.0
BAND_SIDE = DRUM_SIDE * (DRUM_H + 1) / DRUM_H
# T1: two thin steel straps; T2 and T3: wide brass bands
BANDS = {1: ((15.0, 17.0), (41.0, 43.0)), 2: ((14.0, 18.0), (39.0, 43.0)), 3: ((14.0, 18.0), (39.0, 43.0))}
LID_SIDE = DRUM_SIDE * (DRUM_H - 1.5) / DRUM_H
LID_Y0, LID_Y1 = 44.0, 47.0
DOME_SIDE = 10.0
DOME_Y0, DOME_Y1 = 47.0, 50.0
# where the chimney collar sits: T2 has a taller brass dome
DOME_TOP = {1: 50.0, 2: 54.0, 3: 50.0}
# faces of the drum, N, NE, E, SE, S, SW, W, NW: the vents (plate_c) face the front diagonals
PLATES = ["plate_front", "plate_c", "plate_a", "plate_b", "plate_a", "plate_b", "plate_a", "plate_c"]
FRONT_Z = CZ - DRUM_H                        # 4.69: the front flat


def base(m, tier):
    """Feet, legs, ash pit, drum, bands, lid: shared by all tiers (textures differ by atlas)."""
    # copper feet on the corners
    for fx in (1.0, 39.0):
        for fz in (1.0, 39.0):
            m.box((fx, 0, fz), (fx + 8, 5, fz + 8),
                  {"north": "foot_side", "south": "foot_side", "east": "foot_side", "west": "foot_side",
                   "up": "foot_top"}, name="foot")
    # legs: steel posts on the feet with a bracket to the drum under the lower band
    for lx, lz, angle in ((3.5, 3.5, 45), (41.5, 3.5, -45), (41.5, 41.5, 45), (3.5, 41.5, -45)):
        m.box((lx, 5, lz), (lx + 3, 16, lz + 3),
              {"north": "leg", "south": "leg", "east": "leg", "west": "leg", "up": "steel_flat"}, name="leg")
    # brackets from each post to the drum's diagonal face under the lower band. A box is built pointing north or
    # south from the post and turned 45 degrees about it (north +45 -> north-west, south +45 -> south-east).
    length = math.hypot(CX - 5.0, CZ - 5.0) - DRUM_H + 1.0
    for lx, lz, south, a in ((5.0, 5.0, True, 45), (43.0, 5.0, True, -45), (43.0, 43.0, False, 45),
                             (5.0, 43.0, False, -45)):
        if south:
            frm, to, end = (lx - 1, 12.5, lz), (lx + 1, 15.5, lz + length), "south"
        else:
            frm, to, end = (lx - 1, 12.5, lz - length), (lx + 1, 15.5, lz), "north"
        m.box(frm, to, {"east": "bracket", "west": "bracket", "up": "steel_flat", "down": "steel_flat",
                        end: "steel_flat"}, rot=("y", a, (lx, 12.5, lz)), name="bracket")
    # brick ash pit under the drum, with a small ash door in front
    m.box((12, 0, 12), (36, 12, 36),
          {"north": "brick_side", "south": "brick_side", "east": "brick_side", "west": "brick_side"}, name="ash_pit")
    m.box((19, 3, 11.4), (29, 9, 12), {"north": "ash_door", "east": "steel_flat", "west": "steel_flat",
                                       "up": "steel_flat", "down": "steel_flat"}, name="ash_door")
    # the drum
    m.octagon(DRUM_Y0, DRUM_Y1 - 0.1, DRUM_SIDE, PLATES, top="drum_flat", bottom="steel_flat", name="drum")
    # bands (stick out 1 px)
    band = "band" if tier < 2 else "band_brass"
    band_flat = "band_flat" if tier < 2 else "brass_flat"
    for y0, y1 in BANDS[tier]:
        m.octagon(y0, y1, BAND_SIDE, band, top=band_flat, bottom=band_flat, name="band", top_drop=0.02)
    # lid: narrower octagon with a cut-out top, then a small dome and the collar of the chimney
    m.octagon(LID_Y0, LID_Y1 - 0.1, LID_SIDE, "lid_side", top="drum_flat", name="lid")
    m.disc(LID_Y1, 2 * octagon_half(LID_SIDE), "lid_top", name="lid_top")
    m.disc(DRUM_Y1 + 0.01, 2 * DRUM_H, "drum_top", name="drum_top")  # rim of the drum around the lid
    if tier == 2:
        # a brass steam dome in two steps with a safety valve and a whistle
        m.octagon(47.0, 50.9, 12.0, "dome_brass", top="brass_flat", name="dome")
        m.octagon(50.9, 53.9, 8.0, "dome_brass", top="brass_flat", name="dome")
        m.disc(54.0, 2 * octagon_half(8.0), "dome_top", name="dome_top")
        m.box((30.5, 47, 13.5), (33.5, 54, 16.5), {"north": "valve", "south": "valve", "east": "valve",
                                                   "west": "valve", "up": "brass_flat"}, name="safety_valve")
        m.box((33.5, 52, 14.5), (37.5, 53, 15.5), {"north": "red_flat", "south": "red_flat", "east": "red_flat",
                                                   "up": "red_flat", "down": "red_flat"}, name="valve_lever")
        m.box((15.5, 47, 30.5), (17.5, 57, 32.5), {"north": "pipe_thin", "south": "pipe_thin",
                                                   "east": "pipe_thin", "west": "pipe_thin"}, name="whistle")
        m.box((14.5, 57, 29.5), (18.5, 60, 33.5), {"north": "valve", "south": "valve", "east": "valve",
                                                   "west": "valve", "up": "brass_flat", "down": "brass_flat"},
              name="whistle_bell")
    else:
        m.octagon(DOME_Y0, DOME_Y1 - 0.1, DOME_SIDE, "dome_side", top="drum_flat", name="dome")
        m.disc(DOME_Y1, 2 * octagon_half(DOME_SIDE), "dome_top", name="dome_top")


DOOR = (17.0, 19.0, 31.0, 29.0)        # x0, y0, x1, y1 on the front flat
PORTHOLE = (19.0, 30.0, 29.0, 40.0)
GAUGE = (27.0, 20.0, 35.0, 28.0)       # y0, z0, y1, z1 on the west flat
GAUGE_PIVOT = (CX - DRUM_H - 1.6, 31.0, 24.0)


def front(m, tier):
    z = FRONT_Z
    x0, y0, x1, y1 = DOOR
    # fire door: cast iron, proud of the drum by 1 px, between the bands
    m.box((x0, y0, z - 1), (x1, y1, z), {"north": "door", "up": "steel_flat", "down": "steel_flat",
                                          "east": "steel_flat", "west": "steel_flat"}, name="door")
    # hinges on the viewer's left (+x is on the left when looking at a north face)
    for hy in (y0 + 1.5, y1 - 3.5):
        m.box((x1, hy, z - 1.5), (x1 + 1.5, hy + 2, z), {"north": "hinge", "up": "steel_flat", "down": "steel_flat",
                                                          "east": "steel_flat"}, name="hinge")
    # latch on the right
    m.box((x0 + 0.5, 23, z - 2.5), (x0 + 1.5, 25, z - 1), {"north": "steel_flat", "west": "steel_flat",
                                                            "east": "steel_flat", "up": "steel_flat",
                                                            "down": "steel_flat"}, name="latch")
    # porthole of the heart: brass ring with glass, between the door and the upper band
    px0, py0, px1, py1 = PORTHOLE
    m.box((px0, py0, z - 1.5), (px1, py1, z), {"north": "porthole", "up": "brass_flat", "down": "brass_flat",
                                               "east": "brass_flat", "west": "brass_flat"}, name="porthole")


def side_parts(m, tier):
    # gauge on the west flat (the viewer's right when looking at the front)
    wx = CX - DRUM_H
    gy0, gz0, gy1, gz1 = GAUGE
    m.box((wx - 1.5, gy0, gz0), (wx, gy1, gz1), {"west": "gauge", "up": "brass_flat", "down": "brass_flat",
                                                  "north": "brass_flat", "south": "brass_flat"}, name="gauge")
    # small pipe from the gauge up into the lid
    m.box((wx - 1, gy1, 23.5), (wx, 44, 24.5), {"west": "pipe_thin", "north": "pipe_thin", "south": "pipe_thin"},
          name="gauge_pipe")
    # radiator on the east flat: fins between two headers; T2 and T3 get a taller one with more fins
    ex = CX + DRUM_H
    fins, y0, y1 = (3, 20, 34) if tier < 2 else (5, 19, 36)
    first = CZ - (fins - 1) * 3.2 / 2 - 0.5
    for k in range(fins):
        fz = first + k * 3.2
        m.box((ex, y0, fz), (ex + 4, y1, fz + 1),
              {"north": "fin", "south": "fin", "east": "fin_edge", "up": "steel_flat", "down": "steel_flat"},
              name="fin")
    for hy in (y0 + 1.5, y1 - 4.0):
        m.box((ex, hy, first - 0.75), (ex + 2.5, hy + 2.5, first + (fins - 1) * 3.2 + 1.75),
              {"east": "header", "up": "header", "down": "header", "north": "pipe_end", "south": "pipe_end"},
              name="header")
    # duct at the back: out of the drum, down into the ground
    bz = CZ + DRUM_H
    m.box((22, 22, bz), (26, 26, bz + 3), {"east": "pipe", "west": "pipe", "up": "pipe", "down": "pipe"},
          name="duct")
    m.box((21.5, 0, bz + 2.5), (26.5, 26.5, bz + 3.5 + 1.5),
          {"east": "pipe_v", "west": "pipe_v", "south": "pipe_v", "north": "pipe_v", "up": "pipe_end"}, name="duct")
    m.box((21, 9, bz + 2), (27, 11, bz + 5.5),
          {"east": "pipe_ring", "west": "pipe_ring", "south": "pipe_ring", "north": "pipe_ring",
           "up": "steel_flat", "down": "steel_flat"}, name="duct_ring")


def chimney(m, tier, x=CX, z=CZ, top=80.0, width=8.0, name="chimney", collar=True):
    half = width / 2
    dome = DOME_TOP[tier]
    foot = dome + 3 if collar else LID_Y1
    if collar:
        m.box((x - 6, dome, z - 6), (x + 6, dome + 3, z + 6),
              {"north": "collar", "south": "collar", "east": "collar", "west": "collar", "up": "collar_top"},
              name="collar")
    m.box((x - half, foot, z - half), (x + half, top - 3, z + half),
          {"north": "chimney", "south": "chimney", "east": "chimney", "west": "chimney"}, name=name)
    # copper band on the pipe
    band_y = min(64.0, top - 9)
    m.box((x - half - 0.5, band_y, z - half - 0.5), (x + half + 0.5, band_y + 2, z + half + 0.5),
          {"north": "chimney_band", "south": "chimney_band", "east": "chimney_band", "west": "chimney_band",
           "up": "steel_flat", "down": "steel_flat"}, name="chimney_band")
    # spark arrestor cap
    m.box((x - half - 1.5, top - 3, z - half - 1.5), (x + half + 1.5, top - 1, z + half + 1.5),
          {"north": "cap", "south": "cap", "east": "cap", "west": "cap", "up": "cap_top", "down": "cap"},
          name="cap")
    m.box((x - half + 0.5, top - 1, z - half + 0.5), (x + half - 0.5, top + 1.5, z + half - 0.5),
          {"north": "mesh", "south": "mesh", "east": "mesh", "west": "mesh", "up": "mesh_top"}, name="mesh")
    if tier >= 2 and collar:
        m.box((x - half - 2.0, top + 1.5, z - half - 2.0), (x + half + 2.0, top + 2.5, z + half + 2.0),
              {"north": "cap", "south": "cap", "east": "cap", "west": "cap", "up": "cap_top", "down": "cap"},
              name="hat")


def tier_parts(m, tier):
    if tier >= 2:
        # brass valve wheel on the west flat, under the gauge
        wx = CX - DRUM_H
        m.box((wx - 2.5, 18.5, 21), (wx - 1.5, 24.5, 27), {"west": "wheel", "east": "wheel", "north": "brass_flat",
                                                           "south": "brass_flat", "up": "brass_flat",
                                                           "down": "brass_flat"}, name="wheel")
        m.box((wx - 1.5, 21, 23.5), (wx, 22, 24.5), {"west": "brass_flat", "up": "brass_flat", "down": "brass_flat",
                                                     "north": "brass_flat", "south": "brass_flat"}, name="stem")
        # brass trim: a thin ring under the lid
        m.octagon(43.0, 44.0, DRUM_SIDE * (DRUM_H + 0.6) / DRUM_H, "brass_trim", top="brass_flat", name="trim",
                  top_drop=0.02)
    if tier >= 3:
        # four clusters of amber thermal crystals in brass sockets around the chimney, like the drill's crystals:
        # a big upright prism with a pointed tip and a smaller one leaning outwards
        for (qx, qz), lean in zip(CRYSTALS, ((-1, -1), (1, -1), (1, 1), (-1, 1))):
            m.box((qx - 3, LID_Y1, qz - 3), (qx + 3, LID_Y1 + 2, qz + 3),
                  {"north": "socket", "south": "socket", "east": "socket", "west": "socket",
                   "up": "brass_flat"}, name="socket")
            for x0, y0, size, height, tilt in crystal_parts(qx, qz, lean):
                h = size / 2
                axis, angle = tilt
                rot = (axis, angle, (x0, y0, qz)) if angle else ("y", 45, (x0, y0, qz))
                m.box((x0 - h, y0, qz - h), (x0 + h, y0 + height, qz + h),
                      {"north": "crystal", "south": "crystal", "east": "crystal", "west": "crystal",
                       "up": "crystal_top"}, rot=rot, name="crystal")
                m.box((x0 - h / 2, y0 + height, qz - h / 2), (x0 + h / 2, y0 + height + size * 0.8, qz + h / 2),
                      {"north": "crystal_tip", "south": "crystal_tip", "east": "crystal_tip", "west": "crystal_tip",
                       "up": "crystal_top"}, rot=rot, name="crystal_tip")


def crystal_parts(qx, qz, lean):
    """(x, y, size, height, (axis, angle)) of the crystals of one cluster: one upright, one leaning out on z."""
    big = (qx, LID_Y1 + 1.5, 4.0, 12.0, ("y", 0))
    side = 22.5 if lean[0] > 0 else -22.5
    small = (qx + lean[0] * 1.5, LID_Y1 + 1.5, 3.0, 7.0, ("z", -side))
    return [big, small]


CRYSTALS = ((14.5, 14.5), (33.5, 14.5), (33.5, 33.5), (14.5, 33.5))


def build(tier):
    m = Model(f"frostescalation:block/settlement_furnace/t{tier}")
    base(m, tier)
    front(m, tier)
    side_parts(m, tier)
    chimney(m, tier, width=8.0 if tier == 1 else 10.0, top=80.0 if tier < 3 else 82.0)
    if tier >= 3:
        chimney(m, tier, x=CX - 9.5, z=CZ + 8.5, top=70.0, width=6.0, name="chimney2", collar=False)
    tier_parts(m, tier)
    return m


def build_glow(tier):
    """Parts drawn full bright while the furnace burns: the door grate and the heart, T3 crystals."""
    m = Model(f"frostescalation:block/settlement_furnace/t{tier}")
    z = FRONT_Z
    x0, y0, x1, y1 = DOOR
    m.box((x0, y0, z - 1.02), (x1, y1, z - 1.02), {"north": "door_glow"}, shade=False, name="door_glow")
    px0, py0, px1, py1 = PORTHOLE
    m.box((px0, py0, z - 1.52), (px1, py1, z - 1.52), {"north": "porthole_glow"}, shade=False, name="heart_glow")
    if tier >= 3:
        # the vents of the front diagonals glow amber
        h = DRUM_H + 0.05
        half = DRUM_SIDE / 2
        for angle in (45, -45):
            m.box((CX - half, DRUM_Y0, CZ - h), (CX + half, DRUM_Y1 - 0.1, CZ - h + 0.5), {"north": "plate_c_glow"},
                  rot=("y", angle, (CX, DRUM_Y0, CZ)), shade=False, name="vent_glow")
        for (qx, qz), lean in zip(CRYSTALS, ((-1, -1), (1, -1), (1, 1), (-1, 1))):
            for x0, y0, size, height, tilt in crystal_parts(qx, qz, lean):
                h = size / 2 + 0.05
                axis, angle = tilt
                rot = (axis, angle, (x0, y0, qz)) if angle else ("y", 45, (x0, y0, qz))
                m.box((x0 - h, y0, qz - h), (x0 + h, y0 + height, qz + h),
                      {"north": "crystal_glow", "south": "crystal_glow", "east": "crystal_glow",
                       "west": "crystal_glow"}, rot=rot, shade=False, name="crystal_glow")
    return m


def build_snow(tier):
    """Snow on top while the furnace stands cold under the open sky."""
    m = Model("minecraft:block/snow")
    m.texture = "minecraft:block/snow"
    snow = {"region": (0, 0, ATLAS, ATLAS)}  # uv over the whole vanilla snow texture
    def s(frm, to):
        m.box(frm, to, {"up": snow, "north": snow, "south": snow, "east": snow, "west": snow})
    m.octagon(LID_Y1, LID_Y1 + 1.2, LID_SIDE * 0.92, snow, top=snow, name="snow_lid", top_drop=0.02)
    for fx in (1.0, 39.0):
        for fz in (1.0, 39.0):
            s((fx + 0.5, 5, fz + 0.5), (fx + 7.5, 6, fz + 7.5))
    return m


def build_needle():
    """Gauge needle, turned by the renderer about GAUGE_PIVOT (x axis); drawn pointing up."""
    m = Model("frostescalation:block/settlement_furnace/t1")
    px, py, pz = GAUGE_PIVOT
    m.box((px, py - 0.5, pz - 0.5), (px, py + 3, pz + 0.5), {"west": "needle"}, shade=False, name="needle")
    return m


def write_models(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/models/block/"
                       "settlement_furnace")
    os.makedirs(out, exist_ok=True)
    models = {}
    for tier in (1, 2, 3):
        models[f"t{tier}"] = build(tier)
        models[f"t{tier}_glow"] = build_glow(tier)
    models["snow"] = build_snow(1)
    models["needle"] = build_needle()
    for name, m in models.items():
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(m.json(), fh, separators=(",", ":"))
            fh.write("\n")
    return models


def structure_matrix(origin=(0, 0, 0), facing_deg=0):
    """What the block entity renderer does: move to the structure corner, turn, undo the half-size storage."""
    import numpy as np
    from model_render import translate, scale, rotate_y
    return (translate(*origin) @ rotate_y(facing_deg, 24, 24) @ translate(*OFFSET) @ scale(2.0))


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i:i + 2]
    repo = args[0] if args else os.path.dirname(HERE)
    furnace_art.write_textures(repo)
    models = write_models(repo)
    import furnace_resources
    furnace_resources.write(repo)
    if preview:
        import furnace_preview
        furnace_preview.render_all(repo, models, preview)


if __name__ == "__main__":
    main()
