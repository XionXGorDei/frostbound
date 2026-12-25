"""Templates of the dead villages: clean houses, yard pieces, squares and streets. What happened to the village (frozen,
burnt, plague, abandoned) is applied in game by the `derelict` processor. Houses face south, the street."""
from ruins_datagen import AIR, mc
from structures_kit import (F, House, banner, barrel, bed, cabin, chest, chimney, dead_tree, door, entrance, fir, gable,
                            ground, jigsaw, log_walls, middle, seat, shelf, sign, sled, spire, spike, stove, table, window, woodpile)

# walls, floor, roof, gable, shutters, bed colours
WOODS = [
    dict(log="spruce_log", floor="spruce_planks", roof="dark_oak", gable="spruce_planks", trim="spruce", beds=("red", "light_blue")),
    dict(log="stripped_spruce_log", floor="oak_planks", roof="spruce", gable="stripped_oak_wood", trim="dark_oak", beds=("green", "white")),
    dict(log="oak_log", floor="spruce_planks", roof="dark_oak", gable="oak_planks", trim="oak", beds=("blue", "brown")),
]
ROAD = ["dirt_path"] * 5 + ["gravel"] * 3 + ["coarse_dirt"] * 3 + ["packed_ice"]


def porch(b, x0, x1, z0, z1, y, w):
    """A roofed porch on posts in front of the door."""
    b.fill(x0, 0, z0, x1, 0, z1, mc(w["floor"]))
    b.air(x0, 1, z0, x1, y - 1, z1)
    for x in (x0, x1):
        for yy in range(1, y):
            b.set(x, yy, z1, mc(w["trim"] + "_fence"))
    b.fill(x0, y, z0, x1, y, z1, mc(w["roof"] + "_slab", type="bottom"))


def izba(v):
    """One-room log house with a stove and a porch."""
    w = WOODS[v]
    b = House(11, 13, 11, 300 + v)
    cabin(b, 1, 1, 9, 7, 3, w["log"], w["floor"])
    gable(b, 1, 9, 1, 7, 4, w["roof"], w["gable"])
    porch(b, 3, 7, 8, 9, 3, w)
    door(b, 5, 1, 7, "south", w["trim"], b.chance(0.5))
    for x in (3, 7):
        window(b, x, 2, 7, "south")
    window(b, 9, 2, 4, "east", w["trim"])
    window(b, 1, 2, 5, "west", w["trim"])
    window(b, 6, 2, 1, "north", w["trim"])
    for x in (1, 9):
        b.set(x, 6, 4, mc("glass_pane"))
    stove(b, 2, 2)
    bed(b, 8, 1, 3, "north", w["beds"][0])
    chest(b, 7, 1, 2, "south", "villages/home_{fate}")
    table(b, 7, 1, 5, w["trim"])
    seat(b, 8, 1, 5, "east", w["trim"])
    seat(b, 6, 1, 5, "west", w["trim"])
    shelf(b, 5, 6, 2, 2, "south", w["trim"])
    b.put(2, 1, 6, mc("cauldron") if v else mc("water_cauldron", level=2))
    b.put(8, 1, 6, mc("loom", facing="north") if v == 1 else mc("crafting_table"))
    b.put(4, 1, 5, mc("red_carpet" if v == 0 else "white_carpet"))
    b.put(5, 1, 5, mc("red_carpet" if v == 0 else "white_carpet"))
    woodpile(b, 0, 0, 1, 3, 2)
    woodpile(b, 0, 0, 1, 2, 2)
    entrance(b)
    return b.done()


def longhouse(v):
    """Five-walled house: a warm half with a stove and a cold half for stores."""
    w = WOODS[v]
    b = House(17, 13, 11, 320 + v)
    cabin(b, 1, 1, 15, 7, 3, w["log"], w["floor"])
    for y in (1, 2, 3):
        for z in range(2, 7):
            b.set(6, y, z, mc(w["log"], axis="z"))
    gable(b, 1, 15, 1, 7, 4, w["roof"], w["gable"])
    door(b, 6, 1, 5, "east", w["trim"], True)
    porch(b, 6, 10, 8, 9, 3, w)
    door(b, 8, 1, 7, "south", w["trim"], b.chance(0.5))
    for x in (11, 13):
        window(b, x, 2, 7, "south", None)
    for x in (10, 13):
        window(b, x, 2, 1, "north", w["trim"])
    window(b, 15, 2, 4, "east", w["trim"])
    window(b, 1, 2, 4, "west")
    b.set(15, 6, 4, mc("glass_pane"))
    stove(b, 7, 2)
    bed(b, 14, 1, 3, "north", w["beds"][0])
    bed(b, 12, 1, 3, "north", w["beds"][1])
    b.put(13, 1, 2, mc("barrel", facing="up"))
    chest(b, 11, 1, 2, "south", "villages/home_{fate}")
    table(b, 12, 1, 5, w["trim"])
    table(b, 13, 1, 5, w["trim"])
    for x in (12, 13):
        seat(b, x, 1, 6, "south", w["trim"])
    seat(b, 14, 1, 5, "east", w["trim"])
    b.put(14, 1, 6, mc("potted_dead_bush"))
    # the cold half
    barrel(b, 2, 1, 2, "villages/barn")
    b.put(3, 1, 2, mc("barrel", facing="south"))
    b.put(2, 2, 2, mc("barrel", facing="south"))
    b.put(2, 1, 6, mc("hay_block", axis="y"))
    b.put(3, 1, 6, mc("cauldron"))
    b.put(5, 1, 2, mc("composter"))
    b.put(2, 1, 3, mc("spruce_log", axis="x"))
    entrance(b)
    return b.done()


