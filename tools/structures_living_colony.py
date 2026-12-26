"""Workshops of the settlers. They ask only the palette what they are made of, so each of them comes in brick, slate, panels and rust.
Yards, squares and roadside things are in structures_living_engines.py."""
from ruins_datagen import AIR, mc
from structures_living import (Home, base, beams, bed, candles, chest, door, flue, folk, lamp, leanto, lift, path, plaque, porch, roof, rug, seat, signboard,
                               steps, stone, stove, table, walls, whole, win)
from structures_living_coal import bay, ceiling, skylight
from structures_living_nomads import HANGING, dome, entry, ridged, skin
from structures_living_settler import GIRDER, LAMP, mast, vault

COAL = mc("black_concrete_powder")
GLOW = mc("shroomlight")
IE = "immersiveengineering:"


def kitchen(name, **props):
    return mc("farmersdelight:" + name, **props)


def dressed(b, x, y, z, *colors, **more):
    """A stand with winter clothes: cap, jacket, trousers, boots."""
    parts = ("helmet", "chestplate", "leggings", "boots")
    b.mob(x, y, z, "armor_stand", ShowArms=1, NoBasePlate=1, ArmorItems=[
        {"id": "minecraft:leather_" + part, "count": 1, "components": {"minecraft:dyed_color": {"rgb": rgb}}} if rgb else {}
        for part, rgb in reversed(list(zip(parts, colors)))], **more)


def desk(b, x, y, z, name):
    """A workbench of Immersive Engineering at a north wall, two blocks long; it stays away where the mod is missing."""
    for i, slave in enumerate(("false", "true")):
        b.set(x + i, y, z, mc(IE + name, facing="north", multiblockslave=slave))


def snowcat(b, x, z, y=1):
    """A tracked vehicle three wide and five long, its plough looks south."""
    metal = "waxed_cut_copper"
    for zz in range(z, z + 5):
        for xx in (x, x + 2):
            end = {z: "south", z + 4: "north"}.get(zz)
            b.set(xx, y, zz, mc("polished_blackstone_brick_stairs", facing=end, half="top") if end else mc("deepslate_tiles"))
        b.set(x + 1, y, zz, mc("polished_deepslate"))
        for xx in range(x, x + 3):
            b.set(xx, y + 1, zz, mc(metal))
    b.set(x + 1, y + 1, z + 4, mc(metal + "_stairs", facing="north"))
    for xx in (x, x + 2):
        b.set(xx, y + 1, z + 4, LAMP)
        b.fill(xx, y + 2, z + 1, xx, y + 2, z + 3, mc("light_blue_stained_glass"))
        b.set(xx, y + 2, z, mc("iron_trapdoor", facing="north", half="bottom", open="false"))
    b.set(x + 1, y + 2, z + 1, mc(whole("polished_deepslate")))
    b.set(x + 1, y + 2, z + 2, mc("dark_oak_stairs", facing="north"))
    b.set(x + 1, y + 2, z + 3, mc("light_blue_stained_glass"))
    b.fill(x, y + 3, z + 1, x + 2, y + 3, z + 3, mc(metal + "_slab", type="bottom"))
    for xx in range(x, x + 3):
        b.set(xx, y, z + 5, mc("iron_trapdoor", facing="south", half="bottom", open="true"))


def sheave(b, x, y, z):
    """The wheel of a winding tower, five by five in the plane z, its hub at (x, y, z)."""
    trim = b.p["trim"]
    for side, dx in (("east", -1), ("west", 1)):
        for far, dy in ((2, 1), (1, 2)):
            b.set(x + dx * far, y + dy, z, mc(trim + "_stairs", facing=side))
            b.set(x + dx * far, y - dy, z, mc(trim + "_stairs", facing=side, half="top"))
        b.set(x + 2 * dx, y, z, mc(whole(trim)))
        b.set(x + dx, y, z, mc("iron_bars"))
    for dy in (-1, 1):
        b.set(x, y + 2 * dy, z, mc(whole(trim)))
        b.set(x, y + dy, z, mc("iron_bars"))
    b.set(x, y, z, mc(GIRDER, axis="z"))


