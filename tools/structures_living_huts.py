"""Huts that several styles of the living winter villages share, and what tents and houses of snow are drawn with. All of it follows the palette:
earth, stone, snow and hides, wood only where nothing else will do."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT
from structures_living import Home, base, beam, door, heap, masonry, nook, path, roof, stone, vent, walls, whole


def descent(b, x, z):
    """The way down to a door at (x, z) one block below the ground."""
    for i in (-1, 1):
        for k in (1, 2):
            b.set(x + i, 0, z + k, stone(b))
    b.set(x, -1, z + 1, mc("gravel"))
    b.set(x, -1, z + 2, stone(b))
    b.fill(x, 0, z + 1, x, 2, z + 1, AIR)
    b.set(x, 0, z + 2, mc("cobblestone_stairs", facing="south"))
    b.trodden |= {(x, z + 1), (x, z + 2), (x, z + 3)}


def inside(b, y=1, back=0):
    """The room most huts have: three by four, the fire in the wall at its end, a bed on each side of it."""
    b.room = dict(beds=[(1, y, back + 3, "north"), (3, y, back + 3, "north")], jobs=[(3, y, back + 2, "west"), (1, y, back + 4, "east")],
                  store=(3, y, back + 4, "west"), stand=[(2, y, back + 3), (2, y, back + 4)], gear=(6, 1, "east"), way=2,
                  ground=(-2, -3, 7, back + 8))


def loaded(b, cells):
    """Boughs alone let it snow into the room: the mod Snow Under Trees looks for the ground below leaves. A block of snow on them stops it."""
    if b.p["roof"] == "mix_boughs":
        for x, y, z in cells:
            b.set(x, y, z, mc("snow_block"))


def dugout(p, seed):
    """Dug in by a block: from outside there is only a roof lying on the ground."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 5, -1)
    masonry(b, 0, 0, 4, 5, 0, 0)
    walls(b, 0, 0, 4, 5, 1, 1)
    roof(b, [("z", 0, 5, 0, 4, 2, "<>")])
    nook(b, 2, 0, "north", 0)
    door(b, 2, 0, 5, "south")
    descent(b, 2, 5)
    inside(b, 0)
    b.room["ground"] = (-3, -3, 7, 8)
    return b


