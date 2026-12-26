"""Workshops and public houses of the wooden villages. A village has each of them at most once; the job blocks stand only here, so every
trade belongs to its building. Farms and landmarks are in structures_living_farms.py."""
from ruins_datagen import AIR, mc
from structures_kit import sled
from structures_living import (Home, awning, base, beams, bed, boots, candles, cap, chest, deck, door, fence_line, fireplace, firewood, flag, flue,
                               folk, garland, hearth, lamp, lantern_post, leanto, lift, masonry, partition, path, pech, porch, rack, roof, rug, seat,
                               shelf, signboard, small_fir, stack, steeple, steps, stone, storey, stove, table, tent, walls, whole, win)

GLASS = ("light_blue_stained_glass_pane", "blue_stained_glass_pane", "white_stained_glass_pane", "yellow_stained_glass_pane")


def rails(b, y, *cells):
    for (x, z) in cells:
        b.set(x, y, z, mc(b.p["fence"] + "_fence"))


def counter(b, x, z0, z1, y, facing="west", *goods):
    """Upside-down stairs along z, goods on top of them."""
    for z in range(z0, z1 + 1):
        b.set(x, y, z, mc(b.p["wood"] + "_stairs", facing=facing, half="top"))
        if goods and goods[(z - z0) % len(goods)]:
            b.set(x, y + 1, z, goods[(z - z0) % len(goods)])


def smithy(p, seed=2000):
    """An open forge under one roof with the room of the smiths."""
    b = Home(p, seed)
    base(b, 0, 0, 11, 7)
    for x in range(1, 6):
        for z in range(1, 7):
            b.set(x, 1, z, stone(b))
    walls(b, 6, 0, 11, 7, 2, 4)
    for x in range(0, 6):
        for y in (2, 3, 4):
            b.set(x, y, 0, stone(b))
        b.set(x, 4, 7, mc(p["beam"], axis="x"))
    for z in range(1, 7):
        b.set(0, 2, z, stone(b))
        b.set(0, 4, z, mc(p["beam"], axis="z"))
    for x in (0, 3):
        b.fill(x, 2, 7, x, 3, 7, p["post"])
    b.air(1, 2, 1, 5, 4, 6)
    roof(b, [("x", 0, 11, 0, 7, 5, "(>")])
    partition(b, 6, 1, 6, 5)
    stack(b, -1, 3, "west", 4)
    fireplace(b, -1, 3, "west", 2)
    b.set(1, 2, 1, mc("furnace", facing="south", lit="true"))
    b.set(2, 2, 1, mc("blast_furnace", facing="south", lit="true"))
    chest(b, 3, 2, 1, "south", "living/smithy")
    for (x, y) in ((4, 2), (5, 2), (5, 3)):
        b.set(x, y, 1, mc("coal_block"))
    b.set(3, 2, 4, mc("anvil", facing="east"))
    b.set(5, 2, 4, mc("grindstone", face="floor", facing="west"))
    b.set(1, 1, 5, mc("water", level=0))
    b.set(2, 1, 5, mc("water", level=0))
    beams(b, (3, 9), 1, 6, 5, lamps=(0, 1))
    door(b, 8, 2, 7, "south")
    door(b, 6, 2, 5, "west")
    win(b, 10, 3, 7, "south")
    win(b, 11, 3, 3, "east", w=2)
    win(b, 8, 3, 0, "north", w=2)
    bed(b, 7, 2, 2, "north")
    bed(b, 10, 2, 2, "north")
    chest(b, 8, 2, 1, "south")
    table(b, 10, 2, 5, "cloth")
    seat(b, 10, 2, 4, "north")
    rug(b, 8, 3, 9, 5, 2)
    steps(b, 1, 5, 8)
    steps(b, 7, 9, 8)
    signboard(b, 3, 3, 8, "east", "smithy")
    folk(b, (4, 2, 3), (9, 2, 6))
    return b.done(8)