def gablehouse(v):
    """Tall house with its gable to the street and a loft under the roof."""
    w = WOODS[v]
    b = House(14, 14, 11, 340 + v)
    cabin(b, 1, 1, 10, 9, 3, w["log"], w["floor"], "stone_bricks")
    gable(b, 1, 10, 1, 9, 4, w["roof"], w["gable"])
    b.fill(2, 4, 2, 6, 4, 8, mc(w["floor"]))
    for y in range(1, 5):
        b.set(6, y, 8, mc("ladder", facing="north"))
    door(b, 10, 1, 5, "east", w["trim"], b.chance(0.5))
    for z in (3, 7):
        window(b, 10, 2, z, "east", w["trim"])
    for z in (4, 6):
        b.set(10, 6, z, mc("glass_pane"))
    b.set(1, 6, 5, mc("glass_pane"))
    for x in (4, 8):
        window(b, x, 2, 1, "north", w["trim"])
        window(b, x, 2, 9, "south", w["trim"])
    # porch: a step, two posts and a slab roof
    b.fill(11, 0, 3, 12, 0, 7, mc(w["floor"]))
    b.air(11, 1, 3, 12, 2, 7)
    for z in (3, 7):
        b.set(12, 1, z, mc(w["trim"] + "_fence"))
        b.set(12, 2, z, mc(w["trim"] + "_fence"))
    b.fill(11, 3, 3, 12, 3, 7, mc(w["roof"] + "_slab", type="bottom"))
    # inside
    for i in range(3):
        for y in (1, 2):
            b.set(2, y, 4 + i, mc("calcite" if y == 2 else "bricks"))
    b.set(2, 1, 5, mc("furnace", facing="east"))
    b.set(2, 3, 5, mc("bricks"))
    chimney(b, 2, 5, 3)
    chest(b, 2, 1, 2, "east", "villages/home_{fate}")
    b.put(3, 1, 2, mc("bookshelf"))
    b.put(3, 2, 2, mc("bookshelf"))
    table(b, 8, 1, 3, w["trim"])
    seat(b, 7, 1, 3, "west", w["trim"])
    seat(b, 9, 1, 3, "east", w["trim"])
    for x in range(5, 9):
        for z in (5, 6):
            b.put(x, 1, z, mc("cyan_carpet" if (x + z) % 2 else "white_carpet"))
    b.put(9, 1, 8, mc("spruce_stairs", facing="south"))
    bed(b, 3, 5, 6, "north", w["beds"][0])
    barrel(b, 3, 5, 4, "villages/home_{fate}")
    b.put(5, 5, 5, mc("candle"))
    out = b.turned()
    entrance(out)
    return out.done()


def hall():
    """Village hall: brick ground floor for meetings, a log floor with the elder's rooms, a balcony over the door."""
    w = WOODS[0]
    b = House(17, 19, 15, 360)
    x0, x1, z0, z1 = 1, 15, 1, 10
    b.room(x0, z0, x1, z1, mc("polished_andesite"), mc("bricks"), 4, mc("stone_bricks"))
    b.fill(x0, 5, z0, x1, 5, z1, mc("spruce_planks"))
    log_walls(b, x0, z0, x1, z1, 5, 5, "dark_oak_log")
    log_walls(b, x0, z0, x1, z1, 6, 8, "spruce_log")
    b.air(x0 + 1, 6, z0 + 1, x1 - 1, 8, z1 - 1)
    gable(b, x0, x1, z0, z1, 9, "dark_oak", "spruce_planks")
    door(b, 8, 1, z1, "south", "dark_oak", True)
    for x in (4, 6, 10, 12):
        window(b, x, 2, z1, "south", height=2)
        window(b, x, 7, z1, "south", "spruce" if x in (4, 12) else None)
    for x in (4, 8, 12):
        window(b, x, 2, z0, "north", height=2)
        window(b, x, 7, z0, "north", "spruce")
    for (x, side) in ((x0, "west"), (x1, "east")):
        for z in (4, 7):
            window(b, x, 2, z, side, height=2)
            window(b, x, 7, z, side)
        for z in (5, 6):
            b.set(x, 11, z, mc("glass_pane"))
    # balcony on log posts
    b.fill(5, 0, 11, 11, 0, 13, mc("polished_andesite"))
    b.air(5, 1, 11, 11, 4, 13)
    b.fill(5, 5, 11, 11, 5, 13, mc("spruce_planks"))
    b.air(5, 6, 11, 11, 7, 13)
    for x in (5, 11):
        b.fill(x, 1, 13, x, 4, 13, mc("spruce_log", axis="y"))
        b.set(x, 6, 12, mc("spruce_fence"))
        b.set(x, 6, 11, mc("spruce_fence"))
    for x in range(5, 12):
        b.set(x, 6, 13, mc("spruce_fence"))
    b.set(8, 6, z1, mc("spruce_door", facing="north", half="lower", hinge="left", open="true"))
    b.set(8, 7, z1, mc("spruce_door", facing="north", half="upper", hinge="left", open="true"))
    sign(b, 6, 3, 11, "south", ["", "СЕЛЬСОВЕТ"], "dark_oak", "white")
    # ground floor: benches in front of a long table, a stove, the stairs
    for x in range(3, 8):
        table(b, x, 1, 3, "dark_oak")
    seat(b, 4, 1, 2, "north", "dark_oak")
    seat(b, 6, 1, 2, "north", "dark_oak")
    for z in (5, 7):
        for x in (3, 4, 6, 7):
            seat(b, x, 1, z, "south")
    b.put(2, 1, 2, mc("lectern", facing="south", has_book="false"))
    b.fill(9, 1, 2, 10, 2, 2, mc("bricks"))
    b.set(9, 1, 2, mc("furnace", facing="south"))
    chimney(b, 10, 2, 3)
    for i in range(5):
        b.set(13, 1 + i, 8 - i, mc("spruce_stairs", facing="north"))
        for y in range(1, 1 + i):
            b.set(13, y, 8 - i, mc("spruce_planks"))
        for y in range(2 + i, 6):
            b.set(13, y, 8 - i, AIR)
    for z in range(4, 9):
        b.set(12, 6, z, mc("spruce_fence"))
    b.put(14, 1, 2, mc("barrel", facing="up"))
    barrel(b, 14, 1, 3, "villages/barn")
    # upstairs: the elder's study on the left, a bedroom on the right
    for z in range(2, 10):
        for y in (6, 7, 8):
            b.set(7, y, z, mc("spruce_planks"))
    door(b, 7, 6, 8, "east", "spruce", True)
    for x in (3, 4, 5):
        b.put(x, 6, 2, mc("bookshelf"))
        b.put(x, 7, 2, mc("bookshelf"))
    b.put(2, 6, 5, mc("dark_oak_stairs", facing="west"))
    b.put(3, 6, 5, mc("dark_oak_slab", type="top"))
    b.put(3, 6, 6, mc("dark_oak_slab", type="top"))
    b.put(3, 7, 5, mc("candle", candles=3))
    chest(b, 2, 6, 9, "east", "villages/hall_{fate}")
    b.put(5, 6, 9, mc("cartography_table"))
    for x in (3, 4, 5):
        for z in (7, 8):
            b.put(x, 6, z, mc("red_carpet"))
    bed(b, 9, 6, 3, "north", "red")
    bed(b, 11, 6, 3, "north", "white")
    b.put(10, 6, 2, mc("barrel", facing="up"))
    b.put(9, 6, 9, mc("chiseled_bookshelf", facing="north"))
    entrance(b)
    return b.done()


