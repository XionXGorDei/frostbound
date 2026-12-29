#!/usr/bin/env python3
"""Buildings of the Underfrost (Нижняя Стужа): templates and all their worldgen data.

Usage, from anywhere: python tools/underfrost_structures.py

Four structures, one template each, placed by frostescalation:underfrost_site (dry, even ground; see
UnderfrostSiteStructure.java):
  ice_fortress    a Nether fortress the cold took: blaze spawners, nether wart beds, fortress loot. Where blaze rods
                  and wart come from now the Nether is shut.
  frozen_bastion  a piglin bastion under ice, ramparts and a three-floor keep; bastion loot, treasure on top.
  cryo_station    a research station of the old world, half collapsed: dead capsules, a nitrogen tank that leaks
                  when broken, old machines, salvage.
  dragon_bones    the skeleton of a dragon half sunk into the soul valley.
Same template conventions as ruins_datagen.py: y=0 is the floor at ground level, air inside is explicit, everything
outside is structure void. Deterministic: fixed seeds.
"""
import math
import os

from ruins_datagen import AIR, ENCHANT_BOOK, NS, Build, autoconnect, chance_pool, dump, item, mc, write_template

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "mods", "frost-escalation", "src", "main", "resources", "data", NS)


def F(n):
    return f"{NS}:{n}"


def fe(n, **props):
    return mc(F(n), **props)


SPAWNER = "minecraft:spawner"


def spawner(b, x, y, z, entity):
    b.set(x, y, z, SPAWNER, {"id": "minecraft:mob_spawner", "SpawnData": {"entity": {"id": entity}}, "Delay": 20,
                             "MinSpawnDelay": 200, "MaxSpawnDelay": 800, "SpawnCount": 4, "MaxNearbyEntities": 6,
                             "RequiredPlayerRange": 16, "SpawnRange": 4})


def chest(b, x, y, z, facing, table):
    b.set(x, y, z, mc("chest", facing=facing), {"LootTable": table})


def barrel(b, x, y, z, table, facing="up"):
    b.set(x, y, z, mc("barrel", facing=facing), {"LootTable": table})


def icicles(b, n, x0, z0, x1, z1, ceiling):
    """Icicles hanging from the ceiling layer `ceiling` where it is solid and the space under it is free."""
    for _ in range(n * 5):
        if n <= 0:
            break
        x, z = b.rng.randint(x0, x1), b.rng.randint(z0, z1)
        if b.get(x, ceiling, z) in (None, AIR) or "slab" in (b.get(x, ceiling, z) or "") or b.get(x, ceiling - 1, z) != AIR:
            continue
        if b.chance(0.4) and b.get(x, ceiling - 2, z) == AIR:
            b.set(x, ceiling - 1, z, fe("icicle", part="base"))
            b.set(x, ceiling - 2, z, fe("icicle", part="tip"))
        else:
            b.set(x, ceiling - 1, z, fe("icicle", part="tip"))
        n -= 1


def frost(b, solid, ice=0.12, blue=0.03):
    """The cold got into the walls: some blocks of `solid` (a set of block names) turned to packed or blue ice."""
    for pos, (s, nbt) in list(b.cells.items()):
        if nbt is None and s.split("[")[0] in solid:
            r = b.rng.random()
            if r < blue:
                b.cells[pos] = ("minecraft:blue_ice", None)
            elif r < blue + ice:
                b.cells[pos] = ("minecraft:packed_ice", None)


def snow_on_top(b, p=0.5):
    """Snow layers on roofs and wall tops that are open to the sky."""
    for x in range(b.sx):
        for z in range(b.sz):
            for y in range(b.sy - 2, -1, -1):
                s = b.get(x, y, z)
                if s in (None, AIR):
                    continue
                n = s.split("[")[0]
                if b.get(x, y + 1, z) is None and ("slab" not in n and "stairs" not in n and "fence" not in n and "pane" not in n
                                                   and "icicle" not in n and "ice" not in n and n != SPAWNER) and b.chance(p):
                    b.set(x, y + 1, z, mc("snow", layers=b.rng.choice([1, 1, 2])))
                break


