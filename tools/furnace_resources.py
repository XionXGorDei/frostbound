#!/usr/bin/env python3
"""Resources of the settlement furnace blocks: blockstates, block and item models, loot tables, tags, names.

Usage: python tools/furnace_resources.py [repo_dir]   (furnace_model.py calls it too)
The formed machine's models are written by furnace_model.py, the textures by furnace_art.py. Shared files (the
pickaxe tag, the lang files) only get our keys added or updated; everything else in them stays as it is.
"""
import json
import os
import sys

NS = "frostescalation"
FE = NS + ":block/"
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}
KINDS = ["firebrick", "casing", "grate", "flue"]
BLOCKS = ["furnace_heart", "furnace_firebrick", "furnace_casing", "furnace_grate", "furnace_flue", "furnace_part"]

NAMES = {
    "ru_ru": {
        "block.frostescalation.furnace_heart": "Сердце печи",
        "block.frostescalation.furnace_firebrick": "Огнеупорная кладка",
        "block.frostescalation.furnace_casing": "Котловая обшивка",
        "block.frostescalation.furnace_grate": "Колосник",
        "block.frostescalation.furnace_flue": "Дымоход",
        "block.frostescalation.furnace_part": "Печь поселения",
        "item.frostescalation.furnace_heart.tooltip": "Сердце печи поселения. Поставь, собери вокруг по схеме и кликни по нему пустой рукой.",
        "item.frostescalation.furnace_heart.tier": "Тир печи: T%s",
        "container.frostescalation.settlement_furnace": "Печь поселения",
        "message.frostescalation.furnace.formed": "Печь поселения собрана",
        "message.frostescalation.furnace.missing": "Печь не собрана. Не хватает:",
        "message.frostescalation.furnace.upgrade_missing": "Не хватает деталей для улучшения",
        "message.frostescalation.furnace.upgraded": "Печь улучшена до T%s",
        "gui.frostescalation.furnace.no_draft": "Нет тяги",
        "gui.frostescalation.furnace.no_room": "Нет помещения",
        "gui.frostescalation.furnace.warming": "греется",
        "gui.frostescalation.furnace.cooling": "остывает",
        "gui.frostescalation.furnace.holding": "держит тепло",
        "gui.frostescalation.furnace.too_weak": "мощности мало",
        "gui.frostescalation.furnace.out": "печь погасла",
        "gui.frostescalation.furnace.outside": "снаружи %s",
        "gui.frostescalation.furnace.heat_lost": "тепло уходит на улицу",
        "gui.frostescalation.furnace.air": "Воздух %s / %s",
        "gui.frostescalation.furnace.leaks": "Утечки: %s",
        "gui.frostescalation.furnace.no_leaks": "Утечек нет",
        "gui.frostescalation.furnace.max_tier": "Высший тир",
        "gui.frostescalation.furnace.upgrade": "Улучшить до T%s",
        "gui.frostescalation.furnace.tip.room": "Воздух в помещении: %s °C",
        "gui.frostescalation.furnace.tip.no_room": "Помещения нет: вокруг печи открытое небо",
        "gui.frostescalation.furnace.tip.outside": "Снаружи: %s °C, с метелью и Ледяной ночью",
        "gui.frostescalation.furnace.tip.power": "Огонь: %s%% от полной силы",
        "gui.frostescalation.furnace.tip.no_draft": "Верх дымохода должен видеть небо: нарастите трубу сквозь крышу",
        "gui.frostescalation.furnace.tip.heat": "Жар топки: %s%%",
        "gui.frostescalation.furnace.tip.fuel": "Топливо в топке: осталось %s%%",
        "gui.frostescalation.furnace.tip.fuel_hint": "Любое горючее. Можно подавать воронкой и трубами",
        "gui.frostescalation.furnace.tip.air": "Воздух: %s из %s блоков, до %s блоков от печи",
        "gui.frostescalation.furnace.tip.capped": "Помещение больше предела тира: тепло уходит в остальной объём",
        "gui.frostescalation.furnace.tip.air_hint": "Чем больше воздуха, тем дольше прогрев",
        "gui.frostescalation.furnace.tip.leaks": "Куда уходит тепло:",
        "gui.frostescalation.furnace.tip.leak_open": "Открытые проёмы: %s",
        "gui.frostescalation.furnace.tip.leak_gaps": "Щели (заборы, решётки, листва): %s",
        "gui.frostescalation.furnace.tip.leak_thin": "Двери, люки, стеклянные панели: %s",
        "gui.frostescalation.furnace.tip.leak_glass": "Стекло, лёд, металл: %s",
        "gui.frostescalation.furnace.tip.sealed": "Помещение замкнуто: тепло уходит только сквозь стены",
        "gui.frostescalation.furnace.tip.thermometer": "Термометр помещения",
        "gui.frostescalation.furnace.tip.thermometer_hint": "Синее — ниже +10 °C, уже холодно. Метка — +20 °C: тут печь сбавляет огонь",
        "gui.frostescalation.furnace.tip.upgrade": "Улучшить до T%s. Нужно:",
        "gui.frostescalation.furnace.tip.max_tier": "Эта печь уже на высшем тире",
    },
    "en_us": {
        "block.frostescalation.furnace_heart": "Furnace Heart",
        "block.frostescalation.furnace_firebrick": "Firebrick Masonry",
        "block.frostescalation.furnace_casing": "Boiler Casing",
        "block.frostescalation.furnace_grate": "Firebox Grate",
        "block.frostescalation.furnace_flue": "Flue Pipe",
        "block.frostescalation.furnace_part": "Settlement Furnace",
        "item.frostescalation.furnace_heart.tooltip": "Heart of the settlement furnace. Place it, build the pattern around it and click it with an empty hand.",
        "item.frostescalation.furnace_heart.tier": "Furnace tier: T%s",
        "container.frostescalation.settlement_furnace": "Settlement Furnace",
        "message.frostescalation.furnace.formed": "The settlement furnace is assembled",
        "message.frostescalation.furnace.missing": "The furnace is not complete. Missing:",
        "message.frostescalation.furnace.upgrade_missing": "Not enough parts for the upgrade",
        "message.frostescalation.furnace.upgraded": "Furnace upgraded to T%s",
        "gui.frostescalation.furnace.no_draft": "No draft",
        "gui.frostescalation.furnace.no_room": "No room",
        "gui.frostescalation.furnace.warming": "warming",
        "gui.frostescalation.furnace.cooling": "cooling",
        "gui.frostescalation.furnace.holding": "holding heat",
        "gui.frostescalation.furnace.too_weak": "not enough power",
        "gui.frostescalation.furnace.out": "fire is out",
        "gui.frostescalation.furnace.outside": "outside %s",
        "gui.frostescalation.furnace.heat_lost": "heat goes outside",
        "gui.frostescalation.furnace.air": "Air %s / %s",
        "gui.frostescalation.furnace.leaks": "Leaks: %s",
        "gui.frostescalation.furnace.no_leaks": "No leaks",
        "gui.frostescalation.furnace.max_tier": "Highest tier",
        "gui.frostescalation.furnace.upgrade": "Upgrade to T%s",
        "gui.frostescalation.furnace.tip.room": "Air in the room: %s °C",
        "gui.frostescalation.furnace.tip.no_room": "No room: open sky around the furnace",
        "gui.frostescalation.furnace.tip.outside": "Outside: %s °C, blizzard and Frost Night included",
        "gui.frostescalation.furnace.tip.power": "Fire: %s%% of full strength",
        "gui.frostescalation.furnace.tip.no_draft": "The top of the flue must see the sky: extend the pipe through the roof",
        "gui.frostescalation.furnace.tip.heat": "Firebox heat: %s%%",
        "gui.frostescalation.furnace.tip.fuel": "Fuel in the firebox: %s%% left",
        "gui.frostescalation.furnace.tip.fuel_hint": "Any fuel. Hoppers and pipes can feed it",
        "gui.frostescalation.furnace.tip.air": "Air: %s of %s blocks, up to %s blocks from the furnace",
        "gui.frostescalation.furnace.tip.capped": "The room is bigger than the tier allows: heat escapes into the rest",
        "gui.frostescalation.furnace.tip.air_hint": "More air takes longer to warm up",
        "gui.frostescalation.furnace.tip.leaks": "Where the heat goes:",
        "gui.frostescalation.furnace.tip.leak_open": "Open gaps: %s",
        "gui.frostescalation.furnace.tip.leak_gaps": "Leaky blocks (fences, bars, leaves): %s",
        "gui.frostescalation.furnace.tip.leak_thin": "Doors, trapdoors, glass panes: %s",
        "gui.frostescalation.furnace.tip.leak_glass": "Glass, ice, metal: %s",
        "gui.frostescalation.furnace.tip.sealed": "The room is sealed: heat only goes through the walls",
        "gui.frostescalation.furnace.tip.thermometer": "Room thermometer",
        "gui.frostescalation.furnace.tip.thermometer_hint": "Blue is below +10 °C, already cold. The mark is +20 °C: there the furnace turns the fire down",
        "gui.frostescalation.furnace.tip.upgrade": "Upgrade to T%s. Needs:",
        "gui.frostescalation.furnace.tip.max_tier": "This furnace is at the highest tier",
    },
}

