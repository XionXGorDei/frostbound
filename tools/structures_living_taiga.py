"""Living villages of the taiga: log cabins, timber-framed houses and painted board houses. Every builder takes the palette, so one
plan gives a house for each kind of village."""
from ruins_datagen import AIR, mc
from structures_living import (Home, base, beams, bed, chest, deck, door, fence_line, fireplace, firewood, folk, lamp, lantern_post, leanto, lift,
                               path, pech, porch, roof, rug, seat, small_fir, snowman, stack, steps, stone, table, tent, walls, whole, win)

CABIN = {
    "style": "taiga", "wall": "log", "log": "stripped_spruce_log", "gable": mc("spruce_planks"), "beam": "spruce_log",
    "post": mc("spruce_log", axis="y"),
    "base": ["cobblestone"] * 5 + ["mossy_cobblestone", "andesite", "stone"], "step": "cobblestone", "plinth": "cobblestone", "footing": "cobblestone",
    "floor": "spruce_planks", "wood": "spruce", "fence": "spruce", "roof": "dark_oak", "trim": "spruce", "lining": "spruce", "ridge": True,
    "shutter": "warped", "door": "warped", "flue": "bricks", "lid": "dark_oak", "stove": "calcite", "cloth": ("red", "white"),
    "beds": ("red", "light_blue", "green", "white"),
}
FRAME = {
    "style": "taiga", "wall": "frame", "fill": mc("calcite"), "post": mc("dark_oak_log", axis="y"), "beam": "dark_oak_log",
    "gable": mc("calcite"), "log": "dark_oak_log",
    "base": ["stone_bricks"] * 4 + ["cobblestone", "cracked_stone_bricks", "andesite"], "step": "stone_brick", "plinth": "stone_brick",
    "footing": "stone_brick", "floor": "spruce_planks", "wood": "spruce", "fence": "dark_oak", "roof": "deepslate_tile", "trim": "dark_oak",
    "lining": "spruce", "ridge": True, "shutter": "mangrove", "door": "mangrove", "flue": "bricks", "lid": "dark_oak", "stove": "bricks",
    "cloth": ("green", "white"), "beds": ("red", "yellow", "green", "white"),
}
BOARDS = {
    "style": "taiga", "wall": "boards", "board": mc("mangrove_planks"), "post": mc("stripped_birch_log", axis="y"), "beam": "stripped_birch_log",
    "gable": mc("mangrove_planks"), "log": "stripped_birch_log", "base": ["cobblestone"] * 3 + ["stone", "andesite", "tuff"], "step": "cobblestone",
    "plinth": "cobblestone", "footing": "cobblestone", "floor": "birch_planks", "wood": "birch", "fence": "birch", "roof": "dark_oak", "trim": "birch",
    "lining": "birch", "ridge": True, "shutter": "birch", "door": "birch", "flue": "bricks", "lid": "dark_oak", "stove": "calcite",
    "cloth": ("blue", "white"), "beds": ("blue", "yellow", "white", "red"),
}
OCHRE = {**BOARDS, "board": mc("bamboo_planks"), "gable": mc("bamboo_planks"), "cloth": ("green", "white")}
TEAL = {**BOARDS, "board": mc("warped_planks"), "gable": mc("warped_planks"), "cloth": ("red", "white")}
PALETTES = {"cabin": CABIN, "frame": FRAME, "boards": BOARDS, "ochre": OCHRE, "teal": TEAL}


