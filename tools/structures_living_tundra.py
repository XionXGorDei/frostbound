"""Living villages of the treeless north: turf houses with painted fronts and stone cottages under straw. What the plans of the wooden villages
can give comes from there, the rest is built only here."""
import math

from ruins_datagen import AIR, mc
from structures_living import (Home, base, bed, bench, chest, cone, door, dragon, flag, folk, lamp, lantern_post, lift, masonry, path, pech, roof,
                               rug, seat, steps, stone, stove, table, walls, whole, win)

TURF = {
    "style": "tundra", "wall": "turf", "board": mc("dark_oak_planks"), "gable": mc("dark_oak_planks"), "post": mc("stripped_birch_log", axis="y"),
    "beam": "stripped_birch_log", "log": "stripped_birch_log", "shell": mc("mix_turf"),
    "mix": {"sod": ["moss_block"] * 3 + ["mud_bricks", "packed_mud", "packed_mud"], "turf": ["moss_block"]},
    "base": ["cobblestone"] * 3 + ["mossy_cobblestone"] * 2 + ["andesite"], "step": "cobblestone", "plinth": "cobblestone", "footing": "cobblestone",
    "floor": "spruce_planks", "wood": "spruce", "fence": "birch", "roof": "mix_turf", "cap": "spruce", "trim": "birch", "lining": "spruce",
    "shutter": "mangrove", "door": "mangrove", "flue": "cobblestone", "lid": "spruce", "stove": "calcite", "cloth": ("red", "white"),
    "beds": ("red", "brown", "white", "green"),
}
STONE = {
    "style": "tundra", "wall": "boards", "board": mc("mix_rock"), "gable": mc("mix_rock"), "post": mc("stone_bricks"), "beam": "spruce_log",
    "log": "spruce_log", "shell": mc("mix_rock"),
    "mix": {"rock": ["cobblestone"] * 4 + ["stone", "stone", "andesite", "andesite", "tuff", "mossy_cobblestone"], "turf": ["moss_block"]},
    "base": ["cobblestone"] * 3 + ["stone", "andesite", "tuff"], "step": "cobblestone", "plinth": "cobblestone", "footing": "cobblestone",
    "floor": "spruce_planks", "wood": "spruce", "fence": "spruce", "roof": "bamboo_mosaic", "trim": "spruce", "lining": "spruce", "ridge": True,
    "shutter": "warped", "door": "warped", "flue": "stone_bricks", "lid": "spruce", "stove": "stone_bricks", "cloth": ("blue", "white"),
    "beds": ("blue", "light_blue", "white", "gray"),
}
PALETTES = {"turf": TURF, "stone": STONE}


def side(p):
    """What the side walls of a house are made of."""
    return mc("mix_sod") if p["wall"] == "turf" else p["board"]


def bank(b, x0, z0, x1, z1, sides="we"):
    """Turf heaped against the back and the sides of a sod house."""
    if b.p["wall"] == "turf":
        for x in range(x0 - ("w" in sides), x1 + 1 + ("e" in sides)):
            for z in range(z0 - 1, z1 + 1):
                if x in (x0 - 1, x1 + 1) or z == z0 - 1:
                    if b.chance(0.85):
                        b.free(x, 1, z, mc("mix_turf"))


def peat(b, x0, z0, x1, z1, height=2):
    """Cut peat, stacked to dry: the only fuel where no tree grows."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            end = (x, z) in ((x0, z0), (x1, z1))
            for y in range(1, height + 1 - (end and height > 1)):
                b.set(x, y, z, mc(b.pick("packed_mud", "mud_bricks", "packed_mud")))


# ------------------------------------------------------------------ homes
def cottage(p, seed=4000):
    """One room for one, the door in the gable, the fuel along the wall."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 6)
    walls(b, 0, 0, 4, 6, 2, 3)
    roof(b, [("z", 0, 6, 0, 4, 4, "<>")])
    door(b, 2, 2, 6, "south")
    win(b, 1, 3, 6, "south", shutters=False)
    win(b, 3, 3, 6, "south", shutters=False)
    win(b, 2, 4, 6, "south", shutters=False, trim=None)
    win(b, 2, 3, 0, "north")
    steps(b, 1, 3, 7)
    stove(b, 1, 1)
    bed(b, 3, 2, 2, "north")
    chest(b, 2, 2, 1, "south")
    table(b, 1, 2, 4, "cloth")
    seat(b, 1, 2, 5, "south")
    b.set(3, 2, 5, mc("loom", facing="west"))
    rug(b, 2, 3, 3, 4, 2)
    lamp(b, 2, 4, 3)
    peat(b, -1, 1, -1, 5)
    bank(b, 0, 0, 4, 6)
    folk(b, (2, 2, 4))
    return b.done(2)


