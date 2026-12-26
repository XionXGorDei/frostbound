"""What holds a living winter village together: streets, their ends and the small things along the road. Streets follow the
terrain column by column, so only things one block wide may stand on them; everything else is a rigid piece of its own."""
from ruins_datagen import mc
from structures_kit import F, jigsaw, sled
from structures_living import VOID, Home, candles, cap, firewood, lantern_post, plaque, small_fir, snowman, stone, whole

ROAD = ["dirt_path"] * 14 + ["gravel", "coarse_dirt"]  # snow does not settle on trodden paths
STREETS, LOTS, ROADSIDE = F("living/streets"), F("living/lots"), F("living/roadside")  # aliases, see structures_living_datagen.py


def trodden(b, x, z, keep=1.0):
    if b.get(x, 0, z) is None and b.chance(keep):
        b.set(x, 0, z, mc(b.rng.choice(ROAD)))


# ------------------------------------------------------------------ streets
def street(p, seed, length, lots, lamps=(), things=(), wind=0, exits="e"):
    """A road along x. `lots`, `lamps` and `things` are (x, side); `wind` shifts the far end sideways, `exits` names the ends other streets
    may grow from: e the far one, n and s the sides of the far end."""
    b = Home(p, seed)
    start = 2 + max(0, -wind)
    last = 4 + abs(wind)
    for x in range(length):
        z = start + round(wind * x / (length - 1))
        for dz in (-1, 0, 1):
            trodden(b, x, z + dz, 1.0 if dz == 0 else 0.96)
    row = {"north": 0, "south": last}
    jigsaw(b, 0, 1, start, "west", F("street"), F("square"), "minecraft:empty", VOID)
    if "e" in exits:
        jigsaw(b, length - 1, 1, start + wind, "east", F("square"), F("street"), STREETS, VOID, priority=2)
    for a, side in (("n", "north"), ("s", "south")):
        if a in exits:
            for zz in range(min(row[side], start + wind), max(row[side], start + wind) + 1):
                for dx in (-1, 0, 1):
                    trodden(b, length - 2 + dx, zz, 0.9)
            jigsaw(b, length - 2, 1, row[side], side, F("square"), F("street"), STREETS, VOID, priority=2)
    for x, side in lots:
        for zz in range(min(row[side], start), max(row[side], start) + 1):
            trodden(b, x, zz)
        jigsaw(b, x, 1, row[side], side, F("lot"), F("building_entrance"), LOTS, VOID, priority=1)
    for x, side in lamps:
        lantern_post(b, x, row[side], 3)
    for x, side in things:
        jigsaw(b, x, 1, row[side], side, F("roadside_spot"), F("roadside"), ROADSIDE, VOID)
    return b.done()


def corner(p, seed, left):
    """The road turns; two lots on the outside of the bend."""
    b = Home(p, seed)
    for i in range(9):
        for d in (-1, 0, 1):
            if i <= 6:
                trodden(b, i, 6 + d, 0.9)
                trodden(b, 6 + d, i, 0.9)
    trodden(b, 3, 8)
    trodden(b, 8, 3)
    jigsaw(b, 0, 1, 6, "west", F("street"), F("square"), "minecraft:empty", VOID)
    jigsaw(b, 6, 1, 0, "north", F("square"), F("street"), STREETS, VOID, priority=2)
    jigsaw(b, 3, 1, 8, "south", F("lot"), F("building_entrance"), LOTS, VOID, priority=1)
    jigsaw(b, 8, 1, 3, "east", F("lot"), F("building_entrance"), LOTS, VOID, priority=1)
    jigsaw(b, 8, 1, 8, "south", F("roadside_spot"), F("roadside"), ROADSIDE, VOID)
    lantern_post(b, 3, 3, 3)
    return b.done() if left else flipped(b).done()


def flipped(b):
    """Swaps north and south."""
    return b.turned().mirrored().turned()