# ------------------------------------------------------------------ for everybody
def canteen(p, seed=6300):
    """Soup for the whole shift out of one pot."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 8)
    walls(b, 0, 0, 10, 8, 2, 4)
    roof(b, [("x", 0, 10, 0, 8, 5, "<>")], pitch="sh")
    door(b, 5, 2, 8, "south")
    for x in (2, 7):
        win(b, x, 3, 8, "south", 2, shutters=False)
    win(b, 6, 3, 0, "north", 2)
    win(b, 0, 3, 5, "west", 2)
    win(b, 10, 3, 5, "east", 2)
    steps(b, 4, 6, 9)
    # the kitchen, the counter in front of it
    b.set(1, 2, 1, kitchen("spruce_cabinet", facing="south", open="false"))
    b.set(2, 2, 1, mc("smoker", facing="south", lit="true"))
    b.set(3, 2, 1, kitchen("stove", facing="south", lit="true"))
    b.set(3, 3, 1, kitchen("cooking_pot", facing="south", support="none"))
    b.set(4, 2, 1, kitchen("spruce_cabinet", facing="south", open="false"))
    b.set(4, 3, 1, kitchen("cutting_board", facing="south"))
    b.set(5, 2, 1, kitchen("beetroot_crate"))
    b.set(6, 2, 1, kitchen("potato_crate"))
    b.set(7, 2, 1, kitchen("cabbage_crate"))
    chest(b, 8, 2, 1, "south")
    flue(b, 2, 1, 3, 3)
    goods = (None, mc("cake", bites=2), None, candles(2), None, mc("potted_fern"), None)
    for x, thing in zip(range(1, 8), goods):
        b.set(x, 2, 3, mc(p["wood"] + "_stairs", facing="north", half="top"))
        if thing:
            b.set(x, 3, 3, thing)
    for x in (2, 3, 7, 8):
        table(b, x, 2, 6, candles(1) if x % 5 == 2 else None)
        seat(b, x, 2, 5, "north")
        seat(b, x, 2, 7, "south")
    bed(b, 9, 2, 2, "north")
    beams(b, (3, 7), 1, 7, 5, lamps=(0, 1))
    signboard(b, 0, 3, 9, "east", "canteen")
    plaque(b, 6, 3, 9, "south", "menu")
    folk(b, (4, 2, 2), (5, 2, 5))
    return b.done(5)


def glasshouse(p, seed=6310):
    """Beds under a vault of glass: summer, nine blocks wide."""
    b, c, widths = Home(p, seed), 4, (4, 4, 4, 3, 2)

    def pane(x, y, z):
        edge = y == 5 or abs(x - c) == widths[y - 1]
        if edge and z in (0, 5, 10):
            return mc(GIRDER, axis="y" if y < 4 else "x")
        if y == 1:
            return stone(b)
        return mc(GIRDER, axis="z") if y == 5 and x == c else mc("light_blue_stained_glass" if y > 3 else "glass")
    for x in range(1, 8):
        for z in range(1, 10):
            b.set(x, 0, z, stone(b))
    skin(b, ridged(c, 0, 10, widths), soot=0, over=pane)
    for x, crop, age in ((1, "wheat", 7), (2, "carrots", 7), (3, "beetroots", 3), (5, "potatoes", 7), (6, "wheat", 7), (7, "carrots", 7)):
        for z in range(4, 10):
            b.set(x, 0, z, mc("farmland", moisture=7))
            b.set(x, 1, z, mc(crop, age=age))
    for x in (2, 6):
        b.set(x, 0, 7, mc("water", level=0))
        b.set(x, 1, 7, mc("lily_pad"))
    entry(b, c, 10, 1)
    b.set(c, 4, 10, LAMP)
    for z in (3, 7):
        b.set(c, 4, z, LAMP)
    stove(b, c, 1, 1)
    bed(b, 2, 1, 2, "north")
    chest(b, 6, 1, 1, "south")
    b.set(7, 1, 3, mc("composter", level=5))
    b.set(1, 1, 3, mc("hay_block", axis="y"))
    path(b, 3, 5, 11, 11)
    plaque(b, 6, 2, 11, "south", "greenhouse")
    folk(b, (c, 1, 8))
    return b.done(c)


def infirmary(p, seed=6340):
    """For frostbite, coughs and fingers that came too close to a saw."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 10)
    walls(b, 0, 0, 8, 10, 2, 4, ((), (5,)))
    roof(b, [("z", 0, 10, 0, 8, 5, "<>")])
    for dx in (-1, 0, 1):
        for y in (5, 6, 7):
            b.set(4 + dx, y, 10, mc("white_concrete" if not dx or y == 6 else "green_concrete"))
    door(b, 4, 2, 10, "south")
    for x in (2, 6):
        win(b, x, 3, 10, "south", shutters=False)
    for z in (2, 4, 6, 8):
        win(b, 0, 3, z, "west", shutters=False)
        win(b, 8, 3, z, "east", shutters=False)
    steps(b, 3, 5, 11)
    b.set(2, 2, 1, mc("brewing_stand", has_bottle_0="true", has_bottle_1="false", has_bottle_2="true"))
    chest(b, 3, 2, 1, "south")
    stove(b, 5, 1)
    b.set(6, 2, 1, mc("bookshelf"))
    b.put(6, 3, 1, mc("potted_azure_bluet"))
    for z in (3, 5, 7):
        bed(b, 2, 2, z, "west", "white")
        bed(b, 6, 2, z, "east", "white")
        if z > 3:
            for x in (1, 7):
                b.set(x, 2, z - 1, mc(whole(p["wood"])))
                b.put(x, 3, z - 1, candles(1) if x == 1 else mc("potted_fern"))
    rug(b, 3, 4, 5, 8, 2, ("light_gray", "white"))
    lamp(b, 4, 5, 3)
    lamp(b, 4, 5, 7)
    plaque(b, 5, 4, 11, "south", "infirmary")
    folk(b, (4, 2, 2), (4, 2, 6))
    return b.done(4)


