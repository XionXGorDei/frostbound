"""The squares of the living winter villages: every village grows out of one of them. The streets leave a square like the arms of a mill, so
the lots in its corners keep out of each other's way. Small ones for hamlets, large ones for towns."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT, F, fir, jigsaw, middle, sled
from structures_living import (Home, bell_post, bell_stand, bench, dress, fence_line, firewood, lantern_post, presents, roof, small_fir, snowman,
                               stall, stamp, star, stone, tall_fir, tent, whole)
from structures_living_streets import STREETS, trodden


def plaza(p, seed, size=17, arms="nesw", paved=2.6, square=False):
    """Trodden ground, paved in the middle."""
    b = Home(p, seed)
    c, k = size // 2, size // 4
    out = {"n": (size - 1 - k, 0, "north"), "e": (size - 1, size - 1 - k, "east"), "s": (k, size - 1, "south"), "w": (0, k, "west")}
    for x in range(size):
        for z in range(size):
            d = math.hypot(x - c, z - c)
            if d <= paved:
                b.set(x, 0, z, stone(b))
            elif square or d <= c - 1:
                trodden(b, x, z, 0.96)
            elif d <= c + 0.6:
                trodden(b, x, z, 0.4)
    for a in arms:
        x, z, side = out[a]
        dx, dz = OUT[side]
        for i in range(c):
            for d in (-1, 0, 1):
                trodden(b, x - dx * i + d * abs(dz), z - dz * i + d * abs(dx), 0.95)
        jigsaw(b, x, 1, z, side, F("square"), F("street"), STREETS, priority=3)
    b.size = size
    return b


def closed(b):
    """Cuts off what sticks out: a street fits only where the piece ends right behind its arm."""
    for c in [c for c in b.cells if not (0 <= c[0] < b.size and 0 <= c[2] < b.size)]:
        del b.cells[c]
    return b.done()


def fire(b, x, z, signal=False):
    b.set(x, 0, z, mc("hay_block", axis="y") if signal else mc("cobbled_deepslate"))
    b.set(x, 1, z, mc("campfire", lit="true", signal_fire="true" if signal else "false", facing="north", waterlogged="false"))


def log_seats(b, spots):
    for (x, z, axis) in spots:
        b.set(x, 1, z, mc("stripped_spruce_log", axis=axis))


# ------------------------------------------------------------------ hamlets, 13 x 13
def little_fir(p):
    b = plaza(p, 1840, 13, paved=1.5)
    fir(b, 6, 6, 9)
    dress(b)
    star(b, 6, 11, 6)
    middle(b, 6, 7)
    presents(b, (5, 5), (7, 5), (7, 7))
    bench(b, 5, 11, "south")
    bench(b, 4, 0, "north")
    lantern_post(b, 11, 5, 3)
    lantern_post(b, 1, 7, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_well(p):
    b = plaza(p, 1841, 13, paved=2.6)
    for x in (5, 6, 7):
        for z in (5, 6, 7):
            b.set(x, 1, z, mc(p["step"] + "_slab", type="bottom"))
            if x != 6 and z != 6:
                b.set(x, 1, z, stone(b))
                b.fill(x, 2, z, x, 3, z, mc(p["fence"] + "_fence"))
    b.set(6, 0, 6, mc("water", level=0))
    b.set(6, 1, 6, AIR)
    roof(b, [("x", 5, 7, 5, 7, 4, "()")], lining=False)
    b.set(6, 4, 6, mc("lantern", hanging="true"))
    middle(b, 6, 8)
    bench(b, 5, 11, "south")
    firewood(b, 5, 7, 1, 2)
    small_fir(b, 11, 5, 4, lights=True)
    snowman(b, 1, 7, facing="east")
    lantern_post(b, 1, 9, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_fire(p):
    b = plaza(p, 1842, 13, paved=2.3)
    fire(b, 6, 6, True)
    for (x, z) in ((5, 6), (7, 6), (6, 5), (6, 7)):
        b.set(x, 1, z, mc(p["step"] + "_slab", type="bottom"))
    log_seats(b, ((6, 3, "x"), (7, 3, "x"), (5, 9, "x"), (6, 9, "x"), (3, 5, "z"), (3, 6, "z"), (9, 6, "z"), (9, 7, "z")))
    middle(b, 6, 8)
    firewood(b, 4, 6, 0, 2)
    lantern_post(b, 11, 5, 3)
    lantern_post(b, 1, 7, 3)
    small_fir(b, 7, 11, 4)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_yard(p):
    """Where the sleds stop: one loaded with hay, one with firs for the feast."""
    b = plaza(p, 1843, 13, paved=0, square=True)
    sled(b, 5, 4, p["wood"], "hay")
    for z in range(4, 9):
        for x in (0, 2):
            b.set(8 + x, 1, z, mc(p["wood"] + "_trapdoor", facing="east" if x else "west", half="bottom", open="true"))
        b.set(9, 1, z, mc(p["wood"] + "_slab", type="top"))
        b.set(9, 2, z, mc("spruce_log", axis="z") if z < 6 else mc("spruce_leaves", persistent="true", distance=7))
    b.set(9, 3, 7, mc("spruce_leaves", persistent="true", distance=7))
    middle(b, 6, 10)
    fence_line(b, 4, 0, 7, 0)
    snowman(b, 12, 5)
    snowman(b, 12, 6, facing="west")
    b.set(12, 1, 7, mc("snow", layers=4))
    lantern_post(b, 1, 7, 3)
    lantern_post(b, 7, 11, 3)
    bell_post(b, 11, 12, -1)
    b.mob(3, 1, 5, "iron_golem")
    return closed(b)


# ------------------------------------------------------------------ villages, 17 x 17
def new_year_fir(p):
    """The New Year tree with its lamps lit."""
    b = plaza(p, 1800, paved=1.5)
    fir(b, 8, 8, 14)
    dress(b)
    star(b, 8, 16, 8)
    middle(b, 8, 9)
    presents(b, (7, 7), (9, 7), (10, 9), (6, 9), (9, 10))
    for (x, z) in ((2, 8), (14, 8), (8, 2), (8, 14)):
        lantern_post(b, x, z, 3)
    bench(b, 5, 14, "south")
    bench(b, 9, 2, "north")
    bell_stand(b, 13, 13 - 10)
    b.mob(11, 1, 12, "iron_golem")
    return closed(b)


def roofed_well(b, x0, z0):
    """5 x 5, the water never sees the sky and stays open."""
    p = b.p
    x1, z1, cx, cz = x0 + 4, z0 + 4, x0 + 2, z0 + 2
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            rim, corner = x in (x0, x1) or z in (z0, z1), x in (x0, x1) and z in (z0, z1)
            b.set(x, 0, z, stone(b) if rim else mc("water", level=0))
            b.set(x, 1, z, AIR if not rim else stone(b) if corner else mc(p["step"] + "_slab", type="bottom"))
            if corner:
                b.fill(x, 2, z, x, 3, z, mc(p["fence"] + "_fence"))
                b.set(x, 4, z, mc(whole(p["trim"])))
            elif rim:
                b.set(x, 4, z, mc(p["beam"], axis="x" if z in (z0, z1) else "z"))
    tent(b, x0, z0, x1, z1, 5, steep=0)
    b.set(cx, 4, cz, mc("chain", axis="y"))
    b.set(cx, 3, cz, mc("chain", axis="y"))
    b.set(cx, 2, cz, mc("lantern", hanging="true"))


def well(p):
    """A roofed well, benches around it."""
    b = plaza(p, 1810, paved=3.6)
    roofed_well(b, 6, 6)
    middle(b, 8, 11)
    bell_stand(b, 8, 2)
    bench(b, 7, 14, "south")
    bench(b, 13, 7, "east")
    bench(b, 3, 7, "west")
    for (x, z) in ((3, 12), (13, 4)):
        lantern_post(b, x, z, 3)
    small_fir(b, 3, 3, 4, lights=True)
    b.mob(5, 1, 12, "iron_golem")
    return closed(b)


def bonfire(p):
    """The bonfire everybody gathers round, lanterns on poles above."""
    b = plaza(p, 1820, paved=3.3)
    for x in range(7, 10):
        for z in range(7, 10):
            fire(b, x, z, (x, z) == (8, 8))
    log_seats(b, ((7, 5, "x"), (8, 5, "x"), (9, 5, "x"), (7, 11, "x"), (9, 11, "x"), (5, 7, "z"), (5, 8, "z"), (5, 9, "z"), (11, 7, "z"),
                  (11, 8, "z"), (11, 9, "z")))
    for (x, z) in ((3, 3), (13, 3), (3, 13), (13, 13)):
        b.set(x, 1, z, mc(p["footing"] + "_wall"))
        b.fill(x, 2, z, x, 5, z, mc(p["fence"] + "_fence"))
        for dx, dz in ((1 if x < 8 else -1, 0), (0, 1 if z < 8 else -1)):
            b.set(x + dx, 5, z + dz, mc(p["fence"] + "_fence"))
            b.set(x + dx, 4, z + dz, mc("lantern", hanging="true"))
    middle(b, 8, 12)
    bell_stand(b, 8, 1)
    firewood(b, 5, 7, 15, 2)
    b.mob(12, 1, 6, "iron_golem")
    return closed(b)


CAKES = (mc("cake", bites=0), mc("candle", candles=3, lit="true", waterlogged="false"), mc("cake", bites=2))
POTS = (mc("decorated_pot", facing="north"), mc("flower_pot"), mc("potted_spruce_sapling"))
CROPS = (mc("pumpkin"), mc("melon"), mc("hay_block", axis="y"))
WOOL = (mc("white_wool"), mc("red_wool"), mc("light_blue_wool"))
LAMPS = (mc("lantern", hanging="false"), mc("candle", candles=4, lit="true", waterlogged="false"), mc("soul_lantern", hanging="false"))
FIRS = (mc("potted_spruce_sapling"), mc("spruce_leaves", persistent="true", distance=7), mc("potted_spruce_sapling"))


def market(p):
    """Four stalls around a small lit fir."""
    b = plaza(p, 1830, paved=5.2)
    small_fir(b, 8, 8, 6, lights=True)
    middle(b, 8, 10)
    stall(b, 4, 6, "south", CROPS, ("red", "white"))
    stall(b, 12, 10, "north", POTS, ("green", "white"))
    stall(b, 11, 3, "south", CAKES, ("blue", "white"))
    stall(b, 5, 13, "north", WOOL, ("yellow", "white"))
    bell_stand(b, 14, 14)
    b.mob(8, 1, 12, "iron_golem")
    return closed(b)


def stage(p):
    """A roofed stage with a curtain, benches in front."""
    b = plaza(p, 1850, paved=0)
    for x in range(5, 12):
        for z in range(5, 9):
            b.set(x, 0, z, stone(b))
            b.set(x, 1, z, mc(whole(p["wood"])))
            for y in range(2, 6):
                b.set(x, y, z, AIR)
        b.set(x, 1, 9, mc(p["wood"] + "_stairs", facing="north") if x in (7, 8, 9) else mc("spruce_leaves", persistent="true", distance=7))
        b.fill(x, 2, 5, x, 4, 5, mc(("red" if x % 2 else "white") + "_wool"))
    for x in (5, 11):
        b.fill(x, 2, 5, x, 4, 5, p["post"])
        b.fill(x, 2, 8, x, 4, 8, p["post"])
        b.set(x, 5, 5, mc(p["beam"], axis="z"))
        for z in (6, 7, 8):
            b.set(x, 5, z, mc(p["beam"], axis="z"))
    for x in range(6, 11):
        b.set(x, 5, 8, mc(p["beam"], axis="x"))
        b.set(x, 5, 5, mc(p["beam"], axis="x"))
        if x % 2 == 0:
            b.set(x, 4, 8, mc("lantern", hanging="true"))
    roof(b, [("x", 5, 11, 5, 8, 6, "<>")], lining=True)
    b.set(6, 2, 6, mc("note_block", instrument="harp", note=0, powered="false"))
    b.set(7, 2, 6, mc("note_block", instrument="harp", note=0, powered="false"))
    b.set(10, 2, 6, mc("jukebox", has_record="false"))
    b.set(8, 2, 7, mc(p["fence"] + "_fence"))
    middle(b, 8, 10)
    for z in (12, 14):
        bench(b, 6, z, "south")
    for (x, z) in ((2, 7), (14, 9)):
        lantern_post(b, x, z, 3)
    small_fir(b, 13, 7, 4, lights=True)
    bell_post(b, 7, 2, 1)
    b.mob(10, 1, 12, "iron_golem")
    return closed(b)


def belltower(p):
    """The bell hangs high above an open hall one can walk through."""
    b = plaza(p, 1860, paved=4.2)
    for x in (6, 10):
        for z in (6, 10):
            b.fill(x, 1, z, x, 5, z, mc("stone_bricks") if p["wall"] == "frame" else stone(b))
            b.fill(x, 1, z, x, 1, z, stone(b))
            b.fill(x, 6, z, x, 10, z, p["post"])
    for a in range(7, 10):
        for c in (6, 10):
            for (x, z, axis) in ((a, c, "x"), (c, a, "z")):
                b.set(x, 5, z, stone(b))
                b.set(x, 6, z, mc(p["beam"], axis=axis))
                b.set(x, 7, z, mc(p["fence"] + "_fence"))
                b.set(x, 10, z, mc(p["beam"], axis=axis))
    for x in (6, 10):
        for z in (6, 10):
            sx, sz = (1 if x == 6 else -1), (1 if z == 6 else -1)
            b.set(x + sx, 4, z, mc(p["step"] + "_stairs", facing="west" if sx > 0 else "east", half="top"))
            b.set(x, 4, z + sz, mc(p["step"] + "_stairs", facing="north" if sz > 0 else "south", half="top"))
    for x in range(7, 10):
        for z in range(7, 10):
            b.set(x, 6, z, mc(whole(p["lining"])))
            for y in (7, 8, 9, 10):
                b.set(x, y, z, AIR)
    for x in (7, 8, 9):
        b.set(x, 10, 8, mc(p["beam"], axis="x"))
    b.set(8, 9, 8, mc("bell", attachment="ceiling", facing="north", powered="false"))
    b.set(8, 5, 8, mc("lantern", hanging="true"))
    tent(b, 6, 6, 10, 10, 11)
    bell_post(b, 13, 14, -1)
    middle(b, 8, 8)
    bench(b, 7, 14, "south")
    bench(b, 13, 7, "east")
    bench(b, 3, 7, "west")
    for (x, z) in ((3, 12), (13, 4)):
        lantern_post(b, x, z, 3)
    small_fir(b, 8, 2, 4, lights=True)
    b.mob(11, 1, 12, "iron_golem")
    return closed(b)


# ------------------------------------------------------------------ towns, 21 x 21
def great_fir(p):
    b = plaza(p, 1870, 21, paved=2.5)
    top = tall_fir(b, 10, 10, 20)
    dress(b, 0.24)
    star(b, 10, top, 10)
    middle(b, 10, 12)
    presents(b, (9, 9), (11, 9), (9, 11), (12, 11), (8, 10), (12, 10), (11, 12), (10, 8), (7, 12))
    for (x, z) in ((2, 10), (18, 10), (10, 2), (10, 18), (4, 3), (17, 17)):
        lantern_post(b, x, z, 3)
    bench(b, 8, 18, "south")
    bench(b, 10, 1, "north")
    bench(b, 1, 9, "west")
    bench(b, 19, 9, "east")
    bell_stand(b, 11, 19)
    b.mob(15, 1, 12, "iron_golem")
    b.mob(5, 1, 8, "iron_golem")
    return closed(b)


def great_market(p):
    """Six stalls and a well."""
    b = plaza(p, 1880, 21, paved=0, square=True)
    roofed_well(b, 8, 8)
    middle(b, 10, 14)
    stall(b, 3, 0, "south", CROPS, ("red", "white"))
    stall(b, 9, 0, "south", CAKES, ("blue", "white"))
    stall(b, 11, 20, "north", POTS, ("green", "white"))
    stall(b, 17, 20, "north", WOOL, ("yellow", "white"))
    for (goods, colors, x, z, west) in ((LAMPS, ("orange", "white"), 0, 12, False), (FIRS, ("light_blue", "white"), 20, 8, True)):
        part = Home(p, b.rng.random())
        stall(part, 0, 0, "south", goods, colors)
        part = part.turned()  # looks east now
        stamp(b, part.mirrored() if west else part, x + (1 if west else 0), z)
    bell_stand(b, 11, 6)
    lantern_post(b, 6, 11, 3)
    lantern_post(b, 14, 10, 3)
    small_fir(b, 18, 2, 5, lights=True)
    small_fir(b, 2, 18, 5, lights=True)
    b.mob(12, 1, 15, "iron_golem")
    b.mob(5, 1, 8, "iron_golem")
    return closed(b)


def rink(p):
    """Everybody skates around the fir."""
    b = plaza(p, 1890, 21, paved=0)
    ice = [(x, z) for x in range(21) for z in range(21) if math.hypot((x - 10) / 6.4, (z - 10) / 5.4) <= 1]
    for (x, z) in ice:
        b.set(x, 0, z, mc("packed_ice"))  # snow does not settle on it, on blue ice it does
        b.set(x, 1, z, AIR)
    rim = [(x, z) for x in range(21) for z in range(21) if (x, z) not in ice
           and any((x + dx, z + dz) in ice for dx in (-1, 0, 1) for dz in (-1, 0, 1))]
    for i, (x, z) in enumerate(rim):
        b.set(x, 0, z, stone(b))
        if abs(z - 10) > 1 and not (abs(x - 10) <= 1 and z > 10):
            b.set(x, 1, z, mc(p["fence"] + "_fence"))
            if (x * 7 + z * 5) % 6 == 0:
                b.set(x, 2, z, mc("lantern", hanging="false"))
    b.set(10, 0, 10, mc("dirt"))
    small_fir(b, 10, 10, 7, lights=True)
    middle(b, 10, 13)
    for (x, z) in ((2, 10), (18, 10)):
        lantern_post(b, x, z, 3)
    bench(b, 9, 19, "south")
    bench(b, 9, 1, "north")
    bench(b, 1, 12, "west", 2)
    bench(b, 19, 7, "east", 2)
    bell_stand(b, 18, 18)
    snowman(b, 3, 2)
    b.mob(16, 1, 14, "iron_golem")
    b.mob(5, 1, 6, "iron_golem")
    return closed(b)


def ice_palace(p):
    """A palace of ice for the feast, lit from inside, with a slide down its back."""
    b = plaza(p, 1900, 21, paved=0)
    ice = lambda: mc(b.pick("packed_ice", "packed_ice", "packed_ice", "blue_ice"))
    for x in range(6, 15):
        for z in range(6, 15):
            wall = x in (6, 14) or z in (6, 14)
            b.set(x, 0, z, mc("snow_block") if not wall else ice())
            for y in range(1, 6):
                b.set(x, y, z, AIR)
            if wall:
                for y in range(1, 5):
                    b.set(x, y, z, ice())
                if (x + z) % 2 == 0:
                    b.set(x, 5, z, ice())
    for (x, z) in ((6, 6), (14, 6), (6, 14), (14, 14)):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                b.set(x + dx, 0, z + dz, ice())
                for y in range(1, 7):
                    b.set(x + dx, y, z + dz, ice() if dx and dz or y in (1, 6) else mc("light_blue_stained_glass") if (dx or dz) else mc("sea_lantern"))
                if (dx, dz) != (0, 0):
                    b.set(x + dx, 7, z + dz, ice() if dx and dz else mc("packed_ice"))
        b.set(x, 7, z, ice())
        b.set(x, 8, z, mc("packed_ice"))
        b.set(x, 9, z, mc("packed_ice"))
        b.set(x, 10, z, mc("end_rod", facing="up"))
    for z, s in ((14, 1), (6, -1)):  # one may walk right through
        for x in (9, 10, 11):
            b.fill(x, 1, z, x, 3, z, AIR)
        b.set(10, 4, z, AIR)
        for x in (8, 12):
            b.fill(x, 1, z + s, x, 5, z + s, mc("blue_ice"))
            b.set(x, 6, z + s, mc("end_rod", facing="up"))
        for x in (9, 10, 11):
            b.set(x, 5, z + s, mc("light_blue_stained_glass") if x != 10 else mc("sea_lantern"))
    for (x, z) in ((6, 10), (14, 10)):
        for dz in (-1, 1):
            b.fill(x, 2, z + dz, x, 3, z + dz, mc("light_blue_stained_glass"))
    b.set(12, 1, 10, mc("blue_ice"))
    b.set(13, 1, 10, mc("blue_ice"))
    b.set(13, 2, 10, mc("packed_ice"))
    b.set(12, 1, 9, mc("snow_block"))
    b.set(12, 1, 11, mc("snow_block"))
    b.set(12, 2, 10, mc("light_blue_carpet"))
    for (x, z) in ((8, 8), (12, 8), (8, 12), (12, 12)):
        b.set(x, 0, z, mc("sea_lantern"))
        b.set(x, 1, z, mc("light_blue_stained_glass"))
    presents(b, (7, 8), (8, 7), (7, 12))
    middle(b, 10, 10)
    for (x, z) in ((2, 9), (18, 11)):
        lantern_post(b, x, z, 3)
    bench(b, 9, 19, "south")
    bell_stand(b, 11, 2)
    snowman(b, 3, 3)
    b.mob(9, 1, 17, "iron_golem")
    b.mob(12, 1, 4, "iron_golem")
    return closed(b)


SQUARES = {
    "hamlet": {"little_fir": little_fir, "little_well": little_well, "little_fire": little_fire, "little_yard": little_yard},
    "village": {"fir": new_year_fir, "well": well, "fire": bonfire, "market": market, "stage": stage, "belltower": belltower},
    "town": {"great_fir": great_fir, "great_market": great_market, "rink": rink, "ice_palace": ice_palace},
}
