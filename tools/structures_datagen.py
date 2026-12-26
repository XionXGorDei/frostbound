"""Settlements of the frozen world: dead villages, the raiders' fort (pillager outpost) and the manor (woodland mansion),
plus everything that was taken out of generation (ocean monuments, mod structures that do not fit).

Usage, from the repo root: python tools/structures_datagen.py
Templates live in structures_villages.py, structures_raiders.py and structures_manor.py; wear, pools, placement, loot and
diaries are here. Mod structures are switched off in pack/kubejs/data, the rest goes into the Frost Escalation resources."""
import json
import os
import zipfile

import structures_manor as manor
import structures_raiders as raiders
import structures_villages as villages
from ruins_datagen import (DAMAGED, ENCHANT_BOOK, F, FILLER, FOOD, FOREST, HILLS, LOWLAND, NS, PLAINS, RU_HILLS, RU_LOWLAND, TAIGA,
                           WINTER, chance_pool, dump, item, map_item, write_template)

RES = "mods/frost-escalation/src/main/resources"
DATA = f"{RES}/data/{NS}"
VANILLA = f"{RES}/data/minecraft"
MC_JAR = "mods/frost-escalation/build/moddev/artifacts/neoforge-21.1.268-client-extra-aka-minecraft-resources.jar"
PACK_DATA = "pack/kubejs/data"

# ------------------------------------------------------------------ what happened to them (DerelictProcessor.Wear)
WEAR = {
    "frozen": dict(ice=0.55, snow=8, roof_snow=0.8, indoor_snow=0.8, glass=0.4, roof=0.12, rot=0.02),
    "burnt": dict(charring=0.85, roof=0.6, holes=3.0, erosion=5, rot=0.08, glass=0.9, snow=3, roof_snow=0.15, loot=0.5),
    "plague": dict(boards=0.75, cobwebs=0.3, roof=0.05, rot=0.02, glass=0.1, snow=4, roof_snow=0.4),
    "abandoned": dict(roof=0.3, holes=2.4, erosion=2, rot=0.06, glass=0.5, cobwebs=0.15, snow=5, roof_snow=0.35, indoor_snow=0.3, loot=0.6),
    # raiders look after what they live in
    "fort": dict(ice=0.06, snow=3, roof_snow=0.45),
    "manor": dict(snow=3, roof_snow=0.25, cobwebs=0.05, glass=0.08),
    "manor_collapsed": dict(roof=0.7, holes=4.0, erosion=6, rot=0.05, glass=0.7, snow=5, roof_snow=0.3, indoor_snow=0.6, cobwebs=0.1),
    "manor_burnt": dict(charring=0.75, roof=0.55, holes=3.0, erosion=4, rot=0.05, glass=0.9, snow=3, roof_snow=0.1),
    "manor_iced": dict(ice=0.5, snow=7, roof_snow=0.8, indoor_snow=0.6, glass=0.3, roof=0.1),
}
FATES = ("frozen", "burnt", "plague", "abandoned")
YARDS = {
    "frozen": {"wood": 3, "sled": 3, "snowman": 2, "well": 2, "tree": 2, "hay": 1, "garden": 1},
    "burnt": {"barricade": 5, "tree": 3, "graves": 1, "well": 1, "hay": 1, "sled": 1},
    "plague": {"graves": 6, "pyre": 4, "well": 1, "tree": 2, "garden": 1},
    "abandoned": {"garden": 2, "well": 2, "wood": 2, "tree": 3, "hay": 2, "sled": 1, "graves": 1},
}
SQUARES = {
    "frozen": {"fir": 3, "well": 2, "bell": 1},
    "burnt": {"bell": 3, "well": 2},
    "plague": {"bell": 2, "well": 2},
    "abandoned": {"well": 3, "fir": 1, "bell": 1},
}
SPAWNS = {
    "frozen": [("stray", 60, 1, 3), ("skeleton", 15, 1, 2), ("zombie", 15, 1, 2)],
    "burnt": [("pillager", 45, 1, 3), ("vindicator", 20, 1, 1), ("skeleton", 20, 1, 2)],
    "plague": [("zombie_villager", 80, 2, 4), ("witch", 8, 1, 1), ("zombie", 12, 1, 2)],
    "abandoned": [("zombie", 30, 1, 2), ("stray", 25, 1, 2), ("spider", 25, 1, 2), ("skeleton", 15, 1, 2), ("witch", 5, 1, 1)],
    "fort": [("pillager", 5, 1, 2), ("vindicator", 1, 1, 1)],
    "manor": [("vindicator", 5, 1, 2), ("pillager", 4, 1, 2), ("witch", 1, 1, 1)],
}