def hut(p, seed):
    """The smallest house there is: a row of stone, a row of whatever the land gives, a roof."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 5, 0)
    masonry(b, 0, 0, 4, 5, 1, 1)
    walls(b, 0, 0, 4, 5, 2, 2)
    roof(b, [("z", 0, 5, 0, 4, 3, "<>")])
    nook(b, 2, 0, "north", 1)
    door(b, 2, 1, 5, "south")
    heap(b, -1, 0, -1, 4)
    path(b, 2, 2, 6, 8)
    inside(b)
    return b


def drift(p, seed):
    """The same hut where the wind has nothing in its way: from one side there is only a slope of snow with smoke above it."""
    b = hut(p, seed)
    for i, h in enumerate((3, 3, 2, 1)):
        for y in range(1, h + 1):
            heap(b, -1 - i, -1 + (y > 1), -1 - i, 5 - (y > 2), y=y, keep=1 if y < h else 0.8)
    heap(b, -1, 6, 1, 6)
    heap(b, -1, 7, 1, 7, keep=0.6)
    b.room["ground"] = (-6, -3, 7, 8)
    return b


def lean(b):
    """One slope, low at the back, over a room of five by three. The fire burns in its west wall, the beds stand with their heads to it."""
    base(b, 0, 0, 6, 4, 0)
    for z, top in enumerate((2, 3, 3, 4, 4)):
        for x in range(7):
            for y in range(1, top):
                rim = x in (0, 6) or z in (0, 4)
                b.set(x, y, z, AIR if not rim else stone(b) if y == 1 else beam(b, "x" if z in (0, 4) else "z"))
            b.set(x, top, z, mc(whole(b.p["roof"])))
    for x in range(7):
        b.set(x, 4, 5, mc(b.p["cap"] + "_slab", type="bottom"))
    loaded(b, [(x, y, z) for x in range(1, 6) for z, y in ((1, 4), (2, 4), (3, 5))])
    nook(b, 0, 2, "west", 1)
    door(b, 3, 1, 4, "south")
    b.set(5, 2, 4, mc("glass_pane"))
    b.set(5, 1, 5, mc(b.p["wood"] + "_trapdoor", facing="south", half="top", open="false"))
    path(b, 3, 3, 5, 7)
    b.room = dict(beds=[(2, 1, 1, "west"), (2, 1, 3, "west")], jobs=[(5, 1, 3, "west"), (5, 1, 3, "west")], store=(5, 1, 1, "west"),
                  stand=[(3, 1, 2), (2, 1, 2)], gear=(7, 0, "east"), way=3, ground=(-3, -3, 8, 7))


def shed(p, seed):
    """Earth is piled against its low back: from there it is a hill with smoke."""
    b = Home(p, seed)
    lean(b)
    for x in range(-1, 7):
        b.free(x, 1, -1, mc("mix_turf"))
    for z in range(0, 4):
        b.free(-1, 1, z, mc("mix_turf"))
    return b


def byre(p, seed):
    """People in front, animals behind, the fire in the wall between them."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 9, 0)
    masonry(b, 0, 0, 4, 9, 1, 1)
    walls(b, 0, 0, 4, 9, 2, 2)
    roof(b, [("z", 0, 9, 0, 4, 3, "<>")])
    for x in (1, 2, 3):
        for z in (1, 2, 3):
            b.set(x, 0, z, mc(b.pick("packed_mud", "packed_mud", "gravel")))
        for y in range(1, 5):
            if b.get(x, y, 4) == AIR:
                b.set(x, y, 4, stone(b) if y == 1 else beam(b, "x"))
    nook(b, 2, 4, "north", 1)
    b.set(2, 1, 0, mc(p["wood"] + "_fence_gate", facing="north", open="false"))
    b.set(2, 2, 0, mc(p["wood"] + "_trapdoor", facing="south", half="bottom", open="true"))
    animal = b.pick(*p["herd"])
    for i in range(1 if animal == "cow" else 2):
        b.mob(1 + 2 * i, 1, 2, animal)
    door(b, 2, 1, 9, "south")
    heap(b, -1, 0, -1, 9, keep=0.8)
    path(b, 2, 2, 10, 12)
    inside(b, back=4)
    b.room.update(gear=(6, 5, "east"), ground=(-2, -2, 7, 12))
    return b


def pair(p, seed):
    """Two families at one fire: it burns in the wall between the rooms, open to both."""
    b = Home(p, seed)
    base(b, 4, 0, 8, 4, 0)
    base(b, 0, 0, 4, 6, 0)
    masonry(b, 4, 0, 8, 4, 1, 1)
    masonry(b, 0, 0, 4, 6, 1, 1)
    walls(b, 4, 0, 8, 4, 2, 2)
    walls(b, 0, 0, 4, 6, 2, 2)
    roof(b, [("z", 0, 6, 0, 4, 3, "<>"), ("x", 4, 8, 0, 4, 3, ">")])
    for z in (1, 2, 3):
        for y in range(1, 5):
            if b.get(4, y, z) == AIR:
                b.set(4, y, z, stone(b) if z == 1 or y > 2 else AIR)
    b.fill(4, 1, 3, 4, 2, 3, AIR)
    b.set(4, 0, 3, mc(p["floor"]))
    top = max(b.top(4 + i, 2 + k) for i in (-1, 0, 1) for k in (-1, 0, 1))
    b.set(4, 0, 2, stone(b))
    b.set(4, 1, 2, FIRE)
    b.fill(4, 2, 2, 4, top + 1, 2, AIR)
    vent(b, 4, 2, top)
    door(b, 2, 1, 6, "south")
    b.set(6, 2, 4, mc("glass_pane"))
    path(b, 2, 2, 7, 9)
    heap(b, 5, 5, 6, 5, keep=0.8)
    b.room = dict(beds=[(1, 1, 3, "north"), (7, 1, 1, "west"), (7, 1, 3, "west")], jobs=[(3, 1, 5, "west")] * 3, store=(1, 1, 5, "east"),
                  stand=[(2, 1, 3), (6, 1, 2), (7, 1, 2)], gear=(7, 6, "east"), way=2, ground=(-2, -2, 10, 9))
    return b


