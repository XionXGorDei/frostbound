"""Generates the Pufferfish's Skills trees into pack/config/puffish_skills/.

Edit the TREES table below, then run: python tools/skills_gen.py
Each branch is a straight line of nodes going out from its root in the given direction;
the last node of a branch is its keystone (bigger frame, higher cost).
"""
import json
import math
import shutil
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "pack" / "config" / "puffish_skills"
STEP = 36  # pixels between neighbouring nodes


def attr(attribute, value, operation="addition"):
    return {"type": "puffish_skills:attribute", "data": {"attribute": attribute, "value": value, "operation": operation}}


def item(i):
    return {"type": "item", "data": {"item": i}}


def effect(e):
    return {"type": "effect", "data": {"effect": e}}


# --- node definitions -------------------------------------------------------
# id: (title, description, icon, rewards, extra) ; extra may hold cost / required_spent_points
D = {
    # Survival
    "s_root": ("Закалка", "Холод пробирает чуть медленнее.", item("minecraft:snowball"),
               [attr("cold_sweat:cold_dampening", 0.05)], {}),
    "s_damp": ("Морозостойкость", "Замерзаешь на 6% медленнее.", item("minecraft:leather_chestplate"),
               [attr("cold_sweat:cold_dampening", 0.06)], {}),
    "s_res": ("Толстая кожа", "Урон от холода −8%.", item("minecraft:rabbit_hide"),
              [attr("cold_sweat:cold_resistance", 0.08)], {}),
    "s_hp": ("Крепкое здоровье", "+1 сердце.", effect("minecraft:health_boost"),
             [attr("generic.max_health", 2)], {}),
    "s_regen": ("Быстрое восстановление", "Естественная регенерация +10%.", effect("minecraft:regeneration"),
                [attr("puffish_attributes:natural_regeneration", 0.10, "multiply_total")], {}),
    "s_heal": ("Живучесть", "Любое лечение +8%.", item("minecraft:golden_apple"),
               [attr("puffish_attributes:healing", 0.08, "multiply_total")], {}),
    "s_eat": ("Быстрый перекус", "Ешь и пьёшь на 15% быстрее.", item("minecraft:bread"),
              [attr("puffish_attributes:consuming_speed", 0.15, "multiply_total")], {}),
    "s_fall": ("Мягкий снег", "Урон от падения −10%.", item("minecraft:snow_block"),
               [attr("puffish_attributes:fall_reduction", 0.10)], {}),
    "s_key_cold": ("Дитя зимы", "Замерзаешь на 20% медленнее, урон от холода −15%.", item("minecraft:blue_ice"),
                   [attr("cold_sweat:cold_dampening", 0.20), attr("cold_sweat:cold_resistance", 0.15)],
                   {"cost": 3, "required_spent_points": 8}),
    "s_key_life": ("Второе дыхание", "+2 сердца, лечение +20%.", item("minecraft:totem_of_undying"),
                   [attr("generic.max_health", 4), attr("puffish_attributes:healing", 0.20, "multiply_total")],
                   {"cost": 3, "required_spent_points": 8}),
    "s_key_walk": ("Следопыт", "Скорость +8%, урон от падения −25%.", item("minecraft:leather_boots"),
                   [attr("generic.movement_speed", 0.08, "multiply_total"), attr("puffish_attributes:fall_reduction", 0.25)],
                   {"cost": 3, "required_spent_points": 8}),

    # Combat — three exclusive roles
    "c_root_berserk": ("Берсерк", "Путь ближнего боя. Выбор роли навсегда.", item("minecraft:iron_axe"),
                       [attr("puffish_attributes:melee_damage", 0.05, "multiply_total")], {}),
    "c_root_guard": ("Страж", "Путь защитника. Выбор роли навсегда.", item("minecraft:shield"),
                     [attr("generic.armor", 2)], {}),
    "c_root_ranger": ("Стрелок", "Путь дальнего боя. Выбор роли навсегда.", item("minecraft:bow"),
                      [attr("puffish_attributes:ranged_damage", 0.05, "multiply_total")], {}),
    "c_melee": ("Тяжёлая рука", "Урон в ближнем бою +4%.", effect("minecraft:strength"),
                [attr("puffish_attributes:melee_damage", 0.04, "multiply_total")], {}),
    "c_aspeed": ("Ярость", "Скорость атаки +5%.", item("minecraft:golden_sword"),
                 [attr("generic.attack_speed", 0.05, "multiply_total")], {}),
    "c_lifesteal": ("Кровь за кровь", "Вампиризм +2% от нанесённого урона.", item("minecraft:redstone"),
                    [attr("puffish_attributes:life_steal", 0.02)], {}),
    "c_armor": ("Закалённая броня", "+1 броня.", item("minecraft:iron_chestplate"),
                [attr("generic.armor", 1)], {}),
    "c_resist": ("Стойкость", "Получаемый урон −3%.", effect("minecraft:resistance"),
                 [attr("puffish_attributes:resistance", 0.03, "multiply_total")], {}),
    "c_hp": ("Широкие плечи", "+1 сердце.", effect("minecraft:health_boost"),
             [attr("generic.max_health", 2)], {}),
    "c_kb": ("Непоколебимость", "Сопротивление отбрасыванию +10%.", item("minecraft:anvil"),
             [attr("generic.knockback_resistance", 0.10)], {}),
    "c_ranged": ("Меткость", "Урон в дальнем бою +4%.", item("minecraft:arrow"),
                 [attr("puffish_attributes:ranged_damage", 0.04, "multiply_total")], {}),
    "c_bowspeed": ("Тугая тетива", "Скорость стрел из лука и арбалета +8%.", item("minecraft:crossbow"),
                   [attr("puffish_attributes:bow_projectile_speed", 0.08, "multiply_total"),
                    attr("puffish_attributes:crossbow_projectile_speed", 0.08, "multiply_total")], {}),
    "c_speed": ("Лёгкий шаг", "Скорость передвижения +4%.", effect("minecraft:speed"),
                [attr("generic.movement_speed", 0.04, "multiply_total")], {}),
    "c_key_berserk": ("Безумие битвы", "Урон в ближнем бою +12%, вампиризм +4%.", item("minecraft:netherite_axe"),
                      [attr("puffish_attributes:melee_damage", 0.12, "multiply_total"), attr("puffish_attributes:life_steal", 0.04)],
                      {"cost": 3, "required_spent_points": 8}),
    "c_key_guard": ("Несокрушимый", "Урон −10%, +2 сердца, отражение 10% урона.", item("minecraft:netherite_chestplate"),
                    [attr("puffish_attributes:resistance", 0.10, "multiply_total"), attr("generic.max_health", 4),
                     attr("puffish_attributes:damage_reflection", 0.10)],
                    {"cost": 3, "required_spent_points": 8}),
    "c_key_ranger": ("Снайпер", "Урон в дальнем бою +12%, пробивание брони +10%.", item("minecraft:spectral_arrow"),
                     [attr("puffish_attributes:ranged_damage", 0.12, "multiply_total"), attr("puffish_attributes:armor_shred", 0.10)],
                     {"cost": 3, "required_spent_points": 8}),

    # Industry
    "i_root": ("Работяга", "Копаешь на 5% быстрее.", item("minecraft:iron_pickaxe"),
               [attr("puffish_attributes:mining_speed", 0.05, "multiply_base")], {}),
    "i_mine": ("Твёрдая рука", "Скорость добычи +5%.", effect("minecraft:haste"),
               [attr("puffish_attributes:mining_speed", 0.05, "multiply_base")], {}),
    "i_fortune": ("Чутьё рудокопа", "Удача добычи +0.1 (шанс доп. дропа с руд).", item("minecraft:raw_iron"),
                  [attr("puffish_attributes:fortune", 0.1)], {}),
    "i_reach": ("Длинные руки", "Дальность взаимодействия с блоками +0.5.", item("minecraft:stick"),
                [attr("player.block_interaction_range", 0.5)], {}),
    "i_luck": ("Везунчик", "Удача +0.25 (лут в сундуках, рыбалка).", effect("minecraft:luck"),
               [attr("generic.luck", 0.25)], {}),
    "i_xp": ("Смекалка", "Опыт +5%.", item("minecraft:experience_bottle"),
             [attr("puffish_attributes:experience", 0.05, "multiply_total")], {}),
    "i_repair": ("Бережливость", "Стоимость починки на наковальне −5%.", item("minecraft:anvil"),
                 [attr("puffish_attributes:repair_cost", -0.05, "multiply_total")], {}),
    "i_key_miner": ("Горный король", "Скорость добычи +15%, удача добычи +0.3.", item("minecraft:diamond_pickaxe"),
                    [attr("puffish_attributes:mining_speed", 0.15, "multiply_base"), attr("puffish_attributes:fortune", 0.3)],
                    {"cost": 3, "required_spent_points": 8}),
    "i_key_engineer": ("Инженер", "Дальность взаимодействия +1.5, починка −15%.", item("minecraft:piston"),
                       [attr("player.block_interaction_range", 1.5), attr("puffish_attributes:repair_cost", -0.15, "multiply_total")],
                       {"cost": 3, "required_spent_points": 8}),

    # Frost soul — experience only from elites, Frost Heralds and surviving Frost Nights (see frostescalation config)
    "f_root": ("Ледяное сердце", "Урон от холода −10%.", item("frostescalation:frost_shard"),
               [attr("cold_sweat:cold_resistance", 0.10)], {}),
    "f_reflect": ("Ледяная корка", "Отражаешь 4% полученного урона.", item("minecraft:packed_ice"),
                  [attr("puffish_attributes:damage_reflection", 0.04)], {}),
    "f_steal": ("Холодная жажда", "Вампиризм +2%.", item("minecraft:ghast_tear"),
                [attr("puffish_attributes:life_steal", 0.02)], {}),
    "f_stealth": ("Метельный призрак", "Мобы замечают тебя позже (скрытность +10%).", item("minecraft:white_wool"),
                  [attr("puffish_attributes:stealth", 0.10)], {}),
    "f_shred": ("Морозный укус", "Пробивание брони +5%.", item("minecraft:prismarine_shard"),
                [attr("puffish_attributes:armor_shred", 0.05)], {}),
    "f_damp": ("Внутренний лёд", "Замерзаешь на 8% медленнее.", item("minecraft:ice"),
               [attr("cold_sweat:cold_dampening", 0.08)], {}),
    "f_key": ("Повелитель стужи", "Урон от холода −40%, замерзаешь на 25% медленнее, урон по тебе −5%.",
              item("frostescalation:frost_core"),
              [attr("cold_sweat:cold_resistance", 0.40), attr("cold_sweat:cold_dampening", 0.25),
               attr("puffish_attributes:resistance", 0.05, "multiply_total")],
              {"cost": 4, "required_spent_points": 10}),
}

