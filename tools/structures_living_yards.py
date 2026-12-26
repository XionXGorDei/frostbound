"""Small places between the houses of the wooden villages: stores, gardens, winter fun. They also fill the lots no house fits on."""
import math

from ruins_datagen import AIR, mc
from structures_kit import sled
from structures_living import (Home, bench, boots, candles, chest, cut, dress, fence_line, firewood, flag, folk, garland, lantern_post, path, plaque,
                               rack, roof, small_fir, stall, stone, whole)
from structures_living_squares import CAKES, POTS, WOOL, fire, log_seats

SNOW = mc("snow_block")
ICE = mc("packed_ice")
TROD = ("coarse_dirt", "dirt_path", "gravel", "coarse_dirt", "podzol")


def patch(b, x0, z0, x1, z1, mix=TROD, keep=0.85):
    """Trodden ground with ragged edges."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            rim = x in (x0, x1) or z in (z0, z1)
            if b.get(x, 0, z) is None and b.chance(keep * (0.55 if rim else 1)):
                b.set(x, 0, z, mc(b.pick(*mix)))


def drift(b, x, z, low=2, high=6, y=1):
    b.free(x, y, z, mc("snow", layers=b.rng.randint(low, high)))


# ------------------------------------------------------------------ winter fun
def rink(p, seed=3000):
    """Flooded and swept, with benches to lace up the skates."""
    b = Home(p, seed)
    for x in range(0, 11):
        for z in range(0, 9):
            d = math.hypot((x - 5) / 5.4, (z - 4) / 4.4)
            if d <= 0.82:
                b.set(x, 0, z, ICE)
                b.set(x, 1, z, AIR)
            elif d <= 1.02:
                b.set(x, 0, z, SNOW)
                if abs(x - 5) > 1 or z < 6:
                    drift(b, x, z, 3, 7)
    for (x, z) in ((0, 0), (10, 0), (0, 8), (10, 8)):
        lantern_post(b, x, z, 3)
    bench(b, 1, 9, "south")
    bench(b, 7, 9, "south")
    path(b, 4, 6, 8, 9)
    folk(b, child=(4, 1, 4))
    return b.done(5, 10)


def slide(p, seed=3010):
    """A plank tower with a run of ice."""
    b = Home(p, seed)
    for x in (1, 4):
        for z in (0, 2):
            b.fill(x, 1, z, x, 4, z, p["post"])
    for x in range(1, 5):
        for z in range(0, 3):
            b.set(x, 4, z, mc(whole(p["wood"])))
            if (z == 0 or x == 1) and not (x == 4 and z == 1):
                b.set(x, 5, z, mc(p["fence"] + "_fence"))
    b.set(4, 5, 2, mc(p["fence"] + "_fence"))
    for (x, z) in ((1, 2), (1, 0), (4, 0), (4, 2)):
        b.set(x, 5, z, p["post"])
        b.set(x, 6, z, mc("lantern", hanging="false"))
    for i in range(4):  # steps up its side
        x = 8 - i
        for y in range(1, 1 + i):
            b.set(x, y, 1, mc(whole(p["wood"])))
        b.set(x, 1 + i, 1, mc(p["wood"] + "_stairs", facing="west"))
        if i:
            b.set(x, 1 + i, 0, mc(p["fence"] + "_fence"))
            for y in range(1, 1 + i):
                b.set(x, y, 0, p["gable"])
    for i, z in enumerate(range(3, 11)):  # the run
        y = 3 - i // 2
        for x in (2, 3):
            for yy in range(0, y):
                b.set(x, yy, z, SNOW)
            b.set(x, y, z, ICE)
        for x in (1, 4):
            for yy in range(1, y + 1):
                b.set(x, yy, z, SNOW)
            b.free(x, y + 1, z, mc("snow", layers=8 if i < 6 else 5))
    for x in (2, 3):
        b.set(x, 0, 11, ICE)
        drift(b, x, 12, 5, 8)
    flag(b, 0, 3, 2, "west", "red")
    path(b, 7, 9, 1, 3)
    path(b, 6, 7, 4, 12, 0.8)
    folk(b, child=(7, 1, 3))
    return b.done(6, 12)


def fort(p, seed=3020):
    """Two walls of snow and a truce between them."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 5):
            if x in (0, 8) or z in (0, 4):
                if (x, z) in ((4, 0), (4, 4)):
                    continue
                b.set(x, 1, z, SNOW)
                b.set(x, 2, z, SNOW)
                if (x + z) % 2 == 0:
                    b.set(x, 3, z, SNOW)
    b.set(4, 3, 4, SNOW)
    b.fill(1, 1, 1, 1, 4, 1, mc(p["fence"] + "_fence"))
    b.set(1, 5, 1, mc("lantern", hanging="false"))
    flag(b, 1, 4, 2, "south", "red", (("creeper", "white"),))
    for (x, z) in ((2, 1), (6, 2), (7, 2), (7, 1)):
        b.set(x, 1, z, SNOW if (x + z) % 2 else mc("snow", layers=5))
    b.set(7, 2, 1, mc("snow", layers=4))
    chest(b, 6, 1, 1, "south", "living/present")
    for x in range(1, 8):  # the other side
        if x != 4:
            b.set(x, 1, 8, SNOW)
            if x % 2:
                b.set(x, 2, 8, SNOW)
    drift(b, 2, 9, 4, 7)
    drift(b, 6, 9, 4, 7)
    lantern_post(b, 8, 9)
    path(b, 4, 4, 1, 9, 0.7)
    folk(b, child=(4, 1, 2))
    return b.done(4, 10)


