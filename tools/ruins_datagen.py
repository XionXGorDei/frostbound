#!/usr/bin/env python3
"""Old-world ruins for Frost Escalation: structure templates (.nbt) and all of their data.

Usage: python tools/ruins_datagen.py [resources_dir]
Default resources_dir: mods/frost-escalation/src/main/resources

Writes, under data/frostescalation:
  structure/ruins/<kind>/<variant>.nbt         clean templates, decay is applied in game per tier
  worldgen/structure/ruin_<kind>_t<n>.json     one structure per kind and tier
  worldgen/structure_set/ruins.json            the one grid all ruins share
  worldgen/template_pool, worldgen/processor_list, tags/worldgen/..., loot_table/..., advancement/ruins, recipe, tags
and under assets/frostescalation the block states and models of the ruin blocks.

Template conventions (RuinDecayProcessor relies on them): layer y=0 is the floor or foundation at ground level, air
inside buildings is written explicitly, everything outside is structure void so the terrain and snow stay. Barrels and
chests without a LootTable are crate spots (the tier decides how many get loot); "{tier}" in a LootTable is filled in.
Salvage blocks are spots too: templates carry more than any tier keeps. Deterministic: fixed seeds.
"""
import gzip
import json
import math
import os
import random
import struct
import sys

NS = "frostescalation"
DATA_VERSION = 3955  # 1.21.1
AIR = "minecraft:air"


# ------------------------------------------------------------------ NBT
def _str(out, s):
    b = s.encode("utf-8")
    out.append(struct.pack(">H", len(b)))
    out.append(b)


def _tag_id(v):
    if isinstance(v, bool) or isinstance(v, int):
        return 3
    if isinstance(v, float):
        return 6
    if isinstance(v, str):
        return 8
    if isinstance(v, list):
        return 9
    if isinstance(v, dict):
        return 10
    raise TypeError(v)


def _payload(out, v):
    t = _tag_id(v)
    if t == 3:
        out.append(struct.pack(">i", int(v)))
    elif t == 6:
        out.append(struct.pack(">d", v))
    elif t == 8:
        _str(out, v)
    elif t == 9:
        inner = _tag_id(v[0]) if v else 0
        out.append(struct.pack(">bi", inner, len(v)))
        for item in v:
            _payload(out, item)
    else:
        for k, item in v.items():
            out.append(struct.pack(">b", _tag_id(item)))
            _str(out, k)
            _payload(out, item)
        out.append(b"\x00")


def write_nbt(path, root):
    out = [struct.pack(">b", 10)]
    _str(out, "")
    _payload(out, root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(b"".join(out))


def parse_state(s):
    if "[" not in s:
        return {"Name": s}
    name, props = s[:-1].split("[", 1)
    return {"Name": name, "Properties": dict(p.split("=") for p in props.split(","))}


# ------------------------------------------------------------------ builder
FENCES = ("_fence",)
PANES = ("glass_pane", "iron_bars")


def mc(name, **props):
    """Block state string; underscores in keyword names are kept (shape=..., half=...)."""
    name = name if ":" in name else "minecraft:" + name
    if not props:
        return name
    return name + "[" + ",".join(f"{k}={str(v).lower()}" for k, v in props.items()) + "]"


def fe(name, **props):
    return mc(NS + ":" + name, **props)


def base(state):
    return state.split("[", 1)[0]


class Build:
    """A template in its own coordinates: x east, y up, z south. cells: (x, y, z) -> (state, nbt or None)."""

    def __init__(self, sx, sy, sz, seed):
        self.sx, self.sy, self.sz = sx, sy, sz
        self.cells = {}
        self.rng = random.Random(seed)

    def inside(self, x, y, z):
        return 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz

    def set(self, x, y, z, state, nbt=None):
        if self.inside(x, y, z):
            self.cells[(x, y, z)] = (state, nbt)

    def get(self, x, y, z):
        c = self.cells.get((x, y, z))
        return c[0] if c else None

    def clear(self, x, y, z):
        self.cells.pop((x, y, z), None)

    def fill(self, x0, y0, z0, x1, y1, z1, state):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, state)

    def air(self, x0, y0, z0, x1, y1, z1):
        self.fill(x0, y0, z0, x1, y1, z1, AIR)

    def walls(self, x0, z0, x1, z1, y0, y1, state):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, z0, state)
                self.set(x, y, z1, state)
            for z in range(z0, z1 + 1):
                self.set(x0, y, z, state)
                self.set(x1, y, z, state)

    def room(self, x0, z0, x1, z1, floor, wall, h, corner=None):
        """Floor at y=0, walls 1..h, air inside up to h."""
        self.fill(x0, 0, z0, x1, 0, z1, floor)
        self.walls(x0, z0, x1, z1, 1, h, wall)
        self.air(x0 + 1, 1, z0 + 1, x1 - 1, h, z1 - 1)
        if corner:
            for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
                self.fill(x, 1, z, x, h, z, corner)

    def gable_x(self, x0, x1, z0, z1, y, stairs, slab, fill=None, overhang=1):
        """Gable roof, ridge along x, eaves at y over walls z0/z1. Gable ends filled with `fill`."""
        za, zb = z0 - overhang, z1 + overhang
        step = 0
        while za + step <= zb - step:
            lo, hi = za + step, zb - step
            yy = y + step
            for x in range(x0 - overhang, x1 + overhang + 1):
                if lo == hi:
                    self.set(x, yy, lo, slab)
                else:
                    self.set(x, yy, lo, mc(stairs, facing="south"))
                    self.set(x, yy, hi, mc(stairs, facing="north"))
            # under the stairs: wall plates along the eaves, gable end walls, air inside
            for z in range(max(lo + 1, z0), min(hi - 1, z1) + 1):
                for x in range(x0, x1 + 1):
                    if x in (x0, x1) or z in (lo + 1, hi - 1):
                        if fill:
                            self.set(x, yy, z, fill)
                    else:
                        self.set(x, yy, z, AIR)
            step += 1
        return y + step - 1

    def hcyl(self, x0, x1, cy, cz, r, shell, inside=AIR, axis="x"):
        """Horizontal cylinder along x (or z): shell ring, `inside` core."""
        for a in range(x0, x1 + 1):
            for dy in range(-int(r) - 1, int(r) + 2):
                for dz in range(-int(r) - 1, int(r) + 2):
                    d = math.hypot(dy, dz)
                    p = (a, cy + dy, cz + dz) if axis == "x" else (cz + dz, cy + dy, a)
                    if d <= r - 0.9:
                        if inside is not None:
                            self.set(*p, inside)
                    elif d <= r + 0.35:
                        self.set(*p, shell(a, dy, dz) if callable(shell) else shell)

    def vcyl(self, cx, cz, y0, y1, r, shell, inside=AIR):
        for y in range(y0, y1 + 1):
            for dx in range(-int(r) - 1, int(r) + 2):
                for dz in range(-int(r) - 1, int(r) + 2):
                    d = math.hypot(dx, dz)
                    if d <= r - 0.9:
                        if inside is not None:
                            self.set(cx + dx, y, cz + dz, inside)
                    elif d <= r + 0.35:
                        self.set(cx + dx, y, cz + dz, shell(y) if callable(shell) else shell)

    def chance(self, p):
        return self.rng.random() < p

    def pick(self, *options):
        return self.rng.choice(options)


def crate(b, x, y, z, facing="up"):
    b.set(x, y, z, mc("barrel", facing=facing), {})


def special(b, x, y, z, state, table):
    b.set(x, y, z, state, {"LootTable": f"{NS}:ruins/{table}"})


SALVAGE = (fe("broken_plating"), fe("pipe_debris"))


def salvage(b, x, y, z, facing=None):
    if facing:
        b.set(x, y, z, fe("dead_machine", facing=facing))
    else:
        b.set(x, y, z, b.pick(*SALVAGE))


def scatter(b, n, x0, z0, x1, z1, y=1, blocks=None, avoid=None):
    """Debris lying on the ground in a rectangle, only where the template has nothing yet."""
    placed = 0
    for _ in range(n * 6):
        if placed >= n:
            break
        x, z = b.rng.randint(x0, x1), b.rng.randint(z0, z1)
        if b.get(x, y, z) is not None or (avoid and avoid(x, z)):
            continue
        b.set(x, y, z, b.rng.choice(blocks) if blocks else b.pick(*SALVAGE))
        placed += 1


def autoconnect(b):
    """Initial pane/bars/fence connections; the game re-checks them on placement anyway."""
    def kind(s):
        if s is None or s == AIR:
            return None
        n = base(s)
        if n.endswith("glass_pane") or n == "minecraft:iron_bars":
            return "pane"
        if n.endswith("_fence"):
            return "fence"
        return "solid" if "[" not in s or "axis=" in s else "other"

    dirs = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    for (x, y, z), (s, nbt) in list(b.cells.items()):
        k = kind(s)
        if k not in ("pane", "fence"):
            continue
        props = {}
        for d, (dx, dz) in dirs.items():
            nk = kind(b.get(x + dx, y, z + dz))
            props[d] = "true" if nk == k or nk == "solid" else "false"
        b.cells[(x, y, z)] = (mc(base(s), **props), nbt)


