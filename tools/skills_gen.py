"""Generates the Pufferfish's Skills trees into pack/config/puffish_skills/.

Edit the definitions (D) and the tree layouts at the bottom, then run: python tools/skills_gen.py

Node kinds: normal (1 point), notable (2 points, "goal" frame), keystone (3-4 points, "challenge" frame,
needs points already spent in the tree). Every tree has a point limit well below its total cost,
so players have to pick a path. Keystones that share a branch are mutually exclusive.
Skills with "tag" rewards switch on abilities implemented in the Frost Escalation mod (fb.* tags).
"""
import json
import math
import shutil
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "pack" / "config" / "puffish_skills"
STEP = 34  # pixels per grid cell


# --- helpers ------------------------------------------------------------------
def attr(attribute, value, operation="addition"):
    return {"type": "puffish_skills:attribute", "data": {"attribute": attribute, "value": value, "operation": operation}}


def mul(attribute, value):
    return attr(attribute, value, "multiply_total")


def tag(name):
    return {"type": "puffish_skills:tag", "data": {"tag": name}}


def item(i):
    return {"type": "item", "data": {"item": i}}


def effect(e):
    return {"type": "effect", "data": {"effect": e}}


PA = "puffish_attributes:"
CS = "cold_sweat:"
D = {}


def normal(def_id, title, desc, icon, rewards):
    D[def_id] = dict(title=title, desc=desc, icon=icon, rewards=rewards, kind="normal")


def notable(def_id, title, desc, icon, rewards):
    D[def_id] = dict(title=title, desc=desc, icon=icon, rewards=rewards, kind="notable")


def keystone(def_id, title, desc, icon, rewards, cost=3):
    D[def_id] = dict(title=title, desc=desc, icon=icon, rewards=rewards, kind="keystone", cost=cost)


def root(def_id, title, desc, icon, rewards):
    D[def_id] = dict(title=title, desc=desc, icon=icon, rewards=rewards, kind="root")


# --- ❄ Survival ---------------------------------------------------------------
root("s_root", "Закалка", "Холод пробирает чуть медленнее.", item("minecraft:snowball"), [attr(CS + "cold_dampening", 0.05)])
normal("s_damp", "Морозостойкость", "Замерзаешь на 5% медленнее.", item("minecraft:leather_chestplate"), [attr(CS + "cold_dampening", 0.05)])
normal("s_res", "Грубая кожа", "Урон от холода −6%.", item("minecraft:rabbit_hide"), [attr(CS + "cold_resistance", 0.06)])
normal("s_hp", "Крепкое здоровье", "+1 сердце.", effect("minecraft:health_boost"), [attr("generic.max_health", 2)])
normal("s_regen", "Восстановление", "Естественная регенерация +8%.", effect("minecraft:regeneration"), [mul(PA + "natural_regeneration", 0.08)])
normal("s_heal", "Живучесть", "Любое лечение +6%.", item("minecraft:glistering_melon_slice"), [mul(PA + "healing", 0.06)])
normal("s_eat", "Быстрый перекус", "Ешь и пьёшь на 10% быстрее.", item("minecraft:bread"), [mul(PA + "consuming_speed", 0.10)])
normal("s_fall", "Мягкий снег", "Урон от падения ниже.", item("minecraft:snow_block"), [attr(PA + "fall_reduction", 0.5)])
normal("s_speed", "Лёгкий шаг", "Скорость передвижения +3%.", effect("minecraft:speed"), [mul("generic.movement_speed", 0.03)])
normal("s_jump", "Прыгучесть", "Прыжок выше на 5%.", effect("minecraft:jump_boost"), [mul(PA + "jump", 0.05)])
normal("s_sprint", "Выносливый бегун", "Скорость бега +5%.", item("minecraft:leather_boots"), [mul(PA + "sprinting_speed", 0.05)])
notable("s_n_hide", "Толстая шкура", "Урон от холода −12%, +1 броня.", item("minecraft:leather_horse_armor"),
        [attr(CS + "cold_resistance", 0.12), attr("generic.armor", 1)])
