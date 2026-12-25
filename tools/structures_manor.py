"""The manor that replaces the woodland mansion: a stone and dark timber house with a front tower, two wings and a fenced
yard. The centre carries the jigsaws, the wings are picked from pools with different wear. The front faces south."""
import math

from ruins_datagen import AIR, mc
from structures_kit import (BACK, F, OUT, House, banner, barrel, bed, chest, chimney, dead_tree, door, ground, hip, jigsaw,
                            middle, seat, spire, table)
from structures_raiders import mix_walls

STONE = ["stone_bricks"] * 5 + ["cracked_stone_bricks"] * 2 + ["cobblestone"]
DARK = ["deepslate_bricks"] * 5 + ["cracked_deepslate_bricks"] * 2 + ["polished_deepslate"]
ROOF = ("deepslate_tiles", "deepslate_tile_stairs", "deepslate_tile_slab")
PANE = "light_blue_stained_glass_pane"


def tall_window(b, x, y, z, side, height=2):
    """A narrow window with a sill under it and a hood over it."""
    dx, dz = OUT[side]
    b.fill(x, y, z, x, y + height - 1, z, mc(PANE))
    if b.get(x + dx, y - 1, z + dz) is None:
        b.set(x + dx, y - 1, z + dz, mc("stone_brick_stairs", facing=BACK[side], half="top"))
    if b.get(x + dx, y + height, z + dz) is None:
        b.set(x + dx, y + height, z + dz, mc("deepslate_tile_stairs", facing=BACK[side], half="bottom"))


def house_shell(b, x0, z0, x1, z1):
    """Two storeys: stone below, dark spruce between log posts above. Floors at y=0, 6 and 11."""
    b.fill(x0, 0, z0, x1, 0, z1, mc("dark_oak_planks"))
    mix_walls(b, x0, z0, x1, z1, 0, 1, DARK)
    mix_walls(b, x0, z0, x1, z1, 2, 5, STONE)
    b.air(x0 + 1, 1, z0 + 1, x1 - 1, 5, z1 - 1)
    b.fill(x0, 6, z0, x1, 6, z1, mc("dark_oak_planks"))
    b.walls(x0, z0, x1, z1, 6, 6, mc("polished_deepslate"))
    b.walls(x0, z0, x1, z1, 7, 10, mc("spruce_planks"))
    b.air(x0 + 1, 7, z0 + 1, x1 - 1, 10, z1 - 1)
    b.fill(x0, 11, z0, x1, 11, z1, mc("dark_oak_planks"))
    for x in range(x0, x1 + 1):
        for z in (z0, z1):
            b.set(x, 11, z, mc("dark_oak_log", axis="x"))
    for z in range(z0, z1 + 1):
        for x in (x0, x1):
            b.set(x, 11, z, mc("dark_oak_log", axis="z"))
    for x in (x0, x1):
        for z in (z0, z1):
            b.fill(x, 0, z, x, 6, z, mc("polished_deepslate"))
            b.fill(x, 7, z, x, 11, z, mc("dark_oak_log", axis="y"))


def pilaster(b, x, z, side):
    """A buttress up the stone storey with a post above it."""
    dx, dz = OUT[side]
    b.fill(x + dx, 0, z + dz, x + dx, 4, z + dz, mc("deepslate_bricks"))
    b.set(x + dx, 5, z + dz, mc("deepslate_brick_stairs", facing=BACK[side], half="bottom"))
    b.fill(x, 7, z, x, 10, z, mc("dark_oak_log", axis="y"))


def fireplace(b, x, z, top):
    """Three wide in the north wall at `z`, with a stack as wide outside it that stands on the eaves from there up."""
    mix_walls(b, x - 1, z - 1, x + 1, z - 1, 0, 11, DARK)
    mix_walls(b, x - 1, z - 1, x + 1, z, 12, top - 1, DARK)
    b.fill(x - 1, top, z - 1, x + 1, top, z, mc("polished_deepslate"))
    b.fill(x - 1, 1, z, x + 1, 4, z, mc("deepslate_bricks"))
    b.fill(x - 1, 7, z, x + 1, 10, z, mc("spruce_planks"))
    b.fill(x - 1, 3, z + 1, x + 1, 3, z + 1, mc("dark_oak_slab", type="top"))
    b.set(x, 1, z, mc("campfire", facing="south", lit="true", signal_fire="false"))
    b.set(x, 2, z, AIR)
    for dx in (-1, 1):
        b.set(x + dx, top + 1, z - 1, mc("deepslate_brick_wall"))