# Regions Unexplored has a feature type of its own for most of its trees
RU_TREES = ("aspen_tree", "blackwood_tree", "dead_tree", "fallen_tree", "larch_tree", "lush_pine_tree", "rock", "sakura_tree",
            "small_oak_tree", "spire", "stripped_pine_tree", "tree_shrub")


def wear(name, fate=None):
    dump(f"{DATA}/worldgen/processor_list/settlements/{name}.json",
         {"processors": [{"processor_type": f"{NS}:derelict", "fate": fate or name, **WEAR[name]}]})


def pool(path, elements, fallback="minecraft:empty", projection="rigid"):
    """`elements`: (weight, template, wear or None)."""
    dump(f"{DATA}/worldgen/template_pool/{path}.json", {"fallback": fallback, "elements": [
        {"weight": w, "element": {"element_type": "minecraft:single_pool_element", "location": F(t),
                                  "processors": F(f"settlements/{p}") if p else "minecraft:empty", "projection": projection}}
        for (w, t, p) in elements]})


def structure(path, biomes, start, spawns, box, **settings):
    dump(path, {"type": f"{NS}:settlement", "biomes": biomes, "step": "surface_structures", "terrain_adaptation": "beard_thin",
                "spawn_overrides": {"monster": {"bounding_box": box, "spawns": [
                    {"type": "minecraft:" + t, "weight": w, "minCount": lo, "maxCount": hi} for (t, w, lo, hi) in SPAWNS[spawns]]}},
                "start_pool": F(start), **settings})


def templates():
    for group, items in (("villages/house", {k: f for k, (_, f) in villages.HOUSES.items()}),
                         ("villages/street", {k: f for k, (_, f) in villages.STREETS.items()}),
                         ("villages/yard", villages.YARDS), ("villages/square", villages.SQUARES),
                         ("raiders/fort", raiders.FORTS), ("raiders/manor", manor.MANOR)):
        for name, build in items.items():
            b = build()
            n = write_template(f"{DATA}/structure/{group}/{name}.nbt", b, b.entities())
            print(f"{group + '/' + name:<30} {b.sx}x{b.sz}x{b.sy}  {n:>5} blocks  {len(b.mobs):>2} mobs")