notable("s_n_heart", "Крепкое сердце", "+1 сердце, лечение +8%.", item("minecraft:golden_apple"),
        [attr("generic.max_health", 2), mul(PA + "healing", 0.08)])
notable("s_n_light", "Лёгкая поступь", "Скорость +4%, прыжок +8%.", item("minecraft:feather"),
        [mul("generic.movement_speed", 0.04), mul(PA + "jump", 0.08)])
notable("s_n_cook", "Походный повар", "Еда быстрее (+15%), регенерация +10%.", item("minecraft:campfire"),
        [mul(PA + "consuming_speed", 0.15), mul(PA + "natural_regeneration", 0.10)])
keystone("s_k_winterchild", "Дитя зимы", "Замерзаешь на 20% медленнее, урон от холода −10%.\n★ Способность: иней метели на тебя не действует.",
         item("minecraft:blue_ice"), [attr(CS + "cold_dampening", 0.20), attr(CS + "cold_resistance", 0.10), tag("fb.thick_blood")])
keystone("s_k_walrus", "Морж", "Урон от холода −35%, но −1 сердце.", item("minecraft:cod"),
         [attr(CS + "cold_resistance", 0.35), attr("generic.max_health", -2)])
keystone("s_k_secondwind", "Второе дыхание", "Лечение +12%.\n★ Способность: при здоровье ниже 25% — регенерация II и поглощение (раз в 3 минуты).",
         item("minecraft:totem_of_undying"), [mul(PA + "healing", 0.12), tag("fb.second_wind")])
keystone("s_k_bear", "Медвежья стать", "+3 сердца, но скорость −5%.", item("minecraft:honey_bottle"),
         [attr("generic.max_health", 6), mul("generic.movement_speed", -0.05)])
keystone("s_k_leopard", "Снежный барс", "Скорость +8%, прыжок +15%, урон от падения сильно ниже.", item("minecraft:white_wool"),
         [mul("generic.movement_speed", 0.08), mul(PA + "jump", 0.15), attr(PA + "fall_reduction", 2)])
keystone("s_k_tracker", "Следопыт", "Скорость бега +15%, выносливость +20%.", item("minecraft:compass"),
         [mul(PA + "sprinting_speed", 0.15), mul(PA + "stamina", 0.20)])
keystone("s_k_tireless", "Неутомимый", "Регенерация +25%, выносливость +15%.", item("minecraft:cooked_beef"),
         [mul(PA + "natural_regeneration", 0.25), mul(PA + "stamina", 0.15)])
keystone("s_k_hearth", "Хранитель очага", "+1 сердце, замерзаешь на 10% медленнее, лечение +10%.", item("minecraft:soul_campfire"),
         [attr("generic.max_health", 2), attr(CS + "cold_dampening", 0.10), mul(PA + "healing", 0.10)])

# --- ⚔ Combat -------------------------------------------------------------------
notable("c_center", "Охотник на элит", "★ Способность: +15% урона по элитным мобам и Вестнику мороза.", item("frostescalation:frost_shard"),
        [tag("fb.elite_hunter")])
normal("c_g_hp", "Широкие плечи", "+1 сердце.", effect("minecraft:health_boost"), [attr("generic.max_health", 2)])
normal("c_g_armor", "Наплечники", "+1 броня.", item("minecraft:iron_helmet"), [attr("generic.armor", 1)])
normal("c_g_speed", "Боевая стойка", "Скорость +3%.", effect("minecraft:speed"), [mul("generic.movement_speed", 0.03)])
root("c_root_berserk", "Берсерк", "Роль ближнего боя: урон +5%. Роль выбирается один раз.", item("minecraft:iron_axe"), [mul(PA + "melee_damage", 0.05)])
root("c_root_guard", "Страж", "Роль защитника: +2 брони. Роль выбирается один раз.", item("minecraft:shield"), [attr("generic.armor", 2)])
root("c_root_ranger", "Стрелок", "Роль дальнего боя: урон +5%. Роль выбирается один раз.", item("minecraft:bow"), [mul(PA + "ranged_damage", 0.05)])
# Berserker
normal("c_melee", "Тяжёлая рука", "Урон в ближнем бою +4%.", effect("minecraft:strength"), [mul(PA + "melee_damage", 0.04)])
normal("c_aspeed", "Шквал ударов", "Скорость атаки +4%.", item("minecraft:golden_sword"), [mul("generic.attack_speed", 0.04)])
normal("c_axe", "Топорщик", "Урон топором +6%.", item("minecraft:stone_axe"), [mul(PA + "axe_damage", 0.06)])
normal("c_sword", "Мечник", "Урон мечом +6%.", item("minecraft:stone_sword"), [mul(PA + "sword_damage", 0.06)])
normal("c_shred", "Рассечение", "Пробивание брони +4%.", item("minecraft:flint"), [attr(PA + "armor_shred", 0.04)])
normal("c_steal", "Жажда крови", "Вампиризм +1.5%.", item("minecraft:redstone"), [attr(PA + "life_steal", 0.015)])
notable("c_n_rage", "Ярость", "Ближний урон +6%, скорость атаки +5%.", item("minecraft:blaze_powder"),
        [mul(PA + "melee_damage", 0.06), mul("generic.attack_speed", 0.05)])
