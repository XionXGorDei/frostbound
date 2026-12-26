"""Homes of the coal town: brick or slate below green copper, bay windows, parapets, a chimney for every stove. The plans of the taiga work here
as well, these are the ones that only a town builds."""
from ruins_datagen import AIR, mc
from structures_living import (WHOLE_STAIRS, Home, base, bed, chest, cone, door, dormer, fireplace, flue, folk, lamp, leanto, lift, path, pech, porch,
                               roof, rug, seat, shelf, steps, stone, storey, stove, table, tent, walls, whole, win)
from structures_living_settler import GIRDER


def bay(b, x0, x1, z, y):
    """A bay window before the wall in row z - 1: a sill at y, two rows of panes on it, a little roof of its own."""
    p = b.p
    for x in range(x0, x1 + 1):
        b.set(x, y - 1, z, mc(p["trim"] + "_stairs", facing="north", half="top"))
        b.set(x, y, z, mc(whole(p["trim"])))
        b.fill(x, y + 1, z, x, y + 2, z, mc(p.get("pane", "glass_pane")))
        b.set(x, y + 3, z, mc(p["roof"] + "_stairs", facing="north"))
        if x0 < x < x1:
            b.air(x, y + 1, z - 1, x, y + 2, z - 1)


def coping(b, x, z, y):
    """Carries a wall from y through the roof and covers it with stone."""
    top = max(b.top(x, z), y)
    b.fill(x, y, z, x, top, z, b.p["gable"])
    b.set(x, top + 1, z, mc(b.p["step"] + "_slab", type="bottom"))


def ceiling(b, x0, z0, x1, z1, y):
    """The floor of an attic, thin enough to leave three blocks below it."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, y, z, mc(b.p["lining"] + "_slab", type="top"))


def skylight(b, cx, z0, z1, y):
    """A raised ridge with panes on both sides, as workshops have it; y is the height of the roof next to its ridge."""
    p = b.p
    for z in range(z0, z1 + 1):
        ends = z in (z0, z1)
        for x, up in ((cx - 1, "east"), (cx + 1, "west")):
            b.set(x, y, z, mc(whole(p["trim"])))
            b.set(x, y + 1, z, mc(whole(p["trim"]) if ends else p.get("pane", "glass_pane")))
            b.set(x, y + 2, z, mc(p["roof"] + "_stairs", facing=up))
        b.fill(cx, y, z, cx, y + 1, z, p["gable"] if ends else AIR)
        b.set(cx, y + 2, z, mc(p["lining"] + "_slab", type="top"))
        b.set(cx, y + 3, z, mc(p["roof"] + "_slab", type="bottom"))


# ------------------------------------------------------------------ homes
def tower_flat(p, seed=6150):
    """Three rooms on top of one another, for ground near the heat is dear."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 6)
    for y in (2, 6, 10):
        walls(b, 0, 0, 6, 6, y, y + 2)
    for y in (5, 9):
        storey(b, 0, 0, 6, 6, y)
    tent(b, 0, 0, 6, 6, 13, 1)
    bay(b, 2, 4, 7, 6)
    door(b, 3, 2, 6, "south")
    steps(b, 2, 4, 7)
    for x in (1, 5):
        win(b, x, 3, 6, "south", shutters=False)
        win(b, x, 11, 0, "north", shutters=False)
    win(b, 2, 11, 6, "south", 3, trim="both")
    for x, y, side in ((0, 3, "west"), (0, 11, "west"), (6, 7, "east"), (6, 11, "east")):
        win(b, x, y, 3, side)
    win(b, 5, 7, 0, "north", shutters=False)
    stove(b, 3, 1)
    lift(b, 5, 2, 4, "north", 4)
    lift(b, 1, 6, 4, "north", 4)
    chest(b, 1, 2, 1, "south")
    table(b, 1, 2, 3, "cloth")
    seat(b, 1, 2, 4, "south")
    b.put(3, 7, 6, mc("potted_fern"))
    bed(b, 3, 6, 4, "south")
    for x in (4, 5):
        bed(b, x, 10, 4, "south")
    table(b, 5, 10, 1, "cloth")
    seat(b, 5, 10, 2, "south")
    for y in (4, 8, 12):
        lamp(b, 3, y, 3)
    folk(b, (2, 2, 3), (2, 6, 3), child=(3, 10, 3))
    return b.done(3)