# ------------------------------------------------------------------ the ruins
def wagons(variant):
    """Derailed freight train: boxcar off the rails, a tanker on its side, spilled crates. B has a diesel locomotive."""
    b = Build(24, 8, 10, 100 + variant)
    # track bed: gravel and sleepers along x at z=2..4, rails on z=3 with gaps
    for x in range(24):
        b.set(x, 0, 2, mc("gravel"))
        b.set(x, 0, 4, mc("gravel"))
        b.set(x, 0, 3, mc("stripped_spruce_log", axis="z") if x % 2 == 0 else mc("gravel"))
        if not b.chance(0.25):
            b.set(x, 1, 3, mc("rail", shape="east_west"))
    # boxcar, derailed to z=5..8: red-brown planked body with a dark iron frame and roof, wheel sets under it
    x0, x1, z0, z1 = 1, 10, 5, 8
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, 1, z, AIR)
    for x in (x0 + 1, x0 + 2, x1 - 2, x1 - 1):  # wheel sets
        b.set(x, 1, z0, mc("polished_blackstone"))
        b.set(x, 1, z1, mc("polished_blackstone"))
    b.fill(x0 + 3, 1, z0 + 1, x1 - 3, 1, z1 - 1, fe("pipe_debris"))
    b.fill(x0, 2, z0, x1, 2, z1, mc("polished_blackstone_slab", type="top"))
    for y in (3, 4, 5):
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                post = x in (x0, x1) or (x - x0) % 3 == 0
                b.set(x, y, z, mc("stripped_mangrove_log", axis="y") if post else mc("mangrove_planks"))
        for z in range(z0 + 1, z1):
            b.set(x0, y, z, mc("mangrove_planks"))
            b.set(x1, y, z, mc("mangrove_planks"))
    b.air(x0 + 1, 3, z0 + 1, x1 - 1, 5, z1 - 1)
    b.fill(x0, 6, z0, x1, 6, z1, mc("polished_deepslate_slab", type="bottom"))
    for x in range(x0, x1 + 1):
        b.set(x, 6, z0 + 1, mc("polished_deepslate"))  # roof ridge
        b.set(x, 6, z0 + 2, mc("polished_deepslate"))
    b.air(x0 + 4, 3, z1, x0 + 6, 4, z1)  # sliding door left open
    b.set(x0 + 7, 3, z1 + 1, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    crate(b, x0 + 1, 3, z0 + 1)
    crate(b, x0 + 2, 3, z0 + 1, "north")
    crate(b, x0 + 1, 4, z0 + 1)
    b.set(x0 + 8, 3, z0 + 2, fe("broken_plating"))
    b.set(x0 + 8, 3, z0 + 1, mc("hay_block"))
    # tanker on its side: a cylinder along x lying in the snow
    tx0, tx1 = 12 if variant == 0 else 13, 21
    b.hcyl(tx0, tx1, 2, 7, 1.6, lambda a, dy, dz: fe("broken_plating") if (a + dy) % 4 == 0 else fe("rusty_casing"))
    b.set(tx0 - 1, 2, 7, mc("iron_trapdoor", facing="west", half="bottom", open="true"))
    b.set((tx0 + tx1) // 2, 4, 7, mc("iron_trapdoor", facing="north", half="top", open="false"))
    b.set(tx1 - 2, 1, 5, fe("pipe_debris"))
    if variant == 0:
        # flatcar still on the rails with lashed crates
        b.fill(13, 1, 2, 22, 1, 4, mc("polished_blackstone_slab", type="bottom"))
        b.fill(13, 2, 2, 22, 2, 4, mc("dark_oak_slab", type="bottom"))
        for x in (14, 16, 17, 20):
            crate(b, x, 3, 3, b.pick("up", "east", "north"))
        crate(b, 16, 4, 3)
        b.set(19, 3, 2, mc("chain", axis="z"))
        b.set(19, 3, 4, mc("chain", axis="z"))
    else:
        # diesel locomotive nose: casing body, cab with windows, radiator grille
        lx0, lx1 = 12, 22
        b.fill(lx0, 1, 1, lx1, 1, 4, mc("polished_blackstone"))
        b.fill(lx0, 2, 1, lx1, 4, 4, fe("rusty_casing"))
        b.air(lx0 + 1, 2, 2, lx1 - 4, 4, 3)
        for x in range(lx0 + 1, lx1 - 3):
            salvage(b, x, 2, 2 + (x % 2), "north" if x % 2 else "south")
        b.fill(lx1 - 3, 2, 1, lx1, 6, 4, fe("rusty_casing"))
        b.air(lx1 - 2, 3, 2, lx1 - 1, 5, 3)
        for z in (1, 4):
            b.set(lx1 - 2, 4, z, mc("glass_pane"))
            b.set(lx1 - 1, 4, z, mc("glass_pane"))
        b.set(lx1, 4, 2, mc("glass_pane"))
        b.set(lx1, 4, 3, mc("glass_pane"))
        b.fill(lx1 - 3, 7, 1, lx1, 7, 4, mc("smooth_stone_slab", type="bottom"))
        b.set(lx1 - 1, 3, 2, fe("dead_machine", facing="east"))
        b.set(lx0, 3, 2, mc("iron_bars"))
        b.set(lx0, 3, 3, mc("iron_bars"))
        b.fill(lx0, 5, 1, lx1 - 4, 5, 4, mc("smooth_stone_slab", type="bottom"))
        crate(b, 20, 1, 6)
        crate(b, 22, 1, 7, "east")
    # spilled cargo and scrap around
    for (x, z, f) in ((11, 9, "east"), (0, 6, "up"), (12, 0, "north"), (23, 9, "up")):
        crate(b, x, 1, z, f)
    scatter(b, 14, 0, 0, 23, 9)
    b.set(5, 1, 9, fe("dead_machine", facing="south"))
    autoconnect(b)
    return b


def greenhouse(variant):
    """Glasshouse: stone base, copper frame, glass walls and a stepped glass roof, dead beds, frozen water tank."""
    b = Build(20, 9, 11, 200 + variant)
    x0, x1, z0, z1 = 1, 16, 1, 9
    b.fill(x0, 0, z0, x1, 0, z1, mc("coarse_dirt"))
    for x in range(x0, x1 + 1):
        b.set(x, 0, 5, mc("gravel"))  # central path
    b.walls(x0, z0, x1, z1, 0, 1, mc("stone_bricks"))
    b.air(x0 + 1, 1, z0 + 1, x1 - 1, 6, z1 - 1)
    for y in range(2, 5):
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                b.set(x, y, z, mc("cut_copper") if (x - x0) % 3 == 0 else mc("glass_pane"))
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                b.set(x, y, z, mc("cut_copper") if (z - z0) % 4 == 0 else mc("glass_pane"))
    b.air(x0, 1, 5, x0, 3, 5)  # door gap
    b.set(x0, 4, 5, mc("cut_copper"))
    # stepped glass roof on copper rafters every third block; glazed gable ends
    roof = {5: (z0, z0 + 1, z1 - 1, z1), 6: (z0 + 2, z1 - 2), 7: tuple(range(z0 + 3, z1 - 2))}
    hollow = {5: range(z0 + 2, z1 - 1), 6: range(z0 + 3, z1 - 2)}
    for y, zs in roof.items():
        for x in range(x0, x1 + 1):
            for z in zs:
                b.set(x, y, z, mc("cut_copper") if (x - x0) % 3 == 0 else mc("glass"))
            for z in hollow.get(y, ()):
                b.set(x, y, z, mc("glass_pane") if x in (x0, x1) else AIR)
    # beds of dead plants with heating pipes along the walls
    for x in range(x0 + 1, x1):
        for z in (z0 + 1, z1 - 1):
            b.set(x, 1, z, fe("pipe_debris"))
        for z in (z0 + 2, z0 + 3, z1 - 3, z1 - 2):
            if b.chance(0.5):
                b.set(x, 1, z, mc("dead_bush"))
    # potting bench and shelves
    for x in range(x0 + 3, x0 + 8):
        b.set(x, 1, 6, mc("spruce_fence") if x in (x0 + 3, x0 + 7) else mc("spruce_slab", type="top"))
        if x not in (x0 + 3, x0 + 7) and b.chance(0.6):
            b.set(x, 2, 6, mc("potted_dead_bush"))
    b.set(x0 + 2, 1, 4, mc("composter"))
    b.set(x0 + 9, 1, 4, mc("crafting_table"))
    special(b, x0 + 10, 1, 4, mc("chest", facing="south"), "greenhouse_t{tier}")
    for (x, z) in ((x0 + 12, 4), (x0 + 13, 4), (x0 + 12, 6), (x0 + 1, 6), (x0 + 14, 6)):
        crate(b, x, 1, z, b.pick("up", "north"))
    b.set(x0 + 6, 1, 4, fe("dead_machine", facing="south"))
    b.set(x0 + 7, 1, 4, fe("dead_machine", facing="south"))
    # frozen water tank outside the far end
    tx = 18 if variant == 0 else 17
    b.vcyl(tx, 5 if variant == 0 else 3, 1, 3, 1.4, mc("cut_copper"), mc("packed_ice"))
    b.set(tx, 4, 5 if variant == 0 else 3, mc("cut_copper_slab", type="bottom"))
    for y in (1, 2):
        b.set(x1 + 1, y, 5 if variant == 0 else 3, fe("pipe_debris"))
    if variant == 1:
        # a lean-to boiler for the heating
        b.fill(17, 0, 6, 19, 0, 9, mc("stone_bricks"))
        b.fill(17, 1, 6, 19, 2, 9, mc("bricks"))
        b.air(18, 1, 7, 18, 2, 8)
        b.set(18, 1, 7, fe("dead_machine", facing="north"))
        b.set(18, 1, 8, fe("pipe_debris"))
        b.fill(17, 3, 6, 19, 3, 9, mc("cut_copper_slab", type="bottom"))
    scatter(b, 8, 0, 0, 19, 10)
    autoconnect(b)
    return b


def tent(b, x0, z0, length, along_z=True):
    """A-frame canvas tent, 5 wide, open at the front (low end of the axis)."""
    for i in range(length):
        for (dx, y) in ((0, 1), (1, 2), (2, 3), (3, 2), (4, 1)):
            x, z = (x0 + dx, z0 + i) if along_z else (x0 + i, z0 + dx)
            b.set(x, y, z, mc("white_wool") if b.chance(0.85) else mc("light_gray_wool"))
        for (dx, y) in ((1, 1), (2, 1), (3, 1), (2, 2)):
            x, z = (x0 + dx, z0 + i) if along_z else (x0 + i, z0 + dx)
            b.set(x, y, z, AIR)
    # back wall
    for (dx, y) in ((1, 1), (2, 1), (3, 1), (2, 2)):
        x, z = (x0 + dx, z0 + length - 1) if along_z else (x0 + length - 1, z0 + dx)
        b.set(x, y, z, mc("white_wool"))
    for i in (0, length - 1):
        x, z = (x0 + 2, z0 + i) if along_z else (x0 + i, z0 + 2)
        b.set(x, 4, z, mc("spruce_fence"))


def camp(variant):
    """Geologists' camp: two canvas tents, a dead campfire, core samples, a cartography desk and a flag."""
    b = Build(14, 7, 12, 300 + variant)
    tent(b, 1, 1, 6, along_z=True)
    tent(b, 8, 6, 5, along_z=False) if variant == 0 else tent(b, 8, 6, 6, along_z=True)
    # inside tent 1: bedrolls and the geologist's chest
    b.set(2, 1, 3, mc("red_carpet"))
    b.set(2, 1, 4, mc("red_carpet"))
    b.set(4, 1, 3, mc("gray_carpet"))
    special(b, 3, 1, 5, mc("chest", facing="north"), "camp_t1")
    crate(b, 4, 1, 5)
    # campfire circle
    cx, cz = 7, 3
    b.set(cx, 1, cz, mc("campfire", lit="false", facing="north"))
    b.set(cx + 2, 1, cz, mc("stripped_spruce_log", axis="z"))
    b.set(cx - 2, 1, cz + 1, mc("stripped_spruce_log", axis="z"))
    b.set(cx, 1, cz + 2, mc("stripped_spruce_log", axis="x"))
    b.set(cx + 1, 1, cz - 2, mc("cauldron"))
    # cartography desk under an awning
    ax, az = 11, 1
    for (x, z) in ((ax, az), (ax + 2, az), (ax, az + 2), (ax + 2, az + 2)):
        b.set(x, 1, z, mc("spruce_fence"))
        b.set(x, 2, z, mc("spruce_fence"))
    b.fill(ax, 3, az, ax + 2, 3, az + 2, mc("spruce_slab", type="bottom"))
    b.set(ax + 1, 1, az + 1, mc("cartography_table"))
    b.set(ax + 1, 1, az, mc("spruce_stairs", facing="south"))
    # core samples laid out in a rack
    for i, s in enumerate(("stone", "granite", "diorite", "andesite", "tuff", "calcite")):
        b.set(1 + i, 1, 10, mc(s + "_wall") if s in ("granite", "diorite", "andesite") else mc(s))
    b.set(0, 1, 10, mc("spruce_trapdoor", facing="east", half="bottom", open="true"))
    # flag pole with a torn banner
    for y in range(1, 6):
        b.set(13, y, 5, mc("spruce_fence"))
    b.set(13, 6, 5, mc("red_banner", rotation="4"))
    # generator, fuel drums and scrap
    b.set(9, 1, 1, fe("dead_machine", facing="west"))
    b.set(9, 1, 2, fe("pipe_debris"))
    crate(b, 6, 1, 7, "east")
    crate(b, 6, 1, 8)
    crate(b, 1, 1, 8, "north")
    scatter(b, 13, 0, 0, 13, 11)
    autoconnect(b)
    return b


def pylon(variant):
    """A power-line pylon: the stump still standing, the rest of the lattice lying in the snow with its cross-arm."""
    b = Build(34, 9, 8, 400 + variant)
    # concrete footings and the standing stump
    for (x, z) in ((1, 1), (6, 1), (1, 6), (6, 6)):
        b.set(x, 0, z, mc("polished_andesite"))
        b.set(x, 1, z, mc("polished_andesite"))
    legs = [((1, 1), (2, 2)), ((6, 1), (5, 2)), ((1, 6), (2, 5)), ((6, 6), (5, 5))]
    stump = 6 if variant == 0 else 4
    for (a, c) in legs:
        for y in range(2, stump + 1):
            t = (y - 2) / 6
            x = round(a[0] + (c[0] - a[0]) * t)
            z = round(a[1] + (c[1] - a[1]) * t)
            b.set(x, y, z, fe("rusty_casing") if y % 3 else fe("broken_plating"))
    for y in (3, 5):
        for i in range(2, 6):
            for (x, z) in ((i, 1 + (y > 4)), (i, 6 - (y > 4)), (1 + (y > 4), i), (6 - (y > 4), i)):
                if b.get(x, y, z) is None and b.chance(0.7):
                    b.set(x, y, z, mc("iron_bars"))
    # the fallen top: four legs along x converging, bracing on the faces
    fx0, fx1 = 8, 29
    for x in range(fx0, fx1 + 1):
        t = (x - fx0) / (fx1 - fx0)
        lo = round(1 + 1.5 * t)
        hi_y = round(6 - 2.5 * t)
        hi_z = round(6 - 1.5 * t)
        for (y, z) in ((1, lo), (1, hi_z), (hi_y, lo), (hi_y, hi_z)):
            b.set(x, y, z, fe("broken_plating") if (x + y + z) % 3 == 0 else fe("rusty_casing"))
        if x % 4 == 0:
            for z in range(lo + 1, hi_z):
                b.set(x, hi_y, z, mc("iron_bars"))
            for y in range(2, hi_y):
                b.set(x, y, lo, mc("iron_bars"))
                b.set(x, y, hi_z, mc("iron_bars"))
    # cross-arm with insulators and wires running off into the snow
    for z in range(0, 8):
        b.set(30, 1, z, fe("rusty_casing"))
    for z in (0, 3, 7):
        b.set(31, 1, z, mc("lightning_rod", facing="east"))
        b.set(32, 1, z, mc("chain", axis="x"))
        if z != 3:
            b.set(33, 1, z, mc("chain", axis="x"))
    # transformer box by the stump
    b.set(3, 1, 3, fe("dead_machine", facing="north"))
    b.set(4, 1, 3, fe("dead_machine", facing="north"))
    b.set(3, 2, 3, fe("pipe_debris"))
    crate(b, 4, 1, 4)
    crate(b, 9, 1, 0 if variant == 0 else 7)
    scatter(b, 16, 0, 0, 33, 7)
    autoconnect(b)
    return b


def station(variant):
    """Weather station on a hill: log hut with a stove and radio desk, a tall mast, an instrument screen, a generator shed."""
    b = Build(16, 24, 14, 500 + variant)
    hx0, hx1, hz0, hz1 = 1, 8, 2, 8
    b.room(hx0, hz0, hx1, hz1, mc("spruce_planks"), mc("spruce_planks"), 3, corner=mc("stripped_spruce_log", axis="y"))
    b.fill(hx0, 0, hz0, hx1, 0, hz1, mc("cobblestone"))
    b.fill(hx0 + 1, 0, hz0 + 1, hx1 - 1, 0, hz1 - 1, mc("spruce_planks"))
    top = b.gable_x(hx0, hx1, hz0, hz1, 4, "spruce_stairs", mc("spruce_slab", type="bottom"), fill=mc("spruce_planks"))
    for x in (hx0 + 2, hx0 + 5):  # windows
        b.set(x, 2, hz0, mc("glass_pane"))
        b.set(x, 2, hz1, mc("glass_pane"))
    b.set(hx1, 2, hz0 + 3, mc("glass_pane"))
    b.set(hx0 + 3, 1, hz1, mc("spruce_door", facing="south", half="lower", hinge="left", open="false"))
    b.set(hx0 + 3, 2, hz1, mc("spruce_door", facing="south", half="upper", hinge="left", open="false"))
    # inside: stove with a brick flue, radio desk, bunk, the log chest
    b.set(hx0 + 1, 1, hz0 + 1, mc("blast_furnace", facing="south", lit="false"))
    for y in range(2, top + 2):
        b.set(hx0 + 1, y, hz0 + 1, mc("bricks"))
    for x in range(hx0 + 3, hx0 + 6):
        b.set(x, 1, hz0 + 1, mc("spruce_stairs", facing="north", half="top"))
    b.set(hx0 + 3, 2, hz0 + 1, fe("dead_machine", facing="south"))
    b.set(hx0 + 4, 2, hz0 + 1, fe("dead_machine", facing="south"))
    b.set(hx0 + 5, 2, hz0 + 1, mc("lectern", facing="south"))
    special(b, hx1 - 1, 1, hz0 + 1, mc("chest", facing="west"), "station_t2")
    b.set(hx1 - 1, 1, hz1 - 2, mc("red_bed", facing="north", part="foot"))
    b.set(hx1 - 1, 1, hz1 - 3, mc("red_bed", facing="north", part="head"))
    crate(b, hx0 + 1, 1, hz1 - 1)
    b.set(hx0 + 2, 3, hz0 + 1, mc("spruce_trapdoor", facing="south", half="top", open="false"))
    # radio mast with antenna arms
    mx, mz = 12, 6
    b.fill(mx - 1, 0, mz - 1, mx + 1, 1, mz + 1, mc("polished_andesite"))
    b.set(mx, 2, mz, fe("rusty_casing"))
    for y in range(3, 23):
        b.set(mx, y, mz, mc("iron_bars"))
    for y in (10, 16):
        for d in (-2, -1, 1, 2):
            b.set(mx + d, y, mz, mc("iron_bars"))
            b.set(mx, y, mz + d, mc("iron_bars"))
    b.set(mx, 23, mz, mc("lightning_rod"))
    b.fill(mx - 1, 20, mz - 1, mx + 1, 20, mz + 1, mc("iron_trapdoor", half="bottom", open="false"))
    b.set(mx, 20, mz, mc("iron_bars"))
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1)):
        b.set(mx + dx, 21, mz + dz, mc("copper_trapdoor", facing="north", half="bottom", open="true"))
    # instrument screen on legs
    sx, sz = 3, 11
    for (x, z) in ((sx - 1, sz - 1), (sx + 1, sz - 1), (sx - 1, sz + 1), (sx + 1, sz + 1)):
        b.set(x, 1, z, mc("birch_fence"))
        b.set(x, 2, z, mc("birch_fence"))
    for (x, z, f) in ((sx, sz - 1, "north"), (sx, sz + 1, "south"), (sx - 1, sz, "west"), (sx + 1, sz, "east")):
        b.set(x, 3, z, mc("birch_trapdoor", facing=f, half="bottom", open="true"))
    b.set(sx, 3, sz, AIR)
    b.fill(sx - 1, 4, sz - 1, sx + 1, 4, sz + 1, mc("birch_slab", type="bottom"))
    b.set(sx, 2, sz, fe("dead_machine", facing="north"))
    # generator shed with fuel drums
    gx0, gx1, gz0, gz1 = 9 if variant == 0 else 10, 14, 10, 13
    b.fill(gx0, 0, gz0, gx1, 0, gz1, mc("cobblestone"))
    for (x, z) in ((gx0, gz0), (gx1, gz0), (gx0, gz1), (gx1, gz1)):
        b.fill(x, 1, z, x, 2, z, mc("spruce_fence"))
    b.fill(gx0, 3, gz0, gx1, 3, gz1, mc("spruce_slab", type="bottom"))
    b.air(gx0 + 1, 1, gz0, gx1 - 1, 2, gz1)
    for x in range(gx0 + 1, gx1):
        salvage(b, x, 1, gz0 + 1, "south")
        b.set(x, 2, gz0 + 1, fe("pipe_debris"))
    for x in range(gx0 + 1, gx1):
        crate(b, x, 1, gz1, b.pick("up", "south"))
    # fallen antenna sections and scrap
    for x in range(1, 7):
        b.set(x, 1, 0, fe("broken_plating") if x % 2 else mc("iron_bars"))
    scatter(b, 14, 0, 0, 15, 13)
    autoconnect(b)
    return b