def snowmen(p, seed=3030):
    """A family of snowmen."""
    b = Home(p, seed)
    arm = mc(p["fence"] + "_fence")
    for (x, z, h) in ((2, 2, 3), (5, 2, 3), (4, 4, 2), (7, 4, 1), (1, 5, 1)):
        for y in range(1, h + 1):
            b.set(x, y, z, SNOW)
        b.set(x, h + 1, z, mc("carved_pumpkin", facing="south"))
        if h > 1:
            for i in (-1, 1):
                b.set(x + i, h, z, arm)
    b.set(2, 5, 2, mc("black_carpet"))
    b.set(5, 5, 2, mc("red_carpet"))
    b.set(4, 4, 4, mc("light_blue_carpet"))
    for (x, z) in ((3, 1), (6, 3), (0, 4), (8, 5), (6, 1)):
        drift(b, x, z)
    small_fir(b, 8, 1, 4, lights=True)
    lantern_post(b, 0, 7)
    sled(b, 6, 6, load="hay")
    patch(b, 1, 5, 5, 7, keep=0.6)
    folk(b, child=(3, 1, 6))
    return b.done(3, 8)


def playground(p, seed=3040):
    """Swings, a seesaw and a house of snow."""
    b = Home(p, seed)
    for x in (0, 3, 6):
        b.fill(x, 1, 1, x, 3, 1, p["post"])
    for x in range(-1, 8):
        b.set(x, 4, 1, mc(p["beam"], axis="x"))
    for x in (1, 4):
        for i in (0, 1):
            b.set(x + i, 3, 1, mc("chain", axis="y"))
            b.set(x + i, 2, 1, mc("chain", axis="y"))
            b.set(x + i, 1, 1, mc(p["wood"] + "_slab", type="top"))
    for i, (half, y) in enumerate((("bottom", 1), ("top", 1), ("top", 1), ("bottom", 2), ("top", 2))):
        b.set(1 + i, y, 5, mc(p["wood"] + "_slab", type=half))
    b.set(3, 0, 5, stone(b))
    for x in range(7, 11):
        for z in range(4, 8):
            for y in (1, 2):
                if x in (7, 10) or z in (4, 7):
                    b.set(x, y, z, SNOW)
    for x in (8, 9):
        for z in (5, 6):
            b.set(x, 3, z, SNOW)
            b.set(x, 1, z, AIR)
            b.set(x, 2, z, AIR)
    b.set(8, 1, 7, AIR)
    b.set(8, 2, 7, AIR)
    b.set(9, 2, 5, mc("lantern", hanging="true"))
    lantern_post(b, 5, 7)
    patch(b, 0, 2, 6, 7, keep=0.7)
    folk(b, child=(4, 1, 3))
    return b.done(4, 8)