keystone("c_k_executioner", "Палач", "Ближний урон +15%, пробивание брони +12%, но −1 сердце.", item("minecraft:netherite_axe"),
         [mul(PA + "melee_damage", 0.15), attr(PA + "armor_shred", 0.12), attr("generic.max_health", -2)])
keystone("c_k_bloodsucker", "Кровопийца", "Вампиризм +5%, лечение +15%.", item("minecraft:ghast_tear"),
         [attr(PA + "life_steal", 0.05), mul(PA + "healing", 0.15)])
# Guardian
normal("c_armor", "Закалённая броня", "+1 броня.", item("minecraft:iron_chestplate"), [attr("generic.armor", 1)])
normal("c_resist", "Стойкость", "Получаемый урон −2.5%.", effect("minecraft:resistance"), [mul(PA + "resistance", 0.025)])
normal("c_kb", "Непоколебимость", "Сопротивление отбрасыванию +10%.", item("minecraft:anvil"), [attr("generic.knockback_resistance", 0.10)])
normal("c_tough", "Прочные латы", "Прочность брони +1.", item("minecraft:diamond_chestplate"), [attr("generic.armor_toughness", 1)])
normal("c_reflect", "Шипы", "Отражаешь 3% полученного урона.", item("minecraft:cactus"), [attr(PA + "damage_reflection", 0.03)])
notable("c_n_wall", "Щит отряда", "+2 брони, сопротивление отбрасыванию +15%.", item("minecraft:iron_door"),
        [attr("generic.armor", 2), attr("generic.knockback_resistance", 0.15)])
keystone("c_k_bastion", "Бастион", "Урон по тебе −12%, +3 брони, но скорость −5%.", item("minecraft:netherite_chestplate"),
         [mul(PA + "resistance", 0.12), attr("generic.armor", 3), mul("generic.movement_speed", -0.05)])
keystone("c_k_avenger", "Мститель", "Отражаешь 12% урона, ближний урон +6%.", item("minecraft:trident"),
         [attr(PA + "damage_reflection", 0.12), mul(PA + "melee_damage", 0.06)])
# Ranger
normal("c_ranged", "Меткость", "Урон в дальнем бою +4%.", item("minecraft:arrow"), [mul(PA + "ranged_damage", 0.04)])
normal("c_bow", "Тугая тетива", "Скорость стрел из лука +8%.", item("minecraft:string"), [mul(PA + "bow_projectile_speed", 0.08)])
normal("c_xbow", "Тяжёлый арбалет", "Скорость болтов из арбалета +8%.", item("minecraft:crossbow"), [mul(PA + "crossbow_projectile_speed", 0.08)])
normal("c_stealth", "Маскировка", "Мобы замечают тебя позже.", item("minecraft:white_carpet"), [attr(PA + "stealth", 0.06)])
normal("c_rspeed", "Лёгкий шаг", "Скорость передвижения +3%.", effect("minecraft:speed"), [mul("generic.movement_speed", 0.03)])
notable("c_n_aim", "Твёрдая рука", "Дальний урон +6%, скорость стрел и болтов +6%.", item("minecraft:target"),
        [mul(PA + "ranged_damage", 0.06), mul(PA + "bow_projectile_speed", 0.06), mul(PA + "crossbow_projectile_speed", 0.06)])