# ------------------------------------------------------------------ homes
def izba(p, seed=1000):
    """Small cabin, its long side to the street."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 6)
    walls(b, 0, 0, 8, 6, 2, 4)
    door(b, 2, 2, 6, "south")
    win(b, 5, 3, 6, "south", w=2)
    win(b, 8, 3, 3, "east", w=2)
    win(b, 0, 3, 4, "west")
    win(b, 5, 3, 0, "north")
    roof(b, [("x", 0, 8, 0, 6, 5, "<>"), porch(b, 2, 7, 1)])
    beams(b, (3, 6), 1, 5, 5, lamps=(0,))
    pech(b, 1, 1, 2)
    bed(b, 7, 2, 2, "north")
    bed(b, 5, 2, 2, "north")
    chest(b, 6, 2, 1, "south")
    table(b, 6, 2, 4, "cloth")
    seat(b, 5, 2, 4, "west")
    seat(b, 7, 2, 4, "east")
    rug(b, 2, 4, 3, 5, 2)
    firewood(b, 0, 2, -1, 2)
    folk(b, (4, 2, 3))
    return b.done(2)


def gablefront(p, seed=1010):
    """Steep gable to the street, beds under the roof."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 8)
    walls(b, 0, 0, 6, 8, 2, 4)
    door(b, 3, 2, 8, "south")
    win(b, 1, 3, 8, "south", shutters=False)
    win(b, 5, 3, 8, "south", shutters=False)
    win(b, 6, 3, 2, "east")
    win(b, 6, 3, 5, "east", w=2)
    win(b, 0, 3, 5, "west", w=2)
    roof(b, [("z", 0, 8, 0, 6, 5, "<>")], pitch="sf")
    for x in range(1, 6):
        for z in range(1, 8):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    win(b, 3, 6, 8, "south", h=2)
    steps(b, 2, 4, 9)
    pech(b, 1, 1, 2)
    lift(b, 4, 2, 6, "north", 4)
    bed(b, 2, 6, 6, "south")
    bed(b, 3, 6, 6, "south")
    chest(b, 3, 6, 1, "south")
    lamp(b, 3, 7, 4)
    table(b, 1, 2, 5, "cloth")
    seat(b, 1, 2, 4, "north")
    seat(b, 1, 2, 6, "south")
    lamp(b, 3, 4, 4)
    folk(b, (3, 2, 3))
    return b.done(3)


def corner_house(p, seed=1020):
    """L-shaped: a wing with its gable to the street, the entrance in the corner."""
    b = Home(p, seed)
    base(b, 0, 0, 9, 5)
    base(b, 0, 5, 4, 9)
    walls(b, 0, 0, 9, 5, 2, 4)
    walls(b, 0, 5, 4, 9, 2, 4)
    b.air(1, 2, 1, 3, 4, 8)
    win(b, 2, 3, 9, "south")
    win(b, 0, 3, 7, "west")
    win(b, 0, 3, 2, "west")
    win(b, 9, 3, 2, "east", w=2)
    win(b, 4, 3, 0, "north", w=2)
    win(b, 8, 3, 5, "south")
    door(b, 6, 2, 5, "south")
    roof(b, [("x", 0, 9, 0, 5, 5, "<>"), ("z", 2, 9, 0, 4, 5, ">")], pitch="sf")
    pech(b, 6, 1, 2)
    folk(b, (5, 2, 4), child=(2, 2, 6))
    bed(b, 1, 2, 2, "north")
    bed(b, 3, 2, 2, "north")
    bed(b, 3, 2, 7, "south")
    chest(b, 2, 2, 1, "south")
    chest(b, 1, 2, 8, "east")
    b.set(8, 2, 4, mc("smithing_table"))
    table(b, 1, 2, 5, "cloth")
    seat(b, 1, 2, 4, "north")
    seat(b, 1, 2, 6, "south")
    lamp(b, 4, 5, 3)
    steps(b, 5, 7, 6)
    path(b, 5, 7, 7, 9, 0.8)
    lantern_post(b, 8, 8)
    small_fir(b, 9, 8, 3)
    return b.done(6)