def carousel(p, seed=3050):
    """Red and white, still turning when there is enough mulled wine."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 9):
            d = math.hypot(x - 4, z - 4)
            if d <= 4.4:
                b.set(x, 0, z, stone(b))
            if d <= 3.6:
                b.set(x, 1, z, mc(whole(p["wood"])) if d < 3 else mc(p["wood"] + "_slab", type="bottom"))
    b.fill(4, 2, 4, 4, 7, 4, mc("stripped_birch_log", axis="y"))
    for y, r in ((5, 4.4), (6, 2.9), (7, 1.5)):
        for x in range(0, 9):
            for z in range(0, 9):
                d = math.hypot(x - 4, z - 4)
                if d <= r and (d > r - 1.7 or y == 7) and (x, z) != (4, 4):
                    turn = int((math.atan2(z - 4, x - 4) + math.pi) / (math.pi / 4) + 0.5) % 2
                    b.set(x, y, z, mc(("red" if turn else "white") + "_wool"))
    b.set(4, 8, 4, mc("ochre_froglight", axis="y"))
    b.set(4, 9, 4, mc("end_rod", facing="up"))
    for (x, z, f) in ((2, 2, "east"), (6, 2, "south"), (6, 6, "west"), (2, 6, "north")):
        b.fill(x, 2, z, x, 4, z, mc(p["fence"] + "_fence"))
    for (x, z, f, tone) in ((4, 1, "west", "white"), (7, 4, "north", "brown"), (4, 7, "east", "black"), (1, 4, "south", "white")):
        b.set(x, 2, z, mc(tone + "_wool"))
        b.set(x, 3, z, mc("red_carpet"))
        b.set(x, 4, z, mc("chain", axis="y"))
        dx, dz = {"west": (-1, 0), "east": (1, 0), "north": (0, -1), "south": (0, 1)}[f]
        b.set(x + dx, 2, z + dz, mc(p["wood"] + "_stairs", facing=f, half="bottom"))
    for (x, z) in ((2, 4), (6, 4), (4, 2), (4, 6)):
        b.set(x, 4, z, mc("lantern", hanging="true"))
    for (x, z) in ((2, 4), (6, 4), (4, 2), (4, 6)):
        b.free(x, 5, z, mc("white_wool"))
    folk(b, child=(6, 2, 3))
    return b.done(4, 9)


def sculptures(p, seed=3060):
    """What is left of the ice festival: a snowflake, a swan, a lamp."""
    b = Home(p, seed)
    for i, row in enumerate(("#.#.#", ".###.", "##O##", ".###.", "#.#.#")):  # the snowflake, seen from the street
        for j, c in enumerate(row):
            if c != ".":
                b.set(1 + j, 6 - i, 1, mc("sea_lantern") if c == "O" else ICE)
    for x in range(1, 6):
        b.set(x, 1, 1, stone(b))
        b.set(x, 1, 2, mc(p["step"] + "_stairs", facing="north"))
    for x in range(6, 10):  # the swan
        b.set(x, 1, 5, mc("blue_ice"))
        b.set(x, 2, 5, ICE)
    for z in (4, 6):
        b.set(7, 2, z, ICE)
        b.set(8, 2, z, ICE)
        b.set(8, 3, z, mc("snow", layers=4))
    b.set(9, 3, 5, ICE)
    b.fill(6, 3, 5, 6, 5, 5, ICE)
    b.set(5, 5, 5, mc("orange_stained_glass_pane"))
    for (x, z) in ((1, 5), (1, 6), (2, 5), (2, 6)):  # the lamp
        b.set(x, 1, z, stone(b))
        b.fill(x, 2, z, x, 3, z, ICE)
    b.set(1, 2, 5, mc("sea_lantern"))
    b.set(2, 4, 6, ICE)
    b.set(2, 5, 6, mc("end_rod", facing="up"))
    lantern_post(b, 4, 7)
    lantern_post(b, 9, 1)
    patch(b, 1, 3, 9, 7, keep=0.7)
    return b.done(4, 8)


def pond(p, seed=3070):
    """A frozen pond with a hole kept open by a lantern."""
    b = Home(p, seed)
    for x in range(0, 11):
        for z in range(0, 9):
            d = math.hypot((x - 5) / 5.2, (z - 4) / 4.2) + b.rng.uniform(-0.05, 0.05)
            if d <= 0.86:
                b.set(x, 0, z, ICE)
                b.set(x, 1, z, AIR)
            elif d <= 1.05:
                b.set(x, 0, z, mc(b.pick("gravel", "coarse_dirt", "clay", "snow_block")))
                if b.chance(0.35) and z < 7:
                    b.set(x, 1, z, mc(b.pick("dead_bush", "fern", "snow")))
                    if b.get(x, 1, z).startswith("minecraft:dead") or b.get(x, 1, z).startswith("minecraft:fern"):
                        b.set(x, 0, z, mc("coarse_dirt"))
    for (x, z) in ((4, 3), (5, 3)):
        b.set(x, 0, z, mc("water", level=0))
    b.set(6, 1, 3, mc("lantern", hanging="false"))
    b.set(4, 1, 5, mc(p["wood"] + "_stairs", facing="south"))
    chest(b, 6, 1, 5, "north", "living/market")
    b.set(3, 1, 2, mc(p["fence"] + "_fence"))
    b.set(3, 2, 2, mc("lantern", hanging="false"))
    lantern_post(b, 1, 8)
    path(b, 4, 6, 8, 9)
    return b.done(5, 9)


# ------------------------------------------------------------------ stores and gardens
def woodyard(p, seed=3100):
    """Split wood under a roof, logs waiting for the saw."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8)
    for x in (0, 4, 8):
        b.fill(x, 1, 2, x, 3, 2, p["post"])
        b.fill(x, 1, 0, x, 2, 0, p["post"])
    for x in range(-1, 10):
        for z, y, half in ((3, 4, "top"), (2, 4, "bottom"), (1, 3, "top"), (0, 3, "bottom"), (-1, 2, "top")):
            b.set(x, y, z, mc(cut(p["trim"] if x in (-1, 9) else p["roof"], "slab"), type=half))
    for (x0, x1, h) in ((1, 3, 2), (5, 7, 2)):
        firewood(b, x0, x1, 0, h)
        firewood(b, x0, x1, 1, h)
    b.set(4, 3, 3, mc("lantern", hanging="true"))
    for (x, y, z) in ((0, 1, 5), (0, 1, 6), (0, 1, 7), (0, 2, 5), (0, 2, 6)):  # logs lying along x
        for i in range(4):
            b.set(x + i, y, z, mc("spruce_log", axis="x"))
    b.set(6, 1, 5, mc("stripped_spruce_log", axis="y"))
    b.set(6, 2, 5, mc("spruce_button", face="floor", facing="north", powered="false"))
    for x in (7, 8):
        b.set(x, 1, 7, mc("birch_log", axis="x"))
    b.set(8, 1, 6, mc(p["wood"] + "_trapdoor", facing="north", half="bottom", open="false"))
    return b.done(5, 9)