def barn():
    """Timber barn: a wide gate, hay up in the loft, stalls along the wall."""
    b = House(15, 15, 13, 380)
    b.fill(1, 0, 1, 12, 0, 11, mc("coarse_dirt"))
    b.walls(1, 1, 12, 11, 0, 0, mc("cobblestone"))
    b.walls(1, 1, 12, 11, 1, 4, mc("oak_planks"))
    b.air(2, 1, 2, 11, 4, 10)
    for x in (1, 5, 8, 12):
        for z in (1, 11):
            b.fill(x, 1, z, x, 4, z, mc("stripped_dark_oak_log", axis="y"))
    for z in (4, 8):
        for x in (1, 12):
            b.fill(x, 1, z, x, 4, z, mc("stripped_dark_oak_log", axis="y"))
    top = gable(b, 1, 12, 1, 11, 5, "spruce", "oak_planks")
    b.air(12, 1, 5, 12, 3, 7)  # the gate, one leaf hanging open
    b.fill(13, 1, 4, 13, 3, 4, mc("oak_trapdoor", facing="east", half="bottom", open="true"))
    b.fill(12, 1, 7, 12, 3, 7, mc("oak_planks"))
    b.set(12, 7, 6, AIR)
    b.set(12, 8, 6, AIR)
    # loft over the back half
    b.fill(2, 5, 2, 5, 5, 10, mc("spruce_planks"))
    for y in range(1, 6):
        b.set(5, y, 10, mc("ladder", facing="north"))
    for (x, y, z) in ((2, 6, 5), (2, 6, 6), (3, 6, 6), (2, 7, 6), (2, 6, 7), (3, 6, 5), (4, 6, 8)):
        b.put(x, y, z, mc("hay_block", axis=b.pick("x", "y", "z")))
    barrel(b, 4, 6, 5, "villages/barn")
    # stalls
    for x in (4, 7, 10):
        for z in (2, 3):
            b.put(x, 1, z, mc("oak_fence"))
    for x in (2, 3, 5, 6, 8, 9):
        b.put(x, 1, 4, mc("oak_fence_gate", facing="south", open=b.chance(0.5)) if x % 3 == 0 else mc("oak_fence"))
    for x in (3, 6, 9):
        b.put(x, 1, 2, mc("hay_block", axis="y") if b.chance(0.5) else mc("cauldron"))
    for (x, z) in ((2, 8), (2, 9), (3, 9), (9, 10)):
        b.put(x, 1, z, mc("hay_block", axis="x"))
    b.put(2, 2, 9, mc("hay_block", axis="z"))
    barrel(b, 11, 1, 10, "villages/barn")
    b.put(10, 1, 10, mc("barrel", facing="up"))
    b.put(11, 1, 9, mc("composter"))
    b.put(7, 1, 10, mc("spruce_log", axis="x"))
    b.put(8, 1, 10, mc("spruce_log", axis="x"))
    assert top < b.sy
    out = b.turned()
    entrance(out)
    return out.done()


