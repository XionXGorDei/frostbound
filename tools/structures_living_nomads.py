"""Tents of the herders who still move with what is left of their herds. Hides over a few poles, a fire in the middle, snow against the wind."""
from ruins_datagen import mc
from structures_living import LAND, Home, base, door, dwellings, heap, masonry, nook, path
from structures_living_huts import around, banked, crossed, descent, disc, entry, ground, hearth, igloo, inside, ridged, sewn, skin

HIDE = dict(LAND, style="tundra", post=mc("stripped_spruce_log", axis="y"), cap="spruce", base=("cobblestone", "cobblestone", "andesite", "stone"),
            beds=("brown", "gray", "orange"),
            mix=dict(LAND["mix"], hide=("packed_mud", "packed_mud", "brown_terracotta", "brown_terracotta", "terracotta")))
FELT = dict(HIDE, beds=("light_gray", "white", "red"),
            mix=dict(LAND["mix"], hide=("white_terracotta", "white_terracotta", "calcite", "light_gray_terracotta", "white_terracotta")))
PALETTES = {"hide": HIDE, "felt": FELT}
WIDE = disc(3, 3, 3.3)


def chum(p, seed):
    """Poles leaned together, hides over them. The snow around it keeps the wind from getting under."""
    b = Home(p, seed)
    ground(b, WIDE)
    skin(b, {1: WIDE, 2: WIDE, 3: disc(3, 3, 2.3), 4: disc(3, 3, 1.8), 5: disc(3, 3, 1.3), 6: disc(3, 3, 0.8)}, sewn(b, "hide"))
    hearth(b, 3, 3, 6)
    crossed(b, 3, 3, 6)
    entry(b, 3, 6)
    path(b, 3, 3, 7, 9)
    banked(b, WIDE)
    around(b, 9)
    return b


def lee(p, seed):
    """The same tent behind a wall of cut snow, on the side the wind comes from."""
    b = chum(p, seed)
    for x, z, h in ((-2, 5, 1), (-2, 4, 2), (-2, 3, 3), (-2, 2, 3), (-2, 1, 2), (-1, 0, 2), (0, -1, 2), (1, -2, 1)):
        for y in range(1, h + 1):
            b.set(x, y, z, mc("snow_block"))
    b.room["ground"] = (-4, -3, 9, 9)
    return b


def yurt(p, seed):
    """A round wall and a low roof: this one has stood in its place for years."""
    b = Home(p, seed)
    ground(b, WIDE)
    skin(b, {1: WIDE, 2: WIDE, 3: disc(3, 3, 2.6), 4: disc(3, 3, 1.3)}, sewn(b, "hide"))
    hearth(b, 3, 3, 4)
    entry(b, 3, 6)
    path(b, 3, 3, 7, 9)
    banked(b, WIDE, 0.5)
    around(b, 9)
    return b


def tent(p, seed):
    """One hide after the other over a ridge pole, stones at its back for the fire."""
    b = Home(p, seed)
    solid = ridged(2, 0, 5, (2, 2, 1, 0))
    ground(b, solid[1])
    skin(b, solid, sewn(b, "hide"))
    nook(b, 2, 0, "north", 1)
    entry(b, 2, 5)
    path(b, 2, 2, 6, 8)
    banked(b, solid[1])
    inside(b)
    return b


def pit(p, seed):
    """Where a camp stays for the winter they dig first and pitch the tent over the hole."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 5, -1)
    masonry(b, 0, 0, 4, 5, 0, 0)
    skin(b, ridged(2, 0, 5, (2, 1, 0)), sewn(b, "hide"))
    nook(b, 2, 0, "north", 0)
    door(b, 2, 0, 5, "south")
    descent(b, 2, 5)
    heap(b, -1, 0, -1, 4)
    heap(b, 5, 0, 5, 4, keep=0.6)
    inside(b, 0)
    b.room["ground"] = (-3, -3, 7, 8)
    return b


def balok(p, seed):
    """A box of hides on runners. Reindeer used to pull it; now it is frozen in up to the floor."""
    b = Home(p, seed)
    for x in (0, 4):
        b.fill(x, 1, 0, x, 1, 5, mc("stripped_spruce_log", axis="z"))
        b.set(x, 1, 6, mc("spruce_stairs", facing="north"))
    b.fill(1, 1, 0, 3, 1, 5, mc("spruce_planks"))
    skin(b, ridged(2, 0, 5, (2, 2, 1), y=2), sewn(b, "hide"))
    nook(b, 2, 0, "north", 2)
    door(b, 2, 2, 5, "south")
    b.set(2, 1, 6, mc("cobblestone_stairs", facing="north"))
    path(b, 2, 2, 7, 9)
    heap(b, -1, 0, -1, 5)
    heap(b, 5, 1, 5, 5, keep=0.7)
    inside(b, 2)
    b.room["ground"] = (-3, -3, 7, 9)
    return b


def pair(p, seed):
    """Two families in one long tent, the fire between them."""
    b = Home(p, seed)
    solid = ridged(3, 0, 8, (3, 3, 2, 1, 0))
    ground(b, solid[1])
    skin(b, solid, sewn(b, "hide"))
    hearth(b, 3, 4, 5)
    entry(b, 3, 8)
    path(b, 3, 3, 9, 11)
    banked(b, solid[1])
    b.room = dict(beds=[(1, 1, 3, "north"), (5, 1, 3, "north"), (1, 1, 6, "north")], jobs=[(5, 1, 6, "west")] * 3, store=(4, 1, 1, "south"),
                  stand=[(2, 1, 5), (4, 1, 5), (2, 1, 2)], gear=(8, 2, "east"), way=3, ground=(-2, -2, 10, 11))
    return b


SHAPES = {"chum": chum, "lee": lee, "yurt": yurt, "tent": tent, "pit": pit, "igloo": igloo, "balok": balok, "pair": pair}
HOMES = dwellings(SHAPES, {  # who lives where: trade, people, whether the last one is a child, what they own
    "chum": [("furrier", 2, 1, "chest"), ("hunter", 1, 0, None), ("weaver", 1, 0, "chest"), (None, 2, 0, None)],
    "lee": [("hunter", 2, 0, "chest"), ("wayfarer", 1, 0, None), (None, 2, 1, "decorated_pot")],
    "yurt": [("weaver", 2, 1, "chest"), ("furrier", 1, 0, None), ("wayfarer", 1, 0, "chest"), (None, 2, 1, None)],
    "tent": [("hunter", 1, 0, "chest"), ("furrier", 1, 0, None), ("weaver", 2, 1, None), (None, 1, 0, "decorated_pot")],
    "pit": [("wayfarer", 1, 0, "chest"), ("weaver", 1, 0, None), ("hunter", 2, 1, None), (None, 2, 0, "chest")],
    "igloo": [("hunter", 1, 0, None), ("wayfarer", 1, 0, "chest"), (None, 2, 1, None)],
    "balok": [("wayfarer", 1, 0, "chest"), ("furrier", 2, 0, None), (None, 2, 1, "chest")],
    "pair": [("furrier", 3, 1, "chest"), ("weaver", 3, 1, None), (None, 3, 1, "decorated_pot")],
})