def chandelier(b, x, z, y, ceiling):
    b.fill(x, y + 1, z, x, ceiling - 1, z, mc("chain", axis="y"))
    b.set(x, y, z, mc("dark_oak_planks"))
    for dx, dz in OUT.values():
        b.set(x + dx, y, z + dz, mc("dark_oak_fence"))
        b.set(x + dx, y - 1, z + dz, mc("soul_lantern", hanging="true"))


def books(b, x0, x1, y0, y1, z):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            b.put(x, y, z, mc("bookshelf") if b.chance(0.85) else mc("cobweb"))


def front_tower(b):
    """Seven wide over the entrance arch: a great window, a belfry with a bell, a spire."""
    a0, a1, c0, c1 = 7, 13, 14, 20
    b.fill(a0, 0, 18, a1, 0, c1, mc("polished_deepslate"))
    for y in range(1, 24):
        for x in range(a0, a1 + 1):
            for z in range(18 if y < 12 else c0, c1 + 1):
                edge = x in (a0, a1) or z == c1 or (y >= 12 and z == c0)
                b.set(x, y, z, mc(b.rng.choice(DARK if y < 7 else STONE)) if edge else AIR)
    for y in (6, 11, 17):
        b.fill(a0 + 1, y, 18 if y < 12 else c0 + 1, a1 - 1, y, c1 - 1, mc("dark_oak_planks"))
    for x in (a0, a1):
        b.fill(x, 0, c1, x, 23, c1, mc("polished_deepslate"))
        b.fill(x, 12, c0, x, 23, c0, mc("polished_deepslate"))
    # the arch, the doors behind it, the room above
    b.fill(9, 1, c1, 11, 4, c1, AIR)
    b.set(9, 4, c1, mc("deepslate_brick_stairs", facing="west", half="top"))
    b.set(11, 4, c1, mc("deepslate_brick_stairs", facing="east", half="top"))
    b.fill(9, 1, 17, 11, 3, 17, mc("dark_oak_planks"))
    b.fill(10, 1, 17, 10, 2, 17, AIR)
    door(b, 9, 1, 17, "south", "dark_oak", False, "right")
    door(b, 11, 1, 17, "south", "dark_oak", False, "left")
    b.set(10, 5, 19, mc("soul_lantern", hanging="true"))
    b.fill(9, 7, 17, 11, 9, 17, AIR)
    for x in (9, 10, 11):
        b.fill(x, 8, c1, x, 9 + (x == 10), c1, mc(PANE))
        b.fill(x, 13, c1, x, 14 + (x == 10), c1, mc(PANE))
    for x in (a0, a1):
        b.fill(x, 13, 17, x, 15, 17, mc(PANE))
    b.fill(10, 12, c0, 10, 13, c0, AIR)
    # belfry
    b.fill(a0 + 1, 18, c0 + 1, a1 - 1, 22, c1 - 1, AIR)
    for i in (-1, 0, 1):
        for (x, z, f) in ((10 + i, c0, "x"), (10 + i, c1, "x"), (a0, 17 + i, "z"), (a1, 17 + i, "z")):
            b.set(x, 18, z, mc("dark_oak_fence"))
            b.fill(x, 19, z, x, 22, z, AIR)
            if i:
                facing = {("x", -1): "west", ("x", 1): "east", ("z", -1): "north", ("z", 1): "south"}[(f, i)]
                b.set(x, 22, z, mc("stone_brick_stairs", facing=facing, half="top"))
    for x in range(a0 + 1, a1):
        b.set(x, 23, 17, mc("dark_oak_log", axis="x"))
    b.set(10, 22, 17, mc("bell", attachment="ceiling", facing="north"))
    spire(b, 10, 17, 3, 24, ROOF[0], ROOF[1], "lightning_rod")
    for y in range(7, 18):  # ladder from the room over the arch to the belfry
        b.set(12, y, 19, mc("ladder", facing="west"))