def smithy():
    """Smithy: a stone room and an open forge under a roof on posts."""
    b = House(15, 12, 11, 400)
    b.fill(1, 0, 1, 13, 0, 8, mc("cobblestone"))
    b.walls(1, 1, 6, 8, 1, 3, mc("cobblestone"))
    for (x, z) in ((1, 1), (6, 1), (1, 8), (6, 8)):
        b.fill(x, 1, z, x, 3, z, mc("spruce_log", axis="y"))
    b.air(2, 1, 2, 5, 3, 7)
    b.air(7, 1, 2, 13, 3, 8)
    b.fill(7, 1, 1, 13, 3, 1, mc("cobblestone"))
    for x in (9, 13):
        b.fill(x, 1, 8, x, 3, 8, mc("spruce_log", axis="y"))
    b.fill(13, 1, 2, 13, 1, 7, mc("cobblestone_wall"))
    gable(b, 1, 13, 1, 8, 4, "dark_oak", "spruce_planks")
    # the forge: a hood of bricks over two furnaces
    b.fill(9, 1, 2, 12, 3, 2, mc("bricks"))
    b.set(10, 1, 2, mc("blast_furnace", facing="south"))
    b.set(11, 1, 2, mc("blast_furnace", facing="south"))
    b.set(10, 2, 2, mc("iron_bars"))
    b.set(11, 2, 2, mc("iron_bars"))
    chimney(b, 10, 2, 4)
    chimney(b, 11, 2, 4)
    b.put(10, 1, 5, mc("damaged_anvil", facing="east"))
    b.put(12, 1, 5, mc("water_cauldron", level=3))
    b.put(8, 1, 2, mc("grindstone", face="floor", facing="south"))
    b.put(12, 1, 7, mc("smithing_table"))
    b.put(8, 1, 3, mc("iron_bars"))
    door(b, 6, 1, 5, "east", "spruce", True)
    window(b, 3, 2, 8, "south", "spruce")
    window(b, 1, 2, 5, "west", "spruce")
    bed(b, 2, 1, 3, "north", "gray")
    chest(b, 4, 1, 2, "south", "villages/smithy")
    b.put(5, 1, 2, mc("barrel", facing="south"))
    table(b, 3, 1, 6)
    seat(b, 2, 1, 6, "west")
    barrel(b, 5, 1, 7, "villages/barn")
    b.set(7, 1, 9, AIR)
    entrance(b)
    return b.done()


def chapel():
    """Wooden chapel: a nave with benches, a bell tower over the entrance with a pointed cap."""
    b = House(19, 27, 11, 420)
    x0, x1, z0, z1 = 1, 10, 1, 9
    cabin(b, x0, z0, x1, z1, 4, "stripped_spruce_log", "spruce_planks", "stone_bricks")
    gable(b, x0, x1, z0, z1, 5, "dark_oak", "stripped_spruce_wood")
    # bell tower
    a0, a1, c0, c1 = 11, 15, 3, 7
    b.fill(a0, 0, c0, a1, 0, c1, mc("spruce_planks"))
    log_walls(b, a0, c0, a1, c1, 1, 11, "stripped_spruce_log")
    b.air(a0 + 1, 1, c0 + 1, a1 - 1, 11, c1 - 1)
    b.air(10, 1, 5, 11, 2, 5)
    b.fill(a0, 12, c0, a1, 12, c1, mc("spruce_planks"))
    b.air(a0, 13, c0, a1, 15, c1)
    for x in (a0, a1):
        for z in (c0, c1):
            b.fill(x, 13, z, x, 15, z, mc("stripped_spruce_log", axis="y"))
    for i in range(1, 4):
        for (x, z) in ((a0 + i, c0), (a0 + i, c1), (a0, c0 + i), (a1, c0 + i)):
            b.set(x, 13, z, mc("spruce_fence"))
    b.set(13, 15, 5, mc("bell", attachment="ceiling", facing="east"))
    spire(b, 13, 5, 3, 16, "dark_oak_planks", "dark_oak_stairs", "lightning_rod")
    b.set(13, 16, 5, mc("dark_oak_planks"))
    for y in range(1, 13):
        b.set(12, y, 4, mc("ladder", facing="south"))
    door(b, a1, 1, 5, "east", "spruce", True)
    for y in (4, 8):
        b.set(a1, y, 5, mc("glass_pane"))
    b.fill(16, 0, 4, 17, 0, 6, mc("stone_bricks"))
    b.air(16, 1, 4, 17, 2, 6)
    # nave
    for x in (3, 6, 8):
        for (z, side) in ((z0, "north"), (z1, "south")):
            window(b, x, 2, z, side, height=2, pane="light_blue_stained_glass_pane")
    b.set(x0, 3, 5, mc("yellow_stained_glass_pane"))
    b.set(x0, 7, 5, mc("light_blue_stained_glass_pane"))
    for x in (5, 7, 9):
        for z in (2, 3, 7, 8):
            seat(b, x, 1, z, "east")
    for x in range(3, 10):
        b.put(x, 1, 5, mc("red_carpet"))
    b.fill(2, 1, 3, 2, 1, 7, mc("polished_diorite"))
    for z, n in ((3, 3), (4, 2), (6, 4), (7, 1)):
        b.put(2, 2, z, mc("white_candle", candles=n))
    b.put(3, 1, 4, mc("lectern", facing="east", has_book="false"))
    chest(b, 2, 1, 8, "east", "villages/chapel")
    b.put(2, 1, 2, mc("decorated_pot"))
    for x in (4, 7):
        for y in (6, 7, 8):
            b.put(x, y, 5, mc("chain", axis="y"))
        b.put(x, 5, 5, mc("spruce_trapdoor", facing="north", half="bottom", open="false"))
    out = b.turned()
    entrance(out)
    return out.done()


