#!/usr/bin/env python3
"""The Underfrost (Нижняя Стужа): every JSON file of the dimension, written in one place.

Usage: python tools/underfrost_datagen.py [--iaf PATH_TO_ICEANDFIRE_JAR]
Writes into mods/frost-escalation/src/main/resources:
  data/frostescalation/dimension{,_type}/underfrost.json      the dimension: polar night, 1:8 scale, beds explode
  data/frostescalation/worldgen/noise_settings, noise, density_function/underfrost/...   the terrain: glacier islands
      with mountain ridges in a sea of liquid nitrogen (sea level 48)
  data/frostescalation/worldgen/biome/{nitrogen_sea,nitrogen_wastes,crystal_forest,dragon_peaks}.json
  data/frostescalation/worldgen/configured_feature|placed_feature|configured_carver/underfrost/...
  data/frostescalation/{loot_table,recipe,advancement,tags}/..., data/minecraft/tags/..., data/minecraft/recipe override
  data/iceandfire/tags/worldgen/biome/...   Ice and Fire: ice dragons, frost trolls and Dread only in the Underfrost,
      everything else off; loot tables without dragon eggs (read from the jar given with --iaf, kept otherwise)
  assets/frostescalation/{blockstates,models}/...   blocks built on vanilla textures: a tinted vanilla base plus our
      overlay (tools/underfrost_art.py draws the overlays), so they look like vanilla and follow resource packs
  assets/frostescalation/lang/{en_us,ru_ru}.json   merged (only our keys are replaced)
and pack/config/coldsweat/world.toml: the dimension temperature line.
"""
import json
import os
import sys
import zipfile

NS = "frostescalation"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "mods", "frost-escalation", "src", "main", "resources")
DATA = os.path.join(RES, "data")
ASSETS = os.path.join(RES, "assets", NS)

SEA_LEVEL = 48
WRITTEN = []


def F(name):
    return f"{NS}:{name}"


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
    WRITTEN.append(path)


def data(ns, *parts):
    return os.path.join(DATA, ns, *parts)


def state(name, **props):
    s = {"Name": name}
    if props:
        s["Properties"] = {k: str(v).lower() for k, v in props.items()}
    return s


def uniform(lo, hi):
    return {"type": "minecraft:uniform", "min_inclusive": lo, "max_inclusive": hi}


# ------------------------------------------------------------------ dimension
DIMENSION_TYPE = {
    "ultrawarm": False, "natural": False, "coordinate_scale": 8.0, "has_skylight": True, "has_ceiling": False,
    "ambient_light": 0.0, "fixed_time": 18000, "piglin_safe": False, "bed_works": False, "respawn_anchor_works": False,
    "has_raids": False, "logical_height": 256, "min_y": 0, "height": 256,
    "infiniburn": "#minecraft:infiniburn_overworld", "effects": F("underfrost"),
    "monster_spawn_light_level": uniform(0, 7), "monster_spawn_block_light_limit": 0,
}

BIOMES = ["nitrogen_sea", "ice_hummocks", "nitrogen_wastes", "crystal_forest", "frozen_soul_valley", "dragon_peaks"]


def climate(continentalness, erosion=(-2.0, 2.0), temperature=(-2.0, 2.0), humidity=(-2.0, 2.0)):
    return {"temperature": list(temperature), "humidity": list(humidity), "continentalness": list(continentalness),
            "erosion": list(erosion), "weirdness": [-2.0, 2.0], "depth": 0.0, "offset": 0.0}


# Continentalness = the island noise (same function the terrain uses); erosion = how mountainous a spot is (-1 flat,
# 1 on a ridge). Coast and sea thresholds match the land spline in the height function below. The large-scale
# temperature noise freezes part of the sea into the ice hummocks; the vegetation (humidity) noise turns part of the
# lowlands into the frozen soul valley.
BIOME_SOURCE = {"type": "minecraft:multi_noise", "biomes": [
    {"biome": F("nitrogen_sea"), "parameters": climate((-2.0, -0.10), temperature=(-0.15, 2.0))},
    {"biome": F("ice_hummocks"), "parameters": climate((-2.0, -0.10), temperature=(-2.0, -0.15))},
    {"biome": F("nitrogen_wastes"), "parameters": climate((-0.10, 0.03))},
    {"biome": F("crystal_forest"), "parameters": climate((0.03, 2.0), (-2.0, -0.45), humidity=(-0.03, 2.0))},
    {"biome": F("frozen_soul_valley"), "parameters": climate((0.03, 2.0), (-2.0, -0.45), humidity=(-2.0, -0.03))},
    {"biome": F("dragon_peaks"), "parameters": climate((0.03, 2.0), (-0.45, 2.0))},
]}

# ------------------------------------------------------------------ terrain
NOISES = {
    "underfrost/continents": {"firstOctave": -9, "amplitudes": [1.0, 1.0, 1.0]},
    "underfrost/coast": {"firstOctave": -7, "amplitudes": [1.0, 0.5, 0.5]},
    "underfrost/ridges": {"firstOctave": -7, "amplitudes": [1.0, 0.5, 0.25, 0.125]},
    "underfrost/lowland": {"firstOctave": -6, "amplitudes": [1.0, 0.5]},
    "underfrost/abyss": {"firstOctave": -7, "amplitudes": [1.0, 0.5]},
    "underfrost/roughness": {"firstOctave": -4, "amplitudes": [1.0, 0.6, 0.3]},
    "underfrost/jagged": {"firstOctave": -5, "amplitudes": [1.0, 0.6, 0.35]},
}


def noise(name, xz=1.0, y=0.0):
    return {"type": "minecraft:noise", "noise": F(name), "xz_scale": xz, "y_scale": y}


def add(a, b):
    return {"type": "minecraft:add", "argument1": a, "argument2": b}


def mul(a, b):
    return {"type": "minecraft:mul", "argument1": a, "argument2": b}


def spline(coordinate, points):
    """Cubic spline with flat ends: outside the points it holds the end values (a smoothstep when two points)."""
    return {"type": "minecraft:spline", "spline": {"coordinate": coordinate, "points": [
        {"location": loc, "value": val, "derivative": d} for loc, val, d in points]}}


DENSITY = {
    # The islands: large-scale noise plus a finer one that frays the coastline.
    "underfrost/continents": add(noise("underfrost/continents"), mul(noise("underfrost/coast"), 0.15)),
    # 0 at the coast, 1 deep inland: mountains only rise away from the shore.
    "underfrost/inland": spline(F("underfrost/continents"), [(-0.02, 0.0, 0.0), (0.40, 1.0, 0.0)]),
    # 0 in the sea, 1 on land; the narrow band makes steep coasts.
    "underfrost/land": spline(F("underfrost/continents"), [(-0.10, 0.0, 0.0), (-0.02, 1.0, 0.0)]),
    # Ridges: 1 on the crest of a ridged noise, falling off fast, like (1-|n|)^2.
    "underfrost/ridge": spline({"type": "minecraft:abs", "argument": noise("underfrost/ridges")},
                               [(0.0, 1.0, 0.0), (0.12, 0.62, -3.0), (0.3, 0.18, -1.2), (0.55, 0.0, 0.0)]),
    "underfrost/mountains": mul(F("underfrost/inland"), F("underfrost/ridge")),
    # Surface height in blocks: abyss 6..22 under the sea, lowland 50..74, ridges up to ~210 with glacier caps;
    # a fine noise scaled by the mountain factor makes the crests jagged instead of rounded domes.
    "underfrost/height": add(
        add(14.0, mul(noise("underfrost/abyss"), 8.0)),
        mul(F("underfrost/land"), add(
            add(add(60.0, mul(noise("underfrost/lowland"), 8.0)), mul(F("underfrost/inland"), 8.0)),
            add(mul(F("underfrost/mountains"), add(130.0, mul(noise("underfrost/jagged"), 35.0))),
                add(-14.0, mul(noise("underfrost/abyss"), -8.0)))))),
    # Density = (height - y) / 32: positive below the surface.
    "underfrost/base_density": add(mul({"type": "minecraft:min", "argument1": F("underfrost/height"), "argument2": 230.0}, 0.03125),
                                   {"type": "minecraft:y_clamped_gradient", "from_y": 0, "to_y": 256,
                                    "from_value": 0.0, "to_value": -8.0}),
    # A little 3D roughness: rugged cliffs and small overhangs, about +-3 blocks.
    "underfrost/final_density": add(F("underfrost/base_density"), mul(noise("underfrost/roughness", 1.0, 1.0), 0.09)),
}