STREET = {
    # name: (weight, builder)
    "long": (4, lambda p: street(p, 1700, 27, [(7, "north"), (20, "north"), (7, "south"), (20, "south")], [(13, "north"), (25, "south")],
                                 [(1, "north"), (13, "south"), (14, "south"), (26, "north")])),
    "bend_left": (2, lambda p: street(p, 1701, 25, [(11, "north"), (6, "south"), (19, "south")], [(3, "north"), (13, "south")],
                                      [(5, "north"), (23, "north"), (12, "south")], -5)),
    "bend_right": (2, lambda p: street(p, 1702, 25, [(6, "north"), (19, "north"), (11, "south")], [(3, "south"), (13, "north")],
                                       [(5, "south"), (23, "south"), (12, "north")], 5)),
    "short": (1, lambda p: street(p, 1703, 15, [(7, "north"), (7, "south")], [(14, "north")], [(1, "south"), (14, "south")])),
    "fork": (2, lambda p: street(p, 1704, 21, [(7, "north"), (7, "south")], [(14, "south")], [(1, "north"), (14, "north")], 0, "ns")),
    "cross": (1, lambda p: street(p, 1705, 21, [(7, "north"), (7, "south")], [(14, "north")], [(1, "south"), (14, "south")], 0, "nes")),
    "corner_left": (1, lambda p: corner(p, 1706, True)),
    "corner_right": (1, lambda p: corner(p, 1707, False)),
}


# ------------------------------------------------------------------ street ends: terrain-matching ones and rigid ones
def faded(p, seed):
    """The road runs out into the snow; more may stand beside it."""
    b = Home(p, seed)
    for x in range(9):
        for dz in (-1, 0, 1):
            trodden(b, x, 2 + dz, (1.0 - x / 10) * (1 if dz == 0 else 0.8))
    jigsaw(b, 0, 1, 2, "west", F("street"), F("square"), "minecraft:empty", VOID)
    return b


def end_posts(p):
    b = faded(p, 1714)
    for z in (0, 4):
        lantern_post(b, 3, z, 3)
    return b.done()


def end_braziers(p):
    b = faded(p, 1711)
    for z in (0, 4):
        b.set(4, 1, z, stone(b))
        b.set(4, 2, z, mc(p["footing"] + "_wall"))
        b.set(4, 3, z, mc("campfire", lit="true", signal_fire="false", facing="north", waterlogged="false"))
    return b.done()


def end_gate(p):
    """The village gate: log posts under a small roof, a lantern in the passage."""
    b = Home(p, 1712)
    for x in range(8):
        for dz in (-1, 0, 1):
            trodden(b, x, 2 + dz, 1.0 if x < 4 else 0.7 - x / 20)
    for z in (0, 4):
        b.fill(3, 1, z, 3, 4, z, p["post"])
        b.set(2, 1, z, mc(p["footing"] + "_wall"))
        b.set(4, 1, z, mc(p["footing"] + "_wall"))
        b.set(3, 3, 1 if z == 0 else 3, mc(p["fence"] + "_fence"))
    for z in range(-1, 6):
        b.set(3, 5, z, mc(p["beam"], axis="z"))
        b.set(2, 5, z, mc(p["trim"] + "_stairs", facing="east"))
        b.set(4, 5, z, mc(p["trim"] + "_stairs", facing="west"))
        b.set(3, 6, z, mc(cap(p) + "_slab", type="bottom"))
    b.set(3, 4, 2, mc("lantern", hanging="true"))
    jigsaw(b, 0, 1, 2, "west", F("street"), F("square"), "minecraft:empty")
    return b.done()