def hayyard(p, seed=3110):
    """Hay for the winter on poles, a cart that has brought the last of it."""
    b = Home(p, seed)
    patch(b, 0, 0, 9, 8, ("coarse_dirt", "podzol", "hay_block", "coarse_dirt", "rooted_dirt"))
    for (cx, cz, h) in ((2, 2, 5), (7, 2, 4)):
        for y in range(1, h + 1):
            r = 1.5 if y < h - 1 else 1 if y < h else 0
            for x in range(cx - 2, cx + 3):
                for z in range(cz - 2, cz + 3):
                    if math.hypot(x - cx, z - cz) <= r:
                        b.set(x, y, z, mc("hay_block", axis=b.pick("y", "y", "x")))
        b.set(cx, h + 1, cz, mc(p["fence"] + "_fence"))
    for x in range(5, 9):  # the cart
        for z in (6, 7):
            b.set(x, 2, z, mc(p["wood"] + "_slab", type="bottom"))
    for x in (5, 8):
        for (z, f) in ((5, "north"), (8, "south")):
            b.set(x, 1, z, mc("dark_oak_trapdoor", facing=f, half="bottom", open="true"))
            b.set(x, 1, 6 if z == 5 else 7, mc(p["fence"] + "_fence"))
    for (x, y, z) in ((6, 2, 6), (7, 2, 6), (7, 2, 7), (6, 2, 7), (7, 3, 6)):
        b.set(x, y, z, mc("hay_block", axis="z"))
    b.set(4, 1, 6, mc(p["fence"] + "_fence"))
    b.set(4, 2, 6, mc(p["fence"] + "_fence"))
    lantern_post(b, 0, 7)
    fence_line(b, 0, 0, 0, 5)
    return b.done(3, 9)