def vertical_gradient(name, below, above):
    return {"type": "minecraft:vertical_gradient", "random_name": name,
            "true_at_and_below": below, "false_at_and_above": above}


def cond(c, rule):
    return {"type": "minecraft:condition", "if_true": c, "then_run": rule}


def block(name, **props):
    return {"type": "minecraft:block", "result_state": state(name, **props)}


def seq(*rules):
    return {"type": "minecraft:sequence", "sequence": list(rules)}


def biome_is(*names):
    return {"type": "minecraft:biome", "biome_is": [F(n) for n in names]}


def depth(offset=0, add_surface=False, surface="floor", secondary=0):
    return {"type": "minecraft:stone_depth", "offset": offset, "add_surface_depth": add_surface,
            "secondary_depth_range": secondary, "surface_type": surface}


def threshold(noise_name, lo, hi):
    return {"type": "minecraft:noise_threshold", "noise": noise_name, "min_threshold": lo, "max_threshold": hi}


def y_above(y, mult=0):
    return {"type": "minecraft:y_above", "anchor": {"absolute": y}, "surface_depth_multiplier": mult, "add_stone_depth": False}


def not_(c):
    return {"type": "minecraft:not", "invert": c}


ON_FLOOR = depth(0)
UNDER_FLOOR = depth(0, add_surface=True)
DRY = {"type": "minecraft:water", "offset": -1, "surface_depth_multiplier": 0, "add_stone_depth": False}
STEEP = {"type": "minecraft:steep"}
PERMA = F("permafrost")
SLATE = F("frost_slate")

SURFACE_RULE = seq(
    cond(vertical_gradient("minecraft:bedrock_floor", {"above_bottom": 0}, {"above_bottom": 5}), block("minecraft:bedrock")),
    cond(biome_is("dragon_peaks"), seq(
        cond(ON_FLOOR, seq(
            cond(STEEP, seq(cond(y_above(140), block("minecraft:packed_ice")), block(PERMA))),
            cond(DRY, block("minecraft:snow_block")),
            block("minecraft:gravel"))),
        cond(UNDER_FLOOR, seq(
            cond(y_above(150), block("minecraft:packed_ice")),
            cond(y_above(100, 1), block("minecraft:snow_block")))))),
    cond(biome_is("crystal_forest"), seq(
        cond(ON_FLOOR, seq(
            cond(DRY, seq(
                cond(STEEP, block(PERMA)),
                cond(threshold("minecraft:powder_snow", 0.45, 0.58), block("minecraft:powder_snow")),
                block("minecraft:snow_block"))),
            block("minecraft:gravel"))),
        cond(UNDER_FLOOR, cond(DRY, block("minecraft:snow_block"))))),
    # Soul soil and soul sand where the frozen souls lie, a few snowdrifts, permafrost on the slopes. No snow layers on
    # top (no freeze_top_layer here): the souls keep the ground bare.
    cond(biome_is("frozen_soul_valley"), seq(
        cond(ON_FLOOR, seq(
            cond(DRY, seq(
                cond(STEEP, block(PERMA)),
                cond(threshold("minecraft:surface", 0.6, 99.0), block("minecraft:snow_block")),
                cond(threshold("minecraft:soul_sand_layer", -0.25, 0.25), block("minecraft:soul_sand")),
                block("minecraft:soul_soil"))),
            block("minecraft:soul_soil"))),
        cond(UNDER_FLOOR, block("minecraft:soul_soil")))),
    cond(biome_is("nitrogen_wastes", "nitrogen_sea", "ice_hummocks"), seq(
        cond(ON_FLOOR, seq(
            cond(DRY, seq(
                cond(threshold("minecraft:gravel", 0.35, 99.0), block("minecraft:gravel")),
                cond(threshold("minecraft:surface", -99.0, -0.35), block("minecraft:snow_block")),
                block(PERMA))),
            cond(threshold("minecraft:gravel", 0.2, 99.0), block("minecraft:gravel")),
            cond(threshold("minecraft:surface", 0.3, 99.0), block("minecraft:soul_soil")),
            block(SLATE))),
        cond(UNDER_FLOOR, cond(not_(DRY), block(SLATE))))),
    cond(vertical_gradient(F("frost_slate"), {"absolute": 20}, {"absolute": 30}), block(SLATE)),
)

NOISE_SETTINGS = {
    "sea_level": SEA_LEVEL, "disable_mob_generation": False, "aquifers_enabled": False, "ore_veins_enabled": False,
    "legacy_random_source": False,
    "default_block": state(PERMA),
    "default_fluid": state(F("liquid_nitrogen"), level=0),
    "noise": {"min_y": 0, "height": 256, "size_horizontal": 1, "size_vertical": 2},
    "noise_router": {
        "barrier": 0.0, "fluid_level_floodedness": 0.0, "fluid_level_spread": 0.0, "lava": 0.0,
        "temperature": {"type": "minecraft:shifted_noise", "noise": "minecraft:temperature", "xz_scale": 0.25, "y_scale": 0.0,
                        "shift_x": "minecraft:shift_x", "shift_y": 0.0, "shift_z": "minecraft:shift_z"},
        "vegetation": {"type": "minecraft:shifted_noise", "noise": "minecraft:vegetation", "xz_scale": 0.25, "y_scale": 0.0,
                       "shift_x": "minecraft:shift_x", "shift_y": 0.0, "shift_z": "minecraft:shift_z"},
        "continents": F("underfrost/continents"),
        "erosion": add(mul(F("underfrost/mountains"), 2.0), -1.0),
        "depth": 0.0, "ridges": 0.0,
        "initial_density_without_jaggedness": F("underfrost/base_density"),
        "final_density": {"type": "minecraft:interpolated", "argument": F("underfrost/final_density")},
        "vein_toggle": 0.0, "vein_ridged": 0.0, "vein_gap": 0.0,
    },
    "spawn_target": [],
    "surface_rule": SURFACE_RULE,
}

# ------------------------------------------------------------------ features
ORE_TARGET = {"predicate_type": "minecraft:tag_match", "tag": F("underfrost_ore_replaceables")}
GROUND = [PERMA, SLATE, "minecraft:snow_block", "minecraft:gravel", "minecraft:packed_ice", "minecraft:soul_soil"]


def ore(block_state, size, air=0.0, kind="minecraft:ore"):
    return {"type": kind, "config": {"size": size, "discard_chance_on_air_exposure": air,
                                     "targets": [{"target": ORE_TARGET, "state": block_state}]}}


def simple(block_state):
    return {"type": "minecraft:simple_block", "config": {"to_place": {"type": "minecraft:simple_state_provider", "state": block_state}}}


def on_ground(blocks=None, air=True):
    preds = [{"type": "minecraft:matching_blocks", "offset": [0, -1, 0], "blocks": blocks or GROUND}]
    if air:
        preds.append({"type": "minecraft:matching_blocks", "blocks": "minecraft:air"})
    return {"type": "minecraft:block_predicate_filter", "predicate": {"type": "minecraft:all_of", "predicates": preds}}


def patch(feature, tries, spread, filters, y_spread=2):
    return {"type": "minecraft:random_patch", "config": {"tries": tries, "xz_spread": spread, "y_spread": y_spread,
                                                          "feature": {"feature": feature, "placement": filters}}}


def disk(block_name, radius):
    return {"type": "minecraft:disk", "config": {
        "state_provider": {"fallback": {"type": "minecraft:simple_state_provider", "state": state(block_name)}, "rules": []},
        "target": {"type": "minecraft:matching_blocks", "blocks": [PERMA, SLATE, "minecraft:gravel", "minecraft:snow_block"]},
        "radius": radius, "half_height": 1}}


