#!/usr/bin/env python3
"""Resources of the greenhouse blocks (climate controller, grow lamp, sprinkler, humidifier): textures, blockstates,
block and item models, loot tables, tags (the crops that grow only in greenhouses) and names.

Usage: python tools/greenhouse_resources.py [repo_dir]   (after heating_resources.py: it reuses heating textures)
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heating_lib as C  # noqa: E402
from furnace_art import Canvas  # noqa: E402

NS = "frostescalation"
H = NS + ":block/heating/"
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}
BLOCKS = ["climate_controller", "grow_lamp", "sprinkler", "humidifier"]

NAMES = {
    "ru_ru": {
        "block.frostescalation.climate_controller": "Климат-контроллер",
        "block.frostescalation.climate_controller.tooltip": "Повесь в замкнутой комнате — она станет теплицей. Нужны тепло, свет и влажность. Вне теплиц еда не растёт.",
        "block.frostescalation.grow_lamp": "Фитолампа",
        "block.frostescalation.sprinkler": "Дождеватель",
        "block.frostescalation.humidifier": "Увлажнитель-осушитель",
        "container.frostescalation.greenhouse": "Теплица",
        "message.frostescalation.greenhouse.upgraded": "Теплица улучшена до T%s",
        "message.frostescalation.sprinkler.status": "Вода: %s мБ · полито грядок: %s",
        "message.frostescalation.humidifier.humidifying": "Увлажняет воздух",
        "message.frostescalation.humidifier.drying": "Осушает воздух",
        "gui.frostescalation.greenhouse.open": "Не замкнута",
        "gui.frostescalation.greenhouse.frost": "Мороз",
        "gui.frostescalation.greenhouse.cold": "Холодно",
        "gui.frostescalation.greenhouse.dark": "Темно",
        "gui.frostescalation.greenhouse.dry": "Сухо",
        "gui.frostescalation.greenhouse.wet": "Сыро",
        "gui.frostescalation.greenhouse.tip.air": "Воздух: %s °C",
        "gui.frostescalation.greenhouse.tip.open": "Комната не замкнута: дыра в небо или открыто на улицу",
        "gui.frostescalation.greenhouse.tip.best": "Лучше всего +18…+26 °C, ниже +10 °C рост стоит",
        "gui.frostescalation.greenhouse.tip.closure": "Замкнутость: %s%%",
        "gui.frostescalation.greenhouse.tip.light": "Светло у %s%% растений",
        "gui.frostescalation.greenhouse.tip.humidity": "Влажность: %s%%",
        "gui.frostescalation.greenhouse.tip.humidity_hint": "Хорошо 45–85 %: вода в комнате, увлажнитель. Отопление сушит воздух",
        "gui.frostescalation.greenhouse.tip.growth": "Рост: %s%% от летнего",
        "gui.frostescalation.greenhouse.tip.crops": "Растений: %s",
        "gui.frostescalation.greenhouse.tip.map": "Зелёная — растёт, жёлтая — спелая, коричневая — пустая, песочная — сухая, голубая — мёрзнет",
    },
    "en_us": {
        "block.frostescalation.climate_controller": "Climate Controller",
        "block.frostescalation.climate_controller.tooltip": "Hang it in a closed room and the room becomes a greenhouse. It needs warmth, light and humidity. Food grows nowhere else.",
        "block.frostescalation.grow_lamp": "Grow Lamp",
        "block.frostescalation.sprinkler": "Sprinkler",
        "block.frostescalation.humidifier": "Humidifier",
        "container.frostescalation.greenhouse": "Greenhouse",
        "message.frostescalation.greenhouse.upgraded": "Greenhouse upgraded to T%s",
        "message.frostescalation.sprinkler.status": "Water: %s mB · beds watered: %s",
        "message.frostescalation.humidifier.humidifying": "Humidifying the air",
        "message.frostescalation.humidifier.drying": "Drying the air",
        "gui.frostescalation.greenhouse.open": "Not closed",
        "gui.frostescalation.greenhouse.frost": "Frost",
        "gui.frostescalation.greenhouse.cold": "Too cold",
        "gui.frostescalation.greenhouse.dark": "Too dark",
        "gui.frostescalation.greenhouse.dry": "Too dry",
        "gui.frostescalation.greenhouse.wet": "Too damp",
        "gui.frostescalation.greenhouse.tip.air": "Air: %s °C",
        "gui.frostescalation.greenhouse.tip.open": "The room is not closed: a hole to the sky or open to the outside",
        "gui.frostescalation.greenhouse.tip.best": "Best +18…+26 °C; below +10 °C nothing grows",
        "gui.frostescalation.greenhouse.tip.closure": "Closed: %s%%",
        "gui.frostescalation.greenhouse.tip.light": "Light for %s%% of the plants",
        "gui.frostescalation.greenhouse.tip.humidity": "Humidity: %s%%",
        "gui.frostescalation.greenhouse.tip.humidity_hint": "Good at 45–85 %: water in the room, a humidifier. Heating dries the air",
        "gui.frostescalation.greenhouse.tip.growth": "Growth: %s%% of a summer field",
        "gui.frostescalation.greenhouse.tip.crops": "Plants: %s",
        "gui.frostescalation.greenhouse.tip.map": "Green growing, yellow ripe, brown empty, sand dry, blue freezing",
    },
}


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def textures():
    R = C.RAMP
    R["violet"] = C.R("2a0f3d 451a63 63278c 8236b0 a24fd0 c172e8 dca4f5 f3d8fd")
    T = {}
    T["controller"] = C.tex_controller("climate_controller")
    T["brass"] = C.tex_strip("brass_band", "brass", 4)
    T["copper_pipe"] = C.tex_column("copper_pipe", "copper", 4, bands=False)
    T["lamp"] = C.tex_plasma("grow_lamp_glow", "violet", 7)
    for name, lamp in (("humidifier_side", R["cryo"][5]), ("humidifier_side_drying", R["amber"][5])):
        c = Canvas(16, 16)
        cu = R["copper"]
        c.fill(0, 0, 15, 15, cu[4])
        for y in range(0, 16, 5):
            c.fill(0, y, 15, y, cu[5])
        c.fill(0, 15, 15, 15, cu[2])
        c.fill(15, 0, 15, 15, cu[3])
        c.fill(4, 3, 7, 12, R["soot"][1])
        c.fill(5, 6, 6, 11, R["cryo"][4])
        c.fill(5, 6, 6, 6, R["cryo"][6])
        c.fill(10, 4, 12, 6, R["soot"][1])
        c.fill(11, 5, 11, 5, lamp)
        for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
            c.px(x, y, cu[6])
        C.put(name, c)
    c = Canvas(16, 16)
    cu = R["copper"]
    c.fill(0, 0, 15, 15, cu[3])
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if d < 6.5:
                c.px(x, y, R["soot"][1])
            if 6.5 <= d < 7.4:
                c.px(x, y, cu[5])
    for k in range(-5, 6):
        c.px(8 + k, 8, cu[4])
        c.px(8, 8 + k, cu[4])
        c.px(8 + k, 8 + k, cu[3])
        c.px(8 + k, 8 - k, cu[3])
    C.put("humidifier_top", c)
    return T


def box(frm, to, faces, extra=None):
    el = {"from": frm, "to": to, "faces": faces}
    if extra:
        el.update(extra)
    return el


def all_faces(tex, skip=()):
    return {f: {"texture": tex} for f in ("north", "south", "east", "west", "up", "down") if f not in skip}


def write(repo):
    res = os.path.join(repo, "mods/frost-escalation/src/main/resources")
    assets = os.path.join(res, "assets", NS)
    data = os.path.join(res, "data", NS)
    textures()
    C.save_textures(repo)
    models = os.path.join(assets, "models/block")
    states = os.path.join(assets, "blockstates")
    glow = {"neoforge_data": {"block_light": 15, "sky_light": 15}}

    write_json(os.path.join(models, "climate_controller.json"), C.item_model({
        "textures": {"front": H + "climate_controller", "side": H + "brass_band", "particle": H + "brass_band"},
        "elements": [box([2, 2, 12], [14, 14, 16], dict(all_faces("#side", ("north",)), north={"texture": "#front"}))]}))
    write_json(os.path.join(models, "grow_lamp.json"), C.item_model({
        "textures": {"glow": H + "grow_lamp_glow", "metal": H + "copper_pipe", "particle": H + "grow_lamp_glow"},
        "elements": [box([7, 9, 7], [9, 16, 9], all_faces("#metal", ("down",))),
                     box([4, 8, 4], [12, 10, 12], all_faces("#metal")),
                     box([3, 4, 3], [13, 8, 13], all_faces("#glow"), glow)]}))
    write_json(os.path.join(models, "sprinkler.json"), C.item_model({
        "textures": {"head": "minecraft:block/cut_copper", "pipe": H + "copper_pipe", "particle": "minecraft:block/cut_copper"},
        "elements": [box([7, 10, 7], [9, 16, 9], all_faces("#pipe", ("down",))),
                     box([4, 7, 4], [12, 10, 12], all_faces("#head")),
                     box([7, 5, 7], [9, 7, 9], all_faces("#pipe"))]}))
    for drying in (False, True):
        side = H + ("humidifier_side_drying" if drying else "humidifier_side")
        write_json(os.path.join(models, "humidifier" + ("_drying" if drying else "") + ".json"), C.item_model({
            "textures": {"side": side, "top": H + "humidifier_top", "bottom": "minecraft:block/cut_copper", "particle": side},
            "elements": [box([1, 0, 1], [15, 13, 15], {"north": {"texture": "#side"}, "south": {"texture": "#side"},
                                                     "east": {"texture": "#side"}, "west": {"texture": "#side"},
                                                     "down": {"texture": "#bottom"}, "up": {"texture": "#top"}}),
                         box([3, 13, 3], [13, 15, 13], {"north": {"texture": "#bottom"}, "south": {"texture": "#bottom"},
                                                       "east": {"texture": "#bottom"}, "west": {"texture": "#bottom"},
                                                       "up": {"texture": "#top"}})]}))

    write_json(os.path.join(states, "climate_controller.json"), {"variants": {
        f"facing={f}": {"model": f"{NS}:block/climate_controller", **({"y": y} if y else {})} for f, y in FACINGS.items()}})
    write_json(os.path.join(states, "grow_lamp.json"), {"variants": {"": {"model": f"{NS}:block/grow_lamp"}}})
    write_json(os.path.join(states, "sprinkler.json"), {"variants": {
        "active=false": {"model": f"{NS}:block/sprinkler"}, "active=true": {"model": f"{NS}:block/sprinkler"}}})
    hv = {}
    for drying in ("false", "true"):
        for active in ("false", "true"):
            hv[f"active={active},drying={drying}"] = {"model": f"{NS}:block/humidifier" + ("_drying" if drying == "true" else "")}
    write_json(os.path.join(states, "humidifier.json"), {"variants": hv})

    for name in BLOCKS:
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": f"{NS}:block/{name}"})
        entry = {"type": "minecraft:item", "name": f"{NS}:{name}"}
        if name == "climate_controller":
            entry["functions"] = [{"function": "minecraft:copy_components", "source": "block_entity",
                                   "include": [f"{NS}:furnace_tier"]}]
        write_json(os.path.join(data, f"loot_table/blocks/{name}.json"), {"type": "minecraft:block", "pools": [
            {"rolls": 1, "entries": [entry], "conditions": [{"condition": "minecraft:survives_explosion"}]}]})

    write_json(os.path.join(data, "tags/block/greenhouse_crops.json"), {"values": [
        "#minecraft:crops", "minecraft:sweet_berry_bush", "minecraft:cocoa", {"id": "#c:crops", "required": False}]})
    write_json(os.path.join(data, "tags/block/greenhouse_basic.json"), {"values": [
        "minecraft:wheat", "minecraft:carrots", "minecraft:potatoes", "minecraft:beetroots"]})

    pickaxe = os.path.join(res, "data/minecraft/tags/block/mineable/pickaxe.json")
    tag = json.load(open(pickaxe, encoding="utf-8"))
    for name in BLOCKS:
        if f"{NS}:{name}" not in tag["values"]:
            tag["values"].append(f"{NS}:{name}")
    write_json(pickaxe, tag)

    for lang, names in NAMES.items():
        path = os.path.join(assets, f"lang/{lang}.json")
        current = json.load(open(path, encoding="utf-8"))
        for key in [k for k in current if k.startswith("gui.frostescalation.greenhouse.") and k not in names]:
            del current[key]
        current.update(names)
        write_json(path, current)


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE))
    print("ok")
