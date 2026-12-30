"""Around the huts of the living winter villages: the yard a village grows out of, the trails to its huts and the few things people keep
outside. Trails follow the ground column by column, so only things one block wide may stand on them; everything else is a rigid piece."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT, F, dead_tree, jigsaw, middle, sled
from structures_living import VOID, Home, base, bell_post, cairn, chest, door, fence_line, finish, heap, lawn, masonry, path, rail, snowfall, stone

TRAILS, LOTS, PLOTS, ROADSIDE = (F(f"living/{n}") for n in ("trails", "lots", "plots", "roadside"))  # aliases, see structures_living_datagen.py
SIZE = 11  # of a yard
WOODED, BARREN = {"spruce", "stumps"}, {"stones", "peat"}  # what only a land with trees has, and what only a land without


def fitting(things, p):
    """Yards, plots or small things without those that do not suit the land."""
    return {name: thing for name, thing in things.items() if name not in (BARREN if p.get("trees") else WOODED)}


# ------------------------------------------------------------------ yards
def yard(p, seed, arms):
    """Trodden ground, the snow thrown to its edge. Trails leave it like the arms of a mill: the huts at their ends keep out of each other's way."""
    b = Home(p, seed)
    c, k, last = SIZE // 2, SIZE // 4, SIZE - 1
    for x in range(SIZE):
        for z in range(SIZE):
            if math.hypot(x - c, z - c) < c - 1.3:
                path(b, x, x, z, z)
    out = {"n": (last - k, 0, "north"), "e": (last, last - k, "east"), "s": (k, last, "south"), "w": (0, k, "west")}
    b.arms = [out[a] for a in arms]
    for x, z, side in b.arms:
        dx, dz = OUT[side]
        for i in range(k + 2):
            for d in (-1, 0, 1):
                xx, zz = x - dx * i + d * dz, z - dz * i + d * dx
                path(b, xx, xx, zz, zz, 0.3 if d else 1)
    if len(arms) > 3:
        b.mob(8, 1, 6, "iron_golem")
    return b


def closed(b):
    """Banks of snow around the yard, then the exits: a trail fits only where the piece ends right behind its arm."""
    c, last = SIZE // 2, SIZE - 1
    for cell in [cell for cell in b.cells if not (0 <= cell[0] <= last and 0 <= cell[2] <= last)]:
        del b.cells[cell]
    for x in range(SIZE):
        for z in range(SIZE):
            if math.hypot(x - c, z - c) < c - 0.2:
                heap(b, x, z, x, z, keep=0.75)
    lawn(b, 0, 0, last, last)
    snowfall(b, (0, 0, last, last))
    for x, z, side in b.arms:
        jigsaw(b, x, 1, z, side, F("yard"), F("trail"), TRAILS, priority=3)
    return b.done()


def fire(b, x, z):
    """Everybody's fire. Over a bale of hay its smoke rises like a pillar, that is what one sees of the village first."""
    b.set(x, 0, z, mc("hay_block", axis="y"))
    b.set(x, 1, z, mc("campfire", lit="true", signal_fire="true", facing="north", waterlogged="false"))
    middle(b, x, z + 1)


def logs(b, *spots):
    """To sit on: logs, or flat stones where there are no trees."""
    for x, z, axis in spots:
        b.set(x, 1, z, mc("stripped_spruce_log", axis=axis) if b.p.get("trees") else mc(b.pick("cobblestone_slab", "andesite_slab"), type="bottom"))


def bare(p, arms):
    b = yard(p, 1800, arms)
    fire(b, 5, 5)
    logs(b, (3, 5, "z"), (3, 6, "z"), (5, 7, "x"), (6, 7, "x"), (7, 4, "z"))
    bell_post(b, 4, 2)
    return closed(b)