def worldgen():
    for name in WEAR:
        wear(name, "manor" if name.startswith("manor") else None)
    # dead villages: one set of templates, four fates through pool aliases
    pool("villages/streets", [(w, f"villages/street/{n}", None) for n, (w, _) in villages.STREETS.items()], projection="terrain_matching")
    pool("villages/lots", [(w, f"villages/house/{n}", None) for n, (w, _) in villages.HOUSES.items()])
    for fate in FATES:
        pool(f"villages/{fate}/squares", [(w, f"villages/square/{n}", fate) for n, w in SQUARES[fate].items()])
        pool(f"villages/{fate}/yards", [(w, f"villages/yard/{n}", fate) for n, w in YARDS[fate].items()])
        houses = [(w, f"villages/house/{n}", fate) for n, (w, _) in villages.HOUSES.items()]
        yards = [(w, f"villages/yard/{n}", fate) for n, w in YARDS[fate].items()]
        pool(f"villages/{fate}/lots", houses + yards, F(f"villages/{fate}/yards"))
        structure(f"{DATA}/worldgen/structure/dead_village_{fate}.json", f"#{NS}:has_structure/dead_village", f"villages/{fate}/squares",
                  fate, "piece", size=3, max_distance_from_center=64, radius=28, max_slope=7, max_wet=2, search=28,
                  pool_aliases=[{"type": "minecraft:direct", "alias": F("villages/lots"), "target": F(f"villages/{fate}/lots")}])
    dump(f"{DATA}/tags/worldgen/biome/has_structure/dead_village.json", {"values": PLAINS + TAIGA + WINTER + RU_LOWLAND})
    dump(f"{DATA}/tags/worldgen/structure/dead_villages.json", {"values": [F(f"dead_village_{fate}") for fate in FATES]})
    dump(f"{DATA}/worldgen/structure_set/dead_villages.json", {
        "structures": [{"structure": F(f"dead_village_{fate}"), "weight": 1} for fate in FATES],
        "placement": {"type": "minecraft:random_spread", "spacing": 28, "separation": 10, "salt": 1987650587,
                      "exclusion_zone": {"other_set": "minecraft:villages", "chunk_count": 11}}})
    # who gives way to whom: living villages, dead villages, the manor, forts, ruins; all of mine to other mods
    for name, sets in (("manor", [F("dead_villages")]), ("fort", [F("dead_villages"), "minecraft:woodland_mansions"]),
                       ("ruins", [F("dead_villages"), "minecraft:woodland_mansions", "minecraft:pillager_outposts"])):
        dump(f"{DATA}/tags/worldgen/structure_set/{name}_keep_away_from.json", {"values": sets})
    dump(f"{DATA}/tags/worldgen/structure_set/other_mods.json", {"values": [{"id": s, "required": False} for s in (
        "cataclysm:frosted_prison", "cataclysm:cursed_pyramid", "cataclysm:abandoned_structures",
        "mowziesmobs:umvuthana_groves", "mowziesmobs:frostmaw_spawns", "born_in_chaos_v1:firewell", "born_in_chaos_v1:mound_of_hounds",
        "born_in_chaos_v1:dark_tower_forest", "born_in_chaos_v1:dark_tower_plain", "born_in_chaos_v1:dark_tower_taiga",
        "born_in_chaos_v1:observation_tower_forest", "born_in_chaos_v1:observation_tower_plains")]})
    # what may not grow into a settlement (feature types, see SettlementStructure.cleared)
    dump(f"{DATA}/tags/worldgen/feature/kept_out_of_settlements.json", {"values": [
        "minecraft:tree", "minecraft:huge_brown_mushroom", "minecraft:huge_red_mushroom", "minecraft:forest_rock", "minecraft:ice_spike"
    ] + [{"id": f"regions_unexplored:{t}", "required": False} for t in RU_TREES]})
    # the fort
    pool("raiders/forts", [(1, f"raiders/fort/{n}", "fort") for n in raiders.FORTS])
    structure(f"{VANILLA}/worldgen/structure/pillager_outpost.json", f"#{NS}:has_structure/fort", "raiders/forts",
              "fort", "full", size=1, max_distance_from_center=40, radius=15, max_slope=5, search=30,
              keep_away_from=F("fort_keep_away_from"))
    dump(f"{DATA}/tags/worldgen/biome/has_structure/fort.json",
         {"values": unique(PLAINS + TAIGA + WINTER + RU_LOWLAND + HILLS + RU_HILLS + ["#minecraft:has_structure/pillager_outpost"])})
    # the manor: the centre is always lived in, each wing met its own end
    pool("raiders/manor_centres", [(1, "raiders/manor/centre", "manor")])
    pool("raiders/manor_court", [(1, "raiders/manor/court", "manor")])
    for side in ("east", "west"):
        pool(f"raiders/manor_{side}", [(w, f"raiders/manor/{room}_{side}", state) for room in ("dining", "library")
                                       for state, w in (("manor", 4), ("manor_collapsed", 2), ("manor_burnt", 2), ("manor_iced", 2))])
    structure(f"{VANILLA}/worldgen/structure/mansion.json", f"#{NS}:has_structure/manor", "raiders/manor_centres",
              "manor", "full", size=1, max_distance_from_center=60, radius=24, max_slope=7, search=48,
              keep_away_from=F("manor_keep_away_from"))
    dump(f"{DATA}/tags/worldgen/biome/has_structure/manor.json",
         {"values": unique(TAIGA + FOREST + [b for b in LOWLAND if "taiga" in str(b) or "forest" in str(b)]
                           + ["#minecraft:has_structure/woodland_mansion"])})
    vanilla_set("woodland_mansions", spacing=56, separation=16,
                exclusion_zone={"other_set": "minecraft:villages", "chunk_count": 10})
    vanilla_set("pillager_outposts", frequency=0.4)