def corner(p, seed):
    """A big house fell in years ago. One corner of it still holds, and that is where they live. `old` is what its walls were made of."""
    b = Home(p, seed)
    old = lambda axis: p.get("old") or mc(p["log"], axis=axis)
    for x in range(9):  # the old foundation and what is left of the walls and the floor
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                b.set(x, 0, z, stone(b))
            else:
                b.set(x, 0, z, mc(b.pick("coarse_dirt", "gravel", whole(p["cap"]), "coarse_dirt")))
    for i, h in enumerate((3, 2, 2, 1)):
        for y in range(1, h + 1):
            b.set(5 + i, y, 0, old("x"))
            b.set(0, y, 5 + i, old("z"))
    for x, z, axis in ((8, 1, "z"), (8, 2, "z"), (8, 6, "z"), (8, 7, "z"), (8, 8, "x"), (7, 8, "x"), (6, 8, "x"), (0, 8, "x")):
        b.set(x, 1, z, old(axis))
    b.set(8, 2, 7, old("z"))
    b.set(5, 1, 6, old("z"))  # what fell from above lies where it fell
    b.set(5, 1, 5, old("z"))
    base(b, 0, 0, 4, 4, 0)
    for z, top in enumerate((4, 4, 4, 3, 3)):
        for x in range(5):
            for y in range(1, top):
                rim = x in (0, 4) or z in (0, 4)
                own = x == 4 or z == 4  # the new walls between the old ones
                axis = "x" if z in (0, 4) else "z"
                b.set(x, y, z, AIR if not rim else old(axis) if not own else stone(b) if y == 1 else beam(b, axis if z else "z"))
            b.set(x, top, z, mc(whole(p["roof"])))
    for x in range(5):
        b.set(x, 3, 5, mc(p["cap"] + "_slab", type="bottom"))
    b.set(0, 3, 5, old("z"))
    loaded(b, [(x, y, z) for x in (1, 2, 3) for z, y in ((1, 5), (2, 5), (3, 4))])
    nook(b, 2, 0, "north", 1)
    door(b, 3, 1, 4, "south")
    b.fill(3, 1, 8, 3, 2, 8, AIR)
    path(b, 3, 3, 5, 10)
    for z in range(5, 9):
        b.set(3, 0, z, mc(b.pick("dirt_path", "gravel", "dirt_path")))
        b.trodden.add((3, z))
    heap(b, 5, 1, 7, 3, keep=0.75)
    b.room = dict(beds=[(1, 1, 2, "north"), (1, 1, 2, "north")], jobs=[(3, 1, 1, "west")] * 2, store=(1, 1, 3, "east"),
                  stand=[(2, 1, 3), (2, 1, 2)], gear=None, way=3, ground=(-2, -2, 10, 10))
    return b


# ------------------------------------------------------------------ tents and domes: solids {y: {(x, z)}} with a skin over them
FIRE = mc("campfire", lit="true", signal_fire="false", facing="west", waterlogged="false")


def disc(cx, cz, r):
    n = int(r) + 1
    return {(cx + dx, cz + dz) for dx in range(-n, n + 1) for dz in range(-n, n + 1) if math.hypot(dx, dz) <= r}