def longhouse(p, seed=1030):
    """Two rooms one behind the other, an open shed along the side."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 11)
    walls(b, 0, 0, 6, 11, 2, 4, posts=((), (6,)))
    b.fill(1, 2, 6, 5, 4, 6, p["gable"])
    door(b, 3, 2, 11, "south")
    door(b, 4, 2, 6, "south")
    win(b, 1, 3, 11, "south", shutters=False)
    win(b, 5, 3, 11, "south", shutters=False)
    win(b, 0, 3, 3, "west")
    win(b, 0, 3, 8, "west", w=2)
    win(b, 3, 3, 0, "north")
    roof(b, [("z", 0, 11, 0, 6, 5, "<>")])
    win(b, 3, 6, 11, "south")
    steps(b, 2, 4, 12)
    for z in (1, 5, 9):
        b.fill(9, 1, z, 9, 2, z, mc(p["fence"] + "_fence"))
    leanto(b, 0, 10, 7, 4, "east", 4)
    path(b, 7, 9, 0, 10, 0.75)
    for (z, h) in ((1, 3), (2, 2), (3, 3)):
        firewood(b, 7, 7, z, h, axis="x")
    b.set(7, 1, 5, mc("hay_block", axis="y"))
    b.set(7, 1, 6, mc("hay_block", axis="x"))
    b.set(7, 2, 5, mc("hay_block", axis="z"))
    b.set(7, 1, 8, mc("smithing_table"))
    b.set(8, 3, 8, mc("lantern", hanging="true"))
    pech(b, 1, 1, 2)
    bed(b, 5, 2, 2, "north")
    bed(b, 1, 2, 4, "south")
    bed(b, 1, 2, 8, "north")
    chest(b, 5, 2, 4, "west")
    table(b, 5, 2, 9, "cloth")
    seat(b, 5, 2, 8, "north")
    seat(b, 5, 2, 10, "south")
    rug(b, 2, 8, 3, 10, 2)
    lamp(b, 3, 4, 3)
    lamp(b, 3, 4, 8)
    folk(b, (3, 2, 4), (4, 2, 8))
    return b.done(3)


def high_house(p, seed=1040):
    """On a stone ground floor for the animals; stairs along the front lead to a roofed gallery."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 6, f=4)
    b.air(1, 1, 1, 7, 3, 5)
    walls(b, 0, 0, 8, 6, 5, 7)
    deck(b, 0, 7, 4, 8, 4, rail="sw")
    for x in (0, 4):
        b.fill(x, 1, 8, x, 7, 8, p["post"])
        b.set(x, 7, 7, mc(p["beam"], axis="z"))
    for x in (1, 2, 3):
        b.set(x, 7, 8, mc(p["beam"], axis="x"))
    for i in range(4):
        for z in (7, 8):
            for y in range(4 - i):
                b.set(5 + i, y, z, stone(b))
            b.set(5 + i, 4 - i, z, mc(p["step"] + "_stairs", facing="west"))
    door(b, 3, 5, 6, "south")
    door(b, 2, 1, 6, "south", wood=p["wood"])
    win(b, 1, 6, 6, "south", shutters=False)
    win(b, 6, 6, 6, "south", w=2)
    win(b, 8, 6, 3, "east", w=2)
    win(b, 0, 6, 3, "west", w=2)
    win(b, 5, 6, 0, "north")
    for z in (2, 4):
        b.set(8, 2, z, mc("iron_bars"))
        b.set(0, 2, z, mc("iron_bars"))
    roof(b, [("x", 0, 8, 0, 6, 8, "<>"), ("z", 7, 8, 0, 4, 8, ")")])
    b.set(2, 7, 7, mc("lantern", hanging="true"))
    b.set(2, 8, 7, mc(whole(p["lining"])))
    pech(b, 1, 1, 5)
    bed(b, 7, 5, 2, "north")
    bed(b, 5, 5, 2, "north")
    chest(b, 6, 5, 1, "south")
    table(b, 6, 5, 4, "cloth")
    seat(b, 5, 5, 4, "west")
    seat(b, 7, 5, 4, "east")
    beams(b, (4,), 1, 5, 8, lamps=(0,))
    for (x, z) in ((7, 1), (7, 2), (6, 1)):
        b.set(x, 1, z, mc("hay_block", axis="y"))
    b.set(7, 2, 1, mc("hay_block", axis="x"))
    b.set(4, 3, 3, mc("lantern", hanging="true"))
    b.mob(5, 1, 3, "goat")
    b.mob(6, 1, 4, "goat")
    b.set(1, 5, 4, mc("loom", facing="east"))
    b.set(1, 5, 3, mc("white_wool"))
    folk(b, (4, 5, 4))
    path(b, 0, 8, 9, 9, 0.7)
    return b.done(8, 10)