def end_palisade(p):
    """Sharpened logs on both sides of the passage and a watch fire."""
    b = Home(p, 1713)
    for x in range(7):
        for dz in (-1, 0, 1):
            trodden(b, x, 2 + dz, 1.0 if x < 4 else 0.6)
    for z in (-3, -2, -1, 0, 4, 5, 6, 7):
        h = 3 if z in (0, 4) else 2 + (z % 2)
        b.fill(3, 1, z, 3, h, z, mc(p["log"], axis="y"))
        b.set(3, h + 1, z, mc("lantern", hanging="false") if z in (0, 4) else mc("pointed_dripstone", thickness="tip", vertical_direction="up",
                                                                                 waterlogged="false"))
    b.set(1, 0, 6, stone(b))
    b.set(1, 1, 6, mc("campfire", lit="true", signal_fire="false", facing="east", waterlogged="false"))
    b.set(1, 1, 7, mc(p["beam"], axis="x"))
    jigsaw(b, 0, 1, 2, "west", F("street"), F("square"), "minecraft:empty")
    return b.done()


ENDS = {
    # name: (weight, projection, builder)
    "faded": (2, "terrain_matching", lambda p: faded(p, 1710).done()),
    "posts": (3, "terrain_matching", end_posts),
    "braziers": (2, "terrain_matching", end_braziers),
    "gate": (3, "rigid", end_gate),
    "palisade": (1, "rigid", end_palisade),
}


# ------------------------------------------------------------------ roadside
def spot(b, x=0):
    """The side of a roadside thing that touches the street: its last row, above the ground, in front of what stands there."""
    z = max(c[2] for c in b.cells) + 1
    trodden(b, x, z)
    jigsaw(b, x, 1, z, "south", F("roadside"), F("roadside_spot"), "minecraft:empty")
    return b.done()


def side_lamp(p):
    b = Home(p, 1720)
    b.set(0, 1, 0, mc(p["footing"] + "_wall"))
    b.fill(0, 2, 0, 0, 4, 0, mc(p["fence"] + "_fence"))
    b.set(1, 4, 0, mc(p["fence"] + "_fence"))
    b.set(1, 3, 0, mc("lantern", hanging="true"))
    return spot(b)


def side_bench(p):
    b = Home(p, 1721)
    for x in range(3):
        b.set(x, 1, 0, mc(p["wood"] + "_stairs", facing="north"))
        b.set(x, 1, -1, mc("spruce_leaves", persistent="true", distance=7) if x != 1 else mc(p["footing"] + "_wall"))
    for x, side in ((-1, "west"), (3, "east")):
        b.set(x, 1, 0, mc(p["shutter"] + "_trapdoor", facing=side, half="bottom", open="true"))
    b.set(1, 2, -1, mc("lantern", hanging="false"))
    return spot(b, 1)


def side_firewood(p):
    b = Home(p, 1722)
    firewood(b, 0, 3, 0, 2)
    for x in range(-1, 5):
        b.set(x, 3, 0, mc(cap(p) + "_slab", type="bottom"))
        b.set(x, 3, -1, mc(cap(p) + "_slab", type="bottom"))
    for x in (-1, 4):
        b.fill(x, 1, 0, x, 2, 0, mc(p["fence"] + "_fence"))
    return spot(b, 1)


def side_sled(p):
    b = Home(p, 1723)
    sled(b, 0, 0, p["wood"], "hay")
    return spot(b, 1)


def side_tree(p, lights=False):
    b = Home(p, 1724 + lights)
    small_fir(b, 0, 0, 5 if lights else 4, lights=lights)
    return spot(b)


def side_snowman(p):
    b = Home(p, 1726)
    snowman(b, 0, 0)
    b.set(1, 1, 0, mc("snow", layers=3))
    b.set(-1, 1, 0, mc("snow", layers=2))
    return spot(b)