def rowhouse(p, seed=6160):
    """Two homes below one roof, the walls between the neighbours stand out above it."""
    b = Home(p, seed)
    base(b, 0, 0, 12, 8)
    walls(b, 0, 0, 12, 8, 2, 4, ((6,), ()))
    b.fill(6, 2, 1, 6, 4, 7, p["board"])
    roof(b, [("x", 0, 12, 0, 8, 5, "")], pitch="sfs")
    ceiling(b, 1, 1, 11, 7, 5)
    for x in (0, 6, 12):
        for z in range(0, 9):
            coping(b, x, z, 5)
    for x, side in ((0, "west"), (12, "east")):
        for y in (3, 7):
            win(b, x, y, 4, side, trim=None, shutters=False)
    for i in (0, 1):
        def at(x):
            return 12 - x if i else x
        door(b, at(2), 2, 8, "south", "right" if i else "left")
        win(b, at(4), 3, 8, "south")
        win(b, at(3), 3, 0, "north")
        dormer(b, at(3), 8, 6, h=2)
        stove(b, at(5), 1)
        lift(b, at(1), 2, 5, "north", 4)
        chest(b, at(4), 2, 1, "south")
        table(b, at(5), 2, 4, "cloth")
        seat(b, at(5), 2, 5, "south")
        lamp(b, at(3), 4, 4)
        for x in (4, 5):
            bed(b, at(x), 6, 4, "south")
        lamp(b, at(3), 8, 4)
        folk(b, (at(3), 2, 3))
    steps(b, 1, 3, 9)
    steps(b, 9, 11, 9)
    folk(b, child=(3, 6, 4))
    return b.done(6)


def barrack(p, seed=6170):
    """Beds along both walls, a stove between them and daylight from the ridge."""
    b, c = Home(p, seed), 4
    base(b, 0, 0, 8, 11)
    walls(b, 0, 0, 8, 11, 2, 4, ((), (4, 7)))
    roof(b, [("z", 0, 11, 0, 8, 5, "<>")])
    skylight(b, c, 2, 9, 8)
    door(b, c, 2, 11, "south")
    steps(b, 3, 5, 12)
    for x in (2, 6):
        win(b, x, 3, 11, "south")
        win(b, x, 3, 0, "north")
    win(b, c, 6, 11, "south", h=2, shutters=False)
    for z in (2, 9):
        win(b, 0, 3, z, "west")
        win(b, 8, 3, z, "east")
    stove(b, c, 5)
    for x in (1, 7):
        for z in (3, 6, 9):
            bed(b, x, 2, z, "north")
    chest(b, 1, 2, 1, "south")
    chest(b, 7, 2, 1, "south")
    table(b, c, 2, 8, "cloth")
    seat(b, 3, 2, 8, "west")
    seat(b, 5, 2, 8, "east")
    for z in (3, 7):
        lamp(b, c, 5, z)
    folk(b, (2, 2, 4), (6, 2, 5), (4, 2, 3))
    return b.done(c)