def unique(values):
    out = []
    for v in values:
        if v not in out:
            out.append(v)
    return out


# ------------------------------------------------------------------ taken out of generation
def vanilla(path):
    with zipfile.ZipFile(MC_JAR) as z:
        return json.loads(z.read(f"data/minecraft/{path}.json"))


def vanilla_set(name, empty=False, **placement):
    s = vanilla(f"worldgen/structure_set/{name}")
    s["placement"].update(placement)
    if empty:
        s["structures"] = []
    dump(f"{VANILLA}/worldgen/structure_set/{name}.json", s)


BIC = ["clown_caravan_plains", "clown_caravan_taiga", "clown_caravan_savanna", "farm", "infernal_pumpkin"] + [
    "grave_" + n for n in ("2003wise", "2_dling", "d_4rk_devil_x", "darktitan", "derivas", "euthymia", "feral", "fubuki_banzai",
                           "memesus", "mike_and_rory", "nino_4416", "orion", "petasi", "plug", "rotborne", "somfunambulist", "tem_187",
                           "the_gentleman_frog")] + ["gravecarrionexe"]
REMOVED = {"born_in_chaos_v1": BIC, "cataclysm": ["amethyst_nest", "desert_structures"]}


def removals():
    vanilla_set("ocean_monuments", empty=True)
    # An empty set keeps its placement: the codec wants one, and other sets may measure their distance to it.
    for ns, names in REMOVED.items():
        for name in names:
            dump(f"{PACK_DATA}/{ns}/worldgen/structure_set/{name}.json", {"structures": [], "placement": {
                "type": "minecraft:random_spread", "spacing": 100, "separation": 10, "salt": 1}})


# ------------------------------------------------------------------ loot
def book(key, title, author, pages, weight=1):
    return item("written_book", weight, functions=[
        {"function": "minecraft:set_book_cover", "title": title, "author": author},
        {"function": "minecraft:set_written_book_pages", "mode": "replace_all",
         "pages": [{"translate": f"book.{NS}.{key}.{i + 1}"} for i in range(pages)]},
        {"function": "minecraft:set_name", "target": "item_name", "name": {"translate": f"book.{NS}.{key}.title"}},
    ])


def table(path, *pools):
    dump(f"{DATA}/loot_table/{path}.json", {"type": "minecraft:chest", "pools": list(pools)})


def filler(lo, hi, extra=()):
    return {"rolls": {"type": "minecraft:uniform", "min": lo, "max": hi}, "entries": FILLER + list(extra)}


def diary(key, weight=1):
    title, author, pages = BOOKS[key][0]["title"], BOOKS[key][1], len(BOOKS[key][0]["pages"])
    return book(key, title, author, pages, weight)