def boiler(variant):
    """Old boiler house: brick hall under a slate roof, a big riveted boiler, steam pipes, a coal heap, a tall chimney."""
    b = Build(18, 20, 13, 600 + variant)
    x0, x1, z0, z1 = 1, 13, 1, 11
    b.room(x0, z0, x1, z1, mc("stone_bricks"), mc("bricks"), 7)
    for x in range(x0, x1 + 1):
        for z in (z0, z1):
            b.set(x, 1, z, mc("stone_bricks"))
    for z in range(z0, z1 + 1):
        b.set(x0, 1, z, mc("stone_bricks"))
        b.set(x1, 1, z, mc("stone_bricks"))
    for x in range(x0 + 1, x1):  # floor: worn tiles
        for z in range(z0 + 1, z1):
            b.set(x, 0, z, mc("polished_andesite") if (x + z) % 3 else mc("stone_bricks"))
    for x in (x0 + 2, x0 + 3, x0 + 6, x0 + 7, x0 + 10, x0 + 11):  # tall windows
        for z in (z0, z1):
            for y in (3, 4, 5):
                b.set(x, y, z, mc("glass_pane") if y < 5 else mc("iron_bars"))
    gate_z = (5, 7)
    for z in range(gate_z[0], gate_z[1] + 1):  # gate in the west wall, one leaf fallen
        for y in range(1, 5):
            b.set(x0, y, z, AIR)
    b.set(x0 - 1, 1, gate_z[0], mc("spruce_trapdoor", facing="west", half="bottom", open="false"))
    b.fill(x0, 5, gate_z[0], x0, 5, gate_z[1], mc("stone_bricks"))
    top = b.gable_x(x0, x1, z0, z1, 8, "deepslate_tile_stairs", mc("deepslate_tile_slab", type="bottom"), fill=mc("bricks"))
    b.air(x0 + 1, 7, z0 + 1, x1 - 1, 7, z1 - 1)
    for x in range(x0 + 2, x1 - 1, 3):  # roof trusses
        for z in range(z0 + 1, z1):
            b.set(x, 7, z, mc("stripped_spruce_log", axis="z"))
    # the boiler: riveted drum on a brick bed, firebox doors facing the gate
    bx0, bx1, cy, cz = x0 + 3, x1 - 3, 3, 6
    b.fill(bx0, 1, cz - 2, bx1, 1, cz + 2, mc("bricks"))
    b.hcyl(bx0, bx1, cy, cz, 2.1,
           lambda a, dy, dz: fe("broken_plating") if (a * 3 + dy + dz) % 7 == 0 else fe("rusty_casing"), inside=fe("rusty_casing"))
    for z in (cz - 1, cz, cz + 1):
        b.set(bx0 - 1, 2, z, mc("bricks"))
    b.set(bx0 - 1, 3, cz, fe("dead_machine", facing="west"))
    b.set(bx0 - 1, 2, cz, mc("iron_trapdoor", facing="west", half="bottom", open="false"))
    # steam pipes up into the roof and along the north wall, valves
    for y in range(5, 7):
        b.set(bx0 + 1, y, cz, fe("pipe_debris"))
        b.set(bx1 - 1, y, cz, fe("pipe_debris"))
    for x in range(x0 + 1, x1):
        b.set(x, 6, z0 + 1, fe("pipe_debris"))
    for x in (x0 + 3, x0 + 8):
        b.set(x, 5, z0 + 1, mc("lever", face="wall", facing="south"))
    # coal heap and tools
    for (x, z, s) in ((x1 - 1, z1 - 1, "coal_block"), (x1 - 2, z1 - 1, "coal_block"), (x1 - 1, z1 - 2, "coal_block"),
                      (x1 - 3, z1 - 1, "black_concrete_powder"), (x1 - 1, z1 - 3, "black_concrete_powder")):
        b.set(x, 1, z, mc(s))
    b.set(x1 - 1, 2, z1 - 1, mc("coal_block"))
    b.set(x0 + 1, 1, z1 - 1, mc("damaged_anvil", facing="east"))
    b.set(x0 + 2, 1, z1 - 1, mc("grindstone", face="floor", facing="north"))
    special(b, x1 - 1, 1, z0 + 1, mc("chest", facing="west"), "boiler_locker_t{tier}")
    for (x, z) in ((x0 + 1, z0 + 1), (x0 + 2, z0 + 1), (x0 + 1, z0 + 2), (x1 - 4, z1 - 1), (x1 - 1, z0 + 3),
                   (x1 - 1, z0 + 4), (x0 + 1, z1 - 2), (x1 - 5, z1 - 1)):
        crate(b, x, 1, z, b.pick("up", "north", "east"))
    crate(b, x0 + 1, 2, z0 + 1)
    for x in range(bx0, bx1 + 1, 2):
        b.set(x, 1, z0 + 2, fe("dead_machine", facing="south"))
    # chimney with its flue
    cx0 = x1 + 2
    for y in range(0, 20):
        for dx in range(3):
            for dz in range(3):
                b.set(cx0 + dx, y, 5 + dz, AIR if (dx == 1 and dz == 1 and y > 0) else mc("bricks"))
    b.fill(x1 + 1, 2, 6, x1 + 1, 3, 6, mc("bricks"))
    for y in (6, 12, 18):
        for dx in range(3):
            b.set(cx0 + dx, y, 4, mc("iron_bars"))
            b.set(cx0 + dx, y, 8, mc("iron_bars"))
    if variant == 1:
        # pump room lean-to on the south side
        b.fill(x0 + 2, 0, z1 + 1, x0 + 7, 0, z1 + 1, mc("stone_bricks"))
        b.fill(x0 + 2, 1, z1 + 1, x0 + 7, 3, z1 + 1, mc("bricks"))
        for x in range(x0 + 3, x0 + 7):
            b.set(x, 1, z1, AIR)
            b.set(x, 2, z1, AIR)
    scatter(b, 10, 0, 0, 17, 12)
    autoconnect(b)
    return b