def lee(p, arms):
    """Turf on three sides, a bench under it, the fire in front."""
    b = yard(p, 1801, arms)
    fire(b, 5, 5)
    b.fill(3, 1, 9, 6, 2, 9, mc("mix_turf"))
    for x in (3, 6):
        b.fill(x, 1, 8, x, 2, 8, mc("mix_turf"))
    b.fill(3, 3, 8, 6, 3, 9, mc("mix_turf"))
    for x in range(3, 7):
        b.set(x, 3, 7, mc(p["cap"] + "_slab", type="top"))
    for x in (4, 5):
        b.set(x, 1, 8, mc(p["wood"] + "_stairs", facing="south"))
    logs(b, (3, 4, "z"), (7, 5, "z"))
    bell_post(b, 4, 2)
    return closed(b)


def spruce(p, arms):
    """The tree nobody cut down when the frost came. It has been dead for years, and the bell hangs from it."""
    b = yard(p, 1802, arms)
    fire(b, 5, 5)
    dead_tree(b, 3, 3, 7)
    b.set(4, 4, 3, mc("spruce_log", axis="x"))
    b.set(4, 3, 3, mc("bell", attachment="ceiling", facing="north", powered="false"))
    logs(b, (3, 6, "z"), (6, 7, "x"), (7, 7, "y"))
    return closed(b)


def boulder(p, arms):
    """A rock older than the winter, with the fire in its lee."""
    b = yard(p, 1803, arms)
    fire(b, 5, 5)
    for x in range(3, 7):
        for z in range(1, 4):
            for y in range(1, 4):
                if math.hypot((x - 4.5) / 2.1, (z - 2) / 1.7, (y - 1) / 2.9) < 1:
                    b.set(x, y, z, stone(b))
    logs(b, (3, 5, "z"), (3, 6, "z"), (7, 5, "z"))
    bell_post(b, 5, 8)
    return closed(b)


def windbreak(p, arms):
    """Blocks of snow set up against the wind, higher than a man."""
    b = yard(p, 1804, arms)
    fire(b, 5, 5)
    for x, z, h in ((3, 7, 1), (3, 8, 2), (4, 8, 2), (5, 8, 2), (6, 8, 2), (6, 7, 1), (2, 4, 1), (2, 5, 2), (2, 6, 2)):
        b.fill(x, 1, z, x, h, z, mc("snow_block"))
    logs(b, (4, 7, "x"), (5, 7, "x"), (3, 5, "z"))
    bell_post(b, 4, 2)
    return closed(b)


def stones(p, arms):
    """Stones somebody raised long before the winter. They say where the village is when everything else has blown over."""
    b = yard(p, 1805, arms)
    fire(b, 5, 5)
    for x, z, h in ((3, 2, 3), (5, 1, 2), (2, 5, 2), (8, 3, 1)):
        for y in range(1, h + 1):
            b.set(x, y, z, stone(b))
    b.set(3, 4, 2, mc("cobblestone_wall"))
    logs(b, (3, 6, "z"), (5, 7, "x"), (7, 5, "z"))
    bell_post(b, 5, 8)
    return closed(b)


YARDS = {"bare": bare, "lee": lee, "spruce": spruce, "boulder": boulder, "windbreak": windbreak, "stones": stones}


# ------------------------------------------------------------------ trails
def trail(p, seed, length, end=None, side=None, thing=None, wind=0):
    """A trail along x, the snow shovelled to both sides of it. Every few steps there is a post: in a blizzard people go from one to the next.
    `end` is the pool of what it leads to; `side` is (x, side) of one more hut, `thing` of something small. `wind` bends it."""
    b = Home(p, seed)
    start, last = 1 + max(0, -wind), 2 + abs(wind)
    row = {"north": 0, "south": last}
    at = [start + round(wind * x / (length - 1)) for x in range(length)]
    for x, z in enumerate(at):
        fades = 1 if end else min(1, (length + 1 - x) / 5)
        for dz in (0, -1, 1):
            path(b, x, x, z + dz, z + dz, fades * (0.3 if dz else 1))
    lots = [(x, s, pool) for spot, pool in ((side, LOTS), (thing, ROADSIDE)) if spot for x, s in (spot,)]
    for x, s, _ in lots:
        path(b, x, x, min(row[s], at[x]), max(row[s], at[x]))
    for i, x in enumerate(range(2, length - 1, 4)):
        z = at[x] + (1 if (i + seed) % 2 else -1)
        if (x, z) not in b.trodden and all(abs(x - other) > 1 for other, _, _ in lots):
            b.fill(x, 1, z, x, 2, z, mc(p["wood"] + "_fence"))
            if i % 2 == 0:
                b.set(x, 3, z, mc("torch"))
    for x, z in enumerate(at):
        for dz in (-1, 1):
            if (x, z + dz) not in b.trodden and b.get(x, 1, z + dz) is None:
                b.set(x, 1, z + dz, mc("snow", layers=b.rng.randint(2, 6)))
    jigsaw(b, 0, 1, start, "west", F("trail"), F("yard"), "minecraft:empty", VOID)
    if end:
        jigsaw(b, length - 1, 1, at[-1], "east", F("lot"), F("building_entrance"), end, VOID, priority=2)
    for x, s, pool in lots:
        jigsaw(b, x, 1, row[s], s, F("lot"), F("building_entrance"), pool, VOID, priority=1 if pool == LOTS else 0)
    return b.done()


