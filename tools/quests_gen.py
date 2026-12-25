"""Generates the FTB Quests book into pack/config/ftbquests/quests/.

Edit the chapters below, then run: python tools/quests_gen.py

Every object id is a hash of its slug, so players keep their progress as long as slugs stay the same:
rename titles freely, but never a slug. Coordinates are in quest-book cells, y grows downwards.
A quest that has more than one task needs all of them. Rewards usually hint at the next quest.

Edits made in the in-game editor land on the server only and the next pack update overwrites them:
move anything worth keeping back into this file.
"""
import hashlib
import json
import shutil
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "pack" / "config" / "ftbquests" / "quests"
FORMAT_VERSION = 13  # BaseQuestFile.VERSION of FTB Quests 2101.1.x
LOCALE = "ru_ru"

FE = "frostescalation:"
FB = "frostbound:"
CS = "cold_sweat:"

lang = {}
used_ids = {}


# --- ids and SNBT ---------------------------------------------------------------
def oid(slug):
    """16 hex digits, positive as a signed long."""
    value = int.from_bytes(hashlib.sha256(slug.encode()).digest()[:8], "big") & 0x7FFFFFFFFFFFFFFF
    code = f"{value:016X}"
    if used_ids.setdefault(code, slug) != slug:
        raise SystemExit(f"id collision: {slug} and {used_ids[code]}")
    return code


class Long(int):
    pass


def snbt(value, depth=0):
    pad, end = "\t" * (depth + 1), "\t" * depth
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Long):
        return f"{int(value)}L"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value}d"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        if not value:
            return "{ }"
        rows = [f"{pad}{key if key.replace('_', '').isalnum() else json.dumps(key)}: {snbt(v, depth + 1)}" for key, v in value.items()]
        return "{\n" + "\n".join(rows) + f"\n{end}}}"
    if not value:
        return "[ ]"
    return "[\n" + "\n".join(pad + snbt(v, depth + 1) for v in value) + f"\n{end}]"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(snbt(data) + "\n", encoding="utf-8", newline="\n")


# --- tasks and rewards ------------------------------------------------------------
def stack(item):
    return {"id": item, "count": 1}


def have(item, count=1):
    """The player has the item; it is not taken away."""
    return {"type": "item", "item": stack(item), "count": Long(count)}


def advancement(name, title, criterion=""):
    return {"type": "advancement", "advancement": name, "criterion": criterion, "title": title}


def ruins(count):
    return {"type": "stat", "stat": FE + "ruins_found", "value": count, "title": f"Найдено руин: {count}"}


def check(title):
    return {"type": "checkmark", "title": title}


def give(item, count=1):
    return {"type": "item", "item": stack(item), "count": count}


def xp(amount):
    return {"type": "xp", "xp": amount}


# --- chapters -----------------------------------------------------------------------
def quest(slug, title, subtitle, desc, x, y, tasks, rewards, after=(), icon=None, shape=None, size=None, optional=False):
    code = oid(f"quest/{slug}")
    lang[f"quest.{code}.title"] = title
    lang[f"quest.{code}.quest_subtitle"] = subtitle
    lang[f"quest.{code}.quest_desc"] = desc
    out = {"id": code, "x": float(x), "y": float(y)}
    if after:
        out["dependencies"] = [oid(f"quest/{s}") for s in after]
    if icon:
        out["icon"] = stack(icon)
    if shape:
        out["shape"] = shape
    if size:
        out["size"] = float(size)
    if optional:
        out["optional"] = True
    out["tasks"] = []
    for i, task in enumerate(tasks):
        task = dict(task)
        task_id = oid(f"task/{slug}/{i}")
        if "title" in task:
            lang[f"task.{task_id}.title"] = task.pop("title")
        out["tasks"].append({"id": task_id, **task})
    out["rewards"] = [{"id": oid(f"reward/{slug}/{i}"), **reward} for i, reward in enumerate(rewards)]
    return out


def chapter(slug, title, subtitle, icon, quests, shape="circle"):
    code = oid(f"chapter/{slug}")
    lang[f"chapter.{code}.title"] = title
    lang[f"chapter.{code}.chapter_subtitle"] = subtitle
    return {"id": code, "group": GROUP, "order_index": len(CHAPTERS), "filename": slug, "icon": stack(icon),
            "default_quest_shape": shape, "default_hide_dependency_lines": False, "quests": quests, "quest_links": []}