def glacier(b, cx, cy, cz, r, squash=0.7):
    """A tongue of old glacier pushed into the building: an ellipsoid of packed and blue ice."""
    for x in range(int(cx - r) - 1, int(cx + r) + 2):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for z in range(int(cz - r) - 1, int(cz + r) + 2):
                if math.hypot(x - cx, (y - cy) / squash, z - cz) <= r + b.rng.uniform(-0.6, 0.3) and y >= 0:
                    b.set(x, y, z, "minecraft:blue_ice" if b.chance(0.18) else "minecraft:packed_ice")


# ------------------------------------------------------------------ ice fortress
NB = "minecraft:nether_bricks"
NB_SOLID = {NB, "minecraft:cracked_nether_bricks", "minecraft:chiseled_nether_bricks"}


def nether_brick(b):
    r = b.rng.random()
    return "minecraft:cracked_nether_bricks" if r < 0.15 else NB


def ice_fortress():
    b = Build(27, 15, 27, 7101)
    S = 27
    # courtyard: the old floor, cracked, with soul soil where the bricks are gone
    for x in range(S):
        for z in range(S):
            b.set(x, 0, z, nether_brick(b) if b.chance(0.8) else "minecraft:soul_soil")
    # curtain wall with fence tops, gates north and south
    for x in range(S):
        for z in range(S):
            if x in (0, S - 1) or z in (0, S - 1):
                for y in range(0, 4):
                    b.set(x, y, z, nether_brick(b))
                if (x + z) % 2 == 0:
                    b.set(x, 4, z, "minecraft:nether_brick_fence")
    for z in (0, S - 1):
        b.air(12, 1, z, 14, 4, z)
    # corner towers NW and SE
    for (tx, tz) in ((0, 0), (S - 5, S - 5)):
        b.fill(tx, 0, tz, tx + 4, 0, tz + 4, NB)
        b.walls(tx, tz, tx + 4, tz + 4, 1, 10, NB)
        b.air(tx + 1, 1, tz + 1, tx + 3, 10, tz + 3)
        b.fill(tx, 11, tz, tx + 4, 11, tz + 4, NB)
        for x in range(tx, tx + 5):
            for z in range(tz, tz + 5):
                if (x in (tx, tx + 4) or z in (tz, tz + 4)) and (x + z) % 2 == 0:
                    b.set(x, 12, z, NB)
        for y in (4, 7):
            b.set(tx + 2, y, tz, "minecraft:nether_brick_fence")
            b.set(tx + 2, y, tz + 4, "minecraft:nether_brick_fence")
            b.set(tx, y, tz + 2, "minecraft:nether_brick_fence")
            b.set(tx + 4, y, tz + 2, "minecraft:nether_brick_fence")
    # doors into the towers from the courtyard
    b.air(4, 1, 2, 4, 2, 2)
    b.air(S - 5, 1, S - 3, S - 5, 2, S - 3)
    spawner(b, S - 3, 1, S - 3, "minecraft:blaze")
    chest(b, 1, 1, 1, "south", "minecraft:chests/nether_bridge")
    # keep: 11x11, the fortress's heart, a blaze spawner on a dais
    k0, k1 = 8, 18
    b.fill(k0, 0, k0, k1, 0, k1, NB)
    for y in range(1, 9):
        for x in range(k0, k1 + 1):
            for z in range(k0, k1 + 1):
                if x in (k0, k1) or z in (k0, k1):
                    b.set(x, y, z, nether_brick(b))
                else:
                    b.set(x, y, z, AIR)
    for (px, pz) in ((k0, k0), (k1, k0), (k0, k1), (k1, k1)):
        for y in range(1, 10):
            b.set(px, y, pz, "minecraft:chiseled_nether_bricks" if y % 4 == 0 else NB)
    b.fill(k0, 9, k0, k1, 9, k1, NB)
    for x in range(k0, k1 + 1):
        for z in range(k0, k1 + 1):
            if (x in (k0, k1) or z in (k0, k1)) and (x + z) % 2 == 1:
                b.set(x, 10, z, "minecraft:nether_brick_fence")
    for y in range(1, 4):
        for x in range(12, 15):
            b.set(x, y, k1, AIR)
            b.set(x, y, k0, AIR)
    b.set(12, 3, k1, mc("nether_brick_stairs", facing="east", half="top"))
    b.set(14, 3, k1, mc("nether_brick_stairs", facing="west", half="top"))
    for wx in (11, 15):
        for y in (4, 5):
            b.set(wx, y, k0, "minecraft:nether_brick_fence")
            b.set(wx, y, k1, "minecraft:nether_brick_fence")
            b.set(k0, y, wx, "minecraft:nether_brick_fence")
            b.set(k1, y, wx, "minecraft:nether_brick_fence")
    # the dais
    for x in range(12, 15):
        for z in range(12, 15):
            b.set(x, 1, z, NB)
    for i in range(12, 15):
        b.set(i, 1, 11, mc("nether_brick_stairs", facing="south"))
        b.set(i, 1, 15, mc("nether_brick_stairs", facing="north"))
        b.set(11, 1, i, mc("nether_brick_stairs", facing="east"))
        b.set(15, 1, i, mc("nether_brick_stairs", facing="west"))
    spawner(b, 13, 2, 13, "minecraft:blaze")
    chest(b, k0 + 1, 1, k0 + 1, "south", "minecraft:chests/nether_bridge")
    chest(b, k1 - 1, 1, k0 + 1, "south", "minecraft:chests/nether_bridge")
    icicles(b, 9, k0 + 1, k0 + 1, k1 - 1, k1 - 1, 9)
    # nether wart beds east and west of the keep, kept alive in soul sand
    for (x0, x1) in ((2, 6), (20, 24)):
        for x in range(x0, x1 + 1):
            for z in range(9, 18):
                edge = x in (x0, x1) or z in (9, 17)
                b.set(x, 0, z, NB if edge else "minecraft:soul_sand")
                if edge:
                    b.set(x, 1, z, mc("nether_brick_slab", type="bottom") if b.chance(0.8) else AIR)
                else:
                    b.set(x, 1, z, mc("nether_wart", age=b.rng.choice([1, 2, 3, 3])) if b.chance(0.8) else AIR)
    # the glacier that pushed through the north-west of the curtain wall
    glacier(b, 2.5, 2.0, 12.5, 4.2)
    frost(b, NB_SOLID, ice=0.1, blue=0.025)
    snow_on_top(b, 0.55)
    autoconnect(b)
    return b