CONFIGURED = {
    "underfrost/cryo_quartz_ore": ore(state(F("cryo_quartz_ore")), 12),
    "underfrost/relic_ice_large": ore(state(F("relic_ice")), 3, 1.0, "minecraft:scattered_ore"),
    "underfrost/relic_ice_small": ore(state(F("relic_ice")), 2, 1.0, "minecraft:scattered_ore"),
    "underfrost/frostlight_vein": ore(state(F("frostlight")), 7),
    "underfrost/frozen_blaze": ore(state(F("frozen_blaze")), 2),
    "underfrost/packed_ice_vein": ore(state("minecraft:packed_ice"), 24),
    "underfrost/soul_sand_disk": disk("minecraft:soul_sand", uniform(2, 4)),
    "underfrost/gravel_disk": disk("minecraft:gravel", uniform(2, 5)),
    "underfrost/ice_boulder": {"type": "minecraft:forest_rock", "config": {"state": state("minecraft:packed_ice")}},
    "underfrost/nether_wart_patch": patch(simple(state("minecraft:nether_wart", age=3)), 32, 5,
                                          [on_ground(["minecraft:soul_sand"])]),
    "underfrost/geyser_field": patch(simple(state(F("cryo_geyser"))), 7, 7, [on_ground([PERMA, "minecraft:gravel", "minecraft:snow_block", SLATE])]),
    "underfrost/crystal_pillar": {"type": "minecraft:block_column", "config": {
        "direction": "up", "allowed_placement": {"type": "minecraft:matching_blocks", "blocks": "minecraft:air"},
        "prioritize_tip": True,
        "layers": [
            {"height": uniform(2, 7), "provider": {"type": "minecraft:simple_state_provider", "state": state(F("frost_crystal"))}},
            {"height": 1, "provider": {"type": "minecraft:weighted_state_provider", "entries": [
                {"data": state(F("frostlight")), "weight": 1}, {"data": state(F("frost_crystal")), "weight": 2}]}},
            {"height": 1, "provider": {"type": "minecraft:simple_state_provider",
                                       "state": state(F("frost_crystal_cluster"), facing="up", waterlogged=False)}}]}},
    "underfrost/crystal_clusters": patch(simple(state(F("frost_crystal_cluster"), facing="up", waterlogged=False)), 24, 6,
                                         [on_ground([PERMA, "minecraft:snow_block", F("frost_crystal"), "minecraft:packed_ice"])]),
    "underfrost/crystal_geode": {"type": "minecraft:geode", "config": {
        "blocks": {
            "filling_provider": {"type": "minecraft:simple_state_provider", "state": state("minecraft:air")},
            "inner_layer_provider": {"type": "minecraft:simple_state_provider", "state": state(F("frost_crystal"))},
            "alternate_inner_layer_provider": {"type": "minecraft:simple_state_provider", "state": state(F("frostlight"))},
            "middle_layer_provider": {"type": "minecraft:simple_state_provider", "state": state("minecraft:packed_ice")},
            "outer_layer_provider": {"type": "minecraft:simple_state_provider", "state": state(SLATE)},
            "inner_placements": [state(F("frost_crystal_cluster"), facing="up", waterlogged=False)],
            "cannot_replace": "#minecraft:features_cannot_replace",
            "invalid_blocks": "#minecraft:geode_invalid_blocks"},
        "layers": {"filling": 1.7, "inner_layer": 2.2, "middle_layer": 3.2, "outer_layer": 4.2},
        "crack": {"generate_crack_chance": 0.95, "base_crack_size": 2.0, "crack_point_offset": 2},
        "use_potential_placements_chance": 0.35, "use_alternate_layer0_chance": 0.083,
        "placements_require_layer0_alternate": True,
        "outer_wall_distance": uniform(4, 6), "distribution_points": uniform(3, 4), "point_offset": uniform(1, 2),
        "min_gen_offset": -16, "max_gen_offset": 16, "noise_multiplier": 0.05, "invalid_blocks_threshold": 1}},
    "underfrost/icicles": {"type": F("icicles"), "config": {}},
    "underfrost/ice_sheet": {"type": F("ice_sheet"), "config": {}},
    "underfrost/soul_fire_patch": patch(simple(state("minecraft:soul_fire")), 20, 5,
                                        [on_ground(["minecraft:soul_soil", "minecraft:soul_sand"])]),
    "underfrost/nitrogen_spring": {"type": "minecraft:spring_feature", "config": {
        "state": state(F("liquid_nitrogen"), falling=True), "requires_block_below": True, "rock_count": 4, "hole_count": 1,
        "valid_blocks": [PERMA, SLATE, "minecraft:packed_ice", "minecraft:snow_block"]}},
}


def placed(feature, *mods):
    return {"feature": feature, "placement": list(mods)}


def count(n):
    return {"type": "minecraft:count", "count": n}


def rarity(n):
    return {"type": "minecraft:rarity_filter", "chance": n}


SQUARE = {"type": "minecraft:in_square"}
BIOME = {"type": "minecraft:biome"}


def height(lo, hi):
    return {"type": "minecraft:height_range", "height": {"type": "minecraft:uniform", "min_inclusive": {"absolute": lo},
                                                          "max_inclusive": {"absolute": hi}}}


def scan_up_to_ceiling(steps=12):
    """Climbs through air to the first solid block above, then steps back down into the air right under it."""
    return [{"type": "minecraft:environment_scan", "direction_of_search": "up", "max_steps": steps,
             "target_condition": {"type": "minecraft:solid"},
             "allowed_search_condition": {"type": "minecraft:matching_blocks", "blocks": "minecraft:air"}},
            {"type": "minecraft:random_offset", "xz_spread": 0, "y_spread": -1}]


def heightmap(kind="MOTION_BLOCKING"):
    return {"type": "minecraft:heightmap", "heightmap": kind}


# One global order per decoration step; each biome uses an in-order subset (the feature sorter refuses cycles).
PLACED = {
    "lakes": [
        # Once per chunk at the chunk corner; the feature checks the biome of every column itself.
        ("underfrost/ice_sheet", F("underfrost/ice_sheet"), []),
    ],
    "local_modifications": [
        ("underfrost/ice_boulders", F("underfrost/ice_boulder"), [rarity(3), SQUARE, heightmap(), BIOME]),
    ],
    "underground_structures": [
        ("underfrost/crystal_geodes", F("underfrost/crystal_geode"), [rarity(10), SQUARE, height(20, 140), BIOME]),
    ],
    "surface_structures": [
        ("underfrost/ice_spikes", "minecraft:ice_spike", [rarity(2), SQUARE, heightmap(), BIOME]),
        ("underfrost/geyser_fields", F("underfrost/geyser_field"), [rarity(2), SQUARE, heightmap(), BIOME]),
    ],
    "underground_ores": [
        ("underfrost/cryo_quartz_ore", F("underfrost/cryo_quartz_ore"), [count(18), SQUARE, height(8, 210), BIOME]),
        ("underfrost/relic_ice_large", F("underfrost/relic_ice_large"), [SQUARE, height(8, 30), BIOME]),
        ("underfrost/relic_ice_small", F("underfrost/relic_ice_small"), [count(2), SQUARE, height(8, 120), BIOME]),
        ("underfrost/frostlight_veins", F("underfrost/frostlight_vein"), [count(8), SQUARE, height(40, 220), BIOME]),
        ("underfrost/frozen_blazes", F("underfrost/frozen_blaze"), [count(4), SQUARE, height(20, 180), BIOME]),
        ("underfrost/packed_ice_veins", F("underfrost/packed_ice_vein"), [count(4), SQUARE, height(30, 220), BIOME]),
        ("underfrost/soul_sand_disks", F("underfrost/soul_sand_disk"), [count(2), SQUARE, heightmap("OCEAN_FLOOR_WG"), BIOME]),
        ("underfrost/gravel_disks", F("underfrost/gravel_disk"), [count(2), SQUARE, heightmap("OCEAN_FLOOR_WG"), BIOME]),
    ],
    "underground_decoration": [
        ("underfrost/icicles", F("underfrost/icicles"), [count(70), SQUARE, height(8, 200)] + scan_up_to_ceiling() + [BIOME]),
    ],
    "fluid_springs": [
        ("underfrost/nitrogen_springs", F("underfrost/nitrogen_spring"), [count(8), SQUARE, height(56, 200), BIOME]),
    ],
    "vegetal_decoration": [
        ("underfrost/crystal_pillars", F("underfrost/crystal_pillar"),
         [count(7), SQUARE, heightmap(), on_ground([PERMA, "minecraft:snow_block", "minecraft:packed_ice"]), BIOME]),
        ("underfrost/crystal_clusters", F("underfrost/crystal_clusters"), [count(2), SQUARE, heightmap(), BIOME]),
        ("underfrost/nether_wart", F("underfrost/nether_wart_patch"), [rarity(2), SQUARE, heightmap(), BIOME]),
        ("underfrost/soul_fire", F("underfrost/soul_fire_patch"), [rarity(3), SQUARE, heightmap(), BIOME]),
    ],
    "top_layer_modification": [
        ("underfrost/freeze_top_layer", "minecraft:freeze_top_layer", [BIOME]),
    ],
}