def warehouse(variant):
    """Rail-side warehouse: concrete panels, a copper roof, racks of crates, a wrecked forklift and a site office."""
    b = Build(22, 11, 15, 700 + variant)
    x0, x1, z0, z1 = 1, 20, 1, 13
    b.room(x0, z0, x1, z1, mc("polished_andesite"), mc("polished_andesite"), 6)
    for x in range(x0, x1 + 1):
        for z in (z0, z1):
            b.fill(x, 1, z, x, 2, z, mc("tuff_bricks"))
            if (x - x0) % 5 == 0:
                b.fill(x, 1, z, x, 6, z, mc("gray_concrete"))
    for z in range(z0, z1 + 1):
        for x in (x0, x1):
            b.fill(x, 1, z, x, 2, z, mc("tuff_bricks"))
            if (z - z0) % 4 == 0:
                b.fill(x, 1, z, x, 6, z, mc("gray_concrete"))
    for x in range(x0 + 1, x1):  # clerestory windows
        if (x - x0) % 5:
            b.set(x, 5, z0, mc("glass_pane"))
            b.set(x, 5, z1, mc("glass_pane"))
    door = (8, 12)
    for x in range(door[0], door[1] + 1):
        for y in range(1, 5):
            b.set(x, y, z1, AIR)
    b.fill(door[0] - 1, 5, z1, door[1] + 1, 5, z1, mc("gray_concrete"))
    b.set(door[1] + 1, 1, z1 + 1, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    top = b.gable_x(x0, x1, z0, z1, 7, "cut_copper_stairs", mc("cut_copper_slab", type="bottom"), fill=mc("polished_andesite"))
    b.air(x0 + 1, 7, z0 + 1, x1 - 1, 7, z1 - 1)
    # racks: fence posts and slab shelves loaded with crates
    for rz in (4, 8) if variant == 0 else (4, 7, 10):
        for x in range(x0 + 2, x1 - 6):
            post = (x - x0) % 4 == 2
            for y in (1, 3):
                b.set(x, y, rz, mc("spruce_fence") if post else AIR)
            b.set(x, 2, rz, mc("spruce_slab", type="top") if not post else mc("spruce_fence"))
            b.set(x, 4, rz, mc("spruce_slab", type="top") if not post else mc("spruce_fence"))
            if not post:
                if b.chance(0.55):
                    crate(b, x, 3, rz, b.pick("up", "north", "south"))
                if b.chance(0.45):
                    crate(b, x, 5, rz, "up")
                if b.chance(0.25):
                    b.set(x, 1, rz, fe("broken_plating"))
    # pallets with stacks by the door
    for (x, z) in ((x0 + 2, z1 - 2), (x0 + 3, z1 - 2), (x0 + 2, z1 - 3), (x1 - 7, z1 - 2)):
        b.set(x, 1, z, mc("spruce_trapdoor", facing="north", half="bottom", open="false"))
    crate(b, x0 + 3, 2, z1 - 3)
    # wrecked forklift
    fx, fz = x1 - 9, z1 - 3
    b.set(fx, 1, fz, fe("dead_machine", facing="south"))
    b.set(fx + 1, 1, fz, fe("dead_machine", facing="south"))
    b.set(fx, 2, fz, fe("broken_plating"))
    b.set(fx, 1, fz + 1, mc("iron_bars"))
    b.set(fx + 1, 1, fz + 1, mc("iron_bars"))
    b.set(fx, 3, fz, mc("chain", axis="y"))
    # site office in the corner
    ox0, oz0 = x1 - 5, z0
    b.fill(ox0, 1, oz0 + 1, ox0, 3, oz0 + 5, mc("spruce_planks"))
    b.fill(ox0, 1, oz0 + 5, x1 - 1, 3, oz0 + 5, mc("spruce_planks"))
    b.air(ox0 + 1, 1, oz0 + 1, x1 - 1, 3, oz0 + 4)
    b.fill(ox0, 4, oz0 + 1, x1 - 1, 4, oz0 + 5, mc("spruce_slab", type="bottom"))
    b.set(ox0, 1, oz0 + 3, AIR)
    b.set(ox0, 2, oz0 + 3, AIR)
    b.set(ox0, 2, oz0 + 1, mc("glass_pane"))
    b.set(x1 - 2, 1, oz0 + 1, mc("spruce_stairs", facing="south", half="top"))
    b.set(x1 - 1, 1, oz0 + 1, fe("dead_machine", facing="south"))
    crate(b, x1 - 1, 1, oz0 + 4)
    crate(b, ox0 + 1, 1, oz0 + 4)
    # loading dock outside the door
    b.fill(door[0] - 1, 0, z1 + 1, door[1] + 1, 0, z1 + 1, mc("smooth_stone"))
    # overhead hoist rail
    for x in range(x0 + 1, x1):
        b.set(x, 6, 6, fe("rusty_casing") if x % 3 else fe("broken_plating"))
    for y in (4, 5):
        b.set(x0 + 6, y, 6, mc("chain", axis="y"))
    for x in range(x0 + 1, x1 - 6, 2):
        b.set(x, 1, 11, fe("pipe_debris"))
        b.set(x + 1, 1, 2, fe("broken_plating"))
    scatter(b, 12, 0, 0, 21, 14)
    autoconnect(b)
    return b


def derrick(variant):
    """Drilling rig: a lattice derrick on a raised drill floor, the driller's doghouse with a safe, pipe racks, mud tanks."""
    b = Build(16, 28, 16, 800 + variant)
    p0, p1 = 4, 11
    # substructure and drill floor
    for (x, z) in ((p0, p0), (p1, p0), (p0, p1), (p1, p1), (p0, 7), (p1, 8)):
        b.set(x, 0, z, mc("polished_andesite"))
        b.fill(x, 1, z, x, 2, z, fe("rusty_casing"))
    for x in range(p0 + 1, p1):
        b.set(x, 2, p0, mc("iron_bars"))
        b.set(x, 2, p1, mc("iron_bars"))
    b.fill(p0, 3, p0, p1, 3, p1, mc("spruce_planks"))
    for x in range(p0, p1 + 1):
        for z in (p0, p1):
            b.set(x, 3, z, mc("iron_trapdoor", facing="north", half="top", open="false") if (x + z) % 2 else mc("spruce_planks"))
    b.set(7, 3, 7, fe("dead_machine", facing="south"))  # rotary table
    b.set(8, 3, 7, fe("dead_machine", facing="south"))
    # the derrick: four legs leaning in, girts every five blocks, crown block on top
    for y in range(4, 27):
        t = (y - 4) / 22
        lo = round(p0 + 2.5 * t)
        hi = round(p1 - 2.5 * t)
        for (x, z) in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)):
            b.set(x, y, z, fe("rusty_casing"))
        if (y - 4) % 5 == 4:
            for i in range(lo + 1, hi):
                for (x, z) in ((i, lo), (i, hi), (lo, i), (hi, i)):
                    b.set(x, y, z, mc("iron_bars"))
    b.fill(6, 27, 6, 9, 27, 9, fe("rusty_casing"))
    for y in range(15, 27):
        b.set(7, y, 7, mc("chain", axis="y"))
    b.set(7, 14, 7, fe("dead_machine", facing="south"))  # travelling block
    for y in range(4, 9):
        b.set(8, y, 8, mc("lightning_rod") if y == 8 else mc("chain", axis="y"))
    # diagonal braces on every face between the girts, the lattice look
    for y0 in range(4, 24, 5):
        for i in range(5):
            y = y0 + i
            t = (y - 4) / 22
            lo = round(p0 + 2.5 * t)
            hi = round(p1 - 2.5 * t)
            span = hi - lo
            if span < 2:
                continue
            k = lo + 1 + round((span - 2) * i / 4)
            for (x, z) in ((k, lo), (hi + lo - k, hi), (lo, hi + lo - k), (hi, k)):
                if b.get(x, y, z) is None:
                    b.set(x, y, z, mc("iron_bars"))
    # doghouse with the safe
    dx0, dx1, dz0, dz1 = 12, 15, 0, 3 if variant == 0 else 2
    b.room(dx0, dz0, dx1, dz1, fe("rusty_casing"), fe("rusty_casing"), 3)
    b.fill(dx0, 4, dz0, dx1, 4, dz1, fe("rusty_casing"))
    b.set(dx0, 1, dz0 + 2, AIR)
    b.set(dx0, 2, dz0 + 2, AIR)
    b.set(dx1, 2, dz0 + 2, mc("glass_pane"))
    b.set(dx0 + 2, 2, dz0, mc("glass_pane"))
    b.set(dx1 - 1, 1, dz0 + 1, fe("ruin_safe", facing="west"))
    b.set(dx0 + 1, 1, dz0 + 1, fe("dead_machine", facing="south"))
    b.set(dx0 + 2, 1, dz0 + 1, mc("spruce_stairs", facing="north", half="top"))
    crate(b, dx1 - 1, 1, dz1 - 1)
    # pipe rack: horizontal pipes stacked on timber supports
    for z in (1, 4):
        b.fill(0, 1, z, 0, 3, z, mc("spruce_log", axis="y"))
        b.fill(3, 1, z, 3, 3, z, mc("spruce_log", axis="y"))
    for y in (1, 2, 3):
        for x in (1, 2):
            for z in range(0, 7):
                if z not in (1, 4) or y == 3:
                    b.set(x, y, z, fe("pipe_debris"))
    # mud tanks with frozen mud, pump between them and the floor
    for (tx0, tz0) in ((0, 10), (0, 13)):
        b.fill(tx0, 0, tz0, tx0 + 3, 0, tz0 + 2, mc("cut_copper"))
        b.walls(tx0, tz0, tx0 + 3, tz0 + 2, 1, 2, mc("cut_copper"))
        b.fill(tx0 + 1, 1, tz0 + 1, tx0 + 2, 1, tz0 + 1, mc("packed_ice"))
        b.set(tx0 + 1, 2, tz0 + 1, AIR)
        b.set(tx0 + 2, 2, tz0 + 1, AIR)
    for x in range(4, 8):
        b.set(x, 1, 13, fe("pipe_debris"))
    b.set(5, 1, 12, fe("dead_machine", facing="north"))
    b.set(6, 1, 12, fe("dead_machine", facing="north"))
    for (x, z) in ((13, 7), (14, 8), (13, 10), (10, 14), (12, 13), (14, 14), (15, 11), (9, 1), (10, 1)):
        crate(b, x, 1, z, b.pick("up", "east", "north"))
    for x in range(8, 15):
        b.set(x, 1, 15, fe("broken_plating") if x % 2 else fe("pipe_debris"))
    scatter(b, 12, 0, 0, 15, 15)
    autoconnect(b)
    return b