# --- trees --------------------------------------------------------------------
# branches: (root definition or None to continue from the shared root, angle in degrees, [definitions...])
TREES = {
    "survival": {
        "title": "❄ Выживание", "icon": item("minecraft:campfire"), "background": "minecraft:textures/block/snow.png",
        "description": "Опыт: еда, полученный урон, пройденный путь.",
        "root": "s_root",
        "branches": [
            (-90, ["s_damp", "s_res", "s_damp", "s_res", "s_damp", "s_key_cold"]),
            (30, ["s_hp", "s_regen", "s_hp", "s_heal", "s_hp", "s_key_life"]),
            (150, ["s_eat", "s_fall", "s_eat", "s_fall", "s_regen", "s_key_walk"]),
        ],
        "experience": {
            "experience_per_level": {"type": "expression", "data": {"expression": "min(25 + level * 10, 250)"}},
            "sources": [
                {"type": "puffish_skills:eat_food", "data": {
                    "variables": {"nutrition": {"operations": [{"type": "get_eaten_item_stack"}, {"type": "get_item"}, {"type": "get_nutrition"}]}},
                    "experience": "nutrition"}},
                {"type": "puffish_skills:take_damage", "data": {
                    "variables": {"damage": {"operations": [{"type": "get_taken_damage"}]}},
                    "experience": "min(damage, 10)"}},
                {"type": "puffish_skills:increase_stat", "data": {
                    "variables": {
                        "amount": {"operations": [{"type": "get_increase_amount"}]},
                        "walk": {"operations": [{"type": "get_stat"}, {"type": "puffish_skills:test", "data": {"stat": "minecraft.custom:minecraft.walk_one_cm"}}]},
                        "sprint": {"operations": [{"type": "get_stat"}, {"type": "puffish_skills:test", "data": {"stat": "minecraft.custom:minecraft.sprint_one_cm"}}]},
                    },
                    "experience": [{"condition": "walk | sprint", "expression": "amount / 1500"}]}},
            ],
        },
    },
    "combat": {
        "title": "⚔ Бой", "icon": item("minecraft:iron_sword"), "background": "minecraft:textures/gui/advancements/backgrounds/adventure.png",
        "description": "Опыт: убийства мобов (элиты дают втрое больше). Роль выбирается один раз.",
        "exclusive_root": True,
        "branches": [
            ("c_root_berserk", -90, ["c_melee", "c_aspeed", "c_melee", "c_lifesteal", "c_aspeed", "c_key_berserk"]),
            ("c_root_guard", 30, ["c_armor", "c_resist", "c_hp", "c_kb", "c_resist", "c_key_guard"]),
            ("c_root_ranger", 150, ["c_ranged", "c_bowspeed", "c_speed", "c_ranged", "c_bowspeed", "c_key_ranger"]),
        ],
        "experience": {
            "experience_per_level": {"type": "expression", "data": {"expression": "min(20 + level * 8, 200)"}},
            "sources": [
                {"type": "puffish_skills:kill_entity", "data": {
                    "variables": {
                        "dropped_xp": {"operations": [{"type": "get_dropped_experience"}]},
                        "max_health": {"operations": [{"type": "get_killed_living_entity"}, {"type": "get_max_health"}]},
                    },
                    "experience": "dropped_xp + max_health / 20",
                    "anti_farming": {"limit_per_chunk": 20, "reset_after_seconds": 300}}},
            ],
        },
    },
    "industry": {
        "title": "⚙ Промышленник", "icon": item("minecraft:iron_pickaxe"), "background": "minecraft:textures/block/stone.png",
        "description": "Опыт: добыча камня и руд.",
        "root": "i_root",
        "branches": [
            (-60, ["i_mine", "i_fortune", "i_mine", "i_fortune", "i_mine", "i_key_miner"]),
            (60, ["i_reach", "i_repair", "i_xp", "i_reach", "i_repair", "i_key_engineer"]),
            (180, ["i_luck", "i_xp", "i_luck"]),
        ],
        "experience": {
            "experience_per_level": {"type": "expression", "data": {"expression": "min(40 + level * 15, 350)"}},
            "sources": [
                {"type": "puffish_skills:mine_block", "data": {
                    "variables": {
                        "stone": {"operations": [{"type": "get_mined_block_state"}, {"type": "puffish_skills:test", "data": {"block": "#minecraft:base_stone_overworld"}}]},
                        "ore": {"operations": [{"type": "get_mined_block_state"}, {"type": "puffish_skills:test", "data": {"block": "#c:ores"}}]},
                    },
                    "experience": [
                        {"condition": "ore", "expression": "10"},
                        {"condition": "stone & !ore", "expression": "1"},
                    ]}},
            ],
        },
    },
    "frost": {
        "title": "✦ Ледяная душа", "icon": item("frostescalation:frost_core"), "background": "minecraft:textures/block/blue_ice.png",
        "description": "Опыт: убийство элит (25), Вестника мороза (150), пережитая Ледяная ночь (100).",
        "root": "f_root",
        "branches": [
            (-45, ["f_reflect", "f_steal", "f_reflect", "f_key"]),
            (90, ["f_stealth", "f_shred", "f_damp", "f_shred"]),
            (-160, ["f_damp", "f_steal", "f_stealth"]),
        ],
        # Experience is granted by the Frost Escalation mod through /puffish_skills experience add.
        "experience": {
            "experience_per_level": {"type": "expression", "data": {"expression": "min(50 + level * 25, 400)"}},
            "sources": [],
        },
    },
}