# Insulation classes (data/frostescalation/tags/block/insulation/*.json); not listed = stone (0.4).
INSULATION = {
    "excellent": ["#minecraft:wool", "#minecraft:wool_carpets", "minecraft:hay_block", "minecraft:dried_kelp_block",
                  "minecraft:moss_carpet"],
    "good": ["minecraft:snow_block", "minecraft:powder_snow", "#minecraft:dirt", "minecraft:clay", "minecraft:farmland",
             "minecraft:dirt_path", "minecraft:mud", "minecraft:packed_mud", "minecraft:mud_bricks", "#minecraft:logs",
             "minecraft:bamboo_block", "minecraft:stripped_bamboo_block"],
    "wood": ["#minecraft:planks", "#minecraft:wooden_slabs", "#minecraft:wooden_stairs", "minecraft:bookshelf",
             "minecraft:chiseled_bookshelf", "minecraft:barrel", "minecraft:crafting_table", "minecraft:note_block",
             "minecraft:jukebox", "minecraft:composter"],
    "poor": ["#c:glass_blocks", "#minecraft:ice", "#c:storage_blocks/iron", "#c:storage_blocks/gold",
             "#c:storage_blocks/copper", "minecraft:cut_copper", "minecraft:exposed_copper", "minecraft:weathered_copper",
             "minecraft:oxidized_copper", "minecraft:waxed_copper_block", "minecraft:iron_trapdoor"],
    "thin": ["#minecraft:doors", "#minecraft:trapdoors", "#c:glass_panes"],
    "leaky": ["#minecraft:fences", "#minecraft:fence_gates", "#minecraft:walls", "minecraft:iron_bars", "minecraft:chain",
              "#minecraft:leaves", "minecraft:scaffolding", "minecraft:cobweb", "minecraft:bamboo"],
}


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def write(repo):
    res = os.path.join(repo, "mods/frost-escalation/src/main/resources")
    assets = os.path.join(res, "assets", NS)
    data = os.path.join(res, "data", NS)

    # blockstates
    heart = {}
    for facing, y in FACINGS.items():
        for formed in ("false", "true"):
            for lit in ("false", "true"):
                key = f"facing={facing},formed={formed},lit={lit}"
                model = FE + ("furnace_part_casing" if formed == "true" else "furnace_heart")
                heart[key] = {"model": model, **({"y": y} if y and formed == "false" else {})}
    write_json(os.path.join(assets, "blockstates/furnace_heart.json"), {"variants": heart})
    write_json(os.path.join(assets, "blockstates/furnace_part.json"),
               {"variants": {f"kind={k}": {"model": FE + f"furnace_part_{k}"} for k in KINDS}})
    for name in ("furnace_firebrick", "furnace_casing", "furnace_grate", "furnace_flue"):
        write_json(os.path.join(assets, f"blockstates/{name}.json"), {"variants": {"": {"model": FE + name}}})

    # block models
    models = os.path.join(assets, "models/block")
    write_json(os.path.join(models, "furnace_heart.json"), {"parent": "minecraft:block/orientable", "textures": {
        "top": FE + "furnace_casing_top", "front": FE + "furnace_heart_front", "side": FE + "furnace_casing"}})
    write_json(os.path.join(models, "furnace_firebrick.json"),
               {"parent": "minecraft:block/cube_all", "textures": {"all": FE + "furnace_firebrick"}})
    write_json(os.path.join(models, "furnace_casing.json"), {"parent": "minecraft:block/cube_column", "textures": {
        "end": FE + "furnace_casing_top", "side": FE + "furnace_casing"}})
    write_json(os.path.join(models, "furnace_grate.json"), {"parent": "minecraft:block/cube_column", "textures": {
        "end": FE + "furnace_casing_top", "side": FE + "furnace_grate"}})
    side = {"texture": "#side", "uv": [4, 0, 12, 16]}
    write_json(os.path.join(models, "furnace_flue.json"), {
        "parent": "minecraft:block/block",
        "textures": {"particle": FE + "furnace_flue_side", "side": FE + "furnace_flue_side", "end": FE + "furnace_flue_top"},
        "elements": [{"from": [4, 0, 4], "to": [12, 16, 12], "faces": {
            "north": side, "south": side, "east": side, "west": side,
            "up": {"texture": "#end", "uv": [4, 4, 12, 12], "cullface": "up"},
            "down": {"texture": "#end", "uv": [4, 4, 12, 12], "cullface": "down"}}}]})
    particle = {"firebrick": "furnace_firebrick", "casing": "furnace_casing", "grate": "furnace_grate",
                "flue": "furnace_flue_side"}
    for k in KINDS:
        # formed parts are invisible: only the particles of breaking them come from here
        write_json(os.path.join(models, f"furnace_part_{k}.json"), {"textures": {"particle": FE + particle[k]}})

    # item models
    for name in BLOCKS[:-1]:
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": FE + name})

    # loot: the blocks drop themselves; a formed part drops the block it was built from; the heart keeps its tier
    def self_drop(name, functions=None):
        entry = {"type": "minecraft:item", "name": f"{NS}:{name}"}
        if functions:
            entry["functions"] = functions
        return {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [entry],
                                                       "conditions": [{"condition": "minecraft:survives_explosion"}]}]}
    loot = os.path.join(data, "loot_table/blocks")
    write_json(os.path.join(loot, "furnace_heart.json"), self_drop("furnace_heart", [
        {"function": "minecraft:copy_components", "source": "block_entity", "include": [f"{NS}:furnace_tier"]}]))
    for name in ("furnace_firebrick", "furnace_casing", "furnace_grate", "furnace_flue"):
        write_json(os.path.join(loot, f"{name}.json"), self_drop(name))
    write_json(os.path.join(loot, "furnace_part.json"), {"type": "minecraft:block", "pools": [{
        "rolls": 1,
        "entries": [{"type": "minecraft:alternatives", "children": [
            {"type": "minecraft:item", "name": f"{NS}:furnace_{k}", "conditions": [
                {"condition": "minecraft:block_state_property", "block": f"{NS}:furnace_part", "properties": {"kind": k}}]}
            for k in KINDS]}],
        "conditions": [{"condition": "minecraft:survives_explosion"}]}]})

    # tags
    for name, values in INSULATION.items():
        write_json(os.path.join(data, f"tags/block/insulation/{name}.json"),
                   {"values": [v if not v.startswith("#c:") else {"id": v, "required": False} for v in values]})
    pickaxe = os.path.join(res, "data/minecraft/tags/block/mineable/pickaxe.json")
    tag = json.load(open(pickaxe, encoding="utf-8"))
    for name in BLOCKS:
        if f"{NS}:{name}" not in tag["values"]:
            tag["values"].append(f"{NS}:{name}")
    write_json(pickaxe, tag)

    # names: add or update only our keys
    for lang, names in NAMES.items():
        path = os.path.join(assets, f"lang/{lang}.json")
        current = json.load(open(path, encoding="utf-8"))
        current.update(names)
        write_json(path, current)


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