def attic(b):
    """A circle of candles, the evoker at his books, a caged allay."""
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if 2.0 <= math.hypot(dx, dz) < 3.2:
                b.set(5 + dx, 11, 9 + dz, mc("soul_soil"))
    b.set(5, 11, 9, mc("crying_obsidian"))
    for (x, z) in ((3, 8), (3, 10), (7, 8), (7, 10), (5, 7), (5, 11)):
        b.put(x, 12, z, mc("black_candle", candles=b.pick(1, 2, 3, 4), lit="true"))
    b.put(5, 12, 9, mc("enchanting_table"))
    b.put(10, 12, 9, mc("lectern", facing="west", has_book="false"))
    for (x, z) in ((14, 6), (15, 6), (16, 6)):
        books(b, x, x, 12, 13, z)
    chest(b, 14, 12, 12, "west", "raiders/manor_attic")
    for x in (15, 16, 17):
        for z in (8, 9, 10):
            inner = x == 16 and z == 9
            b.fill(x, 12, z, x, 13, z, AIR if inner else mc("iron_bars"))
            b.set(x, 14, z, mc("dark_oak_slab", type="bottom"))
    b.mob(16, 12, 9, "allay")
    b.mob(8, 12, 9, "evoker")


def manor_centre():
    """Great hall with the stairs to a gallery, side rooms, the attic and the front tower."""
    b = House(21, 40, 21, 1000)
    x0, x1, z0, z1 = 0, 20, 1, 17
    house_shell(b, x0, z0, x1, z1)
    hip(b, x0, z0, x1, z1, 12, *ROOF, 4)
    for y0, y1 in ((1, 5), (7, 10)):
        for x in (5, 15):
            b.fill(x, y0, 2, x, y1, 16, mc("spruce_planks"))
            for z in (4, 7, 11, 14):
                b.fill(x, y0, z, x, y1, z, mc("dark_oak_log", axis="y"))
    for (a, c) in ((1, 4), (16, 19)):
        mid = (a + c) // 2
        for z, side in ((7, "south"), (11, "north")):
            b.fill(a, 1, z, c, 5, z, mc("spruce_planks"))
            door(b, mid, 1, z, side, "dark_oak", b.chance(0.5))
    for x in (0, 5, 15, 20):  # through to the wings
        b.fill(x, 1, 8, x, 3, 10, AIR)
        b.fill(x, 7, 9, x, 8, 9, AIR)
    # great hall: chequered floor, stairs up the middle, a gallery round the opening
    for x in range(6, 15):
        for z in range(2, 17):
            b.set(x, 0, z, mc("polished_deepslate" if (x + z) % 2 else "calcite"))
    b.fill(8, 6, 6, 12, 6, 13, AIR)
    for i in range(6):
        z = 11 - i
        for x in (9, 10, 11):
            if i:
                b.fill(x, 1, z, x, i, z, mc("stone_bricks"))
            b.fill(x, 2 + i, z, x, 10, z, AIR)
            b.set(x, 1 + i, z, mc("stone_brick_stairs", facing="north"))
        for x in (8, 12):
            b.fill(x, 1, z, x, 1 + i, z, mc("polished_deepslate"))
            b.set(x, 2 + i, z, mc("polished_deepslate_wall"))
    for z in range(6, 15):
        for x in (7, 13):
            b.set(x, 7, z, mc("dark_oak_fence"))
    for x in range(8, 13):
        b.set(x, 7, 14, mc("dark_oak_fence"))
    for x in (7, 13):
        for z in (4, 13):
            b.fill(x, 1, z, x, 6, z, mc("polished_deepslate"))
    chandelier(b, 10, 12, 8, 11)
    for z in range(12, 17):
        for x, c in ((9, "gray"), (10, "light_blue"), (11, "gray")):
            b.put(x, 1, z, mc(c + "_carpet"))
    fireplace(b, 10, 1, 21)
    front_tower(b)
    for x in (3, 17):
        chimney(b, x, 9, 12, 3, "deepslate_bricks", "deepslate_brick_wall")
    # outside: windows, buttresses, banners
    for x in (3, 17):
        pilaster(b, x, z1, "south")
        pilaster(b, x, z0, "north")
    for x in (2, 4, 16, 18):
        for z, side in ((z0, "north"), (z1, "south")):
            tall_window(b, x, 2, z, side, 3)
            tall_window(b, x, 8, z, side, 2)
    for x in (7, 13):
        tall_window(b, x, 8, z0, "north", 2)
        tall_window(b, x, 2, z0, "north", 3)
    for x in (5, 15):
        banner(b, x, 9, z1 + 1, "south")
    # ground floor: guards to the west, stores and a map room to the east
    b.put(1, 1, 2, mc("chiseled_bookshelf", facing="south"))
    chest(b, 1, 1, 4, "east", "raiders/manor_room")
    seat(b, 4, 1, 5, "east", "dark_oak")
    bed(b, 1, 1, 14, "north", "gray")
    bed(b, 3, 1, 14, "north", "gray")
    barrel(b, 1, 1, 16, "raiders/manor_room")
    b.put(4, 1, 16, mc("target", power=0))
    for x in (16, 17, 18, 19):
        b.put(x, 1, 2, mc("barrel", facing="south"))
        if x % 2:
            b.put(x, 2, 2, mc("barrel", facing="south"))
    barrel(b, 19, 1, 4, "raiders/manor_kitchen")
    b.put(16, 1, 5, mc("cauldron"))
    b.put(19, 1, 16, mc("cartography_table"))
    table(b, 17, 1, 14, "dark_oak")
    seat(b, 18, 1, 14, "east", "dark_oak")
    chest(b, 16, 1, 16, "north", "raiders/manor_room")
    # upstairs: the master's study (west) and bedroom (east)
    books(b, 1, 4, 7, 9, 2)
    books(b, 1, 4, 7, 9, 16)
    for x in (2, 3):
        b.put(x, 7, 6, mc("dark_oak_slab", type="top"))
        for z in (12, 13, 14):
            b.put(x, 7, z, mc("blue_carpet"))
    b.put(2, 8, 6, mc("candle", candles=3, lit="true"))
    seat(b, 2, 7, 5, "north", "dark_oak")
    b.put(1, 7, 11, mc("lectern", facing="east", has_book="false"))
    chest(b, 1, 7, 13, "east", "raiders/manor_study")
    bed(b, 17, 7, 4, "north", "blue")
    bed(b, 18, 7, 4, "north", "blue")
    for x in (16, 19):
        b.put(x, 7, 3, mc("dark_oak_fence"))
        b.put(x, 8, 3, mc("candle", candles=2, lit="true"))
    chest(b, 17, 7, 6, "south", "raiders/manor_room")
    b.put(19, 7, 13, mc("loom", facing="west"))
    b.put(19, 7, 14, mc("decorated_pot"))
    seat(b, 17, 7, 14, "south", "dark_oak")
    # stairs to the attic along the north wall
    for i in range(5):
        b.fill(8 + i, 8 + i, 3, 8 + i, 14, 3, AIR)
        b.set(8 + i, 7 + i, 3, mc("dark_oak_stairs", facing="east"))
    attic(b)
    for (x, y, z, k) in ((7, 1, 9, "vindicator"), (13, 1, 9, "vindicator"), (14, 7, 9, "vindicator"), (3, 7, 9, "evoker")):
        b.mob(x, y, z, k)
    middle(b, 10, 14, mc("light_blue_carpet"))
    jigsaw(b, 20, 1, 9, "east", F("manor"), F("manor_wing"), F("raiders/manor_east"))
    jigsaw(b, 0, 1, 9, "west", F("manor"), F("manor_wing"), F("raiders/manor_west"))
    jigsaw(b, 10, 1, 20, "south", F("manor"), F("manor_court"), F("raiders/manor_court"))
    return b.done()


