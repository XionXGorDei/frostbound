#!/usr/bin/env python3
"""The two big buildings of the Underfrost, built properly: the ice fortress and the frozen bastion.

Used by underfrost_structures.py (which writes the templates and their worldgen data). Both stand on a foundation
FOUND blocks deep (template y = FOUND is the floor at ground level; the worldgen `sink` puts it there), so towers and
bridge piers reach into the ground on a slope instead of hanging in the air.

Building vocabulary (all in template coordinates: x east, y up, z south):
  arch_x / arch_z   a round-topped opening in a wall, its upper corners turned with upside-down stairs
  merlons           a crenellated parapet with a wall-walk behind it
  machicolations    a row of upside-down stairs under an overhanging parapet
  buttress          a pillar standing proud of a wall, capped
  patches           clustered weathering (cracked bricks, packed ice) from value noise instead of salt-and-pepper
  eaves_icicles     icicles under every overhang open to the air below
"""
import math

from ruins_datagen import AIR, NS, Build, autoconnect, mc

FOUND = 4


def F(n):
    return f"{NS}:{n}"


def fe(n, **props):
    return mc(F(n), **props)


def _hash(x, y, z, seed):
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 982451653) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise3(x, y, z, scale, seed):
    """Smooth value noise in 0..1."""
    fx, fy, fz = x / scale, y / scale, z / scale
    x0, y0, z0 = math.floor(fx), math.floor(fy), math.floor(fz)
    tx, ty, tz = fx - x0, fy - y0, fz - z0
    tx, ty, tz = (t * t * (3 - 2 * t) for t in (tx, ty, tz))
    v = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (tx if dx else 1 - tx) * (ty if dy else 1 - ty) * (tz if dz else 1 - tz)
                v += w * _hash(x0 + dx, y0 + dy, z0 + dz, seed)
    return v


# ------------------------------------------------------------------ vocabulary
def stairs(name, facing, half="bottom", shape=None):
    props = {"facing": facing, "half": half}
    if shape:
        props["shape"] = shape
    return mc(name, **props)


def arch_x(b, x0, x1, y0, ytop, z, st, depth=1):
    """Opening x0..x1 from y0 up to ytop in a wall running along x (wall plane z..z+depth-1); top corners rounded."""
    for zz in range(z, z + depth):
        b.air(x0, y0, zz, x1, ytop, zz)
        if x1 - x0 >= 2:
            b.set(x0, ytop, zz, stairs(st, "west", "top"))
            b.set(x1, ytop, zz, stairs(st, "east", "top"))


def arch_z(b, z0, z1, y0, ytop, x, st, depth=1):
    for xx in range(x, x + depth):
        b.air(xx, y0, z0, xx, ytop, z1)
        if z1 - z0 >= 2:
            b.set(xx, ytop, z0, stairs(st, "north", "top"))
            b.set(xx, ytop, z1, stairs(st, "south", "top"))


def merlons(b, x0, z0, x1, z1, y, block, cap=None):
    """Crenellation on the rectangle's rim at height y: merlons every other block, corners always solid."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                corner = x in (x0, x1) and z in (z0, z1)
                if corner or (x + z) % 2 == 0:
                    b.set(x, y, z, block)
                    if cap and corner:
                        b.set(x, y + 1, z, cap)


def machicolations(b, x0, z0, x1, z1, y, st):
    """Upside-down stairs one block outside the rectangle's rim at height y, carrying an overhanging parapet."""
    for x in range(x0, x1 + 1):
        b.set(x, y, z0 - 1, stairs(st, "south", "top"))
        b.set(x, y, z1 + 1, stairs(st, "north", "top"))
    for z in range(z0, z1 + 1):
        b.set(x0 - 1, y, z, stairs(st, "east", "top"))
        b.set(x1 + 1, y, z, stairs(st, "west", "top"))


def buttress(b, x, z, y0, y1, block, cap):
    b.fill(x, y0, z, x, y1, z, block)
    b.set(x, y1 + 1, z, cap)


def patches(b, solid, choices, scale, seed):
    """Weathering in clusters: where noise passes a threshold, a block of `solid` becomes the given replacement.
    choices: [(threshold, block)], highest threshold first."""
    for (x, y, z), (s, nbt) in list(b.cells.items()):
        if nbt is None and s in solid:
            n = noise3(x, y, z, scale, seed)
            for th, block in choices:
                if n > th:
                    b.cells[(x, y, z)] = (block, None)
                    break


