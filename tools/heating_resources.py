#!/usr/bin/env python3
"""Resources of the heating blocks (furnace II and III, heat pipes, radiators, the cryo condenser): block textures,
blockstates, block and item models, loot tables, the pickaxe tag and names.

Usage: python tools/heating_resources.py [repo_dir]
The formed machines' models and their textures come from heating_model.py (it runs first: this script paints on its
textures). Shared files (the pickaxe tag, the lang files) only get our keys added or updated.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heating_model as HM  # noqa: E402
import heating_lib as C  # noqa: E402
import furnace_art as fa  # noqa: E402
from furnace_art import Canvas  # noqa: E402

NS = "frostescalation"
H = NS + ":block/heating/"
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}
SIMPLE = ["boiler_plate", "heat_outlet", "reactor_core", "reactor_plate", "reactor_casing", "cryo_glass",
          "superconducting_coil", "reactor_energy_port", "reactor_nitrogen_port"]
HEARTS = ["boiler_heart", "reactor_controller"]
OTHER = ["heat_pipe", "insulated_heat_pipe", "radiator", "cryo_condenser"]
PARTS = {"boiler_part": {"firebrick": NS + ":block/furnace_firebrick", "plate": H + "boiler_plate",
                         "outlet": H + "heat_outlet", "flue": NS + ":block/furnace_flue_side"},
         "reactor_part": {"plate": H + "reactor_plate", "casing": H + "reactor_casing", "glass": H + "cryo_glass_block",
                          "coil": H + "coil", "core": H + "reactor_core", "energy": H + "reactor_energy_port",
                          "nitrogen": H + "reactor_nitrogen_port", "outlet": H + "heat_outlet"}}
PART_BLOCKS = {"boiler_part": {"firebrick": "furnace_firebrick", "plate": "boiler_plate", "outlet": "heat_outlet",
                               "flue": "furnace_flue"},
               "reactor_part": {"plate": "reactor_plate", "casing": "reactor_casing", "glass": "cryo_glass",
                                "coil": "superconducting_coil", "core": "reactor_core", "energy": "reactor_energy_port",
                                "nitrogen": "reactor_nitrogen_port", "outlet": "heat_outlet"}}

NAMES = {
    "ru_ru": {
        "block.frostescalation.boiler_heart": "Сердце котла",
        "block.frostescalation.boiler_heart.tooltip": "Сердце котельной. Собери вокруг по схеме и кликни пустой рукой. Греет дома через теплотрубы и батареи.",
        "block.frostescalation.boiler_plate": "Котельная сталь",
        "block.frostescalation.heat_outlet": "Тепловой вывод",
        "block.frostescalation.boiler_part": "Котельная",
        "block.frostescalation.reactor_controller": "Пульт Оттепели",
        "block.frostescalation.reactor_controller.tooltip": "Пульт реактора «Оттепель». Энергия в тепло для теплотрассы; катушки охлаждает жидкий азот.",
        "block.frostescalation.reactor_core": "Ядро Оттепели",
        "block.frostescalation.reactor_plate": "Реакторная плита",
        "block.frostescalation.reactor_casing": "Реакторная обшивка",
        "block.frostescalation.cryo_glass": "Крио-стекло",
        "block.frostescalation.superconducting_coil": "Сверхпроводящая катушка",
        "block.frostescalation.reactor_energy_port": "Энерговвод",
        "block.frostescalation.reactor_nitrogen_port": "Азотный ввод",
        "block.frostescalation.reactor_part": "Оттепель",
        "block.frostescalation.heat_pipe": "Теплотруба",
        "block.frostescalation.insulated_heat_pipe": "Утеплённая теплотруба",
        "block.frostescalation.radiator": "Батарея",
        "block.frostescalation.cryo_condenser": "Криоконденсатор",
        "container.frostescalation.boiler": "Котельная",
        "container.frostescalation.reactor": "Оттепель",
        "message.frostescalation.boiler.formed": "Котельная собрана",
        "message.frostescalation.reactor.formed": "Оттепель собрана",
        "message.frostescalation.radiator.room": "Комната",
        "message.frostescalation.radiator.no_room": "Нет комнаты",
        "message.frostescalation.radiator.cold": "тепло не идёт",
        "message.frostescalation.radiator.load": "подача %s%%",
        "message.frostescalation.condenser.rate": "%s мБ/с азота",
        "message.frostescalation.condenser.warm": "слишком тепло",
        "message.frostescalation.condenser.no_power": "нет энергии",
        "message.frostescalation.condenser.full": "бак полон",
        "gui.frostescalation.heating.no_draft": "Нет тяги",
        "gui.frostescalation.heating.no_radiators": "Нет батарей",
        "gui.frostescalation.heating.no_power": "Нет энергии",
        "gui.frostescalation.heating.dry": "Нет азота",
        "gui.frostescalation.heating.upgrade": "Улучшить",
        "gui.frostescalation.heating.max_tier": "Высший тир",
        "gui.frostescalation.heating.tip.room": "Котельная: %s °C",
        "gui.frostescalation.heating.tip.no_room": "Своей комнаты нет",
        "gui.frostescalation.heating.tip.coldest": "Самая холодная комната: %s °C",
        "gui.frostescalation.heating.tip.outside": "Снаружи: %s °C",
        "gui.frostescalation.heating.tip.no_draft": "Верх трубы должен видеть небо",
        "gui.frostescalation.heating.tip.fire": "Жар %s%%, топливо %s%%",
        "gui.frostescalation.heating.tip.tank": "Жидкое топливо: %s%%",
        "gui.frostescalation.heating.tip.load": "Сеть берёт %s%% мощности",
        "gui.frostescalation.heating.tip.radiators": "Батарей на трассе: %s из %s",
        "gui.frostescalation.heating.tip.too_long": "Трасса длиннее, чем дотягивает этот тир",
        "gui.frostescalation.heating.tip.too_many": "Батарей больше, чем тянет этот тир",
        "gui.frostescalation.heating.tip.chip": "Батарея %s: %s °C",
        "gui.frostescalation.heating.tip.chip_none": "Батарея %s: не в комнате",
        "gui.frostescalation.heating.tip.energy": "Энергия: %s%%",
        "gui.frostescalation.heating.tip.nitrogen": "Азот: %s%%",
        "gui.frostescalation.heating.tip.dry": "Без азота — половина мощности",
        "gui.frostescalation.heating.tip.core": "Ядро: %s%%",
        "gui.frostescalation.heating.tip.upgrade": "Улучшить до T%s:",
    },
    "en_us": {
        "block.frostescalation.boiler_heart": "Boiler Heart",
        "block.frostescalation.boiler_heart.tooltip": "Heart of the boiler house. Build the pattern around it and click it with an empty hand. Heats houses through heat pipes and radiators.",
        "block.frostescalation.boiler_plate": "Boiler Plate",
        "block.frostescalation.heat_outlet": "Heat Outlet",
        "block.frostescalation.boiler_part": "Boiler House",
        "block.frostescalation.reactor_controller": "Thaw Reactor Controller",
        "block.frostescalation.reactor_controller.tooltip": "Controller of the Thaw reactor. Turns energy into heat for the heat main; liquid nitrogen cools its coils.",
        "block.frostescalation.reactor_core": "Thaw Core",
        "block.frostescalation.reactor_plate": "Reactor Plate",
        "block.frostescalation.reactor_casing": "Reactor Casing",
        "block.frostescalation.cryo_glass": "Cryo Glass",
        "block.frostescalation.superconducting_coil": "Superconducting Coil",
        "block.frostescalation.reactor_energy_port": "Energy Port",
        "block.frostescalation.reactor_nitrogen_port": "Nitrogen Port",
        "block.frostescalation.reactor_part": "Thaw Reactor",
        "block.frostescalation.heat_pipe": "Heat Pipe",
        "block.frostescalation.insulated_heat_pipe": "Insulated Heat Pipe",
        "block.frostescalation.radiator": "Radiator",
        "block.frostescalation.cryo_condenser": "Cryo Condenser",
        "container.frostescalation.boiler": "Boiler House",
        "container.frostescalation.reactor": "Thaw Reactor",
        "message.frostescalation.boiler.formed": "The boiler house is assembled",
        "message.frostescalation.reactor.formed": "The Thaw reactor is assembled",
        "message.frostescalation.radiator.room": "Room",
        "message.frostescalation.radiator.no_room": "No room",
        "message.frostescalation.radiator.cold": "no heat coming",
        "message.frostescalation.radiator.load": "supply %s%%",
        "message.frostescalation.condenser.rate": "%s mB/s of nitrogen",
        "message.frostescalation.condenser.warm": "too warm",
        "message.frostescalation.condenser.no_power": "no energy",
        "message.frostescalation.condenser.full": "tank full",
        "gui.frostescalation.heating.no_draft": "No draft",
        "gui.frostescalation.heating.no_radiators": "No radiators",
        "gui.frostescalation.heating.no_power": "No energy",
        "gui.frostescalation.heating.dry": "No nitrogen",
        "gui.frostescalation.heating.upgrade": "Upgrade",
        "gui.frostescalation.heating.max_tier": "Highest tier",
        "gui.frostescalation.heating.tip.room": "Boiler room: %s °C",
        "gui.frostescalation.heating.tip.no_room": "No room of its own",
        "gui.frostescalation.heating.tip.coldest": "Coldest room: %s °C",
        "gui.frostescalation.heating.tip.outside": "Outside: %s °C",
        "gui.frostescalation.heating.tip.no_draft": "The top of the flue must see the sky",
        "gui.frostescalation.heating.tip.fire": "Heat %s%%, fuel %s%%",
        "gui.frostescalation.heating.tip.tank": "Liquid fuel: %s%%",
        "gui.frostescalation.heating.tip.load": "The main takes %s%% of the power",
        "gui.frostescalation.heating.tip.radiators": "Radiators on the main: %s of %s",
        "gui.frostescalation.heating.tip.too_long": "The main is longer than this tier reaches",
        "gui.frostescalation.heating.tip.too_many": "More radiators than this tier feeds",
        "gui.frostescalation.heating.tip.chip": "Radiator %s: %s °C",
        "gui.frostescalation.heating.tip.chip_none": "Radiator %s: not in a room",
        "gui.frostescalation.heating.tip.energy": "Energy: %s%%",
        "gui.frostescalation.heating.tip.nitrogen": "Nitrogen: %s%%",
        "gui.frostescalation.heating.tip.dry": "Without nitrogen: half the power",
        "gui.frostescalation.heating.tip.core": "Core: %s%%",
        "gui.frostescalation.heating.tip.upgrade": "Upgrade to T%s:",
    },
}


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


# ------------------------------------------------------------------ block textures

def img(key):
    return C.IMAGES[key].copy()


def canvas_img(c):
    return Image.fromarray(np.clip(c.a, 0, 255).astype(np.uint8), "RGBA")


def paste(base, part, x, y):
    base.alpha_composite(part, (x, y))
    return base


def circle(c, cx, cy, r0, r1, col):
    for y in range(c.h):
        for x in range(c.w):
            d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5
            if r0 <= d < r1:
                c.px(x, y, col)


def block_textures():
    T = HM.TEX
    R = C.RAMP
    # boiler heart: the fire door on boiler plate
    plate = img(T["plate2"])
    door = canvas_img(fa.door(C.NS("gunmetal", 0.6, 3, 1)))
    glow = canvas_img(fa.door_glow(C.NS("gunmetal", 0.6, 3, 1)))
    C.put("boiler_heart_front", paste(plate.copy(), door, 1, 4))
    lit = paste(plate.copy(), door, 1, 4)
    C.put("boiler_heart_front_lit", paste(lit, glow, 1, 4))
    C.put("boiler_plate", img(T["plate2"]))
    # heat outlet: a brass flange with a dark mouth
    c = Canvas(16, 16)
    c.a[:] = np.asarray(img(T["plate2"]), dtype=np.float32)
    circle(c, 8, 8, 0, 6.5, R["brass"][4])
    circle(c, 8, 8, 5.5, 6.5, R["brass"][2])
    circle(c, 8, 8, 0, 3.6, R["soot"][1])
    circle(c, 8, 8, 3.6, 4.4, R["copper"][5])
    for x, y in ((8, 2), (8, 13), (2, 8), (13, 8)):
        c.px(x, y, R["brass"][6])
    C.put("heat_outlet", c)
    # reactor controller: a frost-steel panel with a screen
    for name, on in (("reactor_controller_front", False), ("reactor_controller_front_lit", True)):
        c = Canvas(16, 16)
        c.a[:] = np.asarray(img(T["panel"]), dtype=np.float32)
        c.fill(3, 3, 12, 9, R["soot"][1])
        if on:
            c.fill(4, 4, 7, 4, R["cryo"][6])
            c.fill(4, 6, 10, 6, R["cryo"][5])
            c.fill(4, 8, 8, 8, R["cryo"][4])
        for x in (4, 7, 10):
            c.fill(x, 11, x + 1, 12, R["brass"][4] if not on else (R["fire"][5] if x == 4 else R["brass"][5]))
        C.put(name, c)
    # the core: glowing in a steel cage
    c = Canvas(16, 16)
    c.a[:] = np.asarray(img(T["core"]), dtype=np.float32)
    for k in (0, 5, 10, 15):
        c.fill(k, 0, k, 15, R["blued_steel"][3])
        c.fill(0, k, 15, k, R["blued_steel"][3])
    C.put("reactor_core", c)
    C.tex_panel("reactor_plate", "blued_steel", 2, seed=4)
    C.put("reactor_casing", img(T["panel"]))
    C.put("cryo_glass_block", img(T["glass"]))
    # ports
    c = Canvas(16, 16)
    c.a[:] = np.asarray(img(T["panel"]), dtype=np.float32)
    circle(c, 8, 8, 0, 4.5, R["soot"][1])
    circle(c, 8, 8, 4.5, 5.5, R["red"][4] if "red" in R else R["fire"][3])
    c.fill(6, 6, 6, 9, R["fire"][6])
    c.fill(9, 6, 9, 9, R["fire"][6])
    C.put("reactor_energy_port", c)
    c = Canvas(16, 16)
    c.a[:] = np.asarray(img(T["panel"]), dtype=np.float32)
    circle(c, 8, 8, 0, 5.5, R["cryo"][2])
    circle(c, 8, 8, 4.5, 5.5, R["brass"][4])
    c.fill(3, 7, 12, 8, R["brass"][5])
    c.fill(7, 3, 8, 12, R["brass"][5])
    circle(c, 8, 8, 0, 1.5, R["brass"][3])
    C.put("reactor_nitrogen_port", c)
    # condenser: frost panel with louvres, a fan grille on top
    for name, on in (("cryo_condenser_side", False), ("cryo_condenser_side_on", True)):
        c = Canvas(16, 16)
        c.a[:] = np.asarray(img(T["panel"]), dtype=np.float32)
        for y in (4, 7, 10):
            c.fill(3, y, 12, y, R["blued_steel"][1])
            c.fill(3, y + 1, 12, y + 1, R["cryo"][5] if on else R["frost_steel"][5])
        if on:
            for x, y in ((2, 13), (5, 14), (11, 13), (13, 2)):
                c.px(x, y, np.array([236, 246, 255], dtype=np.float32))
        C.put(name, c)
    c = Canvas(16, 16)
    c.a[:] = np.asarray(img(T["panel_dark"]), dtype=np.float32)
    circle(c, 8, 8, 0, 6, R["soot"][1])
    for k in range(-5, 6):
        c.px(8 + k, 8, R["frost_steel"][5])
        c.px(8, 8 + k, R["frost_steel"][5])
    circle(c, 8, 8, 5.2, 6, R["frost_steel"][4])
    C.put("cryo_condenser_top", c)
    # radiator sides
    C.put("radiator_side", img(T["iron_band"]))


# ------------------------------------------------------------------ models

def pipe_models(models, name, tex, r):
    lo, hi = r, 16 - r
    core = {"from": [lo, lo, lo], "to": [hi, hi, hi], "faces": {f: {"texture": "#pipe"} for f in
                                                                ("north", "south", "east", "west", "up", "down")}}
    write_json(os.path.join(models, f"{name}_core.json"), {"textures": {"pipe": tex, "particle": tex}, "elements": [core]})
    # one arm towards north; the blockstate turns it for the other sides
    arm = {"from": [lo, lo, 0], "to": [hi, hi, lo], "faces": {
        "north": {"texture": "#pipe", "cullface": "north"}, "east": {"texture": "#pipe", "uv": [0, lo, lo, hi], "rotation": 90},
        "west": {"texture": "#pipe", "uv": [0, lo, lo, hi], "rotation": 90}, "up": {"texture": "#pipe", "uv": [lo, 0, hi, lo]},
        "down": {"texture": "#pipe", "uv": [lo, 0, hi, lo]}}}
    write_json(os.path.join(models, f"{name}_arm.json"), {"textures": {"pipe": tex, "particle": tex}, "elements": [arm]})
    write_json(os.path.join(models, f"{name}_item.json"), {"textures": {"pipe": tex, "particle": tex}, "elements": [
        dict(core, **{"from": [lo, lo, 0], "to": [hi, hi, 16]})]})


def radiator_model(models):
    T = "#fins"
    els = [
        {"from": [1, 2, 10], "to": [15, 13, 15], "faces": {
            "north": {"texture": T}, "south": {"texture": "#side"}, "east": {"texture": "#side"}, "west": {"texture": "#side"},
            "up": {"texture": "#side"}, "down": {"texture": "#side"}}},
        {"from": [0.5, 13, 9.5], "to": [15.5, 14, 15.5], "faces": {f: {"texture": "#side"} for f in
                                                                    ("north", "south", "east", "west", "up", "down")}},
        {"from": [0.5, 1, 9.5], "to": [15.5, 2, 15.5], "faces": {f: {"texture": "#side"} for f in
                                                                  ("north", "south", "east", "west", "up", "down")}},
        {"from": [2, 0, 11], "to": [4, 1, 14], "faces": {f: {"texture": "#side"} for f in ("north", "south", "east", "west", "down")}},
        {"from": [12, 0, 11], "to": [14, 1, 14], "faces": {f: {"texture": "#side"} for f in ("north", "south", "east", "west", "down")}},
        # the pipe joins at the back
        {"from": [6, 6, 15], "to": [10, 10, 16], "faces": {f: {"texture": "#pipe"} for f in ("south", "east", "west", "up", "down")}},
    ]
    write_json(os.path.join(models, "radiator.json"), C.item_model({"textures": {"fins": H + "radiator", "side": H + "radiator_side",
                                                                                 "pipe": H + "copper_pipe", "particle": H + "radiator"},
                                                                    "elements": els}))


def write(repo):
    res = os.path.join(repo, "mods/frost-escalation/src/main/resources")
    assets = os.path.join(res, "assets", NS)
    data = os.path.join(res, "data", NS)
    block_textures()
    C.save_textures(repo)
    models = os.path.join(assets, "models/block")
    states = os.path.join(assets, "blockstates")

    # simple blocks
    for name in SIMPLE:
        tex = {"cryo_glass": "cryo_glass_block", "superconducting_coil": "coil"}.get(name, name)
        model = {"parent": "minecraft:block/cube_all", "textures": {"all": H + tex}}
        if name == "superconducting_coil":
            model = {"parent": "minecraft:block/cube_column", "textures": {"side": H + "coil", "end": H + "frost_panel_dark"}}
        if name == "cryo_glass":
            model["render_type"] = "minecraft:cutout"
        write_json(os.path.join(models, f"{name}.json"), model)
        write_json(os.path.join(states, f"{name}.json"), {"variants": {"": {"model": f"{NS}:block/{name}"}}})

    # hearts: orientable, lit front while working; formed they are invisible
    fronts = {"boiler_heart": ("boiler_heart_front", "boiler_plate", "boiler_plate"),
              "reactor_controller": ("reactor_controller_front", "reactor_casing", "frost_panel_dark")}
    for name, (front, side, top) in fronts.items():
        for lit in (False, True):
            write_json(os.path.join(models, f"{name}{'_on' if lit else ''}.json"), {"parent": "minecraft:block/orientable",
                       "textures": {"front": H + front + ("_lit" if lit else ""), "side": H + side, "top": H + top}})
        variants = {}
        for facing, y in FACINGS.items():
            for formed in ("false", "true"):
                for lit in ("false", "true"):
                    m = f"{NS}:block/{name}{'_on' if lit == 'true' else ''}"
                    variants[f"facing={facing},formed={formed},lit={lit}"] = {"model": m, **({"y": y} if y else {})}
        write_json(os.path.join(states, f"{name}.json"), {"variants": variants})

    # formed parts: invisible, only the particles of breaking them
    for part, kinds in PARTS.items():
        for k, tex in kinds.items():
            write_json(os.path.join(models, f"{part}_{k}.json"), {"textures": {"particle": tex}})
        write_json(os.path.join(states, f"{part}.json"), {"variants": {f"kind={k}": {"model": f"{NS}:block/{part}_{k}"} for k in kinds}})

    # heat pipes: a core and an arm per joined side
    for name, tex, r in (("heat_pipe", H + "copper_pipe", 5), ("insulated_heat_pipe", H + "felt_pipe", 4)):
        pipe_models(models, name, tex, r)
        rot = {"north": {}, "east": {"y": 90}, "south": {"y": 180}, "west": {"y": 270}, "up": {"x": 270}, "down": {"x": 90}}
        parts = [{"apply": {"model": f"{NS}:block/{name}_core"}}]
        for side, r_ in rot.items():
            parts.append({"when": {side: "true"}, "apply": {"model": f"{NS}:block/{name}_arm", **r_}})
        write_json(os.path.join(states, f"{name}.json"), {"multipart": parts})

    # radiator
    radiator_model(models)
    write_json(os.path.join(states, "radiator.json"), {"variants": {f"facing={f}": {"model": f"{NS}:block/radiator",
                                                                                     **({"y": y} if y else {})}
                                                                    for f, y in FACINGS.items()}})
    # condenser
    for lit in (False, True):
        write_json(os.path.join(models, f"cryo_condenser{'_on' if lit else ''}.json"), {"parent": "minecraft:block/cube_bottom_top",
                   "textures": {"side": H + "cryo_condenser_side" + ("_on" if lit else ""), "top": H + "cryo_condenser_top",
                                "bottom": H + "reactor_plate"}})
    write_json(os.path.join(states, "cryo_condenser.json"), {"variants": {
        "lit=false": {"model": f"{NS}:block/cryo_condenser"}, "lit=true": {"model": f"{NS}:block/cryo_condenser_on"}}})

    # item models
    for name in SIMPLE + HEARTS + ["radiator", "cryo_condenser"]:
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": f"{NS}:block/{name}"})
    for name in ("heat_pipe", "insulated_heat_pipe"):
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": f"{NS}:block/{name}_item",
                   "display": {"gui": {"rotation": [30, 45, 0], "scale": [0.625, 0.625, 0.625]}}})

    # loot
    def self_drop(name, functions=None):
        entry = {"type": "minecraft:item", "name": f"{NS}:{name}"}
        if functions:
            entry["functions"] = functions
        return {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [entry],
                                                       "conditions": [{"condition": "minecraft:survives_explosion"}]}]}
    loot = os.path.join(data, "loot_table/blocks")
    for name in SIMPLE + OTHER:
        write_json(os.path.join(loot, f"{name}.json"), self_drop(name))
    for name in HEARTS:
        write_json(os.path.join(loot, f"{name}.json"), self_drop(name, [
            {"function": "minecraft:copy_components", "source": "block_entity", "include": [f"{NS}:furnace_tier"]}]))
    for part, kinds in PART_BLOCKS.items():
        write_json(os.path.join(loot, f"{part}.json"), {"type": "minecraft:block", "pools": [{
            "rolls": 1,
            "entries": [{"type": "minecraft:alternatives", "children": [
                {"type": "minecraft:item", "name": f"{NS}:{block}", "conditions": [
                    {"condition": "minecraft:block_state_property", "block": f"{NS}:{part}", "properties": {"kind": k}}]}
                for k, block in kinds.items()]}],
            "conditions": [{"condition": "minecraft:survives_explosion"}]}]})

    # pickaxe tag
    pickaxe = os.path.join(res, "data/minecraft/tags/block/mineable/pickaxe.json")
    tag = json.load(open(pickaxe, encoding="utf-8"))
    for name in SIMPLE + HEARTS + OTHER + list(PARTS):
        if f"{NS}:{name}" not in tag["values"]:
            tag["values"].append(f"{NS}:{name}")
    write_json(pickaxe, tag)

    for lang, names in NAMES.items():
        path = os.path.join(assets, f"lang/{lang}.json")
        current = json.load(open(path, encoding="utf-8"))
        for key in [k for k in current if k.startswith("gui.frostescalation.heating.") and k not in names]:
            del current[key]
        current.update(names)
        write_json(path, current)


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
    HM.write_models(repo)
    write(repo)
    print("ok")