STEPS = ["raw_generation", "lakes", "local_modifications", "underground_structures", "surface_structures", "strongholds",
         "underground_ores", "underground_decoration", "fluid_springs", "vegetal_decoration", "top_layer_modification"]

COMMON = ["underfrost/cryo_quartz_ore", "underfrost/relic_ice_large", "underfrost/relic_ice_small",
          "underfrost/frostlight_veins", "underfrost/frozen_blazes", "underfrost/packed_ice_veins"]

BIOME_DEFS = {
    "nitrogen_sea": {
        "fog": 0x173E4A, "features": COMMON + ["underfrost/soul_sand_disks", "underfrost/gravel_disks"],
        "particle": ("minecraft:white_ash", 0.008), "sound": "soul_sand_valley",
        "music": "minecraft:music.overworld.deep_dark",
        "monsters": [("frostescalation:frost_wraith", 20, 1, 1)],
    },
    "ice_hummocks": {
        "fog": 0x8BA3B8, "features": ["underfrost/ice_sheet"] + COMMON + ["underfrost/gravel_disks", "underfrost/freeze_top_layer"],
        "particle": ("minecraft:snowflake", 0.02), "sound": "blizzard",
        "music": "minecraft:music.overworld.snowy_slopes",
        "monsters": [("minecraft:stray", 30, 1, 3), ("frostescalation:frost_wraith", 15, 1, 1),
                     ("frostescalation:frost_skeleton", 10, 1, 2)],
    },
    "nitrogen_wastes": {
        "fog": 0x1D4D59, "features": ["underfrost/ice_boulders", "underfrost/geyser_fields"] + COMMON
        + ["underfrost/soul_sand_disks", "underfrost/gravel_disks", "underfrost/icicles", "underfrost/nitrogen_springs",
           "underfrost/nether_wart"],
        "particle": ("minecraft:white_ash", 0.012), "sound": "soul_sand_valley",
        "music": "minecraft:music.overworld.deep_dark",
        "monsters": [("frostescalation:frost_skeleton", 40, 1, 3), ("frostescalation:frost_wraith", 12, 1, 1),
                     ("minecraft:stray", 20, 1, 3)],
    },
    "crystal_forest": {
        "fog": 0x2A2558, "features": ["underfrost/crystal_geodes"] + COMMON
        + ["underfrost/icicles", "underfrost/nitrogen_springs", "underfrost/crystal_pillars", "underfrost/crystal_clusters",
           "underfrost/freeze_top_layer"],
        "particle": ("minecraft:end_rod", 0.0015), "sound": "warped_forest",
        "music": "minecraft:music.overworld.lush_caves",
        "monsters": [("frostescalation:frost_skeleton", 60, 1, 3), ("minecraft:stray", 25, 1, 3), ("minecraft:enderman", 6, 1, 2)],
    },
    "frozen_soul_valley": {
        "fog": 0x1E3A55, "features": ["underfrost/ice_boulders"] + COMMON
        + ["underfrost/soul_sand_disks", "underfrost/icicles", "underfrost/nitrogen_springs", "underfrost/nether_wart",
           "underfrost/soul_fire"],
        "particle": ("minecraft:soul", 0.0015), "sound": "soul_sand_valley",
        "music": "minecraft:music.nether.soul_sand_valley",
        "monsters": [("frostescalation:frost_skeleton", 50, 1, 3), ("frostescalation:frost_wraith", 20, 1, 1),
                     ("minecraft:stray", 20, 1, 3)],
    },
    "dragon_peaks": {
        "fog": 0x4A5B78, "features": ["underfrost/ice_spikes"] + COMMON
        + ["underfrost/icicles", "underfrost/nitrogen_springs", "underfrost/crystal_clusters", "underfrost/freeze_top_layer"],
        "particle": ("minecraft:snowflake", 0.012), "sound": "blizzard",
        "music": "minecraft:music.overworld.frozen_peaks",
        "monsters": [("frostescalation:frost_skeleton", 50, 1, 2), ("minecraft:stray", 20, 1, 3)],
    },
}

SOUNDS = {
    "soul_sand_valley": {"ambient_sound": "minecraft:ambient.soul_sand_valley.loop",
                         "mood_sound": {"sound": "minecraft:ambient.soul_sand_valley.mood", "tick_delay": 6000, "block_search_extent": 8, "offset": 2.0},
                         "additions_sound": {"sound": "minecraft:ambient.soul_sand_valley.additions", "tick_chance": 0.0111}},
    "warped_forest": {"ambient_sound": "minecraft:ambient.warped_forest.loop",
                      "mood_sound": {"sound": "minecraft:ambient.warped_forest.mood", "tick_delay": 6000, "block_search_extent": 8, "offset": 2.0},
                      "additions_sound": {"sound": "minecraft:ambient.warped_forest.additions", "tick_chance": 0.0111}},
    "blizzard": {"ambient_sound": F("blizzard_wind"),
                 "mood_sound": {"sound": "minecraft:ambient.cave", "tick_delay": 6000, "block_search_extent": 8, "offset": 2.0}},
}


def biome_json(name, d, placed_index):
    steps = [[] for _ in STEPS]
    for step, entries in PLACED.items():
        for (pname, _, _) in entries:
            if pname in d["features"]:
                steps[STEPS.index(step)].append(F(pname))
    effects = {"fog_color": d["fog"], "sky_color": d["fog"], "water_color": 0x3D57D6, "water_fog_color": 0x050533,
               "grass_color": 0x7F8C9A, "foliage_color": 0x7F8C9A,
               "particle": {"options": {"type": d["particle"][0]}, "probability": d["particle"][1]},
               "music": {"sound": d["music"], "min_delay": 12000, "max_delay": 24000, "replace_current_music": False}}
    effects.update(SOUNDS[d["sound"]])
    return {
        "has_precipitation": True, "temperature": -0.7, "downfall": 0.4, "effects": effects,
        "spawners": {"monster": [{"type": t, "weight": w, "minCount": lo, "maxCount": hi} for (t, w, lo, hi) in d["monsters"]],
                     "creature": [], "ambient": [], "axolotls": [], "underground_water_creature": [], "water_creature": [],
                     "water_ambient": [], "misc": []},
        "spawn_costs": {},
        "carvers": {"air": [F("underfrost/cave")]},
        "features": steps,
    }


CARVER = {"type": "minecraft:cave", "config": {
    "probability": 0.11, "y": {"type": "minecraft:uniform", "min_inclusive": {"absolute": 8}, "max_inclusive": {"absolute": 190}},
    "yScale": {"type": "minecraft:uniform", "min_inclusive": 0.1, "max_exclusive": 0.9},
    "lava_level": {"above_bottom": 0}, "replaceable": "#" + F("underfrost_carver_replaceables"),
    "horizontal_radius_multiplier": {"type": "minecraft:uniform", "min_inclusive": 0.7, "max_exclusive": 1.4},
    "vertical_radius_multiplier": {"type": "minecraft:uniform", "min_inclusive": 0.8, "max_exclusive": 1.3},
    "floor_level": {"type": "minecraft:uniform", "min_inclusive": -1.0, "max_exclusive": -0.4}}}

# ------------------------------------------------------------------ blocks: models on vanilla textures
FACES = ["down", "up", "north", "south", "west", "east"]