def terem(p, seed=1050):
    """A low house beside a tower room under a tent roof."""
    b = Home(p, seed)
    base(b, 4, 0, 9, 6)
    base(b, 0, 1, 4, 5)
    walls(b, 4, 0, 9, 6, 2, 4)
    roof(b, [("x", 4, 9, 0, 6, 5, ">"), porch(b, 7, 7, 1)])
    for x in range(0, 5):
        for z in range(1, 6):
            for y in range(2, 13):
                b.set(x, y, z, AIR)
    walls(b, 0, 1, 4, 5, 2, 4)
    b.fill(0, 5, 1, 4, 5, 5, mc(whole(p["wood"])))
    walls(b, 0, 1, 4, 5, 6, 8)
    door(b, 7, 2, 6, "south")
    b.air(4, 2, 3, 4, 3, 3)
    win(b, 2, 3, 5, "south")
    win(b, 0, 3, 3, "west")
    win(b, 9, 3, 3, "east", w=2)
    win(b, 6, 3, 0, "north", w=2)
    for (x, z, side) in ((2, 5, "south"), (0, 3, "west"), (2, 1, "north"), (4, 3, "east")):
        win(b, x, 7, z, side)
    tent(b, 0, 1, 4, 5, 9)
    for y in range(2, 6):
        b.set(1, y, 2, mc("ladder", facing="east"))
    pech(b, 5, 1, 2)
    bed(b, 1, 2, 4, "east")
    bed(b, 8, 2, 4, "north")
    table(b, 5, 2, 5, "cloth")
    chest(b, 3, 6, 2, "west")
    b.set(3, 6, 4, mc("bookshelf"))
    b.set(8, 2, 5, mc("lectern", facing="west"))
    lamp(b, 2, 9, 3)
    lamp(b, 6, 4, 4)
    folk(b, (6, 2, 4))
    return b.done(7)


def twins(p, seed=1060):
    """Two families wall to wall, each under its own steep gable."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 7)
    walls(b, 0, 0, 8, 7, 2, 4, posts=((4,), ()))
    b.fill(4, 2, 1, 4, 4, 6, p["gable"])
    roof(b, [("z", 0, 7, 0, 4, 5, "<>"), ("z", 0, 7, 4, 8, 5, "<>")], pitch="sf")
    for (x, side, out) in ((0, "west", 1), (4, "east", 3)):
        door(b, x + 2, 2, 7, "south", hinge="left" if x else "right")
        win(b, x + out, 3, 7, "south", shutters=False)
        win(b, x + 2, 5, 7, "south", shutters=False)
        win(b, 0 if x == 0 else 8, 3, 4, side, w=2)
        steps(b, x + 2, x + 2, 8)
        pech(b, x + 1, 1, 2)
        bed(b, x + out, 2, 5, "north")
        bed(b, x + 4 - out, 2, 5, "north")
        lamp(b, x + 2, 4, 3)
        chest(b, x + out, 2, 6, "east" if x == 0 else "west")
        b.set(x + 4 - out, 2, 6, mc("fletching_table") if x else mc("loom", facing="west"))
        folk(b, (x + 2, 2, 4))
    b.set(4, 1, 8, mc(p["footing"] + "_wall"))
    b.set(4, 2, 8, mc("lantern", hanging="false"))
    return b.done(4, 9)


def chalet(p, seed=1070):
    """The roof stands on the ground; a balcony over the entrance."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 8)
    roof(b, [("z", 0, 8, 0, 8, 2, "<>")], pitch="f")
    for x in range(2, 7):
        for z in range(1, 8):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    door(b, 4, 2, 8, "south")
    win(b, 2, 3, 8, "south", shutters=False)
    win(b, 6, 3, 8, "south", shutters=False)
    door(b, 4, 6, 8, "south")
    win(b, 4, 3, 0, "north")
    win(b, 4, 7, 0, "north")
    deck(b, 2, 9, 6, 10, 5, rail="sew", under=((2, 10), (6, 10)))
    steps(b, 3, 5, 9)
    b.set(4, 4, 9, mc("lantern", hanging="true"))
    pech(b, 1, 1, 2, above=3)
    lift(b, 5, 2, 7, "north", 4)
    bed(b, 3, 6, 2, "north")
    bed(b, 3, 6, 5, "north")
    chest(b, 5, 6, 1, "south")
    b.set(6, 2, 1, mc("brewing_stand"))
    table(b, 2, 2, 5, "cloth")
    seat(b, 2, 2, 4, "north")
    seat(b, 2, 2, 6, "south")
    lamp(b, 4, 4, 4)
    lamp(b, 4, 8, 4)
    folk(b, (4, 2, 3))
    return b.done(4, 11)