def granary():
    """Food store on stilts, out of reach of mice and snow."""
    b = House(9, 12, 11, 440)
    for x in (2, 6):
        for z in (2, 6):
            b.set(x, 0, z, mc("cobblestone"))
            b.set(x, 1, z, mc("spruce_log", axis="y"))
    b.fill(1, 2, 1, 7, 2, 7, mc("spruce_planks"))
    log_walls(b, 1, 1, 7, 7, 3, 5, "spruce_log")
    b.air(2, 3, 2, 6, 5, 6)
    gable(b, 1, 7, 1, 7, 6, "dark_oak", "spruce_planks")
    door(b, 4, 3, 7, "south", "spruce", True)
    b.fill(3, 2, 8, 5, 2, 8, mc("spruce_planks"))
    for x in (3, 5):
        b.set(x, 1, 8, mc("spruce_fence"))
        b.set(x, 3, 8, mc("spruce_fence"))
    b.set(4, 2, 9, mc("spruce_stairs", facing="north"))
    b.set(4, 1, 9, mc("spruce_planks"))
    for (x, y, z) in ((2, 3, 2), (3, 3, 2), (2, 4, 2), (6, 3, 3), (6, 3, 4)):
        b.set(x, y, z, mc("barrel", facing="up"), None)
    barrel(b, 6, 3, 2, "villages/barn")
    barrel(b, 2, 3, 6, "villages/barn")
    b.put(2, 3, 4, mc("hay_block", axis="x"))
    b.put(2, 3, 5, mc("hay_block", axis="z"))
    b.put(6, 3, 6, mc("composter"))
    b.set(4, 1, 10, mc("spruce_stairs", facing="north"))
    jigsaw(b, 4, 1, 10, "south", F("building_entrance"), F("lot"), "minecraft:empty", mc("spruce_stairs", facing="north"))
    return b.done()


def banya():
    """Bath house: a dressing room and a steam room."""
    b = House(11, 11, 9, 460)
    cabin(b, 1, 1, 9, 5, 3, "spruce_log", "spruce_planks")
    for y in (1, 2, 3):
        for z in range(2, 5):
            b.set(5, y, z, mc("spruce_log", axis="z"))
    gable(b, 1, 9, 1, 5, 4, "spruce", "spruce_planks")
    door(b, 5, 1, 3, "west", "spruce", False)
    door(b, 3, 1, 5, "south", "spruce", True)
    window(b, 7, 2, 5, "south")
    window(b, 1, 2, 3, "west", "spruce")
    b.fill(8, 1, 4, 8, 2, 4, mc("cobblestone"))
    b.set(8, 1, 4, mc("furnace", facing="west"))
    chimney(b, 8, 4, 3, block="cobblestone", cap="cobblestone_wall")
    for x in (6, 7, 8):
        b.put(x, 1, 2, mc("spruce_stairs", facing="north"))
    b.put(6, 1, 4, mc("water_cauldron", level=3))
    b.put(2, 1, 2, mc("barrel", facing="up"))
    barrel(b, 2, 1, 4, "villages/home_{fate}")
    seat(b, 4, 1, 2, "north")
    seat(b, 3, 1, 2, "north")
    woodpile(b, 7, 9, 1, 6, 2)
    b.fill(2, 0, 6, 5, 0, 7, mc("spruce_planks"))
    entrance(b, 5)
    return b.done()


def shop():
    """Village shop with a counter and a sign."""
    b = House(15, 13, 12, 480)
    b.room(1, 1, 13, 8, mc("polished_andesite"), mc("bricks"), 4, mc("stone_bricks"))
    b.walls(1, 1, 13, 8, 1, 1, mc("stone_bricks"))
    gable(b, 1, 13, 1, 8, 5, "spruce", "spruce_planks")
    door(b, 7, 1, 8, "south", "oak", True)
    for x0 in (3, 9):
        for x in range(x0, x0 + 3):
            b.set(x, 2, 8, mc("glass_pane"))
            b.set(x, 3, 8, mc("glass_pane"))
    for z in (4, 5):
        b.set(1, 2, z, mc("glass_pane"))
        b.set(13, 2, z, mc("glass_pane"))
    # awning
    for x in range(2, 13):
        b.set(x, 4, 9, mc("red_wool" if x % 2 else "white_wool"))
    b.fill(5, 0, 9, 9, 0, 10, mc("polished_andesite"))
    sign(b, 6, 3, 9, "south", ["", "МАГАЗИН", "УЧЁТ"], "oak", "white")
    # counter and shelves
    for x in range(3, 12):
        b.put(x, 1, 5, mc("spruce_slab", type="top") if x != 7 else mc("spruce_trapdoor", facing="south", half="top", open="false"))
    b.put(10, 2, 5, mc("decorated_pot"))
    for x in range(2, 13):
        if x in (4, 7, 10):
            b.set(x, 1, 2, mc("barrel", facing="south"), {"LootTable": F("villages/barn")})
        else:
            b.put(x, 1, 2, mc("barrel", facing="south") if x % 2 else mc("bookshelf"))
        b.put(x, 3, 2, mc("spruce_trapdoor", facing="south", half="bottom", open="false"))
        if b.chance(0.5):
            b.put(x, 4, 2, mc(b.pick("flower_pot", "candle", "decorated_pot", "potted_dead_bush")))
    chest(b, 2, 1, 7, "east", "villages/home_{fate}")
    b.put(12, 1, 7, mc("cauldron"))
    b.put(11, 1, 7, mc("spruce_stairs", facing="south"))
    entrance(b)
    return b.done()