def tavern(p, seed=2010):
    """Two floors, a balcony over the door, smoke from the kitchen all day."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 8)
    masonry(b, 0, 0, 10, 8, 2, 4)
    storey(b, 0, 0, 10, 8, 5)
    walls(b, 0, 0, 10, 8, 6, 8, posts=((3, 7), (4,)))
    roof(b, [("x", 0, 10, 0, 8, 9, "<>"), ("z", 4, 8, 3, 7, 9, ">")])
    base(b, 2, 9, 8, 10)
    for x in (3, 7):
        b.fill(x, 2, 10, x, 4, 10, p["post"])
    deck(b, 3, 9, 7, 10, 5, rail="sew")
    steps(b, 4, 6, 11)
    door(b, 5, 2, 8, "south")
    door(b, 5, 6, 8, "south")
    for y in (3, 7):
        win(b, 1, y, 8, "south", w=2)
        win(b, 8, y, 8, "south", w=2)
        win(b, 2, y, 0, "north")
        win(b, 8, y, 0, "north")
    win(b, 5, 9, 8, "south", shutters=False, trim=None)
    win(b, 10, 3, 1, "east", w=2)
    win(b, 0, 3, 6, "west")
    win(b, 0, 7, 3, "west", w=2)
    win(b, 10, 7, 2, "east", w=2)
    hearth(b, 4, 6, 0, 2)
    # the bar with its kegs, the kitchen in the corner
    b.set(1, 2, 1, mc("smoker", facing="east", lit="true"))
    for z in (2, 3, 4):
        b.fill(1, 2, z, 1, 3 if z < 4 else 2, z, mc("stripped_spruce_log", axis="x"))
        if z < 4:
            b.set(2, 3, z, mc("tripwire_hook", facing="east", attached="false", powered="false"))
    b.set(1, 3, 4, candles(3))
    counter(b, 3, 1, 4, 2, "west", mc("cake", bites=1), None, candles(2), mc("decorated_pot", facing="east"))
    table(b, 6, 2, 3, "cloth")
    seat(b, 5, 2, 3, "west")
    seat(b, 7, 2, 3, "east")
    table(b, 2, 2, 6, "cloth")
    seat(b, 1, 2, 6, "west")
    seat(b, 3, 2, 6, "east")
    table(b, 7, 2, 6, "cloth")
    seat(b, 6, 2, 6, "west")
    seat(b, 7, 2, 7, "south")
    lift(b, 9, 2, 6, "north", 4)
    rails(b, 6, (8, 4), (8, 5), (8, 6), (9, 7))
    for (x, z) in ((5, 5), (2, 5), (8, 2)):
        b.put(x, 4, z, mc("lantern", hanging="true"))
    for (x, z, head) in ((1, 2, "north"), (3, 2, "north"), (7, 2, "north"), (1, 6, "south"), (3, 6, "south")):
        bed(b, x, 6, z, head)
    chest(b, 2, 6, 1, "south")
    chest(b, 2, 6, 7, "north")
    beams(b, (3, 7), 1, 7, 9, lamps=(0, 1))
    signboard(b, 2, 4, 9, "west", {"log": "tavern_1", "frame": "tavern_2"}.get(p["wall"], "tavern_3"))
    garland(b, 4, 6, 4, 10)
    for x in (2, 8):
        b.set(x, 2, 10, mc("lantern", hanging="false"))
    firewood(b, 8, 10, -1, 2)
    folk(b, (2, 2, 3))
    return b.done(5)


def chapel(p, seed=2020):
    """A steep nave behind a tower with a tent roof, seen from afar."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 7)
    base(b, 1, 7, 5, 11)
    walls(b, 0, 0, 6, 7, 2, 5)
    roof(b, [("z", 0, 7, 0, 6, 6, "<>")], pitch="f")
    b.air(1, 2, 7, 5, 18, 11)
    masonry(b, 1, 7, 5, 11, 2, 4)
    walls(b, 1, 7, 5, 11, 5, 13)
    b.air(2, 2, 7, 4, 4, 7)
    steeple(b, 1, 7, 5, 11, 14)
    door(b, 3, 2, 11, "south")
    win(b, 3, 5, 11, "south", h=2, trim="both")
    for (x, z) in ((3, 11), (1, 9), (5, 9)):  # the louvres of the belfry
        b.fill(x, 11, z, x, 12, z, mc(p["fence"] + "_fence"))
    for x in (0, 6):
        for z in (2, 5):
            for y in (3, 4):
                b.set(x, y, z, mc(GLASS[(y + z) % 2]))
            out = "west" if x == 0 else "east"
            b.free(-1 if x == 0 else 7, 2, z, mc(p["shutter"] + "_trapdoor", facing=out, half="top", open="false"), soft=True)
    for (x, y, k) in ((3, 4, 1), (3, 5, 0), (3, 6, 3), (3, 7, 0), (3, 8, 1), (2, 6, 0), (4, 6, 0)):
        b.set(x, y, 0, mc(GLASS[k]))
    for z in (2, 5):
        for x in range(1, 6):
            b.set(x, 6, z, mc(p["beam"], axis="x"))
        b.set(3, 5, z, mc("lantern", hanging="true"))
    for x in (2, 3, 4):
        b.set(x, 2, 1, mc("chiseled_stone_bricks" if x == 3 else "polished_andesite"))
        b.set(x, 3, 1, candles(4 if x == 3 else 2))
    for z in (4, 6):
        for x in (1, 2, 4, 5):
            seat(b, x, 2, z, "south")
    rug(b, 3, 2, 3, 6, 2, ("blue", "blue"))
    bed(b, 1, 2, 2, "north")
    chest(b, 5, 2, 1, "south")
    b.set(5, 2, 2, mc("brewing_stand", has_bottle_0="true", has_bottle_1="false", has_bottle_2="true"))
    stove(b, 5, 3, 2, "west")
    lamp(b, 3, 5, 9)
    steps(b, 2, 4, 12)
    for x in (1, 5):
        b.set(x, 1, 12, mc(p["footing"] + "_wall"))
        b.set(x, 2, 12, mc("lantern", hanging="false"))
    folk(b, (3, 2, 3))
    return b.done(3)


