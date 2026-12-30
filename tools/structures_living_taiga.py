"""Huts of the taiga: low, half in the ground, one fire each. Turf and stone wherever a log can be spared."""
from ruins_datagen import AIR, mc
from structures_living import LAND, SNOWY, Home, base, door, dwellings, heap, nook, path, roof
from structures_living_huts import byre, corner, drift, dugout, hut, inside, loaded, pair, shed

PINE = dict(LAND, style="taiga", trees=True, herd=("sheep", "sheep", "pig", "cow"), wall="log", gable=mc("spruce_log", axis="z"),
            post=mc("spruce_log", axis="y"), cap="spruce", trim="spruce", beds=("brown", "gray", "light_gray", "white"),
            mix={"turf": (SNOWY,) * 6 + ("podzol[snowy=true]", "coarse_dirt", "rooted_dirt"), "daub": ("packed_mud",) * 4 + ("coarse_dirt",),
                 "boughs": ("spruce_leaves[persistent=true,distance=7]",) * 6 + ("snow_block",)})
FIR = dict(PINE, wall="turf", board=mc("mix_daub"), gable=mc("mix_daub"), roof="mix_boughs", trim="mix_boughs", beds=("green", "brown", "gray"),
           mix=dict(PINE["mix"], sod=("rooted_dirt", "coarse_dirt", "packed_mud", "podzol[snowy=true]", SNOWY)))
PALETTES = {"pine": PINE, "fir": FIR}


def boughs(p, seed):
    """Poles and spruce boughs down to the ground, what a hunter builds in a day; snow makes it tight."""
    b = Home(dict(p, gable=mc("mix_daub"), roof="mix_boughs", trim="mix_boughs"), seed)
    base(b, 0, 0, 4, 5, 0)
    roof(b, [("z", 0, 5, 0, 4, 1, "<>")], steep=True)
    loaded(b, [(x, y, z) for x, y in ((1, 4), (2, 6), (3, 4)) for z in range(6)])
    for x in (-1, 5):
        heap(b, x, 0, x, 4)
        heap(b, x, 0, x, 4, y=2, keep=0.5)
    nook(b, 2, 0, "north", 1)
    for x in (1, 3):
        b.fill(x, 1, 5, x, 2, 5, mc("spruce_log", axis="y"))
    door(b, 2, 1, 5, "south")
    b.fill(2, 1, 6, 2, 3, 6, AIR)
    path(b, 2, 2, 6, 8)
    inside(b)
    return b


SHAPES = {"dugout": dugout, "hut": hut, "drift": drift, "shed": shed, "boughs": boughs, "byre": byre, "pair": pair, "corner": corner}
HOMES = dwellings(SHAPES, {  # who lives where: trade, people, whether the last one is a child, what they own
    "dugout": [("fisher", 1, 0, "chest"), ("hunter", 2, 0, None), ("gardener", 1, 0, None), (None, 2, 1, "chest")],
    "hut": [("furrier", 1, 0, "chest"), ("mechanic", 2, 1, None), ("armsman", 1, 0, None), (None, 2, 0, "decorated_pot")],
    "drift": [("reader", 1, 0, "chest"), ("fisher", 2, 1, None), ("furrier", 1, 0, None), (None, 1, 0, "chest")],
    "shed": [("hunter", 1, 0, "chest"), ("armsman", 2, 0, None), ("mechanic", 1, 0, "chest"), (None, 2, 1, None)],
    "boughs": [("gardener", 1, 0, None), ("hunter", 1, 0, "chest"), ("fisher", 2, 0, None), (None, 2, 1, "decorated_pot")],
    "byre": [("furrier", 2, 1, "chest"), ("gardener", 2, 0, None), (None, 2, 1, "chest")],
    "pair": [("mechanic", 3, 1, "chest"), ("fisher", 3, 1, None), (None, 3, 1, "decorated_pot")],
    "corner": [("reader", 1, 0, "chest"), ("armsman", 1, 0, "chest"), ("mechanic", 1, 0, None)],
})