# ------------------------------------------------------------------ frozen bastion
BS = "minecraft:polished_blackstone_bricks"
BS_SOLID = {BS, "minecraft:cracked_polished_blackstone_bricks", "minecraft:blackstone", "minecraft:polished_blackstone",
            "minecraft:gilded_blackstone"}


def blackstone(b):
    r = b.rng.random()
    if r < 0.03:
        return "minecraft:gilded_blackstone"
    if r < 0.2:
        return "minecraft:cracked_polished_blackstone_bricks"
    if r < 0.38:
        return "minecraft:blackstone"
    return BS


def frozen_bastion():
    b = Build(23, 21, 23, 7202)
    S = 23
    for x in range(S):
        for z in range(S):
            b.set(x, 0, z, "minecraft:polished_blackstone" if b.chance(0.7) else "minecraft:basalt[axis=y]")
    # ramparts, two blocks thick, crenellated; gate in the south
    for x in range(S):
        for z in range(S):
            ring = min(x, z, S - 1 - x, S - 1 - z)
            if ring <= 1:
                for y in range(1, 7):
                    b.set(x, y, z, blackstone(b))
                if ring == 0 and (x + z) % 2 == 0:
                    b.set(x, 7, z, blackstone(b))
    b.air(10, 1, S - 2, 12, 4, S - 1)
    b.set(10, 4, S - 1, mc("polished_blackstone_brick_stairs", facing="east", half="top"))
    b.set(12, 4, S - 1, mc("polished_blackstone_brick_stairs", facing="west", half="top"))
    for (px, pz) in ((0, 0), (S - 1, 0), (0, S - 1), (S - 1, S - 1)):
        for y in range(0, 9):
            b.set(px, y, pz, "minecraft:basalt[axis=y]")
    # frozen piglin heads on the ramparts
    for (hx, hz, rot) in ((5, 0, 8), (17, 0, 8), (0, 11, 4), (S - 1, 11, 12)):
        b.set(hx, 7, hz, mc("piglin_head", rotation=rot))
    # the keep: ground hall, guard floor, treasury on top
    k0, k1 = 6, 16
    for y in range(0, 18):
        for x in range(k0, k1 + 1):
            for z in range(k0, k1 + 1):
                wall = x in (k0, k1) or z in (k0, k1)
                if y in (0, 6, 12):
                    b.set(x, y, z, BS if wall or y == 0 else "minecraft:polished_blackstone")
                elif wall:
                    b.set(x, y, z, blackstone(b))
                else:
                    b.set(x, y, z, AIR)
    b.fill(k0, 18, k0, k1, 18, k1, BS)
    for x in range(k0, k1 + 1):
        for z in range(k0, k1 + 1):
            if (x in (k0, k1) or z in (k0, k1)) and (x + z) % 2 == 0:
                b.set(x, 19, z, blackstone(b))
    # door and windows
    b.air(10, 1, k1, 12, 3, k1)
    for y in (8, 14):
        for w in (9, 13):
            b.set(w, y, k0, "minecraft:chain[axis=y]")
            b.set(w, y, k1, "minecraft:chain[axis=y]")
            b.set(k0, y, w, "minecraft:chain[axis=y]")
            b.set(k1, y, w, "minecraft:chain[axis=y]")
    # ladder up the north-east inside corner through holes in the floors
    for y in range(1, 18):
        b.set(k1 - 1, y, k0 + 1, mc("ladder", facing="south"))
    # ground hall: bridge chest, soul lanterns
    chest(b, k0 + 1, 1, k1 - 1, "east", "minecraft:chests/bastion_bridge")
    for (lx, lz) in ((9, 9), (13, 13)):
        b.set(lx, 5, lz, "minecraft:chain[axis=y]")
        b.set(lx, 4, lz, mc("soul_lantern", hanging=True))
    # guard floor: a frost skeleton spawner and the bastion's stores
    spawner(b, 11, 7, 11, F("frost_skeleton"))
    chest(b, k0 + 1, 7, k0 + 1, "south", "minecraft:chests/bastion_other")
    chest(b, k1 - 1, 7, k1 - 1, "north", "minecraft:chests/bastion_other")
    icicles(b, 5, k0 + 1, k0 + 1, k1 - 1, k1 - 1, 12)
    # treasury: gold plinth, the treasure chest on it
    for x in range(10, 13):
        for z in range(10, 13):
            b.set(x, 13, z, "minecraft:gold_block" if (x, z) == (11, 11) else "minecraft:gilded_blackstone")
    chest(b, 11, 14, 11, "south", "minecraft:chests/bastion_treasure")
    for (cx, cz) in ((9, 9), (13, 9), (9, 13), (13, 13)):
        b.set(cx, 13, cz, "minecraft:crying_obsidian")
    icicles(b, 6, k0 + 1, k0 + 1, k1 - 1, k1 - 1, 18)
    # ice has taken the north-east of the ramparts
    glacier(b, 19.5, 3.0, 3.5, 4.5)
    frost(b, BS_SOLID, ice=0.08, blue=0.02)
    snow_on_top(b, 0.5)
    autoconnect(b)
    return b