keystone("c_k_sniper", "Снайпер", "Дальний урон +15%, пробивание брони +10%, но скорость −4%.", item("minecraft:spyglass"),
         [mul(PA + "ranged_damage", 0.15), attr(PA + "armor_shred", 0.10), mul("generic.movement_speed", -0.04)])
keystone("c_k_hunter", "Охотник", "Скорость +8%, мобы замечают тебя гораздо позже, дальний урон +5%.", item("minecraft:leather_helmet"),
         [mul("generic.movement_speed", 0.08), attr(PA + "stealth", 0.20), mul(PA + "ranged_damage", 0.05)])

# --- ⚙ Industry ------------------------------------------------------------------
root("i_root", "Работяга", "Копаешь на 4% быстрее.", item("minecraft:iron_pickaxe"), [attr(PA + "mining_speed", 0.04, "multiply_base")])
normal("i_mine", "Твёрдая рука", "Скорость добычи +4%.", effect("minecraft:haste"), [attr(PA + "mining_speed", 0.04, "multiply_base")])
normal("i_fortune", "Чутьё рудокопа", "Удача добычи +0.08.", item("minecraft:raw_iron"), [attr(PA + "fortune", 0.08)])
normal("i_pick", "Кирочник", "Скорость кирки +6%.", item("minecraft:stone_pickaxe"), [mul(PA + "pickaxe_speed", 0.06)])
normal("i_reach", "Длинные руки", "Дальность взаимодействия с блоками +0.4.", item("minecraft:stick"), [attr("player.block_interaction_range", 0.4)])
normal("i_repair", "Бережливость", "Починка на наковальне −5%.", item("minecraft:anvil"), [mul(PA + "repair_cost", -0.05)])
normal("i_luck", "Везунчик", "Удача +0.2 (лут, рыбалка).", effect("minecraft:luck"), [attr("generic.luck", 0.2)])
normal("i_xp", "Смекалка", "Опыт +4%.", item("minecraft:experience_bottle"), [mul(PA + "experience", 0.04)])
normal("i_shovel", "Снегоуборщик", "Скорость лопаты +8% (снег!).", item("minecraft:iron_shovel"), [mul(PA + "shovel_speed", 0.08)])
normal("i_axe", "Лесоруб", "Скорость топора +8%.", item("minecraft:iron_axe"), [mul(PA + "axe_speed", 0.08)])
notable("i_n_vein", "Чутьё жилы", "Удача добычи +0.15, скорость добычи +4%.", item("minecraft:raw_gold"),
        [attr(PA + "fortune", 0.15), attr(PA + "mining_speed", 0.04, "multiply_base")])
notable("i_n_workshop", "Мастерская", "Дальность +0.8, починка −8%.", item("minecraft:crafting_table"),
        [attr("player.block_interaction_range", 0.8), mul(PA + "repair_cost", -0.08)])
notable("i_n_lucky", "Счастливчик", "Удача +0.4, опыт +5%.", item("minecraft:rabbit_foot"),
        [attr("generic.luck", 0.4), mul(PA + "experience", 0.05)])
notable("i_n_builder", "Строитель", "Скорость лопаты и топора +10%, дальность +0.4.", item("minecraft:scaffolding"),
        [mul(PA + "shovel_speed", 0.10), mul(PA + "axe_speed", 0.10), attr("player.block_interaction_range", 0.4)])
keystone("i_k_deep", "Глубинный", "Удача добычи +0.4, но скорость добычи −5%.", item("minecraft:deepslate_diamond_ore"),
         [attr(PA + "fortune", 0.4), attr(PA + "mining_speed", -0.05, "multiply_base")])
keystone("i_k_drill", "Буровик", "Скорость добычи +20%, скорость кирки +10%.", item("minecraft:diamond_pickaxe"),
         [attr(PA + "mining_speed", 0.20, "multiply_base"), mul(PA + "pickaxe_speed", 0.10)])
