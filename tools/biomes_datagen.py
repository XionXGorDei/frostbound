#!/usr/bin/env python3
"""Winter biomes for Frostbound: Frost Escalation's own biomes plus the rules that swap warm biomes for them.

Usage: python tools/biomes_datagen.py [resources_dir]
Default resources_dir: mods/frost-escalation/src/main/resources

Writes, under data/frostescalation:
  worldgen/biome/*.json                   five winter biomes built on vanilla templates
  worldgen/configured_feature, placed_feature   their own decorations (ice puddles, boulders, snags, ice veins ...)
  tags/worldgen/biome/...                 so villages, igloos, outposts, mineshafts and mod ores find them
and also:
  data/minecraft/tags/worldgen/biome/..., data/c/tags/worldgen/biome/...
  data/frostescalation/neoforge/biome_modifier/no_open_lava.json   no lava lakes on the surface, no lavafalls
  data/minecraft/worldgen/placed_feature/lake_lava_underground.json, noise/aquifer_lava.json   rarer lava in caves
  pack/config/biome_replacer.properties   Biome Replacer rules: desert -> frozen wastes and so on
  pack/config/coldsweat/world.toml        Cold Sweat temperatures of the new biomes (only their lines are replaced)
  pack/config/mowziesmobs-common.toml     biome_whitelist of Mowzie's mobs that lost their warm biomes
  pack/config/regions_unexplored/common.json   Regions Unexplored biomes that would bring warm land or lava back, off
  assets/frostescalation/lang/{en_us,ru_ru}.json   biome names (merged)

The vanilla biome JSON comes from the Minecraft resources jar that ModDevGradle puts in build/moddev/artifacts (run
any gradle build of the mod once). Terrain stays vanilla: a replaced desert keeps its flat shape, the badlands keep
their plateaus; only the biome (surface, plants, mobs, colours) changes. Feature order is checked against all vanilla
biomes before writing, because a cycle makes the game refuse to start.
"""
import colorsys
import copy
import glob
import json
import os
import re
import sys
import zipfile

NS = "frostescalation"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAR_GLOB = os.path.join(ROOT, "mods", "frost-escalation", "build", "moddev", "artifacts", "*client-extra*minecraft-resources.jar")

STEPS = ["raw_generation", "lakes", "local_modifications", "underground_structures", "surface_structures", "strongholds",
         "underground_ores", "underground_decoration", "fluid_springs", "vegetal_decoration", "top_layer_modification"]


def F(name):
    return f"{NS}:{name}"


def vanilla():
    jars = glob.glob(JAR_GLOB)
    if not jars:
        sys.exit("Minecraft resources jar not found; run ./gradlew build in mods/frost-escalation once")
    out = {}
    with zipfile.ZipFile(jars[0]) as z:
        for n in z.namelist():
            if n.startswith("data/minecraft/worldgen/biome/") and n.endswith(".json"):
                out["minecraft:" + os.path.basename(n)[:-5]] = json.loads(z.read(n))
    return out


def sky_color(temperature):
    """Vanilla OverworldBiomes.calculateSkyColor."""
    f = max(-1.0, min(1.0, temperature / 3.0))
    r, g, b = colorsys.hsv_to_rgb(0.62222224 - f * 0.05, 0.5 + f * 0.1, 1.0)
    return (int(r * 255) << 16) | (int(g * 255) << 8) | int(b * 255)


# ------------------------------------------------------------------ own features
SPRUCE_SAPLING = {"type": "minecraft:would_survive", "state": {"Name": "minecraft:spruce_sapling", "Properties": {"stage": "0"}}}
BIRCH_SAPLING = {"type": "minecraft:would_survive", "state": {"Name": "minecraft:birch_sapling", "Properties": {"stage": "0"}}}


def uniform(lo, hi):
    return {"type": "minecraft:uniform", "min_inclusive": lo, "max_inclusive": hi}


PERMAFROST = {"type": "minecraft:weighted_state_provider", "entries": [
    {"data": {"Name": "minecraft:gravel"}, "weight": 2}, {"data": {"Name": "minecraft:coarse_dirt"}, "weight": 3}]}
BUBBLES = {"type": "minecraft:simple_state_provider", "state": {"Name": "minecraft:bubble_column", "Properties": {"drag": "false"}}}