def well(p, seed=3120):
    """The well keeps its water open under a roof."""
    b = Home(p, seed)
    for x in range(0, 7):
        for z in range(0, 7):
            if math.hypot(x - 3, z - 3) <= 3.4:
                b.set(x, 0, z, stone(b))
    for x in (2, 3, 4):
        for z in (2, 3, 4):
            b.set(x, 1, z, stone(b))
    b.set(3, 0, 3, mc("water", level=0))
    b.set(3, 1, 3, mc("water", level=0))
    for x in (1, 5):
        b.set(x, 1, 3, stone(b))
        b.fill(x, 2, 3, x, 4, 3, p["post"])
    for x in range(1, 6):
        b.set(x, 5, 3, mc(p["beam"], axis="x"))
    roof(b, [("x", 1, 5, 2, 4, 5, "()")], eave="s", pitch="s")
    b.set(3, 4, 3, mc("chain", axis="y"))
    b.set(3, 3, 3, mc("lantern", hanging="true"))
    bench(b, 2, 0, "north")
    b.set(5, 1, 5, mc("decorated_pot", facing="south"))
    return b.done(3, 7)


def campfire(p, seed=3130):
    """Somebody always feeds this fire."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8)
    for x in range(3, 6):
        for z in range(3, 6):
            b.set(x, 0, z, stone(b))
    fire(b, 4, 4)
    for x in (3, 5):
        b.fill(x, 1, 4, x, 2, 4, mc(p["fence"] + "_fence"))
        b.set(x, 3, 4, mc(p["fence"] + "_fence"))
    b.set(4, 3, 4, mc(p["fence"] + "_fence"))
    log_seats(b, ((3, 1, "x"), (4, 1, "x"), (5, 1, "x"), (1, 3, "z"), (1, 4, "z"), (1, 5, "z"), (7, 3, "z"), (7, 4, "z")))
    firewood(b, 7, 8, 1, 2, axis="x")
    b.set(0, 1, 1, mc("hay_block", axis="y"))
    b.set(7, 1, 6, mc("decorated_pot", facing="west"))
    lantern_post(b, 1, 7)
    return b.done(4, 8)


def coldframes(p, seed=3140):
    """Vegetables under low glass."""
    b = Home(p, seed)
    for x0, crop in ((0, "carrots"), (5, "potatoes")):
        for z in range(0, 8):
            for x in range(x0, x0 + 4):
                end = z in (0, 7)
                side = x in (x0, x0 + 3)
                b.set(x, 0, z, mc("dirt") if end or side else mc("farmland", moisture=7))
                if end or side:
                    b.set(x, 1, z, mc("glass") if (z % 7 or not side) else mc(whole(p["wood"])))
                else:
                    b.set(x, 1, z, mc(crop, age=7))
                    b.set(x, 2, z, mc("glass"))
        for x in (x0 + 1, x0 + 2):
            b.set(x, 2, 0, mc(p["wood"] + "_slab", type="bottom"))
            b.set(x, 2, 7, mc(p["wood"] + "_slab", type="bottom"))
        b.set(x0 + 1, 0, 3, mc("water", level=0))
        b.set(x0 + 1, 1, 3, mc("lily_pad"))
    path(b, 4, 4, 0, 9)
    for x in (2, 6):  # a scarecrow keeps nobody away from glass
        b.set(x, 1, 9, mc("snow", layers=3))
    b.fill(8, 1, 9, 8, 2, 9, mc(p["fence"] + "_fence"))
    b.set(8, 3, 9, mc("carved_pumpkin", facing="south"))
    b.set(7, 2, 9, mc(p["fence"] + "_fence"))
    b.set(9, 2, 9, mc(p["fence"] + "_fence"))
    lantern_post(b, 0, 9)
    return b.done(4, 10)


def laundry(p, seed=3150):
    """Washing freezes stiff here and dries all the same."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7)
    rack(b, 0, 5, 1, ("white", "red", "light_blue", None))
    rack(b, 3, 8, 4, ("yellow", None, "white", "green"))
    b.set(1, 1, 5, mc("water", level=0))
    b.set(1, 0, 5, stone(b))
    for (x, z, f) in ((0, 5, "west"), (2, 5, "east"), (1, 4, "north"), (1, 6, "south")):
        b.set(x, 1, z, mc(p["wood"] + "_trapdoor", facing=f, half="bottom", open="true"))
    b.set(2, 1, 6, mc("lantern", hanging="false"))
    chest(b, 7, 1, 1, "south")
    b.set(8, 1, 1, mc("white_wool"))
    boots(b, 6, 1, 6)
    b.set(5, 1, 6, mc(p["wood"] + "_stairs", facing="south"))
    return b.done(3, 8)