def factory(variant):
    """Factory hall: brick and concrete shed with a saw-tooth roof, machine rows, an overhead crane, an office block
    with a safe, a chimney and a water tower."""
    b = Build(44, 26, 32, 900 + variant)
    x0, x1, z0, z1 = 1, 32, 1, 22
    H = 9
    b.room(x0, z0, x1, z1, mc("polished_andesite"), mc("bricks"), H)
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            if (x // 3 + z // 3) % 4 == 0:
                b.set(x, 0, z, mc("stone_bricks"))
    # walls: brick plinth, concrete piers every six, big gridded windows between them
    for x in range(x0, x1 + 1):
        pier = (x - x0) % 6 == 0
        for z in (z0, z1):
            for y in range(1, H + 1):
                if pier:
                    b.set(x, y, z, mc("gray_concrete"))
                elif 4 <= y <= 7:
                    b.set(x, y, z, mc("iron_bars") if y == 6 or (x - x0) % 3 == 0 else mc("glass_pane"))
                elif y > 7:
                    b.set(x, y, z, mc("light_gray_concrete"))
    for z in range(z0, z1 + 1):
        pier = (z - z0) % 6 == 0
        for x in (x0, x1):
            for y in range(1, H + 1):
                if pier:
                    b.set(x, y, z, mc("gray_concrete"))
                elif 4 <= y <= 7 and x == x1:
                    b.set(x, y, z, mc("glass_pane"))
                elif y > 7:
                    b.set(x, y, z, mc("light_gray_concrete"))
    # rail gate in the west wall
    for z in range(10, 14):
        for y in range(1, 6):
            b.set(x0, y, z, AIR)
    for x in range(0, 20):
        b.set(x, 1, 12, mc("rail", shape="east_west")) if x % 5 else None
    # saw-tooth roof: teeth along z, glazing facing north
    for tz in range(z0, z1, 6):
        for i in range(6):
            z = tz + i
            if z > z1:
                break
            y = H + 1 + min(i, 4)
            for x in range(x0, x1 + 1):
                if i == 5:
                    b.set(x, y - 1, z, mc("smooth_stone_slab", type="bottom"))
                    continue
                b.set(x, y, z, mc("smooth_stone_slab", type="bottom") if i < 4 else mc("smooth_stone"))
                for yy in range(H + 1, y):
                    b.set(x, yy, z, AIR if x0 < x < x1 else mc("light_gray_concrete"))
            for y2 in range(H + 1, H + 5):
                for x in range(x0 + 1, x1):
                    if b.get(x, y2, tz) in (None, AIR) and y2 <= H + 4:
                        b.set(x, y2, tz, mc("glass_pane") if (x - x0) % 3 else mc("iron_bars"))
    # machine rows
    for mz in (5, 9, 15, 19):
        for x in range(x0 + 3, x1 - 2, 3):
            if b.chance(0.85):
                b.set(x, 1, mz, fe("dead_machine", facing="south" if mz in (5, 15) else "north"))
                b.set(x + 1, 1, mz, fe("rusty_casing") if b.chance(0.5) else fe("broken_plating"))
                if b.chance(0.4):
                    b.set(x, 2, mz, mc("damaged_anvil", facing="east"))
    # overhead crane gantry across the hall
    cx = 14 if variant == 0 else 20
    for z in range(z0 + 1, z1):
        b.set(cx, 8, z, fe("rusty_casing"))
        b.set(cx + 1, 8, z, fe("broken_plating") if z % 4 == 0 else fe("rusty_casing"))
    for y in range(4, 8):
        b.set(cx, y, 12, mc("chain", axis="y"))
    b.set(cx, 3, 12, fe("dead_machine", facing="north"))
    # crates and scrap around the floor
    for (x, z) in ((3, 3), (4, 3), (3, 4), (29, 20), (30, 20), (30, 19), (12, 21), (22, 2), (23, 2), (17, 12), (25, 12), (8, 20)):
        crate(b, x, 1, z, b.pick("up", "north", "east"))
    crate(b, 3, 2, 3)
    crate(b, 30, 2, 20)
    for x in range(x0 + 1, x1, 2):
        b.set(x, 1, z0 + 1, fe("pipe_debris"))
        b.set(x, 7, z0 + 1, fe("pipe_debris"))
    # office block, two floors, safe upstairs
    ox0, ox1, oz0, oz1 = 33, 42, 1, 12
    b.room(ox0, oz0, ox1, oz1, mc("polished_andesite"), mc("polished_tuff"), 9)
    b.fill(ox0 + 1, 5, oz0 + 1, ox1 - 1, 5, oz1 - 1, mc("spruce_planks"))
    b.fill(ox0, 10, oz0, ox1, 10, oz1, mc("smooth_stone_slab", type="bottom"))
    for x in range(ox0 + 1, ox1, 2):
        for y in (2, 3, 7, 8):
            b.set(x, y, oz0, mc("glass_pane"))
            b.set(x, y, oz1, mc("glass_pane"))
    for z in range(oz0 + 1, oz1, 3):
        for y in (2, 3, 7, 8):
            b.set(ox1, y, z, mc("glass_pane"))
    for y in range(1, 5):  # stairs up
        b.set(ox0 + 1 + y, y, oz1 - 1, mc("spruce_stairs", facing="east"))
        b.set(ox0 + 1 + y, 5, oz1 - 1, AIR)
    for x in (x1, ox0):
        b.set(x, 1, 6, AIR)
        b.set(x, 2, 6, AIR)
    b.set(ox1 - 1, 6, oz0 + 1, fe("ruin_safe", facing="south"))
    b.set(ox1 - 3, 6, oz0 + 1, fe("dead_machine", facing="south"))
    for x in range(ox0 + 2, ox0 + 6):
        b.set(x, 6, oz0 + 3, mc("spruce_stairs", facing="north", half="top"))
    crate(b, ox0 + 1, 6, oz0 + 1)
    crate(b, ox1 - 1, 1, oz0 + 1)
    crate(b, ox1 - 1, 1, oz0 + 2)
    b.set(ox0 + 2, 1, oz0 + 1, fe("dead_machine", facing="south"))
    # chimney
    for y in range(0, 26):
        for dx in range(3):
            for dz in range(3):
                b.set(37 + dx, y, 24 + dz, AIR if (dx == 1 and dz == 1 and y > 0) else mc("bricks"))
    for y in (8, 16, 24):
        for dx in range(-1, 4):
            b.set(37 + dx, y, 23, mc("iron_bars"))
    # water tower on legs
    for (x, z) in ((34, 16), (38, 16), (34, 20), (38, 20)):
        b.set(x, 0, z, mc("polished_andesite"))
        b.fill(x, 1, z, x, 7, z, fe("rusty_casing"))
    b.vcyl(36, 18, 8, 12, 2.6, mc("cut_copper"), mc("packed_ice"))
    b.fill(35, 13, 17, 37, 13, 19, mc("cut_copper_slab", type="bottom"))
    for x in range(34, 39):
        b.set(x, 4, 16, mc("iron_bars"))
        b.set(x, 4, 20, mc("iron_bars"))
    for y in range(1, 8):
        b.set(36, y, 18, fe("pipe_debris"))
    scatter(b, 14, 0, 23, 33, 31)
    scatter(b, 8, 33, 13, 43, 31)
    autoconnect(b)
    return b


def icebreaker(variant):
    """An icebreaker frozen into the sea: red hull below the waterline, black above, white superstructure with the
    bridge, a funnel, a forecastle mast and a crane. Placed 4 blocks down so layers 0-3 sit in the water."""
    b = Build(30, 19, 10, 1000 + variant)
    WL = 4  # waterline layer

    def half_width(x):
        if x >= 23:  # bow narrows
            return max(0.6, 4.5 - (x - 22) * 0.62)
        if x <= 2:  # rounded stern
            return 3.6 + x * 0.3
        return 4.5

    for x in range(30):
        hw = half_width(x)
        for y in range(0, 8):
            w = hw - (0.9 if y == 0 else 0.4 if y == 1 else 0)
            for z in range(10):
                d = abs(z - 4.5)
                if d > w:
                    continue
                edge = d > w - 1 or y == 0
                if edge:
                    color = mc("red_terracotta") if y < WL else mc("white_concrete") if y == WL else mc("black_concrete")
                    if y >= WL and (x * 7 + y * 3 + z) % 11 == 0:
                        color = fe("rusty_casing")
                    if y < WL and (x + y + z) % 9 == 0:
                        color = fe("broken_plating")
                    b.set(x, y, z, color)
                elif y < WL:
                    b.set(x, y, z, mc("packed_ice"))  # frozen below the waterline
                elif y == WL:
                    b.set(x, y, z, mc("spruce_planks"))  # hold floor
                elif y == 7:
                    b.set(x, y, z, mc("spruce_planks") if 8 <= x <= 18 else mc("polished_andesite"))
                else:
                    b.set(x, y, z, AIR)
        # deck railing
        for z in range(10):
            d = abs(z - 4.5)
            if hw - 1 < d <= hw:
                b.set(x, 8, z, mc("iron_bars"))
    # cargo in the hold
    for (x, z) in ((19, 3), (20, 3), (19, 6), (21, 5), (5, 3), (5, 6), (6, 4)):
        crate(b, x, WL + 1, z, b.pick("up", "north", "east"))
    for x in range(9, 18):
        b.set(x, WL, 2, fe("pipe_debris"))
        b.set(x, WL, 7, fe("pipe_debris"))
    for x in range(10, 17, 2):
        b.set(x, WL + 1, 4, fe("dead_machine", facing="north"))  # engines
        b.set(x, WL + 1, 5, fe("dead_machine", facing="south"))
    # hatch over the hold
    b.fill(19, 7, 3, 21, 7, 6, mc("iron_trapdoor", facing="north", half="top", open="false"))
    b.set(20, 7, 4, AIR)
    # superstructure: two decks of cabins (floors at 7 and 10, roof at 13), the bridge on top (14-15, roof 16)
    sx0, sx1, sz0, sz1 = 8, 17, 2, 7
    for y in range(8, 14):
        for x in range(sx0, sx1 + 1):
            for z in range(sz0, sz1 + 1):
                wall = x in (sx0, sx1) or z in (sz0, sz1)
                if y in (10, 13):
                    b.set(x, y, z, mc("white_concrete") if wall else mc("smooth_stone_slab", type="top"))
                elif wall:
                    window = y in (9, 12) and ((x - sx0) % 2 == 1 or z in (sz0 + 2, sz0 + 3))
                    b.set(x, y, z, mc("glass_pane") if window else mc("white_concrete"))
                else:
                    b.set(x, y, z, AIR)
    bx0, bx1 = 11, 17
    for x in range(bx0, bx1 + 1):
        for z in range(sz0, sz1 + 1):
            wall = x in (bx0, bx1) or z in (sz0, sz1)
            for y in (14, 15):
                b.set(x, y, z, (mc("glass_pane") if y == 15 else mc("white_concrete")) if wall else AIR)
            b.set(x, 16, z, mc("smooth_stone_slab", type="bottom"))
    for x in range(sx0, bx0):
        for z in (sz0, sz1):
            b.set(x, 14, z, mc("iron_bars"))
    b.set(bx1 - 1, 14, 4, fe("dead_machine", facing="east"))  # helm console
    b.set(bx1 - 1, 14, 5, fe("dead_machine", facing="east"))
    b.set(bx0 + 1, 14, 3, mc("cartography_table"))
    b.set(bx0 + 1, 14, 6, fe("ruin_safe", facing="north"))
    b.set(sx0 + 1, 8, 3, mc("red_bed", facing="east", part="foot"))
    b.set(sx0 + 2, 8, 3, mc("red_bed", facing="east", part="head"))
    crate(b, sx0 + 1, 8, 6)
    crate(b, sx1 - 1, 11, 6)
    b.set(sx1 - 1, 8, 3, mc("blast_furnace", facing="west", lit="false"))
    b.set(sx0 + 4, 10, 4, AIR)  # companionway between the decks
    b.set(bx0 + 3, 13, 4, AIR)
    # doors onto the deck
    b.set(sx1, 8, 4, AIR)
    b.set(sx1, 9, 4, AIR)
    b.set(sx0, 8, 5, AIR)
    b.set(sx0, 9, 5, AIR)
    # funnel aft of the bridge
    for y in range(8, 18):
        for (x, z) in ((5, 4), (6, 4), (5, 5), (6, 5)):
            b.set(x, y, z, mc("black_concrete") if y >= 16 else mc("red_concrete") if y >= 13 else mc("white_concrete"))
    # forecastle mast and crane
    for y in range(8, 19):
        b.set(24, y, 4, mc("iron_bars"))
    for d in (-2, -1, 1, 2):
        b.set(24, 15, 4 + d, mc("iron_bars"))
    b.set(24, 18, 4, mc("lightning_rod"))
    b.set(21, 8, 6, fe("dead_machine", facing="north"))  # winch
    for i, x in enumerate(range(21, 27)):
        b.set(x, 9 + i // 2, 6, fe("rusty_casing"))
    for y in range(8, 11):
        b.set(26, y, 6, mc("chain", axis="y"))
    # anchor chain down the bow
    for y in range(3, 8):
        b.set(28, y, 4, mc("chain", axis="y"))
    for x in range(1, 7):
        b.set(x, 8, 2, fe("pipe_debris") if x % 2 else fe("broken_plating"))
    autoconnect(b)
    return b


# kind: builder, variants, tiers {tier: weight}, footprint (half size for the slope check), max slope, extra keys
KINDS = {
    "wagons": dict(build=wagons, variants=2, tiers={1: 5, 2: 3}, footprint=12, slope=4, biomes="lowland"),
    "greenhouse": dict(build=greenhouse, variants=2, tiers={1: 4, 2: 2}, footprint=10, slope=4, biomes="lowland"),
    "camp": dict(build=camp, variants=2, tiers={1: 4}, footprint=7, slope=6, biomes="land"),
    "pylon": dict(build=pylon, variants=2, tiers={1: 1, 2: 1, 3: 1}, footprint=17, slope=7, biomes="land", chance=0.4),
    "station": dict(build=station, variants=2, tiers={2: 4}, footprint=8, slope=8, biomes="land", min_y=90, max_y=220),
    "boiler": dict(build=boiler, variants=2, tiers={2: 4, 3: 1}, footprint=9, slope=4, biomes="lowland"),
    "warehouse": dict(build=warehouse, variants=2, tiers={2: 3, 3: 2}, footprint=11, slope=3, biomes="lowland"),
    "derrick": dict(build=derrick, variants=2, tiers={3: 4}, footprint=8, slope=4, biomes="lowland"),
    "factory": dict(build=factory, variants=1, tiers={3: 2}, footprint=22, slope=4, biomes="lowland"),
    "icebreaker": dict(build=icebreaker, variants=1, tiers={3: 3}, footprint=13, slope=0, biomes="frozen_ocean",
                       surface="sea", start_offset=-4, adaptation="none"),
}

PLAINS = ["minecraft:plains", "minecraft:sunflower_plains", "minecraft:snowy_plains"]
TAIGA = ["minecraft:taiga", "minecraft:snowy_taiga", "minecraft:old_growth_pine_taiga", "minecraft:old_growth_spruce_taiga"]
FOREST = ["minecraft:forest", "minecraft:birch_forest", "minecraft:old_growth_birch_forest", "minecraft:flower_forest",
          "minecraft:dark_forest"]
HILLS = ["minecraft:windswept_hills", "minecraft:windswept_forest", "minecraft:windswept_gravelly_hills",
         "minecraft:grove", "minecraft:snowy_slopes", "minecraft:meadow", "minecraft:cherry_grove"]
# Frostbound has no warm biomes: Biome Replacer turns them into Frost Escalation's winter biomes
# (tools/biomes_datagen.py), so the ruins use those instead.
WINTER = ["frostescalation:tundra", "frostescalation:frozen_wastes", "frostescalation:siberian_taiga",
          "frostescalation:frozen_marsh"]


def ru(*names):
    """Regions Unexplored biomes (they take parts of the vanilla ones above); optional, so the tags load without it."""
    return [{"id": "regions_unexplored:" + n, "required": False} for n in names]


RU_LOWLAND = ru("tundra", "frozen_pine_taiga", "cold_boreal_taiga", "pine_taiga", "boreal_taiga", "old_growth_boreal_taiga",
                "old_growth_golden_boreal_taiga", "redwoods", "sparse_redwoods", "maple_forest", "autumnal_maple_forest",
                "silver_birch_forest", "willow_forest", "old_growth_forest", "blackwood_taiga", "shrubland", "highland_fields")
RU_HILLS = ru("spires", "icy_heights", "pine_slopes", "windswept_maple_forest")
# Land kinds take any dry biome; the slope, water and altitude checks decide where they actually fit.
LOWLAND = PLAINS + TAIGA + FOREST + WINTER + ["minecraft:ice_spikes", "minecraft:meadow"] + RU_LOWLAND
BIOMES = {
    "lowland": LOWLAND,
    "land": LOWLAND + [b for b in HILLS if b not in LOWLAND] + ["frostescalation:frozen_mesa", "minecraft:snowy_beach",
                                                                "minecraft:stony_shore"] + RU_HILLS,
    "frozen_ocean": ["minecraft:frozen_ocean", "minecraft:deep_frozen_ocean"] + ru("hyacinth_deeps"),
}

# Share of grid cells in each band that may hold a ruin: dense near spawn, sparse far out.
DENSITY = {1: 0.75, 2: 0.27, 3: 0.2}

# Monsters that spawn inside ruin bounding boxes instead of the biome's own list (they still need darkness).
SPAWNS = {
    1: [("minecraft:stray", 40, 1, 2), ("minecraft:zombie", 30, 1, 2), ("minecraft:skeleton", 20, 1, 2), ("minecraft:spider", 10, 1, 1)],
}
SPAWNS[2] = SPAWNS[1] + [("minecraft:witch", 5, 1, 1)]
SPAWNS[3] = SPAWNS[2] + [("minecraft:vindicator", 8, 1, 1)]


# ------------------------------------------------------------------ writers
def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_template(path, b, entities=()):
    palette, index, blocks = [], {}, []
    for (x, y, z), (state, nbt) in sorted(b.cells.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        if state not in index:
            index[state] = len(palette)
            palette.append(parse_state(state))
        entry = {"pos": [x, y, z], "state": index[state]}
        if nbt is not None:
            entry["nbt"] = nbt
        blocks.append(entry)
    write_nbt(path, {"DataVersion": DATA_VERSION, "size": [b.sx, b.sy, b.sz], "palette": palette, "blocks": blocks, "entities": list(entities)})
    return len(blocks)


def worldgen(data):
    entries = []
    for kind, k in KINDS.items():
        dump(f"{data}/tags/worldgen/biome/has_structure/ruin_{kind}.json", {"values": BIOMES[k["biomes"]]})
        for tier, weight in k["tiers"].items():
            name = f"{kind}_t{tier}"
            dump(f"{data}/worldgen/processor_list/ruins/{name}.json",
                 {"processors": [{"processor_type": f"{NS}:ruin_decay", "kind": kind, "tier": tier}]})
            dump(f"{data}/worldgen/template_pool/ruins/{name}.json", {
                "fallback": "minecraft:empty",
                "elements": [{"weight": 1, "element": {
                    "element_type": "minecraft:single_pool_element",
                    "location": f"{NS}:ruins/{kind}/{'ab'[v]}",
                    "processors": f"{NS}:ruins/{name}",
                    "projection": "rigid"}} for v in range(k["variants"])],
            })
            structure = {
                "type": f"{NS}:ruin",
                "biomes": f"#{NS}:has_structure/ruin_{kind}",
                "step": "surface_structures",
                "terrain_adaptation": k.get("adaptation", "beard_thin"),
                "spawn_overrides": {"monster": {"bounding_box": "piece", "spawns": [
                    {"type": t, "weight": w, "minCount": lo, "maxCount": hi} for (t, w, lo, hi) in SPAWNS[tier]]}},
                "start_pool": f"{NS}:ruins/{name}",
                "size": 1,
                "kind": kind,
                "tier": tier,
                "footprint": k["footprint"],
                "max_slope": k["slope"],
            }
            if DENSITY[tier] < 1:
                structure["density"] = DENSITY[tier]
            for key, field in (("min_y", "min_y"), ("max_y", "max_y"), ("surface", "surface"), ("chance", "chance"),
                               ("start_offset", "start_offset")):
                if key in k:
                    structure[field] = k[key]
            dump(f"{data}/worldgen/structure/ruin_{name}.json", structure)
            entries.append({"structure": f"{NS}:ruin_{name}", "weight": weight})
    dump(f"{data}/worldgen/structure_set/ruins.json", {
        "structures": entries,
        "placement": {"type": "minecraft:random_spread", "spacing": 8, "separation": 3, "spread_type": "triangular",
                      "frequency": 0.75, "exclusion_zone": {"other_set": "minecraft:villages", "chunk_count": 5},
                      "salt": 1987650431},
    })
    all_ruins = [e["structure"] for e in entries]
    dump(f"{data}/tags/worldgen/structure/ruins.json", {"values": all_ruins})
    dump(f"{data}/tags/worldgen/structure/on_old_maps.json", {"values": all_ruins})
    dump(f"{data}/tags/worldgen/structure/boiler_houses.json", {"values": [f"{NS}:ruin_boiler_t2", f"{NS}:ruin_boiler_t3"]})


# ------------------------------------------------------------------ loot
def item(name, weight=1, count=None, functions=None, conditions=None):
    e = {"type": "minecraft:item", "name": name if ":" in name else "minecraft:" + name}
    if weight != 1:
        e["weight"] = weight
    fns = []
    if count:
        lo, hi = count
        fns.append({"function": "minecraft:set_count", "count": lo if lo == hi else {"type": "minecraft:uniform", "min": lo, "max": hi}})
    fns += functions or []
    if fns:
        e["functions"] = fns
    if conditions:
        e["conditions"] = conditions
    return e


def chance_pool(p, *entries):
    pool = {"rolls": 1, "entries": list(entries)}
    if p < 1:
        pool["conditions"] = [{"condition": "minecraft:random_chance", "chance": p}]
    return pool


def map_item(dest, key, rings=8):
    """A map to the nearest ruin nobody has found yet (frostescalation:ruin_map searches `rings` grid cells out)."""
    return item("map", functions=[
        {"function": f"{NS}:ruin_map", "destination": f"{NS}:{dest}", "decoration": "minecraft:red_x",
         "zoom": 2, "search_radius": rings},
        {"function": "minecraft:set_name", "target": "item_name", "name": {"translate": f"item.{NS}.{key}"}},
    ])


DAMAGED = [{"function": "minecraft:set_damage", "damage": {"type": "minecraft:uniform", "min": 0.15, "max": 0.6}}]
ENCHANT_BOOK = [{"function": "minecraft:enchant_with_levels", "levels": {"type": "minecraft:uniform", "min": 15, "max": 30}}]
FOOD = [item("bread", 3, (2, 4)), item("sweet_berries", 2, (3, 6)), item("baked_potato", 2, (2, 4)), item("dried_kelp", 1, (4, 8))]
FILLER = [item("torch", 2, (2, 5)), item("string", 2, (1, 3)), item("stick", 2, (2, 5)), item("paper", 2, (1, 3)),
          item("leather", 1, (1, 2)), item("iron_nugget", 2, (2, 5)), item("bone", 1, (1, 3)), item("flint", 1, (1, 3))]


def F(n):
    return f"{NS}:{n}"


def loot(data):
    L = f"{data}/loot_table/ruins"
    filler = lambda lo, hi, extra=(): {"rolls": {"type": "minecraft:uniform", "min": lo, "max": hi}, "entries": FILLER + list(extra)}
    dump(f"{L}/crate_t1.json", {"type": "minecraft:chest", "pools": [
        chance_pool(0.9, item(F("scrap_metal"), count=(2, 6))),
        chance_pool(0.5, item("coal", count=(4, 10)), item("charcoal", count=(4, 10))),
        chance_pool(0.45, *FOOD),
        chance_pool(0.35, item(F("rusty_gear"), count=(1, 2))),
        chance_pool(0.3, item(F("copper_wire"), count=(1, 2))),
        chance_pool(0.08, map_item("on_old_maps", "old_map")),
        chance_pool(0.05, item(F("crowbar"), functions=DAMAGED)),
        filler(1, 2),
    ]})
    dump(f"{L}/crate_t2.json", {"type": "minecraft:chest", "pools": [
        chance_pool(0.9, item(F("scrap_metal"), count=(4, 10))),
        chance_pool(0.5, item(F("rusty_gear"), count=(1, 3))),
        chance_pool(0.45, item(F("copper_wire"), count=(1, 3))),
        chance_pool(0.3, item(F("old_circuit"), count=(1, 2))),
        chance_pool(0.35, item(F("firebrick"), count=(2, 6))),
        chance_pool(0.12, map_item("on_old_maps", "old_map")),
        chance_pool(0.06, item(F("thermal_element"))),
        filler(1, 3, [item("iron_ingot", 2, (1, 2)), item("gold_nugget", 1, (2, 5)), item("coal", 2, (4, 8))]),
    ]})
    dump(f"{L}/crate_t3.json", {"type": "minecraft:chest", "pools": [
        chance_pool(0.95, item(F("scrap_metal"), count=(8, 16))),
        chance_pool(0.6, item(F("rusty_gear"), count=(2, 5))),
        chance_pool(0.45, item(F("old_circuit"), count=(1, 3))),
        chance_pool(0.45, item(F("copper_wire"), count=(2, 4))),
        chance_pool(0.2, item(F("thermal_element"))),
        chance_pool(0.15, item("diamond", count=(1, 3))),
        chance_pool(0.15, item("book", functions=ENCHANT_BOOK)),
        chance_pool(0.08, item(F("frost_core"))),
        filler(2, 3, [item("iron_ingot", 3, (2, 4)), item("gold_ingot", 1, (1, 2)), item("emerald", 1, (1, 3))]),
    ]})
    for tier, (te, fb) in {2: ((1, 1), (4, 8)), 3: ((1, 2), (6, 12))}.items():
        dump(f"{L}/boiler_locker_t{tier}.json", {"type": "minecraft:chest", "pools": [
            chance_pool(1, item(F("thermal_element"), count=te)),
            chance_pool(1, item(F("firebrick"), count=fb)),
            chance_pool(0.7, item("coal", count=(8, 16))),
            chance_pool(0.4, item("iron_pickaxe", functions=DAMAGED), item("iron_shovel", functions=DAMAGED),
                        item(F("crowbar"), functions=DAMAGED)),
            chance_pool(0.6, item(F("scrap_metal"), count=(2, 5))),
            chance_pool(0.5 if tier == 3 else 0.2, item(F("old_circuit"), count=(1, 2))),
        ]})
    dump(f"{L}/safe_t3.json", {"type": "minecraft:chest", "pools": [
        chance_pool(1, item(F("thermal_element"))),
        chance_pool(0.5, item(F("thermal_element"))),
        chance_pool(0.6, item("diamond", count=(2, 5))),
        chance_pool(0.25, item(F("frost_core"))),
        chance_pool(0.6, item("gold_ingot", count=(3, 8))),
        chance_pool(0.5, item(F("old_circuit"), count=(2, 4))),
        chance_pool(0.4, item("emerald", count=(2, 6))),
        chance_pool(0.3, item("book", functions=ENCHANT_BOOK)),
    ]})
    dump(f"{L}/camp_t1.json", {"type": "minecraft:chest", "pools": [
        chance_pool(0.6, map_item("on_old_maps", "old_map")),
        chance_pool(0.6, item("raw_iron", count=(2, 6)), item("raw_copper", count=(3, 8))),
        chance_pool(0.6, item("coal", count=(4, 8))),
        chance_pool(0.5, *FOOD),
        chance_pool(0.25, item("iron_pickaxe", functions=DAMAGED)),
        chance_pool(0.3, item("compass")),
        chance_pool(0.15, item("spyglass")),
        chance_pool(0.5, item("paper", count=(2, 5))),
        chance_pool(0.5, item(F("scrap_metal"), count=(1, 3))),
    ]})
    dump(f"{L}/station_t2.json", {"type": "minecraft:chest", "pools": [
        chance_pool(1, map_item("boiler_houses", "boiler_map", 12)),
        chance_pool(0.5, item("compass")),
        chance_pool(0.3, item("spyglass")),
        chance_pool(0.3, item("clock")),
        chance_pool(0.5, item("redstone", count=(2, 6))),
        chance_pool(0.6, item(F("copper_wire"), count=(2, 4))),
        chance_pool(0.5, item(F("old_circuit"), count=(1, 2))),
        chance_pool(0.5, item("paper", count=(2, 6)), item("book", count=(1, 2))),
    ]})
    for tier in (1, 2):
        dump(f"{L}/greenhouse_t{tier}.json", {"type": "minecraft:chest", "pools": [
            {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 5}, "entries": [
                item("wheat_seeds", 3, (3, 8)), item("beetroot_seeds", 2, (2, 6)), item("pumpkin_seeds", 1, (1, 3)),
                item("melon_seeds", 1, (1, 3)), item("carrot", 2, (2, 4)), item("potato", 2, (2, 4)),
                item("sweet_berries", 1, (2, 5)), item("bone_meal", 2, (3, 8))]},
            chance_pool(0.4, item("spruce_sapling", count=(1, 3)), item("birch_sapling", count=(1, 3))),
            chance_pool(0.3 if tier == 1 else 0.5, item(F("copper_wire"), count=(1, 2))),
            chance_pool(0.5, item(F("scrap_metal"), count=(1, 4))),
        ]})

    B = f"{data}/loot_table/blocks"
    crowbar = [{"condition": "minecraft:match_tool", "predicate": {"items": f"#{NS}:crowbars"}}]
    for name, circuit in (("broken_plating", 0), ("pipe_debris", 0), ("dead_machine", 0.3)):
        pools = [
            {"rolls": 1, "entries": [{"type": "minecraft:alternatives", "children": [
                item(F("scrap_metal"), count=(1, 3), conditions=crowbar),
                item(F("scrap_metal"), conditions=[{"condition": "minecraft:random_chance", "chance": 0.5}]),
            ]}], "conditions": [{"condition": "minecraft:survives_explosion"}]},
            {"rolls": 1, "conditions": crowbar + [{"condition": "minecraft:random_chance", "chance": 0.15}],
             "entries": [item(F("rusty_gear"))]},
            {"rolls": 1, "conditions": crowbar + [{"condition": "minecraft:random_chance", "chance": 0.10}],
             "entries": [item(F("copper_wire"))]},
        ]
        if circuit:
            pools.append({"rolls": 1, "conditions": crowbar + [{"condition": "minecraft:random_chance", "chance": circuit}],
                          "entries": [item(F("old_circuit"))]})
        dump(f"{B}/{name}.json", {"type": "minecraft:block", "pools": pools})
    dump(f"{B}/rusty_casing.json", {"type": "minecraft:block", "pools": [
        {"rolls": 1, "entries": [item(F("rusty_casing"))], "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
    dump(f"{B}/ruin_safe.json", {"type": "minecraft:block", "pools": [
        {"rolls": 1, "entries": [item(F("scrap_metal"), count=(2, 4))]}]})


# ------------------------------------------------------------------ the rest of the data
def misc_data(data, resources):
    dump(f"{data}/tags/block/salvage.json", {"values": [F("broken_plating"), F("pipe_debris"), F("dead_machine")]})
    dump(f"{data}/tags/item/crowbars.json", {"values": [F("crowbar")]})
    dump(f"{resources}/data/minecraft/tags/block/mineable/pickaxe.json", {"values": [F("rusty_casing"), F("ruin_safe")]})
    for path, crit in (("first_ruin", None), ("three_ruins", None), ("boiler_house", None), ("deep_frost", None)):
        dump(f"{data}/advancement/ruins/{path}.json", {"criteria": {"found": {"trigger": "minecraft:impossible"}}})
    R = f"{data}/recipe"
    dump(f"{R}/crowbar.json", {"type": "minecraft:crafting_shaped", "category": "equipment",
                               "pattern": ["  #", " # ", "#  "], "key": {"#": {"item": "minecraft:iron_ingot"}},
                               "result": {"id": F("crowbar"), "count": 1}})
    for name, nuggets in (("scrap_metal", 2), ("rusty_gear", 4)):
        for kind, time in (("smelting", 200), ("blasting", 100)):
            dump(f"{R}/{name}_{kind}.json", {"type": f"minecraft:{kind}", "category": "misc",
                                            "ingredient": {"item": F(name)}, "cookingtime": time, "experience": 0.1,
                                            "result": {"id": "minecraft:iron_nugget", "count": nuggets}})
    dump(f"{R}/copper_from_wire.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
                                        "ingredients": [{"item": F("copper_wire")}] * 2,
                                        "result": {"id": "minecraft:copper_ingot", "count": 1}})
    dump(f"{R}/redstone_from_circuit.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
                                             "ingredients": [{"item": F("old_circuit")}],
                                             "result": {"id": "minecraft:redstone", "count": 2}})
    dump(f"{R}/bricks_from_firebrick.json", {"type": "minecraft:crafting_shaped", "category": "building",
                                             "pattern": ["##", "##"], "key": {"#": {"item": F("firebrick")}},
                                             "result": {"id": "minecraft:bricks", "count": 1}})


# the looks of a block and how often each one comes up: name, name_2, name_3... drawn by settlement_art.py
LOOKS = {"rusty_casing": (2, 2, 1), "broken_plating": (1,), "pipe_debris": (5, 1, 3, 1)}


def assets(resources):
    A = f"{resources}/assets/{NS}"
    for name, weights in LOOKS.items():
        looks = []
        for i, weight in enumerate(weights, 1):
            look = name if i == 1 else f"{name}_{i}"
            looks.append({"model": f"{NS}:block/{look}", "weight": weight} if weight > 1 else {"model": f"{NS}:block/{look}"})
            dump(f"{A}/models/block/{look}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"{NS}:block/{look}"}})
        dump(f"{A}/blockstates/{name}.json", {"variants": {"": looks if len(looks) > 1 else looks[0]}})
    rot = {"north": 0, "east": 90, "south": 180, "west": 270}
    dump(f"{A}/blockstates/dead_machine.json", {"variants": {
        f"facing={f}": ({"model": f"{NS}:block/dead_machine", "y": r} if r else {"model": f"{NS}:block/dead_machine"})
        for f, r in rot.items()}})
    dump(f"{A}/models/block/dead_machine.json", {"parent": "minecraft:block/orientable", "textures": {
        "top": f"{NS}:block/rusty_casing", "front": f"{NS}:block/dead_machine", "side": f"{NS}:block/rusty_casing"}})
    variants = {}
    for f, r in rot.items():
        for open_ in ("false", "true"):
            model = f"{NS}:block/ruin_safe" + ("_open" if open_ == "true" else "")
            variants[f"facing={f},open={open_}"] = {"model": model, "y": r} if r else {"model": model}
    dump(f"{A}/blockstates/ruin_safe.json", {"variants": variants})
    for suffix in ("", "_open"):
        dump(f"{A}/models/block/ruin_safe{suffix}.json", {"parent": "minecraft:block/orientable", "textures": {
            "top": f"{NS}:block/ruin_safe_top", "front": f"{NS}:block/ruin_safe_front{suffix}", "side": f"{NS}:block/ruin_safe_side"}})
    for name in ("rusty_casing", "broken_plating", "pipe_debris", "dead_machine", "ruin_safe"):
        dump(f"{A}/models/item/{name}.json", {"parent": f"{NS}:block/{name}"})
    for name in ("scrap_metal", "rusty_gear", "copper_wire", "old_circuit", "firebrick", "thermal_element"):
        dump(f"{A}/models/item/{name}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{NS}:item/{name}"}})
    dump(f"{A}/models/item/crowbar.json", {"parent": "minecraft:item/handheld", "textures": {"layer0": f"{NS}:item/crowbar"}})


def main():
    resources = sys.argv[1] if len(sys.argv) > 1 else os.path.join("mods", "frost-escalation", "src", "main", "resources")
    resources = resources.replace("\\", "/")
    data = f"{resources}/data/{NS}"
    for kind, k in KINDS.items():
        for v in range(k["variants"]):
            b = k["build"](v)
            n = write_template(f"{data}/structure/ruins/{kind}/{'ab'[v]}.nbt", b)
            salv = sum(1 for (s, _) in b.cells.values() if base(s) in (F("broken_plating"), F("pipe_debris"), F("dead_machine")))
            crates = sum(1 for (s, nbt) in b.cells.values() if nbt is not None and not nbt)
            print(f"{kind:<11} {'ab'[v]}  {b.sx}x{b.sz}x{b.sy}  {n:>5} blocks  {crates:>2} crate spots  {salv:>3} salvage spots")
    worldgen(data)
    loot(data)
    misc_data(data, resources)
    assets(resources)
    print("wrote ruins data under", data)


if __name__ == "__main__":
    main()