CONFIGURED = {
    # Frozen puddles: packed ice and clear ice set into the ground. Snow never settles on ice, so they stay visible.
    "frozen_puddle": {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": {"type": "minecraft:weighted_state_provider", "entries": [
            {"data": {"Name": "minecraft:packed_ice"}, "weight": 3}, {"data": {"Name": "minecraft:ice"}, "weight": 1}]}, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": ["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                                                                    "minecraft:podzol", "minecraft:snow_block", "minecraft:gravel"]},
        "radius": uniform(1, 2), "half_height": 1}},
    # Sheets of ice on the barrens: wider, mostly packed ice.
    "ice_sheet": {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": {"type": "minecraft:weighted_state_provider", "entries": [
            {"data": {"Name": "minecraft:packed_ice"}, "weight": 4}, {"data": {"Name": "minecraft:ice"}, "weight": 1}]}, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": ["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                                                                    "minecraft:podzol", "minecraft:snow_block", "minecraft:gravel"]},
        "radius": uniform(3, 5), "half_height": 1}},
    # Bare permafrost: gravel and coarse dirt patches where wind blew the soil away.
    "permafrost_patch": {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": PERMAFROST, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": ["minecraft:grass_block", "minecraft:dirt"]},
        "radius": uniform(2, 5), "half_height": 1}},
    # The same patches swept clean: runs after freeze_top_layer and takes the snow layer off. Snowfall near players
    # covers them again over time (Snow! Real Magic piles it up to a full block).
    "thawed_patch": {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": PERMAFROST, "rules": [
            {"if_true": {"type": "minecraft:matching_blocks", "blocks": "minecraft:snow"},
             "then": {"type": "minecraft:simple_state_provider", "state": {"Name": "minecraft:air"}}}]},
        "target": {"type": "minecraft:matching_blocks", "blocks": ["minecraft:grass_block", "minecraft:dirt", "minecraft:snow"]},
        "radius": uniform(2, 5), "half_height": 1}},
    # Marsh windows that never freeze: two blocks of bubble column over soul sand (dark, like peat). Ice only forms
    # on still water, so the gas keeps them open all winter. A column is cut only where all four sides hold.
    "marsh_pool": {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": {"type": "minecraft:simple_state_provider", "state": {"Name": "minecraft:soul_sand"}}, "rules": [
            {"if_true": {"type": "minecraft:matching_blocks", "offset": [0, 1, 0], "blocks": "minecraft:air"}, "then": BUBBLES},
            {"if_true": {"type": "minecraft:all_of", "predicates": [
                {"type": "minecraft:matching_blocks", "offset": [0, 1, 0], "blocks": "minecraft:bubble_column"},
                {"type": "minecraft:matching_blocks", "offset": [0, 2, 0], "blocks": "minecraft:air"}]}, "then": BUBBLES}]},
        "target": {"type": "minecraft:all_of", "predicates": [
            {"type": "minecraft:matching_blocks", "blocks": ["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt",
                                                             "minecraft:podzol", "minecraft:mud", "minecraft:clay"]},
            {"type": "minecraft:matching_blocks", "offset": [0, 1, 0], "blocks": ["minecraft:air", "minecraft:bubble_column"]},
            {"type": "minecraft:not", "predicate": {"type": "minecraft:matching_blocks", "offset": [0, -1, 0], "blocks": "minecraft:air"}}]
            + [{"type": "minecraft:not", "predicate": {"type": "minecraft:matching_blocks", "offset": [dx, 0, dz], "blocks": "minecraft:air"}}
               for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]},
        "radius": uniform(1, 3), "half_height": 3}},
    "tundra_boulder": {"type": "minecraft:forest_rock", "config": {"state": {"Name": "minecraft:cobblestone"}}},
    "ice_boulder": {"type": "minecraft:forest_rock", "config": {"state": {"Name": "minecraft:packed_ice"}}},
    "ice_vein": {"type": "minecraft:ore", "config": {"discard_chance_on_air_exposure": 0.0, "size": 28, "targets": [
        {"state": {"Name": "minecraft:packed_ice"}, "target": {"predicate_type": "minecraft:tag_match", "tag": "minecraft:stone_ore_replaceables"}}]}},
    "blue_ice_vein": {"type": "minecraft:ore", "config": {"discard_chance_on_air_exposure": 0.0, "size": 12, "targets": [
        {"state": {"Name": "minecraft:blue_ice"}, "target": {"predicate_type": "minecraft:tag_match", "tag": "minecraft:stone_ore_replaceables"}}]}},
}


def dead_snag(vanilla_spruce):
    """A spruce without needles: the same trunk placer, foliage made of air."""
    t = copy.deepcopy(vanilla_spruce)
    t["config"]["foliage_provider"] = {"type": "minecraft:simple_state_provider", "state": {"Name": "minecraft:air"}}
    t["config"]["trunk_provider"] = {"type": "minecraft:weighted_state_provider", "entries": [
        {"data": {"Name": "minecraft:spruce_log", "Properties": {"axis": "y"}}, "weight": 3},
        {"data": {"Name": "minecraft:stripped_spruce_log", "Properties": {"axis": "y"}}, "weight": 1}]}
    return t


def dwarf_spruce(vanilla_spruce):
    """A tundra spruce of 3-6 blocks: short trunk, narrow cone of needles down to the snow."""
    t = copy.deepcopy(vanilla_spruce)
    t["config"]["trunk_placer"] = {"type": "minecraft:straight_trunk_placer", "base_height": 2, "height_rand_a": 1, "height_rand_b": 1}
    t["config"]["foliage_placer"] = {"type": "minecraft:spruce_foliage_placer", "offset": uniform(0, 1), "radius": uniform(1, 2),
                                     "trunk_height": uniform(0, 1)}
    t["config"]["minimum_size"] = {"type": "minecraft:two_layers_feature_size", "limit": 1, "lower_size": 0, "upper_size": 1}
    return t


