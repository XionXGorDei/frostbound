"""Living winter villages: templates, pools with limits, placement instead of the vanilla villages, loot, signs.

Usage, from the repo root: python tools/structures_living_datagen.py [another folder for everything, to try things out]
Without a folder it writes to the resources of the mod, and to pack/kubejs/data what other mods' structures have to know.
The kit is structures_living.py; squares, streets and the buildings of each style are in structures_living_<what>.py. Dead villages, the
fort and the manor belong to structures_datagen.py."""
import functools
import json
import os
import sys
import zipfile

import structures_living as kit
import structures_living_camp as camp
import structures_living_coal as coal
import structures_living_colony as colony
import structures_living_engines as engines
import structures_living_farms as farms
import structures_living_nomads as nomads
import structures_living_north as north
import structures_living_settler as settler
import structures_living_squares as squares
import structures_living_streets as streets
import structures_living_taiga as taiga
import structures_living_tundra as tundra
import structures_living_works as works
import structures_living_yards as yards
from ruins_datagen import F, FOOD, FOREST, NS, PLAINS, TAIGA, chance_pool, dump, item, ru, write_template
from structures_datagen import MC_JAR, PACK_DATA, RES, filler, vanilla

OUT = os.path.abspath(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else RES
DATA = f"{OUT}/data/{NS}"
VANILLA = f"{OUT}/data/minecraft"
PACK = PACK_DATA if OUT == RES else f"{OUT}/kubejs"

# streets a village may have, how often it appears, houses of one plan, how far it may spread, how level the ground has to be (over so many blocks
# around the square, later for every house) and what stands on its lots: homes, workshops, yards
SIZES = {
    "hamlet": dict(streets=3, weight=3, twins=1, depth=4, reach=64, radius=20, slope=8, shares=(60, 22, 18)),
    "village": dict(streets=6, weight=5, twins=1, depth=6, reach=80, radius=30, slope=11, shares=(66, 17, 17)),
    "town": dict(streets=10, weight=2, twins=2, depth=7, reach=80, radius=32, slope=12, shares=(64, 21, 15)),
}
WOODEN = dict(module=taiga, homes=taiga.HOMES, works={**works.WORKS, **farms.FARMS}, yards=yards.YARDS, squares=squares.SQUARES)


def but(entries, *names):
    return {k: e for k, e in entries.items() if k not in names}


def only(entries, *names):
    return {k: entries[k] for k in names}


def guests(*names):
    """Workshops of the woods in another style: welcome there, but no village has to have one."""
    return {k: (w, 0, build) for k, (w, _, build) in only(WOODEN["works"], *names).items()}


# the north builds with turf and stone; what it shares with the woods it builds from those as well
NORTHERN = dict(
    module=tundra, homes={**but(taiga.HOMES, "high_house", "terem", "merchant"), **{k: (2, build) for k, build in tundra.HOMES.items()}},
    works={**but(WOODEN["works"], "tavern", "chapel", "sawmill", "townhall"), **north.WORKS},
    yards={**but(yards.YARDS, "woodyard", "firs", "kiln"), **north.YARDS},
    things={**but(streets.THINGS, "firewood", "tree", "lit_tree"), **north.THINGS},
    squares={"hamlet": {**only(squares.SQUARES["hamlet"], "little_well", "little_fire"), **north.SQUARES["hamlet"]},
             "village": {**but(squares.SQUARES["village"], "stage"), **north.SQUARES["village"]},
             "town": {**squares.SQUARES["town"], **north.SQUARES["town"]}})
# those who move with their herds: nothing here is meant to stand for longer than a winter
CAMP = dict(
    module=nomads, works=camp.WORKS,
    yards={**only(yards.YARDS, "campfire", "snowmen", "fort", "sculptures", "stall", "slide"),
           **only(north.YARDS, "hides", "stockfish", "icefishing", "stonemen", "whale", "njalla"), **camp.YARDS},
    things={**only(streets.THINGS, "lamp", "sled", "snowman", "brazier", "ice", "goods"), **only(north.THINGS, "cairn", "stone_man", "rib"), **camp.THINGS},
    squares={"hamlet": {**only(squares.SQUARES["hamlet"], "little_well", "little_fire"), **only(north.SQUARES["hamlet"], "little_stones"),
                        **camp.SQUARES["hamlet"]},
             "village": {**only(squares.SQUARES["village"], "fire", "market"), **only(north.SQUARES["village"], "stones", "rock"),
                         **camp.SQUARES["village"]}})
# those who came with machines: brick and copper around a boiler, or whatever was left of a station
COLONY = dict(
    module=settler, squares=engines.SQUARES,
    yards={**engines.YARDS, **only(yards.YARDS, "coldframes", "campfire", "snowmen", "slide", "rink", "laundry", "cemetery", "woodyard", "stall", "well")},
    things={**engines.THINGS, **only(streets.THINGS, "bench", "snowman", "lit_tree", "notice", "firewood")})


def tents(**weights):
    """Homes of a camp: the reindeer people and the people of the steppe prefer different ones."""
    return {k: (w, {**nomads.HOMES, **tundra.HOMES}[k]) for k, w in weights.items()}


# open land, where the north, the herders and the settlers all have their villages
OPEN = PLAINS + ["frostescalation:tundra"] + ru("tundra", "shrubland", "highland_fields")
WASTES = ["frostescalation:frozen_wastes", "frostescalation:frozen_mesa"]
# a village keeps one look: the palettes of its houses (the first one also builds squares, streets and yards) and what may stand in it
STYLES = {
    "taiga": dict(weight=4, looks={
        "log": dict(WOODEN, palettes=("cabin",)),
        "frame": dict(WOODEN, palettes=("frame",)),
        "painted": dict(WOODEN, palettes=("boards", "ochre", "teal")),
    }, biomes=TAIGA + FOREST + ["minecraft:meadow", "minecraft:grove", "frostescalation:siberian_taiga"] + ru(
        "frozen_pine_taiga", "cold_boreal_taiga", "pine_taiga", "boreal_taiga", "old_growth_boreal_taiga", "old_growth_golden_boreal_taiga", "redwoods",
        "sparse_redwoods", "maple_forest", "autumnal_maple_forest", "silver_birch_forest", "willow_forest", "old_growth_forest", "blackwood_taiga")),
    "tundra": dict(weight=3, looks={
        "turf": dict(NORTHERN, palettes=("turf",)),
        "stone": dict(NORTHERN, palettes=("stone",)),
    }, biomes=OPEN + ["minecraft:ice_spikes"]),
    "nomads": dict(weight=2, looks={
        "hide": dict(CAMP, palettes=("hide",), homes=tents(chum=3, great_chum=2, lavvu=3, yaranga=2, long_tent=1, bone_hut=2, igloo=2, twin_igloo=1,
                                                           balok=2, goahti=1, ribhouse=1)),
        "felt": dict(CAMP, palettes=("felt",), homes=tents(yurt=4, twin_yurts=2, cart_yurt=2, log_yurt=2, balok=1, chum=1, lavvu=1, igloo=1, long_tent=1)),
    }, biomes=OPEN + WASTES + ["minecraft:ice_spikes"]),
    "settler": dict(weight=3, looks={
        "copper": dict(COLONY, palettes=("brick", "slate"),
                       homes={**{k: (4, build) for k, build in coal.HOMES.items()}, **taiga.HOMES, **only(tundra.HOMES, "cottage"),
                              **only(settler.HOMES, "nissen", "wagon", "silo")},
                       works={**colony.WORKS, **guests(*works.WORKS, "greenhouse", "barn", "granary", "kennel", "watchtower")}),
        "iron": dict(COLONY, palettes=("panel", "rust"), homes=settler.HOMES,
                     works={**colony.WORKS, **guests("smithy", "library", "bakery", "furrier", "smokehouse", "mason", "post", "fishery", "townhall",
                                                     "kennel", "watchtower")}),
    }, biomes=OPEN + WASTES + FOREST + ["minecraft:windswept_hills", "minecraft:windswept_gravelly_hills", "minecraft:windswept_forest"]),
}


def element(weight, template, wear=None, projection="rigid", kind=None, most=1, least=0, rise=14, slope=5):
    e = {"element_type": f"{NS}:limited" if kind else "minecraft:single_pool_element", "location": F(f"living/{template}"),
         "processors": F(f"living/{wear}") if wear else "minecraft:empty", "projection": projection}
    if kind:
        e.update(kind=kind, max=most, min=least, max_rise=rise, max_slope=slope)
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


def share(part, entries):
    """Weights for one kind of lot that together make up its part of the pool."""
    total = sum(w for w, _ in entries)
    return [{**e, "weight": min(150, max(1, round(part * 8 * w / total)))} for w, e in entries]


def look(at, l):
    """Everything villages of one look are made of; `at` is <style>/<look>."""
    style, colours = at.split("/")[0], [l["module"].PALETTES[n] for n in l["palettes"]]
    things = l.get("things", streets.THINGS)
    for group, items in (("street", streets.STREET), ("end", streets.ENDS), ("side", things), ("yard", l["yards"])):
        for key, entry in items.items():
            write(f"{at}/{group}/{key}", entry[-1](colours[0]))
    for builders in l["squares"].values():
        for key, build in builders.items():
            write(f"{at}/square/{key}", build(colours[0]))
    for name, p in zip(l["palettes"], colours):
        for key, entry in {**l["homes"], **l["works"]}.items():
            write(f"{style}/{name}/{key}", (entry if callable(entry) else entry[-1])(p))
    pool(f"{at}/ends", [element(w, f"{at}/end/{key}", "street" if p == "terrain_matching" else "house", p, "end", 64)
                        for key, (w, p, _) in streets.ENDS.items()])
    pool(f"{at}/roadside", [element(w, f"{at}/side/{key}", kind=f"side_{key}", most=w) for key, (w, _) in things.items()])
    gardens = [(w, element(w, f"{at}/yard/{key}", "house", kind=key, most=most)) for key, (w, most, _) in l["yards"].items()]
    if gardens:  # the game leaves a lot empty if the fallback pool exists but holds nothing
        pool(f"{at}/yards", [e for _, e in gardens])
    for size, builders in l["squares"].items():
        z = SIZES[size]
        homes = [(1 if callable(e) else e[0], element(1, f"{style}/{name}/{key}", "house", kind=key, most=z["twins"], rise=z["slope"]))
                 for name in l["palettes"] for key, e in l["homes"].items()]
        shops = [(w, element(w, f"{style}/{name}/{key}", "house", kind=key, least=least if size != "hamlet" else 0, rise=z["slope"]))
                 for name in l["palettes"] for key, (w, least, _) in l["works"].items()]
        lots = [e for part, entries in zip(z["shares"], (homes, shops, gardens)) if entries for e in share(part, entries)]
        pool(f"{at}/lots_{size}", lots, f"{at}/yards" if gardens else None)
        pool(f"{at}/squares_{size}", [element(1, f"{at}/square/{key}", "square") for key in builders])
        pool(f"{at}/streets_{size}", [element(w, f"{at}/street/{key}", "street", "terrain_matching", "street", z["streets"], rise=z["slope"], slope=8)
                                      for key, (w, _) in streets.STREET.items()], f"{at}/ends")


def sizes(s):
    """The sizes villages of a style come in: those it has squares for."""
    return [size for size in SIZES if any(size in l["squares"] for l in s["looks"].values())]


def style(name, s):
    for key, l in s["looks"].items():
        look(f"{name}/{key}", l)
    for size in sizes(s):
        z, looks = SIZES[size], [key for key, l in s["looks"].items() if size in l["squares"]]
        start = F(f"living/{name}/{looks[0]}/squares_{size}")
        parts = ((start, f"squares_{size}"), (streets.STREETS, f"streets_{size}"), (streets.LOTS, f"lots_{size}"), (streets.ROADSIDE, "roadside"))
        dump(f"{DATA}/worldgen/structure/{name}_{size}.json", {
            "type": f"{NS}:settlement", "biomes": f"#{NS}:has_structure/{name}_village", "step": "surface_structures",
            "terrain_adaptation": "beard_thin", "spawn_overrides": {}, "start_pool": start, "size": z["depth"],
            "max_distance_from_center": z["reach"], "radius": z["radius"], "max_slope": z["slope"], "max_wet": 3, "search": 32,
            "pool_aliases": [{"type": "minecraft:random_group", "groups": [
                {"weight": 1, "data": [{"type": "minecraft:direct", "alias": alias, "target": F(f"living/{name}/{key}/{to}")}
                                       for alias, to in parts]} for key in looks]}]})
    dump(f"{DATA}/tags/worldgen/biome/has_structure/{name}_village.json", {"values": s["biomes"]})


def rule(block, chance, there, output):
    seen = {"predicate_type": "minecraft:block_match", "block": f"minecraft:{block}"}
    if chance < 1:
        seen = {"predicate_type": "minecraft:random_block_match", "block": f"minecraft:{block}", "probability": chance}
    return {"input_predicate": seen, "output_state": output, "location_predicate":
            {"predicate_type": "minecraft:block_match", "block": f"minecraft:{there}"} if there else {"predicate_type": "minecraft:always_true"}}


def processors():
    folder = f"{DATA}/worldgen/processor_list/living"
    for name, snow in (("house", 3), ("square", 2)):  # nothing decays here: the processor only puts snow around
        dump(f"{folder}/{name}.json", {"processors": [
            {"processor_type": f"{NS}:derelict", "fate": "living", "intact": True, "snow": snow}]})
    planks = {"Name": "minecraft:spruce_planks"}
    grass = {"Name": "minecraft:grass_block", "Properties": {"snowy": "false"}}
    dump(f"{folder}/street.json", {"processors": [{"processor_type": "minecraft:rule", "rules": [
        rule(road, 1, there, planks) for road in sorted(set(streets.ROAD)) for there in ("water", "ice")] + [
        rule("dirt_path", 0.05, None, grass)]}]})


def placement():
    """The vanilla villages give way: same set, so whatever keeps its distance to villages or looks for them still finds these."""
    names = [(f"{name}_{size}", s["weight"] * SIZES[size]["weight"]) for name, s in STYLES.items() for size in sizes(s)]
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
    """Mobs take powder snow for firm ground, sink and freeze: a drift beside a village cost it three of its 22 people a day."""
    dump(f"{VANILLA}/tags/entity_type/powder_snow_walkable_mobs.json", {"values": [f"minecraft:{m}" for m in (
        "villager", "wandering_trader", "trader_llama", "iron_golem", "cat", "chicken")]})


def table(path, *pools):
    dump(f"{DATA}/loot_table/living/{path}.json", {"type": "minecraft:chest", "pools": list(pools)})


def loot():
    """These chests belong to somebody: everyday things, little of value."""
    warm = [item("leather", 3, (1, 3)), item("white_wool", 3, (1, 4)), item("rabbit_hide", 2, (1, 3)), item("string", 2, (1, 4))]
    table("home", chance_pool(0.7, *FOOD), chance_pool(0.45, *warm), chance_pool(0.25, item("coal", count=(1, 4)), item("charcoal", count=(2, 5))),
          chance_pool(0.15, item("emerald", count=(1, 2))), chance_pool(0.2, item("cookie", 2, (2, 5)), item("pumpkin_pie"), item("honey_bottle")),
          filler(1, 2))
    worn = [{"function": "minecraft:set_damage", "damage": {"type": "minecraft:uniform", "min": 0.3, "max": 0.8}}]
    table("smithy", chance_pool(0.7, item("iron_ingot", count=(1, 3))), chance_pool(0.6, item("coal", count=(2, 6))),
          chance_pool(0.4, item(f"{NS}:scrap_metal", count=(1, 4))), chance_pool(0.25, item("iron_shovel", functions=worn), item("iron_axe", functions=worn),
                                                                                item("iron_pickaxe", functions=worn), item("shears", functions=worn)),
          chance_pool(0.2, item("iron_horse_armor"), item("bucket", 3), item("chain", 3, (2, 5))), filler(1, 2))
    table("market", chance_pool(0.9, item("emerald", count=(1, 4))), chance_pool(0.6, *FOOD), chance_pool(0.4, *warm), filler(1, 2))
    table("present", {"rolls": {"type": "minecraft:uniform", "min": 2, "max": 3}, "entries": [
        item("cookie", 4, (2, 6)), item("firework_rocket", 3, (2, 5)), item("cake", 1), item("golden_apple", 1), item("sweet_berries", 3, (3, 8)),
        item("honey_bottle", 1), item("pumpkin_pie", 2, (1, 2)), item("goat_horn", 1), item("golden_carrot", 1, (1, 3))]})


def lang():
    for i, code in enumerate(("en_us", "ru_ru")):
        path = f"assets/{NS}/lang/{code}.json"
        with open(f"{RES}/{path}", encoding="utf-8") as f:
            words = json.load(f)
        for key, texts in kit.SIGNS.items():
            for n in range(max(map(len, texts))):
                words[f"sign.{NS}.{key}.{n + 1}"] = texts[i][n] if n < len(texts[i]) else ""
        dump(f"{OUT}/{path}", words)


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    for name, s in STYLES.items():
        style(name, s)
    processors()
    placement()
    footing()
    loot()
    lang()


if __name__ == "__main__":
    main()