# what a trail leads to: {kind: (weight, builders)}
TRAIL = {
    "hut": (3, [lambda p: trail(p, 1700, 6, LOTS), lambda p: trail(p, 1701, 9, LOTS, thing=(4, "north"), wind=1),
                lambda p: trail(p, 1702, 8, LOTS, thing=(3, "south"), wind=-1)]),
    "bend": (3, [lambda p: trail(p, 1703, 13, side=(9, "north"), thing=(4, "south"), wind=2),
                 lambda p: trail(p, 1704, 13, side=(9, "south"), thing=(4, "north"), wind=-2)]),
    "two": (4, [lambda p: trail(p, 1705, 15, LOTS, side=(8, "north"), thing=(5, "south"), wind=2),
                lambda p: trail(p, 1706, 15, LOTS, side=(8, "south"), thing=(5, "north"), wind=-2)]),
    "plot": (2, [lambda p: trail(p, 1707, 5, PLOTS), lambda p: trail(p, 1708, 7, PLOTS, wind=1)]),
}


def lost(p):
    """Where nothing could be built a few steps lead into the snow."""
    return trail(p, 1709, 5)


# ------------------------------------------------------------------ what belongs to everybody
def plot(b, ground, way):
    """`ground` is everything a piece covers, its last row lies at the trail; `way` is the column in which one comes in."""
    b.room = dict(ground=ground, way=way)
    return finish(b)


def pen(p, animal):
    """Two animals behind a fence, a roof of turf over one side."""
    b = Home(p, 3000)
    for x in range(1, 6):
        for z in range(1, 5):
            b.set(x, 0, z, mc(b.pick("coarse_dirt", "podzol", "coarse_dirt", "rooted_dirt")))
            b.trodden.add((x, z))
    b.fill(0, 1, 0, 6, 2, 0, mc("mix_turf"))
    b.fill(0, 3, 0, 6, 3, 1, mc("mix_turf"))
    for x in range(0, 7):
        b.set(x, 3, 2, mc(p["cap"] + "_slab", type="top"))
    for x in (0, 6):
        b.fill(x, 1, 1, x, 2, 1, mc("mix_turf"))
        fence_line(b, x, 2, x, 5)
        b.set(x, 2, 2, mc(p["wood"] + "_fence"))
    fence_line(b, 0, 5, 6, 5, gate=(3, 5))
    for x in (2, 4):
        b.mob(x, 1, 3, animal)
    path(b, 3, 3, 6, 7)
    return plot(b, (-1, -1, 7, 7), 3)


def icehole(p, seed=3010):
    """A hole in the ice, a wall of snow against the wind, and patience."""
    b = Home(p, seed)
    for x in range(0, 8):
        for z in range(0, 7):
            if math.hypot((x - 3.5) / 4, (z - 3) / 3.5) <= 1:
                b.set(x, 0, z, mc("packed_ice"))
                b.trodden.add((x, z))
    b.set(3, 0, 3, mc("light", level=0, waterlogged="true"))  # water inside of another block does not freeze
    b.set(4, 1, 2, mc(p["wood"] + "_fence"))
    b.set(4, 2, 2, mc("torch"))
    logs(b, (3, 4, "x"))
    for x, h in ((1, 1), (2, 2), (3, 2), (4, 1)):
        b.fill(x, 1, 0 if x > 1 else 1, x, h, 0 if x > 1 else 1, mc("snow_block"))
    fish(b, 5, 7, 4)
    path(b, 3, 3, 7, 8)
    return plot(b, (-1, -1, 8, 8), 3)