# ------------------------------------------------------------------ cryo station of the old world
CONCRETE = "minecraft:light_gray_concrete"
STATION_SOLID = {CONCRETE, "minecraft:smooth_stone", "minecraft:waxed_weathered_cut_copper"}


def cryo_station():
    b = Build(17, 9, 13, 7303)
    X, Z = 16, 12
    b.fill(0, 0, 0, X, 0, Z, "minecraft:smooth_stone")
    for y in range(1, 6):
        for x in range(X + 1):
            for z in range(Z + 1):
                if x in (0, X) or z in (0, Z):
                    b.set(x, y, z, "minecraft:waxed_weathered_cut_copper" if y == 1 else CONCRETE)
                else:
                    b.set(x, y, z, AIR)
    b.fill(0, 6, 0, X, 6, Z, "minecraft:smooth_stone_slab[type=bottom]")
    # windows, half of them broken
    for x in (3, 4, 8, 12, 13):
        for z in (0, Z):
            b.set(x, 3, z, "minecraft:glass_pane" if b.chance(0.5) else AIR)
    for z in (4, 8):
        b.set(0, 3, z, "minecraft:glass_pane" if b.chance(0.5) else AIR)
    # the door: an airlock gap on the south side
    b.air(7, 1, Z, 9, 3, Z)
    # three capsules along the north wall: copper corners, glass, a frozen sleeper inside
    for cx in (3, 7, 11):
        for dx in (-1, 1):
            for dz in (1, 3):
                for y in (1, 2, 3):
                    b.set(cx + dx, y, dz, "minecraft:waxed_oxidized_cut_copper")
        for y in (1, 2, 3):
            b.set(cx, y, 3, "minecraft:glass_pane" if b.chance(0.7) else AIR)
            b.set(cx - 1, y, 2, "minecraft:glass_pane")
            b.set(cx + 1, y, 2, "minecraft:glass_pane")
        b.set(cx, 1, 2, mc("skeleton_skull", rotation=0) if b.chance(0.7) else "minecraft:bone_block[axis=y]")
        b.set(cx, 2, 2, "minecraft:ice")
        b.set(cx, 3, 2, "minecraft:ice" if b.chance(0.6) else AIR)
        b.set(cx, 4, 2, "minecraft:waxed_oxidized_cut_copper_slab[type=bottom]")
        b.set(cx, 4, 3, "minecraft:lightning_rod[facing=south]")
    # the nitrogen tank in the south-east corner: copper shell, nitrogen inside, leaks when broken
    for y in range(1, 5):
        for x in range(12, 15):
            for z in range(7, 10):
                inner = (x, z) == (13, 8)
                b.set(x, y, z, fe("liquid_nitrogen") if inner else "minecraft:waxed_exposed_copper")
    b.set(13, 5, 8, "minecraft:waxed_exposed_cut_copper")
    for x in range(8, 12):
        b.set(x, 4, 8, "minecraft:lightning_rod[facing=east]")
    # machines along the west wall, pipes and chains
    for z in (5, 6, 7, 8):
        b.set(1, 1, z, fe("dead_machine", facing="east") if z % 2 else fe("broken_plating"))
        b.set(1, 2, z, "minecraft:lightning_rod[facing=up]" if z % 2 else AIR)
    b.set(1, 1, 9, mc("powder_snow_cauldron", level=3))
    b.set(1, 1, 10, "minecraft:cauldron")
    b.set(4, 5, 6, "minecraft:chain[axis=y]")
    b.set(4, 4, 6, "minecraft:redstone_lamp[lit=false]")
    b.set(10, 5, 6, "minecraft:chain[axis=y]")
    b.set(10, 4, 6, "minecraft:redstone_lamp[lit=false]")
    # the station's stores
    barrel(b, 15, 1, 1, F("underfrost/cryo_station"), "west")
    barrel(b, 15, 1, 11, F("underfrost/cryo_station"), "west")
    chest(b, 6, 1, 11, "north", F("underfrost/cryo_station_lab"))
    b.set(5, 1, 11, fe("pipe_debris"))
    b.set(15, 1, 5, fe("dead_machine", facing="west"))
    # the roof gave way over the east end: rubble and snow came in
    for x in range(9, X):
        for z in range(1, Z):
            if math.hypot(x - 12.5, (z - 6) * 1.4) < 4.2 + b.rng.uniform(-0.8, 0.8):
                b.set(x, 6, z, AIR)
                if b.get(x, 1, z) == AIR and b.chance(0.5):
                    b.set(x, 1, z, mc("snow", layers=b.rng.choice([1, 2, 3])))
    for x in range(X + 1):
        for z in range(Z + 1):
            if (x in (0, X) or z in (0, Z)) and x > 9 and b.chance(0.35):
                b.set(x, 5, z, AIR)
    icicles(b, 6, 1, 1, 8, Z - 1, 6)
    frost(b, STATION_SOLID, ice=0.06, blue=0.0)
    snow_on_top(b, 0.6)
    autoconnect(b)
    return b