keystone("i_k_mechanic", "Механик", "Починка −25%, опыт +10%.", item("minecraft:smithing_table"),
         [mul(PA + "repair_cost", -0.25), mul(PA + "experience", 0.10)])
keystone("i_k_longarm", "Длинная рука", "Дальность до блоков +2, до существ +1.", item("minecraft:piston"),
         [attr("player.block_interaction_range", 2), attr("player.entity_interaction_range", 1)])
keystone("i_k_scavenger", "Мародёр", "Удача +0.5.\n★ Способность: элиты вдвое чаще роняют Ледяные осколки.", item("minecraft:bundle"),
         [attr("generic.luck", 0.5), tag("fb.scavenger")])
keystone("i_k_sage", "Мудрец", "Опыт +25%.", item("minecraft:enchanting_table"), [mul(PA + "experience", 0.25)])
keystone("i_k_snowplow", "Снегоплуг", "Скорость лопаты +40%, скорость бега +5%.", item("minecraft:diamond_shovel"),
         [mul(PA + "shovel_speed", 0.40), mul(PA + "sprinting_speed", 0.05)])
keystone("i_k_carpenter", "Плотник", "Скорость топора +40%, дальность +0.5.", item("minecraft:diamond_axe"),
         [mul(PA + "axe_speed", 0.40), attr("player.block_interaction_range", 0.5)])

# --- ✦ Frost soul ----------------------------------------------------------------
root("f_root", "Ледяное сердце", "Урон от холода −8%.", item("frostescalation:frost_shard"), [attr(CS + "cold_resistance", 0.08)])
normal("f_reflect", "Ледяная корка", "Отражаешь 3% полученного урона.", item("minecraft:packed_ice"), [attr(PA + "damage_reflection", 0.03)])
normal("f_coldres", "Иней в крови", "Урон от холода −6%.", item("minecraft:ice"), [attr(CS + "cold_resistance", 0.06)])
normal("f_stealth", "Метельный призрак", "Мобы замечают тебя позже.", item("minecraft:white_wool"), [attr(PA + "stealth", 0.06)])
normal("f_speed", "Поступь вьюги", "Скорость +3%.", effect("minecraft:speed"), [mul("generic.movement_speed", 0.03)])
normal("f_shred", "Морозный укус", "Пробивание брони +4%.", item("minecraft:prismarine_shard"), [attr(PA + "armor_shred", 0.04)])
normal("f_steal", "Холодная жажда", "Вампиризм +1.5%.", item("minecraft:ghast_tear"), [attr(PA + "life_steal", 0.015)])
notable("f_n_shell", "Ледяной панцирь", "+2 брони, отражение урона +4%.", item("minecraft:blue_ice"),
        [attr("generic.armor", 2), attr(PA + "damage_reflection", 0.04)])
notable("f_n_icewalker", "Ледоход", "★ Способность: вода под ногами замерзает, как с Ледоходом.", item("minecraft:diamond_boots"),
        [tag("fb.ice_walker")])
notable("f_n_froststrike", "Морозный удар", "★ Способность: удары в ближнем бою замораживают и замедляют цель.", item("minecraft:powder_snow_bucket"),
        [tag("fb.frost_strike")])
keystone("f_k_fortress", "Ледяная крепость", "Урон по тебе −10%, отражение урона +10%, урон от холода −20%.", item("minecraft:beacon"),
         [mul(PA + "resistance", 0.10), attr(PA + "damage_reflection", 0.10), attr(CS + "cold_resistance", 0.20)], cost=4)
keystone("f_k_spirit", "Дух метели", "Скорость +8%, мобы почти не замечают тебя.\n★ Способность: иней метели на тебя не действует.",
         item("minecraft:phantom_membrane"), [mul("generic.movement_speed", 0.08), attr(PA + "stealth", 0.25), tag("fb.thick_blood")], cost=4)
keystone("f_k_eternal", "Вечная стужа", "Ближний урон +10%, пробивание брони +10%, вампиризм +3%.", item("frostescalation:frost_core"),
         [mul(PA + "melee_damage", 0.10), attr(PA + "armor_shred", 0.10), attr(PA + "life_steal", 0.03)], cost=4)