def boiler_cottage(p, seed=6180):
    """The stoker lives beside the boiler: never cold, never quiet."""
    b, cx, cz = Home(p, seed), 9, 4
    base(b, 0, 0, 6, 7)
    walls(b, 0, 0, 6, 7, 2, 4)
    roof(b, [("z", 0, 7, 0, 6, 5, "<>")], pitch="sf")
    door(b, 2, 2, 7, "south")
    steps(b, 1, 3, 8)
    win(b, 4, 3, 7, "south")
    win(b, 3, 6, 7, "south", h=2, shutters=False)
    win(b, 0, 3, 3, "west", 2)
    win(b, 2, 3, 0, "north", 2)
    stove(b, 5, 1)
    for x in (1, 2):
        bed(b, x, 2, 2, "north")
    chest(b, 1, 2, 5, "east")
    table(b, 5, 2, 4, "cloth")
    seat(b, 5, 2, 5, "south")
    seat(b, 5, 2, 3, "north")
    lamp(b, 3, 5, 4)
    rug(b, 2, 4, 3, 5, 2)
    b.vcyl(cx, cz, 0, 1, 2.3, lambda y: stone(b), mc("bricks"))
    b.vcyl(cx, cz, 2, 7, 2.3, lambda y: mc(p["sheet"][y in (3, 6)]), mc("bricks"))
    cone(b, cx, cz, 2.4, 8, family=p["sheet"][1])
    b.fill(cx, 8, cz, cx, 11, cz, mc(p["flue"]))
    flue(b, cx, cz, 10, 1)
    b.set(cx, 2, cz + 2, mc("furnace", facing="south", lit="true"))
    for y in (4, 5):
        b.set(cx, y, cz + 2, mc("waxed_oxidized_copper_grate"))
    for x, z, h in ((cx + 1, cz + 3, 1), (cx + 2, cz + 3, 2), (cx + 2, cz + 4, 1)):
        b.set(x, 0, z, stone(b))
        b.fill(x, 1, z, x, h, z, mc("black_concrete_powder"))
    folk(b, (3, 2, 3))
    return b.done(2)