def turf_row(p, seed=4010):
    """Three gables in a row under one skin, the rooms behind them joined."""
    b = Home(p, seed)
    for x0, z1, y1 in ((0, 7, 4), (8, 7, 4), (4, 8, 5)):
        base(b, x0, 0, x0 + 4, z1)
        walls(b, x0, 0, x0 + 4, z1, 2, y1)
    roof(b, [("z", 0, 7, 0, 4, 5, "<>"), ("z", 0, 7, 8, 12, 5, "<>"), ("z", 0, 8, 4, 8, 6, "<>")], eave="")
    door(b, 6, 2, 8, "south")
    win(b, 5, 3, 8, "south", shutters=False)
    win(b, 7, 3, 8, "south", shutters=False)
    win(b, 6, 6, 8, "south", shutters=False)
    for x in (2, 10):
        win(b, x, 3, 7, "south")
        win(b, x, 5, 7, "south", shutters=False, trim=None)
    door(b, 4, 2, 4, "west", wood=p["wood"])
    door(b, 8, 2, 4, "east", wood=p["wood"], hinge="right")
    steps(b, 5, 7, 9)
    pech(b, 5, 1, 2)
    table(b, 5, 2, 6, "cloth")
    seat(b, 5, 2, 5, "north")
    seat(b, 5, 2, 7, "south")
    lamp(b, 6, 5, 5)
    bed(b, 1, 2, 2, "north")
    bed(b, 3, 2, 2, "north")
    chest(b, 2, 2, 1, "south")
    rug(b, 1, 5, 2, 6, 2)
    lamp(b, 2, 4, 4)
    chest(b, 9, 2, 1, "south")
    b.set(10, 2, 1, mc("hay_block", axis="y"))
    b.set(11, 2, 1, mc("hay_block", axis="x"))
    b.set(11, 3, 1, mc("hay_block", axis="z"))
    b.set(11, 2, 2, mc("pumpkin"))
    b.set(11, 2, 6, mc("loom", facing="west"))
    seat(b, 10, 2, 6, "west")
    lamp(b, 10, 4, 4)
    bank(b, 0, 0, 12, 7)
    folk(b, (6, 2, 4), (10, 2, 4))
    return b.done(6)