# --- tree builder --------------------------------------------------------------
class Tree:
    def __init__(self, name, title, icon, background, description, limit, keystone_req, exclusive_root=False):
        self.name, self.title, self.icon, self.background = name, title, icon, background
        self.description, self.limit, self.keystone_req, self.exclusive_root = description, limit, keystone_req, exclusive_root
        self.skills, self.normal, self.exclusive, self.experience = {}, [], [], None
        self.pos = {}

    def add(self, sid, gx, gy, def_id, is_root=False):
        assert def_id in D, def_id
        assert sid not in self.skills, sid
        for other, (ox, oy) in self.pos.items():
            assert math.hypot(ox - gx, oy - gy) > 0.7, f"{self.name}: {sid} overlaps {other}"
        self.pos[sid] = (gx, gy)
        self.skills[sid] = {"x": round(gx * STEP), "y": round(gy * STEP), "definition": def_id}
        if is_root:
            self.skills[sid]["root"] = True
        return sid

    def link(self, a, b):
        self.normal.append([a, b])

    def excl(self, *ids):
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                self.exclusive.append([ids[i], ids[j]])

    def chain(self, start, direction, defs, prefix):
        """Nodes one cell apart from `start` along `direction`, each linked to the previous one."""
        sx, sy = self.pos[start]
        dx, dy = direction
        prev, ids = start, []
        for k, def_id in enumerate(defs, 1):
            sid = self.add(f"{prefix}{k}", sx + dx * k, sy + dy * k, def_id)
            self.link(prev, sid)
            prev = sid
            ids.append(sid)
        return ids

    def total_cost(self):
        return sum(cost_of(s["definition"]) for s in self.skills.values())

    def write(self):
        used = sorted({s["definition"] for s in self.skills.values()})
        total = self.total_cost()
        category = {
            "title": {"text": self.title},
            "description": {"text": f"{self.description}\nМожно потратить {self.limit} очков из {total} — выбирай путь."},
            "icon": self.icon,
            "background": self.background,
            "unlocked_by_default": True,
            "spent_points_limit": self.limit,
        }
        if self.exclusive_root:
            category["exclusive_root"] = True
        connections = {"normal": {"bidirectional": self.normal}}
        if self.exclusive:
            connections["exclusive"] = {"bidirectional": self.exclusive}
        experience = dict(self.experience)
        experience["level_limit"] = self.limit
        folder = OUT / "categories" / self.name
        folder.mkdir(parents=True, exist_ok=True)
        files = {
            "category.json": category,
            "definitions.json": {d: definition(d, self.keystone_req) for d in used},
            "skills.json": self.skills,
            "connections.json": connections,
            "experience.json": experience,
        }
        for fname, data in files.items():
            # LF on every OS: packwiz hashes the file as it is on disk, GitHub serves it with LF.
            (folder / fname).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"{self.name}: {len(self.skills)} skills, total cost {total}, limit {self.limit}")


def cost_of(def_id):
    d = D[def_id]
    return {"normal": 1, "root": 1, "notable": 2}.get(d["kind"], d.get("cost", 3))


def definition(def_id, keystone_req):
    d = D[def_id]
    frame = {"normal": "task", "root": "goal", "notable": "goal", "keystone": "challenge"}[d["kind"]]
    out = {
        "title": {"text": d["title"]},
        "description": {"text": d["desc"]},
        "icon": d["icon"],
        "frame": {"type": "advancement", "data": {"frame": frame}},
        "rewards": d["rewards"],
        "cost": cost_of(def_id),
    }
    if d["kind"] == "keystone":
        out["required_spent_points"] = keystone_req
    return out


def fork_branch(t, start, d, spine, left, right, prefix):
    """spine along d from start (last = notable), then two diagonal sub-branches whose last nodes (keystones) exclude each other."""
    ids = t.chain(start, d, spine, prefix)
    hub = ids[-1]
    # perpendicular directions for the fork
    px, py = -d[1], d[0]
    a = t.chain(hub, (d[0] + px, d[1] + py), left, prefix + "a")
    b = t.chain(hub, (d[0] - px, d[1] - py), right, prefix + "b")
    t.excl(a[-1], b[-1])