def lookout():
    """Watchtower on four legs."""
    b = House(9, 21, 9, 500)
    for (x, z) in ((2, 2), (6, 2), (2, 6), (6, 6)):
        b.set(x, 0, z, mc("cobblestone"))
        b.fill(x, 1, z, x, 11, z, mc("stripped_spruce_log", axis="y"))
    for y in (4, 8):
        for i in range(3, 6):
            for (x, z) in ((i, 2), (i, 6)):
                b.set(x, y, z, mc("spruce_log", axis="x"))
            for (x, z) in ((2, i), (6, i)):
                b.set(x, y, z, mc("spruce_log", axis="z"))
    b.fill(1, 12, 1, 7, 12, 7, mc("spruce_planks"))
    for y in range(1, 13):
        b.set(3, y, 3, mc("ladder", facing="south"))
        b.set(3, y, 2, mc("spruce_log", axis="y"))
    b.air(1, 13, 1, 7, 15, 7)
    for i in range(1, 8):
        for (x, z) in ((i, 1), (i, 7), (1, i), (7, i)):
            b.set(x, 13, z, mc("spruce_fence"))
    for (x, z) in ((1, 1), (7, 1), (1, 7), (7, 7)):
        b.fill(x, 13, z, x, 15, z, mc("spruce_fence"))
    gable(b, 1, 7, 1, 7, 16, "dark_oak", "spruce_planks")
    b.set(4, 16, 4, mc("spruce_log", axis="x"))
    b.set(4, 15, 4, mc("bell", attachment="ceiling", facing="north"))
    barrel(b, 6, 13, 6, "villages/watch")
    b.set(5, 13, 6, mc("hay_block", axis="y"))
    entrance(b)
    return b.done()


# ------------------------------------------------------------------ yard pieces
def yard_wood():
    b = House(7, 5, 5, 600)
    woodpile(b, 1, 5, 1, 1, 3)
    woodpile(b, 1, 4, 1, 2, 2)
    b.set(5, 1, 3, mc("stripped_spruce_log", axis="y"))
    entrance(b)
    return b


def yard_sled():
    b = House(5, 4, 8, 610)
    sled(b, 1, 1)
    b.set(2, 2, 2, mc("barrel", facing="up"), {"LootTable": F("villages/barn")})
    entrance(b)
    return b


def yard_graves():
    """A small graveyard behind a broken fence."""
    b = House(11, 5, 11, 620)
    for i in range(1, 10):
        for (x, z) in ((i, 1), (1, i), (9, i), (i, 9)):
            if b.chance(0.6) and not (z == 9 and 4 <= x <= 6):
                b.set(x, 1, z, mc("spruce_fence"))
    for x in (2, 4, 6, 8):
        for z in (3, 6):
            if x == 8 and z == 6:
                continue
            b.set(x, 0, z, mc("coarse_dirt"))
            b.set(x, 0, z + 1, mc("coarse_dirt"))
            b.set(x, 1, z, mc(b.pick("cobblestone_wall", "mossy_cobblestone_wall", "stone_brick_wall", "spruce_fence")))
            if b.chance(0.5):
                b.set(x, 2, z, mc("spruce_trapdoor", facing="south", half="bottom", open="false"))
    dead_tree(b, 8, 7, 3)
    entrance(b)
    return b.done()


def yard_well():
    b = House(7, 6, 7, 630)
    b.walls(2, 2, 4, 4, 0, 1, mc("cobblestone"))
    b.set(3, 0, 3, mc("blue_ice"))
    b.set(3, 1, 3, AIR)
    for x in (2, 4):
        b.set(x, 2, 3, mc("spruce_fence"))
        b.set(x, 3, 3, mc("spruce_fence"))
    for x in (2, 3, 4):
        b.set(x, 4, 2, mc("spruce_stairs", facing="south"))
        b.set(x, 4, 4, mc("spruce_stairs", facing="north"))
        b.set(x, 4, 3, mc("spruce_planks"))
        b.set(x, 5, 3, mc("spruce_slab", type="bottom"))
    b.set(3, 3, 3, mc("chain", axis="y"))
    entrance(b)
    return b.done()


def yard_garden():
    """A kitchen garden nobody dug up in autumn."""
    b = House(11, 4, 10, 640)
    for i in range(1, 10):
        for (x, z) in ((i, 1), (i, 8)):
            if b.chance(0.75) and not (z == 8 and x == 5):
                b.set(x, 1, z, mc("spruce_fence"))
    for z in range(2, 8):
        for x in (1, 9):
            if b.chance(0.75):
                b.set(x, 1, z, mc("spruce_fence"))
    for x in (2, 4, 6, 8):
        for z in range(2, 7):
            b.set(x, 0, z, mc(b.pick("coarse_dirt", "rooted_dirt", "coarse_dirt")))
            if b.chance(0.45):
                b.set(x, 1, z, mc("dead_bush"))
    # scarecrow
    b.set(5, 1, 4, mc("spruce_fence"))
    b.set(5, 2, 4, mc("hay_block", axis="y"))
    b.set(5, 3, 4, mc("carved_pumpkin", facing="south"))
    entrance(b)
    return b.done()