def skali(p, seed=4020):
    """A longhouse like an upturned ship: wider and higher in the middle, the fire on the floor under a hole in the ridge."""
    b = Home(p, seed)
    base(b, 1, 0, 5, 10)
    base(b, 0, 2, 6, 8)
    walls(b, 1, 0, 5, 10, 2, 4)
    walls(b, 0, 2, 6, 8, 2, 4)
    for x in (0, 1, 5, 6):
        b.fill(x, 2, 8, x, 4, 8, side(p))
        b.fill(x, 2, 2, x, 4, 2, side(p))
    b.air(2, 2, 1, 4, 4, 9)
    roof(b, [("z", 0, 10, 1, 5, 5, "<>"), ("z", 2, 8, 0, 6, 5, "")])
    b.air(3, 5, 5, 3, 9, 5)
    for z in (4, 6):
        b.set(3, 9, z, mc(p["trim"] + "_trapdoor", facing="north" if z == 4 else "south", half="bottom", open="true"))
    for z in range(4, 7):
        b.set(3, 1, z, stone(b))
    b.set(3, 2, 5, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    door(b, 3, 2, 10, "south")
    win(b, 3, 5, 10, "south", shutters=False)
    steps(b, 2, 4, 11)
    win(b, 0, 3, 4, "west", shutters=False)
    win(b, 6, 3, 6, "east", shutters=False)
    for z in range(3, 8):
        seat(b, 1, 2, z, "west")
        if z != 5:
            seat(b, 5, 2, z, "east")
    table(b, 5, 2, 5, "cloth")
    bed(b, 2, 2, 2, "north")
    bed(b, 4, 2, 2, "north")
    chest(b, 3, 2, 1, "south")
    flag(b, 2, 3, 9, "north", p["cloth"][0])
    b.set(2, 2, 9, mc("fletching_table"))
    lamp(b, 3, 4, 8)
    lamp(b, 3, 4, 2)
    dragon(b, 3, 8, 11)
    dragon(b, 3, 8, -1, "north")
    bank(b, 1, 0, 5, 1)
    folk(b, (3, 2, 7), (4, 2, 4))
    return b.done(3)


def goahti(p, seed=4030):
    """A round hut around its fire, the poles cross above the smoke hole."""
    b = Home(p, seed)
    c = 4
    b.vcyl(c, c, 0, 0, 4, lambda y: stone(b), mc("coarse_dirt"))
    for y, r in ((1, 4), (2, 4), (3, 3.5), (4, 2.9), (5, 2.1), (6, 1.3)):
        b.vcyl(c, c, y, y, r, p["shell"] if y > 2 else side(p))
    for x, z in ((3, 4), (5, 4), (4, 3), (4, 5)):
        b.set(x, 7, z, mc(p["fence"] + "_fence"))
        if x != 4:
            b.set(x, 8, z, mc(p["fence"] + "_fence"))
    b.fill(3, 1, 8, 5, 3, 9, p["board"])
    for x in (3, 5):
        b.fill(x, 1, 9, x, 2, 9, p["post"])
    b.air(4, 1, 7, 4, 2, 9)
    door(b, 4, 1, 9, "south")
    for x in (2, 6):
        b.set(x, 3, 9, mc(p["trim"] + "_slab", type="top"))
    for x in (3, 4, 5):
        b.set(x, 4, 9, mc(p["trim"] + "_slab", type="bottom"))
        b.set(x, 4, 8, p["shell"])
    b.set(c, 0, c, stone(b))
    b.set(c, 1, c, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    bed(b, 2, 1, 4, "north")
    bed(b, 6, 1, 4, "north")
    chest(b, 4, 1, 1, "south")
    rug(b, 3, 2, 5, 2, 1)
    for x, z in ((2, 6), (6, 6)):
        b.put(x, 1, z, mc("brown_carpet"))
    b.put(3, 1, 6, mc("white_carpet"))
    b.put(5, 1, 6, mc("white_carpet"))
    b.set(3, 2, 2, mc("lantern", hanging="false"))
    b.set(3, 1, 2, mc("spruce_log", axis="y"))
    folk(b, (5, 1, 5))
    return b.done(4)


def croft(p, seed=4040):
    """Long and low, the cow under the same roof, sheep in the walled yard."""
    b = Home(p, seed)
    base(b, 0, 0, 11, 5)
    walls(b, 0, 0, 11, 5, 2, 4)
    b.fill(7, 2, 0, 7, 4, 5, side(p))
    roof(b, [("x", 0, 11, 0, 5, 5, "<>")])
    b.fill(7, 5, 2, 7, 6, 3, p["gable"])
    door(b, 2, 2, 5, "south")
    win(b, 5, 3, 5, "south")
    win(b, 0, 3, 2, "west", w=2)
    win(b, 4, 3, 0, "north")
    pech(b, 4, 1, 2)
    bed(b, 1, 2, 2, "north")
    chest(b, 2, 2, 1, "south")
    table(b, 5, 2, 4, "cloth")
    seat(b, 4, 2, 4, "west")
    seat(b, 6, 2, 4, "east")
    lamp(b, 3, 4, 3)
    # the byre
    for x in range(8, 11):
        for z in range(1, 5):
            b.set(x, 1, z, mc(b.pick("coarse_dirt", "podzol", "rooted_dirt")))
    b.air(9, 2, 5, 9, 3, 5)
    b.set(9, 1, 5, mc("coarse_dirt"))
    b.set(9, 2, 5, mc(p["fence"] + "_fence_gate", facing="south", open="false"))
    b.set(9, 1, 6, mc(p["step"] + "_stairs", facing="north"))
    b.set(8, 2, 1, mc("hay_block", axis="x"))
    b.set(8, 3, 1, mc("hay_block", axis="y"))
    b.set(8, 2, 2, mc("hay_block", axis="z"))
    lamp(b, 9, 4, 3)
    b.mob(10, 2, 3, "cow")
    # the yard
    for x in range(0, 12):
        for z in range(6, 11):
            if x in (0, 11) or z == 10:
                if x not in (2, 9) or z != 10:
                    b.free(x, 1, z, mc(p["footing"] + "_wall"))
    b.set(9, 1, 10, mc(p["fence"] + "_fence_gate", facing="south", open="false"))
    steps(b, 1, 3, 6)
    path(b, 1, 3, 7, 10, 0.8)
    path(b, 8, 10, 7, 9, 0.6)
    b.set(1, 1, 8, mc("composter", level=4))
    for z in range(6, 10):
        b.free(4, 1, z, mc(p["footing"] + "_wall"))
    for x in (0, 11):
        b.set(x, 2, 10, mc("lantern", hanging="false"))
    b.mob(6, 1, 8, "sheep")
    b.mob(8, 1, 8, "sheep")
    bank(b, 0, 0, 11, 4)
    folk(b, (3, 2, 4))
    return b.done(2, 11)


def broch(p, seed=4050):
    """A round tower: the hearth below, the beds under the cone of the roof."""
    b = Home(p, seed)
    c = 4
    b.vcyl(c, c, 0, 0, 4, lambda y: stone(b), mc("cobblestone"))
    b.vcyl(c, c, 1, 1, 4, lambda y: stone(b), mc(p["floor"]))
    b.vcyl(c, c, 2, 8, 4, lambda y: stone(b))
    for x in range(1, 8):
        for z in range(1, 8):
            if b.get(x, 5, z) == AIR:
                b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    cone(b, c, c, 5.4, 9, "sf")
    door(b, 4, 2, 8, "south")
    for (x, z) in ((3, 8), (5, 8)):
        b.fill(x, 2, z, x, 3, z, mc("stone_bricks"))
    b.set(4, 4, 8, mc("chiseled_stone_bricks"))
    steps(b, 3, 5, 9)
    for y in (3, 7):
        win(b, 0, y, 4, "west", shutters=False)
        win(b, 8, y, 4, "east", shutters=False)
    win(b, 4, 7, 8, "south", shutters=False)
    win(b, 4, 7, 0, "north", shutters=False)
    lift(b, 2, 2, 6, "north", 4)
    stove(b, 4, 1, above=2)
    chest(b, 6, 2, 2, "west")
    table(b, 6, 2, 4, "cloth")
    seat(b, 6, 2, 3, "north")
    seat(b, 6, 2, 5, "south")
    b.set(6, 2, 6, mc("stonecutter", facing="west"))
    lamp(b, 4, 4, 4)
    bed(b, 6, 6, 3, "north")
    bed(b, 6, 6, 5, "south")
    chest(b, 3, 6, 6, "north")
    rug(b, 3, 3, 5, 5, 6)
    lamp(b, 4, 9, 4)
    lantern_post(b, 6, 10)
    folk(b, (4, 2, 5), (4, 2, 3))
    return b.done(4)


def mound(p, seed=4060):
    """A house inside a green hill: only its front and its chimney show."""
    b = Home(p, seed)
    c = 5
    high = {}
    for x in range(-3, 14):
        for z in range(-3, 8):
            t = 1 - ((x - c) / 7.4) ** 2 - ((z - 5) / 7.6) ** 2
            high[(x, z)] = round(7.2 * math.sqrt(t)) if t > 0 else 0
    for (x, z), h in high.items():
        low = min(high.get((x + dx, z + dz), 0) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for y in range(1, h + 1):
            b.set(x, y, z, mc("mix_turf") if y == h or y > low or z == 7 else mc("dirt"))
    b.fill(1, 0, 1, 9, 0, 7, mc(p["floor"]))
    b.walls(1, 1, 9, 7, 1, 3, mc(whole(p["wood"])))
    b.air(2, 1, 2, 8, 3, 6)
    for z in range(1, 8):
        b.fill(1, 4, z, 9, 4, z, mc(p["beam"], axis="x") if z % 2 else mc(whole(p["wood"])))
    b.fill(2, 1, 7, 8, 4, 7, p["board"])
    b.fill(4, 5, 7, 6, 5, 7, p["board"])
    for x in (1, 9):
        b.fill(x, 1, 7, x, 3, 7, p["post"])
    for x in (4, 6):
        b.fill(x, 1, 7, x, 4, 7, p["post"])
    door(b, 5, 1, 7, "south")
    b.set(5, 3, 7, mc("glass_pane"))
    win(b, 2, 2, 7, "south", w=2, trim="both", pot=True, shutters=False)
    win(b, 7, 2, 7, "south", w=2, trim="both", pot=True, shutters=False)
    for x, y in ((0, 3), (1, 4), (2, 5), (3, 5), (4, 6), (5, 6), (6, 6), (7, 5), (8, 5), (9, 4), (10, 3)):
        b.set(x, y, 8, mc(p["trim"] + "_slab", type="top"))
        b.set(x, y, 7, mc("mix_turf"))
    b.set(5, 5, 8, mc("lantern", hanging="true"))
    pech(b, 2, 2, 1)
    bed(b, 8, 1, 3, "north")
    bed(b, 6, 1, 3, "north")
    chest(b, 7, 1, 2, "south")
    table(b, 7, 1, 5, "cloth")
    seat(b, 6, 1, 5, "west")
    seat(b, 8, 1, 5, "east")
    rug(b, 3, 4, 4, 5, 1)
    b.set(2, 1, 6, mc("brewing_stand"))
    lamp(b, 5, 3, 4)
    path(b, 4, 6, 8, 9)
    bench(b, 7, 8, "north", 2)
    b.set(2, 1, 8, mc("pumpkin"))
    folk(b, (5, 1, 4))
    return b.done(5, 9)


def hull(p, seed=4070):
    """An old ship turned over on stone walls: its stern makes the front, the bow points into the wind behind."""
    b = Home(p, seed)
    base(b, 0, 2, 6, 10)
    masonry(b, 0, 2, 6, 10, 2, 3)
    dark, light = "dark_oak", "spruce"
    for z in range(-1, 11):
        w = {-1: 0, 0: 1, 1: 2}.get(z, 3)
        for dx in range(-w, w + 1):
            x, a = 3 + dx, abs(dx)
            up = "east" if dx < 0 else "west"
            if w and a == w:
                b.set(x, 4, z, mc("mangrove_planks"))
                b.set(x, 5, z, mc(light + "_stairs", facing=up))
                if w == 3 and z >= 2:
                    b.free(x + (1 if dx > 0 else -1), 4, z, mc("mangrove_trapdoor", facing="east" if dx > 0 else "west", half="bottom", open="true"), soft=True)
            elif a:
                b.set(x, 4 + w - a + 1, z, mc((dark if a == 2 else light) + "_stairs", facing=up))
                b.air(x, 4, z, x, 4 + w - a, z)
                b.set(x, 4 + w - a, z, mc(dark + "_stairs", facing="west" if dx < 0 else "east", half="top"))
            else:
                b.air(x, 4, z, x, 3 + max(w, 1), z)
                b.set(x, 4 + max(w, 1), z, mc("dark_oak_log", axis="z"))
    for dx in range(-3, 4):
        top = {3: 4, 2: 5, 1: 6, 0: 6}[abs(dx)]
        b.fill(3 + dx, 4, 10, 3 + dx, top, 10, mc(dark + "_planks"))
        b.fill(3 + dx, 4, 2, 3 + dx, top, 2, mc(light + "_planks"))
    for y, z, axis in ((5, -1, "z"), (4, -2, "y")):
        b.set(3, y, z, mc("dark_oak_log", axis=axis))
    for z in range(1, 11):
        b.set(3, 8, z, mc("dark_oak_slab", type="bottom"))
    b.fill(3, 6, 11, 3, 8, 11, mc("spruce_planks"))  # the rudder
    door(b, 3, 2, 10, "south")
    win(b, 1, 3, 10, "south", shutters=False)
    win(b, 5, 3, 10, "south", shutters=False)
    win(b, 2, 5, 10, "south", shutters=False, trim=None)
    win(b, 4, 5, 10, "south", shutters=False, trim=None)
    win(b, 3, 5, 10, "south", shutters=False, trim=None)
    for z in (5, 8):
        for x, s in ((0, "west"), (6, "east")):
            win(b, x, 3, z, s, shutters=False)
    steps(b, 2, 4, 11)
    pech(b, 1, 3, 2)
    bed(b, 5, 2, 4, "north")
    bed(b, 5, 2, 6, "south")
    chest(b, 4, 2, 3, "south")
    table(b, 1, 2, 7, "cloth")
    seat(b, 1, 2, 6, "north")
    seat(b, 1, 2, 8, "south")
    lamp(b, 3, 5, 6)
    rug(b, 2, 7, 3, 9, 2)
    b.set(5, 2, 9, mc("cartography_table"))
    lantern_post(b, 5, 11)
    folk(b, (3, 2, 6), (3, 2, 8))
    return b.done(3)


def crowstep(p, seed=4080):
    """Two storeys of stone, the roof caught between stepped gables."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 8)
    masonry(b, 0, 0, 6, 8, 2, 8)
    for x in range(1, 6):
        for z in range(1, 8):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    roof(b, [("z", 1, 7, 0, 6, 9, "")])
    for z in (0, 8):
        for x in range(7):
            k = min(x, 6 - x)
            b.fill(x, 9, z, x, 10 + k, z, stone(b))
            b.set(x, 11 + k, z, mc(p["step"] + "_slab", type="bottom"))
        for x, f in ((-1, "east"), (7, "west")):
            b.set(x, 8, z, mc(p["step"] + "_stairs", facing=f, half="top"))
            b.set(x, 9, z, stone(b))
    door(b, 3, 2, 8, "south")
    for x in (2, 4):
        b.fill(x, 2, 8, x, 3, 8, mc("stone_bricks"))
    b.set(3, 4, 8, mc("chiseled_stone_bricks"))
    win(b, 1, 3, 8, "south", shutters=False)
    win(b, 5, 3, 8, "south", shutters=False)
    win(b, 1, 7, 8, "south", pot=True, shutters=False)
    win(b, 3, 7, 8, "south", pot=True, shutters=False)
    win(b, 5, 7, 8, "south", pot=True, shutters=False)
    win(b, 3, 10, 8, "south", shutters=False)
    for y in (3, 7):
        win(b, 0, y, 4, "west", w=2)
        win(b, 6, y, 4, "east", w=2)
    steps(b, 2, 4, 9)
    lift(b, 5, 2, 6, "north", 4)
    stove(b, 3, 1, above=1)
    chest(b, 1, 2, 1, "south")
    b.set(2, 2, 1, mc("spruce_log", axis="x"))
    b.set(5, 2, 1, mc("lectern", facing="west"))
    table(b, 1, 2, 5, "cloth")
    seat(b, 1, 2, 4, "north")
    seat(b, 1, 2, 6, "south")
    lamp(b, 3, 4, 4)
    bed(b, 1, 6, 2, "north")
    bed(b, 1, 6, 6, "south")
    chest(b, 5, 6, 1, "south")
    rug(b, 2, 4, 3, 6, 6)
    lamp(b, 3, 9, 5)
    folk(b, (3, 2, 3), (3, 2, 6))
    return b.done(3)


def stilts(p, seed=4090):
    """A painted cabin on posts above the drifts, the boat sleeps under the floor."""
    paint = mc(whole(p["shutter"]))
    q = {**p, "wall": "boards", "board": paint, "gable": paint, "post": mc("stripped_birch_log", axis="y"), "shutter": "birch", "trim": "birch"}
    b = Home(q, seed)
    for x in range(0, 9):
        for z in range(0, 9):
            b.set(x, 3, z, mc(whole(p["wood"])))
    for x in (0, 4, 8):
        for z in (0, 6, 8):
            b.fill(x, 0, z, x, 2, z, mc("spruce_log", axis="y"))
        for z in range(0, 9):
            b.set(x, 3, z, mc("spruce_log", axis="z"))
    walls(b, 0, 0, 8, 6, 4, 6, posts=((4,), ()))
    door(b, 2, 4, 6, "south")
    win(b, 5, 5, 6, "south", w=2)
    win(b, 8, 5, 3, "east", w=2)
    win(b, 0, 5, 3, "west")
    win(b, 6, 5, 0, "north")
    roof(b, [("x", 0, 8, 0, 6, 7, "<>")])
    for x in range(0, 9):
        if x != 2:
            b.set(x, 4, 8, mc("birch_fence"))
    for x in (0, 8):
        b.set(x, 4, 7, mc("birch_fence"))
    b.set(0, 5, 8, mc("lantern", hanging="false"))
    b.set(8, 5, 8, mc("lantern", hanging="false"))
    b.set(6, 4, 7, mc("spruce_stairs", facing="north"))
    b.set(7, 4, 7, mc("spruce_stairs", facing="north"))
    for i in range(3):
        b.set(2, 3 - i, 9 + i, mc("spruce_stairs", facing="north"))
        if i < 2:
            b.set(2, 2 - i, 9 + i, mc("spruce_stairs", facing="south", half="top"))
    b.mob(5, 1, 3, "boat", Type="spruce")
    peat(b, 1, 1, 3, 1)
    b.set(7, 1, 1, mc("hay_block", axis="x"))
    b.set(6, 1, 1, mc("hay_block", axis="z"))
    b.set(6, 2, 7, mc("lantern", hanging="true"))
    pech(b, 4, 1, 4)
    bed(b, 7, 4, 2, "north")
    bed(b, 1, 4, 2, "north")
    chest(b, 2, 4, 1, "south")
    table(b, 6, 4, 4, "cloth")
    seat(b, 5, 4, 4, "west")
    seat(b, 7, 4, 4, "east")
    rug(b, 2, 4, 3, 5, 4)
    b.set(7, 4, 5, mc("barrel", facing="up"))
    lamp(b, 3, 7, 3)
    folk(b, (4, 4, 4))
    return b.done(2, 12)


def ribhouse(p, seed=4100):
    """The ribs of a whale carry the roof, what lies between them keeps out the wind."""
    b = Home(p, seed)
    c = 5
    skin = [(4, 1), (4, 2), (4, 3), (3, 4), (3, 5), (2, 6), (1, 7), (0, 7)]
    bone = [(5, 1), (5, 2), (5, 3), (4, 4), (4, 5), (3, 6), (2, 7), (1, 8)]
    b.fill(1, 0, 0, 9, 0, 8, mc("coarse_dirt"))
    b.fill(2, 0, 1, 8, 0, 7, mc(p["floor"]))
    for z in range(0, 9):
        for s in (-1, 1):
            for dx, y in skin:
                b.set(c + s * dx, y, z, p["shell"])
            if z % 3 == 1:
                for i, (dx, y) in enumerate(bone):
                    flat = i > 4
                    b.set(c + s * dx, y, z, mc("bone_block", axis="x" if flat else "y"))
    for y in range(1, 7):
        w = {1: 3, 2: 3, 3: 3, 4: 2, 5: 2, 6: 1}[y]
        for dx in range(-w, w + 1):
            for z in range(0, 9):
                b.set(c + dx, y, z, p["board"] if z == 8 else side(p) if z == 0 else AIR)
    for x in (c - 1, c + 1):
        b.fill(x, 1, 8, x, 3, 8, p["post"])
    b.fill(c - 1, 3, 8, c + 1, 3, 8, mc(p["beam"], axis="x"))
    door(b, c, 1, 8, "south")
    win(b, c - 3, 2, 8, "south", shutters=False)
    win(b, c + 3, 2, 8, "south", shutters=False)
    win(b, c, 5, 8, "south", shutters=False)
    for s in (-1, 1):  # the jaws frame the door
        for dx, y, axis in ((2, 1, "y"), (2, 2, "y"), (2, 3, "y"), (1, 4, "x")):
            b.set(c + s * dx, y, 9, mc("bone_block", axis=axis))
    b.set(c, 0, 4, stone(b))
    b.set(c, 1, 4, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    b.set(c, 7, 4, AIR)
    bed(b, c - 3, 1, 2, "north")
    bed(b, c + 3, 1, 2, "north")
    chest(b, c, 1, 1, "south")
    b.set(c - 1, 1, 1, mc("hay_block", axis="x"))
    table(b, c + 3, 1, 5, "cloth")
    seat(b, c + 3, 1, 4, "north")
    seat(b, c + 3, 1, 6, "south")
    for z in (4, 5, 6):
        b.put(c - 3, 1, z, mc(("brown" if z % 2 else "white") + "_carpet"))
    b.set(c + 3, 1, 7, mc("fletching_table"))
    lamp(b, c, 6, 6)
    lamp(b, c, 6, 2)
    path(b, c - 1, c + 1, 9, 10)
    folk(b, (c, 1, 6), (c - 1, 1, 5))
    return b.done(c, 10)


HOMES = {f.__name__: f for f in (cottage, turf_row, skali, goahti, croft, broch, mound, hull, crowstep, stilts, ribhouse)}