def firs(p, seed=3160):
    """Young firs, some already dressed for the New Year."""
    b = Home(p, seed)
    for (x, z, h, lights) in ((2, 2, 4, False), (6, 2, 5, True), (10, 2, 3, False), (2, 6, 3, True), (10, 6, 4, True)):
        small_fir(b, x, z, h, lights=lights)
    dress(b, 0.06)
    for x in (0, 12):
        fence_line(b, x, 0, x, 8)
    fence_line(b, 1, 0, 11, 0)
    fence_line(b, 1, 8, 4, 8)
    fence_line(b, 8, 8, 11, 8)
    for x in (4, 8):
        b.fill(x, 1, 8, x, 3, 8, p["post"])
    for x in range(3, 10):
        b.set(x, 4, 8, mc(p["beam"], axis="x"))
    garland(b, 5, 7, 3, 8, 2)
    plaque(b, 8, 2, 9, "south", "firs")
    sled(b, 5, 4, load="hay")
    path(b, 5, 7, 8, 9)
    return b.done(6, 10)


def market_stall(p, seed=3170):
    """One trader, one lamp, one customer at a time."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 6)
    goods, colors = {"log": (CAKES, ("red", "white")), "frame": (POTS, ("green", "white"))}.get(p["wall"], (WOOL, ("yellow", "white")))
    stall(b, 4, 0, "south", goods, colors)
    b.set(7, 1, 1, mc("hay_block", axis="x"))
    b.set(7, 2, 1, mc("decorated_pot", facing="south"))
    b.set(8, 1, 1, mc("hay_block", axis="y"))
    small_fir(b, 0, 4, 2)
    lantern_post(b, 8, 4)
    b.set(1, 1, 1, mc("spruce_log", axis="y"))
    b.set(1, 2, 1, candles(3))
    return b.done(4, 6)


def icehouse(p, seed=3180):
    """A cellar under a mound: the ice of the winter keeps the meat of the summer."""
    b = Home(p, seed)
    turf = mc("grass_block", snowy="false")
    for y in range(0, 5):
        for x in range(-1, 11):
            for z in range(-1, 7):
                d = math.hypot((x - 4.5) / 5.4, (z - 3.2) / 4.9) ** 2 + (y / 5.2) ** 2
                if d <= 1:
                    b.set(x, y, z, turf)
    for (x, y, z) in list(b.cells):  # turf only where the sky is
        if (x, y + 1, z) in b.cells:
            b.set(x, y, z, mc(b.pick("dirt", "coarse_dirt")))
    for x in range(2, 8):
        for y in range(0, 4):
            b.set(x, y, 7, stone(b))
            if x in (2, 7) and y < 3:
                b.set(x, y, 6, stone(b))
    for x in range(3, 7):
        b.set(x, 4, 7, mc(p["step"] + "_slab", type="bottom"))
        for z in range(1, 7):
            b.set(x, 0, z, stone(b))
            b.air(x, 1, z, x, 2, z)
            b.set(x, 3, z, mc(whole(p["wood"])))
            if b.get(x, 4, z) is None:
                b.set(x, 4, z, turf)
    for (x, y, z) in ((3, 1, 1), (4, 1, 1), (5, 1, 1), (6, 1, 1), (3, 2, 1), (4, 2, 1), (6, 1, 2), (6, 2, 1), (3, 1, 2), (6, 1, 3), (6, 2, 2)):
        b.set(x, y, z, mc(b.pick("packed_ice", "blue_ice", "packed_ice")))
    for (x, y, z) in ((3, 1, 3), (3, 2, 2), (5, 2, 1)):
        b.set(x, y, z, mc("hay_block", axis="y"))
    chest(b, 3, 1, 5, "east")
    chest(b, 3, 1, 4, "east", "living/market")
    b.set(6, 1, 6, mc("decorated_pot", facing="west"))
    for y, half in ((1, "lower"), (2, "upper")):
        b.set(4, y, 7, mc(p["door"] + "_door", facing="north", half=half, hinge="left", open="false"))
    b.set(5, 2, 4, mc("lantern", hanging="true"))
    b.set(6, 2, 8, mc("wall_torch", facing="south"))
    path(b, 4, 4, 8, 9)
    return b.done(4, 9)


def kiln(p, seed=3190):
    """Charcoal is made slowly, under a crust of clay and turf."""
    b = Home(p, seed)
    patch(b, 0, 0, 9, 8, ("coarse_dirt", "gravel", "coarse_dirt", "black_concrete_powder"), 0.8)
    for y in range(1, 5):
        r = 3.3 - (y - 1) * 0.8
        for x in range(-1, 8):
            for z in range(-1, 8):
                if math.hypot(x - 3, z - 3) <= r:
                    b.set(x, y, z, mc(b.pick("packed_mud", "packed_mud", "coarse_dirt", "mud_bricks")))
    b.set(3, 4, 3, mc("hay_block", axis="y"))
    b.set(3, 5, 3, mc("campfire", lit="true", signal_fire="true", facing="north", waterlogged="false"))
    for (dx, dz, f) in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
        b.set(3 + dx, 5, 3 + dz, mc("mud_brick_stairs", facing=f))
    b.set(3, 1, 6, AIR)
    b.set(3, 1, 5, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    b.set(3, 2, 6, mc("mud_brick_slab", type="bottom"))
    for (x, y, z) in ((8, 1, 1), (8, 1, 2), (8, 1, 3), (8, 2, 1), (8, 2, 2)):
        b.set(x, y, z, mc("spruce_log", axis="x"))
    for (x, y, z) in ((8, 1, 7), (7, 1, 7), (8, 2, 7)):
        b.set(x, y, z, mc("coal_block" if y == 2 else "black_concrete_powder"))
    chest(b, 6, 1, 7, "south", "living/home")
    lantern_post(b, 0, 7)
    return b.done(4, 9)


def cemetery(p, seed=3200):
    """Even the winter has its graves; somebody lights the candles."""
    b = Home(p, seed)
    rail = p["footing"] + "_wall"
    for x in range(0, 9):
        for z in (0, 9):
            if z == 0 or x not in (3, 4, 5):
                b.set(x, 1, z, mc(rail))
    for z in range(1, 9):
        for x in (0, 8):
            b.set(x, 1, z, mc(rail))
    for x in (3, 5):  # the gate has a roof of its own
        b.fill(x, 1, 9, x, 3, 9, p["post"])
    b.set(4, 1, 9, mc(p["fence"] + "_fence_gate", facing="south", open="true"))
    roof(b, [("x", 3, 5, 9, 9, 4, "()")])
    for (x, z) in ((2, 2), (6, 2), (2, 5), (6, 5), (4, 2)):
        b.set(x, 1, z, mc(b.pick("chiseled_stone_bricks", "polished_andesite", "stone_bricks")))
        b.set(x, 2, z, mc(b.pick("stone_brick_slab", "andesite_slab", "stone_slab"), type="bottom"))
        b.set(x, 0, z + 1, mc("coarse_dirt"))
        b.set(x, 0, z + 2, mc("coarse_dirt"))
        if b.chance(0.7):
            b.set(x, 1, z + 1, candles(b.rng.randint(1, 3)))
        else:
            b.set(x, 1, z + 1, mc(b.pick("potted_poppy", "potted_spruce_sapling", "potted_wither_rose")))
    small_fir(b, 7, 8, 3)
    small_fir(b, 1, 8, 2)
    b.set(4, 1, 5, mc(rail))
    b.set(4, 2, 5, mc("lantern", hanging="false"))
    path(b, 4, 4, 6, 10)
    return b.done(4, 10)


def shrine(p, seed=3210):
    """A roof over a few candles, for those who set out."""
    b = Home(p, seed)
    for x in range(0, 5):
        for z in range(0, 5):
            b.set(x, 0, z, stone(b))
    for x in range(1, 4):
        for z in range(1, 4):
            b.set(x, 1, z, stone(b))
    for x in (1, 3):
        for z in (1, 3):
            b.fill(x, 2, z, x, 4, z, p["post"])
    for y in (2, 3, 4):
        b.set(2, y, 1, p["gable"])
    b.set(2, 3, 1, mc("blue_glazed_terracotta", facing="south"))
    b.set(2, 2, 2, mc(p["wood"] + "_stairs", facing="south", half="top"))
    b.set(2, 3, 2, candles(4))
    roof(b, [("z", 1, 3, 1, 3, 5, "<>", "s", "f")])
    b.set(2, 4, 3, mc(p["beam"], axis="x"))
    b.set(2, 4, 2, AIR)
    y = b.top(2, 2)
    b.set(2, y + 1, 2, mc(p["fence"] + "_fence"))
    b.set(2, y + 2, 2, mc("lantern", hanging="false"))
    b.set(2, 1, 4, mc(p["step"] + "_stairs", facing="north"))
    for x in (0, 4):
        b.set(x, 1, 4, mc("lantern", hanging="false"))
    bench(b, 5, 1, "east")
    return b.done(2, 5)


# name: (weight, how many a village may have, builder)
YARDS = {
    "rink": (2, 1, rink), "slide": (2, 1, slide), "fort": (2, 1, fort), "snowmen": (2, 1, snowmen), "playground": (1, 1, playground),
    "carousel": (1, 1, carousel), "sculptures": (1, 1, sculptures), "pond": (2, 1, pond), "woodyard": (3, 2, woodyard), "hayyard": (2, 2, hayyard),
    "well": (2, 2, well), "campfire": (3, 2, campfire), "coldframes": (3, 2, coldframes), "laundry": (2, 1, laundry), "firs": (2, 1, firs),
    "stall": (2, 2, market_stall), "icehouse": (1, 1, icehouse), "kiln": (1, 1, kiln), "cemetery": (1, 1, cemetery), "shrine": (1, 1, shrine),
}