def mansard(p, seed=6190):
    """Somebody here has done well: a pillared porch and two windows in the roof."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 8)
    walls(b, 0, 0, 10, 8, 2, 4)
    roof(b, [("x", 0, 10, 0, 8, 5, "<>"), porch(b, 5, 9, 1, post=p["post"]) + ("s", "s")], pitch="ffsh")
    ceiling(b, 1, 1, 9, 7, 5)
    for x in (2, 8):
        dormer(b, x, 8, 7)
    door(b, 5, 2, 8, "south")
    for x in (1, 8):
        win(b, x, 3, 8, "south", 2)
        win(b, x, 3, 0, "north", 2)
    for x, side in ((0, "west"), (10, "east")):
        win(b, x, 7, 4, side, h=2, shutters=False)
    win(b, 10, 3, 4, "east", 2)
    pech(b, 4, 1, 2)
    lift(b, 1, 2, 6, "north", 4)
    chest(b, 9, 2, 1, "south")
    b.fill(9, 2, 2, 9, 3, 2, mc("bookshelf"))
    table(b, 8, 2, 5, "cloth")
    seat(b, 8, 2, 4, "north")
    seat(b, 8, 2, 6, "south")
    rug(b, 3, 4, 6, 6, 2)
    lamp(b, 5, 4, 5)
    for x in (6, 7, 9):
        bed(b, x, 6, 3, "north")
    shelf(b, 3, 3, 6, 2, "south")
    lamp(b, 5, 8, 4)
    folk(b, (3, 2, 5), (4, 6, 4), child=(7, 6, 5))
    return b.done(5)


def turret(p, seed=6200):
    """A corner house with a round room to sit in and look up and down the street."""
    b, cx, cz = Home(p, seed), 2, 7
    base(b, 2, 0, 10, 7)
    walls(b, 2, 0, 10, 7, 2, 4)
    roof(b, [("x", 2, 10, 0, 7, 5, "<>")], pitch="sf")
    b.vcyl(cx, cz, 0, 1, 2.4, lambda y: stone(b), mc(p["floor"]))
    b.vcyl(cx, cz, 2, 9, 2.4, lambda y: stone(b) if y in (5, 9) else p["fill"])
    b.fill(1, 5, 6, 3, 5, 8, mc(whole(p["wood"])))
    for x, z in ((3, 5), (4, 6)):
        b.air(x, 2, z, x, 4, z)
    cone(b, cx, cz, 3.4, 10, "sf", tip="lightning_rod")
    win(b, 1, 3, 9, "south", 3, shutters=False)
    win(b, 0, 3, 6, "west", 3, shutters=False)
    for x, z, side in ((2, 9, "south"), (0, 7, "west"), (4, 7, "east")):
        win(b, x, 7, z, side, h=2, shutters=False)
    door(b, 7, 2, 7, "south")
    steps(b, 6, 8, 8)
    path(b, 6, 8, 9, 10)
    win(b, 9, 3, 7, "south", shutters=False)
    win(b, 10, 3, 4, "east", 2)
    win(b, 5, 3, 0, "north", 2)
    pech(b, 7, 1, 2)
    for x in (3, 4):
        bed(b, x, 2, 2, "north")
    chest(b, 9, 2, 5, "west")
    table(b, 2, 2, 7, "cloth")
    seat(b, 1, 2, 7, "west")
    seat(b, 2, 2, 8, "south")
    lamp(b, 2, 4, 7)
    lamp(b, 2, 8, 7)
    lamp(b, 6, 4, 4)
    rug(b, 5, 3, 7, 5, 2)
    folk(b, (5, 2, 4), (3, 2, 6))
    return b.done(7)


def loft(p, seed=6210):
    """A warehouse without wares. People moved in, and the hoist brings up their firewood."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 9)
    for y in (2, 6):
        walls(b, 0, 0, 6, 9, y, y + 2, ((), (5,)))
    storey(b, 0, 0, 6, 9, 5)
    roof(b, [("z", 0, 9, 0, 6, 9, "<")])
    for x in range(0, 7):
        coping(b, x, 9, 9)
    door(b, 3, 2, 9, "south")
    steps(b, 2, 4, 10)
    leanto(b, 2, 4, 10, 4, "south", 1)
    for x in (1, 5):
        win(b, x, 3, 9, "south", shutters=False)
        win(b, x, 7, 0, "north", shutters=False)
    win(b, 2, 7, 9, "south", 3, 2)
    win(b, 3, 10, 9, "south", shutters=False)
    for z in (2, 7):
        win(b, 6, 3, z, "east")
        for x, side in ((0, "west"), (6, "east")):
            win(b, x, 7, z, side)
    for z in (10, 11):
        b.set(3, 11, z, mc(p["beam"], axis="z"))
    b.fill(3, 9, 11, 3, 10, 11, mc("chain", axis="y"))
    b.set(3, 8, 11, mc("spruce_wood", axis="x"))
    stove(b, 5, 1)
    lift(b, 1, 2, 6, "north", 4)
    chest(b, 3, 2, 1, "south")
    table(b, 4, 2, 5, "cloth")
    seat(b, 4, 2, 4, "north")
    seat(b, 4, 2, 6, "south")
    lamp(b, 3, 4, 7)
    for x in (4, 5):
        bed(b, x, 6, 6, "south")
    shelf(b, 5, 5, 6, 3, "west")
    lamp(b, 3, 8, 5)
    folk(b, (3, 2, 7), (3, 6, 5))
    return b.done(3)