def side_brazier(p):
    b = Home(p, 1727)
    b.set(0, 1, 0, stone(b))
    b.set(0, 2, 0, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    for x, side in ((-1, "west"), (1, "east")):
        b.set(x, 1, 0, mc(p["wood"] + "_stairs", facing=side))
        b.set(x, 0, 0, mc("gravel"))
    return spot(b)


def side_planter(p):
    b = Home(p, 1728)
    for x in range(3):
        b.set(x, 1, 0, mc("podzol", snowy="false"))
        b.set(x, 2, 0, mc("sweet_berry_bush", age=b.pick(2, 3)) if x != 1 else mc("spruce_leaves", persistent="true", distance=7))
        b.set(x, 1, -1, mc(p["wood"] + "_trapdoor", facing="north", half="bottom", open="true"))
        b.set(x, 1, 1, mc(p["wood"] + "_trapdoor", facing="south", half="bottom", open="true"))
    b.set(-1, 1, 0, mc(p["wood"] + "_trapdoor", facing="west", half="bottom", open="true"))
    b.set(3, 1, 0, mc(p["wood"] + "_trapdoor", facing="east", half="bottom", open="true"))
    return spot(b, 1)


def side_ice(p):
    """An ice figure with a light inside."""
    b = Home(p, 1729)
    b.set(0, 0, 0, mc("snow_block"))
    b.set(0, 1, 0, mc("packed_ice"))
    b.set(0, 2, 0, mc("sea_lantern"))
    b.set(0, 3, 0, mc("blue_ice"))
    b.set(0, 4, 0, mc("end_rod", facing="up"))
    for x in (-1, 1):
        b.set(x, 1, 0, mc("packed_ice"))
        b.set(x, 2, 0, mc("light_blue_stained_glass"))
    return spot(b)


def side_notice(p):
    """The notice board under a small roof."""
    b = Home(p, 1730)
    for x in (0, 3):
        b.fill(x, 1, 0, x, 2, 0, mc(p["fence"] + "_fence"))
    for x in (1, 2):
        b.set(x, 2, 0, mc(whole(p["wood"])))
    for x in range(-1, 5):
        b.set(x, 3, 0, mc(cap(p) + "_slab", type="bottom"))
    plaque(b, 1, 2, 1, "south", f"notice_{b.rng.randint(1, 4)}")
    plaque(b, 2, 2, 1, "south", f"notice_{b.rng.randint(5, 8)}")
    return spot(b, 1)


def side_goods(p):
    """Bales, a pumpkin and a jar beside the road."""
    b = Home(p, 1731)
    b.set(0, 1, 0, mc("hay_block", axis="x"))
    b.set(1, 1, 0, mc("hay_block", axis="z"))
    b.set(0, 2, 0, mc("hay_block", axis="z"))
    b.set(2, 1, 0, mc("decorated_pot", facing="south"))
    b.set(1, 2, 0, mc("pumpkin"))
    return spot(b, 1)


def side_shrine(p):
    """A roofed post with candles, to come home by."""
    b = Home(p, 1732)
    b.set(0, 1, 0, stone(b))
    b.set(0, 2, 0, p["post"])
    b.set(0, 3, 0, mc(whole(p["trim"])))
    b.set(0, 4, 0, mc("chiseled_bookshelf", facing="south", **{f"slot_{i}_occupied": "false" for i in range(6)}))
    for x, side in ((-1, "east"), (1, "west")):
        b.set(x, 4, 0, mc(cap(p) + "_stairs", facing=side))
    b.set(0, 5, 0, mc(cap(p) + "_slab", type="bottom"))
    b.set(0, 3, 1, mc(p["wood"] + "_trapdoor", facing="south", half="top", open="false"))
    b.set(0, 4, 1, candles(3))
    return spot(b)


THINGS = {
    # name: (weight, builder)
    "lamp": (4, side_lamp), "bench": (3, side_bench), "firewood": (3, side_firewood), "sled": (2, side_sled), "tree": (3, side_tree),
    "lit_tree": (2, lambda p: side_tree(p, True)), "snowman": (2, side_snowman), "brazier": (2, side_brazier), "planter": (2, side_planter),
    "ice": (1, side_ice), "notice": (1, side_notice), "goods": (2, side_goods), "shrine": (1, side_shrine),
}