def loot():
    warm = [item("leather_boots", 2, functions=DAMAGED), item("leather_chestplate", 2, functions=DAMAGED), item("leather_helmet", 2, functions=DAMAGED),
            item("leather", 3, (1, 4)), item("white_wool", 3, (1, 4)), item("rabbit_hide", 2, (1, 4))]
    fuel = [item("coal", 3, (2, 7)), item("charcoal", 3, (3, 8))]
    special = {
        "frozen": [chance_pool(0.6, *warm), chance_pool(0.25, *fuel), chance_pool(0.15, item("snowball", count=(4, 12)))],
        "burnt": [chance_pool(0.6, item("charcoal", count=(4, 10))), chance_pool(0.3, item("arrow", count=(3, 9))),
                  chance_pool(0.3, item("iron_nugget", count=(3, 9)))],
        "plague": [chance_pool(0.4, item("glass_bottle", count=(1, 3))), chance_pool(0.25, item("fermented_spider_eye"), item("brown_mushroom", count=(1, 4))),
                   chance_pool(0.15, item("golden_apple")), chance_pool(0.3, *warm)],
        "abandoned": [chance_pool(0.4, *warm), chance_pool(0.3, *fuel), chance_pool(0.25, item("rotten_flesh", count=(1, 4)))],
    }
    hall = {
        "frozen": [chance_pool(0.7, item(F("firebrick"), count=(2, 6))), chance_pool(0.2, item(F("frost_core")))],
        "burnt": [chance_pool(0.6, item("iron_sword", functions=DAMAGED), item("shield", functions=DAMAGED), item("crossbow", functions=DAMAGED))],
        "plague": [chance_pool(0.6, item("golden_apple", count=(1, 2))), chance_pool(0.5, item("golden_carrot", count=(2, 4)))],
        "abandoned": [chance_pool(0.8, map_item("on_old_maps", "old_map")), chance_pool(0.4, item("compass"))],
    }
    for fate in FATES:
        table(f"villages/home_{fate}", chance_pool(0.5, *FOOD), *special[fate],
              chance_pool(0.2, item("emerald", count=(1, 2))), chance_pool(0.2, item(F("scrap_metal"), count=(1, 3))),
              chance_pool(0.06, diary(f"village_{fate}")), filler(1, 3))
        table(f"villages/hall_{fate}", chance_pool(1, diary(f"village_{fate}")), *hall[fate],
              chance_pool(0.6, item("emerald", count=(2, 6))), chance_pool(0.4, item("gold_ingot", count=(1, 3))),
              chance_pool(0.25, item("book", functions=ENCHANT_BOOK)), chance_pool(0.35, map_item("on_old_maps", "old_map")), filler(2, 3))
    table("villages/barn", chance_pool(0.8, item("wheat", count=(3, 9)), item("hay_block", count=(1, 3))),
          chance_pool(0.6, item("wheat_seeds", 2, (2, 6)), item("carrot", 2, (1, 4)), item("potato", 2, (2, 5)), item("beetroot_seeds", 1, (2, 5))),
          chance_pool(0.4, item("lead")), chance_pool(0.15, item("saddle")), chance_pool(0.4, *FOOD), filler(0, 2))
    table("villages/smithy", chance_pool(0.8, item("iron_ingot", count=(1, 4))), chance_pool(0.6, item("coal", count=(4, 10))),
          chance_pool(0.4, item("iron_pickaxe", functions=DAMAGED), item("iron_axe", functions=DAMAGED), item("iron_sword", functions=DAMAGED)),
          chance_pool(0.25, item("iron_boots", functions=DAMAGED), item("iron_helmet", functions=DAMAGED), item("chainmail_chestplate", functions=DAMAGED)),
          chance_pool(0.5, item(F("scrap_metal"), count=(2, 6))), chance_pool(0.3, item(F("firebrick"), count=(2, 5))),
          chance_pool(0.08, item("diamond")))
    table("villages/chapel", chance_pool(0.8, item("candle", count=(2, 6))), chance_pool(0.5, item("gold_nugget", count=(3, 9))),
          chance_pool(0.3, item("book", functions=ENCHANT_BOOK)), chance_pool(0.15, item("golden_apple")),
          chance_pool(0.4, item("emerald", count=(1, 3))), filler(0, 2))
    table("villages/watch", chance_pool(0.7, item("arrow", count=(4, 12))), chance_pool(0.4, item("bow", functions=DAMAGED), item("crossbow", functions=DAMAGED)),
          chance_pool(0.3, item("spyglass")), chance_pool(0.5, *FOOD), chance_pool(0.3, map_item("on_old_maps", "old_map")), filler(0, 2))
    table("villages/present", {"rolls": {"type": "minecraft:uniform", "min": 2, "max": 3}, "entries": [
        item("cookie", 4, (2, 6)), item("firework_rocket", 3, (2, 5)), item("cake", 1), item("golden_apple", 1), item("sweet_berries", 3, (3, 8)),
        item("honey_bottle", 1), item("pumpkin_pie", 2, (1, 2)), item("goat_horn", 1), item("music_disc_strad", 1)]})
    # raiders
    table("raiders/fort_supplies", chance_pool(0.8, item("arrow", count=(4, 14))), chance_pool(0.6, *FOOD), chance_pool(0.5, *fuel),
          chance_pool(0.35, item("crossbow", functions=DAMAGED)), chance_pool(0.4, *warm), chance_pool(0.3, item(F("scrap_metal"), count=(2, 5))),
          chance_pool(0.3, item("dark_oak_log", count=(2, 6)), item("spruce_log", count=(3, 8))), filler(0, 2))
    table("raiders/fort_chief", chance_pool(0.35, diary("fort_orders")), chance_pool(0.8, item("emerald", count=(2, 6))),
          chance_pool(0.5, item("iron_ingot", count=(2, 5)), item("gold_ingot", count=(1, 4))), chance_pool(0.35, item("ominous_bottle")),
          chance_pool(0.3, item("goat_horn")), chance_pool(0.3, item("crossbow", functions=ENCHANT_BOOK)), chance_pool(0.25, item("experience_bottle", count=(2, 5))),
          chance_pool(0.25, item("sentry_armor_trim_smithing_template", count=(1, 2))), chance_pool(0.4, map_item("on_old_maps", "old_map")),
          chance_pool(0.15, item(F("thermal_element"))), chance_pool(0.12, item("diamond", count=(1, 2))))
    table("raiders/manor_room", chance_pool(0.6, *warm), chance_pool(0.5, item("emerald", count=(1, 4))), chance_pool(0.3, item("gold_ingot", count=(1, 4))),
          chance_pool(0.25, item("book", functions=ENCHANT_BOOK)), chance_pool(0.15, item("music_disc_cat"), item("music_disc_13")),
          chance_pool(0.2, item("name_tag")), chance_pool(0.15, item("vex_armor_trim_smithing_template")), filler(1, 2))
    table("raiders/manor_kitchen", {"rolls": {"type": "minecraft:uniform", "min": 2, "max": 4}, "entries": FOOD + [
        item("cooked_beef", 2, (1, 4)), item("cooked_mutton", 2, (1, 4)), item("golden_carrot", 1, (1, 3)), item("pumpkin_pie", 1, (1, 2))]},
          chance_pool(0.5, *fuel))
    table("raiders/manor_study", chance_pool(0.8, diary("manor_diary")), chance_pool(0.7, item("book", functions=ENCHANT_BOOK)),
          chance_pool(0.5, map_item("boiler_houses", "boiler_map", 12)), chance_pool(0.5, item("paper", count=(2, 6))), chance_pool(0.3, item("clock"), item("spyglass")),
          chance_pool(0.4, item("lapis_lazuli", count=(3, 9))), chance_pool(0.4, item(F("old_circuit"), count=(1, 3))))
    table("raiders/manor_attic", chance_pool(1, item("book", functions=ENCHANT_BOOK)), chance_pool(0.6, item("experience_bottle", count=(3, 8))),
          chance_pool(0.6, item("diamond", count=(1, 3))), chance_pool(0.4, item(F("frost_core"))), chance_pool(0.5, item("vex_armor_trim_smithing_template")),
          chance_pool(0.3, item("enchanted_golden_apple", 1), item("golden_apple", 6, (1, 2))), chance_pool(0.4, item("ender_pearl", count=(1, 3))))
    table("raiders/manor_armoury", chance_pool(0.8, item("iron_axe", functions=ENCHANT_BOOK), item("iron_sword", functions=ENCHANT_BOOK), item("crossbow", functions=ENCHANT_BOOK)),
          chance_pool(0.6, item("iron_chestplate", functions=DAMAGED), item("iron_leggings", functions=DAMAGED), item("chainmail_leggings", functions=DAMAGED)),
          chance_pool(0.7, item("arrow", count=(8, 20))), chance_pool(0.6, item("iron_ingot", count=(2, 6))), chance_pool(0.2, item("diamond_axe", functions=DAMAGED)))