def school(p, seed=6360):
    """Two rows of benches, a blackboard, and everybody wants the seat by the stove."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 7)
    walls(b, 0, 0, 10, 7, 2, 5)
    roof(b, [("x", 0, 10, 0, 7, 6, "<>"), porch(b, 8, 8, 1)])
    door(b, 8, 2, 7, "south")
    for x in (2, 4):
        win(b, x, 3, 7, "south", h=2, shutters=False)
    for x in (3, 6):
        win(b, x, 3, 0, "north", w=2, h=2, shutters=False)
    win(b, 10, 3, 3, "east", w=2, h=2)
    for z in range(2, 6):
        b.set(1, 2, z, mc(whole(p["wood"])))
        for y in (3, 4):
            b.set(1, y, z, mc("black_concrete"))
    b.set(3, 2, 4, mc("lectern", facing="west", has_book="false", powered="false"))
    stove(b, 2, 1)
    b.set(1, 2, 1, mc("bookshelf"))
    b.put(1, 3, 1, mc("decorated_pot", facing="south"))
    chest(b, 3, 2, 1, "south")
    for x in (5, 7):
        for z in (2, 3, 5):
            b.set(x, 2, z, mc(p["wood"] + "_slab", type="top"))
            seat(b, x + 1, 2, z, "east")
    b.put(5, 3, 3, candles(1))
    bed(b, 9, 2, 2, "north")
    for x in (4, 7):
        lamp(b, x, 5, 4)
    signboard(b, 6, 3, 8, "east", "school")
    folk(b, (2, 2, 4), child=(4, 2, 4))
    return b.done(8)


# ------------------------------------------------------------------ metal
def foundry(p, seed=6320):
    """Scrap goes in at the top, metal runs out at the bottom."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 10)
    walls(b, 0, 0, 8, 10, 2, 5, ((), (5,)))
    roof(b, [("z", 0, 10, 0, 8, 6, "<>")])
    skylight(b, 4, 4, 9, 9)
    # the shaft furnace is its own chimney
    b.fill(3, 1, 1, 5, 14, 3, mc(p["stove"]))
    for y in (5, 13):
        b.fill(3, y, 1, 5, y, 3, mc(whole(p["roof"])))
    b.fill(4, 2, 2, 4, 3, 2, GLOW)
    b.fill(4, 2, 3, 4, 3, 3, mc("iron_bars"))
    b.set(4, 14, 2, mc("campfire", lit="true", signal_fire="true", facing="south", waterlogged="false"))
    for z in range(4, 8):
        b.set(4, 0, z, GLOW)
        b.set(4, 1, z, mc("orange_stained_glass"))
    b.set(2, 2, 1, mc("blast_furnace", facing="south", lit="true"))
    b.set(1, 2, 1, mc("dropper", facing="south"))
    chest(b, 6, 2, 1, "south", "living/smithy")
    b.fill(7, 2, 1, 7, 3, 1, COAL)
    b.set(7, 2, 2, COAL)
    for x in (3, 5):
        for z in (6, 7):
            b.set(x, 2, z, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    b.fill(1, 5, 6, 7, 5, 6, mc(GIRDER, axis="x"))
    b.set(4, 4, 6, mc("chain", axis="y"))
    for x in (2, 6):
        b.set(x, 4, 6, HANGING)
    door(b, 4, 2, 10, "south")
    for x in (2, 6):
        win(b, x, 3, 10, "south", h=2, shutters=False)
    for z in (2, 7):
        win(b, 0, 3, z, "west", w=2, h=2, shutters=False)
        win(b, 8, 3, z, "east", w=2, h=2, shutters=False)
    win(b, 3, 7, 10, "south", 3, 2, trim="both", shutters=False)
    bed(b, 1, 2, 8, "south")
    table(b, 7, 2, 8, "cloth")
    seat(b, 7, 2, 9, "south")
    steps(b, 3, 5, 11)
    signboard(b, 1, 4, 11, "east", "foundry")
    folk(b, (2, 2, 4))
    return b.done(4)


def workshop(p, seed=6330):
    """Under a roof like the teeth of a saw, so that light falls on every bench."""
    b, trim = Home(p, seed), p["trim"]
    base(b, 0, 0, 11, 8)
    walls(b, 0, 0, 11, 8, 2, 4, ((3, 7), (4,)))
    for z in range(-1, 10):
        out, end = z in (-1, 9), z in (0, 8)
        for x in range(12):
            k = x % 4
            if k < 3:
                b.set(x, 5 + k, z, mc((trim if out else p["roof"]) + "_stairs", facing="east"))
            else:
                b.set(x, 7, z, mc(trim + "_slab", type="top") if out else mc(whole(trim)))
            for y in range(5, min(5 + k, 7)):
                if not out:
                    b.set(x, y, z, (p["post"] if end else mc(p.get("pane", "glass_pane"))) if k == 3 else p["gable"] if end else AIR)
        b.set(-1, 4, z, mc(trim + "_slab", type="top"))
        if 0 < z < 8:
            for x in (3, 7):
                b.set(x, 4, z, mc(p["beam"], axis="z"))
    door(b, 5, 2, 8, "south")
    win(b, 1, 3, 8, "south", 2, shutters=False)
    win(b, 8, 3, 8, "south", 3, shutters=False)
    win(b, 11, 3, 2, "east", shutters=False)
    win(b, 11, 3, 6, "east", shutters=False)
    win(b, 0, 3, 2, "west", 2)
    win(b, 0, 3, 6, "west")
    steps(b, 4, 6, 9)
    b.set(1, 2, 1, mc("smithing_table"))
    chest(b, 2, 2, 1, "south", "living/smithy")
    for x, thing in ((3, mc("dropper", facing="south")), (4, mc("observer", facing="south", powered="false")), (5, mc(IE + "craftingtable", facing="north")),
                     (6, mc("observer", facing="south", powered="false")), (7, mc("dispenser", facing="south"))):
        b.set(x, 2, 1, thing)
    for x in (4, 6):
        b.set(x, 3, 1, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    stove(b, 9, 1)
    bed(b, 10, 2, 2, "north")
    # an engine on the bench, the hoist above it
    for x in (5, 6):
        b.set(x, 2, 4, mc("polished_deepslate_slab", type="top"))
    b.set(5, 3, 4, mc("piston", facing="up", extended="false"))
    b.set(6, 3, 4, mc("waxed_cut_copper_stairs", facing="west"))
    b.set(7, 3, 4, mc("chain", axis="y"))
    table(b, 10, 2, 5, "cloth")
    seat(b, 10, 2, 6, "south")
    lamp(b, 2, 4, 5)
    lamp(b, 9, 4, 4)
    signboard(b, 3, 3, 9, "east", "workshop")
    folk(b, (2, 2, 3))
    return b.done(5)


def garage(p, seed=6370):
    """The machine sleeps in the middle, its driver right beside it."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 12):
            b.set(x, 0, z, stone(b))
    vault(b, 0, 8, 0, 11, (0,))
    snowcat(b, 3, 5)
    stove(b, 4, 1, 1)
    b.set(1, 1, 3, mc(IE + "turntable", facing="up"))
    chest(b, 2, 1, 1, "south")
    b.set(5, 1, 1, mc("dropper", facing="south"))
    b.set(5, 2, 1, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    bed(b, 7, 1, 2, "north")
    for z in (6, 8):
        b.put(7, 1, z, mc("chiseled_copper"))
    win(b, 4, 3, 0, "north", trim=None, shutters=False)
    lamp(b, 4, 4, 3)
    lamp(b, 4, 4, 10)
    plaque(b, 0, 2, 12, "south", "garage")
    path(b, 3, 5, 12, 13)
    folk(b, (2, 1, 4))
    return b.done(4)


def armory(p, seed=6420):
    """A shop with a false front, as if there were a main street, and a range beside it."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 7)
    walls(b, 0, 0, 6, 7, 2, 4)
    roof(b, [("z", 0, 6, 0, 6, 5, "<")], eave="h", pitch="h")
    # the front pretends to have another floor
    b.fill(0, 5, 7, 6, 6, 7, p["board"])
    b.fill(1, 7, 7, 5, 7, 7, p["board"])
    for x in range(0, 7):
        b.set(x, 8 if 0 < x < 6 else 7, 7, mc(p["trim"] + "_slab", type="bottom"))
    b.set(3, 6, 7, mc("target", power=0))
    plaque(b, 3, 5, 8, "south", "armory")
    for x in range(0, 7):
        for z in (8, 9):
            b.set(x, 0, z, stone(b))
            b.set(x, 1, z, mc(p["floor"]))
    leanto(b, 0, 6, 8, 4, "south", 2)
    for x, xx in ((0, 1), (6, 5)):
        b.fill(x, 2, 9, x, 3, 9, mc(p["fence"] + "_fence"))
        b.set(x, 2, 8, mc(p["fence"] + "_fence"))
        b.set(xx, 2, 9, mc(p["fence"] + "_fence"))
        b.set(xx, 3, 9, HANGING)
    seat(b, 1, 2, 8, "north")
    door(b, 3, 2, 7, "south")
    for x in (1, 5):
        win(b, x, 3, 7, "south", trim=None, shutters=False)
    win(b, 0, 3, 3, "west", w=2)
    win(b, 6, 3, 3, "east")
    steps(b, 2, 4, 10)
    desk(b, 2, 2, 1, "workbench")
    chest(b, 1, 2, 1, "south", "living/smithy")
    stove(b, 5, 1)
    b.set(1, 2, 3, mc("fletching_table"))
    dressed(b, 1, 2, 6, 0x3B2A20, 0x2F4A6B, 0x5A5F66, 0x3B2A20, HandItems=[{"id": "minecraft:crossbow", "count": 1}, {}])
    bed(b, 5, 2, 4, "south")
    b.put(5, 2, 6, mc("decorated_pot", facing="north"))
    lamp(b, 3, 4, 4)
    # the range: targets before a wall of logs, and one who has been shot often
    b.fill(9, 1, 0, 11, 3, 0, mc("stripped_spruce_log", axis="x"))
    for x, y in ((9, 2), (10, 3), (11, 2)):
        b.fill(x, 1, 1, x, y - 1, 1, mc("hay_block", axis="x"))
        b.set(x, y, 1, mc("target", power=0))
    b.mob(10, 1, 4, "armor_stand", ShowArms=1, ArmorItems=[{}, {}, {"id": "minecraft:leather_chestplate", "count": 1}, {"id": "minecraft:carved_pumpkin", "count": 1}])
    for x in (9, 11):
        for z in (8, 10):
            b.fill(x, 1, z, x, 3, z, mc(p["fence"] + "_fence"))
    b.set(10, 1, 8, mc(p["wood"] + "_slab", type="top"))
    b.set(10, 2, 8, mc("lantern", hanging="false"))
    roof(b, [("x", 9, 11, 8, 10, 4, "")], lining=False)
    plaque(b, 7, 2, 6, "east", "range")
    path(b, 9, 11, 2, 7, 0.6)
    path(b, 9, 11, 9, 11)
    path(b, 2, 8, 11, 11)
    folk(b, (3, 2, 3))
    return b.done(3)


def mine(p, seed=6380):
    """The wheel over the shaft, the winch in the hut beside it."""
    b = Home(p, seed)
    for x in range(1, 6):
        for z in range(1, 6):
            rim = x in (1, 5) or z in (1, 5)
            b.set(x, 0, z, stone(b) if rim else mc("black_concrete"))
            if rim:
                b.set(x, 1, z, stone(b))
    for x in (1, 5):
        for z in (1, 5):
            b.fill(x, 2, z, x, 8, z, mc(GIRDER, axis="y"))
    for y in (5, 8):
        for i in (2, 3, 4):
            for z in (1, 5):
                b.set(i, y, z, mc(GIRDER, axis="x"))
            for x in (1, 5):
                b.set(x, y, i, mc(GIRDER, axis="z"))
    for z in (2, 4):
        for x in (2, 3, 4):
            b.set(x, 8, z, mc(p["trim"] + "_slab", type="top"))
        b.fill(3, 9, z, 3, 11, z, mc(p["footing"] + "_wall"))
    sheave(b, 3, 11, 3)
    b.fill(3, 2, 3, 3, 8, 3, mc("chain", axis="y"))
    b.fill(2, 1, 2, 4, 1, 4, mc("iron_bars"))
    # the hut of the winch, a strut leans on it
    base(b, 7, 1, 11, 7, 0)
    walls(b, 7, 1, 11, 7, 1, 3)
    roof(b, [("z", 1, 7, 7, 11, 4, "<>")])
    for i, x in enumerate((6, 7, 8)):
        b.set(x, 8 - i, 3, mc(p["trim"] + "_stairs", facing="west"))
        b.set(x, 7 - i, 3, mc(p["trim"] + "_stairs", facing="east", half="top"))
    door(b, 9, 1, 7, "south")
    win(b, 11, 2, 3, "east", 2)
    win(b, 9, 2, 1, "north")
    b.set(8, 1, 2, mc("stonecutter", facing="south"))
    stove(b, 9, 2, 1)
    bed(b, 10, 1, 3, "north")
    chest(b, 10, 1, 6, "west")
    lamp(b, 9, 3, 5)
    # what comes up: rails, a full cart, the heap
    for z in range(6, 10):
        b.set(3, 0, z, mc("gravel"))
        b.set(3, 1, z, mc("rail", shape="north_south", waterlogged="false"))
    b.mob(3, 1, 8, "minecart", CustomDisplayTile=1, DisplayOffset=6, DisplayState={"Name": "minecraft:black_concrete_powder"})
    for x, z, h in ((0, 7, 2), (0, 8, 1), (1, 7, 1), (-1, 7, 1), (0, 6, 1), (1, 8, 1)):
        b.set(x, 0, z, COAL)
        b.fill(x, 1, z, x, h, z, COAL)
    path(b, 4, 9, 8, 9)
    signboard(b, 7, 2, 8, "east", "mine")
    folk(b, (9, 1, 4))
    return b.done(9, 9)


# ------------------------------------------------------------------ quiet work
def radio(p, seed=6350):
    """Calls every evening. So far nobody has answered."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 6)
    walls(b, 0, 0, 6, 6, 2, 4)
    for x in range(-1, 8):
        for z in range(-1, 8):
            rim = x in (-1, 7) or z in (-1, 7)
            b.set(x, 5, z, mc(p["trim"] + "_slab", type="top") if rim else mc(p["sheet"][0]))
            if not rim and (x in (0, 6) or z in (0, 6)):
                b.set(x, 6, z, mc(p["step"] + "_slab", type="bottom"))
    # the dish, an aerial beside the hut
    b.fill(3, 6, 3, 3, 7, 3, mc(GIRDER, axis="y"))
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            far = max(abs(dx), abs(dz))
            if far < 2:
                b.set(3 + dx, 8, 3 + dz, mc("smooth_quartz_slab", type="top"))
            elif abs(dx) + abs(dz) < 4:
                b.set(3 + dx, 9, 3 + dz, mc("smooth_quartz_stairs", facing="west" if dx == -2 else "east" if dx == 2 else "north" if dz < 0 else "south"))
    b.set(3, 9, 3, mc("end_rod", facing="up"))
    for y in range(1, 11):
        for x in (9, 10, 11):
            for z in (2, 3, 4):
                if (x != 10 and z != 3) or y in (4, 7, 10):
                    b.set(x, y, z, mc("iron_bars"))
    for x in (9, 11):
        for z in (2, 4):
            b.set(x, 0, z, stone(b))
    mast(b, 10, 11, 3, 5)
    b.set(10, 13, 3, LAMP)
    door(b, 3, 2, 6, "south")
    for x in (1, 5):
        win(b, x, 3, 6, "south", shutters=False)
    win(b, 0, 3, 3, "west")
    win(b, 6, 3, 3, "east")
    steps(b, 2, 4, 7)
    b.set(1, 2, 1, mc("observer", facing="south", powered="false"))
    b.set(1, 3, 1, mc("daylight_detector", inverted="false", power=0))
    desk(b, 2, 2, 1, "circuit_table")
    b.set(4, 2, 1, mc("dispenser", facing="south"))
    b.set(4, 3, 1, mc("comparator", facing="south", mode="compare", powered="true"))
    stove(b, 5, 1)
    chest(b, 1, 2, 2, "east")
    bed(b, 5, 2, 4, "south")
    table(b, 1, 2, 4, candles(2))
    seat(b, 1, 2, 5, "south")
    rug(b, 2, 3, 3, 4, 2)
    lamp(b, 3, 4, 3)
    plaque(b, 3, 4, 7, "south", "radio")
    folk(b, (3, 2, 2))
    return b.done(3)


def tailor(p, seed=6400):
    """Winter clothes in the window, the workshop behind it, the bed upstairs."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 8)
    walls(b, 0, 0, 6, 8, 2, 4)
    roof(b, [("z", 0, 8, 0, 6, 5, "<>")], pitch="sf")
    ceiling(b, 1, 1, 5, 7, 5)
    door(b, 5, 2, 8, "south", "right")
    bay(b, 1, 3, 9, 2)
    dressed(b, 2, 3, 8, 0x6B4A2F, 0x2F4A6B, 0x5A5F66, 0x3B2A20)
    win(b, 3, 6, 8, "south", h=2)
    win(b, 0, 3, 5, "west", w=2)
    win(b, 6, 3, 1, "east", w=2)
    win(b, 3, 6, 0, "north")
    steps(b, 4, 6, 9)
    b.set(1, 2, 1, mc("loom", facing="south"))
    b.set(5, 2, 1, mc(IE + "shader_banner", rotation=0), {"id": IE + "shaderbanner", "shader": {"IE:Shader": IE + "rosequartz", "IE:ShaderType": IE + "banner"}})
    stove(b, 3, 1)
    chest(b, 2, 2, 1, "south")
    for z, colors in ((3, ("yellow", "blue")), (4, ("gray", "white")), (5, ("orange", None)), (6, ("brown", "red"))):
        for y, color in enumerate(colors):
            if color:
                b.set(1, 2 + y, z, mc(color + "_wool"))
    for z, thing in ((4, mc("white_carpet")), (5, candles(1))):
        b.set(3, 2, z, mc(p["wood"] + "_slab", type="top"))
        b.set(3, 3, z, thing)
    lift(b, 4, 2, 6, "north", 4)
    bed(b, 2, 6, 5, "south")
    b.put(2, 6, 2, mc("decorated_pot", facing="south"))
    lamp(b, 3, 4, 2)
    lamp(b, 3, 7, 4)
    signboard(b, 0, 3, 9, "east", "tailor")
    folk(b, (2, 2, 3))
    return b.done(5)


def observatory(p, seed=6410):
    """The sky is clearer than ever. That is the only good thing about it."""
    b, c = Home(p, seed), 4
    b.vcyl(c, c, 1, 5, 4, lambda y: stone(b) if y == 1 else mc(whole(p["trim"])) if y == 5 else p["board"])
    for x in range(9):
        for z in range(9):
            if b.get(x, 1, z) is not None:
                b.set(x, 0, z, mc(p["floor"]) if b.get(x, 1, z) == AIR else stone(b))
    plate = mc(whole(p["roof"]))
    top = skin(b, dome(c, c, 4.4, 5, 6), soot=0, over=lambda x, y, z: mc("black_stained_glass") if x == c and z >= c else plate)
    # the telescope climbs out of the slit
    for i in range(5):
        y, z = 6 + i, 4 + i
        b.set(c, y, z, mc("waxed_exposed_cut_copper"))
        b.set(c, y, z + 1, mc("waxed_exposed_cut_copper_stairs", facing="north", half="top"))
        b.set(c, y + 1, z, mc("waxed_exposed_cut_copper_stairs", facing="south"))
    b.set(c, 11, 9, mc("light_blue_stained_glass"))
    entry(b, c, c + 4)
    for x, side in ((0, "west"), (8, "east")):
        win(b, x, 3, c, side, trim=None, shutters=False)
    b.set(2, 1, 2, mc("cartography_table"))
    stove(b, c, 1, 1)
    b.set(6, 1, 2, mc("bookshelf"))
    b.put(6, 2, 2, mc("bookshelf"))
    chest(b, 5, 1, 2, "south")
    bed(b, 6, 1, 5, "north")
    table(b, 2, 1, 5, candles(2))
    seat(b, 2, 1, 6, "south")
    for x in (2, 6):
        lamp(b, x, 5, c)
    path(b, c - 1, c + 1, 9, 10)
    signboard(b, 2, 3, 8, "east", "stars")
    folk(b, (3, 1, 4))
    return b.done(c, 10)


WORKS = {  # weight, how many at least in villages and towns, builder
    "canteen": (3, 1, canteen), "glasshouse": (3, 1, glasshouse), "foundry": (3, 1, foundry), "workshop": (2, 0, workshop),
    "infirmary": (2, 0, infirmary), "radio": (2, 0, radio), "tailor": (2, 0, tailor), "garage": (2, 0, garage), "mine": (2, 0, mine),
    "armory": (2, 0, armory),
    "school": (1, 0, school), "observatory": (1, 0, observatory),
}
