#!/usr/bin/env python3
"""Buildings of the Underfrost (Нижняя Стужа): templates and all their worldgen data.

Usage, from anywhere: python tools/underfrost_structures.py

Three structures, one template each, placed by frostescalation:underfrost_site (dry, even ground; see
UnderfrostSiteStructure.java):
  ice_fortress    a Nether fortress the cold took (underfrost_buildings.py): a buttressed courtyard wall with a
                  gatehouse, a four-storey keep with a spired turret, bridges on arched piers out to two watchtowers;
                  blaze spawners, nether wart beds, fortress loot, the chained blaze in its cell. Where blaze rods
                  and wart come from now the Nether is shut.
  frozen_bastion  a piglin bastion under ice (underfrost_buildings.py): ramparts with round corner bastions and a
                  pointed gate, a two-tier keep with sloping buttresses, the treasury frozen in blue ice on top.
  dragon_bones    the skeleton of a dragon half sunk into the soul valley.
Same template conventions as ruins_datagen.py: y=0 is the floor at ground level, air inside is explicit, everything
outside is structure void. Deterministic: fixed seeds.
"""
import math
import os

from ruins_datagen import AIR, NS, Build, autoconnect, dump, mc, write_template
from underfrost_buildings import FOUND, frozen_bastion, ice_fortress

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
    "ice_fortress": (ice_fortress, ["crystal_forest", "frozen_soul_valley", "nitrogen_wastes"], 21, 10, FOUND + 1, 50, 150, "buildings", 3,
                     "beard_thin",
                     [("minecraft:blaze", 10, 1, 2), (F("frost_skeleton"), 25, 1, 2), ("minecraft:stray", 8, 1, 2)]),
    "frozen_bastion": (frozen_bastion, ["frozen_soul_valley", "crystal_forest", "dragon_peaks"], 19, 10, FOUND + 1, 50, 170, "buildings", 2,
                       "beard_thin", [(F("frost_skeleton"), 30, 1, 3), ("minecraft:stray", 10, 1, 2)]),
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
        n = write_template(os.path.join(DATA, "structure", "underfrost", name + ".nbt"), b, getattr(b, "entities", ()))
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
    other_mods()


if __name__ == "__main__":
    main()