def eaves_icicles(b, p, solid_check=None):
    """Icicles hanging under overhangs: under a solid block with at least two blocks of air beneath it, open to the
    sides (so they hang under eaves, bridges and arches, not inside rooms)."""
    for (x, y, z), (s, nbt) in list(b.cells.items()):
        if s == AIR or nbt is not None or y < 2:
            continue
        n = s.split("[")[0]
        if any(t in n for t in ("fence", "lantern", "chain", "icicle", "snow", "bars", "wall", "torch")):
            continue
        free = lambda yy: b.get(x, yy, z) in (None, AIR)
        if y - 2 > FOUND and free(y - 1) and free(y - 2) and b.chance(p):
            if y - 3 > FOUND and free(y - 3) and b.chance(0.45):
                b.set(x, y - 1, z, fe("icicle", part="base"))
                b.set(x, y - 2, z, fe("icicle", part="tip"))
            else:
                b.set(x, y - 1, z, fe("icicle", part="tip"))


def snow_cover(b, p=0.7):
    """Snow layers on every top surface open to the sky (nothing above it in the template)."""
    for x in range(b.sx):
        for z in range(b.sz):
            for y in range(b.sy - 2, -1, -1):
                s = b.get(x, y, z)
                if s is None or s == AIR:
                    continue
                n = s.split("[")[0]
                if (b.get(x, y + 1, z) in (None, AIR) and all(b.get(x, yy, z) in (None, AIR) for yy in range(y + 1, b.sy))
                        and not any(t in n for t in ("slab", "stairs", "fence", "wall", "bars", "icicle", "ice", "lantern", "chain",
                                                     "spawner", "snow", "chest", "soul_fire", "campfire", "head"))
                        and b.chance(p)):
                    b.set(x, y + 1, z, mc("snow", layers=b.rng.choice([1, 1, 2, 3])))
                break


def glacier(b, cx, cy, cz, rx, ry, rz, seed):
    """A tongue of old glacier pushed into the building: a lumpy ellipsoid of packed ice with veins of blue ice."""
    for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
        for y in range(max(0, int(cy - ry) - 2), int(cy + ry) + 3):
            for z in range(int(cz - rz) - 2, int(cz + rz) + 3):
                d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2)
                if d <= 1.0 + (noise3(x, y, z, 3.0, seed) - 0.5) * 0.5:
                    vein = noise3(x, y, z, 2.0, seed + 1)
                    b.set(x, y, z, "minecraft:blue_ice" if vein > 0.68 else "minecraft:packed_ice")


def hanging_lantern(b, x, y, z, chain=1):
    for i in range(chain):
        b.set(x, y - i, z, mc("chain", axis="y"))
    b.set(x, y - chain, z, mc("soul_lantern", hanging=True))


def spawner(b, x, y, z, entity):
    b.set(x, y, z, "minecraft:spawner", {"id": "minecraft:mob_spawner", "SpawnData": {"entity": {"id": entity}}, "Delay": 20,
                                          "MinSpawnDelay": 200, "MaxSpawnDelay": 800, "SpawnCount": 4, "MaxNearbyEntities": 6,
                                          "RequiredPlayerRange": 16, "SpawnRange": 4})


def chest(b, x, y, z, facing, table):
    b.set(x, y, z, mc("chest", facing=facing), {"LootTable": table})


def ladder(b, x, z, y0, y1, facing):
    for y in range(y0, y1 + 1):
        b.set(x, y, z, mc("ladder", facing=facing))


def foundation(b, x0, z0, x1, z1, block):
    """The footing under a part of the building, FOUND blocks down into the ground."""
    b.fill(x0, 0, z0, x1, FOUND - 1, z1, block)


# ------------------------------------------------------------------ the ice fortress
NB = "minecraft:nether_bricks"
CNB = "minecraft:cracked_nether_bricks"
RNB = "minecraft:red_nether_bricks"
CHNB = "minecraft:chiseled_nether_bricks"
NBS = "minecraft:nether_brick_stairs"
NBSL = "minecraft:nether_brick_slab"
NBF = "minecraft:nether_brick_fence"
NBW = "minecraft:nether_brick_wall"
RNBS = "minecraft:red_nether_brick_stairs"
BASALT = mc("polished_basalt", axis="y")


