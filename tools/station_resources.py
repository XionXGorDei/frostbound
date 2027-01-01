#!/usr/bin/env python3
"""Resources of the station machines (snow melter so far): blockstates, block and item models, loot tables, the
pickaxe tag and names. Formed models and textures come from station_model.py, window backgrounds from
station_gui.py; this script runs both.

Usage: python tools/station_resources.py [repo_dir]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import station_model as SM  # noqa: E402
import station_gui as SG  # noqa: E402

NS = "frostescalation"
S = NS + ":block/station/"
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}

HEARTS = {"snow_melter": ("melter_heart_front", NS + ":block/furnace_firebrick", NS + ":block/furnace_firebrick")}
# hearts whose loose model is drawn by station_model.loose_blocks (a console, not a cube)
MODEL_HEARTS = ["weather_station", "radio_station", "control_panel"]
PARTS = {"melter_part": {"firebrick": NS + ":block/furnace_firebrick", "grate": NS + ":block/furnace_grate",
                         "tank": S + "melter_tank", "hopper": S + "melter_iron"},
         "weather_part": {"mast": S + "ws_pole", "anemometer": S + "ws_cup", "shelter": S + "ws_roof", "gauge": S + "ws_pole"},
         "radio_part": {"footing": S + "rd_concrete", "section": S + "rd_mast_red", "anchor": S + "rd_concrete"},
         "panel_part": {"desk": S + "cp_graphite", "screen": S + "cp_graphite"}}
PART_BLOCKS = {"melter_part": {"firebrick": "furnace_firebrick", "grate": "furnace_grate", "tank": "melter_tank",
                               "hopper": "melter_hopper"},
               "weather_part": {"mast": "weather_mast", "anemometer": "anemometer", "shelter": "instrument_shelter",
                                "gauge": "snow_gauge"},
               "radio_part": {"footing": "mast_footing", "section": "mast_section", "anchor": "guy_anchor"},
               "panel_part": {"desk": "panel_desk", "screen": "panel_screen"}}
OTHER = ["melter_tank", "melter_hopper"]
# loose blocks with their own models (station_model.loose_blocks)
MODELED = ["weather_mast", "anemometer", "instrument_shelter", "snow_gauge", "mast_footing", "mast_antenna", "guy_anchor",
           "panel_desk", "panel_screen"]
# the mast section: a model per paint, the item shows the red one
PAINTED = ["mast_section"]

NAMES = {
    "ru_ru": {
        "block.frostescalation.snow_melter": "Снеготопка",
        "block.frostescalation.snow_melter.tooltip": "Топка снеготопки. Собери вокруг по схеме и кликни пустой рукой. "
                                                     "Топит снег и лёд в воду.",
        "block.frostescalation.melter_tank": "Бак снеготопки",
        "block.frostescalation.melter_hopper": "Снегоприёмник",
        "block.frostescalation.melter_part": "Снеготопка",
        "container.frostescalation.snow_melter": "Снеготопка",
        "message.frostescalation.melter.formed": "Снеготопка собрана",
        "gui.frostescalation.melter.frozen": "Замёрзло",
        "gui.frostescalation.melter.full": "Бак полон",
        "gui.frostescalation.melter.no_snow": "Нет снега",
        "gui.frostescalation.melter.tip.snow": "Снега в чаше: %s%%",
        "gui.frostescalation.melter.tip.snow_hint": "Снег и лёд — в слот слева, воронкой или жёлобом сверху",
        "gui.frostescalation.melter.tip.water": "Вода: %s / %s mB",
        "gui.frostescalation.melter.tip.rate": "Тает %s mB в секунду",
        "gui.frostescalation.melter.tip.frozen": "Котёл холоднее 0 °C: вода замёрзла и не течёт",
        "gui.frostescalation.melter.tip.sky_on": "Чаша ловит снег с неба",
        "gui.frostescalation.melter.tip.sky_off": "В снегопад открытая сверху чаша ловит снег сама",
        "gui.frostescalation.melter.tip.room_on": "Котёл греется от тёплой комнаты",
        "gui.frostescalation.melter.tip.room_off": "В тёплой комнате котёл греется и без топки, но медленнее",
        "gui.frostescalation.melter.tip.fire": "Топка горит: осталось %s%%",
        "gui.frostescalation.melter.tip.no_fire": "Огонь загорится сам, когда есть что топить",
        "gui.frostescalation.melter.tip.vat": "Котёл: %s °C",
        "block.frostescalation.weather_station": "Пульт метеостанции",
        "block.frostescalation.weather_station.tooltip": "Собери метеостанцию по схеме и кликни пультом пустой рукой. "
                                                         "Прогноз на сутки: метели, снегопад, Ледяная ночь, мороз.",
        "block.frostescalation.weather_mast": "Метеомачта",
        "block.frostescalation.anemometer": "Анемометр",
        "block.frostescalation.instrument_shelter": "Метеобудка",
        "block.frostescalation.snow_gauge": "Снегомер",
        "block.frostescalation.weather_part": "Метеостанция",
        "container.frostescalation.weather_station": "Метеостанция",
        "message.frostescalation.weather.formed": "Метеостанция собрана",
        "message.frostescalation.weather.blizzard_soon": "Метеостанция: метель через %s ч",
        "message.frostescalation.weather.night_soon": "Метеостанция: Ледяная ночь через %s ч",
        "gui.frostescalation.weather.tip.hour": "Через %s ч: %s °C",
        "gui.frostescalation.weather.tip.now": "Сейчас: %s °C",
        "gui.frostescalation.weather.tip.blizzard": "Метель",
        "gui.frostescalation.weather.tip.snow": "Снегопад",
        "gui.frostescalation.weather.tip.night": "Ледяная ночь",
        "gui.frostescalation.weather.tip.wind": "Ветер дует на %s",
        "gui.frostescalation.weather.tip.blizzard_in": "Метель через %s ч, продлится %s мин",
        "gui.frostescalation.weather.tip.blizzard_now": "Метель идёт ещё %s мин",
        "gui.frostescalation.weather.tip.no_blizzard": "Метелей пока не будет",
        "gui.frostescalation.weather.tip.night_in": "Ледяная ночь через %s ч",
        "gui.frostescalation.weather.tip.night_now": "Ледяная ночь идёт",
        "gui.frostescalation.weather.tip.no_night": "Ледяной ночи пока не будет",
        "gui.frostescalation.weather.tip.signal": "Компаратор у пульта: %s",
        "gui.frostescalation.weather.h": "%sч",
        "gui.frostescalation.weather.d": "%sд",
        "block.frostescalation.radio_station": "Радиостанция",
        "block.frostescalation.radio_station.tooltip": "Собери радиовышку по схеме и кликни радиостанцию пустой рукой. "
                                                       "Находит руины, рисует к ним карты, зовёт караван торговцев.",
        "block.frostescalation.mast_footing": "Фундамент мачты",
        "block.frostescalation.mast_section": "Секция мачты",
        "block.frostescalation.mast_antenna": "Антенна",
        "block.frostescalation.guy_anchor": "Анкер растяжки",
        "block.frostescalation.radio_part": "Радиовышка",
        "container.frostescalation.radio_station": "Радиовышка",
        "message.frostescalation.radio.formed": "Радиовышка собрана",
        "message.frostescalation.radio.map_cost": "Нужен лист бумаги",
        "message.frostescalation.radio.caravan_cost": "Каравану нужно заплатить: 6 изумрудов",
        "message.frostescalation.radio.caravan_no_room": "Каравану негде встать рядом с вышкой",
        "message.frostescalation.radio.caravan": "На сигнал радиовышки пришёл караван торговцев",
        "item.frostescalation.radio_map": "Карта: %s",
        "gui.frostescalation.radio.range": "%s м",
        "gui.frostescalation.radio.no_antenna": "Нет антенны",
        "gui.frostescalation.radio.dist": "%s м %s",
        "gui.frostescalation.radio.scanning": "Поиск…",
        "gui.frostescalation.radio.nothing": "Руин нет",
        "gui.frostescalation.radio.scan": "Поиск",
        "gui.frostescalation.radio.map": "Карта",
        "gui.frostescalation.radio.caravan": "Караван",
        "gui.frostescalation.radio.caravan_wait": "Караван: %s ч",
        "gui.frostescalation.radio.found": "Уже найдена",
        "gui.frostescalation.radio.tip.scan": "Найти руины в радиусе вышки",
        "gui.frostescalation.radio.tip.map": "Карта к выбранной руине за лист бумаги",
        "gui.frostescalation.radio.tip.caravan": "Позвать караван торговцев: 6 изумрудов, раз в неделю",
        "gui.frostescalation.radio.tip.range": "Секций мачты: %s. Каждая сверх шести — дальше",
        "block.frostescalation.control_panel": "Пульт базы",
        "block.frostescalation.control_panel.tooltip": "Собери пульт по схеме, подведи энергию и кликни пустой рукой. "
                                                       "Вся база на одном экране: тепло, еда, вода, погода, связь.",
        "block.frostescalation.panel_desk": "Стол пульта",
        "block.frostescalation.panel_screen": "Монитор пульта",
        "block.frostescalation.panel_part": "Пульт базы",
        "container.frostescalation.control_panel": "Пульт базы",
        "message.frostescalation.panel.formed": "Пульт базы собран",
        "gui.frostescalation.panel.no_power": "Нет питания",
        "gui.frostescalation.panel.empty": "Рядом нет машин",
        "gui.frostescalation.panel.tab.all": "Всё",
        "gui.frostescalation.panel.tab.heat": "Тепло",
        "gui.frostescalation.panel.tab.life": "Еда и вода",
        "gui.frostescalation.panel.tab.info": "Погода и связь",
        "gui.frostescalation.panel.energy": "Энергия: %s%%",
        "gui.frostescalation.panel.alerts": "Требуют внимания: %s",
        "gui.frostescalation.panel.type.0": "Печь поселения",
        "gui.frostescalation.panel.type.1": "Котельная",
        "gui.frostescalation.panel.type.2": "Оттепель",
        "gui.frostescalation.panel.type.3": "Батарея",
        "gui.frostescalation.panel.type.4": "Теплица",
        "gui.frostescalation.panel.type.5": "Снеготопка",
        "gui.frostescalation.panel.type.6": "Метеостанция",
        "gui.frostescalation.panel.type.7": "Радиовышка",
        "gui.frostescalation.panel.type.8": "Криоконденсатор",
        "gui.frostescalation.panel.tip.room": "Воздух в комнате: %s °C",
        "gui.frostescalation.panel.tip.no_room": "Нет замкнутой комнаты",
        "gui.frostescalation.panel.tip.fuel": "Топливо или энергия: %s%%, нагрузка %s%%",
        "gui.frostescalation.panel.tip.growth": "Условия: %s%%, воздух %s °C",
        "gui.frostescalation.panel.tip.water": "Вода: %s%%, котёл %s °C",
        "gui.frostescalation.panel.tip.blizzard": "Метель через %s ч",
        "gui.frostescalation.panel.tip.no_blizzard": "Метелей не видно",
        "gui.frostescalation.panel.tip.radio": "Дальность %s%%, караван через %s ч",
        "gui.frostescalation.panel.tip.nitrogen": "Азот: %s%%",
        "gui.frostescalation.panel.tip.show": "Клик — показать в мире",
        "gui.frostescalation.panel.m": "%s м",
        "gui.frostescalation.weather.dir.n": "север", "gui.frostescalation.weather.dir.ne": "северо-восток",
        "gui.frostescalation.weather.dir.e": "восток", "gui.frostescalation.weather.dir.se": "юго-восток",
        "gui.frostescalation.weather.dir.s": "юг", "gui.frostescalation.weather.dir.sw": "юго-запад",
        "gui.frostescalation.weather.dir.w": "запад", "gui.frostescalation.weather.dir.nw": "северо-запад",
    },
    "en_us": {
        "block.frostescalation.snow_melter": "Snow Melter",
        "block.frostescalation.snow_melter.tooltip": "Firebox of the snow melter. Build around it by the plan and click it with "
                                                     "an empty hand. Melts snow and ice into water.",
        "block.frostescalation.melter_tank": "Melter Vat Plate",
        "block.frostescalation.melter_hopper": "Snow Catcher",
        "block.frostescalation.melter_part": "Snow Melter",
        "container.frostescalation.snow_melter": "Snow Melter",
        "message.frostescalation.melter.formed": "Snow melter built",
        "gui.frostescalation.melter.frozen": "Frozen",
        "gui.frostescalation.melter.full": "Tank full",
        "gui.frostescalation.melter.no_snow": "No snow",
        "gui.frostescalation.melter.tip.snow": "Snow in the bowl: %s%%",
        "gui.frostescalation.melter.tip.snow_hint": "Snow and ice: the slot on the left, a hopper or a chute from above",
        "gui.frostescalation.melter.tip.water": "Water: %s / %s mB",
        "gui.frostescalation.melter.tip.rate": "Melting %s mB a second",
        "gui.frostescalation.melter.tip.frozen": "The vat is below 0 °C: the water froze and does not flow",
        "gui.frostescalation.melter.tip.sky_on": "The bowl catches snow from the sky",
        "gui.frostescalation.melter.tip.sky_off": "While it snows, a bowl open to the sky catches snow by itself",
        "gui.frostescalation.melter.tip.room_on": "The warm room heats the vat",
        "gui.frostescalation.melter.tip.room_off": "In a warm room the vat warms without a fire, only slower",
        "gui.frostescalation.melter.tip.fire": "Fire burning: %s%% left",
        "gui.frostescalation.melter.tip.no_fire": "The fire lights by itself when there is something to melt",
        "gui.frostescalation.melter.tip.vat": "Vat: %s °C",
        "block.frostescalation.weather_station": "Weather Station Console",
        "block.frostescalation.weather_station.tooltip": "Build the weather station by the plan and click the console with an "
                                                         "empty hand. A day's forecast: blizzards, snow, the Frost Night, frost.",
        "block.frostescalation.weather_mast": "Weather Mast",
        "block.frostescalation.anemometer": "Anemometer",
        "block.frostescalation.instrument_shelter": "Instrument Shelter",
        "block.frostescalation.snow_gauge": "Snow Gauge",
        "block.frostescalation.weather_part": "Weather Station",
        "container.frostescalation.weather_station": "Weather Station",
        "message.frostescalation.weather.formed": "Weather station built",
        "message.frostescalation.weather.blizzard_soon": "Weather station: a blizzard in %s h",
        "message.frostescalation.weather.night_soon": "Weather station: the Frost Night in %s h",
        "gui.frostescalation.weather.tip.hour": "In %s h: %s °C",
        "gui.frostescalation.weather.tip.now": "Now: %s °C",
        "gui.frostescalation.weather.tip.blizzard": "Blizzard",
        "gui.frostescalation.weather.tip.snow": "Snow",
        "gui.frostescalation.weather.tip.night": "Frost Night",
        "gui.frostescalation.weather.tip.wind": "Wind blowing %s",
        "gui.frostescalation.weather.tip.blizzard_in": "A blizzard in %s h, for %s min",
        "gui.frostescalation.weather.tip.blizzard_now": "Blizzard for %s more min",
        "gui.frostescalation.weather.tip.no_blizzard": "No blizzard coming yet",
        "gui.frostescalation.weather.tip.night_in": "The Frost Night in %s h",
        "gui.frostescalation.weather.tip.night_now": "The Frost Night is on",
        "gui.frostescalation.weather.tip.no_night": "No Frost Night coming yet",
        "gui.frostescalation.weather.tip.signal": "Comparator at the console: %s",
        "gui.frostescalation.weather.h": "%sh",
        "gui.frostescalation.weather.d": "%sd",
        "block.frostescalation.radio_station": "Radio Station",
        "block.frostescalation.radio_station.tooltip": "Build the radio mast by the plan and click the station with an empty "
                                                       "hand. Finds ruins, draws maps to them, calls the traders' caravan.",
        "block.frostescalation.mast_footing": "Mast Footing",
        "block.frostescalation.mast_section": "Mast Section",
        "block.frostescalation.mast_antenna": "Antenna",
        "block.frostescalation.guy_anchor": "Guy Anchor",
        "block.frostescalation.radio_part": "Radio Mast",
        "container.frostescalation.radio_station": "Radio Mast",
        "message.frostescalation.radio.formed": "Radio mast built",
        "message.frostescalation.radio.map_cost": "A sheet of paper is needed",
        "message.frostescalation.radio.caravan_cost": "The caravan wants 6 emeralds",
        "message.frostescalation.radio.caravan_no_room": "No room for the caravan near the mast",
        "message.frostescalation.radio.caravan": "A traders' caravan came to the radio mast's call",
        "item.frostescalation.radio_map": "Map: %s",
        "gui.frostescalation.radio.range": "%s m",
        "gui.frostescalation.radio.no_antenna": "No antenna",
        "gui.frostescalation.radio.dist": "%s m %s",
        "gui.frostescalation.radio.scanning": "Scanning…",
        "gui.frostescalation.radio.nothing": "No ruins",
        "gui.frostescalation.radio.scan": "Scan",
        "gui.frostescalation.radio.map": "Map",
        "gui.frostescalation.radio.caravan": "Caravan",
        "gui.frostescalation.radio.caravan_wait": "Caravan: %s h",
        "gui.frostescalation.radio.found": "Already found",
        "gui.frostescalation.radio.tip.scan": "Find the ruins within the mast's range",
        "gui.frostescalation.radio.tip.map": "A map to the chosen ruin for a sheet of paper",
        "gui.frostescalation.radio.tip.caravan": "Call the traders' caravan: 6 emeralds, once a week",
        "gui.frostescalation.radio.tip.range": "Mast sections: %s. Each above six reaches further",
        "block.frostescalation.control_panel": "Base Control Panel",
        "block.frostescalation.control_panel.tooltip": "Build the panel by the plan, bring power and click it with an empty hand. "
                                                       "The whole base on one screen: heat, food, water, weather, radio.",
        "block.frostescalation.panel_desk": "Panel Desk",
        "block.frostescalation.panel_screen": "Panel Monitor",
        "block.frostescalation.panel_part": "Base Control Panel",
        "container.frostescalation.control_panel": "Base Control Panel",
        "message.frostescalation.panel.formed": "Base control panel built",
        "gui.frostescalation.panel.no_power": "No power",
        "gui.frostescalation.panel.empty": "No machines nearby",
        "gui.frostescalation.panel.tab.all": "All",
        "gui.frostescalation.panel.tab.heat": "Heat",
        "gui.frostescalation.panel.tab.life": "Food and water",
        "gui.frostescalation.panel.tab.info": "Weather and radio",
        "gui.frostescalation.panel.energy": "Energy: %s%%",
        "gui.frostescalation.panel.alerts": "Need attention: %s",
        "gui.frostescalation.panel.type.0": "Settlement furnace",
        "gui.frostescalation.panel.type.1": "Boiler house",
        "gui.frostescalation.panel.type.2": "Thaw reactor",
        "gui.frostescalation.panel.type.3": "Radiator",
        "gui.frostescalation.panel.type.4": "Greenhouse",
        "gui.frostescalation.panel.type.5": "Snow melter",
        "gui.frostescalation.panel.type.6": "Weather station",
        "gui.frostescalation.panel.type.7": "Radio mast",
        "gui.frostescalation.panel.type.8": "Cryo condenser",
        "gui.frostescalation.panel.tip.room": "Room air: %s °C",
        "gui.frostescalation.panel.tip.no_room": "No closed room",
        "gui.frostescalation.panel.tip.fuel": "Fuel or energy: %s%%, load %s%%",
        "gui.frostescalation.panel.tip.growth": "Conditions: %s%%, air %s °C",
        "gui.frostescalation.panel.tip.water": "Water: %s%%, vat %s °C",
        "gui.frostescalation.panel.tip.blizzard": "A blizzard in %s h",
        "gui.frostescalation.panel.tip.no_blizzard": "No blizzard in sight",
        "gui.frostescalation.panel.tip.radio": "Range %s%%, caravan in %s h",
        "gui.frostescalation.panel.tip.nitrogen": "Nitrogen: %s%%",
        "gui.frostescalation.panel.tip.show": "Click to show it in the world",
        "gui.frostescalation.panel.m": "%s m",
        "gui.frostescalation.weather.dir.n": "north", "gui.frostescalation.weather.dir.ne": "north-east",
        "gui.frostescalation.weather.dir.e": "east", "gui.frostescalation.weather.dir.se": "south-east",
        "gui.frostescalation.weather.dir.s": "south", "gui.frostescalation.weather.dir.sw": "south-west",
        "gui.frostescalation.weather.dir.w": "west", "gui.frostescalation.weather.dir.nw": "north-west",
    },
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
    models = os.path.join(assets, "models/block")
    states = os.path.join(assets, "blockstates")

    # loose blocks
    write_json(os.path.join(models, "melter_tank.json"), {"parent": "minecraft:block/cube_all", "textures": {"all": S + "melter_tank"}})
    write_json(os.path.join(models, "melter_hopper.json"), {"parent": "minecraft:block/cube_bottom_top", "textures": {
        "top": S + "melter_hopper_top", "side": S + "melter_iron", "bottom": S + "melter_iron"}})
    for name in OTHER:
        write_json(os.path.join(states, f"{name}.json"), {"variants": {"": {"model": f"{NS}:block/{name}"}}})

    # hearts: orientable, lit front while working; formed they are invisible
    for name, (front, side, top) in HEARTS.items():
        for lit in (False, True):
            write_json(os.path.join(models, f"{name}{'_on' if lit else ''}.json"), {"parent": "minecraft:block/orientable",
                       "textures": {"front": S + front + ("_on" if lit else ""), "side": side, "top": top}})
        variants = {}
        for facing, y in FACINGS.items():
            for formed in ("false", "true"):
                for lit in ("false", "true"):
                    m = f"{NS}:block/{name}{'_on' if lit == 'true' else ''}"
                    variants[f"facing={facing},formed={formed},lit={lit}"] = {"model": m, **({"y": y} if y else {})}
        write_json(os.path.join(states, f"{name}.json"), {"variants": variants})

    for name in MODEL_HEARTS:
        variants = {}
        for facing, y in FACINGS.items():
            for formed in ("false", "true"):
                for lit in ("false", "true"):
                    variants[f"facing={facing},formed={formed},lit={lit}"] = {"model": f"{NS}:block/{name}", **({"y": y} if y else {})}
        write_json(os.path.join(states, f"{name}.json"), {"variants": variants})
    for name in MODELED:
        write_json(os.path.join(states, f"{name}.json"), {"variants": {"": {"model": f"{NS}:block/{name}"}}})
    for name in PAINTED:
        write_json(os.path.join(states, f"{name}.json"), {"variants": {
            "red=true": {"model": f"{NS}:block/{name}_red"}, "red=false": {"model": f"{NS}:block/{name}_white"}}})

    # formed parts: invisible, only the particles of breaking them
    for part, kinds in PARTS.items():
        for k, tex in kinds.items():
            write_json(os.path.join(models, f"{part}_{k}.json"), {"textures": {"particle": tex}})
        write_json(os.path.join(states, f"{part}.json"), {"variants": {f"kind={k}": {"model": f"{NS}:block/{part}_{k}"} for k in kinds}})

    # item models
    for name in list(HEARTS) + OTHER + MODEL_HEARTS + MODELED:
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": f"{NS}:block/{name}"})
    for name in PAINTED:
        write_json(os.path.join(assets, f"models/item/{name}.json"), {"parent": f"{NS}:block/{name}_red"})

    # loot
    def self_drop(name):
        return {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{NS}:{name}"}],
                                                       "conditions": [{"condition": "minecraft:survives_explosion"}]}]}
    loot = os.path.join(data, "loot_table/blocks")
    for name in list(HEARTS) + OTHER + MODEL_HEARTS + MODELED + PAINTED:
        write_json(os.path.join(loot, f"{name}.json"), self_drop(name))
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
    for name in list(HEARTS) + OTHER + MODEL_HEARTS + MODELED + PAINTED + list(PARTS):
        if f"{NS}:{name}" not in tag["values"]:
            tag["values"].append(f"{NS}:{name}")
    write_json(pickaxe, tag)

    for lang, names in NAMES.items():
        path = os.path.join(assets, f"lang/{lang}.json")
        current = json.load(open(path, encoding="utf-8"))
        for key in [k for k in current if (k.startswith("gui.frostescalation.melter.") or k.startswith("gui.frostescalation.weather.")
                                           or k.startswith("gui.frostescalation.radio.") or k.startswith("gui.frostescalation.panel."))
                    and k not in names]:
            del current[key]
        current.update(names)
        write_json(path, current)


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE)
    print(SM.write_models(repo))
    SM.save_textures(repo)
    gui = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/gui")
    SG.melter().save(os.path.join(gui, "snow_melter.png"))
    SG.weather().save(os.path.join(gui, "weather_station.png"))
    SG.radio().save(os.path.join(gui, "radio_station.png"))
    SG.panel().save(os.path.join(gui, "control_panel.png"))
    write(repo)
    print("ok")