def wing_shell(seed):
    b = House(15, 27, 15, seed)
    house_shell(b, 0, 1, 14, 13)
    hip(b, 0, 1, 14, 13, 12, *ROOF, 3)
    b.fill(0, 1, 6, 0, 3, 8, AIR)
    b.fill(0, 7, 7, 0, 8, 7, AIR)
    for x in (5, 9):
        pilaster(b, x, 1, "north")
        pilaster(b, x, 13, "south")
    for x in (3, 7, 11):
        for z, side in ((1, "north"), (13, "south")):
            tall_window(b, x, 2, z, side, 3)
            tall_window(b, x, 8, z, side, 2)
    for z in (4, 7, 10):
        b.fill(14, 2, z, 14, 4, z, mc(PANE))
        b.fill(14, 8, z, 14, 9, z, mc(PANE))
    fireplace(b, 7, 1, 18)
    for i in range(6):  # stairs up along the south wall
        b.fill(3 + i, 1, 12, 3 + i, max(1, i), 12, mc("dark_oak_planks"))
        b.fill(3 + i, 2 + i, 12, 3 + i, 10, 12, AIR)
        b.set(3 + i, 1 + i, 12, mc("dark_oak_stairs", facing="east"))
        b.set(3 + i, 7, 11, mc("dark_oak_fence"))
    jigsaw(b, 0, 1, 7, "west", F("manor_wing"), F("manor"), "minecraft:empty")
    return b