def text(s):
    return {"text": s}


def definition(def_id):
    title, desc, icon, rewards, extra = D[def_id]
    keystone = "cost" in extra
    out = {
        "title": text(title),
        "description": text(desc),
        "icon": icon,
        "frame": {"type": "advancement", "data": {"frame": "challenge" if keystone else ("goal" if def_id.endswith("root") or "_root_" in def_id else "task")}},
        "rewards": rewards,
    }
    out.update(extra)
    return out


def build(name, tree):
    skills, normal, exclusive = {}, [], []
    used = set()

    def add_skill(sid, x, y, def_id, root=False):
        skills[sid] = {"x": round(x), "y": round(y), "definition": def_id}
        if root:
            skills[sid]["root"] = True
        used.add(def_id)

    roots = []
    shared_root = tree.get("root")
    if shared_root:
        add_skill("root", 0, 0, shared_root, root=True)

    for bi, branch in enumerate(tree["branches"]):
        if shared_root:
            angle, nodes = branch
            prev, start = "root", 1
        else:
            root_def, angle, nodes = branch
            rad = math.radians(angle)
            sid = f"b{bi}_0"
            add_skill(sid, math.cos(rad) * STEP, math.sin(rad) * STEP, root_def, root=True)
            roots.append(sid)
            prev, start = sid, 2
        rad = math.radians(angle)
        for ni, def_id in enumerate(nodes):
            dist = (ni + start) * STEP
            sid = f"b{bi}_{ni + 1}"
            add_skill(sid, math.cos(rad) * dist, math.sin(rad) * dist, def_id)
            normal.append([prev, sid])
            prev = sid

    for i in range(len(roots)):
        for j in range(i + 1, len(roots)):
            exclusive.append([roots[i], roots[j]])

    category = {
        "title": text(tree["title"]),
        "description": text(tree["description"]),
        "icon": tree["icon"],
        "background": tree["background"],
        "unlocked_by_default": True,
    }
    if tree.get("exclusive_root"):
        category["exclusive_root"] = True

    connections = {"normal": {"bidirectional": normal}}
    if exclusive:
        connections["exclusive"] = {"bidirectional": exclusive}

    folder = OUT / "categories" / name
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "category.json": category,
        "definitions.json": {d: definition(d) for d in sorted(used)},
        "skills.json": skills,
        "connections.json": connections,
        "experience.json": tree["experience"],
    }
    for fname, data in files.items():
        (folder / fname).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(skills)


def main():
    if (OUT / "categories").exists():
        shutil.rmtree(OUT / "categories")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "config.json").write_text(json.dumps(
        {"version": 3, "show_warnings": True, "categories": list(TREES)}, indent=2) + "\n", encoding="utf-8")
    for name, tree in TREES.items():
        print(f"{name}: {build(name, tree)} skills")


if __name__ == "__main__":
    main()