def bathhouse(p, seed=2030):
    """A steam room with a stone stove; who has had enough jumps into the pool on the deck."""
    b = Home(p, seed)
    base(b, 0, 0, 9, 6)
    walls(b, 0, 0, 9, 6, 2, 4, posts=((4,), ()))
    b.fill(4, 2, 1, 4, 4, 5, p["gable"])
    roof(b, [("x", 0, 9, 0, 6, 5, "<>"), porch(b, 2, 7, 1, rail=False)])
    partition(b, 4, 1, 5, 5)
    door(b, 4, 2, 3, "west")
    door(b, 2, 2, 6, "south")
    win(b, 0, 3, 3, "west")
    win(b, 9, 3, 3, "east")
    win(b, 7, 3, 6, "south")
    win(b, 2, 3, 0, "north")
    for x in range(0, 10):
        for z in range(7, 12):
            pool = 5 <= x <= 8 and 8 <= z <= 10
            if not (x < 4 and z < 9):
                b.set(x, 0, z, stone(b))
                b.set(x, 1, z, mc("water", level=0) if pool else mc(whole(p["wood"])))
    for (x, z) in ((5, 8), (8, 10), (7, 10)):
        b.set(x, 1, z, mc("packed_ice"))
    for (x, z) in ((4, 9), (9, 9)):  # their light keeps the water open
        b.set(x, 2, z, mc("lantern", hanging="false"))
    for (x, z) in ((4, 11), (6, 11), (8, 11), (9, 11), (9, 7)):
        b.set(x, 2, z, mc(p["fence"] + "_fence"))
    steps(b, 1, 3, 12)
    # the steam room: hot stones on the stove, two tiers of benches
    for x in (5, 6):
        for z in (1, 2):
            for y in (2, 3):
                b.set(x, y, z, stone(b))
    b.set(6, 2, 2, mc("furnace", facing="south", lit="true"))
    b.set(6, 3, 2, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    flue(b, 5, 1, 4)
    for x in range(5, 9):
        b.set(x, 2, 5, mc(whole(p["wood"])))
        b.set(x, 3, 5, mc(p["wood"] + "_slab", type="bottom"))
        b.set(x, 2, 4, mc(p["wood"] + "_slab", type="bottom"))
    lamp(b, 7, 4, 3)
    bed(b, 1, 2, 2, "north")
    chest(b, 3, 2, 1, "south")
    seat(b, 1, 2, 4, "west")
    seat(b, 1, 2, 5, "west")
    table(b, 3, 2, 5, candles(2))
    lamp(b, 2, 4, 3)
    signboard(b, 5, 3, 7, "east", "bath")
    firewood(b, 1, 4, -1, 2)
    folk(b, (2, 2, 4))
    return b.done(2)


def library(p, seed=2040):
    """One high room, books up to the gallery, desks below: in the mornings it is a school."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 8)
    walls(b, 0, 0, 8, 8, 2, 7)
    tent(b, 0, 0, 8, 8, 8, steep=0)
    door(b, 4, 2, 8, "south")
    win(b, 4, 5, 8, "south", h=2, shutters=False, trim="both")
    for x in (2, 6):
        win(b, x, 3, 8, "south", h=3, trim="both", shutters=False)
        win(b, x, 6, 0, "north", trim="both", shutters=False)
    for z in (4, 6):
        win(b, 0, 3, z, "west", h=3, trim="both", shutters=False)
        win(b, 8, 3, z, "east", h=3, trim="both", shutters=False)

    def books(x, y, z, facing):
        slots = {f"slot_{i}_occupied": "true" if b.chance(0.75) else "false" for i in range(6)}
        b.set(x, y, z, mc("bookshelf") if b.chance(0.3) else mc("chiseled_bookshelf", facing=facing, **slots))

    deck(b, 1, 1, 7, 3, 5, rail="s")
    lift(b, 7, 2, 7, "north", 4)
    b.set(7, 6, 3, AIR)
    for x in range(1, 7):
        for y in (2, 3):
            books(x, y, 1, "south")
        if x not in (2, 6):
            books(x, 6, 1, "south")
            books(x, 7, 1, "south")
    b.set(4, 2, 3, mc("lectern", facing="south", has_book="false", powered="false"))
    b.set(1, 2, 3, mc("iceandfire:lectern", facing="east"))  # the scribe of Ice and Fire
    bed(b, 2, 6, 2, "west")
    chest(b, 5, 6, 2, "south")
    for x in (2, 5):
        table(b, x, 2, 5, candles(1))
        seat(b, x, 2, 6, "south")
    b.set(3, 2, 7, mc("decorated_pot", facing="north"))
    stove(b, 1, 7, 2, "east")
    lamp(b, 4, 7, 5)
    b.put(4, 4, 2, mc("lantern", hanging="true"))
    steps(b, 3, 5, 9)
    for x in (2, 6):
        b.set(x, 1, 9, mc(p["footing"] + "_wall"))
        b.set(x, 2, 9, mc("lantern", hanging="false"))
    signboard(b, 3, 4, 9, "west", "library")
    folk(b, (4, 2, 4))
    return b.done(4)


def bakery(p, seed=2050):
    """A big window under a striped awning, the oven at the back, beds in the warm attic."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 8)
    walls(b, 0, 0, 8, 8, 2, 4)
    roof(b, [("z", 0, 8, 0, 8, 5, "<>")], pitch="sf")
    for x in range(1, 8):
        for z in range(1, 8):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    door(b, 6, 2, 8, "south")
    win(b, 1, 3, 8, "south", w=3, h=2, shutters=False, trim=None)
    awning(b, 0, 4, 9, 4, "red")
    win(b, 4, 7, 8, "south", h=2)
    win(b, 4, 7, 0, "north", h=2)
    win(b, 8, 3, 3, "east", w=2)
    win(b, 0, 3, 5, "west", w=2)
    pech(b, 1, 1, 2, body="bricks", above=2)
    b.set(4, 2, 1, mc("furnace", facing="south", lit="true"))
    b.set(7, 2, 1, mc("composter", level=4))
    b.set(6, 2, 1, mc("hay_block", axis="y"))
    b.set(6, 3, 1, mc("hay_block", axis="x"))
    for x, on in zip((1, 2, 3), (mc("cake", bites=0), candles(2), mc("cake", bites=0))):
        b.set(x, 2, 7, mc(whole(p["wood"])))
        b.set(x, 3, 7, on)
    for x in (1, 2, 3):
        b.set(x, 2, 5, mc(p["wood"] + "_stairs", facing="north", half="top"))
    b.set(2, 3, 5, mc("cake", bites=3))
    lift(b, 5, 2, 6, "north", 4)
    rails(b, 6, (4, 4), (4, 5), (4, 6), (6, 4), (6, 5), (6, 6), (5, 7))
    bed(b, 3, 6, 2, "north")
    bed(b, 5, 6, 1, "east")
    chest(b, 4, 6, 1, "south")
    lamp(b, 4, 8, 3)
    for (x, z) in ((3, 4), (6, 5)):
        b.put(x, 4, z, mc("lantern", hanging="true"))
    steps(b, 5, 7, 9)
    firewood(b, 0, 3, 9, 1)
    signboard(b, 7, 4, 9, "west", "bakery")
    folk(b, (3, 2, 4))
    return b.done(6)


def sawmill(p, seed=2060):
    """The hut of the sawyers beside an open shed with a log on the bench."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 7)
    walls(b, 0, 0, 4, 7, 2, 4)
    for x in range(5, 12):
        for z in range(0, 7):
            b.set(x, 0, z, mc(b.pick("coarse_dirt", "coarse_dirt", "gravel", "podzol")))
            b.air(x, 1, z, x, 4, z)
    for (x, z) in ((8, 0), (11, 0), (8, 6), (11, 6)):
        b.set(x, 1, z, stone(b))
        b.fill(x, 2, z, x, 3, z, p["post"])
    for z in (0, 6):
        for x in range(5, 12):
            b.set(x, 4, z, mc(p["beam"], axis="x"))
    for x in range(5, 12):
        if x not in (8, 11):
            for y in (1, 2):
                b.set(x, y, 0, mc(whole(p["wood"])))
    roof(b, [("z", 0, 7, 0, 4, 5, "<>"), ("x", 4, 11, 0, 6, 5, ")")])
    partition(b, 4, 1, 5, 5)
    # the bench: a log on its way through the blade
    for x in range(5, 11):
        b.set(x, 1, 3, mc(p["wood"] + "_slab", type="top") if x % 3 else mc(whole(p["wood"])))
        if x < 9:
            b.set(x, 2, 3, mc("spruce_log", axis="x"))
    b.set(9, 2, 3, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    b.set(9, 3, 3, mc("chain", axis="y"))
    b.set(9, 4, 3, mc(p["beam"], axis="z"))
    b.set(9, 4, 2, mc(p["beam"], axis="z"))
    b.set(9, 4, 4, mc(p["beam"], axis="z"))
    b.set(10, 2, 3, mc("birch_slab", type="bottom"))
    b.set(6, 4, 3, mc("lantern", hanging="true"))
    for x in (6, 7, 9, 10):
        b.fill(x, 1, 1, x, 2 if x % 2 else 1, 1, mc(b.pick("spruce_planks", "birch_planks", "dark_oak_planks")))
    for z in (8, 9):  # logs waiting for the saw
        for x in range(7, 12):
            b.set(x, 1, z, mc("spruce_log", axis="x"))
            if z == 8 and x < 11:
                b.set(x, 2, z, mc("spruce_log", axis="x"))
    path(b, 5, 6, 7, 9)
    door(b, 2, 2, 7, "south")
    win(b, 0, 3, 5, "west")
    win(b, 0, 3, 2, "west")
    win(b, 2, 6, 7, "south", shutters=False)
    stove(b, 1, 1, 2)
    b.set(1, 2, 6, mc("fletching_table"))
    bed(b, 3, 2, 2, "north")
    bed(b, 3, 2, 5, "north")
    chest(b, 2, 2, 1, "south")
    b.put(2, 5, 4, mc("lantern", hanging="true"))
    steps(b, 1, 3, 8)
    signboard(b, 0, 3, 8, "east", "sawmill")
    folk(b, (2, 2, 3))
    return b.done(2)


def furrier(p, seed=2070):
    """Hides on frames in the yard, the vat inside, fur up to the ceiling."""
    b = Home(p, seed)
    base(b, 0, 0, 7, 6)
    walls(b, 0, 0, 7, 6, 2, 4)
    roof(b, [("x", 0, 7, 0, 6, 5, "<>")], pitch="sf")
    door(b, 6, 2, 6, "south")
    win(b, 1, 3, 6, "south", w=3)
    win(b, 0, 3, 2, "west", w=2)
    win(b, 7, 3, 3, "east")
    win(b, 5, 3, 0, "north")
    beams(b, (3,), 1, 5, 5, lamps=(0,))
    pech(b, 1, 1, 2)
    b.set(5, 2, 1, mc("water_cauldron", level=3))
    chest(b, 4, 2, 1, "south")
    bed(b, 6, 2, 2, "north")
    for x, c in ((1, "brown"), (2, "white"), (3, "light_gray")):
        b.set(x, 2, 5, mc(c + "_wool"))
        if x != 2:
            b.set(x, 3, 5, mc(b.pick("brown", "white") + "_carpet"))
    rug(b, 3, 3, 5, 4, 2, ("brown", "white"))
    # the yard: frames for the hides
    for x in range(8, 13):
        for z in range(-1, 9):
            if b.chance(0.8):
                b.set(x, 0, z, mc(b.pick("coarse_dirt", "dirt_path", "podzol")))
    rack(b, 9, 12, 0, ("brown", "white"))
    rack(b, 9, 12, 3, ("light_gray", "brown"))
    rack(b, 9, 12, 6, ("orange", "brown"))
    steps(b, 5, 7, 7)
    b.set(4, 1, 7, mc(p["footing"] + "_wall"))
    b.set(4, 2, 7, mc("lantern", hanging="false"))
    signboard(b, 4, 3, 7, "west", "furrier")
    firewood(b, 0, 2, -1, 2)
    folk(b, (4, 2, 3))
    return b.done(6)


def feltmaker(p, seed=2080):
    """A broad house under a broken roof; the boots stand in the window, wool hangs from the balcony."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 8)
    walls(b, 0, 0, 8, 8, 2, 4)
    roof(b, [("z", 0, 8, 0, 8, 5, "<>")], pitch="ffsh")
    for x in range(1, 8):
        for z in range(1, 8):
            b.set(x, 5, z, mc(p["lining"] + "_slab", type="top"))
    door(b, 2, 2, 8, "south")
    win(b, 4, 3, 8, "south", w=4, shutters=False)
    win(b, 0, 3, 3, "west", w=2)
    win(b, 8, 3, 3, "east", w=3)
    win(b, 4, 3, 0, "north")
    door(b, 4, 6, 8, "south")
    win(b, 2, 7, 8, "south", shutters=False)
    win(b, 6, 7, 8, "south", shutters=False)
    win(b, 4, 7, 0, "north", w=1, h=2)
    deck(b, 3, 9, 7, 9, 5, rail="sew")
    for x in (3, 7):
        b.fill(x, 1, 9, x, 4, 9, p["post"])
    for x, c in ((4, "red"), (5, "white"), (6, "light_blue")):
        b.set(x, 5, 10, mc(c + "_wall_banner", facing="south"), {"id": "minecraft:banner"})
    for x in (5, 6, 7):  # the show window
        b.set(x, 2, 7, mc(whole(p["wood"])))
        boots(b, x, 3, 7, (0xD8D3C8, 0x7A4A2E, 0x3F5E8C)[x - 5])
    b.set(7, 2, 1, mc("loom", facing="south"))
    for (x, y, z, c) in ((7, 2, 2, "white"), (7, 3, 1, "light_gray"), (7, 2, 3, "red"), (7, 3, 2, "white"), (6, 2, 1, "blue")):
        b.set(x, y, z, mc(c + ("_wool" if (x, y) != (7, 3) else "_carpet")))
    pech(b, 1, 1, 2)
    lift(b, 5, 2, 4, "north", 4)
    b.set(5, 6, 0, p["gable"])
    rails(b, 6, (4, 2), (4, 3), (4, 4), (5, 5), (6, 2), (6, 3), (6, 4))
    bed(b, 2, 6, 2, "north")
    bed(b, 2, 6, 5, "north")
    bed(b, 6, 6, 6, "north")
    chest(b, 3, 6, 1, "south")
    lamp(b, 4, 8, 5)
    for (x, z) in ((3, 4), (6, 5)):
        b.put(x, 4, z, mc("lantern", hanging="true"))
    steps(b, 1, 2, 10)
    for x in (1, 2):
        b.set(x, 1, 9, mc(p["floor"]))
    signboard(b, 1, 3, 9, "east", "felt")
    folk(b, (3, 2, 5))
    return b.done(2)


def smokehouse(p, seed=2090):
    """A shop beside a stone smoke tower; the smell leads every dog here."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 6)
    walls(b, 0, 0, 6, 6, 2, 4)
    roof(b, [("z", 0, 6, 0, 6, 5, "<>")])
    # the smoke tower
    for y in range(0, 9):
        for x in range(7, 12):
            for z in range(0, 5):
                rim = x in (7, 11) or z in (0, 4)
                b.set(x, y, z, stone(b) if rim or y < 2 else AIR)
    b.set(9, 1, 2, mc("hay_block", axis="y"))
    b.set(9, 2, 2, mc("campfire", lit="true", signal_fire="true", facing="south", waterlogged="false"))
    for (x, z) in ((8, 1), (10, 1), (8, 3), (10, 3), (9, 1), (9, 3)):
        b.set(x, 7, z, mc(p["beam"], axis="x"))
        b.set(x, 6, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    door(b, 9, 2, 4, "south", wood="spruce")
    for (x, z) in ((9, 4), (9, 0), (11, 2)):
        b.set(x, 7, z, mc(p["fence"] + "_fence"))
    tent(b, 7, 0, 11, 4, 9, steep=1, tip=None)
    flue(b, 9, 2, 12, 1, "bricks")
    door(b, 4, 2, 6, "south")
    win(b, 1, 3, 6, "south", w=2, shutters=False)
    awning(b, 0, 3, 7, 4, "dark")
    win(b, 0, 3, 3, "west", w=2)
    win(b, 3, 6, 6, "south", shutters=False)
    win(b, 3, 3, 0, "north")
    beams(b, (2, 4), 1, 5, 5, lamps=(1,))
    for (x, z) in ((2, 2), (2, 4), (4, 1)):
        b.set(x, 4, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    b.set(1, 2, 1, mc("smoker", facing="south", lit="true"))
    flue(b, 1, 1, 3)
    for x in (1, 2):
        b.set(x, 2, 5, mc(p["wood"] + "_stairs", facing="north", half="top"))
    b.set(1, 3, 5, mc("decorated_pot", facing="south"))
    bed(b, 5, 2, 2, "north")
    chest(b, 3, 2, 1, "south")
    steps(b, 3, 5, 7)
    for x in (8, 9, 10):
        b.set(x, 1, 5, mc(p["step"] + "_stairs", facing="north"))
    firewood(b, 7, 11, 6, 2)
    path(b, 6, 6, 7, 7)
    signboard(b, 6, 3, 7, "west", "smokehouse")
    folk(b, (3, 2, 3))
    return b.done(4)


def mason(p, seed=2100):
    """Stone from the cellar to the roof; in front of it stand his unfinished people."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 5)
    masonry(b, 0, 0, 6, 5, 2, 4)
    tent(b, 0, 0, 6, 5, 5, steep=0, tip=None)
    for (x, z) in ((0, 0), (6, 0), (0, 5), (6, 5)):
        b.fill(x, 1, z, x, 4, z, mc("chiseled_stone_bricks"))
    door(b, 2, 2, 5, "south")
    win(b, 4, 3, 5, "south")
    win(b, 0, 3, 2, "west", w=2)
    win(b, 6, 3, 2, "east", w=2)
    stove(b, 1, 1, 2, above=1)
    b.set(3, 2, 1, mc("stonecutter", facing="south"))
    b.set(2, 2, 1, mc("polished_andesite"))
    bed(b, 5, 2, 2, "north")
    chest(b, 4, 2, 1, "south")
    lamp(b, 3, 4, 3)
    # the yard
    for x in range(0, 11):
        for z in range(6, 11):
            if not (z == 10 and x in (0, 10)):
                b.set(x, 0, z, mc(b.pick("gravel", "gravel", "andesite", "stone")) if b.chance(0.85) else mc("coarse_dirt"))
    for z in range(0, 6):
        for x in (7, 8, 9, 10):
            b.set(x, 0, z, mc(b.pick("gravel", "andesite", "coarse_dirt")))
    fence_line(b, 10, 0, 10, 10)
    for z in range(0, 11, 2):
        b.set(10, 1, z, stone(b))
    steps(b, 1, 3, 6)
    # a golem to its waist, a column, a finished snow fox of diorite, raw blocks
    for (x, y, z, s) in ((8, 1, 8, "polished_andesite"), (8, 2, 8, "polished_andesite"), (7, 2, 8, "stone_brick_wall"), (9, 2, 8, "stone_brick_wall"),
                         (6, 1, 8, "smooth_stone_slab"), (8, 1, 4, "smooth_stone"), (8, 2, 4, "chiseled_stone_bricks"),
                         (8, 3, 4, "stone_brick_wall"), (8, 1, 1, "stone"), (9, 1, 1, "stone"), (8, 2, 1, "andesite"), (9, 1, 2, "diorite"),
                         (5, 1, 9, "polished_diorite"), (5, 2, 9, "diorite_wall")):
        b.set(x, y, z, mc(s))
    b.set(8, 3, 8, mc("chiseled_stone_bricks"))
    b.set(7, 1, 4, mc("scaffolding", bottom="false", distance=0, waterlogged="false"))
    b.set(7, 2, 4, mc("scaffolding", bottom="false", distance=0, waterlogged="false"))
    lantern_post(b, 9, 10, 2)
    signboard(b, 0, 3, 6, "east", "mason")
    folk(b, (4, 2, 3))
    return b.done(2)


def post(p, seed=2110):
    """Post station: the sled drives through under the house."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 6)
    masonry(b, 0, 0, 4, 6, 2, 4)
    for x in range(5, 11):
        for z in range(0, 7):
            b.set(x, 0, z, mc(b.pick("gravel", "dirt_path", "cobblestone")))
            b.air(x, 1, z, x, 4, z)
    for z in range(0, 7):
        for y in range(0, 5):
            b.set(10, y, z, stone(b))
    storey(b, 0, 0, 10, 6, 5)
    for z in (0, 6):
        b.set(5, 4, z, mc(p["trim"] + "_stairs", facing="west", half="top"))
        b.set(9, 4, z, mc(p["trim"] + "_stairs", facing="east", half="top"))
    walls(b, 0, 0, 10, 6, 6, 8, posts=((5,), ()))
    roof(b, [("x", 0, 10, 0, 6, 9, "<>"), ("z", 3, 6, 5, 9, 9, ">")])
    sled(b, 6, 1, load="hay")
    b.set(7, 4, 3, mc("lantern", hanging="true"))
    door(b, 2, 2, 6, "south")
    win(b, 0, 3, 3, "west", w=2)
    win(b, 2, 7, 6, "south")
    win(b, 6, 7, 6, "south", w=3)
    win(b, 7, 9, 6, "south", shutters=False, trim=None)
    win(b, 0, 7, 3, "west")
    win(b, 10, 7, 3, "east")
    win(b, 7, 7, 0, "north", w=2)
    stove(b, 3, 1, 2, above=1)
    b.set(1, 2, 1, mc("cartography_table"))
    b.set(2, 2, 1, mc("chiseled_bookshelf", facing="south", slot_0_occupied="true", slot_1_occupied="true", slot_2_occupied="false",
                       slot_3_occupied="true", slot_4_occupied="false", slot_5_occupied="true"))
    lift(b, 1, 2, 5, "north", 4)
    rails(b, 6, (2, 3), (2, 4), (2, 5))
    b.put(3, 4, 3, mc("lantern", hanging="true"))
    bed(b, 9, 6, 2, "north")
    bed(b, 7, 6, 2, "north")
    chest(b, 8, 6, 1, "south")
    table(b, 7, 6, 4, "cloth")
    seat(b, 6, 6, 4, "west")
    seat(b, 8, 6, 4, "east")
    beams(b, (4,), 1, 5, 9, lamps=(0,))
    steps(b, 1, 3, 7)
    path(b, 5, 9, 7, 7)
    flag(b, 4, 7, 7, "south", "red", (("stripe_middle", "white"), ("border", "white")))
    signboard(b, 4, 3, 7, "west", "post")
    folk(b, (3, 2, 4))
    return b.done(2)


def fishery(p, seed=2120):
    """A hut on the shore of a frozen pond with a hole in the ice."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 5)
    walls(b, 0, 0, 6, 5, 2, 4)
    roof(b, [("x", 0, 6, 0, 5, 5, "<>")], pitch="sf")
    door(b, 1, 2, 5, "south")
    win(b, 3, 3, 5, "south", w=2)
    win(b, 6, 3, 2, "east", w=2)
    win(b, 0, 3, 2, "west")
    stove(b, 1, 1, 2)
    bed(b, 5, 2, 2, "north")
    chest(b, 4, 2, 1, "south")
    b.set(3, 2, 1, mc("barrel", facing="up", open="false"))
    table(b, 4, 2, 4, "cloth")
    beams(b, (3,), 1, 4, 5, lamps=(0,))
    # the pond in front, posts of a small pier in it
    for x in range(0, 12):
        for z in range(6, 14):
            d = ((x - 6.5) / 5.6) ** 2 + ((z - 9.8) / 4.0) ** 2
            if d < 1:
                hole = x in (7, 8) and z in (9, 10)
                b.set(x, 0, z, mc("water", level=0) if hole else mc("packed_ice"))
            elif d < 1.5:
                b.set(x, 0, z, mc(b.pick("gravel", "gravel", "coarse_dirt")))
    for (x, z) in ((6, 10), (9, 9)):
        b.set(x, 1, z, mc("lantern", hanging="false"))
    b.set(7, 1, 11, mc(p["wood"] + "_stairs", facing="south"))
    b.mob(4, 1, 10, "boat", Type=p["wood"])
    for z in range(0, 8):  # nets and the catch on the rack beside the hut
        if z < 6:
            b.set(9, 0, z, mc("coarse_dirt"))
    rack(b, 8, 11, 2, ("light_gray", None))
    rack(b, 8, 11, 4, (None, "white"))
    for (x, z) in ((10, 2), (9, 4)):
        b.set(x, 2, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    path(b, 0, 2, 7, 13)
    steps(b, 0, 2, 6)
    b.set(0, 2, 6, AIR)
    signboard(b, 2, 3, 6, "east", "fishery")
    folk(b, (2, 2, 3))
    return b.done(1)


def healer(p, seed=2220):
    """A crooked little house under two pointed hats, herbs drying below the eaves."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 6)
    walls(b, 0, 0, 6, 6, 2, 4)
    base(b, 7, 2, 10, 5)
    walls(b, 7, 2, 10, 5, 2, 3)
    b.air(6, 2, 3, 7, 3, 4)
    leanto(b, 1, 6, 11, 3, "east", 1)
    for x in range(7, 11):
        for z in range(1, 7):
            b.set(x, 4, z, mc(cap(p) + "_slab", type="bottom") if x > 7 else mc(cap(p) + "_slab", type="top"))
    tent(b, 0, 0, 6, 6, 5, steep=3)
    door(b, 3, 2, 6, "south")
    win(b, 1, 3, 6, "south", trim="both")
    win(b, 5, 3, 6, "south", trim="both")
    win(b, 0, 3, 3, "west", trim="both")
    win(b, 10, 3, 3, "east")
    win(b, 4, 3, 0, "north", trim="both")
    for (x, z) in ((2, 7), (4, 7), (-1, 2), (-1, 5), (7, 6), (9, 6)):
        b.free(x, 3, z, mc("hanging_roots", waterlogged="false"))
    pech(b, 1, 1, 2)
    b.set(5, 2, 1, mc("brewing_stand", has_bottle_0="true", has_bottle_1="true", has_bottle_2="false"))
    shelf(b, 4, 5, 4, 1, "south", ("potted_red_mushroom", "potted_brown_mushroom", "potted_azure_bluet"))
    bed(b, 8, 2, 4, "east")
    bed(b, 8, 2, 3, "east")
    chest(b, 1, 2, 5, "east")
    table(b, 5, 2, 4, candles(3))
    seat(b, 5, 2, 5, "south")
    lamp(b, 3, 5, 3)
    rug(b, 3, 3, 4, 5, 2)
    steps(b, 2, 4, 7)
    # herbs under the snow
    for x in range(6, 11):
        for z in range(8, 11):
            rim = x in (6, 10) or z in (8, 10)
            b.set(x, 0, z, mc("podzol"))
            if rim:
                b.set(x, 1, z, mc(p["wood"] + "_trapdoor", facing="south", half="bottom", open="false"))
            else:
                b.set(x, 1, z, mc("sweet_berry_bush", age=3))
    signboard(b, 1, 4, 7, "east", "healer")
    folk(b, (3, 2, 3))
    return b.done(3)


def toys(p, seed=2230):
    """The toy workshop: a window full of presents, lights on every twig."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 7)
    walls(b, 0, 0, 8, 7, 2, 4)
    roof(b, [("x", 0, 8, 0, 7, 5, "<>"), ("z", 3, 9, 2, 6, 5, ">")], pitch="sf")
    b.air(3, 2, 7, 5, 4, 7)
    base(b, 2, 7, 6, 9)
    walls(b, 2, 7, 6, 9, 2, 4)
    b.air(3, 2, 7, 5, 4, 8)
    door(b, 4, 2, 9, "south")
    win(b, 3, 3, 9, "south", shutters=False, trim=None)
    win(b, 5, 3, 9, "south", shutters=False, trim=None)
    win(b, 4, 6, 9, "south", h=2)
    win(b, 7, 3, 7, "south", trim=None, shutters=False)
    win(b, 1, 3, 7, "south", trim=None, shutters=False)
    win(b, 0, 3, 3, "west", w=2)
    win(b, 8, 3, 3, "east", w=2)
    win(b, 4, 3, 0, "north", w=2)
    garland(b, 1, 7, 4, 10)
    pech(b, 1, 1, 2)
    b.set(7, 2, 1, mc("smithing_table"))
    b.set(6, 2, 1, mc("note_block", instrument="harp", note=0, powered="false"))
    chest(b, 5, 2, 1, "south", "living/present")
    for (x, z, c, d) in ((7, 6, "red", "yellow"), (1, 6, "light_blue", "white"), (7, 5, "green", "red")):
        b.set(x, 2, z, mc(c + "_wool"))
        b.set(x, 3, z, mc(d + "_carpet"))
    leaf = mc("spruce_leaves", persistent="true", distance=7)
    b.set(5, 2, 5, mc("spruce_log", axis="y"))
    for (x, y, z) in ((4, 3, 5), (6, 3, 5), (5, 3, 4), (5, 3, 6), (5, 3, 5), (5, 4, 5)):
        b.set(x, y, z, leaf)
    b.set(5, 5, 5, mc("end_rod", facing="up"))
    bed(b, 1, 2, 4, "south")
    bed(b, 7, 2, 3, "north")
    beams(b, (3, 6), 1, 6, 5, lamps=(0, 1))
    steps(b, 3, 5, 10)
    for x in (1, 7):
        small_fir(b, x, 10, 3, lights=True)
    signboard(b, 2, 4, 10, "west", "toys")
    folk(b, (4, 2, 4), child=(4, 2, 7))
    return b.done(4)


def townhall(p, seed=2240):
    """Where the elder sits: stone below, painted wood above, the clock in the turret."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 7)
    masonry(b, 0, 0, 10, 7, 2, 4)
    storey(b, 0, 0, 10, 7, 5)
    walls(b, 0, 0, 10, 7, 6, 8, posts=((3, 7), ()))
    roof(b, [("x", 0, 10, 0, 7, 9, "<>")], pitch="sf")
    # the turret over the door
    masonry(b, 3, 7, 7, 9, 2, 4)
    base(b, 3, 7, 7, 9)
    b.air(4, 2, 7, 6, 4, 8)
    storey(b, 3, 7, 7, 9, 5)
    walls(b, 3, 5, 7, 9, 6, 12)
    b.air(4, 6, 5, 6, 8, 7)
    steeple(b, 3, 5, 7, 9, 13, rise=2)
    for x in range(4, 7):
        for y in range(10, 13):
            b.set(x, y, 9, mc("smooth_quartz"))
    for (x, y) in ((5, 12), (6, 11), (5, 10), (4, 11)):
        b.set(x, y, 10, mc("polished_blackstone_button", face="wall", facing="south", powered="false"))
    b.set(5, 11, 10, mc("lever", face="wall", facing="south", powered="false"))
    door(b, 5, 2, 9, "south")
    win(b, 4, 7, 9, "south", w=3, h=2, trim="both")
    for y in (3, 7):
        win(b, 1, y, 7, "south")
        win(b, 9, y, 7, "south")
        win(b, 0, y, 3, "west", w=2)
        win(b, 10, y, 3, "east", w=2)
        win(b, 2, y, 0, "north")
        win(b, 8, y, 0, "north")
    hearth(b, 4, 6, 0, 2)
    for x in (4, 5, 6):
        table(b, x, 2, 4, "cloth")
        seat(b, x, 2, 3, "north")
        seat(b, x, 2, 5, "south")
    lift(b, 9, 2, 6, "north", 4)
    rails(b, 6, (8, 4), (8, 5), (8, 6))
    chest(b, 1, 2, 1, "south")
    bed(b, 1, 6, 2, "north")
    bed(b, 3, 6, 2, "north")
    chest(b, 2, 6, 1, "south")
    b.set(1, 6, 6, mc("chiseled_bookshelf", facing="north", slot_0_occupied="true", slot_1_occupied="false", slot_2_occupied="true",
                       slot_3_occupied="true", slot_4_occupied="true", slot_5_occupied="false"))
    beams(b, (2, 8), 1, 6, 9, lamps=(0, 1))
    b.put(2, 4, 4, mc("lantern", hanging="true"))
    b.put(8, 4, 2, mc("lantern", hanging="true"))
    steps(b, 4, 6, 10)
    for x in (3, 7):
        b.set(x, 1, 10, mc(p["footing"] + "_wall"))
        b.set(x, 2, 10, mc("lantern", hanging="false"))
    for x in (2, 8):
        flag(b, x, 7, 8, "south", "red" if p["cloth"][0] != "red" else "light_blue")
    folk(b, (5, 2, 2))
    return b.done(5)


# name: (weight, at least this many in villages and towns, builder)
WORKS = {
    "smithy": (3, 1, smithy), "tavern": (3, 1, tavern), "chapel": (2, 0, chapel), "bathhouse": (2, 0, bathhouse), "library": (2, 0, library),
    "bakery": (2, 0, bakery), "sawmill": (2, 0, sawmill), "furrier": (2, 0, furrier), "feltmaker": (2, 0, feltmaker), "smokehouse": (2, 0, smokehouse),
    "mason": (1, 0, mason), "post": (1, 0, post), "fishery": (1, 0, fishery), "healer": (1, 0, healer), "toys": (1, 0, toys),
    "townhall": (1, 0, townhall),
}