def wing_dining():
    """Dining hall and kitchen below, bedrooms above."""
    b = wing_shell(1100)
    for x in range(3, 10):
        for z in (6, 7):
            b.put(x, 1, z, mc("dark_oak_slab", type="top"))
        if x % 2:
            seat(b, x, 1, 5, "north", "dark_oak")
            seat(b, x, 1, 8, "south", "dark_oak")
            b.put(x, 2, 6, mc("heavy_weighted_pressure_plate"))
    b.put(4, 2, 7, mc("candle", candles=3, lit="true"))
    b.put(8, 2, 6, mc("candle", candles=4, lit="true"))
    b.put(6, 2, 7, mc("cake", bites=3))
    chandelier(b, 6, 9, 4, 6)
    for z in range(2, 6):
        b.put(13, 1, z, mc("smoker", facing="west", lit="false") if z % 2 else mc("polished_deepslate"))
    b.put(13, 1, 9, mc("water_cauldron", level=3))
    b.put(13, 1, 10, mc("crafting_table"))
    barrel(b, 13, 1, 11, "raiders/manor_kitchen")
    barrel(b, 13, 1, 12, "raiders/manor_kitchen")
    b.put(12, 1, 12, mc("barrel", facing="up"))
    b.fill(1, 7, 5, 13, 10, 5, mc("spruce_planks"))
    b.fill(6, 7, 2, 6, 10, 5, mc("dark_oak_log", axis="y"))
    door(b, 3, 7, 5, "south", "dark_oak", True)
    door(b, 9, 7, 5, "south", "dark_oak", False)
    bed(b, 1, 7, 3, "north", "gray")
    bed(b, 5, 7, 3, "north", "light_gray")
    bed(b, 13, 7, 3, "north", "black")
    chest(b, 3, 7, 2, "south", "raiders/manor_room")
    chest(b, 11, 7, 2, "south", "raiders/manor_room")
    b.put(8, 7, 3, mc("loom", facing="south"))
    for x in range(2, 12):
        b.put(x, 7, 7, mc("gray_carpet"))
    seat(b, 13, 7, 9, "east", "dark_oak")
    b.put(13, 7, 12, mc("decorated_pot"))
    for (x, y, z, k) in ((4, 1, 10, "vindicator"), (10, 1, 10, "pillager"), (10, 7, 8, "vindicator")):
        b.mob(x, y, z, k)
    return b.done()


def wing_library():
    """Library and trophies below, the armoury above."""
    b = wing_shell(1200)
    for z in (4, 10):
        books(b, 9, 12, 1, 3, z)
    books(b, 1, 4, 1, 3, 4)
    for z in (2, 3, 5, 6, 8, 9, 11, 12):
        b.put(13, 1, z, mc("bookshelf"))
        b.put(13, 2, z, mc("bookshelf") if z % 2 else mc("chiseled_bookshelf", facing="west"))
    b.put(5, 1, 8, mc("cartography_table"))
    b.put(6, 1, 8, mc("dark_oak_slab", type="top"))
    b.put(7, 1, 8, mc("dark_oak_slab", type="top"))
    b.put(6, 2, 8, mc("candle", candles=4, lit="true"))
    seat(b, 6, 1, 9, "south", "dark_oak")
    seat(b, 7, 1, 7, "north", "dark_oak")
    chest(b, 11, 1, 7, "west", "raiders/manor_study")
    for (x, k) in ((2, "skeleton_skull"), (4, "zombie_head"), (10, "creeper_head")):
        b.put(x, 1, 2, mc("polished_deepslate"))
        b.put(x, 2, 2, mc(k, rotation=8))
    chandelier(b, 6, 6, 4, 6)
    for x in (2, 5, 9, 12):
        b.put(x, 7, 2, mc("polished_deepslate"))
        b.put(x, 8, 2, mc("carved_pumpkin", facing="south") if x % 2 else mc("skeleton_skull", rotation=8))
    b.put(3, 7, 2, mc("anvil", facing="east"))
    b.put(10, 7, 2, mc("grindstone", face="floor", facing="south"))
    b.put(13, 7, 4, mc("smithing_table"))
    b.put(13, 7, 5, mc("fletching_table"))
    chest(b, 13, 7, 9, "west", "raiders/manor_armoury")
    barrel(b, 13, 7, 11, "raiders/manor_armoury")
    for z in (3, 5):
        b.put(7, 7, z, mc("target", power=0))
        b.put(7, 8, z, mc("carved_pumpkin", facing="south"))
    for x in (6, 8):
        banner(b, x, 9, 2, "south")
    for (x, y, z, k) in ((9, 1, 6, "vindicator"), (3, 7, 6, "vindicator"), (10, 7, 7, "pillager")):
        b.mob(x, y, z, k)
    return b.done()