def merchant(p, seed=1080):
    """Stone below, the upper floor juts out over the street."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 7)
    for y in (2, 3, 4):
        for x in range(9):
            for z in range(8):
                b.set(x, y, z, stone(b) if x in (0, 8) or z in (0, 7) else AIR)
    b.fill(0, 5, 0, 8, 5, 8, mc(whole(p["wood"])))
    for x in (0, 2, 4, 6, 8):
        b.set(x, 5, 8, mc(p["beam"], axis="z"))
        b.set(x, 4, 8, mc(p["wood"] + "_stairs", facing="north", half="top"))
    walls(b, 0, 0, 8, 8, 6, 8)
    roof(b, [("x", 0, 8, 0, 8, 9, "<>"), ("z", 4, 8, 2, 6, 9, ">")])
    door(b, 4, 2, 7, "south")
    win(b, 1, 3, 7, "south", w=2, shutters=False, trim=None)
    win(b, 6, 3, 7, "south", w=2, shutters=False, trim=None)
    win(b, 0, 3, 3, "west", trim=None)
    win(b, 8, 3, 3, "east", trim=None)
    for x in (1, 4, 7):
        win(b, x, 7, 8, "south")
    win(b, 0, 7, 4, "west")
    win(b, 8, 7, 4, "east")
    win(b, 4, 7, 0, "north")
    win(b, 4, 10, 8, "south", shutters=False)
    steps(b, 3, 5, 8)
    pech(b, 1, 1, 2, above=2)
    lift(b, 7, 2, 5, "north", 4)
    chest(b, 1, 2, 5, "east")
    b.set(5, 2, 1, mc("cartography_table"))
    table(b, 3, 2, 4, "cloth")
    seat(b, 2, 2, 4, "west")
    seat(b, 4, 2, 4, "east")
    lamp(b, 4, 4, 3)
    bed(b, 3, 6, 2, "north")
    bed(b, 5, 6, 2, "north")
    bed(b, 1, 6, 6, "south")
    chest(b, 4, 6, 1, "south")
    rug(b, 3, 4, 5, 6, 6)
    beams(b, (3, 5), 1, 7, 9, lamps=(0,))
    folk(b, (4, 2, 5), child=(5, 6, 5))
    return b.done(4)


def hunter(p, seed=1090):
    """A single room behind a deep veranda, hides drying beside it."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 5)
    walls(b, 0, 0, 6, 5, 2, 4)
    base(b, 0, 6, 6, 8)
    b.fill(0, 1, 6, 6, 1, 8, mc(p["floor"]))
    for x in (0, 6):
        b.fill(x, 2, 8, x, 4, 8, p["post"])
        for z in (6, 7):
            b.set(x, 4, z, mc(p["beam"], axis="z"))
            b.set(x, 2, z, mc(p["fence"] + "_fence"))
    for x in (1, 2, 3, 4, 5):
        b.set(x, 4, 8, mc(p["beam"], axis="x"))
    roof(b, [("z", 0, 5, 0, 6, 5, "<>"), ("z", 6, 8, 0, 6, 5, ")")])
    door(b, 3, 2, 5, "south")
    win(b, 1, 3, 5, "south", shutters=False, trim=None)
    win(b, 5, 3, 5, "south", shutters=False, trim=None)
    win(b, 6, 3, 2, "east", w=2)
    win(b, 0, 3, 2, "west", w=2)
    steps(b, 2, 4, 9)
    pech(b, 1, 1, 2)
    bed(b, 5, 2, 2, "north")
    chest(b, 4, 2, 1, "south")
    lamp(b, 3, 5, 3)
    lamp(b, 3, 5, 7)
    seat(b, 1, 2, 6, "west")
    b.set(5, 2, 6, mc("fletching_table"))
    for z in (1, 4):
        b.fill(8, 1, z, 8, 3, z, mc(p["fence"] + "_fence"))
    for (z, hide) in ((2, "brown_wool"), (3, "white_wool")):
        b.set(8, 3, z, mc(p["fence"] + "_fence"))
        b.set(8, 2, z, mc(hide))
    for (z, h) in ((1, 2), (2, 3), (3, 2)):
        firewood(b, -1, -1, z, h, axis="x")
    folk(b, (3, 2, 3))
    return b.done(3)