def surface(heightmap="MOTION_BLOCKING"):
    return [{"type": "minecraft:in_square"}, {"type": "minecraft:heightmap", "heightmap": heightmap}]


# Placed features in ONE global order per step. Every biome uses an in-order subset, appended after its vanilla
# features, so the game's feature sorter never sees two biomes disagree.
PLACED = {
    "local_modifications": [
        ("tundra_boulders", F("tundra_boulder"), [{"type": "minecraft:rarity_filter", "chance": 3}] + surface() + [{"type": "minecraft:biome"}]),
        ("ice_boulders", F("ice_boulder"), [{"type": "minecraft:rarity_filter", "chance": 2}] + surface() + [{"type": "minecraft:biome"}]),
        ("marsh_pools", F("marsh_pool"), [{"type": "minecraft:count", "count": 2}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
    ],
    "surface_structures": [
        ("frozen_puddles", F("frozen_puddle"), [{"type": "minecraft:rarity_filter", "chance": 2}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        ("ice_sheets", F("ice_sheet"), [{"type": "minecraft:count", "count": 2}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        ("permafrost_patches", F("permafrost_patch"), [{"type": "minecraft:count", "count": 2}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        ("rare_ice_spikes", "minecraft:ice_spike", [{"type": "minecraft:rarity_filter", "chance": 4}] + surface() + [{"type": "minecraft:biome"}]),
        ("snow_piles", "minecraft:pile_snow", [{"type": "minecraft:rarity_filter", "chance": 2}] + surface() + [{"type": "minecraft:biome"}]),
        ("ice_piles", "minecraft:pile_ice", [{"type": "minecraft:rarity_filter", "chance": 4}] + surface() + [{"type": "minecraft:biome"}]),
    ],
    "underground_ores": [
        ("ice_veins", F("ice_vein"), [{"type": "minecraft:count", "count": 22}, {"type": "minecraft:in_square"},
                                     {"type": "minecraft:height_range", "height": {"type": "minecraft:uniform", "min_inclusive": {"absolute": 62}, "max_inclusive": {"absolute": 240}}},
                                     {"type": "minecraft:biome"}]),
        ("blue_ice_veins", F("blue_ice_vein"), [{"type": "minecraft:count", "count": 5}, {"type": "minecraft:in_square"},
                                               {"type": "minecraft:height_range", "height": {"type": "minecraft:uniform", "min_inclusive": {"absolute": 80}, "max_inclusive": {"absolute": 240}}},
                                               {"type": "minecraft:biome"}]),
    ],
    "vegetal_decoration": [
        ("tundra_shrubs", "minecraft:patch_dead_bush", [{"type": "minecraft:count", "count": 5}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        ("tundra_berries", "minecraft:patch_berry_bush", [{"type": "minecraft:rarity_filter", "chance": 3}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        # one or two per chunk, now and then a cluster of five
        ("dwarf_spruces", F("dwarf_spruce"), [{"type": "minecraft:count", "count": {"type": "minecraft:weighted_list", "distribution": [
            {"data": 0, "weight": 4}, {"data": 1, "weight": 4}, {"data": 2, "weight": 2}, {"data": 5, "weight": 1}]}}, {"type": "minecraft:in_square"},
                                              {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
                                              {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"}, {"type": "minecraft:biome"},
                                              {"type": "minecraft:block_predicate_filter", "predicate": SPRUCE_SAPLING}]),
        # dry grass tufts sticking out of the snow (Snow! Real Magic draws them snow-dusted)
        ("tundra_grass", "minecraft:patch_grass", [{"type": "minecraft:count", "count": 3}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
        ("tundra_tall_grass", "minecraft:patch_tall_grass", [{"type": "minecraft:rarity_filter", "chance": 3}] + surface() + [{"type": "minecraft:biome"}]),
        ("taiga_birches", "minecraft:birch", [{"type": "minecraft:count", "count": 2}, {"type": "minecraft:in_square"},
                                             {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
                                             {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"}, {"type": "minecraft:biome"},
                                             {"type": "minecraft:block_predicate_filter", "predicate": BIRCH_SAPLING}]),
        ("marsh_snags", F("dead_snag"), [{"type": "minecraft:count", "count": 2}, {"type": "minecraft:in_square"},
                                        {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 2},
                                        {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"}, {"type": "minecraft:biome"},
                                        {"type": "minecraft:block_predicate_filter", "predicate": SPRUCE_SAPLING}]),
        ("mesa_spruces", "minecraft:spruce", [{"type": "minecraft:count", "count": {"type": "minecraft:weighted_list", "distribution": [
            {"data": 0, "weight": 3}, {"data": 1, "weight": 1}]}}, {"type": "minecraft:in_square"},
                                             {"type": "minecraft:surface_water_depth_filter", "max_water_depth": 0},
                                             {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR"}, {"type": "minecraft:biome"},
                                             {"type": "minecraft:block_predicate_filter", "predicate": SPRUCE_SAPLING}]),
    ],
    # after the vanilla freeze_top_layer, so the snow it laid can be taken off again
    "top_layer_modification": [
        ("thawed_permafrost", F("thawed_patch"), [{"type": "minecraft:count", "count": 2}] + surface("WORLD_SURFACE_WG") + [{"type": "minecraft:biome"}]),
    ],
}


# ------------------------------------------------------------------ lava
# Every Overworld biome, vanilla and Regions Unexplored ones included: no lava lakes on the surface, no lavafalls
# (those come from single lava springs in cave walls and cliffs). The Nether lists its springs in another step.
NO_OPEN_LAVA = {"type": "neoforge:remove_features", "biomes": "#minecraft:is_overworld",
                "features": ["minecraft:lake_lava_surface", "minecraft:spring_lava", "minecraft:spring_lava_frozen"],
                "steps": ["lakes", "fluid_springs"]}

# Lava in caves, about four times rarer than vanilla. It has two sources. Most of it (93% of the blocks between Y -54
# and sea level) is aquifers: a flooded cave below Y -10 holds lava instead of water where |aquifer_lava noise| > 0.3.
# Vanilla amplitude 1.0 turns 36% of them into lava, 0.55 turns 9%. The sea of lava below Y -54 is hard-coded and stays.
AQUIFER_LAVA_AMPLITUDE = 0.55


def cave_lava_lakes(vanilla_placed):
    """The other source: small lava lakes. Vanilla rolls 1 in 9 chunks over Y 0..319 and only wants 5 blocks of cover
    at the lake's corner, so slopes and ravines cut some open. Here they keep below sea level under 24 blocks of
    cover; 1 in 240 over 48 levels is a quarter of the vanilla density."""
    p = copy.deepcopy(vanilla_placed)
    mods = {m["type"]: m for m in p["placement"]}
    mods["minecraft:rarity_filter"]["chance"] = 240
    mods["minecraft:height_range"]["height"]["max_inclusive"] = {"absolute": 47}
    mods["minecraft:surface_relative_threshold_filter"]["max_inclusive"] = -24
    return p


# ------------------------------------------------------------------ biomes
def spawn(type_, weight, lo, hi):
    return {"type": type_, "weight": weight, "minCount": lo, "maxCount": hi}


def build_biomes(v):
    def base(template):
        b = copy.deepcopy(v[template])
        b.pop("effects", None)
        return b

    def drop(b, step, *features):
        i = STEPS.index(step)
        b["features"][i] = [f for f in b["features"][i] if f not in features]

    def add(b, step, *names):
        i = STEPS.index(step)
        b["features"][i] += [F(n) for n in names]

    def effects(temp, grass, foliage, water=0x3D57D6, water_fog=0x050533, fog=0xC0D8FF):
        return {"fog_color": fog, "sky_color": sky_color(temp), "water_color": water, "water_fog_color": water_fog,
                "grass_color": grass, "foliage_color": foliage,
                "mood_sound": {"block_search_extent": 8, "offset": 2.0, "sound": "minecraft:ambient.cave", "tick_delay": 6000}}

    biomes = {}

    # Tundra (instead of savannas): open rolling snowfields, dry grass and dead shrubs above the snow, berry bushes,
    # dwarf spruces alone and in clusters, boulders, frozen puddles and bare permafrost swept free of snow.
    t = base("minecraft:snowy_plains")
    drop(t, "vegetal_decoration", "minecraft:trees_snowy", "minecraft:patch_sugar_cane", "minecraft:patch_pumpkin")
    add(t, "local_modifications", "tundra_boulders")
    add(t, "surface_structures", "frozen_puddles", "snow_piles")
    add(t, "vegetal_decoration", "tundra_shrubs", "tundra_berries", "dwarf_spruces", "tundra_grass", "tundra_tall_grass")
    add(t, "top_layer_modification", "thawed_permafrost")
    t.update(temperature=-0.3, downfall=0.3, effects=effects(-0.3, 0x8A9670, 0x6E8558))
    t["spawners"]["creature"] = [spawn("minecraft:rabbit", 10, 2, 3), spawn("minecraft:fox", 6, 2, 4),
                                 spawn("minecraft:wolf", 4, 2, 4), spawn("minecraft:polar_bear", 1, 1, 2)]
    biomes["tundra"] = t

    # Frozen wastes (instead of deserts): flat icy barrens, packed ice patches, the rare ice spike, snow and ice piles,
    # fossils frozen into the permafrost. Colder than anything vanilla.
    w = base("minecraft:ice_spikes")
    drop(w, "surface_structures", "minecraft:ice_spike")
    w["features"][STEPS.index("underground_structures")] = ["minecraft:fossil_upper", "minecraft:fossil_lower",
                                                            "minecraft:monster_room", "minecraft:monster_room_deep"]
    w["features"][STEPS.index("vegetal_decoration")] = ["minecraft:glow_lichen", "minecraft:patch_dead_bush_2",
                                                        "minecraft:brown_mushroom_normal", "minecraft:red_mushroom_normal"]
    add(w, "local_modifications", "ice_boulders")
    add(w, "surface_structures", "ice_sheets", "permafrost_patches", "rare_ice_spikes", "snow_piles", "ice_piles")
    w.update(temperature=-0.8, downfall=0.2, effects=effects(-0.8, 0x9EAFA6, 0x8CA095, fog=0xD0E2FF))
    w["spawners"]["creature"] = [spawn("minecraft:rabbit", 4, 1, 2), spawn("minecraft:polar_bear", 3, 1, 2)]
    biomes["frozen_wastes"] = w

    # Frozen mesa (instead of badlands): the plateaus stay, terracotta goes; packed and blue ice veins in the cliffs,
    # a few spruces on top, goats, and the extra gold the badlands always had.
    m = base("minecraft:badlands")
    m["features"][STEPS.index("vegetal_decoration")] = ["minecraft:glow_lichen", "minecraft:patch_dead_bush_badlands",
                                                        "minecraft:brown_mushroom_normal", "minecraft:red_mushroom_normal"]
    add(m, "local_modifications", "tundra_boulders")
    add(m, "surface_structures", "frozen_puddles", "snow_piles")
    add(m, "underground_ores", "ice_veins", "blue_ice_veins")
    add(m, "vegetal_decoration", "tundra_shrubs", "mesa_spruces")
    m.update(temperature=-0.6, downfall=0.3, effects=effects(-0.6, 0x8C9078, 0x77856A))
    m["spawners"]["creature"] = [spawn("minecraft:goat", 5, 1, 3), spawn("minecraft:rabbit", 4, 2, 3), spawn("minecraft:wolf", 2, 2, 4)]
    biomes["frozen_mesa"] = m

    # Siberian taiga (instead of jungles): old-growth spruce with birches, ferns, mossy boulders, berries.
    s = base("minecraft:old_growth_spruce_taiga")
    drop(s, "vegetal_decoration", "minecraft:patch_sugar_cane", "minecraft:patch_pumpkin")
    add(s, "vegetal_decoration", "taiga_birches")
    s.update(temperature=-0.5, downfall=0.8, effects=effects(-0.5, 0x6E8A5C, 0x4F6E48))
    biomes["siberian_taiga"] = s

    # Frozen marsh (instead of swamps): flat waterlogged lowland frozen over, dead spruce snags, reeds of dead bush,
    # witch huts, slimes and bogged. Bubbling windows of dark water stay open in the ice.
    h = base("minecraft:swamp")
    add(h, "local_modifications", "marsh_pools")
    h["features"][STEPS.index("vegetal_decoration")] = ["minecraft:glow_lichen", "minecraft:patch_grass_normal", "minecraft:patch_dead_bush",
                                                        "minecraft:brown_mushroom_swamp", "minecraft:red_mushroom_swamp",
                                                        "minecraft:brown_mushroom_normal", "minecraft:red_mushroom_normal",
                                                        "minecraft:seagrass_swamp"]
    add(h, "surface_structures", "frozen_puddles", "snow_piles")
    add(h, "vegetal_decoration", "tundra_shrubs", "marsh_snags")
    h.update(temperature=-0.4, downfall=0.9,
             effects=effects(-0.4, 0x6B7553, 0x5D6B4A, water=0x3B4C55, water_fog=0x1D2328, fog=0xB9C6D6))
    h["spawners"]["creature"] = [spawn("minecraft:frog", 6, 2, 4), spawn("minecraft:rabbit", 4, 2, 3), spawn("minecraft:fox", 4, 2, 3)]
    biomes["frozen_marsh"] = h

    for b in biomes.values():
        b["has_precipitation"] = True
        stray = [s_ for s_ in b["spawners"].get("monster", []) if s_["type"] == "minecraft:stray"]
        if not stray:  # cold strays instead of husks and with the usual skeletons
            b["spawners"]["monster"] = [s_ for s_ in b["spawners"].get("monster", []) if s_["type"] != "minecraft:husk"]
            b["spawners"]["monster"].append(spawn("minecraft:stray", 80, 4, 4))
    return biomes


# Biome Replacer rules (config/biome_replacer.properties in the pack).
REPLACEMENTS = [
    ("minecraft:desert", F("frozen_wastes")),
    ("minecraft:savanna", F("tundra")),
    # plateaus and shattered savannas have mesa cliffs; badlands alone are rare (nearest 3.3 km in seed 12345)
    ("minecraft:savanna_plateau", F("frozen_mesa")),
    ("minecraft:windswept_savanna", F("frozen_mesa")),
    ("minecraft:badlands", F("frozen_mesa")),
    ("minecraft:eroded_badlands", F("frozen_mesa")),
    ("minecraft:wooded_badlands", F("frozen_mesa")),
    ("minecraft:jungle", F("siberian_taiga")),
    ("minecraft:sparse_jungle", F("siberian_taiga")),
    ("minecraft:bamboo_jungle", F("siberian_taiga")),
    ("minecraft:swamp", F("frozen_marsh")),
    ("minecraft:mangrove_swamp", F("frozen_marsh")),
    ("minecraft:warm_ocean", "minecraft:frozen_ocean"),
    ("minecraft:lukewarm_ocean", "minecraft:cold_ocean"),
    ("minecraft:deep_lukewarm_ocean", "minecraft:deep_frozen_ocean"),
    ("minecraft:beach", "minecraft:snowy_beach"),
    ("minecraft:river", "minecraft:frozen_river"),
    ("minecraft:cherry_grove", "minecraft:grove"),
]

NAMES = {
    "tundra": ("Tundra", "Тундра"),
    "frozen_wastes": ("Frozen Wastes", "Ледяная пустошь"),
    "frozen_mesa": ("Frozen Mesa", "Мёрзлые столовые горы"),
    "siberian_taiga": ("Siberian Taiga", "Сибирская тайга"),
    "frozen_marsh": ("Frozen Marsh", "Мёрзлое болото"),
}

# Cold Sweat temperatures in °F at midnight and noon, between the vanilla snowy plains (8..30) and jagged peaks
# (-11..12); the pack's overworld offset of -20 °F applies on top. Without them Cold Sweat guesses from the biome.
COLD_SWEAT = {
    "tundra": (6, 30),
    "frozen_wastes": (0, 24),
    "frozen_mesa": (4, 28),
    "siberian_taiga": (8, 30),
    "frozen_marsh": (12, 31),
}

# Vanilla and common tags that should know the new biomes: structures, spawns, ores added by other mods.
TAGS = {
    "minecraft:is_overworld": list(NAMES),
    "minecraft:is_taiga": ["siberian_taiga"],
    "minecraft:is_mountain": ["frozen_mesa"],
    "minecraft:has_structure/village_snowy": ["tundra", "frozen_wastes"],
    "minecraft:has_structure/village_taiga": ["siberian_taiga"],
    "minecraft:has_structure/igloo": ["tundra", "frozen_wastes"],
    "minecraft:has_structure/pillager_outpost": ["tundra", "frozen_wastes", "frozen_mesa"],
    "minecraft:has_structure/mineshaft": list(NAMES),
    "minecraft:has_structure/ruined_portal_standard": ["tundra", "frozen_wastes", "siberian_taiga"],
    "minecraft:has_structure/ruined_portal_mountain": ["frozen_mesa"],
    "minecraft:has_structure/ruined_portal_swamp": ["frozen_marsh"],
    "minecraft:has_structure/swamp_hut": ["frozen_marsh"],
    "minecraft:has_structure/trail_ruins": ["siberian_taiga"],
    "minecraft:has_structure/woodland_mansion": ["siberian_taiga"],
    "minecraft:stronghold_biased_to": list(NAMES),
    "minecraft:spawns_snow_foxes": ["tundra", "frozen_wastes", "siberian_taiga", "frozen_marsh"],
    "minecraft:spawns_white_rabbits": ["tundra", "frozen_wastes", "frozen_mesa"],
    "minecraft:spawns_cold_variant_frogs": ["frozen_marsh"],
    "minecraft:allows_surface_slime_spawns": ["frozen_marsh"],
    "c:is_overworld": list(NAMES),
    "c:is_snowy": list(NAMES),
    "c:is_cold": list(NAMES),
    "c:is_cold/overworld": list(NAMES),
    "c:is_coniferous_tree": ["siberian_taiga"],
    "c:is_plains": ["tundra", "frozen_wastes"],
    "c:is_snowy_plains": ["tundra", "frozen_wastes"],
    "c:is_swamp": ["frozen_marsh"],
    "c:is_wet/overworld": ["frozen_marsh"],
    "c:is_dry/overworld": ["frozen_wastes"],
    "c:is_sparse_vegetation/overworld": ["tundra", "frozen_wastes", "frozen_mesa"],
    "c:is_dense_vegetation/overworld": ["siberian_taiga"],
    # Cataclysm boss lairs: the pyramid (Ancient Remnant) only knew deserts and the Acropolis (Scylla) warm oceans,
    # both gone here; the Frosted Prison (Maledictus) only knew vanilla snowy plains.
    "cataclysm:has_structure/frosted_prison_biomes": ["tundra", "frozen_wastes", "regions_unexplored:tundra"],
    "cataclysm:has_structure/cursed_pyramid_biomes": ["frozen_wastes"],
    "cataclysm:has_structure/acropolis_biomes": ["minecraft:frozen_ocean"],
}

# Mowzie's Mobs spawn rules live in its config, not in tags: biome_whitelist of these sections in
# pack/config/mowziesmobs-common.toml. Umvuthi (boss) and the Umvuthana tribe only knew savannas, now tundra.
MOWZIE_WHITELIST = {"umvuthi": ["tundra"], "umvuthana": ["tundra"]}

# Regions Unexplored (pack/config/regions_unexplored/common.json): each of its biomes takes a part of some vanilla
# biome. These would bring warm or summery land back, so they are switched off; their vanilla hosts stay and Biome
# Replacer turns the warm ones into ours. Its winter biomes (spires, icy_heights, frozen_pine_taiga,
# cold_boreal_taiga, tundra) and the cool forests stay on.
RU = "regions_unexplored"
RU_DISABLED = [
    "joshua_desert", "saguaro_desert", "outback", "dry_bushland", "prairie", "baobab_savanna",  # deserts, savannas
    "rainforest", "sparse_rainforest", "bamboo_forest", "eucalyptus_forest", "tropics", "ashen_woodland",
    "bayou", "old_growth_bayou", "fen", "fungal_fen", "marsh",  # swamps are our frozen marsh
    "magnolia_woodland", "towering_cliffs",  # cherry groves and windswept savannas have their own winter stand-ins
    "grassy_beach", "gravel_beach", "cold_river", "muddy_river", "tropical_river", "rocky_reef",  # coasts stay frozen
    "grassland", "clover_plains", "flower_fields", "poppy_fields", "orchard", "wisteria_grove",  # summer meadows
    "inferno",  # deep caves of lavafalls and lava pools
]
RU_DISABLED_GROUPS = ["jungles", "rivers", "swamps"]  # every biome of these groups is off
# Cold Sweat has no numbers for them: each kept biome borrows the vanilla biome it replaces (spires take snowy
# plains, as the pack's ice spikes line is warmer than the plains around them).
RU_COLD_SWEAT = {
    "spires": "snowy_plains", "icy_heights": "snowy_slopes", "frozen_pine_taiga": "snowy_taiga",
    "cold_boreal_taiga": "snowy_taiga", "tundra": "snowy_plains",
    "pine_taiga": "taiga", "boreal_taiga": "taiga", "old_growth_boreal_taiga": "old_growth_spruce_taiga",
    "redwoods": "old_growth_spruce_taiga", "old_growth_golden_boreal_taiga": "old_growth_pine_taiga",
    "sparse_redwoods": "old_growth_pine_taiga", "pine_slopes": "grove", "autumnal_maple_forest": "birch_forest",
    "silver_birch_forest": "old_growth_birch_forest", "blackwood_taiga": "dark_forest", "maple_forest": "forest",
    "willow_forest": "forest", "old_growth_forest": "forest", "windswept_maple_forest": "windswept_forest",
    "highland_fields": "meadow", "shrubland": "plains", "alpha_grove": "plains", "chalk_cliffs": "stony_shore",
    "hyacinth_deeps": "deep_frozen_ocean",
}


def ref(name):
    """A biome reference in a tag: ours by short name, others by id; Regions Unexplored ones may be absent."""
    if ":" not in name:
        return F(name)
    return {"id": name, "required": False} if name.startswith(RU + ":") else name


# ------------------------------------------------------------------ checks and writers
def check_order(all_biomes):
    """The game's FeatureSorter refuses to start if two biomes order the same features differently (per step)."""
    for i, step in enumerate(STEPS):
        edges = {}
        for name, b in all_biomes.items():
            feats = b["features"][i] if i < len(b["features"]) else []
            for a, c in zip(feats, feats[1:]):
                edges.setdefault(a, set()).add(c)
        state = {}

        def visit(n, path):
            if state.get(n) == 1:
                sys.exit(f"feature order cycle in step {step}: {' -> '.join(path + [n])}")
            if state.get(n) == 2:
                return
            state[n] = 1
            for m in edges.get(n, ()):
                visit(m, path + [n])
            state[n] = 2

        for n in list(edges):
            visit(n, [])


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def merge_tag(path, values):
    old = []
    if os.path.exists(path):
        old = json.load(open(path, encoding="utf-8")).get("values", [])
    dump(path, {"values": old + [v for v in values if v not in old]})


def main():
    resources = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "mods", "frost-escalation", "src", "main", "resources")
    data = os.path.join(resources, "data")
    v = vanilla()
    biomes = build_biomes(v)

    configured = dict(CONFIGURED)
    with zipfile.ZipFile(glob.glob(JAR_GLOB)[0]) as z:
        spruce = json.loads(z.read("data/minecraft/worldgen/configured_feature/spruce.json"))
        lava_lakes = json.loads(z.read("data/minecraft/worldgen/placed_feature/lake_lava_underground.json"))
        aquifer_lava = json.loads(z.read("data/minecraft/worldgen/noise/aquifer_lava.json"))
    configured["dead_snag"] = dead_snag(spruce)
    configured["dwarf_spruce"] = dwarf_spruce(spruce)

    # every own feature a biome uses must exist, and the global order must hold
    placed_names = {name for step in PLACED.values() for (name, _, _) in step}
    for name, b in biomes.items():
        for i, step in enumerate(STEPS):
            own = [f[len(NS) + 1:] for f in b["features"][i] if f.startswith(NS + ":")]
            order = [n for (n, _, _) in PLACED.get(step, [])]
            assert all(o in placed_names for o in own), (name, own)
            assert own == sorted(own, key=order.index), (name, step, own)
    check_order({**v, **{F(n): b for n, b in biomes.items()}})

    for name, b in biomes.items():
        dump(os.path.join(data, NS, "worldgen", "biome", name + ".json"), b)
    for name, cfg in configured.items():
        dump(os.path.join(data, NS, "worldgen", "configured_feature", name + ".json"), cfg)
    for step in PLACED.values():
        for (name, feature, placement) in step:
            dump(os.path.join(data, NS, "worldgen", "placed_feature", name + ".json"), {"feature": feature, "placement": placement})

    dump(os.path.join(data, NS, "neoforge", "biome_modifier", "no_open_lava.json"), NO_OPEN_LAVA)
    dump(os.path.join(data, "minecraft", "worldgen", "placed_feature", "lake_lava_underground.json"), cave_lava_lakes(lava_lakes))
    assert aquifer_lava["amplitudes"] == [1.0], aquifer_lava
    dump(os.path.join(data, "minecraft", "worldgen", "noise", "aquifer_lava.json"), {**aquifer_lava, "amplitudes": [AQUIFER_LAVA_AMPLITUDE]})

    for tag, names in TAGS.items():
        ns, path = tag.split(":")
        values = [ref(n) for n in names]
        if ns == "minecraft":
            merge_tag(os.path.join(data, "minecraft", "tags", "worldgen", "biome", path + ".json"), values)
        else:
            dump(os.path.join(data, ns, "tags", "worldgen", "biome", path + ".json"), {"replace": False, "values": values})

    lang = os.path.join(resources, "assets", NS, "lang")
    for code, idx in (("en_us", 0), ("ru_ru", 1)):
        p = os.path.join(lang, code + ".json")
        d = json.load(open(p, encoding="utf-8"))
        for n, names in NAMES.items():
            d[f"biome.{NS}.{n}"] = names[idx]
        dump(p, d)

    rules = os.path.join(ROOT, "pack", "config", "biome_replacer.properties")
    with open(rules, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Frostbound: no warm biomes. Generated by tools/biomes_datagen.py, edit there.\n")
        f.write("# Format: old_biome > new_biome. Only newly generated chunks change.\n")
        for old, new in REPLACEMENTS:
            f.write(f"{old} > {new}\n")

    config = os.path.join(ROOT, "pack", "config")
    write_cold_sweat(os.path.join(config, "coldsweat", "world.toml"))
    write_mowzie(os.path.join(config, "mowziesmobs-common.toml"))
    write_ru(os.path.join(config, RU, "common.json"))
    print(f"{len(biomes)} biomes, {len(configured)} configured and {len(placed_names)} placed features, "
          f"{len(TAGS)} tags, {len(REPLACEMENTS)} replacement rules, {len(RU_DISABLED)} {RU} biomes off")


def write_cold_sweat(world):
    """Only our lines and the Regions Unexplored ones are replaced; RU biomes copy their vanilla host's numbers."""
    lines = open(world, encoding="utf-8").read().split("\n")
    vanilla_lines = {m.group(1): m.group(2) for line in lines for m in [re.match(r'\s*\["minecraft:([a-z_]+)", (.*)\],?$', line)] if m}
    lines = [line for line in lines if f'["{NS}:' not in line and f'["{RU}:' not in line]
    at = next(i for i, line in enumerate(lines) if line.strip().startswith('"Biome Temperatures" = ['))
    ours = [f'\t    ["{F(n)}", {lo}, {hi}, "F"],' for n, (lo, hi) in sorted(COLD_SWEAT.items())]
    missing = sorted(host for host in RU_COLD_SWEAT.values() if host not in vanilla_lines)
    assert not missing, f"no Cold Sweat line for vanilla {missing}"
    ru = [f'\t    ["{RU}:{n}", {vanilla_lines[host]}],' for n, host in sorted(RU_COLD_SWEAT.items())]
    lines[at + 1:at + 1] = ours + ru
    with open(world, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def write_mowzie(path):
    """Set biome_whitelist of the MOWZIE_WHITELIST mobs; the rest of Mowzie's own config stays as it wrote it."""
    text = open(path, encoding="utf-8").read()
    for mob, names in MOWZIE_WHITELIST.items():
        head = text.index(f"[mobs.{mob}.biome_config]")
        key = text.index("biome_whitelist = [", head)
        assert text.find("[mobs.", head + 1) == -1 or key < text.find("[mobs.", head + 1), mob
        end = text.index("]", key)
        text = text[:key] + "biome_whitelist = [" + ", ".join(f'"{F(n)}"' for n in names) + text[end:]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_ru(path):
    """Switch RU_DISABLED off in Regions Unexplored's config. It is JSON5 that the mod rewrites on every start, so
    only the "enabled" ("special_enabled" for cave biomes) flags inside those biomes' entries change."""
    if not os.path.exists(path):
        print(f"  {os.path.relpath(path, ROOT)} is missing: start the game once with Regions Unexplored and copy it")
        return
    text = open(path, encoding="utf-8").read()
    for key in [f"{RU}:{n}" for n in RU_DISABLED] + RU_DISABLED_GROUPS:
        m = re.search(r'"%s"\s*:\s*\{' % key, text)
        assert m, f"{key} is not in {path}"
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        text = text[:m.end()] + re.sub(r'("?(?:special_)?enabled"?\s*:\s*)true', r"\1false", text[m.end():i]) + text[i:]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    main()
