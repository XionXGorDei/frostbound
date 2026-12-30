"""Huts of the tundra. No tree grows there: earth, stones and snow, driftwood for the doors, and what the sea left."""
from ruins_datagen import AIR, mc
from structures_living import LAND, SNOWY, Home, base, door, dwellings, heap, masonry, nook, path, stone
from structures_living_huts import around, byre, descent, disc, drift, hearth, hut, igloo, inside, pair, skin

SOD = dict(LAND, style="tundra", wall="turf", board=mc("stripped_spruce_log", axis="x"), gable=mc("mix_sod"),
           post=mc("stripped_spruce_log", axis="y"), beds=("gray", "light_gray", "brown", "cyan"),
           mix=dict(LAND["mix"], sod=("rooted_dirt", "coarse_dirt", "packed_mud", "packed_mud", SNOWY),
                    rock=("cobblestone",) * 4 + ("stone", "andesite", "andesite", "tuff", "mossy_cobblestone")))
STONE = dict(SOD, wall="boards", board=mc("mix_rock"), gable=mc("mix_rock"), post=mc("mix_rock"), beds=("light_gray", "brown", "white"))
PALETTES = {"sod": SOD, "stone": STONE}


def mound(p, seed):
    """Dug into the ground and covered with it again: a hump that smokes."""
    b = Home(p, seed)
    base(b, 0, 0, 4, 5, -1)
    masonry(b, 0, 0, 4, 5, 0, 0)
    turf = mc("mix_turf")
    for x in range(-1, 6):
        for z in range(-1, 6):
            if x in (-1, 5) and z in (-1, 5) and b.chance(0.5):
                continue
            b.set(x, 1, z, AIR if 0 < x < 4 and 0 < z < 5 else turf)
    b.fill(0, 2, 0, 4, 2, 5, turf)
    b.fill(1, 3, 1, 3, 3, 4, turf)
    nook(b, 2, 0, "north", 0)
    door(b, 2, 0, 5, "south")
    descent(b, 2, 5)
    inside(b, 0)
    b.room["ground"] = (-3, -3, 7, 8)
    return b


def broch(p, seed):
    """Round, so the wind finds no corner. The fire burns in the middle, the hole is above it."""
    b = Home(p, seed)
    wide = disc(3, 3, 3.3)
    for x, z in sorted(wide):
        b.set(x, -1, z, mc(p["floor"]))
    skin(b, {0: wide, 1: wide, 2: disc(3, 3, 2.6), 3: disc(3, 3, 1.3)}, lambda x, y, z: stone(b) if y < 2 else mc("mix_turf"))
    hearth(b, 3, 3, 3, 0)
    door(b, 3, 0, 6, "south")
    for x in (2, 3, 4):
        b.set(x, 2, 6, mc("cobblestone_slab", type="bottom"))
    descent(b, 3, 6)
    path(b, 3, 3, 9, 10)
    around(b, 10, 0)
    return b


def boat(p, seed):
    """The sea froze with the boats in it. This one lies keel up on a ring of stones, somebody cut a door into its side."""
    b = Home(p, seed)
    base(b, 0, 0, 6, 4, 0)
    masonry(b, 0, 0, 6, 4, 1, 1)
    plank = mc("spruce_planks")
    for x in range(7):
        for z, y, side in ((0, 2, "south"), (4, 2, "north"), (1, 3, "south"), (3, 3, "north")):
            b.set(x, y, z, mc("spruce_stairs", facing=side))
        b.fill(x, 2, 1, x, 2, 3, plank if x in (0, 6) else AIR)
        b.set(x, 3, 2, plank)
        b.set(x, 4, 2, mc("spruce_slab", type="bottom"))
    for z, side in ((1, "south"), (3, "north")):  # the bow
        b.set(7, 2, z, mc("spruce_stairs", facing=side))
    b.set(7, 2, 2, plank)
    b.set(7, 3, 2, mc("spruce_stairs", facing="west"))
    b.set(8, 2, 2, mc("spruce_stairs", facing="west"))
    nook(b, 0, 2, "west", 1)
    door(b, 3, 1, 4, "south")
    b.set(3, 3, 4, mc("spruce_slab", type="bottom"))
    heap(b, 7, 1, 7, 3)
    heap(b, 0, -1, 6, -1, keep=0.7)
    path(b, 3, 3, 5, 7)
    b.room = dict(beds=[(2, 1, 1, "west"), (2, 1, 3, "west")], jobs=[(5, 1, 3, "west"), (5, 1, 3, "west")], store=(5, 1, 1, "west"),
                  stand=[(3, 1, 2), (2, 1, 2)], gear=None, way=3, ground=(-3, -3, 10, 7))
    return b


SHAPES = {"hut": hut, "drift": drift, "byre": byre, "pair": pair, "mound": mound, "igloo": igloo, "broch": broch, "boat": boat}
HOMES = dwellings(SHAPES, {  # who lives where: trade, people, whether the last one is a child, what they own
    "hut": [("furrier", 1, 0, "chest"), ("stover", 2, 1, None), ("weaver", 1, 0, None), (None, 2, 0, "decorated_pot")],
    "drift": [("hunter", 1, 0, "chest"), ("fisher", 2, 1, None), ("stover", 1, 0, None), (None, 1, 0, "chest")],
    "byre": [("weaver", 2, 1, "chest"), ("furrier", 2, 0, None), (None, 2, 1, "chest")],
    "pair": [("fisher", 3, 1, "chest"), ("weaver", 3, 1, None), (None, 3, 1, "decorated_pot")],
    "mound": [("stover", 1, 0, "chest"), ("hunter", 2, 0, None), ("weaver", 1, 0, None), (None, 2, 1, "chest")],
    "igloo": [("fisher", 1, 0, "chest"), ("hunter", 2, 1, None), ("furrier", 1, 0, None), (None, 2, 1, None)],
    "broch": [("stover", 2, 1, "chest"), ("fisher", 1, 0, None), ("weaver", 1, 0, "decorated_pot"), (None, 2, 0, None)],
    "boat": [("fisher", 2, 1, "chest"), ("hunter", 1, 0, None), ("furrier", 1, 0, "chest"), (None, 2, 1, None)],
})