def cube_element(textures, tint=False, light=None, cull=True):
    """One full cube; textures: dict face -> texture variable."""
    faces = {}
    for f in FACES:
        face = {"texture": textures[f]}
        if cull:
            face["cullface"] = f
        if tint:
            face["tintindex"] = 0
        faces[f] = face
    el = {"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}
    if light is not None:
        el["neoforge_data"] = {"block_light": light, "sky_light": light}
    return el


def all_faces(var):
    return {f: var for f in FACES}


def layered_model(particle, base, overlays, render="minecraft:cutout", tint_base=True):
    """base: {face: texture} for the vanilla layer (tinted); overlays: list of ({face: texture}, light or None)."""
    textures = {"particle": particle}
    elements = []
    base_vars = {}
    for f, tex in base.items():
        var = "base_" + f
        textures[var] = tex
        base_vars[f] = "#" + var
    elements.append(cube_element(base_vars, tint=tint_base))
    for i, (layer, light) in enumerate(overlays):
        vars_ = {}
        for f, tex in layer.items():
            var = f"o{i}_{f}"
            textures[var] = tex
            vars_[f] = "#" + var
        el = cube_element({f: vars_.get(f) for f in FACES if f in vars_}, light=light) if len(vars_) == 6 else None
        if el is None:  # overlay on some faces only
            faces = {}
            for f, v in vars_.items():
                faces[f] = {"texture": v, "cullface": f}
            el = {"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}
            if light is not None:
                el["neoforge_data"] = {"block_light": light, "sky_light": light}
        elements.append(el)
    return {"parent": "minecraft:block/block", "render_type": render, "textures": textures, "elements": elements}


def sides_top(side, top, bottom=None):
    return {"down": bottom or top, "up": top, "north": side, "south": side, "west": side, "east": side}


V = "minecraft:block/"
O = F("block/")

BLOCK_MODELS = {
    "permafrost": layered_model(V + "tuff", sides_top(V + "tuff", V + "tuff"), [(all_faces(O + "permafrost_overlay"), None)]),
    "frost_slate": layered_model(V + "deepslate", sides_top(V + "deepslate", V + "deepslate_top"),
                                 [(sides_top(O + "frost_slate_overlay", O + "frost_slate_top_overlay"), None)]),
    "cryo_quartz_ore": layered_model(V + "tuff", sides_top(V + "tuff", V + "tuff"),
                                     [(all_faces(O + "permafrost_overlay"), None), (all_faces(O + "cryo_quartz_overlay"), None)]),
    "relic_ice": layered_model(V + "blue_ice", sides_top(V + "blue_ice", V + "blue_ice"),
                               [(sides_top(O + "relic_ice_side_overlay", O + "relic_ice_top_overlay"), None)]),
    "frost_crystal": layered_model(V + "amethyst_block", all_faces(V + "amethyst_block"), [], render="minecraft:solid"),
    "frozen_blaze": layered_model(V + "packed_ice", all_faces(V + "packed_ice"),
                                  [(all_faces(O + "frozen_blaze_overlay"), 13)], render="minecraft:translucent", tint_base=False),
    "cryo_frame": layered_model(V + "obsidian", all_faces(V + "obsidian"),
                                [(all_faces(O + "cryo_frame_overlay"), 15)], tint_base=False),
    "cryo_geyser": layered_model(V + "tuff", sides_top(V + "tuff", V + "tuff"),
                                 [(all_faces(O + "permafrost_overlay"), None),
                                  ({"north": O + "cryo_geyser_side_overlay", "south": O + "cryo_geyser_side_overlay",
                                    "west": O + "cryo_geyser_side_overlay", "east": O + "cryo_geyser_side_overlay"}, None),
                                  ({"up": O + "cryo_geyser_top_overlay"}, 12)]),
    "cryo_geyser_active": layered_model(V + "tuff", sides_top(V + "tuff", V + "tuff"),
                                        [(all_faces(O + "permafrost_overlay"), None),
                                         ({"north": O + "cryo_geyser_side_overlay", "south": O + "cryo_geyser_side_overlay",
                                           "west": O + "cryo_geyser_side_overlay", "east": O + "cryo_geyser_side_overlay"}, None),
                                         ({"up": O + "cryo_geyser_top_active_overlay"}, 15)]),
    "frostlight": {"parent": "minecraft:block/cube_all", "textures": {"all": O + "frostlight"}},
    "frost_crystal_cluster": {"parent": "minecraft:block/tinted_cross", "render_type": "minecraft:cutout",
                              "textures": {"cross": V + "amethyst_cluster"}},
    "underfrost_portal_ns": {"render_type": "minecraft:translucent",
                             "textures": {"particle": O + "underfrost_portal", "portal": O + "underfrost_portal"},
                             "elements": [{"from": [0, 0, 6], "to": [16, 16, 10], "faces": {
                                 "north": {"uv": [0, 0, 16, 16], "texture": "#portal"},
                                 "south": {"uv": [0, 0, 16, 16], "texture": "#portal"}}}]},
    "underfrost_portal_ew": {"render_type": "minecraft:translucent",
                             "textures": {"particle": O + "underfrost_portal", "portal": O + "underfrost_portal"},
                             "elements": [{"from": [6, 0, 0], "to": [10, 16, 16], "faces": {
                                 "east": {"uv": [0, 0, 16, 16], "texture": "#portal"},
                                 "west": {"uv": [0, 0, 16, 16], "texture": "#portal"}}}]},
    "liquid_nitrogen": {"textures": {"particle": V + "water_still"}},
    "icicle_tip": {"parent": "minecraft:block/pointed_dripstone", "render_type": "minecraft:cutout", "textures": {"cross": O + "icicle_tip"}},
    "icicle_middle": {"parent": "minecraft:block/pointed_dripstone", "render_type": "minecraft:cutout",
                      "textures": {"cross": O + "icicle_middle"}},
    "icicle_base": {"parent": "minecraft:block/pointed_dripstone", "render_type": "minecraft:cutout", "textures": {"cross": O + "icicle_base"}},
    # Vanilla frosted ice is exactly a thin crust that cracks in four stages.
    **{f"thin_ice_{i}": {"parent": "minecraft:block/cube_all", "render_type": "minecraft:translucent",
                         "textures": {"all": V + f"frosted_ice_{i}"}} for i in range(4)},
}

SIMPLE_STATES = ["permafrost", "frost_slate", "cryo_quartz_ore", "relic_ice", "frostlight", "frost_crystal", "frozen_blaze",
                 "cryo_frame", "liquid_nitrogen"]
BLOCK_ITEMS = ["permafrost", "frost_slate", "cryo_quartz_ore", "relic_ice", "frostlight", "frost_crystal", "frozen_blaze",
               "cryo_frame", "cryo_geyser"]


def blockstates():
    out = {n: {"variants": {"": {"model": F("block/" + n)}}} for n in SIMPLE_STATES}
    out["frost_crystal_cluster"] = {"variants": {
        "facing=down": {"model": F("block/frost_crystal_cluster"), "x": 180},
        "facing=east": {"model": F("block/frost_crystal_cluster"), "x": 90, "y": 90},
        "facing=north": {"model": F("block/frost_crystal_cluster"), "x": 90},
        "facing=south": {"model": F("block/frost_crystal_cluster"), "x": 90, "y": 180},
        "facing=up": {"model": F("block/frost_crystal_cluster")},
        "facing=west": {"model": F("block/frost_crystal_cluster"), "x": 90, "y": 270}}}
    out["underfrost_portal"] = {"variants": {"axis=x": {"model": F("block/underfrost_portal_ns")},
                                             "axis=z": {"model": F("block/underfrost_portal_ew")}}}
    out["cryo_geyser"] = {"variants": {"phase=idle": {"model": F("block/cryo_geyser")},
                                       "phase=rumbling": {"model": F("block/cryo_geyser")},
                                       "phase=erupting": {"model": F("block/cryo_geyser_active")}}}
    out["icicle"] = {"variants": {f"part={p}": {"model": F(f"block/icicle_{p}")} for p in ("tip", "middle", "base")}}
    out["thin_ice"] = {"variants": {f"age={i}": {"model": F(f"block/thin_ice_{i}")} for i in range(4)}}
    return out


# Beasts with their own GeckoLib models (tools/mobs/*.py, Java in underfrost/beast): names and spawn eggs.
BEASTS = [
    ("lurker", "Underice Lurker", "Подлёдник"),
    ("nitrogen_slime", "Nitrogen Slime", "Азотный слизень"),
    ("frost_spirit", "Frost Spirit", "Морозный дух"),
    ("exile", "Exile", "Изгнанник"),
    ("nitrogen_strider", "Nitrogen Strider", "Азотный бродяга"),
    ("cryo_mite", "Cryo Mite", "Криоклещ"),
    ("chained_blaze", "Chained Blaze", "Скованный ифрит"),
    ("old_keeper", "Old Keeper", "Старый смотритель"),
    ("winter_heart", "Heart of Winter", "Сердце Зимы"),
    ("heart_golem", "Body of the Heart of Winter", "Тело Сердца Зимы"),
]


def item_models():
    out = {n: {"parent": F("block/" + n)} for n in BLOCK_ITEMS}
    gen = "minecraft:item/generated"
    out["frost_crystal_cluster"] = {"parent": gen, "textures": {"layer0": V + "amethyst_cluster"}}
    out["cryo_igniter"] = {"parent": gen, "textures": {"layer0": F("item/cryo_igniter")}}
    out["insulated_bucket"] = {"parent": gen, "textures": {"layer0": "minecraft:item/bucket", "layer1": F("item/insulated_bucket_band")}}
    out["liquid_nitrogen_bucket"] = {"parent": gen, "textures": {"layer0": "minecraft:item/bucket", "layer1": F("item/nitrogen_fill"),
                                                                 "layer2": F("item/insulated_bucket_band")}}
    out["icicle"] = {"parent": gen, "textures": {"layer0": F("item/icicle")}}
    out["thin_ice"] = {"parent": F("block/thin_ice_0")}
    out["ice_charge"] = {"parent": gen, "textures": {"layer0": "minecraft:item/snowball"}}
    out["frost_skeleton_spawn_egg"] = {"parent": "minecraft:item/template_spawn_egg"}
    out["frost_wraith_spawn_egg"] = {"parent": "minecraft:item/template_spawn_egg"}
    for name, _, _ in BEASTS:
        out[name + "_spawn_egg"] = {"parent": "minecraft:item/template_spawn_egg"}
    return out


# ------------------------------------------------------------------ loot, recipes, tags, advancements
SILK = {"condition": "minecraft:match_tool", "predicate": {"predicates": {"minecraft:enchantments": [
    {"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}]}}}


def loot_self(name):
    return {"type": "minecraft:block", "pools": [{"rolls": 1.0, "bonus_rolls": 0.0,
                                                  "entries": [{"type": "minecraft:item", "name": F(name)}],
                                                  "conditions": [{"condition": "minecraft:survives_explosion"}]}],
            "random_sequence": F("blocks/" + name)}


def loot_silk_or(name, other):
    children = [{"type": "minecraft:item", "conditions": [SILK], "name": F(name)}]
    if other:
        children.append(other)
    return {"type": "minecraft:block", "pools": [{"rolls": 1.0, "bonus_rolls": 0.0,
                                                  "entries": [{"type": "minecraft:alternatives", "children": children}]}],
            "random_sequence": F("blocks/" + name)}


BLOCK_LOOT = {
    "permafrost": loot_self("permafrost"),
    "frost_slate": loot_self("frost_slate"),
    "relic_ice": loot_self("relic_ice"),
    "frost_crystal": loot_self("frost_crystal"),
    "frost_crystal_cluster": loot_self("frost_crystal_cluster"),
    "cryo_frame": loot_self("cryo_frame"),
    "cryo_quartz_ore": loot_silk_or("cryo_quartz_ore", {"type": "minecraft:item", "name": "minecraft:quartz", "functions": [
        {"function": "minecraft:apply_bonus", "enchantment": "minecraft:fortune", "formula": "minecraft:ore_drops"},
        {"function": "minecraft:explosion_decay"}]}),
    "frostlight": loot_silk_or("frostlight", {"type": "minecraft:item", "name": "minecraft:glowstone_dust", "functions": [
        {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 2.0, "max": 4.0}, "add": False},
        {"function": "minecraft:apply_bonus", "enchantment": "minecraft:fortune", "formula": "minecraft:uniform_bonus_count",
         "parameters": {"bonusMultiplier": 1}},
        {"function": "minecraft:limit_count", "limit": {"min": 1.0, "max": 4.0}},
        {"function": "minecraft:explosion_decay"}]}),
    "frozen_blaze": loot_silk_or("frozen_blaze", None),
    "cryo_geyser": loot_silk_or("cryo_geyser", {"type": "minecraft:item", "name": F("permafrost")}),
    "icicle": loot_silk_or("icicle", None),
    "thin_ice": loot_silk_or("thin_ice", None),
}


def count_fn(lo, hi):
    return [{"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}, "add": False},
            {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",
             "count": {"type": "minecraft:uniform", "min": 0.0, "max": 1.0}}]


ENTITY_LOOT = {
    "frost_skeleton": {"type": "minecraft:entity", "random_sequence": F("entities/frost_skeleton"), "pools": [
        {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "minecraft:coal", "functions": count_fn(-1.0, 1.0)}]},
        {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "minecraft:bone", "functions": count_fn(0.0, 2.0)}]},
        {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "minecraft:wither_skeleton_skull"}],
         "conditions": [{"condition": "minecraft:killed_by_player"},
                        {"condition": "minecraft:random_chance_with_enchanted_bonus", "enchantment": "minecraft:looting",
                         "unenchanted_chance": 0.025, "enchanted_chance": {"type": "minecraft:linear", "base": 0.035,
                                                                            "per_level_above_first": 0.01}}]}]},
    "frost_wraith": {"type": "minecraft:entity", "random_sequence": F("entities/frost_wraith"), "pools": [
        {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "minecraft:ghast_tear", "functions": count_fn(0.0, 1.0)}]},
        {"rolls": 1.0, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "minecraft:gunpowder", "functions": count_fn(0.0, 2.0)}]}]},
}