# ------------------------------------------------------------------ dragon bones
def bone(axis):
    return f"minecraft:bone_block[axis={axis}]"


def line(b, p0, p1, axis=None):
    """A row of bone blocks from p0 to p1 (inclusive), axis taken from the main direction."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    n = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)
    d = max((abs(x1 - x0), "x"), (abs(y1 - y0), "y"), (abs(z1 - z0), "z"))[1]
    for i in range(n + 1):
        t = i / n
        b.set(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), round(z0 + (z1 - z0) * t), bone(axis or d))


def dragon_bones():
    b = Build(34, 11, 19, 7404)
    mid = 9
    # spine: tail low on the left, back arched, neck rising to the skull on the right
    spine = []
    for x in range(1, 29):
        y = 2 + round(2.6 * math.sin(math.pi * min(1.0, (x - 1) / 22)))
        if x > 22:
            y = 3 + (x - 22) // 2
        spine.append((x, y))
        b.set(x, y, mid, bone("x"))
    # ribs: arches down to the ground on both sides over the chest
    for x in range(8, 20, 2):
        y_top = dict(spine)[x]
        r = 3.0 + 1.6 * math.sin(math.pi * (x - 8) / 12)
        for s in (-1, 1):
            if b.chance(0.12):
                continue
            prev = None
            for k in range(0, 11):
                t = k / 10 * math.pi * 0.62
                z = mid + s * round(r * math.sin(t) * 1.25)
                y = round(y_top - r * (1 - math.cos(t)) * 1.1)
                if y < 0:
                    break
                if prev != (z, y):
                    b.set(x, y, z, bone("z" if abs(math.sin(t)) > 0.7 else "y"))
                prev = (z, y)
    # legs: two pairs folded under the body
    for (lx, ly) in ((10, 3), (18, 4)):
        for s in (-1, 1):
            line(b, (lx, ly, mid + s * 2), (lx - 2, 1, mid + s * 4))
            line(b, (lx - 2, 1, mid + s * 4), (lx + 1, 0, mid + s * 5))
    # one wing spread on the ground: long finger bones fanning out from the shoulder
    sx, sy = 19, dict(spine)[19]
    line(b, (sx, sy, mid + 1), (sx - 1, 2, mid + 5))
    for (ex, ez) in ((9, 17), (13, 18), (18, 18), (23, 17)):
        line(b, (sx - 1, 2, mid + 5), (ex, 1, ez))
    # the other wing broken off: a few bones lying about
    line(b, (17, 1, mid - 5), (11, 0, mid - 7))
    line(b, (21, 1, mid - 6), (24, 0, mid - 8))
    # skull: long snout, sockets, jaw on the ground, horns swept back
    hx, hy = 28, dict(spine)[28]
    for x in range(hx, hx + 5):
        for y in range(hy - 1, hy + 2):
            for z in range(mid - 1, mid + 2):
                if x >= hx + 3 and y == hy + 1:
                    continue
                b.set(x, y, z, bone("x"))
    b.set(hx + 1, hy, mid - 1, AIR)
    b.set(hx + 1, hy, mid + 1, AIR)
    for x in range(hx, hx + 5):
        b.set(x, max(0, hy - 3), mid, bone("x"))
        b.set(x, max(0, hy - 3), mid + (1 if x % 2 else -1), bone("x"))
    for s in (-1, 1):
        line(b, (hx, hy + 1, mid + s), (hx - 3, hy + 3, mid + s * 2))
    # the soul soil the dragon lies in
    for x in range(b.sx):
        for z in range(b.sz):
            if b.get(x, 0, z) is None and math.hypot((x - 15) / 15.0, (z - mid) / 8.5) < 1.0 and b.chance(0.6):
                b.set(x, 0, z, "minecraft:soul_soil" if b.chance(0.75) else "minecraft:soul_sand")
    return b


# ------------------------------------------------------------------ data
STRUCTURES = {
    # name: (builder, biomes, footprint, max_slope, sink, min_y, max_y, set, weight, adaptation, spawns)
    "ice_fortress": (ice_fortress, ["crystal_forest", "frozen_soul_valley", "nitrogen_wastes"], 13, 8, 1, 50, 150, "buildings", 3,
                     "beard_thin",
                     [("minecraft:blaze", 10, 1, 2), (F("frost_skeleton"), 25, 1, 2), ("minecraft:stray", 8, 1, 2)]),
    "frozen_bastion": (frozen_bastion, ["frozen_soul_valley", "crystal_forest", "dragon_peaks"], 11, 9, 1, 50, 170, "buildings", 2,
                       "beard_thin", [(F("frost_skeleton"), 30, 1, 3), ("minecraft:stray", 10, 1, 2)]),
    "cryo_station": (cryo_station, ["nitrogen_wastes", "crystal_forest", "frozen_soul_valley"], 8, 5, 1, 50, 140, "buildings", 4,
                     "beard_thin", None),
    "dragon_bones": (dragon_bones, ["frozen_soul_valley"], 12, 6, 2, 50, 130, "dragon_bones", 1, "none", None),
}
# One grid for the buildings: a cell holds one of them (if the weighted pick does not fit there, the game tries the others),
# so they never stand on top of each other. The bones keep a few chunks away from them.
SETS = {
    "buildings": {"type": "minecraft:random_spread", "spacing": 12, "separation": 4, "salt": 1408117731},
    "dragon_bones": {"type": "minecraft:random_spread", "spacing": 10, "separation": 3, "salt": 1408117734,
                     "exclusion_zone": {"other_set": F("underfrost/buildings"), "chunk_count": 3}},
}


def worldgen():
    members = {}
    for name, (build, biomes, footprint, slope, sink, lo, hi, set_name, weight, adaptation, spawns) in STRUCTURES.items():
        b = build()
        n = write_template(os.path.join(DATA, "structure", "underfrost", name + ".nbt"), b)
        print(f"{name}: {b.sx}x{b.sy}x{b.sz}, {n} blocks")
        dump(os.path.join(DATA, "tags", "worldgen", "biome", "has_structure", "underfrost_" + name + ".json"),
             {"values": [F(x) for x in biomes]})
        dump(os.path.join(DATA, "worldgen", "template_pool", "underfrost", name + ".json"), {
            "fallback": "minecraft:empty",
            "elements": [{"weight": 1, "element": {"element_type": "minecraft:single_pool_element",
                                                   "location": F("underfrost/" + name), "processors": "minecraft:empty",
                                                   "projection": "rigid"}}]})
        structure = {"type": F("underfrost_site"), "biomes": f"#{NS}:has_structure/underfrost_{name}", "step": "surface_structures",
                     "terrain_adaptation": adaptation, "spawn_overrides": {}, "start_pool": F("underfrost/" + name),
                     "footprint": footprint, "max_slope": slope, "min_y": lo, "max_y": hi, "sink": sink}
        if spawns:
            structure["spawn_overrides"] = {"monster": {"bounding_box": "piece", "spawns": [
                {"type": t, "weight": w, "minCount": a, "maxCount": c} for (t, w, a, c) in spawns]}}
        dump(os.path.join(DATA, "worldgen", "structure", "underfrost", name + ".json"), structure)
        members.setdefault(set_name, []).append({"structure": F("underfrost/" + name), "weight": weight})
    for set_name, placement in SETS.items():
        dump(os.path.join(DATA, "worldgen", "structure_set", "underfrost", set_name + ".json"),
             {"structures": members[set_name], "placement": placement})


def loot():
    L = os.path.join(DATA, "loot_table", "underfrost")
    dump(os.path.join(L, "cryo_station.json"), {"type": "minecraft:chest", "random_sequence": F("underfrost/cryo_station"), "pools": [
        chance_pool(0.9, item(F("scrap_metal"), count=(3, 8))),
        chance_pool(0.6, item(F("copper_wire"), count=(1, 3)), item(F("rusty_gear"), count=(1, 2))),
        chance_pool(0.5, item("copper_ingot", count=(2, 6)), item("iron_ingot", count=(1, 4))),
        chance_pool(0.45, item("redstone", count=(3, 9)), item("quartz", count=(2, 6))),
        chance_pool(0.3, item("glass_bottle", count=(1, 3)), item("glowstone_dust", count=(2, 5))),
        chance_pool(0.25, item(F("insulated_bucket"))),
        chance_pool(0.12, item(F("frost_shard"), count=(1, 2))),
    ]})
    dump(os.path.join(L, "cryo_station_lab.json"), {"type": "minecraft:chest", "random_sequence": F("underfrost/cryo_station_lab"), "pools": [
        chance_pool(1.0, item("paper", 3, (2, 6)), item("book", 2, (1, 2)), item("ink_sac", 1, (1, 3))),
        chance_pool(0.6, item("book", functions=ENCHANT_BOOK)),
        chance_pool(0.5, item("ender_pearl", count=(1, 2)), item("experience_bottle", count=(2, 5))),
        chance_pool(0.4, item("diamond", count=(1, 2)), item("gold_ingot", count=(2, 4))),
        chance_pool(0.35, item(F("liquid_nitrogen_bucket"))),
        chance_pool(0.3, item(F("frost_shard"), count=(1, 3))),
        chance_pool(0.15, item("netherite_scrap")),
    ]})


# ------------------------------------------------------------------ other mods' bosses in the Underfrost
def other_mods():
    """Cataclysm's Nether arenas and Mowzie's Frostmaw, moved into the Underfrost.

    Both Cataclysm arenas stand at fixed heights (the burning arena from y=21 about 76 blocks up, the soul blacksmith at
    y=64), so only the dragon peaks, where the ground is above y=100, bury them as in the Nether; anywhere lower they
    would stick out of the ground. Their sets are 80 and 60 chunks apart, far too sparse for a 1:8 world; ours are
    closer (needs ordering AFTER cataclysm, see neoforge.mods.toml). Frostmaw also needs its biome whitelist in
    pack/config/mowziesmobs-common.toml."""
    root = os.path.dirname(DATA)
    only = lambda mod: {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": mod}]}
    tags = os.path.join(root, "cataclysm", "tags", "worldgen", "biome", "has_structure")
    dump(os.path.join(tags, "burning_arena_biomes.json"), {"values": [F("dragon_peaks")]})
    dump(os.path.join(tags, "soul_black_smith_biomes.json"), {"values": [F("dragon_peaks")]})
    sets = os.path.join(root, "cataclysm", "worldgen", "structure_set")
    for name, salt, spacing, separation in (("burning_arena", 9123456789, 28, 14), ("soul_black_smith", 1984567320, 24, 12)):
        dump(os.path.join(sets, name + ".json"), {**only("cataclysm"), "structures": [{"structure": "cataclysm:" + name, "weight": 1}],
             "placement": {"type": "cataclysm:cataclysm_random_spread", "salt": salt, "spacing": spacing, "separation": separation,
                           "super_exclusion_zone": {"chunk_count": 10, "other_set": f"#cataclysm:{name}_avoid"}}})
    dump(os.path.join(root, "mowziesmobs", "tags", "worldgen", "biome", "has_structure", "has_mowzie_structure.json"),
         {"values": [F("crystal_forest"), F("frozen_soul_valley")]})


def main():
    # what may not grow into the buildings (UnderfrostSiteStructure.cleared)
    dump(os.path.join(DATA, "tags", "worldgen", "feature", "kept_out_of_underfrost_buildings.json"), {"values": [
        "minecraft:block_column", "minecraft:random_patch", "minecraft:ice_spike", "minecraft:forest_rock",
        "minecraft:spring_feature", "minecraft:geode", "minecraft:disk"]})
    worldgen()
    loot()
    other_mods()


if __name__ == "__main__":
    main()
