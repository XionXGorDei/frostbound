"""What the villages of the treeless north have besides their houses: a mead hall, a stave church, a boatyard, racks, standing stones, the ribs of
whales. The palettes come from structures_living_tundra.py."""
import math

from ruins_datagen import AIR, mc
from structures_kit import hip_ring, middle, sled
from structures_living import (Home, base, bed, bell_post, bell_stand, bench, boots, candles, chest, door, dragon, flag, folk, lamp, lantern_post,
                               path, rack, roof, rug, seat, shelf, signboard, steeple, steps, stone, stove, walls, whole, win)
from structures_living_squares import closed, fire, log_seats, plaza
from structures_living_streets import spot
from structures_living_tundra import bank, peat, side
from structures_living_yards import drift, patch

BONE = "bone_block"


# ------------------------------------------------------------------ helpers
def cairn(b, x, z, h=3, y=1):
    """Stones on stones, the narrow ones on top."""
    for i in range(h):
        b.set(x, y + i, z, mc(b.pick("cobblestone_wall", "andesite_wall", "mossy_cobblestone_wall")) if i and i >= h // 2 else stone(b))
    b.set(x, y + h, z, mc(b.pick("stone_slab", "andesite_slab", "cobblestone_slab"), type="bottom"))


def stone_man(b, x, z, y=1):
    """Two legs, a body, arms that point the way: seen from far over the snow."""
    for s, f in ((-1, "east"), (1, "west")):
        b.set(x + s, y, z, stone(b))
        b.set(x + s, y + 1, z, mc("andesite_stairs", facing=f, half="top"))
        b.set(x + s, y + 3, z, mc("stone_slab", type="bottom"))
    b.fill(x, y + 1, z, x, y + 3, z, mc("andesite"))
    b.set(x, y + 2, z, mc("cobblestone"))
    b.set(x, y + 4, z, mc("cobblestone_wall"))


def runestone(b, x, z, h=3, y=1):
    """A carved stone with a bevelled top."""
    b.set(x, y, z, mc("polished_tuff"))
    for i in range(1, h):
        b.set(x, y + i, z, mc("chiseled_tuff" if i % 2 else "chiseled_tuff_bricks"))
    b.set(x, y + h, z, mc("polished_tuff_slab", type="bottom"))


def menhir(b, x, z, h, y=1):
    """A rough standing stone."""
    for i in range(h):
        b.set(x, y + i, z, mc(b.pick("tuff", "andesite", "stone", "tuff", "cobblestone")))
    b.set(x, y + h, z, mc(b.pick("andesite_slab", "tuff_slab", "stone_slab"), type="bottom"))


def ribs(b, cx, z, w=3, h=5, y=1):
    """A pair of whale ribs that nearly meet above the way."""
    for s in (-1, 1):
        b.fill(cx + s * w, y, z, cx + s * w, y + h - 3, z, mc(BONE, axis="y"))
        for i in range(1, w):
            b.set(cx + s * (w - i), y + h - 3 + min(i, 2), z, mc(BONE, axis="y" if i == 1 else "x"))


def fish(b, x0, x1, z, y=4, gaps=0.15):
    """A pole with split fish hanging from it to dry."""
    for x in range(x0, x1 + 1):
        b.set(x, y, z, mc("stripped_spruce_log", axis="x"))
        if x not in (x0, x1) and not b.chance(gaps):
            b.set(x, y - 1, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    for x in (x0, x1):
        b.fill(x, 1, z, x, y - 1, z, mc(b.p["fence"] + "_fence"))


def ship(b, cx, z0, n, w, y, skin="spruce", rail="dark_oak", built=1.0):
    """A boat of `n` blocks along z on a keel at height y, both ends raised. Of an unfinished one (`built` below 1) the ribs still show."""
    for i in range(n):
        z, t = z0 + i, abs(2 * i / (n - 1) - 1)
        half = round(w * (1 - t ** 3))
        b.set(cx, y, z, mc("dark_oak_log", axis="z" if half else "y"))
        if not half:
            b.fill(cx, y, z, cx, y + 3, z, mc("dark_oak_log", axis="y"))
            continue
        for s in (-1, 1):
            up = "west" if s > 0 else "east"
            for a in range(1, half):
                b.set(cx + s * a, y, z, mc(skin + "_stairs", facing=up, half="top"))
            x = cx + s * half
            if built < 1 and not b.chance(built):
                b.fill(x, y + 1, z, x, y + 2, z, mc(rail + "_fence"))
                continue
            b.set(x, y + 1, z, mc(skin + "_stairs", facing=up, half="top") if half > 1 else mc(skin + "_planks"))
            if t > 0.65:
                b.set(x, y + 2, z, mc(skin + "_planks"))
                b.set(x, y + 3, z, mc(rail + "_slab", type="bottom"))
            else:
                b.set(x, y + 2, z, mc(rail + "_slab", type="bottom"))


# ------------------------------------------------------------------ workshops
def mead_hall(p, seed=4110):
    """The long fire, the high seat, room for everybody: the tavern of the north."""
    b = Home(p, seed)
    base(b, 0, 0, 10, 11)
    walls(b, 0, 0, 10, 11, 2, 5)
    roof(b, [("z", 0, 11, 0, 10, 6, "<>")], eave="h", pitch="ssf")
    beam = mc(p["beam"], axis="x")
    b.fill(1, 6, 11, 9, 6, 11, beam)
    for x in (3, 7):
        b.fill(x, 2, 11, x, 9, 11, p["post"])
    for z in (3, 8):
        b.fill(1, 6, z, 9, 6, z, beam)
        for x in (3, 7):
            b.fill(x, 2, z, x, 5, z, p["post"])
        b.set(5, 5, z, mc("lantern", hanging="true"))
    # the smoke leaves through a louvre on the ridge
    b.air(5, 14, 5, 5, 15, 5)
    for z in (4, 6):
        b.set(5, 15, z, mc(whole(p["trim"])))
        b.set(5, 16, z, mc(p["fence"] + "_fence"))
    for z in range(3, 8):
        b.set(5, 17, z, mc(p["trim"] + "_slab", type="bottom"))
    for z in range(4, 7):
        b.set(5, 1, z, stone(b))
        b.set(5, 2, z, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    door(b, 5, 2, 11, "south")
    for x in (4, 6):
        b.fill(x, 2, 11, x, 5, 11, p["post"])
    b.set(5, 4, 11, mc("glass_pane"))
    win(b, 1, 3, 11, "south", w=2)
    win(b, 8, 3, 11, "south", w=2)
    win(b, 5, 8, 11, "south", h=2, trim="both", shutters=False)
    for x, c in ((4, 0), (6, 0)):
        flag(b, x, 9, 12, "south", p["cloth"][c], (("circle", p["cloth"][1]), ("border", p["cloth"][1])))
    for z in (2, 6):
        win(b, 0, 3, z, "west")
        win(b, 10, 3, z, "east")
    win(b, 5, 8, 0, "north", shutters=False)
    dragon(b, 5, 15, 12)
    dragon(b, 5, 15, -1, "north")
    steps(b, 4, 6, 12)
    # tables along the fire, benches with their backs to the walls
    for x, bench_x, f in ((3, 2, "west"), (7, 8, "east")):
        for z in range(4, 8):
            b.set(x, 2, z, mc(p["wood"] + "_slab", type="top"))
            seat(b, bench_x, 2, z, f)
            b.put(x, 3, z, b.pick(candles(3), mc("cake", bites=b.pick(0, 2)), mc("decorated_pot", facing="east"), mc("flower_pot"), AIR, AIR))
    lamp(b, 3, 5, 6)
    lamp(b, 7, 5, 5)
    b.fill(4, 2, 1, 6, 2, 1, mc(whole(p["wood"])))
    b.set(5, 2, 2, mc(p["wood"] + "_stairs", facing="north"))
    seat(b, 5, 3, 1, "north", wood=p["trim"])
    for x in (4, 6):
        flag(b, x, 5, 1, "south", p["cloth"][0], (("stripe_center", p["cloth"][1]), ("border", p["cloth"][1])))
        b.set(x, 3, 1, candles(4))
    for x in (1, 9):
        bed(b, x, 2, 2, "north")
        chest(b, 2 if x == 1 else 8, 2, 1, "south")
    b.set(1, 2, 10, mc("smoker", facing="east", lit="true"))
    for z in (8, 9):
        b.fill(1, 2, z, 1, 3, z, mc("stripped_spruce_log", axis="x"))
        b.set(2, 3, z, mc("tripwire_hook", facing="east", attached="false", powered="false"))
    b.set(1, 3, 10, mc("decorated_pot", facing="east"))
    for y in (2, 3):
        b.set(9, y, 9, mc(b.pick("packed_mud", "mud_bricks")))
    b.set(9, 2, 10, mc("packed_mud"))
    b.set(9, 2, 8, mc("hay_block", axis="z"))
    signboard(b, 2, 5, 12, "west", "mead")
    for x in (3, 7):
        b.set(x, 1, 12, mc(p["footing"] + "_wall"))
        b.set(x, 2, 12, mc("lantern", hanging="false"))
    bank(b, 0, 0, 10, 10)
    folk(b, (4, 2, 9))
    return b.done(5)


def stave_church(p, seed=4120):
    """Roof above roof, dragons on the gables: built of staves, the way shipwrights build."""
    wood, shingle = ("dark_oak", "spruce") if p["wall"] == "turf" else ("spruce", "dark_oak")
    q = {**p, "wall": "boards", "board": mc(wood + "_planks"), "gable": mc(wood + "_planks"), "post": mc(f"stripped_{shingle}_log", axis="y"),
         "beam": f"stripped_{shingle}_log", "roof": shingle, "cap": shingle, "lining": wood, "ridge": False}
    b = Home(q, seed)
    base(b, 0, 0, 10, 10)
    walls(b, 0, 0, 10, 10, 2, 4, posts=((3, 7), (3, 7)))
    walls(b, 2, 2, 8, 8, 6, 9, posts=((5,), (5,)))
    for x, z in ((2, 2), (8, 2), (2, 5), (8, 5), (2, 8), (8, 8)):
        b.fill(x, 2, z, x, 5, z, q["post"])
    b.fill(2, 5, 2, 8, 5, 2, mc(q["beam"], axis="x"))
    b.fill(2, 5, 8, 8, 5, 8, mc(q["beam"], axis="x"))
    for x in (2, 8):
        b.fill(x, 5, 3, x, 5, 7, mc(q["beam"], axis="z"))
    hip_ring(b, -1, -1, 11, 11, 4, q["trim"] + "_stairs")
    hip_ring(b, 0, 0, 10, 10, 5, shingle + "_stairs")
    hip_ring(b, 1, 1, 9, 9, 6, shingle + "_stairs")
    roof(b, [("z", 2, 8, 2, 8, 10, "<>")], eave="h", pitch="f")
    roof(b, [("z", 9, 10, 3, 7, 5, ">")], eave="", pitch="f")
    b.fill(4, 5, 10, 6, 5, 10, mc(q["beam"], axis="x"))
    b.air(4, 5, 9, 6, 5, 9)
    # the turret rides on the ridge
    walls(b, 4, 4, 6, 6, 14, 18)
    for x, z in ((5, 4), (5, 6), (4, 5), (6, 5)):
        b.set(x, 18, z, mc(q["fence"] + "_fence"))
    b.air(5, 11, 5, 5, 13, 5)
    steeple(b, 4, 4, 6, 6, 19)
    dragon(b, 5, 17, 9)
    dragon(b, 5, 17, 1, "north")
    dragon(b, 5, 10, 11)
    door(b, 5, 2, 10, "south")
    for x in (4, 6):
        b.fill(x, 2, 10, x, 4, 10, q["post"])
    b.set(5, 4, 10, mc("yellow_stained_glass"))
    b.set(5, 6, 10, mc("lantern", hanging="false"))
    b.set(5, 7, 10, AIR)
    for x in (1, 9):
        win(b, x, 3, 10, "south", shutters=False, trim=None)
        win(b, x, 3, 0, "north", shutters=False, trim=None)
    for z in (1, 5, 9):
        win(b, 0, 3, z, "west", shutters=False, trim=None)
        win(b, 10, 3, z, "east", shutters=False, trim=None)
    for x in (4, 6):
        win(b, x, 8, 8, "south", shutters=False, trim=None)
        win(b, x, 8, 2, "north", shutters=False, trim=None)
    for z in (4, 6):
        win(b, 2, 8, z, "west", shutters=False, trim=None)
        win(b, 8, 8, z, "east", shutters=False, trim=None)
    for y, c in ((3, "red"), (4, "yellow")):
        b.set(5, y, 0, mc(c + "_stained_glass"))
    # inside
    b.fill(3, 10, 5, 7, 10, 5, mc(q["beam"], axis="x"))
    lamp(b, 5, 7, 5)
    for x in (4, 5, 6):
        b.set(x, 2, 2, mc("chiseled_tuff" if x == 5 else "polished_tuff"))
        b.set(x, 3, 2, candles(4 if x == 5 else 2))
    for z in (5, 7):
        for x in (3, 4, 6, 7):
            seat(b, x, 2, z, "south")
    rug(b, 5, 3, 5, 8, 2, ("red", "red"))
    for x in (3, 7):  # fire bowls beside the altar, the smoke gathers under the high roof
        b.set(x, 1, 3, mc("chiseled_stone_bricks"))
        b.set(x, 2, 3, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    bed(b, 1, 2, 2, "north")
    chest(b, 2, 2, 1, "south")
    b.set(9, 2, 1, mc("brewing_stand", has_bottle_0="true", has_bottle_1="false", has_bottle_2="true"))
    shelf(b, 7, 8, 3, 1, "south")
    b.set(1, 5, 8, mc("lantern", hanging="true"))
    b.set(9, 5, 3, mc("lantern", hanging="true"))
    steps(b, 4, 6, 11)
    for x in (3, 7):
        b.set(x, 1, 12, mc(p["footing"] + "_wall"))
        b.set(x, 2, 12, mc("lantern", hanging="false"))
    folk(b, (5, 2, 4))
    return b.done(5, 12)


def boatyard(p, seed=4130):
    """A boat grows under the big roof, the builder lives next to it."""
    b = Home(p, seed)
    patch(b, 0, 0, 6, 11, ("coarse_dirt", "podzol", "gravel", "coarse_dirt"), 1)
    base(b, 6, 0, 10, 6, 0)
    walls(b, 6, 0, 10, 6, 1, 3)
    for z in (0, 4, 8, 11):
        for x in (0, 6):
            if x == 0 or z > 6:
                b.fill(x, 1, z, x, 5, z, p["post"])
    for x in (0, 6):
        b.fill(x, 5, 0, x, 5, 11, mc(p["beam"], axis="z"))
    b.fill(6, 4, 0, 6, 4, 6, side(p))
    roof(b, [("z", 0, 6, 6, 10, 4, "<>")])
    roof(b, [("z", 0, 11, 0, 6, 6, "()")])
    for z in (0, 11):
        b.fill(0, 5, z, 6, 5, z, mc(p["beam"], axis="x"))
    for z in (3, 8):
        b.fill(2, 1, z, 4, 1, z, mc("spruce_log", axis="x"))
    ship(b, 3, 1, 9, 2, 2, built=0.62)
    b.set(3, 5, 5, mc("lantern", hanging="true"))
    b.fill(3, 6, 5, 3, 8, 5, mc("chain", axis="y"))
    for z in (2, 6):  # shavings and planks below
        b.put(1, 1, z, mc("birch_slab", type="bottom"))
    b.put(5, 1, 7, mc("hay_block", axis="z"))
    b.put(1, 1, 9, mc("spruce_planks"))
    b.put(1, 2, 9, mc("spruce_slab", type="bottom"))
    b.put(1, 1, 10, mc("spruce_planks"))
    # the house
    door(b, 7, 1, 6, "south")
    win(b, 9, 2, 6, "south")
    win(b, 10, 2, 2, "east", w=2)
    win(b, 8, 2, 0, "north")
    stove(b, 7, 1, 1)
    bed(b, 9, 1, 2, "north")
    chest(b, 8, 1, 1, "south")
    b.set(9, 1, 4, mc("smithing_table"))
    seat(b, 9, 1, 5, "south")
    lamp(b, 8, 3, 3)
    rug(b, 7, 3, 8, 4, 1)
    # in front of it
    patch(b, 7, 7, 10, 11)
    for x, y in ((8, 1), (9, 1), (10, 1), (9, 2)):
        b.set(x, y, 8, mc("spruce_log", axis="x"))
    b.mob(9, 1, 10, "boat", Type="spruce")
    lantern_post(b, 10, 11)
    path(b, 7, 7, 7, 12)
    bank(b, 6, 0, 10, 5, "e")
    folk(b, (8, 1, 4))
    return b.done(7, 12)


WORKS = {"mead_hall": (3, 1, mead_hall), "stave_church": (2, 0, stave_church), "boatyard": (2, 0, boatyard)}


# ------------------------------------------------------------------ yards
def njalla(p, seed=4200):
    """A store on two trunks with their roots for feet: no wolverine climbs in."""
    b = Home(p, seed)
    patch(b, 0, 0, 6, 9, keep=0.7)
    for z in (2, 5):
        b.fill(3, 1, z, 3, 3, z, mc("spruce_log", axis="y"))
        for x, f in ((2, "east"), (4, "west")):
            b.set(x, 1, z, mc("spruce_stairs", facing=f))
        b.set(3, 1, z - 1 if z == 2 else z + 1, mc("spruce_stairs", facing="south" if z == 2 else "north"))
    for x in range(1, 6):
        for z in range(1, 7):
            b.set(x, 4, z, mc("spruce_log", axis="x"))
    q = {**p, "wall": "log", "log": "spruce_log", "gable": mc("spruce_planks")}
    b.p = q
    walls(b, 1, 1, 5, 6, 5, 6)
    roof(b, [("z", 1, 6, 1, 5, 7, "<>")])
    b.p = p
    door(b, 3, 5, 6, "south", wood="spruce")
    for i in range(4):
        b.set(3, 4 - i, 7 + i, mc("spruce_stairs", facing="north"))
        if i < 3:
            b.set(3, 3 - i, 7 + i, mc("spruce_stairs", facing="south", half="top"))
    chest(b, 2, 5, 2, "south")
    b.set(4, 5, 2, mc("hay_block", axis="x"))
    b.set(4, 5, 3, mc("decorated_pot", facing="west"))
    b.set(3, 6, 2, mc("lantern", hanging="true"))
    lantern_post(b, 5, 9)
    drift(b, 1, 3, 2, 5)
    drift(b, 5, 4, 2, 5)
    return b.done(3, 11)


def stonemen(p, seed=4210):
    """A family of stone men, and the smaller cairns children add to it."""
    b = Home(p, seed)
    patch(b, 1, 3, 8, 8, keep=0.5)
    stone_man(b, 2, 2)
    stone_man(b, 7, 4)
    for x, z, h in ((5, 1, 3), (0, 5, 2), (4, 5, 1), (9, 7, 2), (2, 7, 1), (8, 1, 2)):
        cairn(b, x, z, h)
    for x, z in ((4, 2), (1, 4), (6, 6), (9, 5)):
        drift(b, x, z, 2, 5)
    lantern_post(b, 5, 7)
    folk(b, child=(3, 1, 6))
    return b.done(4, 9)


def runes(p, seed=4220):
    """Stones with the names of those who sailed away."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 7):
            if math.hypot((x - 4) / 4.6, (z - 3) / 3.6) <= 1:
                b.set(x, 0, z, mc(b.pick("gravel", "coarse_dirt", "andesite", "gravel")))
    for x, z, h in ((4, 0, 4), (1, 1, 3), (7, 1, 3), (0, 3, 2), (8, 3, 2)):
        runestone(b, x, z, h)
    b.set(3, 1, 0, mc("polished_tuff_stairs", facing="east"))
    b.set(5, 1, 0, mc("polished_tuff_stairs", facing="west"))
    for x, z, n in ((4, 1, 4), (1, 2, 2), (7, 2, 3)):
        b.set(x, 1, z, candles(n))
    b.set(4, 0, 3, mc("cobbled_deepslate"))
    b.set(4, 1, 3, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
    path(b, 4, 4, 5, 8)
    return b.done(4, 8)


def whale(p, seed=4230):
    """The bones of the whale that fed three winters, a way leads through them."""
    b = Home(p, seed)
    path(b, 3, 5, 1, 11, 0.8)
    for i, z in enumerate((2, 4, 6, 8)):
        ribs(b, 4, z, 4 if i in (1, 2) else 3, 6 if i in (1, 2) else 5)
        if i in (1, 3):
            b.set(4, 6 if i == 1 else 5, z, mc(BONE, axis="x"))
            b.set(4, 5 if i == 1 else 4, z, mc("lantern", hanging="true"))
    # the skull at the far end
    for x in range(2, 7):
        for y in range(1, 4):
            if y < 3 or abs(x - 4) < 2:
                b.set(x, y, 0, mc(BONE, axis="z"))
    for x in (3, 5):
        b.set(x, 2, 0, mc("polished_blackstone"))
    for x in (2, 6):
        b.fill(x, 1, 1, x, 1, 1, mc(BONE, axis="z"))
    bench(b, 7, 9, "east", 2)
    drift(b, 1, 3, 2, 5)
    drift(b, 7, 6, 2, 5)
    return b.done(4, 11)


def icefishing(p, seed=4240):
    """A hole in the ice, a windbreak, and patience."""
    b = Home(p, seed)
    for x in range(0, 10):
        for z in range(0, 9):
            d = math.hypot((x - 4.5) / 5, (z - 4) / 4.4)
            if d <= 0.85:
                b.set(x, 0, z, mc("packed_ice"))
                b.set(x, 1, z, AIR)
            elif d <= 1.05:
                b.set(x, 0, z, mc("snow_block"))
                if abs(x - 5) > 1 or z < 6:
                    drift(b, x, z, 2, 5)
    for x, z in ((3, 4), (7, 3)):
        b.set(x, 0, z, mc("water", level=0))
    b.set(4, 1, 4, mc("lantern", hanging="false"))
    b.set(8, 1, 3, mc("lantern", hanging="false"))
    b.set(3, 1, 3, mc("spruce_stairs", facing="north"))
    b.set(6, 1, 3, mc("spruce_stairs", facing="west"))
    for x in (2, 3, 4):  # hides on a frame against the wind
        b.set(x, 1, 2, mc(p["fence"] + "_fence"))
        b.set(x, 2, 2, mc(p["fence"] + "_fence"))
        b.set(x, 2, 1, mc("brown_wall_banner" if x != 3 else "light_gray_wall_banner", facing="north"), {"id": "minecraft:banner"})
    chest(b, 2, 1, 5, "east")
    b.set(5, 1, 5, mc("decorated_pot", facing="south"))
    fish(b, 1, 6, 9, 3)
    lantern_post(b, 9, 8)
    folk(b, child=(5, 1, 2))
    return b.done(8, 10)


def peatyard(p, seed=4250):
    """The cut bog and the peat stacked to dry: this burns when no wood is left."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 5):
            b.set(x, 0, z, AIR if 0 < x < 8 and 0 < z < 4 else mc(b.pick("mud", "packed_mud", "coarse_dirt")))
            if 0 < x < 8 and 0 < z < 4 and (x + z) % 4 == 0:
                b.set(x, 0, z, mc(b.pick("packed_mud", "mud")))
    for x, z in ((0, 0), (8, 2)):
        b.set(x, 1, z, mc("packed_mud"))
    patch(b, 0, 5, 8, 10, keep=0.7)
    for x in (0, 3, 6):
        peat(b, x, 6, x + 1, 7, 3 if x == 3 else 2)
    for x in range(5, 9):
        b.set(x, 3, 6, mc(p.get("cap", "spruce") + "_slab", type="bottom"))
        b.set(x, 3, 7, mc(p.get("cap", "spruce") + "_slab", type="bottom"))
    b.fill(8, 1, 7, 8, 2, 7, mc(p["fence"] + "_fence"))
    b.fill(5, 1, 7, 5, 2, 7, mc(p["fence"] + "_fence"))
    b.set(2, 1, 9, mc("packed_mud"))
    boots(b, 3, 1, 9, 0x4A3528)
    lantern_post(b, 7, 9)
    return b.done(4, 11)


def hides(p, seed=4260):
    """Hides stretched to dry in the wind."""
    b = Home(p, seed)
    patch(b, 0, 0, 9, 8)
    rack(b, 0, 5, 1, ("brown", "white", "gray", "brown"))
    rack(b, 4, 9, 4, ("light_gray", "brown", None, "white"))
    rack(b, 0, 3, 6, ("gray", "brown"))
    for x in (7, 8):
        b.set(x, 1, 1, mc(b.pick("white_wool", "brown_wool")))
    b.set(7, 2, 1, mc("light_gray_carpet"))
    chest(b, 8, 1, 7, "south")
    b.set(7, 1, 7, mc("stripped_spruce_log", axis="x"))
    lantern_post(b, 9, 7)
    return b.done(5, 9)


def stockfish(p, seed=4270):
    """Racks full of cod: the wind of a whole winter makes it hard as wood."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 9, keep=0.8)
    for z in (1, 4, 7):
        fish(b, 0, 8, z)
        if z < 7:
            for x in (0, 4, 8):
                b.fill(x, 5, z, x, 5, z + 3, mc("stripped_spruce_log", axis="z"))
    for x in (2, 6):
        fish(b, x - 1, x + 1, 4, 4, 0)
        b.air(x - 1, 1, 4, x - 1, 3, 4)
        b.air(x + 1, 1, 4, x + 1, 3, 4)
    b.set(4, 4, 6, mc("lantern", hanging="true"))
    b.set(4, 4, 3, mc("lantern", hanging="true"))
    sled(b, 9, 3, p["wood"], "hay")
    return b.done(4, 10)


# name: (weight, how many a village may have, builder)
YARDS = {
    "njalla": (3, 2, njalla), "stonemen": (2, 1, stonemen), "runes": (2, 1, runes), "whale": (2, 1, whale), "icefishing": (2, 1, icefishing),
    "peatyard": (3, 2, peatyard), "hides": (2, 2, hides), "stockfish": (3, 2, stockfish),
}


# ------------------------------------------------------------------ squares
def little_stones(p):
    """Four old stones around the fire of a hamlet."""
    b = plaza(p, 1910, 13, paved=2.3)
    fire(b, 6, 6, True)
    for (x, z), h in {(6, 1): 4, (11, 6): 3, (6, 11): 3, (1, 6): 4}.items():
        menhir(b, x, z, h)
        dx, dz = (1, 0) if x == 6 else (0, 1)
        menhir(b, x + dx, z + dz, h - 2)
    log_seats(b, ((6, 3, "x"), (7, 3, "x"), (5, 9, "x"), (6, 9, "x"), (3, 6, "z"), (9, 6, "z")))
    middle(b, 6, 8)
    lantern_post(b, 11, 4, 3)
    lantern_post(b, 1, 8, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_ribs(p):
    """The way into the hamlet leads through a whale."""
    b = plaza(p, 1911, 13, paved=1.6)
    for z in (3, 6, 9):
        ribs(b, 6, z, 2, 5 if z != 6 else 6)
    for z in range(3, 10):
        b.set(6, 5 if z not in (5, 6, 7) else 6, z, mc(BONE, axis="z"))
    b.set(6, 5, 6, mc("lantern", hanging="true"))
    middle(b, 6, 7)
    bench(b, 5, 11, "south")
    peat(b, 4, 0, 6, 0)
    stone_man(b, 11, 5)
    lantern_post(b, 1, 7, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def stones(p):
    """A ring of standing stones older than the village; the feasts are held between them."""
    b = plaza(p, 1912, 17, paved=3.2)
    for x0, z0, dx, dz in ((7, 2, 1, 0), (7, 14, 1, 0), (2, 7, 0, 1), (14, 7, 0, 1)):
        for i in (0, 2):
            b.fill(x0 + dx * i, 1, z0 + dz * i, x0 + dx * i, 4, z0 + dz * i, AIR)
            menhir(b, x0 + dx * i, z0 + dz * i, 4)
            b.set(x0 + dx * i, 5, z0 + dz * i, AIR)
        for i in (-1, 0, 1, 2, 3):
            b.set(x0 + dx * i, 5, z0 + dz * i, mc(b.pick("tuff", "stone", "andesite")) if 0 <= i <= 2 else mc("tuff_slab", type="top"))
    for x, z, h in ((5, 2, 3), (11, 14, 3), (14, 5, 2), (2, 11, 3), (14, 10, 1), (10, 2, 1)):
        menhir(b, x, z, h)
    fire(b, 8, 8, True)
    for x, z in ((7, 8), (9, 8), (8, 7), (8, 9)):
        b.set(x, 1, z, mc(p["step"] + "_slab", type="bottom"))
    log_seats(b, ((7, 5, "x"), (8, 5, "x"), (9, 5, "x"), (7, 11, "x"), (8, 11, "x"), (5, 7, "z"), (5, 8, "z"), (11, 8, "z"), (11, 9, "z")))
    middle(b, 8, 10)
    lantern_post(b, 15, 9, 3)
    lantern_post(b, 1, 7, 3)
    lantern_post(b, 7, 15, 3)
    bell_stand(b, 10, 0)
    b.mob(6, 1, 10, "iron_golem")
    return closed(b)


def rock(p):
    """The law is spoken from this rock; whoever wants to be heard rings its bell."""
    b = plaza(p, 1913, 17, paved=0)
    for x in range(3, 14):
        for z in range(3, 14):
            d = math.hypot((x - 8) / 4.6, (z - 7) / 3.9) + b.rng.uniform(-0.06, 0.06)
            h = min(3, round(4.3 * math.sqrt(1 - d * d))) if d < 1 else 0
            for y in range(1, h + 1):
                b.set(x, y, z, mc(b.pick("stone", "andesite", "stone", "tuff", "mossy_cobblestone") if y < 3 else b.pick("stone", "andesite")))
    for i in range(3):
        for x in (7, 8, 9):
            b.set(x, 3 - i, 9 + i, mc(p["step"] + "_stairs", facing="north"))
            b.fill(x, 1, 9 + i, x, 3 - i, 9 + i, stone(b)) if i < 2 else None
            b.set(x, 3 - i, 9 + i, mc(p["step"] + "_stairs", facing="north"))
            b.air(x, 4 - i, 9 + i, x, 5, 9 + i)
    b.fill(7, 3, 6, 9, 3, 8, mc("polished_andesite"))
    for x in (6, 10):
        b.fill(x, 4, 6, x, 6, 6, p["post"])
    for x in range(5, 12):
        b.set(x, 7, 6, mc(p["beam"], axis="x"))
    b.set(8, 6, 6, mc("bell", attachment="ceiling", facing="north", powered="false"))
    for x in (7, 9):
        flag(b, x, 6, 5, "north", p["cloth"][0], (("border", p["cloth"][1]),)) if b.get(x, 6, 6) else None
    for x in (5, 11):
        b.set(x, 6, 6, mc("lantern", hanging="true"))
    log_seats(b, ((6, 14, "x"), (7, 14, "x"), (9, 14, "x"), (10, 14, "x"), (6, 12, "x"), (10, 12, "x")))
    middle(b, 8, 13)
    cairn(b, 2, 8, 3)
    stone_man(b, 14, 8)
    lantern_post(b, 15, 6, 3)
    lantern_post(b, 1, 10, 3)
    lantern_post(b, 6, 1, 3)
    b.mob(12, 1, 12, "iron_golem")
    return closed(b)


def longship(p):
    """The ship of the forefathers rests here until somebody needs it again."""
    b = plaza(p, 1914, 21, paved=0)
    red, pale = p["cloth"]
    for z in (6, 10, 14):
        b.fill(8, 1, z, 12, 1, z, mc("spruce_log", axis="x"))
        for x in (7, 13):
            b.set(x, 1, z, mc("spruce_stairs", facing="east" if x == 7 else "west"))
    ship(b, 10, 2, 17, 2, 2)
    for z, s in ((2, "north"), (18, "south")):
        d = -1 if s == "north" else 1
        b.fill(10, 5, z, 10, 6, z, mc("dark_oak_log", axis="y"))
        b.set(10, 7, z, mc("dark_oak_stairs", facing="north" if d > 0 else "south", half="top"))
        b.set(10, 8, z, mc("dark_oak_stairs", facing="north" if d > 0 else "south"))
        b.set(10, 8, z - d, mc("dark_oak_slab", type="bottom"))
        b.set(10, 7, z + d, mc("dark_oak_trapdoor", facing=s, half="top", open="false"))
        b.set(10, 4, z - d, mc("dark_oak_stairs", facing="south" if d > 0 else "north", half="bottom"))
    for i, z in enumerate(range(5, 16)):  # shields along the rail
        for x, f in ((7, "west"), (13, "east")):
            if i % 2 == 0:
                b.set(x, 4, z, mc(("mangrove", "birch", "warped")[i // 2 % 3] + "_trapdoor", facing=f, half="bottom", open="true"))
    b.fill(10, 3, 10, 10, 13, 10, mc("spruce_log", axis="y"))
    b.fill(6, 12, 10, 14, 12, 10, mc("stripped_spruce_log", axis="x"))
    b.set(10, 14, 10, mc("spruce_fence"))
    b.set(10, 15, 10, mc("lantern", hanging="false"))
    for x in range(6, 15):
        for y in range(6, 12):
            b.set(x, y, 11 if y in (6, 11) else 12, mc(f"{red if (x - 6) % 4 < 2 else pale}_wool"))
    for z in (5, 7, 13, 15):
        for x in (9, 10, 11):
            b.set(x, 3, z, mc("spruce_slab", type="top"))
    chest(b, 10, 3, 8, "south", "living/present")
    middle(b, 6, 11)
    stone_man(b, 17, 10)
    fire(b, 3, 9)
    log_seats(b, ((3, 7, "x"), (1, 9, "z"), (3, 11, "x")))
    bench(b, 17, 12, "east", 2)
    bell_stand(b, 18, 18)
    for x, z in ((2, 13), (18, 7), (13, 2), (7, 18)):
        lantern_post(b, x, z, 3)
    b.mob(16, 1, 14, "iron_golem")
    b.mob(5, 1, 7, "iron_golem")
    return closed(b)


SQUARES = {
    "hamlet": {"little_stones": little_stones, "little_ribs": little_ribs},
    "village": {"stones": stones, "rock": rock},
    "town": {"longship": longship},
}


# ------------------------------------------------------------------ roadside
def side_cairn(p):
    b = Home(p, 1740)
    cairn(b, 0, 0, 3)
    b.set(1, 1, 0, mc("cobblestone_slab", type="bottom"))
    return spot(b)


def side_stone_man(p):
    b = Home(p, 1741)
    stone_man(b, 0, 0)
    return spot(b)


def side_runestone(p):
    b = Home(p, 1742)
    runestone(b, 0, 0, 3)
    b.set(1, 1, 0, candles(2))
    return spot(b)


def side_rib(p):
    """A lantern hanging from the rib of a whale."""
    b = Home(p, 1743)
    b.fill(0, 1, 0, 0, 3, 0, mc(BONE, axis="y"))
    b.set(1, 4, 0, mc(BONE, axis="x"))
    b.set(0, 4, 0, mc(BONE, axis="y"))
    b.set(2, 4, 0, mc(BONE, axis="x"))
    b.set(2, 3, 0, mc("lantern", hanging="true"))
    return spot(b)


def side_peat(p):
    b = Home(p, 1744)
    peat(b, 0, 0, 2, 0)
    return spot(b, 1)


THINGS = {"cairn": (3, side_cairn), "stone_man": (2, side_stone_man), "runestone": (1, side_runestone), "rib": (3, side_rib), "peat": (3, side_peat)}