def ridged(cx, z0, z1, widths, y=1):
    """A tent along z, `widths` = how far it reaches to both sides on every level."""
    return {y + i: {(cx + dx, z) for dx in range(-w, w + 1) for z in range(z0, z1 + 1)} for i, w in enumerate(widths)}


def sewn(b, mix):
    """Hides in patches three blocks wide, not block by block."""
    kinds = {}

    def cover(x, y, z):
        key = (x + y // 2) // 3, (z + y // 2) // 3, y // 2
        if key not in kinds:
            kinds[key] = mc(b.pick(*b.p["mix"][mix]))
        return kinds[key]
    return cover


def skin(b, solid, cover):
    """Whatever has the solid on all four sides and above stays empty, the rest is cover(x, y, z)."""
    for y, cells in solid.items():
        above = solid.get(y + 1, ())
        for x, z in sorted(cells):
            hollow = (x, z) in above and all((x + dx, z + dz) in cells for dx, dz in OUT.values())
            b.set(x, y, z, AIR if hollow else cover(x, y, z))


def ground(b, cells):
    """Trodden earth inside of a tent. Plain dirt would do, but the plants of the biome come after the village and grow on it, indoors as well."""
    for x, z in sorted(cells):
        b.set(x, 0, z, mc(b.pick("packed_mud", "packed_mud", "packed_mud", "gravel")))


def hearth(b, x, z, hole, y=1):
    """A fire on stones in the middle of the room, up at `hole` the way out for its smoke."""
    b.set(x, y - 1, z, stone(b))
    b.set(x, y, z, FIRE)
    b.fill(x, y + 1, z, x, hole, z, AIR)


def crossed(b, x, z, hole):
    """The poles of a tent cross above its smoke hole."""
    for i, (dx, dz) in enumerate(((-1, 0), (0, -1), (1, 0), (0, 1))):
        foot = hole
        while not b.get(x + dx, foot - 1, z + dz):
            foot -= 1
        b.fill(x + dx, foot, z + dz, x + dx, hole + i % 2, z + dz, mc(b.p["wood"] + "_fence"))


def entry(b, x, z):
    """A door in a skin, z is the row of the skin."""
    for s in (-1, 0, 1):
        b.set(x + s, 3, z, mc(b.p["wood"] + "_slab", type="bottom"))
    b.set(x, 0, z, mc(b.p["floor"]))
    door(b, x, 1, z, "south")


def banked(b, cells, keep=0.7):
    """Snow thrown against the foot of a wall that stands on these cells."""
    for x, z in sorted({(x + dx, z + dz) for x, z in cells for dx, dz in OUT.values()} - cells):
        heap(b, x, z, x, z, keep=keep)


def around(b, z1, y=1):
    """The room of a round house with the fire in its middle, seven blocks across; `z1` is the last row of the piece."""
    b.room = dict(beds=[(1, y, 3, "north"), (5, y, 3, "north")], jobs=[(5, y, 3, "west"), (3, y, 1, "south")], store=(4, y, 1, "south"),
                  stand=[(4, y, 4), (2, y, 4)], gear=(8, 1, "east"), way=3, ground=(-2, -2, 9, z1))


def igloo(p, seed):
    """Snow keeps the warmth in better than any stone. A passage as long as a man keeps the wind out."""
    b = Home(p, seed)
    solid = {1: disc(3, 3, 3.3), 2: disc(3, 3, 3.3), 3: disc(3, 3, 2.9), 4: disc(3, 3, 2.2)}
    ground(b, solid[1] | {(3, 7), (3, 8)})
    skin(b, solid, lambda x, y, z: mc("snow_block"))
    hearth(b, 3, 3, 4)
    for z in (6, 7, 8):
        for x in (2, 4):
            b.fill(x, 1, z, x, 2, z, mc("snow_block"))
        b.set(3, 3, z, mc("snow_block"))
        b.fill(3, 1, z, 3, 2, z, AIR)
    door(b, 3, 1, 8, "south")
    path(b, 3, 3, 9, 10)
    around(b, 10)
    return b