GROUP = oid("group/frostbound")
lang[f"chapter_group.{GROUP}.title"] = "Frostbound"
lang[f"file.{'0' * 15}1.title"] = "Frostbound"
CHAPTERS = []

# Three lines: clothes (top), house (middle), defence (bottom). They all start at the campfire.
CHAPTERS.append(chapter("first_days", "Первые дни", ["Согреться, утеплиться, пережить первую осаду"], "minecraft:campfire", [
    quest("team", "Вместе теплее", "Собери отряд", [
        "Зима одна на всех: в общем мире проще греться у одной печи и держать одну стену.",
        "",
        "Открой меню команд FTB Teams (кнопка в инвентаре) и создай отряд или вступи в чужой: "
        "квесты засчитываются всему отряду, а награду каждый забирает себе.",
        "",
        "Играешь один — просто отметь задание.",
    ], 0, 0, [check("Я готов к зиме")], [give(FB + "pemmican", 3)], icon="minecraft:white_banner", shape="hexagon", size=1.5),
    quest("campfire", "Первый костёр", "Огонь важнее дома", [
        "Следи за температурой. На морозе она падает, и потом начинаешь терять здоровье.",
        "",
        "Костёр греет всех, кто рядом. Поставь его там, где собираешься жить: в укрытии тепло держится лучше.",
    ], 2.5, 0, [have("minecraft:campfire")], [give("minecraft:coal", 8), give("minecraft:white_wool", 4)], ["team"]),

    quest("felt", "Войлок", "Первая деталь", [
        "Сваляй войлок: 4 шерсти квадратом — 3 войлока.",
        "",
        "В Frostbound вещи собираются цепочками: из шерсти — войлок, из войлока — подкладка, "
        "из подкладки — рюкзак и тёплая броня. Наведи курсор на деталь, и увидишь, откуда она берётся и куда идёт.",
    ], 5, -2, [have(FB + "felt", 3)], [give("minecraft:string", 4)], ["campfire"]),
    quest("lining", "Тёплая подкладка", "Войлок, кожа и нить", [
        "Прошей войлок к коже ниткой. Подкладка греет как козий мех и нужна сразу в двух местах: в броне и в рюкзаке.",
    ], 7.5, -2, [have(FB + "lining")], [give("minecraft:leather", 4)], ["felt"]),
    quest("insulate", "Шуба своими руками", "Вшей подкладку в броню", [
        "Сделай швейный стол, положи в него броню и подкладку. Тепло добавляется к самой броне — менять её на "
        "«зимнюю» не придётся.",
        "",
        "Чем больше частей утеплено, тем дольше можно ходить вдали от огня.",
    ], 10, -3, [have(CS + "sewing_table"), advancement(CS + "insulate_armor", "Утеплить любую броню")],
        [give(FB + "felt", 4), xp(40)], ["lining"], icon="minecraft:leather_chestplate"),
    quest("backpack", "Рюкзак", "Первая ступень", [
        "Подкладка, сундук, кожа и нить — и руки свободны.",
        "",
        "Рюкзак растёт вместе с тобой: железному нужны латаные пластины, золотому — восстановленный механизм, "
        "алмазному — морозная сталь.",
    ], 10, -1, [have("sophisticatedbackpacks:backpack")], [give("minecraft:bread", 6), xp(30)], ["lining"]),

    # Критерий, а не всё достижение: целиком его получает только тот, кто сам поставил дымоход.
    quest("boiler", "Бойлер", "Тепло в доме", [
        "Булыжник, медь, печь и глубинный сланец — бойлер. Дымоход собирается из булыжника и ставится сверху: "
        "без него бойлер не греет.",
        "",
        "Положи уголь, дальше он справится сам: включится, когда под крышей рядом кто-то мёрзнет, "
        "а в пустом доме уголь не тратит. Первую минуту он разогревается.",
        "",
        "В сильный мороз он только замедляет остывание. Держись в тёплой одежде и копи на очаг.",
        "",
        "Ещё в нём можно подогреть воду в бурдюке.",
    ], 5, 0.5, [have(CS + "boiler"), have(CS + "smokestack"), advancement(CS + "use_smokestack", "Согреться от бойлера", "has_warmth")],
        [give("minecraft:coal", 16), xp(30)], ["campfire"], icon=CS + "boiler"),
    quest("hearth", "Очаг", "Тепло на весь дом", [
        "Очаг сильнее бойлера и греет на 20 блоков вокруг, пока есть топливо. Тепло расходится по воздуху, "
        "так что стены его держат, а в щели оно уходит: проверь крышу и углы.",
        "",
        "Рычаг не нужен: очаг, как и бойлер, включается сам, когда под крышей кто-то мёрзнет.",
    ], 7.5, 0.5, [have(CS + "hearth"), advancement(CS + "use_hearth", "Поставить очаг", "placed_hearth")], [give("minecraft:coal_block", 3), xp(60)], ["boiler"], icon=CS + "hearth", shape="gear", size=1.4),

    quest("pemmican", "Пеммикан", "Еда, которая не мешает идти", [
        "Два куска жареного мяса и сладкие ягоды. Сытно, и съедается быстро — на морозе некогда жевать.",
        "",
        "Возьми с собой пачку перед любой вылазкой.",
    ], 5, 3, [have(FB + "pemmican", 4)], [give("minecraft:sweet_berries", 8)], ["campfire"]),
    quest("walls", "Готовь стены", "До первой Ледяной ночи", [
        "С пятого дня мира приходят Ледяные ночи. Мобы идут волнами прямо к тебе и ломают блоки, а спать нельзя.",
        "",
        "Запасись факелами и стрелами, возьми щит. Обороняться лучше вместе: один держит дверь, другой стреляет с крыши.",
        "",
        "Когда ждать осаду, показывает строка в углу экрана.",
    ], 7.5, 3, [have("minecraft:shield"), have("minecraft:bow"), have("minecraft:arrow", 32), have("minecraft:torch", 32)],
        [give("minecraft:arrow", 32), give("minecraft:iron_ingot", 6)], ["pemmican"], icon="minecraft:shield"),
    quest("frost_night", "Пережить Ледяную ночь", "До рассвета", [
        "Доживи до рассвета в обычном мире, пока идёт осада, — и получишь Ледяное ядро. Ядро не заберут, его достаточно иметь.",
        "",
        "Ядра редкие. Не трать первое сразу: загляни в JEI, на что оно идёт.",
    ], 10, 3, [have(FE + "frost_core")], [give(FB + "pemmican", 6), xp(150)], ["walls"], shape="octagon", size=1.6),
    quest("elite", "Охота на элиту", "Ледяной осколок", [
        "Моб с подсвеченным именем — элитный: у него есть черты, он сильнее, зато с него может выпасть Ледяной осколок.",
        "",
        "Чем старше мир, тем чаще такие встречаются. «Взрывного» добивай издалека.",
    ], 7.5, 5, [have(FE + "frost_shard")], [give("minecraft:arrow", 16), xp(60)], ["pemmican"]),
    quest("snowshoes", "Снегоступы", "Необязательно, но приятно", [
        "Палки, кожа, нить и осколок. Раньше снегоступы попадались только в сундуках — теперь их можно сшить.",
    ], 10, 5, [have("artifacts:snowshoes")], [xp(40)], ["elite"], optional=True, shape="diamond"),
]))