def saltbox(p, seed=1100):
    """The back slope runs down low over a store room."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 9)
    walls(b, 0, 3, 8, 9, 2, 5)
    for z in (0, 1, 2):
        for x in range(9):
            for y in range(2, 3 + z):
                b.set(x, y, z, p["gable"] if x in (0, 8) or z == 0 else AIR)
    roof(b, [("x", 0, 8, 3, 9, 6, "<>")])
    leanto(b, -1, 9, 1, 4, "north", 3, pitch="s")
    door(b, 4, 2, 9, "south")
    door(b, 6, 2, 3, "south")
    win(b, 1, 3, 9, "south", w=2, h=2)
    win(b, 6, 3, 9, "south", w=2, h=2)
    win(b, 0, 3, 5, "west", w=2)
    win(b, 8, 3, 5, "east", w=2)
    win(b, 0, 7, 6, "west", trim=None)
    win(b, 8, 7, 6, "east", trim=None)
    steps(b, 3, 5, 10)
    pech(b, 1, 4, 2)
    bed(b, 7, 2, 5, "north")
    bed(b, 5, 2, 5, "north")
    table(b, 7, 2, 7, "cloth")
    seat(b, 6, 2, 7, "west")
    rug(b, 2, 7, 4, 8, 2)
    beams(b, (3, 5), 4, 8, 6, lamps=(1,))
    chest(b, 1, 2, 2, "east")
    chest(b, 2, 2, 1, "south")
    for x in (4, 5):
        b.set(x, 2, 1, mc("hay_block", axis="y"))
    b.set(7, 2, 1, mc("barrel", facing="up"))
    folk(b, (4, 2, 6), child=(5, 2, 8))
    return b.done(4)


def crossgable(p, seed=1110):
    """The entrance room steps forward under a gable of its own."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 5)
    base(b, 2, 5, 6, 8)
    walls(b, 0, 0, 8, 5, 2, 4)
    walls(b, 2, 5, 6, 8, 2, 4)
    b.air(3, 2, 4, 5, 4, 7)
    roof(b, [("x", 0, 8, 0, 5, 5, "<>"), ("z", 2, 8, 2, 6, 5, ">")], pitch="sf")
    door(b, 4, 2, 8, "south")
    win(b, 1, 3, 5, "south", shutters=False)
    win(b, 7, 3, 5, "south", shutters=False)
    win(b, 4, 5, 8, "south", h=2)
    win(b, 0, 3, 2, "west", w=2)
    win(b, 8, 3, 2, "east", w=2)
    win(b, 4, 3, 0, "north", w=2)
    steps(b, 3, 5, 9)
    pech(b, 1, 1, 2)
    bed(b, 7, 2, 2, "north")
    bed(b, 5, 2, 2, "north")
    chest(b, 6, 2, 1, "south")
    chest(b, 3, 2, 7, "north")
    lamp(b, 4, 4, 3)
    table(b, 7, 2, 4, "cloth")
    seat(b, 6, 2, 4, "west")
    small_fir(b, 8, 8, 4)
    folk(b, (3, 2, 4))
    return b.done(4)