def tower(b, x0, z0, x1, z1, y0, h, roof="flat", windows=True):
    """A square tower from y0, h high: walls with a red band every 5 blocks, corner piers of basalt-footed brick,
    arched slit windows on every face, machicolated crenellated top; roof 'flat' or 'spire'."""
    for y in range(y0, y0 + h):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                edge = x in (x0, x1) or z in (z0, z1)
                if edge:
                    b.set(x, y, z, RNB if (y - y0) % 5 == 4 else NB)
                else:
                    b.set(x, y, z, AIR)
    for (px, pz) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        for y in range(y0, y0 + h + 1):
            b.set(px, y, pz, CHNB if (y - y0) % 5 == 4 else NB)
    b.fill(x0, y0 - 1, z0, x1, y0 - 1, z1, NB)
    if windows:
        mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
        for wy in range(y0 + 3, y0 + h - 3, 5):
            for (x, z) in ((mx, z0), (mx, z1), (x0, mz), (x1, mz)):
                b.set(x, wy, z, AIR)
                b.set(x, wy + 1, z, AIR)
                b.set(x, wy + 2, z, AIR)
            for (x, z, f) in ((mx, z0, "north"), (mx, z1, "south"), (x0, mz, "west"), (x1, mz, "east")):
                b.set(x, wy + 2, z, mc("iron_bars"))
    top = y0 + h
    b.fill(x0, top, z0, x1, top, z1, NB)
    machicolations(b, x0, z0, x1, z1, top, NBS)
    b.fill(x0 - 1, top + 1, z0 - 1, x1 + 1, top + 1, z1 + 1, NB)
    b.air(x0, top + 1, z0, x1, top + 1, z1)
    b.fill(x0, top, z0, x1, top, z1, NB)
    merlons(b, x0 - 1, z0 - 1, x1 + 1, z1 + 1, top + 2, NB, cap=NBF)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, top + 1, z, NB if (x in (x0, x1) or z in (z0, z1)) else AIR)
    b.fill(x0, top, z0, x1, top, z1, mc("nether_brick_slab", type="top"))
    if roof == "spire":
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        r = (x1 - x0) // 2
        y = top + 2
        while r >= 0:
            for x in range(int(cx - r), int(cx + r) + 1):
                for z in range(int(cz - r), int(cz + r) + 1):
                    if abs(x - cx) == r or abs(z - cz) == r:
                        if abs(x - cx) == r and abs(z - cz) == r:
                            b.set(x, y, z, RNB)
                        elif abs(x - cx) == r:
                            b.set(x, y, z, stairs(RNBS, "east" if x < cx else "west"))
                        else:
                            b.set(x, y, z, stairs(RNBS, "south" if z < cz else "north"))
                    else:
                        b.set(x, y, z, RNB)
            r -= 1
            y += 1
        b.set(int(cx), y, int(cz), NBF)
        b.set(int(cx), y + 1, int(cz), NBF)
    return top


def bridge_x(b, xa, xb, z0, z1, y, pier_x=None):
    """A bridge deck along x from xa to xb at height y (floor), z0..z1 wide: fence rails, a red trim under the deck,
    arched piers down into the foundation at pier_x."""
    for x in range(min(xa, xb), max(xa, xb) + 1):
        for z in range(z0, z1 + 1):
            b.set(x, y, z, NB)
            b.set(x, y - 1, z, RNB if z in (z0, z1) else NB)
            if z in (z0, z1):
                b.set(x, y + 1, z, NBF)
            else:
                b.set(x, y + 1, z, AIR)
                b.set(x, y + 2, z, AIR)
        b.set(x, y - 1, z0 - 1, stairs(NBS, "south", "top"))
        b.set(x, y - 1, z1 + 1, stairs(NBS, "north", "top"))
    for px in (pier_x or []):
        for z in range(z0, z1 + 1):
            for yy in range(0, y - 1):
                b.set(px, yy, z, NB if (yy + z) % 6 else CHNB)
                b.set(px + 1, yy, z, NB)
        # round the spans either side of the pier with upside-down stairs under the deck
        for z in range(z0, z1 + 1):
            b.set(px - 1, y - 2, z, stairs(NBS, "east", "top"))
            b.set(px + 2, y - 2, z, stairs(NBS, "west", "top"))
            b.set(px - 2, y - 2, z, mc("nether_brick_slab", type="top"))
            b.set(px + 3, y - 2, z, mc("nether_brick_slab", type="top"))


