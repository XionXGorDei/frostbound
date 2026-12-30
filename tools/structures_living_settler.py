"""Those who fled to the rocks when the towns below died. They live in what others left standing and patch it with whatever lies about."""
from ruins_datagen import AIR, mc
from structures_living import LAND, Home, base, door, dwellings, masonry, nook, path, stone
from structures_living_huts import corner, drift, dugout, hut, lean, pair

RUIN = dict(LAND, style="settler", wall="boards", board=mc("mix_brick"), gable=mc("mix_brick"), post=mc("mix_brick"), old=mc("mix_old"),
            base=("cobblestone", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks", "cobblestone"), beds=("gray", "red", "brown", "light_gray"),
            mix=dict(LAND["mix"], old=("stone_bricks", "cracked_stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks"),
                     brick=("cobblestone", "cobblestone", "stone_bricks", "cracked_stone_bricks", "cracked_stone_bricks", "mossy_cobblestone")))
SLATE = dict(RUIN, base=("cobbled_deepslate", "tuff", "andesite", "cobbled_deepslate"), beds=("gray", "blue", "light_gray", "brown"),
             roof="cobbled_deepslate", trim="cobbled_deepslate", cap="cobbled_deepslate", footing="cobbled_deepslate",
             mix=dict(LAND["mix"], brick=("tuff", "tuff", "andesite", "cobbled_deepslate", "cobblestone"),
                      old=("tuff_bricks", "tuff_bricks", "tuff", "cobbled_deepslate")))
PALETTES = {"ruin": RUIN, "slate": SLATE}


def tower(p, seed):
    """The foot of a watchtower. What stood above fell long ago, the lowest room still holds."""
    b = Home(p, seed)
    base(b, 0, 0, 5, 5, 0)
    masonry(b, 0, 0, 5, 5, 1, 2)
    for x in range(6):
        for z in range(6):
            rim = x in (0, 5) or z in (0, 5)
            if not rim:
                b.set(x, 3, z, stone(b))
                continue
            for y in range(1, max(3, 7 - (x + z) // 2 + b.rng.randint(0, 1)) + 1):
                b.set(x, y, z, p["old"])
    nook(b, 2, 0, "north", 1)
    door(b, 3, 1, 5, "south")
    for x, z in ((6, 2), (6, 3), (7, 3), (0, 6), (5, 6)):  # what came down
        b.set(x, 1, z, stone(b) if x == 6 else mc("cobblestone_slab", type="bottom"))
    path(b, 3, 3, 6, 8)
    b.room = dict(beds=[(1, 1, 3, "north"), (4, 1, 2, "north")], jobs=[(4, 1, 2, "west"), (1, 1, 4, "east")], store=(4, 1, 4, "west"),
                  stand=[(2, 1, 2), (3, 1, 3)], gear=None, way=3, ground=(-2, -3, 8, 8))
    return b


def burnt(p, seed):
    """The house burnt down. Its chimney still stands, and under it the cellar where they live now."""
    b = Home(p, seed)
    for x in range(-1, 6):
        for z in range(-1, 7):
            if b.chance(0.85):
                b.set(x, 0, z, mc(b.pick("coarse_dirt", "blackstone", "coarse_dirt", "gravel", "cobblestone")))
    base(b, 0, 0, 4, 5, -3)
    masonry(b, 0, 0, 4, 5, -2, -1)
    for x in range(5):
        for z in range(6):
            b.set(x, 0, z, mc(b.pick("cobblestone", "blackstone", "cobblestone", "stone")))
    for y in range(1, 5):  # the chimney
        for x, z in ((1, 0), (3, 0), (2, 1)) + (((1, 1), (3, 1), (1, -1), (3, -1)) if y < 3 else ()):
            b.set(x, y, z, stone(b))
    nook(b, 2, 0, "north", -2)
    for x, z, h in ((-1, -1, 2), (5, -1, 1), (-1, 6, 1), (5, 5, 2), (5, 4, 1)):  # and what is left of the walls
        b.fill(x, 1, z, x, h, z, mc("basalt", axis="y"))
    for z in (2, 3, 4):
        b.set(-1, 1, z, mc("basalt", axis="z"))
    door(b, 2, -2, 5, "south")
    for z in (6, 7, 8, 9):
        for x in (1, 3):
            b.fill(x, min(z - 9, -1) if z < 9 else 0, z, x, 0, z, stone(b))
        b.fill(2, max(-2, z - 8), z, 2, 2, z, AIR)
    b.set(2, -3, 6, stone(b))
    for i, z in enumerate((7, 8, 9)):
        b.set(2, i - 3, z, stone(b))
        b.set(2, i - 2, z, mc("cobblestone_stairs", facing="south"))
    b.trodden |= {(2, z) for z in range(6, 12)}
    path(b, 2, 2, 10, 11)
    b.room = dict(beds=[(1, -2, 3, "north"), (3, -2, 3, "north")], jobs=[(3, -2, 2, "west"), (1, -2, 4, "east")], store=(3, -2, 4, "west"),
                  stand=[(2, -2, 3), (2, -2, 4)], gear=None, way=2, ground=(-2, -2, 6, 11))
    return b


def rock(p, seed):
    """One slope leaned against a rock that keeps the north wind off."""
    b = Home(p, seed)
    lean(b)
    for x in range(-1, 9):
        for z in range(-4, 2):
            for y in range(1, 7):
                if ((x - 4) / 4.4) ** 2 + ((z + 1.4) / 2.3) ** 2 + ((y - 1) / 4.6) ** 2 < 1 and b.get(x, y, z) is None:
                    b.set(x, y, z, mc(b.pick("stone", "stone", "andesite", "tuff", "cobblestone")))
    b.room["ground"] = (-3, -5, 9, 7)
    return b


SHAPES = {"hut": hut, "dugout": dugout, "drift": drift, "pair": pair, "tower": tower, "ruin": corner, "burnt": burnt, "rock": rock}
HOMES = dwellings(SHAPES, {  # who lives where: trade, people, whether the last one is a child, what they own
    "hut": [("mechanic", 1, 0, "chest"), ("wayfarer", 2, 0, None), ("gardener", 1, 0, None), (None, 2, 1, "decorated_pot")],
    "dugout": [("stover", 1, 0, "chest"), ("armsman", 2, 0, None), ("reader", 1, 0, None), (None, 2, 1, "chest")],
    "drift": [("reader", 1, 0, "chest"), ("mechanic", 2, 1, None), (None, 1, 0, None)],
    "pair": [("stover", 3, 1, "chest"), ("gardener", 3, 1, None), (None, 3, 1, "decorated_pot")],
    "tower": [("armsman", 2, 0, "chest"), ("wayfarer", 1, 0, "chest"), ("reader", 1, 0, None), (None, 2, 1, None)],
    "ruin": [("wayfarer", 1, 0, "chest"), ("stover", 1, 0, None), ("mechanic", 1, 0, "chest")],
    "burnt": [("gardener", 1, 0, "chest"), ("stover", 2, 1, None), (None, 2, 1, "chest"), ("armsman", 1, 0, None)],
    "rock": [("armsman", 1, 0, "chest"), ("gardener", 2, 1, None), ("wayfarer", 1, 0, None), (None, 2, 0, "decorated_pot")],
})