def fish(b, x0, x1, z):
    """Split fish on a board: the wind makes it hard as wood."""
    for x in range(x0, x1 + 1):
        b.set(x, 3, z, mc("spruce_slab", type="bottom"))
        if x in (x0, x1):
            b.fill(x, 1, z, x, 2, z, mc(b.p["wood"] + "_fence"))
        elif b.chance(0.85):
            b.set(x, 2, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))


def graves(p, seed=3020):
    """The ground is frozen, so stones are heaped over the dead. The last one lies here since this winter."""
    b = Home(p, seed)
    for x, z in ((0, 0), (3, 0), (6, 1), (1, 4)):
        fresh = x == 6
        b.set(x, 1, z, stone(b))
        b.set(x, 2, z, mc("cobblestone_wall") if fresh else mc(b.pick("cobblestone_slab", "andesite_slab"), type="bottom"))
        for d in (1, 2):
            b.set(x, 0, z + d, mc("coarse_dirt"))
            b.set(x, 1, z + d, mc("cobblestone_slab", type="bottom") if fresh or b.chance(0.5) else mc("gravel"))
    b.set(5, 0, 2, mc("coarse_dirt"))
    b.trodden |= {(5, 2), (5, 3), (5, 1)}
    b.set(5, 1, 2, mc("candle", candles=2, lit="true", waterlogged="false"))
    path(b, 4, 4, 3, 7, 0.8)
    return plot(b, (-1, -1, 7, 7), 4)