def ice_fortress():
    X, Y, Z = 47, 34, 41
    b = Build(X, Y, Z, 8101)
    G = FOUND                                 # floor level
    # ---- courtyard: a wall 33 x 29 round the keep, buttressed, crenellated, a gatehouse in the south
    cx0, cz0, cx1, cz1 = 7, 5, 39, 33
    foundation(b, cx0, cz0, cx1, cz1, NB)
    for x in range(cx0 + 1, cx1):
        for z in range(cz0 + 1, cz1):
            b.set(x, G - 1, z, NB if noise3(x, 0, z, 3.0, 1) > 0.35 else "minecraft:soul_soil")
    wall_h = 6
    for x in range(cx0, cx1 + 1):
        for z in range(cz0, cz1 + 1):
            if x in (cx0, cx1) or z in (cz0, cz1):
                for y in range(G, G + wall_h):
                    b.set(x, y, z, RNB if y == G + wall_h - 2 else NB)
    merlons(b, cx0, cz0, cx1, cz1, G + wall_h, NB)
    # buttresses outside the wall every 4 blocks
    for x in range(cx0 + 4, cx1 - 2, 4):
        for z in (cz0 - 1, cz1 + 1):
            foundation(b, x, z, x, z, NB)
            buttress(b, x, z, G, G + wall_h - 2, NB, stairs(NBS, "south" if z < cz0 else "north"))
    for z in range(cz0 + 4, cz1 - 2, 4):
        for x in (cx0 - 1, cx1 + 1):
            foundation(b, x, z, x, z, NB)
            buttress(b, x, z, G, G + wall_h - 2, NB, stairs(NBS, "east" if x < cx0 else "west"))
    # gatehouse: two towers flanking a round arch in the south wall
    gx = (cx0 + cx1) // 2
    for tx in (gx - 6, gx + 2):
        foundation(b, tx, cz1 - 2, tx + 4, cz1 + 2, NB)
        tower(b, tx, cz1 - 2, tx + 4, cz1 + 2, G, 10, windows=False)
    b.air(gx - 1, G, cz1, gx + 1, G + 3, cz1)
    b.set(gx - 1, G + 3, cz1, stairs(NBS, "west", "top"))
    b.set(gx + 1, G + 3, cz1, stairs(NBS, "east", "top"))
    for x in range(gx - 1, gx + 2):
        b.set(x, G + 4, cz1, CHNB)
        b.set(x, G + 3, cz1 + 1, mc("iron_bars"))
    # ---- the keep: 15 x 15, four storeys, corner buttresses, a spired central turret
    k0x, k0z, k1x, k1z = 16, 12, 30, 26
    foundation(b, k0x - 1, k0z - 1, k1x + 1, k1z + 1, NB)
    top = tower(b, k0x, k0z, k1x, k1z, G, 20, windows=True)
    for (bx, bz) in ((k0x - 1, k0z - 1), (k1x + 1, k0z - 1), (k0x - 1, k1z + 1), (k1x + 1, k1z + 1)):
        for y in range(G, G + 17):
            b.set(bx, y, bz, NB)
        b.set(bx, G + 17, bz, stairs(NBS, "south" if bz < k0z else "north"))
    for wall_x in range(k0x + 3, k1x - 2, 4):
        for (z, f) in ((k0z - 1, "south"), (k1z + 1, "north")):
            for y in range(G, G + 4):
                b.set(wall_x, y, z, NB)
            b.set(wall_x, G + 4, z, stairs(NBS, f))
    # floors inside at G+6, G+12; ladders in the north-east corner
    for fy in (G + 6, G + 12):
        b.fill(k0x + 1, fy, k0z + 1, k1x - 1, fy, k1z - 1, NB)
        b.air(k1x - 2, fy, k0z + 1, k1x - 1, fy, k0z + 2)
    ladder(b, k1x - 1, k0z + 1, G, top - 1, "south")
    # door: a round arch in the south face
    b.air(22, G, k1z, 24, G + 3, k1z)
    b.set(22, G + 3, k1z, stairs(NBS, "west", "top"))
    b.set(24, G + 3, k1z, stairs(NBS, "east", "top"))
    # ground hall: the blaze spawner on a dais, braziers of soul fire, the fortress chests
    for x in range(21, 26):
        for z in range(17, 22):
            b.set(x, G, z, NB)
    for i in range(21, 26):
        b.set(i, G, 16, stairs(NBS, "south"))
        b.set(i, G, 22, stairs(NBS, "north"))
        b.set(20, G, i - 4, stairs(NBS, "east"))
        b.set(26, G, i - 4, stairs(NBS, "west"))
    spawner(b, 23, G + 1, 19, "minecraft:blaze")
    for (x, z) in ((18, 14), (28, 14), (18, 24), (28, 24)):
        b.set(x, G, z, "minecraft:soul_soil")
        b.set(x, G + 1, z, "minecraft:soul_fire")
    chest(b, k0x + 1, G, k1z - 1, "east", "minecraft:chests/nether_bridge")
    chest(b, k1x - 1, G, k1z - 1, "west", "minecraft:chests/nether_bridge")
    for (x, z) in ((20, 16), (26, 16), (20, 22), (26, 22)):
        hanging_lantern(b, x, G + 5, z, 2)
    # second floor: the bridges come in here; third floor: the chained blaze's cell (the entity is placed by the caller)
    for (x, z) in ((k0x + 2, k0z + 2), (k1x - 3, k1z - 2)):
        hanging_lantern(b, x, G + 11, z, 1)
    for x in range(k0x + 1, k1x):
        for z in (k0z + 1, k1z - 1):
            b.set(x, G + 13, z, mc("iron_bars"))
    b.entities = [{"blockPos": [23, G + 13, 19], "pos": [23.5, float(G + 13), 19.5],
                   "nbt": {"id": F("chained_blaze"), "PersistenceRequired": 1}}]
    # turret on the roof
    tower(b, 20, 16, 26, 22, top + 2, 6, roof="spire", windows=False)
    # ---- bridges east and west at the second floor to two watchtowers outside the courtyard
    by = G + 6
    bridge_x(b, 2, k0x - 1, 17, 21, by, pier_x=[10])
    bridge_x(b, k1x + 1, X - 3, 17, 21, by, pier_x=[35])
    for (wx, side) in ((0, "west"), (X - 7, "east")):
        foundation(b, wx, 15, wx + 6, 23, NB)
        t = tower(b, wx, 15, wx + 6, 23, G, 15, windows=True)
        for y in (by,):
            for z in range(17, 22):
                b.set(wx + 6 if side == "west" else wx, y + 1, z, AIR)
                b.set(wx + 6 if side == "west" else wx, y + 2, z, AIR)
            b.fill(wx + 1, y, 16, wx + 5, y, 22, NB)
        ladder(b, wx + 3 if side == "west" else wx + 3, 16, G, t - 1, "south")
        if side == "east":
            spawner(b, wx + 3, t + 1, 19, "minecraft:blaze")
        else:
            chest(b, wx + 2, by + 1, 18, "east", "minecraft:chests/nether_bridge")
    for kx in (k0x, k1x):
        arch_z(b, 18, 20, by + 1, by + 3, kx, NBS)
    # cut the bridge decks through the courtyard wall where they cross it
    for (x, ) in ((cx0, ), (cx1, )):
        for z in range(18, 21):
            b.set(x, by + 1, z, AIR)
            b.set(x, by + 2, z, AIR)
    # ---- the courtyard: nether wart under soul soil frost, lanterns on posts
    for (x0, z0) in ((9, 7), (32, 28)):
        for x in range(x0, x0 + 5):
            for z in range(z0, z0 + 4):
                edge = x in (x0, x0 + 4) or z in (z0, z0 + 3)
                b.set(x, G - 1, z, NB if edge else "minecraft:soul_sand")
                b.set(x, G, z, mc("nether_brick_slab", type="bottom") if edge else mc("nether_wart", age=b.rng.choice([1, 2, 3, 3])))
    for (x, z) in ((12, 29), (34, 9), (11, 18), (35, 20)):
        b.set(x, G, z, NBW)
        b.set(x, G + 1, z, NBW)
        b.set(x, G + 2, z, mc("soul_lantern"))
    # ---- the cold took it: the glacier through the north-west of the courtyard wall, weathered bricks, ice in seams
    glacier(b, 9.0, G + 3.0, 6.0, 6.5, 5.0, 5.5, 41)
    patches(b, {NB}, [(0.9, "minecraft:packed_ice"), (0.64, CNB)], 3.5, 43)
    # a breach in the east courtyard wall, rubble at its foot
    for z in range(9, 14):
        for y in range(G + 2 + abs(z - 11), G + wall_h + 1):
            b.set(cx1, y, z, AIR)
    for (x, z) in ((cx1 + 1, 10), (cx1 + 2, 11), (cx1 + 1, 12), (cx1 - 1, 11)):
        b.set(x, G, z, CNB)
    eaves_icicles(b, 0.22)
    snow_cover(b, 0.75)
    autoconnect(b)
    return b