def arches(p, seed=6220):
    """Two homes below a viaduct that carries nothing but pipes any more."""
    b, stair = Home(p, seed), WHOLE_STAIRS.get(p["flue"], p["step"]) + "_stairs"
    b.fill(0, 0, 0, 12, 6, 8, p["gable"])
    for x in range(0, 13):
        for z in range(0, 9):
            b.set(x, 7, z, stone(b))
            if z in (0, 8):
                b.set(x, 8, z, mc(p["footing"] + "_wall"))
    for x0 in (1, 7):
        x1, c = x0 + 4, x0 + 2
        b.air(x0, 1, 0, x1, 4, 8)
        b.air(x0 + 1, 5, 0, x1 - 1, 5, 8)
        for z in range(0, 9):
            b.set(x0, 5, z, mc(stair, facing="west", half="top"))
            b.set(x1, 5, z, mc(stair, facing="east", half="top"))
        b.set(c, 6, 8, stone(b))
        b.fill(x0, 0, 0, x1, 0, 8, stone(b))
        b.fill(x0, 0, 2, x1, 0, 6, mc(p["floor"]))
        for z in (1, 7):
            b.fill(x0, 1, z, x1, 4, z, mc(whole(p["wood"])))
            b.fill(x0 + 1, 5, z, x1 - 1, 5, z, mc(p.get("pane", "glass_pane")))
        door(b, c, 1, 7, "south")
        for x in (x0, x1):
            win(b, x, 2, 7, "south", shutters=False)
        win(b, c, 2, 1, "north", shutters=False)
        stove(b, x1, 2, 1)
        chest(b, c, 1, 2, "south")
        bed(b, x0, 1, 3, "north")
        table(b, x1, 1, 4, "cloth")
        seat(b, x1, 1, 5, "south")
        shelf(b, x0, x0, 2, 6, "north")
        lamp(b, c, 5, 4)
        folk(b, (c, 1, 4))
    for x in range(0, 13):
        b.set(x, 9, 4, mc(GIRDER, axis="x") if x % 4 == 2 else mc(p["sheet"][1]))
        b.set(x, 8, 6, mc(GIRDER, axis="x"))
        if x % 4 == 2:
            b.set(x, 8, 4, stone(b))
    for x in (0, 12):  # where the arches beyond have fallen
        for z in range(0, 9):
            for y in range(8 - b.rng.randint(0, 2), 9):
                if z not in (4, 6):
                    b.cells.pop((x, y, z), None)
    return b.done(9)


def chimney_house(p, seed=6230):
    """The works are gone, but their chimney still draws."""
    b, cx, cz = Home(p, seed), 9, 3
    base(b, 0, 0, 6, 8)
    walls(b, 0, 0, 6, 8, 2, 4)
    roof(b, [("z", 0, 8, 0, 6, 5, "<>")])

    def shaft(y):
        return stone(b) if y < 3 or y in (10, 16) else p["gable"]
    b.vcyl(cx, cz, 0, 10, 2.3, shaft, mc("bricks"))
    b.vcyl(cx, cz, 11, 17, 1.5, shaft, mc("bricks"))
    b.vcyl(cx, cz, 16, 16, 2.3, shaft, mc("bricks"))
    b.set(cx, 17, cz, mc("campfire", lit="true", signal_fire="true", facing="north", waterlogged="false"))
    for y in range(3, 18):
        b.set(cx, y, cz + (3 if y < 11 or y == 16 else 2), mc("ladder", facing="south"))
    fireplace(b, 7, cz, "east", 2)
    door(b, 3, 2, 8, "south")
    steps(b, 2, 4, 9)
    for x in (1, 5):
        win(b, x, 3, 8, "south", shutters=False)
    win(b, 3, 6, 8, "south", shutters=False)
    win(b, 0, 3, 5, "west", 2)
    win(b, 2, 3, 0, "north", 2)
    for x in (1, 3):
        bed(b, x, 2, 2, "north")
    chest(b, 5, 2, 1, "south")
    table(b, 1, 2, 5, "cloth")
    seat(b, 1, 2, 4, "north")
    seat(b, 1, 2, 6, "south")
    seat(b, 5, 2, 6, "south")
    lamp(b, 3, 5, 4)
    rug(b, 3, 4, 4, 6, 2)
    folk(b, (4, 2, 3), (2, 2, 5))
    return b.done(3)


HOMES = {f.__name__: f for f in (tower_flat, rowhouse, barrack, boiler_cottage, mansard, turret, loft, arches, chimney_house)}