def stack_house(p, seed=1120):
    """A broad stone chimney climbs the gable wall."""
    b = Home(p, seed)
    base(b, 0, 0, 7, 6)
    walls(b, 0, 0, 7, 6, 2, 4)
    roof(b, [("x", 0, 7, 0, 6, 5, "<>")], pitch="sf")
    stack(b, 8, 3, "east", 4)
    fireplace(b, 8, 3, "east", 2)
    door(b, 2, 2, 6, "south")
    win(b, 4, 3, 6, "south", w=2)
    win(b, 0, 3, 3, "west")
    win(b, 0, 6, 3, "west", h=2)
    win(b, 1, 3, 0, "north", w=2)
    steps(b, 1, 3, 7)
    for x in range(1, 4):
        for z in range(1, 6):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    for y in range(2, 6):
        b.set(3, y, 1, mc("ladder", facing="south"))
    bed(b, 1, 2, 2, "north")
    bed(b, 5, 2, 1, "east")
    chest(b, 2, 6, 3, "east")
    chest(b, 1, 2, 4, "east")
    seat(b, 5, 2, 4, "south")
    seat(b, 6, 2, 4, "south")
    b.set(6, 2, 5, mc("cartography_table"))
    rug(b, 4, 2, 6, 3, 2)
    lamp(b, 5, 5, 3)
    firewood(b, 5, 7, 7, 2)
    folk(b, (4, 2, 4))
    return b.done(2)


def homestead(p, seed=1130):
    """A small house behind its fenced yard."""
    b = Home(p, seed)
    base(b, 1, 0, 8, 5)
    walls(b, 1, 0, 8, 5, 2, 4)
    door(b, 4, 2, 5, "south")
    win(b, 6, 3, 5, "south", w=2)
    win(b, 2, 3, 5, "south")
    win(b, 1, 3, 2, "west", w=2)
    win(b, 8, 3, 2, "east", w=2)
    roof(b, [("x", 1, 8, 0, 5, 5, "<>")], pitch="sf")
    steps(b, 3, 5, 6)
    pech(b, 2, 1, 2)
    bed(b, 7, 2, 2, "north")
    bed(b, 5, 2, 2, "north")
    chest(b, 6, 2, 1, "south")
    table(b, 7, 2, 4, "cloth")
    lamp(b, 4, 4, 3)
    path(b, 3, 5, 7, 7, 0.9)
    path(b, 4, 4, 8, 11)
    for (x0, z0, x1, z1) in ((0, 7, 0, 11), (9, 7, 9, 11), (0, 11, 9, 11)):
        fence_line(b, x0, z0, x1, z1)
    b.set(4, 1, 11, mc(p["fence"] + "_fence_gate", facing="south", open="true"))  # villagers cannot open it
    for (x, z) in ((0, 11), (9, 11), (3, 11), (5, 11)):
        b.set(x, 1, z, p["post"])
        b.set(x, 2, z, mc("lantern", hanging="false") if x in (3, 5) else mc(p["fence"] + "_fence"))
    small_fir(b, 7, 9, 4, lights=True)
    snowman(b, 2, 9)
    firewood(b, 1, 1, 7, 2, axis="x")
    b.set(6, 1, 6, mc("composter", level=3))
    b.mob(6, 1, 7, "chicken")
    b.mob(5, 1, 8, "chicken")
    folk(b, (4, 2, 4), child=(3, 1, 9))
    return b.done(4)


HOMES = {f.__name__: f for f in (izba, gablefront, corner_house, longhouse, high_house, terem, twins, chalet, merchant, hunter, saltbox, crossgable,
                                 stack_house, homestead)}