# ------------------------------------------------------------------ the frozen bastion
BS = "minecraft:polished_blackstone_bricks"
CBS = "minecraft:cracked_polished_blackstone_bricks"
BL = "minecraft:blackstone"
PBL = "minecraft:polished_blackstone"
GBL = "minecraft:gilded_blackstone"
BSS = "minecraft:polished_blackstone_brick_stairs"
BSW = "minecraft:polished_blackstone_brick_wall"
BSSL = "minecraft:polished_blackstone_brick_slab"


def bastion_wall(b, x0, z0, x1, z1, y0, h, thick=2):
    """A rampart ring thick blocks deep, a gold band near the top, a crenellated parapet with a wall-walk."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            ring = min(x - x0, z - z0, x1 - x, z1 - z)
            if ring < thick:
                for y in range(y0, y0 + h):
                    band = y == y0 + h - 2
                    b.set(x, y, z, GBL if band and ring == 0 and (x + z) % 3 == 0 else (PBL if band else BS))
    merlons(b, x0, z0, x1, z1, y0 + h, BS)
    # the wall-walk: slabs on the inner ring
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            ring = min(x - x0, z - z0, x1 - x, z1 - z)
            if ring == thick - 1:
                b.set(x, y0 + h, z, mc("polished_blackstone_brick_slab", type="bottom"))


def frozen_bastion():
    X, Y, Z = 41, 36, 41
    b = Build(X, Y, Z, 8202)
    G = FOUND
    # ---- ramparts: a 33 x 33 ring, two thick, round corner bastions, a great pointed gate in the south
    r0, r1 = 4, 36
    foundation(b, r0, r0, r1, r1, BL)
    for x in range(r0 + 2, r1 - 1):
        for z in range(r0 + 2, r1 - 1):
            b.set(x, G - 1, z, PBL if noise3(x, 0, z, 3.0, 5) > 0.3 else mc("basalt", axis="y"))
    bastion_wall(b, r0, r0, r1, r1, G, 9)
    for i in range(r0 + 5, r1 - 3, 5):
        for (x, z, f) in ((i, r0 - 1, "south"), (i, r1 + 1, "north"), (r0 - 1, i, "east"), (r1 + 1, i, "west")):
            foundation(b, x, z, x, z, BL)
            for y in range(G, G + 7):
                b.set(x, y, z, mc("basalt", axis="y") if y < G + 2 else BS)
            b.set(x, G + 7, z, stairs(BSS, f))
    for x in range(r0, r1 + 1):
        for (z, f) in ((r0 - 1, "south"), (r1 + 1, "north")):
            if b.get(x, G + 4, z) is None:
                b.set(x, G + 4, z, stairs(BSS, f, "top"))
    for z in range(r0, r1 + 1):
        for (x, f) in ((r0 - 1, "east"), (r1 + 1, "west")):
            if b.get(x, G + 4, z) is None:
                b.set(x, G + 4, z, stairs(BSS, f, "top"))
    for (cx, cz) in ((r0, r0), (r1, r0), (r0, r1), (r1, r1)):
        foundation(b, cx - 3, cz - 3, cx + 3, cz + 3, BL)
        b.vcyl(cx, cz, G, G + 11, 3.4, lambda y: GBL if y == G + 9 else BS, inside=AIR)
        b.vcyl(cx, cz, G + 12, G + 12, 3.6, BS, inside=PBL)
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                d = math.hypot(dx, dz)
                if 3.0 < d <= 4.1 and (dx + dz) % 2 == 0:
                    b.set(cx + dx, G + 13, cz + dz, BS)
        for y in range(G, G + 14):
            b.set(cx, y, cz, mc("basalt", axis="y") if y < G + 12 else AIR)
        b.set(cx, G + 12, cz, mc("polished_basalt", axis="y"))
        b.set(cx, G + 13, cz, mc("soul_lantern"))
    # gate: a 5-wide opening, its head stepped into a point with stairs, chains for a lowered portcullis
    gx = (r0 + r1) // 2
    b.air(gx - 2, G, r1 - 1, gx + 2, G + 5, r1)
    for z in (r1 - 1, r1):
        b.set(gx - 2, G + 5, z, stairs(BSS, "west", "top"))
        b.set(gx + 2, G + 5, z, stairs(BSS, "east", "top"))
        b.set(gx - 1, G + 6, z, stairs(BSS, "west", "top"))
        b.set(gx + 1, G + 6, z, stairs(BSS, "east", "top"))
        b.set(gx, G + 6, z, AIR)
        b.set(gx, G + 7, z, GBL)
    for x in range(gx - 2, gx + 3):
        b.set(x, G + 4, r1 + 1, mc("chain", axis="y"))
        b.set(x, G + 5, r1 + 1, mc("chain", axis="y"))
    # ---- the keep: a two-tier block, the lower 17 x 17 with sloping buttresses, the upper 11 x 11 with the treasury
    k0, k1 = 12, 28
    foundation(b, k0 - 1, k0 - 1, k1 + 1, k1 + 1, BL)
    for y in range(G, G + 13):
        for x in range(k0, k1 + 1):
            for z in range(k0, k1 + 1):
                edge = x in (k0, k1) or z in (k0, k1)
                if edge:
                    b.set(x, y, z, GBL if y == G + 6 and (x + z) % 4 == 0 else BS)
                else:
                    b.set(x, y, z, AIR)
    for (px, pz) in ((k0, k0), (k1, k0), (k0, k1), (k1, k1)):
        for y in range(G, G + 14):
            b.set(px, y, pz, mc("basalt", axis="y"))
    # sloping buttresses: stairs stepping out from the walls at the foot
    for x in range(k0 + 2, k1 - 1, 3):
        for (z, f) in ((k0 - 1, "south"), (k1 + 1, "north")):
            b.set(x, G, z, BS)
            b.set(x, G + 1, z, BS)
            b.set(x, G + 2, z, stairs(BSS, f))
            b.set(x, G, z - 1 if z < k0 else z + 1, stairs(BSS, f))
    for z in range(k0 + 2, k1 - 1, 3):
        for (x, f) in ((k0 - 1, "east"), (k1 + 1, "west")):
            b.set(x, G, z, BS)
            b.set(x, G + 1, z, BS)
            b.set(x, G + 2, z, stairs(BSS, f))
            b.set(x - 1 if x < k0 else x + 1, G, z, stairs(BSS, f))
    b.fill(k0, G + 13, k0, k1, G + 13, k1, PBL)
    machicolations(b, k0, k0, k1, k1, G + 12, BSS)
    merlons(b, k0 - 1, k0 - 1, k1 + 1, k1 + 1, G + 14, BS)
    b.fill(k0 - 1, G + 13, k0 - 1, k1 + 1, G + 13, k0 - 1, BS)
    b.fill(k0 - 1, G + 13, k1 + 1, k1 + 1, G + 13, k1 + 1, BS)
    b.fill(k0 - 1, G + 13, k0 - 1, k0 - 1, G + 13, k1 + 1, BS)
    b.fill(k1 + 1, G + 13, k0 - 1, k1 + 1, G + 13, k1 + 1, BS)
    # door: pointed arch in the south face; the hall inside
    b.air(19, G, k1, 21, G + 4, k1)
    b.set(19, G + 4, k1, stairs(BSS, "west", "top"))
    b.set(21, G + 4, k1, stairs(BSS, "east", "top"))
    b.set(20, G + 5, k1, GBL)
    b.fill(k0 + 1, G + 6, k0 + 1, k1 - 1, G + 6, k1 - 1, PBL)
    b.air(k1 - 2, G + 6, k0 + 1, k1 - 1, G + 6, k0 + 2)
    ladder(b, k1 - 1, k0 + 1, G, G + 12, "south")
    chest(b, k0 + 1, G, k1 - 1, "east", "minecraft:chests/bastion_bridge")
    for (lx, lz) in ((16, 16), (24, 16), (16, 24), (24, 24)):
        hanging_lantern(b, lx, G + 5, lz, 2)
    # guard floor: frost skeleton spawner, the stores
    spawner(b, 20, G + 7, 20, F("frost_skeleton"))
    chest(b, k0 + 1, G + 7, k0 + 1, "south", "minecraft:chests/bastion_other")
    chest(b, k1 - 1, G + 7, k1 - 1, "north", "minecraft:chests/bastion_other")
    # arrow slits
    for y in (G + 3, G + 9):
        for w in (16, 20, 24):
            for (x, z) in ((w, k0), (w, k1), (k0, w), (k1, w)):
                if not (z == k1 and w == 20 and y == G + 3):
                    b.set(x, y, z, AIR)
                    b.set(x, y + 1, z, AIR)
    # upper tier: the treasury, gold frozen into a block of blue ice
    u0, u1 = 15, 25
    for y in range(G + 14, G + 23):
        for x in range(u0, u1 + 1):
            for z in range(u0, u1 + 1):
                if x in (u0, u1) or z in (u0, u1):
                    b.set(x, y, z, GBL if y == G + 19 and (x + z) % 3 == 0 else BS)
                else:
                    b.set(x, y, z, AIR)
    for (px, pz) in ((u0, u0), (u1, u0), (u0, u1), (u1, u1)):
        for y in range(G + 14, G + 25):
            b.set(px, y, pz, mc("basalt", axis="y"))
        b.set(px, G + 25, pz, mc("soul_lantern"))
    b.fill(u0, G + 23, u0, u1, G + 23, u1, PBL)
    merlons(b, u0, u0, u1, u1, G + 24, BS)
    b.air(20, G + 14, u1, 20, G + 16, u1)
    for x in range(18, 23):
        for z in range(18, 23):
            b.set(x, G + 14, z, "minecraft:gold_block" if (x, z) == (20, 20) else GBL)
    for x in range(19, 22):
        for z in range(19, 22):
            for y in range(G + 15, G + 17):
                if (x, z) != (20, 20):
                    b.set(x, y, z, "minecraft:blue_ice")
    chest(b, 20, G + 15, 20, "south", "minecraft:chests/bastion_treasure")
    for (cx, cz) in ((17, 17), (23, 17), (17, 23), (23, 23)):
        b.set(cx, G + 14, cz, "minecraft:crying_obsidian")
    ladder(b, u1 - 1, u0 + 1, G + 13, G + 22, "south")
    b.air(u1 - 1, G + 13, u0 + 1, u1 - 1, G + 13, u0 + 1)
    # a bridge from the rampart walk to the keep's roof, on a basalt pier
    for z in range(r0 + 2, k0):
        for x in range(19, 22):
            b.set(x, G + 9, z, BS if x != 20 else PBL)
        b.set(18, G + 10, z, BSW)
        b.set(22, G + 10, z, BSW)
        b.set(18, G + 8, z, stairs(BSS, "east", "top"))
        b.set(22, G + 8, z, stairs(BSS, "west", "top"))
    for x in range(19, 22):
        for y in range(0, G + 8):
            b.set(x, y, 9, mc("basalt", axis="y") if x == 20 else BS)
    for y in range(G + 9, G + 13):
        b.set(20, y, k0, AIR)
    # piglin heads frozen on the ramparts
    for (hx, hz, rot) in ((10, r0, 8), (30, r0, 8), (r0, 20, 4), (r1, 20, 12)):
        b.set(hx, G + 10, hz, mc("piglin_head", rotation=rot))
    # ---- the cold: a glacier over the north-east bastion, frost in the seams, ice over the gold
    glacier(b, 34.0, G + 6.0, 6.0, 7.0, 7.5, 6.5, 51)
    patches(b, {BS}, [(0.9, "minecraft:packed_ice"), (0.63, CBS)], 3.5, 53)
    patches(b, {GBL}, [(0.82, "minecraft:blue_ice")], 3.0, 57)
    eaves_icicles(b, 0.22)
    snow_cover(b, 0.75)
    autoconnect(b)
    return b