RECIPES = {
    "cryo_frame": {"type": "minecraft:crafting_shaped", "category": "building", "pattern": ["OPO", "PCP", "OPO"],
                   "key": {"O": {"item": "minecraft:obsidian"}, "P": {"item": "minecraft:packed_ice"}, "C": {"item": F("frost_core")}},
                   "result": {"id": F("cryo_frame"), "count": 4}},
    "cryo_igniter": {"type": "minecraft:crafting_shapeless", "category": "equipment",
                     "ingredients": [{"item": "minecraft:iron_ingot"}, {"item": "minecraft:flint"}, {"item": F("frost_shard")}],
                     "result": {"id": F("cryo_igniter"), "count": 1}},
    "insulated_bucket": {"type": "minecraft:crafting_shapeless", "category": "equipment",
                         "ingredients": [{"item": "minecraft:bucket"}, {"tag": "minecraft:wool"}, {"item": F("frost_shard")}],
                         "result": {"id": F("insulated_bucket"), "count": 1}},
    "netherite_scrap_from_relic_ice_smelting": {"type": "minecraft:smelting", "category": "misc", "ingredient": {"item": F("relic_ice")},
                                               "result": {"id": "minecraft:netherite_scrap"}, "experience": 2.0, "cookingtime": 200},
    "netherite_scrap_from_relic_ice_blasting": {"type": "minecraft:blasting", "category": "misc", "ingredient": {"item": F("relic_ice")},
                                               "result": {"id": "minecraft:netherite_scrap"}, "experience": 2.0, "cookingtime": 100},
}
# Netherrack is out of reach with the Nether shut: the template copies on permafrost instead.
VANILLA_RECIPES = {
    "netherite_upgrade_smithing_template": {"type": "minecraft:crafting_shaped", "category": "misc",
                                            "key": {"#": {"item": "minecraft:diamond"}, "C": {"item": F("permafrost")},
                                                    "S": {"item": "minecraft:netherite_upgrade_smithing_template"}},
                                            "pattern": ["#S#", "#C#", "###"],
                                            "result": {"count": 2, "id": "minecraft:netherite_upgrade_smithing_template"}},
}

