"""Farms, stores and towers of the wooden villages, from the same palettes as the houses. A village has each of them at most once."""
from ruins_datagen import AIR, mc
from structures_kit import hip, sled
from structures_living import (Home, base, bed, chest, cut, deck, door, fence_line, flag, folk, lamp, lantern_post, masonry, path, plaque, roof,
                               steps, stone, storey, stove, tent, walls, whole, win)

NOBODY = "7a9f3c1e-52d4-4b0a-9c55-0f1e6a2b8d10"  # the owner of tame animals: they stay put and defend themselves


def straw(b, x0, z0, x1, z1):
    """Trodden ground of a pen with straw on it."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.get(x, 0, z) is None or b.get(x, 1, z) in (None, AIR):
                b.set(x, 0, z, mc(b.pick("coarse_dirt", "coarse_dirt", "podzol", "hay_block", "rooted_dirt")))


def gates(b, x0, x1, y0, y1, z, width=2):
    """The two halves of a big door, folded back against the wall on both sides of the opening."""
    for y in range(y0, y1 + 1):
        for i in range(1, width + 1):
            for x in (x0 - i, x1 + i):
                b.set(x, y, z, mc(b.p["door"] + "_trapdoor", facing="south", half="bottom" if y % 2 else "top", open="true"))


# ------------------------------------------------------------------ farms
def greenhouse(p, seed=2130):
    """Beds under glass; the wooden room in front keeps the cold out."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 8)
    base(b, 2, 8, 6, 12)
    beam = lambda axis: mc(p["beam"], axis=axis)
    for x in (1, 2, 3, 5, 6, 7):
        crop, grown = {1: ("wheat", 7), 2: ("carrots", 7), 3: ("beetroots", 3), 5: ("potatoes", 7), 6: ("wheat", 7), 7: ("carrots", 7)}[x]
        for z in range(1, 8):
            b.set(x, 0, z, mc("dirt"))
            b.set(x, 1, z, mc("farmland", moisture=7))
            b.set(x, 2, z, mc(crop, age=grown))
    for x in (2, 6):
        b.set(x, 1, 4, mc("water", level=0))
        b.set(x, 2, 4, mc("lily_pad"))
    b.air(1, 3, 1, 7, 7, 7)
    b.air(4, 2, 1, 4, 2, 7)
    for z in range(0, 9):
        frame = z % 4 == 0
        for i in range(-2, 5):  # two rows of wall, then the slope
            y = 4 + i
            for x in (max(i, 0), 8 - max(i, 0)):
                b.set(x, y, z, (p["post"] if i < 0 else beam("z")) if frame or i == 4 else mc("glass"))
        if z in (0, 8):
            for x in range(1, 8):
                for y in range(2, 4 + min(x, 8 - x)):
                    b.set(x, y, z, p["post"] if x == 4 else beam("x") if y == 4 else mc("glass"))
    for z in (2, 6):
        lamp(b, 4, 5, z)
    b.set(4, 5, 4, beam("z"))
    for x in (1, 2, 3, 5, 6, 7):
        b.set(x, 5, 4, AIR)
        b.set(x, 4, 4, beam("x"))
    b.set(4, 4, 4, beam("x"))
    b.set(4, 5, 4, AIR)
    walls(b, 2, 8, 6, 12, 2, 4)
    roof(b, [("z", 9, 12, 2, 6, 5, ">")])
    door(b, 4, 2, 8, "south")
    door(b, 4, 2, 12, "south")
    win(b, 6, 3, 10, "east")
    win(b, 2, 3, 10, "west")
    stove(b, 5, 9, 2, "west")
    b.set(5, 2, 11, mc("composter", level=5))
    bed(b, 3, 2, 10, "north")
    chest(b, 3, 2, 11, "east")
    lamp(b, 4, 5, 10)
    steps(b, 3, 5, 13)
    plaque(b, 5, 4, 13, "south", "greenhouse")
    folk(b, (4, 2, 10))
    return b.done(4)