def yard_snowman():
    """Children made it before they left."""
    b = House(5, 5, 5, 650)
    b.set(2, 1, 2, mc("snow_block"))
    b.set(2, 2, 2, mc("snow_block"))
    b.set(2, 3, 2, mc("carved_pumpkin", facing="south"))
    b.set(1, 2, 2, mc("spruce_button", face="wall", facing="west", powered="false"))
    b.set(3, 2, 2, mc("spruce_button", face="wall", facing="east", powered="false"))
    entrance(b)
    return b


def yard_hay():
    b = House(7, 6, 7, 660)
    for (x, z) in ((2, 2), (3, 2), (4, 2), (2, 3), (3, 3), (4, 3), (3, 4), (2, 4)):
        b.set(x, 1, z, mc("hay_block", axis="y"))
    for (x, z) in ((3, 2), (2, 3), (3, 3)):
        b.set(x, 2, z, mc("hay_block", axis="x"))
    b.set(3, 3, 3, mc("spruce_fence"))
    entrance(b)
    return b


def yard_tree():
    b = House(7, 10, 7, 670)
    dead_tree(b, 3, 3, 7)
    b.set(4, 1, 3, mc("spruce_log", axis="x"))
    entrance(b)
    return b


def yard_barricade():
    """Carts, logs and spikes thrown across the yard: they were waiting for someone."""
    b = House(9, 4, 6, 680)
    for x in range(1, 8):
        b.set(x, 1, 2, mc(b.pick("spruce_log", "stripped_spruce_log"), axis=b.pick("x", "z")))
        if x % 2:
            b.set(x, 2, 2, mc("spruce_fence"))
        elif b.chance(0.6):
            b.set(x, 2, 2, mc("barrel", facing="south"))
    for x in (2, 4, 6):
        b.set(x, 1, 1, mc("spruce_fence"))
    b.set(6, 1, 3, mc("skeleton_skull", rotation=5))
    entrance(b)
    return b.done()


def yard_pyre():
    """Where the plague village burnt its dead."""
    b = House(7, 4, 7, 690)
    for x in range(1, 6):
        for z in range(1, 6):
            if b.chance(0.8):
                b.set(x, 0, z, mc(b.pick("black_terracotta", "blackstone", "gravel", "soul_soil")))
    for (x, z) in ((2, 2), (3, 2), (4, 3), (3, 4), (2, 3)):
        b.set(x, 1, z, mc(b.pick("basalt", "stripped_dark_oak_log"), axis=b.pick("x", "z")))
    b.set(3, 1, 3, mc("bone_block", axis="x"))
    b.set(4, 1, 2, mc("bone_block", axis="z"))
    b.set(3, 2, 3, mc("campfire", facing="north", lit="false", signal_fire="false"))
    b.set(2, 2, 2, mc("skeleton_skull", rotation=3))
    b.set(4, 1, 4, mc("skeleton_skull", rotation=9))
    entrance(b)
    return b