STONES = [F("permafrost"), F("frost_slate")]
TAGS = {
    data(NS, "tags", "block", "underfrost_ore_replaceables.json"): {"values": STONES + ["minecraft:packed_ice"]},
    data(NS, "tags", "block", "underfrost_carver_replaceables.json"): {"values": STONES + [
        "minecraft:snow_block", "minecraft:packed_ice", "minecraft:ice", "minecraft:gravel", "minecraft:soul_soil",
        "minecraft:soul_sand", "minecraft:powder_snow", F("cryo_quartz_ore"), F("frostlight"), F("frozen_blaze")]},
    data("minecraft", "tags", "block", "base_stone_overworld.json"): {"values": STONES},
    data("minecraft", "tags", "block", "stone_ore_replaceables.json"): {"values": STONES},
    data("minecraft", "tags", "block", "needs_diamond_tool.json"): {"values": [F("relic_ice"), F("cryo_frame")]},
    data("minecraft", "tags", "entity_type", "freeze_immune_entity_types.json"): {"values": [F("frost_skeleton"), F("frost_wraith")] + [
        {"id": F(n), "required": False} for n in ("lurker", "nitrogen_slime", "frost_spirit", "nitrogen_strider", "cryo_mite",
                                                   "old_keeper", "winter_heart", "heart_golem")]},
    data("minecraft", "tags", "entity_type", "skeletons.json"): {"values": [F("frost_skeleton")]},
    data("minecraft", "tags", "entity_type", "undead.json"): {"values": [F("frost_skeleton")]},
    data("minecraft", "tags", "damage_type", "damages_helmet.json"): {"values": [F("falling_icicle")]},
    # Bone fossils of the Nether stand in the soul valley instead (the vanilla structure, our biome added to its list).
    data("minecraft", "tags", "worldgen", "biome", "has_structure", "nether_fossil.json"): {"values": [F("frozen_soul_valley")]},
}
DAMAGE_TYPES = {
    "falling_icicle": {"message_id": "frostescalation.falling_icicle", "scaling": "when_caused_by_living_non_player", "exhaustion": 0.1},
}
PICKAXE = [F(n) for n in ["permafrost", "frost_slate", "cryo_quartz_ore", "relic_ice", "frost_crystal", "frost_crystal_cluster",
                          "frozen_blaze", "cryo_frame", "cryo_geyser", "icicle", "thin_ice"]]

# Ice and Fire: biome tags decide where its structures and creatures appear. Ours replace its lists.
IAF_TAGS = {
    "structure_gen/ice": ["dragon_peaks"], "structure_gen/mausoleum": ["dragon_peaks"],
    "entity_gen/troll": ["crystal_forest", "dragon_peaks"], "entity_gen/troll_snowy": ["crystal_forest", "dragon_peaks"],
    "ore_gen/sapphire": ["dragon_peaks"],
}
IAF_EMPTY = ["structure_gen/fire", "structure_gen/lightning", "structure_gen/graveyard", "structure_gen/cyclops_cave",
             "structure_gen/gorgon_temple", "structure_gen/hydra_cave", "structure_gen/pixie_village", "structure_gen/siren_island",
             "entity_gen/amphithere", "entity_gen/cockatrice", "entity_gen/deathworm", "entity_gen/hippocampus",
             "entity_gen/hippogryph", "entity_gen/hippogryph_black", "entity_gen/hippogryph_brown", "entity_gen/hippogryph_chestnut",
             "entity_gen/hippogryph_creamy", "entity_gen/hippogryph_dark_brown", "entity_gen/hippogryph_gray",
             "entity_gen/hippogryph_white", "entity_gen/sea_serpent", "entity_gen/stymphalian_bird", "entity_gen/wandering_cyclops",
             "entity_gen/troll_forest", "entity_gen/troll_mountain", "ore_gen/silver"]