def barn(p, seed=2150):
    """A gambrel roof full of hay above the cows."""
    b = Home(p, seed)
    base(b, 0, 0, 8, 10, 0)
    straw(b, 1, 1, 7, 9)
    walls(b, 0, 0, 8, 10, 1, 4, posts=((2, 6), (5,)))
    roof(b, [("z", 0, 10, 0, 8, 5, "<>", "s", "ffsh")])
    for x in range(3, 6):
        for y in (1, 2, 3):
            b.set(x, y, 10, AIR)
        b.set(x, 1, 10, mc(p["fence"] + "_fence_gate", facing="south", open="false"))
        b.set(x, 4, 10, mc(p["beam"], axis="x"))
        b.set(x, 0, 10, mc("dirt_path"))
    for x in (2, 6):
        b.fill(x, 1, 10, x, 4, 10, p["post"])
    gates(b, 3, 5, 1, 3, 11)
    for z in (2, 7):
        win(b, 0, 3, z, "west", w=2, shutters=False)
        win(b, 8, 3, z, "east", w=2, shutters=False)
    # the loft over the back half, open to the front
    for x in range(1, 8):
        for z in range(1, 6):
            b.set(x, 5, z, mc(whole(p["wood"])))
    for x in range(1, 8):
        b.set(x, 5, 6, mc(p["beam"], axis="x"))
    for x in range(2, 7):
        for z in range(1, 5):
            for y in range(6, 9 if 3 <= x <= 5 and z < 3 else 7):
                if b.get(x, y, z) == AIR and b.chance(0.8):
                    b.set(x, y, z, mc("hay_block", axis=b.pick("y", "x", "z")))
    for y in range(1, 7):
        b.set(4, y, 7, mc("ladder", facing="south"))
        b.set(4, y, 6, mc(p["beam"], axis="y"))
    b.set(4, 6, 6, AIR)
    b.set(4, 6, 7, AIR)
    for y in (6, 7):
        b.set(4, y, 10, AIR)
        for x in (3, 5):
            b.set(x, y, 11, mc(p["door"] + "_trapdoor", facing="south", half="bottom" if y % 2 else "top", open="true"))
    b.set(4, 6, 9, mc("hay_block", axis="z"))
    b.set(4, 8, 11, mc(p["beam"], axis="z"))
    b.set(4, 7, 11, mc("chain", axis="y"))
    for (x0, x1) in ((1, 3), (5, 7)):  # two pens
        for x in range(x0, x1 + 1):
            b.set(x, 1, 5, mc(p["fence"] + "_fence"))
        b.set((x0 + x1) // 2, 1, 5, mc(p["fence"] + "_fence_gate", facing="south", open="false"))
        for z in range(1, 5):
            b.set(x1 if x0 == 1 else x0, 1, z, mc(p["fence"] + "_fence"))
        b.set(x0 if x0 == 1 else x1, 1, 1, mc("hay_block", axis="y"))
    b.mob(2, 1, 3, "cow")
    b.mob(7, 1, 3, "cow")
    b.mob(6, 1, 2, "cow", Age=-24000)
    b.set(4, 4, 3, mc("lantern", hanging="true"))
    b.set(2, 4, 7, mc("lantern", hanging="true"))
    b.set(2, 5, 7, mc(p["beam"], axis="x"))
    b.set(1, 5, 7, mc(p["beam"], axis="x"))
    for (x, z) in ((1, 9), (1, 8), (7, 9)):
        b.set(x, 1, z, mc("hay_block", axis="y"))
    chest(b, 7, 1, 8, "west")
    path(b, 3, 5, 11, 12)
    return b.done(4, 12)


def sheepfold(p, seed=2160):
    """A pen with an open shelter at its back."""
    b = Home(p, seed)
    straw(b, 1, 0, 9, 8)
    fence_line(b, 0, 9, 10, 9, gate=(5, 9))
    for x in (0, 10):
        fence_line(b, x, 1, x, 8)
    board = p["gable"]
    for x in range(1, 10):
        b.fill(x, 1, 0, x, 2, 0, board)
    for x in (0, 10):
        b.fill(x, 1, 0, x, 2, 0, p["post"])
        b.fill(x, 1, 1, x, 3, 2, board)
        b.fill(x, 1, 3, x, 3, 3, p["post"])
    b.fill(5, 1, 3, 5, 3, 3, p["post"])
    for x in range(0, 11):
        b.set(x, 4, 3, mc(p["beam"], axis="x"))
    for i, z in enumerate(range(4, -2, -1)):
        for x in range(-1, 12):
            y, half = (11 - i) // 2, "top" if (11 - i) % 2 else "bottom"
            b.set(x, y, z, mc(cut(p["trim"] if x in (-1, 11) else p["roof"], "slab"), type=half))
    for x in (2, 8):
        b.set(x, 3, 3, mc("lantern", hanging="true"))
    for (x, z) in ((1, 1), (2, 1), (9, 1), (9, 2)):
        b.set(x, 1, z, mc("hay_block", axis="y"))
    b.set(9, 2, 1, mc("hay_block", axis="x"))
    for (x, side) in ((3, "west"), (4, "east")):  # a rack of hay in the yard
        b.set(x, 1, 6, mc("hay_block", axis="x"))
        b.set(x + (1 if side == "east" else -1), 1, 6, mc(p["wood"] + "_trapdoor", facing=side, half="bottom", open="true"))
    for (x, z, color) in ((3, 3, 0), (7, 2, 7), (7, 6, 0), (2, 7, 12), (6, 4, 14)):
        b.mob(x, 1, z, "sheep", Color=color)
    lantern_post(b, 7, 10)
    path(b, 5, 5, 10, 10)
    return b.done(5, 10)


def coop(p, seed=2170):
    """A henhouse on stilts with a plank to climb."""
    b = Home(p, seed)
    straw(b, 1, 1, 7, 7)
    for x in (0, 8):
        fence_line(b, x, 0, x, 8)
    fence_line(b, 1, 0, 7, 0)
    fence_line(b, 1, 8, 7, 8, gate=(6, 8))
    for x in (1, 5):
        for z in (1, 4):
            b.set(x, 1, z, mc(p["footing"] + "_wall"))
    for x in range(1, 6):
        for z in range(1, 5):
            b.set(x, 2, z, mc(whole(p["wood"])))
    b.walls(1, 1, 5, 4, 3, 4, p["gable"])
    for x in (1, 5):
        for z in (1, 4):
            b.fill(x, 3, z, x, 4, z, p["post"])
    b.air(2, 3, 2, 4, 4, 3)
    roof(b, [("x", 1, 5, 1, 4, 5, "<>")])
    b.set(3, 3, 4, AIR)
    for (z, y, half) in ((5, 2, "bottom"), (6, 1, "top"), (7, 1, "bottom")):
        b.set(3, y, z, mc(p["wood"] + "_slab", type=half))
    b.set(3, 2, 8, mc(p["fence"] + "_fence"))  # the plank ends at the fence: one block higher there keeps the hens in
    b.set(3, 3, 8, mc("lantern", hanging="false"))
    b.set(2, 3, 5, mc("lantern", hanging="true"))
    win(b, 5, 4, 2, "east", shutters=False)
    win(b, 1, 4, 3, "west", shutters=False)
    for x in (2, 4):
        b.set(x, 3, 2, mc("hay_block", axis="y"))
    for (x, z) in ((2, 2), (4, 3)):
        b.set(x, 1, z, mc("hay_block", axis="x"))
    for (x, y, z) in ((3, 3, 3), (5, 1, 6), (6, 1, 4), (1, 1, 6), (7, 1, 2)):
        b.mob(x, y, z, "chicken")
    path(b, 6, 6, 9, 9)
    return b.done(6, 9)


def kennel(p, seed=2180):
    """Sled dogs in front of their boxes, the hut of the musher beside them."""
    b = Home(p, seed)
    base(b, 0, 0, 5, 5, 0)
    walls(b, 0, 0, 5, 5, 1, 3)
    roof(b, [("z", 0, 5, 0, 5, 4, "<>")])
    door(b, 1, 1, 5, "south")
    win(b, 3, 2, 5, "south", w=2)
    win(b, 0, 2, 2, "west", w=2)
    stove(b, 4, 1, 1, "south")
    bed(b, 1, 1, 2, "north")
    chest(b, 2, 1, 1, "south")
    lamp(b, 2, 3, 3)
    plaque(b, 2, 2, 6, "south", "kennel")
    straw(b, 6, 0, 12, 7)
    fence_line(b, 6, 0, 12, 0)
    fence_line(b, 12, 1, 12, 7)
    fence_line(b, 6, 8, 12, 8, gate=(9, 8))
    fence_line(b, 6, 6, 6, 7)
    for (x0, z0) in ((6, 1), (9, 1)):
        for z in (z0, z0 + 1):
            for x in (x0, x0 + 1, x0 + 2):
                b.set(x, 0, z, mc(p["floor"]))
                b.set(x, 1, z, p["gable"] if x != x0 + 1 or z == z0 else AIR)
        roof(b, [("z", z0, z0 + 1, x0, x0 + 2, 2, ">", "", "s")])
        b.set(x0 + 1, 1, z0 + 1, mc(p["cloth"][0] + "_carpet"))
    for (x, z, collar) in ((7, 4, 14), (10, 4, 11), (8, 6, 4), (11, 6, 14)):
        b.mob(x, 1, z, "wolf", Owner=NOBODY, Sitting=1, CollarColor=collar)
    b.set(11, 1, 5, mc("decorated_pot", facing="south"))
    sled(b, 3, 7, load="hay")
    path(b, 1, 1, 6, 10)
    lantern_post(b, 6, 9)
    folk(b, (2, 1, 4))
    return b.done(1, 11)


# ------------------------------------------------------------------ stores and towers
def granary(p, seed=2210):
    """A store on stone feet, wider above than below: neither mice nor drifts get in."""
    b = Home(p, seed)
    for x in (1, 3, 5):
        for z in (1, 3, 5):
            b.set(x, 0, z, stone(b))
            b.set(x, 1, z, mc(p["footing"] + "_wall"))
    storey(b, 1, 1, 5, 5, 2)
    walls(b, 1, 1, 5, 5, 3, 4)
    storey(b, 0, 0, 6, 6, 5)
    walls(b, 0, 0, 6, 6, 6, 7)
    roof(b, [("z", 0, 6, 0, 6, 8, "<>", "hs", "sf")])
    for (x, z) in ((0, 1), (0, 3), (0, 5), (6, 1), (6, 3), (6, 5)):  # brackets under the upper floor
        b.set(x, 4, z, mc(p["trim"] + "_stairs", facing="east" if x == 0 else "west", half="top"))
    for x in (1, 5):
        b.set(x, 4, 6, mc(p["trim"] + "_stairs", facing="north", half="top"))
        b.set(x, 4, 0, mc(p["trim"] + "_stairs", facing="south", half="top"))
    door(b, 3, 3, 5, "south")
    b.set(3, 1, 7, stone(b))
    b.set(3, 2, 6, mc(p["wood"] + "_slab", type="top"))
    b.set(3, 1, 8, mc(p["step"] + "_stairs", facing="north"))
    b.set(3, 2, 7, mc(p["step"] + "_slab", type="bottom"))
    win(b, 3, 7, 6, "south", shutters=True)
    win(b, 3, 7, 0, "north", shutters=False)
    for y in range(3, 6):
        b.set(2, y, 2, mc("ladder", facing="south"))
    b.set(2, 6, 2, AIR)
    for (x, y, z) in ((4, 3, 2), (4, 4, 2), (4, 3, 3), (1, 6, 4), (1, 6, 5), (1, 7, 5), (2, 6, 5), (5, 6, 5), (5, 6, 4), (5, 6, 1), (5, 7, 1), (4, 6, 1)):
        b.set(x, y, z, mc("hay_block", axis=b.pick("x", "y", "z")))
    for (x, y, z) in ((2, 3, 4), (5, 6, 2), (4, 6, 5)):
        b.set(x, y, z, mc("decorated_pot", facing="south"))
    chest(b, 4, 3, 4, "west")
    b.set(3, 4, 3, mc("lantern", hanging="true"))
    lamp(b, 3, 8, 3)
    b.set(4, 3, 6, mc("lantern", hanging="false"))
    b.set(4, 2, 6, mc(p["wood"] + "_slab", type="top"))
    return b.done(3)


def windmill(p, seed=2190):
    """Turns nowhere, seen from everywhere."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 6)
    masonry(b, 0, 0, 6, 6, 2, 5)
    for x in range(-1, 8):
        for z in range(-1, 8):
            if x in (-1, 7) or z in (-1, 7):
                b.set(x, 5, z, mc(p["trim"] + "_slab", type="top"))
    storey(b, 0, 0, 6, 6, 6)
    _shaft(b, 1, 1, 5, 5, 7, 12)
    for x in range(0, 7):  # the round of the miller above the base
        for z in range(0, 7):
            if (x in (0, 6) or z in (0, 6)) and not (z == 6 and 1 < x < 5):
                b.set(x, 7, z, mc(p["fence"] + "_fence"))
    top = hip(b, 1, 1, 5, 5, 13, whole(p["roof"]), cut(p["roof"], "stairs"), cut(p["roof"], "slab"), 9)
    for x in range(0, 7):
        for z in range(0, 7):
            if x in (0, 6) or z in (0, 6):
                b.set(x, 12, z, mc(p["trim"] + "_slab", type="top"))
    b.set(3, top, 3, mc(whole(p["trim"])))
    b.set(3, top + 1, 3, mc("lightning_rod", facing="up"))
    # the wheel: four sails around the axle
    for z in range(3, 8):
        b.set(3, 10, z, mc(p["beam"], axis="z"))
    spar, cloth = mc(p["fence"] + "_fence"), mc("white_wool")
    for i in range(1, 6):
        for (dx, dy, wx, wy) in ((0, 1, 1, 0), (1, 0, 0, -1), (0, -1, -1, 0), (-1, 0, 0, 1)):
            b.set(3 + dx * i, 10 + dy * i, 7, spar)
            if i > 1:
                b.set(3 + dx * i + wx, 10 + dy * i + wy, 7, cloth)
    b.set(3, 10, 8, mc(p["beam"], axis="z"))
    door(b, 3, 2, 6, "south")
    steps(b, 2, 4, 7)
    door(b, 3, 7, 1, "north")
    win(b, 6, 3, 3, "east")
    win(b, 0, 3, 3, "west")
    win(b, 5, 9, 3, "east")
    win(b, 1, 9, 3, "west")
    # the stones below, sacks above
    for y in range(4, 11):
        b.set(3, y, 3, mc("stripped_spruce_log", axis="y"))
    b.set(3, 2, 3, mc("smooth_stone"))
    b.set(3, 3, 3, mc("smooth_stone_slab", type="bottom"))
    b.fill(4, 2, 1, 4, 5, 1, p["post"])
    for y in range(2, 8):
        b.set(4, y, 2, mc("ladder", facing="south"))
    bed(b, 1, 2, 2, "north")
    chest(b, 2, 2, 1, "south")
    b.set(5, 2, 3, mc("furnace", facing="west", lit="true"))
    b.set(5, 2, 4, mc("composter", level=3))
    for (x, y, z) in ((5, 2, 5), (1, 2, 5), (4, 7, 4), (2, 7, 4), (2, 7, 3), (2, 8, 4)):
        b.set(x, y, z, mc(b.pick("hay_block", "white_wool")))
    b.set(2, 5, 4, mc("lantern", hanging="true"))
    b.set(4, 9, 4, mc("lantern", hanging="true"))
    b.set(4, 10, 4, mc("chain", axis="y"))
    b.set(4, 11, 4, mc(p["beam"], axis="x"))
    folk(b, (3, 2, 5))
    return b.done(3, 9)


def _shaft(b, x0, z0, x1, z1, y0, y1):
    """Upright boards between posts for towers: logs lying on one another would look like a chimney here."""
    b.walls(x0, z0, x1, z1, y0, y1, b.p["gable"])
    for x in (x0, x1):
        for z in (z0, z1):
            b.fill(x, y0, z, x, y1, z, b.p["post"])
    b.air(x0 + 1, y0, z0 + 1, x1 - 1, y1, z1 - 1)


def watchtower(p, seed=2200):
    """A fire on a gallery under a pointed roof."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 4)
    masonry(b, 0, 0, 4, 4, 2, 6)
    storey(b, 0, 0, 4, 4, 7)
    _shaft(b, 0, 0, 4, 4, 8, 10)
    deck(b, -1, -1, 5, 5, 11)
    for x in range(0, 5):
        for (z, f) in ((-1, "south"), (5, "north")):
            b.set(x, 10, z, mc(p["trim"] + "_stairs", facing=f, half="top"))
    for z in range(0, 5):
        for (x, f) in ((-1, "east"), (5, "west")):
            b.set(x, 10, z, mc(p["trim"] + "_stairs", facing=f, half="top"))
    for x in (0, 4):
        for z in (0, 4):
            b.fill(x, 12, z, x, 14, z, p["post"])
    tent(b, 0, 0, 4, 4, 15)
    b.air(1, 12, 1, 3, 14, 3)
    b.set(2, 11, 2, stone(b))
    b.set(2, 12, 2, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    for y in range(2, 12):
        b.set(1, y, 1, mc("ladder", facing="south"))
    door(b, 2, 2, 4, "south")
    steps(b, 1, 3, 5)
    for y in (4, 9):
        win(b, 4, y, 2, "east", trim=None, shutters=False)
        win(b, 0, y, 2, "west", trim=None, shutters=False)
    win(b, 2, 9, 4, "south", trim="both", shutters=True)
    bed(b, 3, 2, 2, "north")
    b.set(1, 2, 3, mc("fletching_table"))
    chest(b, 1, 8, 3, "east")
    b.set(3, 8, 1, mc("target"))
    lamp(b, 2, 5, 2)
    lamp(b, 2, 10, 2)
    flag(b, 2, 6, 5, "south", p["cloth"][0])
    for x in (0, 4):
        b.set(x, 2, 5, mc("lantern", hanging="false"))
        b.set(x, 1, 5, stone(b))
    folk(b, (2, 2, 3))
    return b.done(2)


# name: (weight, how many villages and towns have at least, builder)
FARMS = {
    "greenhouse": (3, 1, greenhouse), "barn": (2, 0, barn), "sheepfold": (2, 0, sheepfold), "coop": (1, 0, coop), "kennel": (1, 0, kennel),
    "granary": (2, 0, granary), "windmill": (1, 0, windmill), "watchtower": (2, 0, watchtower),
}