def build_survival():
    t = Tree("survival", "❄ Выживание", item("minecraft:campfire"), "minecraft:textures/block/snow.png",
             "Опыт: еда, полученный урон, пройденный путь.", limit=30, keystone_req=10)
    t.add("root", 0, 0, "s_root", is_root=True)
    fork_branch(t, "root", (0, -1), ["s_damp", "s_res", "s_n_hide"], ["s_damp", "s_damp", "s_k_winterchild"], ["s_res", "s_hp", "s_k_walrus"], "cold")
    fork_branch(t, "root", (1, 0), ["s_hp", "s_regen", "s_n_heart"], ["s_heal", "s_regen", "s_k_secondwind"], ["s_hp", "s_hp", "s_k_bear"], "life")
    fork_branch(t, "root", (0, 1), ["s_speed", "s_fall", "s_n_light"], ["s_speed", "s_sprint", "s_k_tracker"], ["s_jump", "s_fall", "s_k_leopard"], "walk")
    fork_branch(t, "root", (-1, 0), ["s_eat", "s_regen", "s_n_cook"], ["s_regen", "s_damp", "s_k_hearth"], ["s_eat", "s_heal", "s_k_tireless"], "food")
    t.experience = {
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
    }
    return t


def build_combat():
    t = Tree("combat", "⚔ Бой", item("minecraft:iron_sword"), "minecraft:textures/gui/advancements/backgrounds/adventure.png",
             "Опыт: убийства мобов (элиты дают втрое больше). Роль выбирается один раз.", limit=18, keystone_req=10, exclusive_root=True)
    t.add("center", 0, 0, "c_center")
    roles = [
        # angle, root, generic node, spine (r3, r4, notable r5), spurs off r3 and r4 (+side, -side), spec A, spec B
        (-90, "c_root_berserk", "c_g_hp", ["c_melee", "c_aspeed", "c_n_rage"], ["c_g_hp", "c_shred", "c_axe", "c_sword"],
         ["c_shred", "c_melee", "c_sword", "c_k_executioner"], ["c_steal", "c_aspeed", "c_steal", "c_k_bloodsucker"]),
        (30, "c_root_guard", "c_g_armor", ["c_armor", "c_resist", "c_n_wall"], ["c_g_hp", "c_reflect", "c_kb", "c_tough"],
         ["c_resist", "c_armor", "c_tough", "c_k_bastion"], ["c_reflect", "c_melee", "c_reflect", "c_k_avenger"]),
        (150, "c_root_ranger", "c_g_speed", ["c_ranged", "c_bow", "c_n_aim"], ["c_rspeed", "c_bow", "c_xbow", "c_stealth"],
         ["c_ranged", "c_xbow", "c_ranged", "c_k_sniper"], ["c_rspeed", "c_stealth", "c_rspeed", "c_k_hunter"]),
    ]
    role_roots = []
    for i, (angle, root_def, generic, spine, spurs, spec_a, spec_b) in enumerate(roles):
        rad = math.radians(angle)
        d = (math.cos(rad), math.sin(rad))
        p = (-d[1], d[0])
        g = t.add(f"r{i}g", d[0], d[1], generic)
        t.link("center", g)
        r = t.add(f"r{i}root", 2 * d[0], 2 * d[1], root_def, is_root=True)
        t.link(g, r)
        role_roots.append(r)
        prev = r
        spine_ids = []
        for k, def_id in enumerate(spine, 3):
            sid = t.add(f"r{i}s{k}", k * d[0], k * d[1], def_id)
            t.link(prev, sid)
            prev = sid
            spine_ids.append(sid)
        # spurs: one node on each side of r3 and of r4
        for k, base, pair in ((3, spine_ids[0], spurs[:2]), (4, spine_ids[1], spurs[2:])):
            for side, def_id in ((1, pair[0]), (-1, pair[1])):
                sid = t.add(f"r{i}spur{k}{side}", k * d[0] + side * p[0], k * d[1] + side * p[1], def_id)
                t.link(base, sid)
        # specialisations
        notable_id = spine_ids[-1]
        ends = []
        for side, spec, tag_ in ((1, spec_a, "a"), (-1, spec_b, "b")):
            prev = notable_id
            for k, def_id in enumerate(spec, 1):
                sid = t.add(f"r{i}{tag_}{k}", (5 + k) * d[0] + side * 0.9 * k * p[0], (5 + k) * d[1] + side * 0.9 * k * p[1], def_id)
                t.link(prev, sid)
                prev = sid
            ends.append(prev)
        t.excl(*ends)
    t.excl(*role_roots)
    t.experience = {
        "experience_per_level": {"type": "expression", "data": {"expression": "min(20 + level * 9, 220)"}},
        "sources": [
            {"type": "puffish_skills:kill_entity", "data": {
                "variables": {
                    "dropped_xp": {"operations": [{"type": "get_dropped_experience"}]},
                    "max_health": {"operations": [{"type": "get_killed_living_entity"}, {"type": "get_max_health"}]},
                },
                "experience": "dropped_xp + max_health / 20",
                "anti_farming": {"limit_per_chunk": 20, "reset_after_seconds": 300}}},
        ],
    }
    return t