# Mechanics (top), heat (middle), electrics (below); the expedition line runs along the bottom.
CHAPTERS.append(chapter("old_world", "Старый мир", ["Руины, находки и то, что из них ещё можно собрать"], FE + "rusty_gear", [
    quest("crowbar", "Лом", "Ключ от старого мира", [
        "Три железных слитка по диагонали.",
        "",
        "Ломом обломки разбираются быстрее и отдают всё, что в них есть, и только он открывает старые сейфы.",
    ], 0, 0, [have(FE + "crowbar")], [give(FB + "pemmican", 3)], icon=FE + "crowbar", shape="hexagon", size=1.5),
    quest("first_ruin", "Первая руина", "Подойди поближе", [
        "Свежие развалины начинаются примерно в 150 блоках от центра мира. Подойди вплотную — руина засчитается сама.",
        "",
        "Команда /frost ruins info покажет ближайшую. Осторожно: руину могут охранять.",
        "",
        "Лут в руинах не возобновляется. Берите в поход кого-нибудь ещё и делитесь: в дальних хватит на всех.",
    ], 2.5, 0, [ruins(1)], [give(FE + "scrap_metal", 8)], ["crowbar"], icon="frostescalation:old_circuit"),

    quest("patched_plate", "Латаная пластина", "Металлолом в дело", [
        "4 металлолома квадратом — пластина. Под прессом Create хватит двух.",
        "",
        "Нет металлолома? Пластина выходит и из железа с самородками, только дороже. Так устроены все детали: "
        "дешёвый путь через руины и дорогой с нуля.",
    ], 5, -2, [have(FB + "patched_plate", 4)], [give(FE + "rusty_gear", 2)], ["first_ruin"]),
    quest("cleaned_gear", "Без ржавчины", "Очищенная шестерня", [
        "Песком — из двух ржавых выйдет одна. Наждачной бумагой или промывкой Create — одна из одной.",
    ], 7.5, -2, [have(FB + "cleaned_gear", 2)], [give("create:shaft", 4)], ["patched_plate"]),
    quest("mechanism", "Восстановленный механизм", "Старый мир снова крутится", [
        "Две шестерни и две пластины на валу Create.",
        "",
        "Из него механизм точности Create собирается за 2 прохода вместо 5 и без брака. Он же нужен для золотого рюкзака.",
    ], 10, -2, [have(FB + "restored_mechanism")], [give("minecraft:gold_ingot", 4), xp(80)], ["cleaned_gear"], shape="gear", size=1.4),
    quest("iron_backpack", "Больше карманов", "Железный рюкзак", [
        "Углы из латаных пластин, бока из железа. Вещи внутри при улучшении остаются.",
    ], 7.5, -3.5, [have("sophisticatedbackpacks:iron_backpack")], [xp(40)], ["patched_plate", "backpack"], optional=True, shape="diamond"),

    quest("firebrick", "Огнеупор", "Кирпич, который не трескается", [
        "Готовый огнеупорный кирпич лежит в дальних руинах и котельных.",
        "",
        "Свой: 2 глины, песок и уголь — огнеупорная глина, а из печи выйдет кирпич.",
    ], 5, 2, [have(FE + "firebrick", 4)], [give(FE + "copper_wire", 6)], ["first_ruin"]),
    quest("heating_coil", "Нагревательная спираль", "Медь на огнеупоре", [
        "Медный провод годится любой: из руин, из Immersive Engineering или из Create.",
        "",
        "Спираль стоит внутри всего, что греет: внешний нагреватель IE, теплогенератор и нагреватели Mekanism, нагреватель кирки.",
    ], 7.5, 2, [have(FB + "heating_coil")], [give("minecraft:copper_ingot", 8)], ["firebrick"]),
    quest("stove", "Горячая кухня", "Кухонная плита Farmer's Delight", [
        "Огнеупорный кирпич, железо и костёр. С плитой и сковородой на морозе едят как люди.",
    ], 10, 2, [have("farmersdelight:stove")], [give("minecraft:beef", 6), xp(40)], ["firebrick"], optional=True, shape="diamond"),

    quest("board", "Восстановленная плата", "Она ещё помнит", [
        "Старые платы лежат в дальних руинах и в мёртвых агрегатах. Перепаяй плату медной проволокой и редстоуном.",
        "",
        "Без руин плата собирается из электронной лампы Immersive Engineering.",
    ], 5, 0, [have(FB + "restored_board")], [give("minecraft:redstone", 12)], ["first_ruin"]),
    quest("control_unit", "Блок управления", "Где сходятся механика и электрика", [
        "Плата, шестерня и две латаные пластины.",
        "",
        "Дальше из него собирают ветрогенератор и сейсмический вибромеханизм Mekanism и колонковый бур IE.",
    ], 10, 0, [have(FB + "control_unit")], [xp(120)], ["board", "cleaned_gear"], shape="gear", size=1.4),

    quest("frost_dust", "Морозная пыль", "Осколок в жёрнов", [
        "Ледяной осколок руками растирается в 2 пыли, в жёрнове Create — в 3.",
    ], 0, 2.5, [have(FB + "frost_dust", 2)], [give("minecraft:amethyst_shard", 2)], ["elite", "crowbar"]),
    quest("ice_lens", "Ледяная линза", "Видеть холод", [
        "Пыль, стекло и аметист. Линза стоит в термолите и в очках ночного видения.",
    ], -2.5, 1.8, [have(FB + "ice_lens")], [give("minecraft:copper_ingot", 6)], ["frost_dust"]),
    quest("frost_steel", "Морозная сталь", "Сталь, закалённая зимой", [
        "Плавильная печь IE: слиток стали и пыль — один слиток. Механический смешиватель Create с горелкой "
        "закаляет на той же пыли вдвое больше стали.",
        "",
        "Сталь идёт на алмазный рюкзак и землеройные когти.",
    ], -2.5, 3.2, [have(FB + "frost_steel")], [xp(120)], ["frost_dust"]),

    quest("three_ruins", "Три руины", "Разведка", [
        "Найди три разные руины. Старые карты из ящиков ведут к следующим.",
    ], 2.5, 3, [ruins(3)], [give(FE + "scrap_metal", 12), give("minecraft:torch", 32)], ["first_ruin"], icon="minecraft:filled_map"),
    quest("boiler_house", "Котельная", "Там, где было тепло", [
        "Котельные стоят дальше, в 700–2200 блоках от центра мира. Карту к ближайшей ищи на метеостанции.",
        "",
        "В шкафу котельщика всегда лежит термоэлемент.",
    ], 2.5, 5, [advancement(FE + "ruins/boiler_house", "Найти котельную")],
        [give(FE + "firebrick", 6), xp(120)], ["three_ruins"], icon="minecraft:blast_furnace", size=1.3),
    quest("thermal_element", "Термоэлемент", "Не выбрасывай", [
        "Рецептов с ним пока нет — и это не ошибка. Термоэлемент станет сердцем печи поселения, которую мы ещё делаем.",
        "",
        "Сложите найденные в общий сундук: печь будет одна на всех.",
    ], 0, 5, [have(FE + "thermal_element")], [xp(100)], ["boiler_house"], shape="octagon", size=1.4),
    quest("deep_frost", "За край карты", "Вечная мерзлота", [
        "Дальше 2200 блоков от центра метель вокруг руин не стихает. Буровые, заводы, ледокол, элитная охрана "
        "и Страж руины.",
        "",
        "Одному там делать нечего. Соберите отряд: утеплённая броня, пеммикан, щиты, лом для сейфов — и договоритесь, "
        "кто прикрывает отход.",
    ], 2.5, 7, [advancement(FE + "ruins/deep_frost", "Дойти до руины в вечной мерзлоте")],
        [give(FE + "frost_shard", 4), xp(300)], ["boiler_house"], icon="minecraft:blue_ice", shape="octagon", size=1.6),
], shape="rsquare"))