def cellar(p, seed=3030):
    """Mushrooms need neither sun nor warmth, only somebody who keeps the frost out."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 4, -1)
    masonry(b, 0, 0, 4, 4, 0, 0)
    masonry(b, 0, 0, 4, 4, 1, 1)
    b.fill(0, 2, 0, 4, 2, 4, mc("mix_turf"))
    b.fill(1, 3, 1, 3, 3, 3, mc("mix_turf"))
    for i in range(0, 5):
        for x, z in ((-1, i), (5, i), (i, -1)):
            b.set(x, 1, z, mc("mix_turf"))
    for x in (1, 3):
        for z in (1, 2, 3):
            if b.chance(0.75):
                b.set(x, -1, z, mc("podzol", snowy="false"))
                b.set(x, 0, z, mc(b.pick("brown_mushroom", "brown_mushroom", "red_mushroom")))
    door(b, 2, 0, 4, "south")
    for x in (1, 3):
        for z in (5, 6):
            b.set(x, 0, z, stone(b))
        b.set(x, 1, 5, stone(b))
    b.set(2, -1, 5, mc("gravel"))
    b.set(2, -1, 6, stone(b))
    b.fill(2, 0, 5, 2, 2, 5, AIR)
    b.set(2, 0, 6, mc("cobblestone_stairs", facing="south"))
    b.trodden |= {(2, 5), (2, 6), (2, 7)}
    return plot(b, (-3, -3, 7, 7), 2)


def stumps(p, seed=3040):
    """What the frost killed is cut down piece by piece."""
    b = Home(p, seed)
    for x, z in ((0, 1), (4, 0), (6, 3), (1, 5)):
        b.set(x, 1, z, mc("spruce_log", axis="y"))
    for x in range(1, 5):
        b.set(x, 1, 3, mc("stripped_spruce_log" if x > 2 else "spruce_log", axis="x"))
    brush(b, 5, 5)
    path(b, 3, 5, 4, 5, 0.7)
    path(b, 3, 3, 6, 7)
    return plot(b, (-1, -1, 7, 7), 3)


def peat(p, seed=3050):
    """No trees, so they burn the ground itself: cut below the snow and stacked for the wind to dry."""
    b = Home(p, seed)
    for x in range(4, 7):  # where it was cut
        for z in range(0, 3):
            b.set(x, -1, z, mc(b.pick("packed_mud", "coarse_dirt")))
            b.set(x, 0, z, AIR if x > 4 or z else mc("coarse_dirt"))
            b.trodden.add((x, z))
    for x, z, h in ((0, 0, 2), (0, 1, 2), (1, 0, 1), (2, 3, 1), (2, 4, 2), (3, 4, 1)):
        for y in range(1, h + 1):
            b.set(x, y, z, mc(b.pick("packed_mud", "packed_mud", "mud_bricks")))
    path(b, 3, 5, 3, 3, 0.8)
    path(b, 4, 4, 4, 7)
    return plot(b, (-1, -1, 7, 7), 4)


def brush(b, x, z):
    """Brushwood, burnt before the logs."""
    for dx, dz, h in ((0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
        b.fill(x + dx, 1, z + dz, x + dx, h, z + dz, mc("mangrove_roots", waterlogged="false"))


# {name: (weight, builder)}, a village has each kind (the name up to "_") at most once
PLOT = {"pen_sheep": (2, lambda p: pen(p, "sheep")), "pen_pig": (1, lambda p: pen(p, "pig")), "pen_cow": (1, lambda p: pen(p, "cow")),
        "icehole": (4, icehole), "cellar": (4, cellar), "graves": (3, graves), "stumps": (2, stumps), "peat": (3, peat)}


# ------------------------------------------------------------------ small things beside a trail
def trunk(b):
    return mc("spruce_log", axis="y") if b.p.get("trees") else stone(b)


def side_fish(p):
    b = Home(p, 1720)
    fish(b, 0, 4, 1)
    return plot(b, (-1, 0, 5, 3), 2)


def side_hides(p):
    b = Home(p, 1721)
    rail(b, 0, 0, "west", "brown", "light_gray")
    rail(b, 3, 0, "east", None, "gray", "brown")
    return plot(b, (-2, -1, 5, 3), 2)


def side_brush(p):
    b = Home(p, 1722)
    brush(b, 0, 0)
    b.set(3, 1, 1, trunk(b))
    return plot(b, (-1, -1, 4, 3), 2)


def side_cairn(p):
    b = Home(p, 1723)
    cairn(b, 1, 1, 4)
    b.set(2, 1, 1, stone(b))
    return plot(b, (-1, -1, 3, 3), 1)


def side_sled(p):
    b = Home(p, 1724)
    sled(b, 0, 0, p["wood"], "hay")
    b.set(1, 2, 1, mc("mangrove_roots", waterlogged="false"))
    return plot(b, (-1, -1, 3, 6), 1)


def side_snow(p):
    """A wall of snow where the wind is worst."""
    b = Home(p, 1725)
    for x, z, h in ((0, 1, 1), (1, 0, 2), (2, 0, 2), (3, 0, 2), (4, 1, 1)):
        b.fill(x, 1, z, x, h, z, mc("snow_block"))
    return plot(b, (-1, -1, 5, 3), 2)


def side_store(p):
    """Food out of reach of the wolves: a box on a trunk or a stack of stones, rungs up to it."""
    b = Home(p, 1726)
    for y in (1, 2, 3):
        b.set(1, y, 1, trunk(b))
    for x in range(3):
        for z in range(3):
            b.set(x, 4, z, mc("spruce_slab", type="top"))
            b.set(x, 6, z, mc("spruce_slab", type="bottom"))
            if (x, z) not in ((1, 1), (1, 2)):
                b.set(x, 5, z, mc("spruce_planks"))
    chest(b, 1, 5, 1, "south", "living/store")
    b.set(1, 4, 1, mc("spruce_planks"))
    for y in range(1, 5):
        b.set(1, y, 2, mc("ladder", facing="south", waterlogged="false"))
    return plot(b, (-1, -1, 3, 4), 1)


# {name: (weight, builder)}, a village has each at most once
THINGS = {"fish": (3, side_fish), "hides": (2, side_hides), "brush": (3, side_brush), "cairn": (2, side_cairn), "sled": (2, side_sled),
          "snow": (2, side_snow), "store": (3, side_store)}