def build_industry():
    t = Tree("industry", "⚙ Промышленник", item("minecraft:iron_pickaxe"), "minecraft:textures/block/stone.png",
             "Опыт: добыча камня и руд.", limit=22, keystone_req=8)
    t.add("root", 0, 0, "i_root", is_root=True)
    fork_branch(t, "root", (0, -1), ["i_mine", "i_fortune", "i_n_vein"], ["i_fortune", "i_k_deep"], ["i_pick", "i_k_drill"], "mine")
    fork_branch(t, "root", (1, 0), ["i_reach", "i_repair", "i_n_workshop"], ["i_repair", "i_k_mechanic"], ["i_reach", "i_k_longarm"], "eng")
    fork_branch(t, "root", (0, 1), ["i_luck", "i_xp", "i_n_lucky"], ["i_luck", "i_k_scavenger"], ["i_xp", "i_k_sage"], "luck")
    fork_branch(t, "root", (-1, 0), ["i_shovel", "i_axe", "i_n_builder"], ["i_shovel", "i_k_snowplow"], ["i_axe", "i_k_carpenter"], "build")
    t.experience = {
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
    }
    return t


def build_frost():
    t = Tree("frost", "✦ Ледяная душа", item("frostescalation:frost_core"), "minecraft:textures/block/blue_ice.png",
             "Опыт только за угрозы зимы: элита 25, Вестник мороза 150, пережитая Ледяная ночь 100. Финал — только один.",
             limit=18, keystone_req=8)
    t.add("root", 0, 0, "f_root", is_root=True)
    schools = [
        ((0, -1), ["f_reflect", "f_coldres", "f_n_shell", "f_reflect", "f_k_fortress"], ["f_coldres"], "ice"),
        ((1, 1), ["f_shred", "f_steal", "f_n_froststrike", "f_shred", "f_k_eternal"], ["f_steal"], "cold"),
        ((-1, 1), ["f_stealth", "f_speed", "f_n_icewalker", "f_stealth", "f_k_spirit"], ["f_speed"], "storm"),
    ]
    ends = []
    for d, spine, side, prefix in schools:
        ids = t.chain("root", d, spine, prefix)
        ends.append(ids[-1])
        # one side node next to the notable
        px, py = -d[1], d[0]
        nx, ny = t.pos[ids[2]]
        sid = t.add(prefix + "side", nx + px, ny + py, side[0])
        t.link(ids[2], sid)
    t.excl(*ends)
    # Experience is granted by the Frost Escalation mod through /puffish_skills experience add.
    t.experience = {
        "experience_per_level": {"type": "expression", "data": {"expression": "min(40 + level * 20, 300)"}},
        "sources": [],
    }
    return t


def main():
    trees = [build_survival(), build_combat(), build_industry(), build_frost()]
    if (OUT / "categories").exists():
        shutil.rmtree(OUT / "categories")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "config.json").write_text(json.dumps(
        {"version": 3, "show_warnings": True, "categories": [t.name for t in trees]}, indent=2) + "\n", encoding="utf-8", newline="\n")
    for t in trees:
        t.write()


if __name__ == "__main__":
    main()
