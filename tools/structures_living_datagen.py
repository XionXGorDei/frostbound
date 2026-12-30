"""Living winter villages: templates, pools with limits, placement instead of the vanilla villages, loot.

Usage, from the repo root: python tools/structures_living_datagen.py [another folder for everything, to try things out]
Without a folder it writes to the resources of the mod, and to pack/kubejs/data what other mods' structures have to know.
The kit is structures_living.py, the huts of each style are in structures_living_<style>.py, what stands between them in structures_living_yards.py.
Dead villages, the fort and the manor belong to structures_datagen.py.

A few people who live through a winter that does not end: what they have they need themselves. So a village is a handful of huts around one fire,
a hut is a room that this fire can warm, and nobody gets rich by robbing them."""
import functools
import json
import os
import sys
import zipfile
from collections import Counter

import structures_living_nomads as nomads
import structures_living_settler as settler
import structures_living_taiga as taiga
import structures_living_tundra as tundra
import structures_living_yards as yards
from ruins_datagen import F, FOREST, NS, PLAINS, TAIGA, dump, item, ru, write_template
from structures_datagen import MC_JAR, PACK_DATA, RES, vanilla

OUT = os.path.abspath(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else RES
DATA = f"{OUT}/data/{NS}"
VANILLA = f"{OUT}/data/minecraft"
PACK = PACK_DATA if OUT == RES else f"{OUT}/kubejs"

# trails that leave the yard, how often it appears, how many huts it has, how far it may spread, how level the ground has to be (over so many blocks
# around the yard, later for every hut) and what its trails lead to: {kind: (at least, at most)}
SIZES = {
    "hamlet": dict(arms="nes", weight=4, homes=(2, 3), reach=48, radius=14, slope=6, trails=dict(hut=(0, 3), bend=(0, 2), plot=(0, 1))),
    "village": dict(arms="nesw", weight=4, homes=(4, 6), reach=48, radius=18, slope=8, trails=dict(two=(1, 3), hut=(0, 3), bend=(0, 2), plot=(1, 1))),
}
ROOMY = {"pair": "village"}  # huts that only one size has
# open land, where the north, the herders and the settlers all have their villages
OPEN = PLAINS + ["frostescalation:tundra"] + ru("tundra", "shrubland", "highland_fields")
WASTES = ["frostescalation:frozen_wastes", "frostescalation:frozen_mesa"]
STYLES = {  # a village keeps one look, that is one palette of its style
    "taiga": dict(weight=4, module=taiga, biomes=TAIGA + FOREST + ["minecraft:meadow", "minecraft:grove", "frostescalation:siberian_taiga"] + ru(
        "frozen_pine_taiga", "cold_boreal_taiga", "pine_taiga", "boreal_taiga", "old_growth_boreal_taiga", "old_growth_golden_boreal_taiga", "redwoods",
        "sparse_redwoods", "maple_forest", "autumnal_maple_forest", "silver_birch_forest", "willow_forest", "old_growth_forest", "blackwood_taiga")),
    "tundra": dict(weight=3, module=tundra, biomes=OPEN + ["minecraft:ice_spikes"]),
    "nomads": dict(weight=2, module=nomads, biomes=OPEN + WASTES + ["minecraft:ice_spikes"]),
    "settler": dict(weight=3, module=settler, biomes=OPEN + WASTES + FOREST + [
        "minecraft:windswept_hills", "minecraft:windswept_gravelly_hills", "minecraft:windswept_forest"]),
}
NOTHING = {"weight": 5, "element": {"element_type": "minecraft:empty_pool_element"}}


def element(weight, template, kind=None, projection="rigid", wear=None, **limits):
    e = {"element_type": f"{NS}:limited" if kind else "minecraft:single_pool_element", "location": F(f"living/{template}"),
         "processors": F(f"living/{wear}") if wear else "minecraft:empty", "projection": projection}
    if kind:
        e.update(kind=kind, **limits)
    return {"weight": weight, "element": e}


def pool(path, elements, fallback=None):
    dump(f"{DATA}/worldgen/template_pool/living/{path}.json",
         {"fallback": F(f"living/{fallback}") if fallback else "minecraft:empty", "elements": elements})


@functools.cache
def blocks():
    """All blocks of the game and of the mod. Any other name would load as air, without a word."""
    with zipfile.ZipFile(MC_JAR) as z:
        game = [n for n in z.namelist() if n.startswith("assets/minecraft/blockstates/")]
    return {f"minecraft:{os.path.basename(n)[:-5]}" for n in game} | {f"{NS}:{n[:-5]}" for n in os.listdir(f"{RES}/assets/{NS}/blockstates")}


def write(path, b):
    for name in {s.split("[")[0] for s, _ in b.cells.values()}:
        if name.startswith(("minecraft:", f"{NS}:")) and name not in blocks():
            raise ValueError(f"{path}: no block is called {name}")
    n = write_template(f"{DATA}/structure/living/{path}.nbt", b, b.entities())
    people = sum(m[3] == "villager" for m in b.mobs)
    print(f"{path:<34} {b.sx:>2}x{b.sz:<2} {b.sy:>2} high {n:>5} blocks {people} people")
    return b


def look(at, p, homes):
    """Everything villages of one look are made of; `at` is <style>/<look>."""
    sunk = {name: write(f"{at}/{name}", build(p)).depth for name, (_, _, build) in homes.items()}
    variants = Counter(shape for shape, _, _ in homes.values())
    for kind, (_, builders) in yards.TRAIL.items():
        for i, build in enumerate(builders):
            write(f"{at}/trail/{kind}_{i}", build(p))
    write(f"{at}/trail/lost", yards.lost(p))
    pool(f"{at}/ends", [element(1, f"{at}/trail/lost", projection="terrain_matching", wear="trail")])
    for name, things, slope in (("plots", yards.PLOT, 4), ("roadside", yards.THINGS, 3)):
        pool(f"{at}/{name}", [
            element(w, f"{at}/{name}/{key}", key.split("_")[0], sunk=write(f"{at}/{name}/{key}", build(p)).depth, max_slope=slope)
            for key, (w, build) in yards.fitting(things, p).items()] + [NOTHING] * (name == "roadside"))
    for size, z in SIZES.items():
        places = yards.fitting(yards.YARDS, p)
        for key, build in places.items():
            write(f"{at}/yard/{key}_{size}", build(p, z["arms"]))
        pool(f"{at}/yards_{size}", [element(1, f"{at}/yard/{key}_{size}") for key in places])
        trails = []
        for kind, (least, most) in z["trails"].items():
            weight, builders = yards.TRAIL[kind]
            trails += [element(6 * weight // len(builders), f"{at}/trail/{kind}_{i}", f"trail_{kind}", "terrain_matching", "trail", min=least, max=most,
                               max_slope=6) for i in range(len(builders))]
        pool(f"{at}/trails_{size}", trails, f"{at}/ends")
        pool(f"{at}/lots_{size}", [
            element(24 // variants[shape], f"{at}/{name}", shape, sunk=sunk[name], max_rise=z["slope"], max_slope=4,
                    limits={"home": z["homes"][1], f"trade_{trade or 'none'}": 1 if trade else 2})
            for name, (shape, trade, _) in homes.items() if ROOMY.get(shape, size) == size], f"{at}/plots")


def style(name, s):
    looks = s["module"].PALETTES
    for key, p in looks.items():
        look(f"{name}/{key}", p, s["module"].HOMES)
    for size, z in SIZES.items():
        start = F(f"living/{name}/{next(iter(looks))}/yards_{size}")
        parts = ((start, f"yards_{size}"), (yards.TRAILS, f"trails_{size}"), (yards.LOTS, f"lots_{size}"), (yards.PLOTS, "plots"),
                 (yards.ROADSIDE, "roadside"))
        dump(f"{DATA}/worldgen/structure/{name}_{size}.json", {
            # after the ores, the gravel and the springs: they take stone for stone, be it in the wall of a hut. Trees and snow come later still
            "type": f"{NS}:settlement", "biomes": f"#{NS}:has_structure/{name}_village", "step": "vegetal_decoration", "terrain_adaptation": "beard_thin",
            # nobody would be left after a week if monsters came out of the snow between the huts
            "spawn_overrides": {"monster": {"bounding_box": "full", "spawns": []}},
            "start_pool": start, "size": 2, "max_distance_from_center": z["reach"], "radius": z["radius"], "max_slope": z["slope"], "max_wet": 3,
            "search": 32, "least": {"home": z["homes"][0]}, "pool_aliases": [{"type": "minecraft:random_group", "groups": [
                {"weight": 1, "data": [{"type": "minecraft:direct", "alias": alias, "target": F(f"living/{name}/{key}/{to}")} for alias, to in parts]}
                for key in looks]}]})
    dump(f"{DATA}/tags/worldgen/biome/has_structure/{name}_village.json", {"values": s["biomes"]})


def processors():
    """Where a trail crosses water there are planks. The other lists do nothing: saved pieces of the villages of mod 0.11 and 0.12 name them, and a
    piece without its list is an error in the log and no part of the village any more, so monsters would come up between its houses."""
    for old in ("house", "square", "street"):
        dump(f"{DATA}/worldgen/processor_list/living/{old}.json", {"processors": []})
    planks = {"Name": "minecraft:spruce_planks"}
    dump(f"{DATA}/worldgen/processor_list/living/trail.json", {"processors": [{"processor_type": "minecraft:rule", "rules": [
        {"input_predicate": {"predicate_type": "minecraft:block_match", "block": f"minecraft:{road}"}, "output_state": planks,
         "location_predicate": {"predicate_type": "minecraft:block_match", "block": f"minecraft:{there}"}}
        for road in ("dirt_path", "gravel", "coarse_dirt") for there in ("water", "ice")]}]})


def placement():
    """The vanilla villages give way: same set, so whatever keeps its distance to villages or looks for them still finds these."""
    names = [(f"{name}_{size}", s["weight"] * z["weight"]) for name, s in STYLES.items() for size, z in SIZES.items()]
    villages = vanilla("worldgen/structure_set/villages")
    villages["structures"] = [{"structure": F(n), "weight": w} for n, w in names]
    dump(f"{VANILLA}/worldgen/structure_set/villages.json", villages)
    dump(f"{VANILLA}/tags/worldgen/structure/village.json", {"values": [F(n) for n, _ in names]})
    # A meteorite falls when the houses stand already: its crater took half a village, one village in thirteen had one, and its last
    # step still copies blocks downwards 70 blocks away. Within these chunks around the grid of the villages none falls any more,
    # two of three are left.
    dump(f"{PACK}/ae2/worldgen/structure_set/meteorite.json", {
        "structures": [{"structure": "ae2:meteorite", "weight": 1}],
        "placement": {"type": "minecraft:random_spread", "spacing": 32, "separation": 8, "salt": 124895654,
                      "exclusion_zone": {"other_set": "minecraft:villages", "chunk_count": 10}}})


def footing():
    """Dangers that path finding does not see. Mobs take powder snow for firm ground, sink and freeze: a drift beside a village cost it three of its
    22 people a day. And a berry bush buried by Snow! Real Magic still pricks, but looks like plain snow: two of ten people died in one such thicket."""
    dump(f"{VANILLA}/tags/entity_type/powder_snow_walkable_mobs.json", {"values": [f"minecraft:{m}" for m in (
        "villager", "wandering_trader", "trader_llama", "iron_golem", "cat", "chicken")]})
    dump(f"{OUT}/data/snowrealmagic/tags/block/not_containables.json", {"values": ["minecraft:sweet_berry_bush"]})


def table(path, rolls, *entries):
    dump(f"{DATA}/loot_table/living/{path}.json", {"type": "minecraft:chest", "pools": [
        {"rolls": {"type": "minecraft:uniform", "min": rolls[0], "max": rolls[1]}, "entries": list(entries)}]})


def loot():
    table("home", (1, 3), item("stick", 4, (1, 3)), item("string", 3, (1, 2)), item("bone", 3, (1, 2)), item("dried_kelp", 3, (1, 3)), item("leather", 2),
          item("rabbit_hide", 2), item("charcoal", 2), item("potato", 2, (1, 2)), item("beetroot", 2), item("paper", 2), item("bread"), item("candle"))
    table("store", (2, 3), item("cod", 4, (1, 2)), item("dried_kelp", 3, (2, 4)), item("rabbit", 2, (1, 2)), item("salmon", 2), item("bone", 2, (1, 2)))


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    for name, s in STYLES.items():
        style(name, s)
    processors()
    placement()
    footing()
    loot()


if __name__ == "__main__":
    main()
