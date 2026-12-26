"""Camps of the nomads: pointed tents of hides, round tents of felt, huts of snow, houses on runners and on wheels.

Wool has neither stairs nor slabs, so a tent is a skin of whole blocks drawn over a solid, see `skin`; small wooden parts give it an edge."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT
from structures_living import Home, bed, candles, chest, cone, door, flue, folk, lamp, path, seat, shelf, stone, table, whole, win
from structures_living_north import BONE
from structures_living_squares import fire

HIDE = {
    "style": "tundra", "wall": "boards", "board": mc("spruce_planks"), "gable": mc("mix_skin"), "post": mc("spruce_log", axis="y"),
    "beam": "spruce_log", "log": "spruce_log", "shell": mc("mix_skin"), "dotted": False,
    "mix": {"skin": ["brown_wool"] * 5 + ["packed_mud"] * 2 + ["brown_terracotta"], "soot": ["gray_wool"] * 2 + ["brown_wool"],
            "band": ["white_wool"], "turf": ["moss_block"]},
    "base": ["cobblestone"] * 3 + ["andesite", "stone", "mossy_cobblestone"], "step": "cobblestone", "plinth": "cobblestone", "footing": "cobblestone",
    "floor": "spruce_planks", "wood": "spruce", "fence": "spruce", "roof": "spruce", "cap": "spruce", "trim": "dark_oak", "lining": "spruce",
    "shutter": "spruce", "door": "spruce", "flue": "polished_deepslate_wall", "lid": "spruce", "stove": "stone_bricks", "cloth": ("brown", "white"),
    "furs": ("brown", "white", "light_gray", "brown", "gray"), "beds": ("brown", "white", "light_gray", "orange"),
}
FELT = {
    "style": "tundra", "wall": "boards", "board": mc("acacia_planks"), "gable": mc("mix_skin"), "post": mc("stripped_acacia_log", axis="y"),
    "beam": "stripped_acacia_log", "log": "stripped_spruce_log", "shell": mc("mix_skin"), "dotted": True,
    "mix": {"skin": ["white_wool"] * 6 + ["light_gray_wool"], "soot": ["light_gray_wool"] * 2 + ["white_wool"],
            "band": ["red_wool"], "turf": ["moss_block"]},
    "base": ["cobblestone"] * 3 + ["andesite", "stone"], "step": "cobblestone", "plinth": "cobblestone", "footing": "cobblestone",
    "floor": "spruce_planks", "wood": "spruce", "fence": "spruce", "roof": "spruce", "cap": "spruce", "trim": "acacia", "lining": "spruce",
    "shutter": "acacia", "door": "acacia", "flue": "polished_deepslate_wall", "lid": "spruce", "stove": "stone_bricks", "cloth": ("red", "white"),
    "furs": ("red", "orange", "white", "red", "yellow"), "beds": ("red", "orange", "yellow", "cyan"),
}
PALETTES = {"hide": HIDE, "felt": FELT}
FIRE = mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false")
STANDING, HANGING = mc("lantern", hanging="false"), mc("lantern", hanging="true")
SNOW, ICE = mc("snow_block"), mc("packed_ice")


# ------------------------------------------------------------------ solids: {y: {(x, z)}}
def disc(cx, cz, r):
    n = int(r) + 1
    return {(cx + dx, cz + dz) for dx in range(-n, n + 1) for dz in range(-n, n + 1) if math.hypot(dx, dz) <= r}


def pointed(cx, cz, r, h, y=1):
    """A pointed tent of `h` levels. Its foot is two blocks high, or villagers walk up the skin as if it were stairs."""
    return {y + i: disc(cx, cz, r * (1 - (i if i > 1 else 0) / h) + 0.3) for i in range(h)}


def round_tent(cx, cz, r, h, y=1):
    """A yurt: a wall of `h` levels, above it a low roof."""
    levels = {y + i: disc(cx, cz, r) for i in range(h)}
    r -= 0.7
    while r > 1.2:
        levels[max(levels) + 1] = disc(cx, cz, r)
        r -= 1.3
    return levels


def dome(cx, cz, r, h, y=1):
    return {y + i: disc(cx, cz, max(1.1, r * math.sqrt(1 - (i / h) ** 2))) for i in range(h)}


def ridged(cx, z0, z1, widths, y=1):
    """A tent along z, `widths` = how far it reaches to both sides on every level."""
    return {y + i: {(cx + dx, z) for dx in range(-w, w + 1) for z in range(z0, z1 + 1)} for i, w in enumerate(widths)}


def joined(*solids):
    """Several solids as one, open to one another where they meet."""
    return {y: set().union(*(s.get(y, set()) for s in solids)) for y in sorted({y for s in solids for y in s})}


# ------------------------------------------------------------------ skins
def sewn(b, mix="skin"):
    """Hides or plates in patches about three blocks wide, not single blocks."""
    kinds = {}

    def hide(x, y, z):
        key = (x + y // 2) // 3, (z + y // 2) // 3, y // 2
        if key not in kinds:
            kinds[key] = mc(b.pick(*b.p["mix"][mix]))
        return kinds[key]
    return hide


def skin(b, levels, bands=(), soot=2, over=None):
    """Draws a skin over a solid: cells with the solid on all four sides and above stay empty. `bands` are the heights with an ornament, the
    uppermost `soot` levels are black with smoke, over(x, y, z) may give another block. Returns the height of the top."""
    p, top, hide = b.p, max(levels), sewn(b)
    laid = [c for c, (state, _) in b.cells.items() if state == FIRE]  # the fire on the ground is there before the hides are

    def cover(x, y, z):
        state = over(x, y, z) if over else None
        if state:
            return state
        if y in bands:
            return mc("mix_band") if (x + z) % 2 or not p["dotted"] else mc("white_wool")
        return mc("mix_soot") if y > max(3, top - soot) else hide(x, y, z)

    for y, cells in levels.items():
        above = levels.get(y + 1, ())
        for x, z in sorted(cells):
            if (x, y, z) in laid:
                continue
            inner = (x, z) in above and all((x + dx, z + dz) in cells for dx, dz in OUT.values())
            b.set(x, y, z, AIR if inner else cover(x, y, z))
    return top


def opened(b, levels, z):
    """Takes the closed end in row z out of a tent, only its rim stays."""
    for y, cells in levels.items():
        for x, zz in cells:
            if zz == z and {(x - 1, z), (x + 1, z)} <= cells and (x, z) in levels.get(y + 1, ()):
                b.set(x, y, z, AIR)


def canopy(b, x0, x1, z0, z1, y, rise=1, fringe=True, stripes=None):
    """A roof of hides on poles that climbs `rise` blocks from the back row to the front, scraps of hide hang from its edge. `stripes` = the
    colours of a striped cloth instead of the hides."""
    hide = sewn(b)
    for z in range(z0, z1 + 1):
        yy = y + round(rise * (z - z0) / (z1 - z0))
        for x in range(x0, x1 + 1):
            b.set(x, yy, z, mc(stripes[(x - x0) % len(stripes)] + "_wool") if stripes else hide(x, 0, z))
    for x in range(x0, x1 + 1):
        if fringe and (x - x0) % 3 != 1:
            b.set(x, y + rise, z1 + 1, mc(b.p["cloth"][x % 2] + "_wall_banner", facing="south"))
    for x in (x0, x1):
        b.fill(x, 1, z1, x, y + rise - 1, z1, mc(b.p["fence"] + "_fence"))


def ground(b, cells, fire=None, wood=0.0):
    """Trodden earth inside a tent; `fire` = (x, z) of the open fire on its stones, `wood` = share of planks."""
    for x, z in sorted(cells):
        b.set(x, 0, z, mc(b.p["floor"]) if b.chance(wood) else mc(b.pick("coarse_dirt", "coarse_dirt", "packed_mud", "dirt_path")))
    if fire:
        b.set(fire[0], 0, fire[1], stone(b))
        b.set(fire[0], 1, fire[1], FIRE)


def furs(b, cells, keep=0.6, y=1):
    for x, z in sorted(cells):
        if b.chance(keep):
            b.put(x, y, z, mc(b.pick(*b.p["furs"]) + "_carpet"))


def smoke_hole(b, cx, cz, y, low=None):
    """Opens the top of a tent at height y; the poles cross above it."""
    b.air(cx, low or y - 1, cz, cx, y + 2, cz)
    for i, (dx, dz) in enumerate(((-1, 0), (0, -1), (1, 0), (0, 1))):
        foot = y
        while not b.get(cx + dx, foot - 1, cz + dz):
            foot -= 1
        b.fill(cx + dx, foot, cz + dz, cx + dx, y + 1 + i % 2, cz + dz, mc(b.p["fence"] + "_fence"))


def poles(b, levels, cx, cz, block, skip=("s",)):
    """The poles of a pointed tent, seen through its skin in eight directions."""
    ways = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0), "nw": (-1, -1), "ne": (1, -1), "sw": (-1, 1), "se": (1, 1)}
    for y, cells in levels.items():
        for dx, dz in (d for name, d in ways.items() if name not in skip):
            i = 0
            while (cx + dx * (i + 1), cz + dz * (i + 1)) in cells:
                i += 1
            if i:
                b.set(cx + dx * i, y, cz + dz * i, block)


def entry(b, x, z, deep=2, y=1, hood=True):
    """A door in a wooden frame; z is its row, the frame reaches `deep` rows back through the skin."""
    p = b.p
    for s in (-1, 1):
        b.fill(x + s, y, z - deep + 1, x + s, y + 1, z, p["post"])
    b.fill(x - 1, y + 2, z - deep + 1, x + 1, y + 2, z, mc(p["beam"], axis="x"))
    b.air(x, y, z - deep + 1, x, y + 1, z)
    b.set(x, y - 1, z, mc(p["floor"]))
    door(b, x, y, z, "south")
    if hood:
        for s in (-1, 0, 1):
            b.free(x + s, y + 3, z, mc(p["trim"] + "_slab", type="bottom"))


def felt(b, cx, cz, r, h=3, y=1, stove=True):
    """A yurt: ornament under the eaves, rays on the low roof, a wooden ring around the smoke hole and the pipe of the stove in it."""
    p = b.p

    def rays(x, yy, z):
        dx, dz = abs(x - cx), abs(z - cz)
        return mc("mix_band") if p["dotted"] and yy >= y + h and math.hypot(dx, dz) <= r and (0 in (dx, dz) or dx == dz) else None

    if y == 1:
        ground(b, disc(cx, cz, r), None, 1)
    top = skin(b, round_tent(cx, cz, r, h, y), (y + h - 1,), 0, rays)
    ring = top + (r > 4)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            b.set(cx + dx, ring, cz + dz, mc(p["trim"] + "_slab", type="bottom"))
    b.air(cx, top - 1, cz, cx, top, cz)
    if stove:
        b.set(cx, y - 1, cz, stone(b))
        b.set(cx, y, cz, mc("furnace", facing="south", lit="true"))
        flue(b, cx, cz, y + 1, 1)
    else:
        b.set(cx, ring, cz, mc(p["trim"] + "_slab", type="bottom"))
        b.set(cx, ring - 1, cz, HANGING)
    return ring


# ------------------------------------------------------------------ homes of hides
def chum(p, seed=5000):
    """Poles, hides, a fire: the smallest home there is."""
    b, c = Home(p, seed), 4
    ground(b, disc(c, c, 4.3), (c, c))
    top = skin(b, pointed(c, c, 4, 8))
    smoke_hole(b, c, c, top, top - 1)
    entry(b, c, c + 4)
    bed(b, c - 2, 1, c, "north")
    bed(b, c + 2, 1, c, "north")
    chest(b, c, 1, c - 2, "south")
    b.put(c - 3, 1, c, STANDING)
    b.put(c + 3, 1, c, mc("fletching_table"))
    furs(b, disc(c, c, 3.2), 0.7)
    folk(b, (c + 1, 1, c + 1))
    return b.done(c)


def great_chum(p, seed=5010):
    """A tall tent for a whole family, its poles show through the hides."""
    b, c = Home(p, seed), 5
    ground(b, disc(c, c, 5.3), (c, c))
    solid = pointed(c, c, 5, 12)
    top = skin(b, solid, (3,), 3)
    poles(b, solid, c, c, mc("stripped_spruce_wood", axis="y"))
    smoke_hole(b, c, c, top, top - 2)
    entry(b, c, c + 5)
    for x, z, head in ((c - 3, c, "north"), (c + 3, c, "north"), (c - 1, c - 3, "west")):
        bed(b, x, 1, z, head)
    chest(b, c + 1, 1, c - 3, "south")
    b.put(c + 3, 1, c + 2, mc("loom", facing="west"))
    b.put(c - 3, 1, c + 2, mc("hay_block", axis="z"))
    b.put(c - 4, 1, c, STANDING)
    b.put(c + 4, 1, c, STANDING)
    furs(b, disc(c, c, 4.2), 0.65)
    folk(b, (c + 1, 1, c + 2), (c - 1, 1, c + 2), child=(c + 2, 1, c - 1))
    return b.done(c)


def lavvu(p, seed=5020):
    """Wide and low, with a roof of hides over the entrance."""
    b, c = Home(p, seed), 5
    ground(b, disc(c, c, 5.0), (c, c), 0.3)
    top = skin(b, {1 + i: disc(c, c, r) for i, r in enumerate((4.9, 4.5, 3.6, 2.8, 2.0, 1.2))})
    smoke_hole(b, c, c, top, top - 1)
    entry(b, c, c + 4, hood=False)
    canopy(b, c - 3, c + 3, c + 5, c + 7, 4, -1)
    path(b, c - 1, c + 1, c + 5, c + 7)
    b.set(c + 1, 3, c + 5, HANGING)
    b.set(c - 2, 1, c + 5, mc("spruce_log", axis="x"))
    b.set(c + 2, 1, c + 5, mc("hay_block", axis="x"))
    bed(b, c - 3, 1, c, "north")
    bed(b, c + 3, 1, c, "north")
    chest(b, c, 1, c - 3, "south")
    b.put(c - 1, 1, c - 3, mc("decorated_pot", facing="south"))
    b.put(c + 4, 1, c, STANDING)
    furs(b, disc(c, c, 3.7), 0.6)
    folk(b, (c - 1, 1, c + 2), (c + 1, 1, c + 2))
    return b.done(c)


def yaranga(p, seed=5030):
    """A round wall under a dome of hides; stones on ropes hold it against the storm, a chamber of white furs keeps the sleepers warm."""
    b, c = Home(p, seed), 5
    ground(b, disc(c, c, 4.4), (c, c + 1), 0.2)
    skin(b, {1 + i: disc(c, c, r) for i, r in enumerate((4.4, 4.4, 4.0, 3.2, 2.2))}, soot=1)
    b.air(c, 5, c + 1, c, 6, c + 1)
    for dx in (-1, 0, 1):
        b.set(c + dx, 6, c + 1 - abs(dx), mc(p["fence"] + "_fence"))
    for dx, dz in ((-5, 0), (5, 0), (0, -5), (-4, -3), (4, -3), (-3, -4), (3, -4), (-4, 3), (4, 3), (-3, 4), (3, 4)):
        if b.get(c + dx, 1, c + dz) is None:
            b.set(c + dx, 3, c + dz, mc(p["fence"] + "_fence"))
            b.set(c + dx, 2, c + dz, mc("chain", axis="y"))
            b.set(c + dx, 1, c + dz, mc(b.pick("cobblestone", "andesite", "stone")))
    entry(b, c, c + 4)
    for x in range(c - 3, c + 4):
        for z in range(c - 3, c):
            b.put(x, 3, z, mc("white_wool"))
    for x in (c - 2, c - 1, c + 1, c + 2):
        b.put(x, 3, c, mc("white_wall_banner", facing="south"))
    bed(b, c - 2, 1, c - 1, "north", "white")
    bed(b, c + 2, 1, c - 1, "north", "white")
    chest(b, c, 1, c - 3, "south")
    for x in (c - 1, c, c + 1):
        b.put(x, 1, c - 2, mc("white_carpet"))
    b.put(c - 3, 1, c + 1, mc("decorated_pot", facing="east"))
    b.put(c + 3, 1, c + 1, STANDING)
    furs(b, disc(c, c, 3.3), 0.5)
    folk(b, (c + 2, 1, c + 2), (c - 2, 1, c + 2))
    return b.done(c)


def long_tent(p, seed=5040):
    """Hides over a row of bent poles, two fires, room for guests."""
    b, c = Home(p, seed), 4
    solid = ridged(c, 0, 11, (4, 4, 3, 3, 2, 1))
    solid = {y: {(x, z) for x, z in cells if abs(x - c) <= max(abs(x2 - c) for x2, _ in cells) - max(0, 2 - z)} for y, cells in solid.items()}
    ground(b, solid[1], None, 0.25)
    skin(b, solid, soot=1, over=lambda x, y, z: mc("stripped_spruce_wood", axis="y") if z in (3, 7, 11) and y < 6 else None)
    for z in (4, 8):
        b.set(c, 0, z, stone(b))
        b.set(c, 1, z, FIRE)
        b.set(c, 6, z, AIR)
        for s in (-1, 1):
            b.set(c + s, 7, z, mc(p["fence"] + "_fence"))
    hide = sewn(b)
    for y, w in ((1, 3), (2, 3), (3, 2), (4, 2), (5, 1)):
        for x in range(c - w, c + w + 1):
            b.set(x, y, 11, hide(x, y, 11))
    entry(b, c, 12)
    b.set(c, 5, 11, mc("glass_pane"))
    for x, z in ((c - 3, 3), (c + 3, 3), (c - 3, 7), (c + 3, 7)):
        bed(b, x, 1, z, "north")
    chest(b, c, 1, 1, "south")
    b.put(c - 3, 1, 9, mc("hay_block", axis="z"))
    b.put(c + 3, 1, 9, mc("smithing_table"))
    b.put(c + 3, 1, 5, STANDING)
    b.put(c - 3, 1, 5, mc("decorated_pot", facing="east"))
    furs(b, {(c + dx, z) for dx in (-2, -1, 0, 1, 2) for z in range(2, 10)}, 0.45)
    folk(b, (c + 1, 1, 6), (c - 1, 1, 9), child=(c - 1, 1, 6))
    return b.done(c)


def bone_hut(p, seed=5050):
    """Jaws and tusks of beasts nobody has seen alive hold the hides down."""
    b, c = Home(p, seed), 5
    ground(b, disc(c, c, 4.4), (c, c), 0.2)
    skin(b, dome(c, c, 4.4, 6))
    b.air(c, 5, c, c, 7, c)
    for dx, dz in OUT.values():
        b.set(c + dx, 7, c + dz, mc(p["fence"] + "_fence"))
    for dx, dz in ((-5, 0), (5, 0), (0, -5), (-4, -3), (4, -3), (-3, -4), (3, -4), (-4, 3), (4, 3)):
        b.free(c + dx, 1, c + dz, mc(BONE, axis=b.pick("x", "y", "z")))
        if (dx * dz) % 3 == 0 and b.chance(0.7):
            b.free(c + dx, 2, c + dz, mc("skeleton_skull", rotation=b.rng.randrange(16), powered="false") if b.chance(0.25) else mc(BONE, axis="y"))
    for dx, dz in ((-5, -1), (5, 1), (-1, -5), (1, -5)):
        b.free(c + dx, 1, c + dz, mc("skeleton_skull", rotation=b.rng.randrange(16), powered="false"))
    entry(b, c, c + 4, hood=False)
    for s in (-1, 1):  # two tusks meet above the door
        for dx, y, axis in ((3, 1, "y"), (3, 2, "y"), (2, 3, "y"), (2, 4, "y"), (1, 5, "x")):
            b.set(c + s * dx, y, c + 5, mc(BONE, axis=axis))
    b.set(c, 5, c + 5, mc(BONE, axis="x"))
    b.set(c, 4, c + 5, HANGING)
    bed(b, c - 3, 1, c, "north")
    bed(b, c + 3, 1, c, "north")
    chest(b, c, 1, c - 3, "south")
    b.put(c - 1, 1, c - 3, mc(BONE, axis="y"))
    b.set(c - 1, 2, c - 3, candles(2))
    b.put(c + 1, 1, c - 3, mc("stonecutter", facing="south"))
    furs(b, disc(c, c, 3.3), 0.6)
    folk(b, (c + 1, 1, c + 2))
    return b.done(c)


# ------------------------------------------------------------------ homes of felt, snow and wood
def yurt(p, seed=5060):
    """Felt over a lattice, warm all round the stove."""
    b, c = Home(p, seed), 4
    felt(b, c, c, 4.35)
    entry(b, c, c + 4, hood=False)
    b.fill(c - 1, 3, c + 5, c + 1, 3, c + 5, mc(p["trim"] + "_slab", type="top"))
    bed(b, c - 3, 1, c, "north")
    bed(b, c + 3, 1, c, "north")
    chest(b, c, 1, c - 3, "south")
    b.put(c - 1, 1, c - 3, mc("cartography_table"))
    b.put(c + 1, 1, c - 3, mc("decorated_pot", facing="south"))
    seat(b, c + 2, 1, c + 2, "east")
    b.put(c - 2, 1, c + 2, STANDING)
    furs(b, disc(c, c, 3.3), 0.75)
    folk(b, (c + 1, 1, c + 1), (c - 1, 1, c + 1))
    return b.done(c)


def twin_yurts(p, seed=5070):
    """A big yurt for the day, a small one behind it for the night."""
    b = Home(p, seed)
    rooms = disc(4, 9, 4.35) | disc(8, 3, 3.35)
    felt(b, 8, 3, 3.35, stove=False)
    felt(b, 4, 9, 4.35)
    for x, z in sorted(rooms):  # the wall between them goes
        if all((x + dx, z + dz) in rooms for dx, dz in OUT.values()):
            for y in (1, 2):
                if "wool" in (b.get(x, y, z) or ""):
                    b.set(x, y, z, AIR)
    entry(b, 4, 13, hood=False)
    b.fill(3, 3, 14, 5, 3, 14, mc(p["trim"] + "_slab", type="top"))
    bed(b, 10, 1, 3, "north")
    bed(b, 8, 1, 2, "north")
    bed(b, 6, 1, 3, "north")
    b.put(9, 1, 1, STANDING)
    chest(b, 9, 1, 5, "north")
    table(b, 2, 1, 8, "cloth")
    seat(b, 2, 1, 7, "north")
    seat(b, 2, 1, 9, "south")
    b.put(7, 1, 9, mc("lectern", facing="west", has_book="false", powered="false"))
    b.put(7, 1, 10, mc("bookshelf"))
    b.put(1, 1, 10, STANDING)
    furs(b, rooms, 0.7)
    folk(b, (5, 1, 7), (5, 1, 10), child=(8, 1, 4))
    return b.done(4)


def wheel(b, x, y, z):
    """Three by three blocks in the plane x, the hub at (x, y, z)."""
    w = b.p["trim"]
    for dz, f in ((-1, "south"), (1, "north")):
        b.set(x, y + 1, z + dz, mc(w + "_stairs", facing=f, half="bottom"))
        b.set(x, y - 1, z + dz, mc(w + "_stairs", facing=f, half="top"))
        b.set(x, y, z + dz, mc(whole(w)))
    for dy in (-1, 1):
        b.set(x, y + dy, z, mc(whole(w)))
    b.set(x, y, z, mc(b.p["log"], axis="x"))


def cart_yurt(p, seed=5080):
    """A yurt on a wagon. Twenty oxen drew it, now it stays where it is."""
    b, c = Home(p, seed), 4
    b.fill(c - 3, 2, c - 3, c + 3, 2, c + 3, mc(p["floor"]))
    for x in (c - 2, c + 2):
        b.fill(x, 1, c - 3, x, 1, c + 3, mc(p["log"], axis="z"))
        b.fill(x, 1, c - 6, x, 1, c - 4, mc(p["fence"] + "_fence"))
    b.fill(c - 1, 1, c - 6, c + 1, 1, c - 6, mc(p["fence"] + "_fence"))
    for x in (c - 4, c + 4):
        wheel(b, x, 2, c - 2)
        wheel(b, x, 2, c + 2)
    felt(b, c, c, 3.35, 3, 3)
    entry(b, c, c + 3, 1, 3, hood=False)
    b.fill(c - 1, 5, c + 4, c + 1, 5, c + 4, mc(p["trim"] + "_slab", type="top"))
    for i in (0, 1):
        b.set(c, 2 - i, c + 4 + i, mc(p["wood"] + "_stairs", facing="north"))
    b.set(c, 1, c + 4, mc(p["floor"]))
    b.set(c + 3, 3, c + 3, STANDING)
    b.set(c - 3, 3, c + 3, mc("decorated_pot", facing="south"))
    bed(b, c - 2, 3, c, "north")
    chest(b, c + 1, 3, c - 2, "south")
    b.put(c, 3, c - 2, mc("fletching_table"))
    b.put(c + 2, 3, c, STANDING)
    furs(b, disc(c, c, 2.4), 0.7, 3)
    folk(b, (c + 1, 3, c + 1))
    return b.done(c)


def tunnel(cx, z0, z1):
    """The low way into a house of snow."""
    return {1: {(x, z) for x in (cx - 1, cx, cx + 1) for z in range(z0, z1 + 1)}, 2: {(x, z) for x in (cx - 1, cx, cx + 1) for z in range(z0, z1 + 1)},
            3: {(cx, z) for z in range(z0, z1 + 1)}}


def igloo(p, seed=5090):
    """Blocks of snow, a tunnel, windows of clear ice."""
    b, c = Home(p, seed), 4
    for x, z in sorted(disc(c, c, 4.4)):
        b.set(x, 0, z, SNOW)
    panes = {(x, 2, z) for x in (c - 4, c - 3, c + 3, c + 4) for z in (c - 2, c + 2)}
    skin(b, joined(dome(c, c, 4.4, 5), tunnel(c, c + 4, c + 7)), over=lambda x, y, z: ICE if (x, y, z) in panes else SNOW)
    b.fill(c, 0, c + 4, c, 0, c + 7, mc("dirt_path"))
    b.set(c, 0, c, stone(b))
    b.set(c, 1, c, FIRE)
    b.set(c, 5, c, AIR)
    entry(b, c, c + 7, 1, hood=False)
    bed(b, c - 3, 1, c, "north")
    bed(b, c + 3, 1, c, "north")
    chest(b, c, 1, c - 3, "south")
    b.put(c - 1, 1, c - 3, mc("barrel", facing="south"))
    b.put(c + 1, 1, c - 3, STANDING)
    furs(b, disc(c, c, 3.3), 0.75)
    folk(b, (c + 1, 1, c + 2))
    return b.done(c)


def twin_igloo(p, seed=5100):
    """Two huts of snow under one crust, meat keeps in the third."""
    b = Home(p, seed)
    rooms = disc(4, 8, 4.4) | disc(9, 4, 3.4)
    for x, z in sorted(rooms):
        b.set(x, 0, z, SNOW)
    panes = {(0, 2, 7), (0, 2, 9), (12, 2, 3), (12, 2, 5), (8, 2, 1), (8, 2, 9)}
    skin(b, joined(dome(4, 8, 4.4, 5), dome(9, 4, 3.4, 4), tunnel(4, 12, 14)), over=lambda x, y, z: ICE if (x, y, z) in panes else SNOW)
    b.fill(4, 0, 12, 4, 0, 14, mc("dirt_path"))
    b.set(4, 0, 8, stone(b))
    b.set(4, 1, 8, FIRE)
    b.set(4, 5, 8, AIR)
    entry(b, 4, 14, 1, hood=False)
    bed(b, 9, 1, 3, "north")
    bed(b, 11, 1, 4, "north")
    bed(b, 1, 1, 8, "north")
    chest(b, 9, 1, 6, "north")
    b.put(10, 1, 6, STANDING)
    b.put(4, 1, 5, mc("decorated_pot", facing="south"))
    b.put(3, 1, 5, STANDING)
    b.put(6, 1, 10, mc("fletching_table"))
    for x, z in sorted(disc(10, 11, 1.5)):  # the store: a heap with a hatch
        b.set(x, 1, z, SNOW)
        if (x, z) in disc(10, 11, 1.1):
            b.set(x, 2, z, SNOW)
    chest(b, 10, 1, 12, "south")
    b.set(10, 2, 12, mc(p["wood"] + "_trapdoor", facing="south", half="bottom", open="false"))
    furs(b, rooms, 0.7)
    folk(b, (5, 1, 9), (3, 1, 6), child=(8, 1, 5))
    return b.done(4)


def balok(p, seed=5110):
    """A box of hides on runners: when the herd moves on, the house goes with it."""
    b = Home(p, seed)
    for z in (1, 5):
        b.fill(0, 1, z, 9, 1, z, mc(p["trim"] + "_log", axis="x"))
        b.set(10, 1, z, mc(p["trim"] + "_stairs", facing="west", half="top"))
        b.set(10, 2, z, mc(p["trim"] + "_stairs", facing="east", half="bottom"))
        b.set(11, 3, z, mc(p["fence"] + "_fence"))
    b.fill(11, 3, 2, 11, 3, 4, mc(p["fence"] + "_fence"))
    for x in (1, 4, 7):
        b.fill(x, 1, 2, x, 1, 4, mc(p["beam"], axis="z"))
    b.fill(0, 2, 1, 9, 2, 5, mc(p["floor"]))
    box = {(x, z) for x in range(1, 9) for z in range(1, 6)}
    skin(b, {3: box, 4: box, 5: box, 6: {(x, z) for x, z in box if 1 < z < 5}}, soot=0)
    for x in (1, 8):
        for z in (1, 5):
            b.fill(x, 3, z, x, 5, z, p["post"])
    entry(b, 4, 5, 1, 3, hood=False)
    b.fill(3, 5, 6, 5, 5, 6, mc(p["trim"] + "_slab", type="top"))
    for x in (2, 6):
        win(b, x, 4, 5, "south")
    win(b, 1, 4, 3, "west")
    for i in (0, 1):
        b.set(4, 2 - i, 6 + i, mc(p["wood"] + "_stairs", facing="north"))
    b.set(4, 1, 6, mc(p["floor"]))
    b.set(7, 3, 2, mc("furnace", facing="south", lit="true"))
    flue(b, 7, 2, 4, 1)
    bed(b, 2, 3, 3, "north")
    chest(b, 4, 3, 2, "south")
    b.put(5, 3, 2, mc(p["wood"] + "_slab", type="top"))
    b.set(5, 4, 2, candles(2))
    table(b, 7, 3, 4)
    lamp(b, 4, 5, 3)
    furs(b, {(x, z) for x in range(2, 8) for z in (2, 3, 4)}, 0.6, 3)
    folk(b, (5, 3, 3))
    return b.done(4)


def log_yurt(p, seed=5120):
    """Eight walls of logs, a round roof, an open hearth: a yurt that has stopped wandering."""
    b, c = Home(p, seed), 5
    room = disc(c, c, 4.35)
    for x, z in sorted(room):
        rim = any((x + dx, z + dz) not in room for dx, dz in OUT.values())
        dx, dz = abs(x - c), abs(z - c)
        b.set(x, 0, z, stone(b) if rim else mc(p["floor"]))
        b.fill(x, 1, z, x, 3, z, mc(p["log"], axis="y" if dx == dz else "x" if dz > dx else "z") if rim else AIR)
    cone(b, c, c, 5.35, 4, "s", p["trim"])
    top = cone(b, c, c, 4.35, 5, "s", p["cap"])
    b.air(c, top - 1, c, c, top, c)
    for dx, dz in OUT.values():
        b.set(c + dx, top, c + dz, mc(p["fence"] + "_fence"))
        b.set(c + dx, top + 1, c + dz, mc(p["trim"] + "_slab", type="bottom"))
    b.set(c, top + 1, c, mc(p["trim"] + "_slab", type="top"))
    b.set(c, 0, c, stone(b))
    b.set(c, 1, c, FIRE)
    entry(b, c, c + 4, 1, hood=False)
    win(b, c - 4, 2, c, "west")
    win(b, c + 4, 2, c, "east")
    win(b, c, 2, c - 4, "north")
    bed(b, c - 3, 1, c, "north")
    bed(b, c + 3, 1, c, "north")
    chest(b, c - 1, 1, c - 3, "south")
    b.put(c + 1, 1, c - 3, mc("smithing_table"))
    shelf(b, c - 1, c + 1, 3, c - 3, "south")
    seat(b, c - 2, 1, c + 2, "west")
    b.put(c + 2, 1, c + 2, STANDING)
    furs(b, disc(c, c, 3.3), 0.5)
    folk(b, (c + 1, 1, c + 1), (c - 1, 1, c + 2))
    return b.done(c)


HOMES = {f.__name__: f for f in (chum, great_chum, lavvu, yaranga, long_tent, bone_hut, yurt, twin_yurts, cart_yurt, igloo, twin_igloo, balok, log_yurt)}