def manor_court():
    """Front yard: iron fence on stone piers, a frozen fountain, bare trees, clipped hedges."""
    b = House(37, 14, 19, 1300)
    m = 18
    ground(b, 1, 0, 35, 16, ["snow_block", "snow_block", "snow_block", "coarse_dirt", "gravel"], 0.75)
    ground(b, 8, 7, 28, 11, ["stone_bricks", "cracked_stone_bricks", "gravel", "gravel", "packed_ice"], 0.9)
    ground(b, m - 2, 0, m + 2, 18, ["stone_bricks", "cracked_stone_bricks", "gravel", "polished_andesite", "packed_ice"])
    b.air(0, 1, 0, 36, 5, 17)
    for x in range(37):
        for z in range(18):
            if not (z == 17 or x in (0, 36)) or abs(x - m) <= 2:
                continue
            pier = x % 6 == 0 if z == 17 else z % 6 == 5
            b.set(x, 0, z, mc("stone_bricks"))
            b.set(x, 1, z, mc("deepslate_bricks"))
            if pier:
                b.fill(x, 2, z, x, 3, z, mc("deepslate_bricks"))
                b.set(x, 4, z, mc("deepslate_brick_wall"))
                if (x + z) % 4 == 1:
                    b.set(x, 5, z, mc("soul_lantern", hanging="false"))
            elif b.chance(0.93):
                b.fill(x, 2, z, x, 3, z, mc("iron_bars"))
    for x in (m - 3, m + 3):  # the gate
        b.fill(x, 1, 17, x, 5, 17, mc("polished_deepslate"))
        b.set(x, 6, 17, mc("deepslate_brick_wall"))
        b.set(x, 7, 17, mc("soul_lantern", hanging="false"))
        banner(b, x, 4, 18, "south")
    for x in range(m - 2, m + 3):
        b.set(x, 5, 17, mc("iron_bars"))
    b.fill(m - 1, 6, 17, m + 1, 6, 17, mc("iron_bars"))
    # fountain: the water froze as it fell
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            d = math.hypot(dx, dz)
            if d <= 3.3:
                b.set(m + dx, 0, 9 + dz, mc("stone_bricks"))
                b.set(m + dx, 1, 9 + dz, mc("stone_bricks") if d > 2.3 else mc("blue_ice"))
    b.fill(m, 1, 9, m, 5, 9, mc("polished_deepslate"))
    for (dx, dz) in OUT.values():
        b.set(m + dx, 4, 9 + dz, mc("deepslate_tile_slab", type="top"))
        b.fill(m + dx, 2, 9 + dz, m + dx, 3, 9 + dz, mc("packed_ice"))
        if b.chance(0.6):
            b.set(m + 2 * dx, 2, 9 + 2 * dz, mc("packed_ice"))
    b.set(m, 6, 9, mc("packed_ice"))
    b.set(m, 7, 9, mc("deepslate_brick_wall"))
    for (a, c) in ((4, 13), (23, 32)):
        for x in range(a, c + 1):
            for z in (4, 14):
                if b.chance(0.88):
                    b.fill(x, 1, z, x, 2 if x in (a, c) else 1, z, mc("spruce_leaves", persistent="true", distance=7))
    for (x, z, h) in ((6, 9, 8), (30, 9, 8), (11, 2, 6), (25, 2, 6), (3, 12, 6), (33, 12, 7)):
        dead_tree(b, x, z, h, "dark_oak_log")
    for x in (m - 4, m + 4):  # statues that lost their heads
        for z in (3, 14):
            b.set(x, 1, z, mc("chiseled_stone_bricks"))
            b.set(x, 2, z, mc("polished_andesite"))
            b.set(x, 3, z, mc("andesite_wall"))
    b.set(m - 4, 4, 3, mc("skeleton_skull", rotation=0))
    b.set(m + 4, 4, 14, mc("skeleton_skull", rotation=0))
    for (x, z, k) in ((m - 1, 14, "pillager"), (m + 2, 5, "pillager"), (m + 6, 10, "vindicator")):
        b.mob(x, 1, z, k)
    jigsaw(b, m, 1, 0, "north", F("manor_court"), F("manor"), "minecraft:empty")
    return b.done()


MANOR = {
    "centre": manor_centre, "court": manor_court,
    "dining_east": wing_dining, "library_east": wing_library,
    "dining_west": lambda: wing_dining().mirrored().done(), "library_west": lambda: wing_library().mirrored().done(),
}