# ------------------------------------------------------------------ squares and streets
def square(b):
    n = b.sx - 1
    ground(b, 1, 1, n - 1, n - 1, ROAD, 0.85)
    for (x, z, side) in ((n // 2, 0, "north"), (n // 2, n, "south"), (0, n // 2, "west"), (n, n // 2, "east")):
        ground(b, max(0, x - 1), max(0, z - 1), min(n, x + 1), min(n, z + 1), ROAD)
        jigsaw(b, x, 1, z, side, F("square"), F("street"), F("villages/streets"), priority=2)
    return b


def lamp(b, x, z):
    """A lamp post that nobody lights any more."""
    b.set(x, 1, z, mc("cobblestone_wall"))
    for y in (2, 3):
        b.set(x, y, z, mc("spruce_fence"))
    b.set(x, 4, z, mc("redstone_lamp", lit="false"))


def square_well():
    b = square(House(13, 8, 13, 700))
    b.walls(4, 4, 8, 8, 0, 1, mc("stone_bricks"))
    b.fill(5, 0, 5, 7, 0, 7, mc("blue_ice"))
    b.air(5, 1, 5, 7, 2, 7)
    for (x, z) in ((4, 4), (8, 4), (4, 8), (8, 8)):
        b.fill(x, 2, z, x, 3, z, mc("spruce_fence"))
    b.fill(4, 4, 4, 8, 4, 8, mc("dark_oak_slab", type="bottom"))
    b.fill(5, 5, 5, 7, 5, 7, mc("dark_oak_slab", type="bottom"))
    b.set(6, 3, 6, mc("chain", axis="y"))
    middle(b, 6, 6)
    for (x, z) in ((2, 2), (10, 10)):
        lamp(b, x, z)
    for z in (4, 8):
        b.set(2, 1, z, mc("spruce_stairs", facing="west"))
    b.set(10, 1, 3, mc("spruce_stairs", facing="east"))
    return b.done()


def square_bell():
    """The alarm bell and the cold ashes of a bonfire."""
    b = square(House(13, 8, 13, 710))
    b.fill(3, 0, 3, 5, 0, 5, mc("stone_bricks"))
    for x in (3, 5):
        b.fill(x, 1, 4, x, 4, 4, mc("spruce_log", axis="y"))
    b.set(4, 4, 4, mc("spruce_log", axis="x"))
    b.set(4, 3, 4, mc("bell", attachment="ceiling", facing="north"))
    for x in (3, 4, 5):
        b.set(x, 5, 3, mc("dark_oak_stairs", facing="south"))
        b.set(x, 5, 5, mc("dark_oak_stairs", facing="north"))
        b.set(x, 5, 4, mc("dark_oak_planks"))
    for (x, z) in ((8, 7), (9, 7), (8, 8), (9, 8), (8, 9), (10, 8)):
        b.set(x, 0, z, mc(b.pick("black_terracotta", "gravel", "blackstone")))
    b.set(8, 1, 8, mc("campfire", facing="north", lit="false", signal_fire="false"))
    b.set(9, 1, 8, mc("campfire", facing="east", lit="false", signal_fire="false"))
    b.set(9, 1, 7, mc("stripped_dark_oak_log", axis="x"))
    for (x, z, axis) in ((7, 10, "x"), (8, 10, "x"), (11, 8, "z"), (11, 7, "z")):
        b.set(x, 1, z, mc("stripped_spruce_log", axis=axis))
    middle(b, 6, 6)
    lamp(b, 10, 2)
    lamp(b, 2, 10)
    return b.done()


def square_fir():
    """The New Year tree of the last winter: the lamps are dead, the presents are still there."""
    b = square(House(13, 18, 13, 720))
    fir(b, 6, 6, 13)
    for (x, y, z), (s, _) in list(b.cells.items()):
        if "spruce_leaves" in s and b.chance(0.13):
            edge = any(b.get(x + dx, y, z + dz) is None for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge:
                b.set(x, y, z, mc(b.pick("redstone_lamp", "red_stained_glass", "blue_stained_glass", "yellow_stained_glass", "redstone_lamp")))
    b.set(6, 15, 6, mc("gold_block"))
    b.set(6, 16, 6, mc("lightning_rod"))
    middle(b, 6, 7)
    for (x, z) in ((4, 5), (8, 8), (5, 9)):
        b.set(x, 1, z, mc("barrel", facing="up"), {"LootTable": F("villages/present")})
    for (x, z, c) in ((8, 4, "red"), (4, 8, "green"), (9, 6, "light_blue")):
        b.set(x, 1, z, mc(c + "_wool"))
    for (x, z) in ((2, 2), (10, 10), (2, 10), (10, 2)):
        lamp(b, x, z)
    return b.done()


VOID = "minecraft:structure_void"


def street(length, lots, seed, wind=0, exits=("east",)):
    """A road along x, matched to the terrain. `lots` are (x, side); `wind` shifts the far end sideways."""
    b = House(length, 5, 5 + abs(wind), seed)
    start = 2 + max(0, -wind)
    for x in range(length):
        z = start + round(wind * x / (length - 1))
        for dz in (-1, 0, 1):
            if b.chance(0.9 if dz == 0 else 0.7):
                b.set(x, 0, z + dz, mc(b.rng.choice(ROAD)))
    jigsaw(b, 0, 1, start, "west", F("street"), F("square"), "minecraft:empty", VOID)
    if "east" in exits:
        jigsaw(b, length - 1, 1, start + wind, "east", F("square"), F("street"), F("villages/streets"), VOID, priority=1)
    for x, side in lots:
        z = 0 if side == "north" else b.sz - 1
        for zz in range(min(z, start), max(z, start) + 1):  # a trodden path to the gate
            if b.get(x, 0, zz) is None and b.chance(0.8):
                b.set(x, 0, zz, mc(b.rng.choice(ROAD)))
        jigsaw(b, x, 1, z, side, F("lot"), F("building_entrance"), F("villages/lots"), VOID)
    for side in ("north", "south"):
        if side in exits:
            z = 0 if side == "north" else b.sz - 1
            jigsaw(b, length - 2, 1, z, side, F("square"), F("street"), F("villages/streets"), VOID, priority=1)
    return b


STREETS = {
    # name: (weight, template)
    "long": (3, lambda: street(24, [(6, "north"), (18, "north"), (7, "south"), (19, "south")], 800)),
    "bend_left": (2, lambda: street(22, [(9, "north"), (5, "south"), (17, "south")], 801, -4)),
    "bend_right": (2, lambda: street(22, [(5, "north"), (17, "north"), (9, "south")], 802, 4)),
    "short": (1, lambda: street(14, [(7, "north"), (7, "south")], 803)),
    "fork": (2, lambda: street(20, [(8, "north"), (8, "south")], 804, 0, ("north", "south"))),
}
SQUARES = {"well": square_well, "bell": square_bell, "fir": square_fir}
# name: (weight, template). The builder's variant number is the wood set.
HOUSES = {
    "izba_a": (5, lambda: izba(0)), "izba_b": (4, lambda: izba(1)), "izba_c": (4, lambda: izba(2)),
    "longhouse_a": (3, lambda: longhouse(0)), "longhouse_b": (3, lambda: longhouse(2)),
    "gablehouse_a": (4, lambda: gablehouse(1)), "gablehouse_b": (4, lambda: gablehouse(0)),
    "hall": (2, hall), "barn": (3, barn), "smithy": (2, smithy), "chapel": (2, chapel), "granary": (3, granary),
    "banya": (3, banya), "shop": (2, shop), "lookout": (1, lookout),
}
YARDS = {
    "wood": yard_wood, "sled": yard_sled, "graves": yard_graves, "well": yard_well, "garden": yard_garden,
    "snowman": yard_snowman, "hay": yard_hay, "tree": yard_tree, "barricade": yard_barricade, "pyre": yard_pyre,
}