def advancements():
    def adv(key, icon, criteria, frame="task"):
        return {"display": {"icon": {"id": icon}, "title": {"translate": f"advancements.{NS}.underfrost.{key}.title"},
                            "description": {"translate": f"advancements.{NS}.underfrost.{key}.description"},
                            "frame": frame, "show_toast": True, "announce_to_chat": True, "hidden": True},
                "criteria": criteria}
    return {
        "enter": adv("enter", F("cryo_frame"), {"entered": {"trigger": "minecraft:changed_dimension",
                                                             "conditions": {"to": F("underfrost")}}}, "goal"),
        "relic_ice": adv("relic_ice", F("relic_ice"), {"has": {"trigger": "minecraft:inventory_changed",
                                                                "conditions": {"items": [{"items": F("relic_ice")}]}}}),
        "frozen_blaze": adv("frozen_blaze", "minecraft:blaze_rod", {"has": {"trigger": "minecraft:inventory_changed",
                                                                             "conditions": {"items": [{"items": "minecraft:blaze_rod"}]}}}),
        "ice_dragon": dict(adv("ice_dragon", "minecraft:blue_ice", {"killed": {"trigger": "minecraft:player_killed_entity",
                                                                               "conditions": {"entity": [{"condition": "minecraft:entity_properties",
                                                                                                          "entity": "this",
                                                                                                          "predicate": {"type": "iceandfire:ice_dragon"}}]}}},
                               "challenge"), **{"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "iceandfire"}]}),
    }


# ------------------------------------------------------------------ language
LANG = {
    "block.frostescalation.permafrost": ("Permafrost", "Вечная мерзлота"),
    "block.frostescalation.frost_slate": ("Frost Slate", "Морозный сланец"),
    "block.frostescalation.cryo_quartz_ore": ("Cryo Quartz Ore", "Криокварцевая руда"),
    "block.frostescalation.relic_ice": ("Relic Ice", "Реликтовый лёд"),
    "block.frostescalation.frostlight": ("Frostlight", "Иней-свет"),
    "block.frostescalation.frost_crystal": ("Frost Crystal", "Морозный кристалл"),
    "block.frostescalation.frost_crystal_cluster": ("Frost Crystal Cluster", "Кластер морозных кристаллов"),
    "block.frostescalation.frozen_blaze": ("Frozen Blaze", "Вмёрзший ифрит"),
    "block.frostescalation.cryo_frame": ("Cryo Frame", "Криорамка"),
    "block.frostescalation.underfrost_portal": ("Underfrost Portal", "Портал в Нижнюю Стужу"),
    "block.frostescalation.cryo_geyser": ("Cryo Geyser", "Криогейзер"),
    "block.frostescalation.liquid_nitrogen": ("Liquid Nitrogen", "Жидкий азот"),
    "item.frostescalation.cryo_igniter": ("Cryo Igniter", "Криозапал"),
    "item.frostescalation.cryo_igniter.tooltip": ("Lights a cryo frame: the way down to the Underfrost",
                                                  "Зажигает криорамку — путь вниз, в Нижнюю Стужу"),
    "item.frostescalation.insulated_bucket": ("Insulated Bucket", "Утеплённое ведро"),
    "item.frostescalation.insulated_bucket.tooltip": ("The only bucket that holds liquid nitrogen",
                                                      "Только оно выдерживает жидкий азот"),
    "item.frostescalation.liquid_nitrogen_bucket": ("Liquid Nitrogen Bucket", "Ведро жидкого азота"),
    "item.frostescalation.liquid_nitrogen_bucket.tooltip": ("77 K. Do not spill it on yourself", "77 К. Не пролей на себя"),
    "item.frostescalation.ice_charge": ("Ice Charge", "Ледяной заряд"),
    "item.frostescalation.frost_skeleton_spawn_egg": ("Frost Skeleton Spawn Egg", "Яйцо призыва скелета Стужи"),
    "item.frostescalation.frost_wraith_spawn_egg": ("Frost Wraith Spawn Egg", "Яйцо призыва призрака Стужи"),
    "entity.frostescalation.frost_skeleton": ("Frost Skeleton", "Скелет Стужи"),
    "entity.frostescalation.frost_wraith": ("Frost Wraith", "Призрак Стужи"),
    "entity.frostescalation.ice_charge": ("Ice Charge", "Ледяной заряд"),
    "biome.frostescalation.nitrogen_sea": ("Nitrogen Sea", "Азотное море"),
    "biome.frostescalation.nitrogen_wastes": ("Nitrogen Wastes", "Азотные пустоши"),
    "biome.frostescalation.crystal_forest": ("Crystal Forest", "Хрустальный лес"),
    "biome.frostescalation.dragon_peaks": ("Dragon Peaks", "Драконьи пики"),
    "biome.frostescalation.ice_hummocks": ("Ice Hummocks", "Ледяные торосы"),
    "biome.frostescalation.frozen_soul_valley": ("Valley of Frozen Souls", "Долина замёрзших душ"),
    "block.frostescalation.icicle": ("Icicle", "Сосулька"),
    "subtitles.frostescalation.underfrost_portal_ambient": ("Cryo portal hums", "Гудит криопортал"),
    "subtitles.frostescalation.underfrost_portal_trigger": ("Cryo portal swells", "Криопортал нарастает"),
    "subtitles.frostescalation.underfrost_portal_travel": ("Passed through the cryo portal", "Переход через криопортал"),
    "subtitles.frostescalation.underfrost_portal_ignite": ("Cryo frame lights up", "Зажглась криорамка"),
    "block.frostescalation.thin_ice": ("Thin Ice", "Тонкий лёд"),
    "death.attack.frostescalation.falling_icicle": ("%1$s was impaled by a falling icicle", "%1$s пронзила падающая сосулька"),
    "death.attack.frostescalation.falling_icicle.player": ("%1$s was impaled by a falling icicle while fighting %2$s",
                                                           "%1$s пронзила падающая сосулька в бою с %2$s"),
    "itemGroup.frostescalation.underfrost": ("The Underfrost", "Нижняя Стужа"),
    "message.frostescalation.nether_sealed": ("The way to the Nether is sealed by ice. The way down lies through the Underfrost.",
                                              "Путь в Незер скован льдом. Вниз теперь ведёт Нижняя Стужа."),
    "message.frostescalation.bucket_cracks": ("The bucket freezes through: you need an insulated one",
                                              "Ведро промерзает насквозь — нужно утеплённое"),
    "message.frostescalation.igniter_no_frame": ("No whole cryo frame here", "Здесь нет целой криорамки"),
    "advancements.frostescalation.underfrost.enter.title": ("The Underfrost", "Нижняя Стужа"),
    "advancements.frostescalation.underfrost.enter.description": ("Go down through a cryo frame portal",
                                                                  "Спуститься через портал из криорамки"),
    "advancements.frostescalation.underfrost.relic_ice.title": ("Older Than Winter", "Старше зимы"),
    "advancements.frostescalation.underfrost.relic_ice.description": ("Dig out relic ice", "Добыть реликтовый лёд"),
    "advancements.frostescalation.underfrost.frozen_blaze.title": ("Fire on Ice", "Огонь во льду"),
    "advancements.frostescalation.underfrost.frozen_blaze.description": ("Get a blaze rod", "Добыть огненный стержень"),
    "advancements.frostescalation.underfrost.ice_dragon.title": ("Dragonslayer", "Драконоборец"),
    "advancements.frostescalation.underfrost.ice_dragon.description": ("Kill an ice dragon", "Убить ледяного дракона"),
}


def merge_lang():
    for name, en, ru in BEASTS:
        LANG[f"entity.{NS}.{name}"] = (en, ru)
        LANG[f"item.{NS}.{name}_spawn_egg"] = (en + " Spawn Egg", f"Яйцо призыва: {ru}")
    for idx, code in ((0, "en_us"), (1, "ru_ru")):
        path = os.path.join(ASSETS, "lang", code + ".json")
        current = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        for k, v in LANG.items():
            current[k] = v[idx]
        write(path, current)


def cold_sweat():
    """One dimension temperature line; biomes_datagen.py owns the biome lines, so nothing of ours lives there."""
    path = os.path.join(ROOT, "pack", "config", "coldsweat", "world.toml")
    text = open(path, encoding="utf-8").read()
    key = '"Dimension Temperatures" = '
    start = text.index(key)
    end = text.index("\n", start)
    line = key + f'[["{F("underfrost")}", -40, "f"]]'
    if text[start:end] != line:
        text = text[:start] + line + text[end:]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    WRITTEN.append(path)


# ------------------------------------------------------------------ Ice and Fire loot without eggs
def iaf_loot(jar):
    if not jar:
        print("no --iaf jar given: Ice and Fire loot overrides kept as they are")
        return
    z = zipfile.ZipFile(jar)

    def strip_eggs(node):
        if isinstance(node, dict):
            if node.get("type") in ("item", "minecraft:item") and "dragonegg" in str(node.get("name", "")):
                return None
            return {k: v for k, v in ((k, strip_eggs(v)) for k, v in node.items()) if v is not None}
        if isinstance(node, list):
            return [x for x in (strip_eggs(v) for v in node) if x is not None]
        return node

    only_with_iaf = {"neoforge:conditions": [{"type": "neoforge:mod_loaded", "modid": "iceandfire"}]}
    for color in ("fire", "ice", "lightning"):
        for sex in ("female", "male"):
            name = f"data/iceandfire/loot_table/entities/dragon/{color}_dragon_{sex}.json"
            loot = strip_eggs(json.loads(z.read(name)))
            assert "dragonegg" not in json.dumps(loot), name
            write(data("iceandfire", "loot_table", "entities", "dragon", f"{color}_dragon_{sex}.json"), {**only_with_iaf, **loot})
    template = {"type": "minecraft:item", "name": "minecraft:netherite_upgrade_smithing_template", "weight": 3}
    for name in ("ice_dragon_female_cave", "ice_dragon_male_cave", "ice_dragon_roost"):
        loot = strip_eggs(json.loads(z.read(f"data/iceandfire/loot_table/chest/{name}.json")))
        loot["pools"][0]["entries"].append(template)
        write(data("iceandfire", "loot_table", "chest", f"{name}.json"), {**only_with_iaf, **loot})


# ------------------------------------------------------------------ main
def main():
    iaf = None
    if "--iaf" in sys.argv:
        iaf = sys.argv[sys.argv.index("--iaf") + 1]

    write(data(NS, "dimension_type", "underfrost.json"), DIMENSION_TYPE)
    write(data(NS, "dimension", "underfrost.json"), {"type": F("underfrost"), "generator": {
        "type": "minecraft:noise", "settings": F("underfrost"), "biome_source": BIOME_SOURCE}})
    write(data(NS, "worldgen", "noise_settings", "underfrost.json"), NOISE_SETTINGS)
    for name, n in NOISES.items():
        write(data(NS, "worldgen", "noise", name + ".json"), n)
    for name, d in DENSITY.items():
        write(data(NS, "worldgen", "density_function", name + ".json"), d)
    write(data(NS, "worldgen", "configured_carver", "underfrost", "cave.json"), CARVER)
    for name, c in CONFIGURED.items():
        write(data(NS, "worldgen", "configured_feature", name + ".json"), c)
    for step, entries in PLACED.items():
        for (name, feature, mods) in entries:
            write(data(NS, "worldgen", "placed_feature", name + ".json"), placed(feature, *mods))
    for name, d in BIOME_DEFS.items():
        write(data(NS, "worldgen", "biome", name + ".json"), biome_json(name, d, PLACED))

    for name, m in BLOCK_MODELS.items():
        write(os.path.join(ASSETS, "models", "block", name + ".json"), m)
    for name, s in blockstates().items():
        write(os.path.join(ASSETS, "blockstates", name + ".json"), s)
    for name, m in item_models().items():
        write(os.path.join(ASSETS, "models", "item", name + ".json"), m)

    for name, l in BLOCK_LOOT.items():
        write(data(NS, "loot_table", "blocks", name + ".json"), l)
    for name, l in ENTITY_LOOT.items():
        write(data(NS, "loot_table", "entities", name + ".json"), l)
    for name, r in RECIPES.items():
        write(data(NS, "recipe", name + ".json"), r)
    for name, r in VANILLA_RECIPES.items():
        write(data("minecraft", "recipe", name + ".json"), r)
    for path, t in TAGS.items():
        write(path, t)
    for name, d in DAMAGE_TYPES.items():
        write(data(NS, "damage_type", name + ".json"), d)
    pick = data("minecraft", "tags", "block", "mineable", "pickaxe.json")
    current = json.load(open(pick, encoding="utf-8"))["values"] if os.path.exists(pick) else []
    write(pick, {"values": current + [b for b in PICKAXE if b not in current]})
    for tag, biomes in IAF_TAGS.items():
        write(data("iceandfire", "tags", "worldgen", "biome", tag + ".json"), {"replace": True, "values": [F(b) for b in biomes]})
    for tag in IAF_EMPTY:
        write(data("iceandfire", "tags", "worldgen", "biome", tag + ".json"), {"replace": True, "values": []})
    for name, a in advancements().items():
        write(data(NS, "advancement", "underfrost", name + ".json"), a)
    # Ice and Fire adds its own sapphire ore wherever #iceandfire:ore_gen/sapphire points (the dragon peaks, above);
    # adding it here as well would list the feature twice and the feature sorter would refuse the biome.
    merge_lang()
    cold_sweat()
    iaf_loot(iaf)
    print(f"{len(WRITTEN)} files written")


if __name__ == "__main__":
    main()