# ------------------------------------------------------------------ diaries: (English, signature, Russian)
BOOKS = {
    "village_frozen": (
        {"title": "Elder's log", "pages": [
            "December 14. The river froze to the bottom. The mill has stopped. We burn the fences.",
            "December 22. Eleven degrees indoors with the stove red hot. The children sleep in the bathhouse, it holds heat best.",
            "December 31. We dressed the fir anyway. Put out what presents there were. Nobody has come out to fetch them yet.\n\nIt is very quiet."]},
        "I. K.",
        {"title": "Журнал старосты", "pages": [
            "14 декабря. Река промёрзла до дна. Мельница встала. Топим заборами.",
            "22 декабря. В избе одиннадцать градусов при красной печи. Детей уложили в бане, она держит тепло лучше всего.",
            "31 декабря. Ёлку всё равно нарядили. Разложили подарки, какие были. За ними пока никто не вышел.\n\nОчень тихо."]}),
    "village_burnt": (
        {"title": "Burnt notebook", "pages": [
            "They came for the coal. We gave them half. They came back for the other half.",
            "The gate is blocked with carts. The bell is the signal: if it rings at night, everyone runs to the hall.",
            "The bell is ringing."]},
        "M.",
        {"title": "Обгоревшая тетрадь", "pages": [
            "Приходили за углём. Отдали половину. Вернулись за второй.",
            "Ворота завалили телегами. Сигнал — колокол: если зазвонит ночью, все бегут в общинный дом.",
            "Звонит."]}),
    "village_plague": (
        {"title": "Healer's notes", "pages": [
            "Day 3. Seven sick. Fever, grey skin, they stop feeling the cold. That last one worries me most.",
            "Day 9. We board up the windows of the houses where it has been. From outside, so nobody comes out.",
            "Day 16. The graves do not hold them. We burn the dead now.\n\nI have stopped feeling the cold."]},
        "Healer",
        {"title": "Записи лекаря", "pages": [
            "День 3. Больны семеро. Жар, серая кожа, перестают чувствовать холод. Последнее пугает больше всего.",
            "День 9. Окна в домах, где побывала хворь, забиваем досками. Снаружи, чтобы никто не вышел.",
            "День 16. Могилы их не держат. Теперь мёртвых сжигаем.\n\nЯ перестал чувствовать холод."]}),
    "village_abandoned": (
        {"title": "Letter on the table", "pages": [
            "To whoever finds this: we did not die, we left. South, along the old railway.",
            "Take what you need. The stove in the hall still draws well, just clear the snow from the chimney.",
            "If you meet our people, tell them the dog came back. We waited for two days, but she would not go with us."]},
        "Those who left",
        {"title": "Письмо на столе", "pages": [
            "Тому, кто найдёт: мы не умерли, мы ушли. На юг, вдоль старой железной дороги.",
            "Берите что нужно. Печь в общинном доме тянет хорошо, только снег из трубы выгребите.",
            "Встретите наших — скажите, что собака вернулась. Мы ждали два дня, но она с нами не пошла."]}),
    "fort_orders": (
        {"title": "Orders", "pages": [
            "Keep the fires on the gate burning day and night. Let them see us from afar and bring the coal themselves.",
            "Do not feed the iron one. It does not eat. Whoever has been giving it bread owes me bread."]},
        "Chief",
        {"title": "Приказ по форту", "pages": [
            "Огни на воротах жечь днём и ночью. Пусть видят издалека и везут уголь сами.",
            "Железного не кормить. Он не ест. Кто носил ему хлеб — тот должен мне хлеб."]}),
    "manor_diary": (
        {"title": "Master's diary", "pages": [
            "The guests came for the holidays and stayed: the road is gone. Forty people. Food for nine.",
            "The east wing is closed. The servants say someone walks there. The servants are right.",
            "He in the attic promised it would be warm. He asked for very little. I have signed.",
            "It is not warm."]},
        "Count V.",
        {"title": "Дневник хозяина", "pages": [
            "Гости приехали на праздники и остались: дороги больше нет. Сорок человек. Еды на девятерых.",
            "Дальнее крыло закрыли. Прислуга говорит, там кто-то ходит. Прислуга права.",
            "Тот, что на чердаке, обещал тепло. Просил совсем немного. Я подписал.",
            "Тепла нет."]}),
}


def lang():
    for i, code in ((0, "en_us"), (2, "ru_ru")):
        path = f"{RES}/assets/{NS}/lang/{code}.json"
        with open(path, encoding="utf-8") as f:
            words = json.load(f)
        for key, texts in BOOKS.items():
            words[f"book.{NS}.{key}.title"] = texts[i]["title"]
            for n, page in enumerate(texts[i]["pages"]):
                words[f"book.{NS}.{key}.{n + 1}"] = page
        dump(path, words)


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    templates()
    worldgen()
    removals()
    loot()
    lang()


if __name__ == "__main__":
    main()