def main():
    known = {quest["id"] for ch in CHAPTERS for quest in ch["quests"]}
    for ch in CHAPTERS:
        for q in ch["quests"]:
            missing = [used_ids[d] for d in q.get("dependencies", []) if d not in known]
            if missing:
                raise SystemExit(f"{used_ids[q['id']]} depends on unknown {missing}")

    shutil.rmtree(OUT, ignore_errors=True)
    write(OUT / "data.snbt", {
        "version": FORMAT_VERSION,
        "default_reward_team": False,
        "default_consume_items": False,
        "default_autoclaim_rewards": "disabled",
        "default_quest_shape": "circle",
        "default_quest_disable_jei": False,
        "emergency_items_cooldown": 300,
        "drop_loot_crates": False,
        "disable_gui": False,
        "grid_scale": 0.5,
        "pause_game": False,
        "lock_message": "",
        "progression_mode": "flexible",
        "detection_delay": 20,
        "show_lock_icons": True,
        "drop_book_on_death": False,
        "hide_excluded_quests": False,
        "fallback_locale": LOCALE,
        "verify_on_load": False,
    })
    write(OUT / "chapter_groups.snbt", {"chapter_groups": [{"id": GROUP}]})
    for ch in CHAPTERS:
        write(OUT / "chapters" / f"{ch['filename']}.snbt", ch)
    write(OUT / "lang" / f"{LOCALE}.snbt", dict(sorted(lang.items())))
    print(f"{len(CHAPTERS)} chapters, {len(known)} quests -> {OUT}")


if __name__ == "__main__":
    main()
