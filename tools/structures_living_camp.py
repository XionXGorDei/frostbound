"""What a camp of the nomads has besides its homes: the tents of the craftsmen, places for sleds and dogs, totems, fires. The palettes, skins and
solids come from structures_living_nomads.py."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT, middle, sled
from structures_living import (Home, bed, bell_post, bell_stand, bench, candles, chest, fence_line, firewood, flag, flue, folk, lantern_post, plaque,
                               rack, seat, signboard, stone, stove)
from structures_living_farms import NOBODY
from structures_living_nomads import (FIRE, HANGING, ICE, SNOW, STANDING, canopy, disc, dome, entry, felt, furs, ground, opened, pointed, poles,
                                      ridged, sewn, skin, smoke_hole)
from structures_living_north import BONE, fish, runestone, ship, stone_man
from structures_living_squares import closed, fire, log_seats, plaza
from structures_living_streets import spot
from structures_living_yards import drift, patch

RED_HAT, HAT = (mc(kind + "_mushroom_block", down="false", **{side: "true" for side in ("east", "north", "south", "up", "west")})
                for kind in ("red", "brown"))


# ------------------------------------------------------------------ helpers
def totem(b, x, z, h=7, y=1, wings=True):
    """A carved pole of painted beasts, one on the shoulders of the other; the uppermost spreads its wings."""
    paint = ["mangrove", "warped", "spruce", "acacia"]
    b.rng.shuffle(paint)
    faces = [mc("dropper", facing="south", triggered="false"), mc("observer", facing="south", powered="false"),
             mc("dispenser", facing="south", triggered="false")]
    b.set(x, y, z, stone(b))
    for i in range(1, h):
        wood = paint[(i // 2) % 4]
        if i % 2 == 0:
            b.set(x, y + i, z, faces[(i // 2) % 3])
            b.set(x, y + i, z + 1, mc(wood + "_trapdoor", facing="south", half="top", open="false"))
        else:
            b.set(x, y + i, z, mc(("stripped_" + wood) + ("_stem" if wood == "warped" else "_log"), axis="y"))
    top = y + h - 1
    if wings:
        for s, f in ((-1, "east"), (1, "west")):
            b.set(x + s, top, z, mc("warped_stairs", facing=f, half="top"))
            b.set(x + s, top + 1, z, mc("warped_slab", type="bottom"))
    b.set(x, top + 1, z, mc("mangrove_slab", type="bottom"))


def counter(b, x0, x1, z, *goods):
    """A market counter along x, `goods` stand on it from left to right."""
    for x, thing in zip(range(x0, x1 + 1), goods):
        b.set(x, 1, z, mc(b.p["wood"] + "_stairs", facing="north", half="top"))
        if thing:
            b.set(x, 2, z, thing)


def mammoth(b, cx, z0, y=1):
    """A beast of stone, half as big as the real ones were."""
    def fur():
        return mc(b.pick("tuff", "tuff", "andesite", "cobbled_deepslate"))
    for x in (cx - 1, cx + 1):
        for z in (z0, z0 + 3):
            b.set(x, y, z, fur())
    for x in range(cx - 1, cx + 2):
        for z in range(z0, z0 + 4):
            b.set(x, y + 1, z, fur())
            b.set(x, y + 2, z, fur())
    for z in range(z0 + 1, z0 + 5):
        b.set(cx, y + 3, z, fur())
    b.set(cx, y + 3, z0, mc("tuff_stairs", facing="south"))
    b.set(cx, y + 4, z0 + 3, mc("tuff_slab", type="bottom"))
    for x, f in ((cx - 1, "east"), (cx + 1, "west")):
        b.set(x, y + 3, z0 + 2, mc("tuff_stairs", facing=f))
        b.set(x, y + 1, z0 + 4, mc("diorite_wall", up="true", north="low", south="low"))
        b.set(x, y + 1, z0 + 5, mc("diorite_wall", up="true", north="low"))
        b.set(x, y + 2, z0 + 5, mc("diorite_wall", up="true"))
    b.set(cx, y + 2, z0 + 4, fur())
    b.set(cx, y + 1, z0 + 4, mc("tuff_wall"))
    b.set(cx, y, z0 + 4, mc("tuff_wall"))


def heap(b, cx, cz, r, h, y=1):
    """Stones thrown on a heap by everybody who came past."""
    for i in range(h):
        for x, z in sorted(disc(cx, cz, r * (1 - i / h) + 0.4)):
            b.set(x, y + i, z, stone(b))
            if (x, z) not in disc(cx, cz, r * (1 - (i + 1) / h) + 0.4) and b.chance(0.35):
                b.free(x, y + i + 1, z, mc(b.pick("cobblestone_slab", "andesite_slab", "stone_slab"), type="bottom"))


def ribbons(b, x, z, y0, y1, colors=("blue", "white", "red", "green", "yellow")):
    """A pole with ribbons of five colours on all its sides."""
    b.fill(x, y0, z, x, y1, z, mc("spruce_log", axis="y"))
    n = 0
    for y in range(y1, y0 - 1, -1):
        for side in ("south", "west", "north", "east"):
            dx, dz = OUT[side]
            if (y + n) % 2 == 0 or y == y1:
                b.free(x + dx, y, z + dz, mc(f"{colors[n % len(colors)]}_wall_banner", facing=side), {"id": "minecraft:banner"})
            n += 1
    b.set(x, y1 + 1, z, mc("spruce_fence"))
    b.set(x, y1 + 2, z, STANDING)


# ------------------------------------------------------------------ tents of the craftsmen
def trader(p, seed=5200):
    """He comes with the caravan and stays while the snow lies: that is, always."""
    b = Home(p, seed)
    felt(b, 5, 4, 4.35)
    entry(b, 5, 8, hood=False)
    canopy(b, 1, 9, 9, 12, 4, -1, stripes=p["cloth"])
    counter(b, 1, 3, 11, mc("decorated_pot", facing="south"), candles(3, "red"), mc("red_carpet"))
    counter(b, 7, 9, 11, mc("orange_carpet"), STANDING, mc("decorated_pot", facing="south"))
    chest(b, 2, 1, 9, "south", "living/market")
    b.set(1, 1, 9, mc("hay_block", axis="y"))
    b.set(8, 1, 9, mc("red_wool"))
    b.set(9, 1, 9, mc("yellow_wool"))
    b.set(8, 2, 9, mc("white_wool"))
    b.set(9, 2, 9, mc("orange_carpet"))
    plaque(b, 2, 1, 12, "south", "caravan")
    plaque(b, 8, 1, 12, "south", "carpets")
    patch(b, 0, 9, 10, 13)
    bed(b, 2, 1, 4, "north")
    b.put(8, 1, 4, mc("cartography_table"))
    b.put(8, 1, 3, mc("decorated_pot", facing="west"))
    chest(b, 5, 1, 1, "south")
    b.put(4, 1, 1, mc("bookshelf"))
    b.put(3, 1, 6, STANDING)
    furs(b, disc(5, 4, 3.3), 0.75)
    folk(b, (6, 1, 5))
    return b.done(5)


def forge_tent(p, seed=5210):
    """Open in front, for a smith needs air and light more than warmth."""
    b, c = Home(p, seed), 4
    solid = ridged(c, 0, 8, (4, 4, 4, 3, 2, 1))
    for x, z in sorted(solid[1]):
        b.set(x, 0, z, stone(b))
    skin(b, solid, soot=1, over=lambda x, y, z: mc("stripped_spruce_wood", axis="y") if z in (4, 8) else None)
    opened(b, solid, 8)
    b.set(c, 1, 1, mc("blast_furnace", facing="south", lit="true"))
    flue(b, c, 1, 2, 2, "cobbled_deepslate_wall")
    b.set(c + 1, 1, 1, mc("furnace", facing="south", lit="true"))
    b.set(c + 1, 2, 1, mc("cobblestone_slab", type="bottom"))
    b.set(c - 1, 1, 1, mc("bricks"))
    b.set(c - 1, 2, 1, mc("brick_slab", type="bottom"))
    b.set(c, 1, 4, mc("anvil", facing="east"))
    b.set(c + 2, 1, 5, mc("grindstone", face="floor", facing="west"))
    b.set(c - 2, 0, 5, mc("water", level=0))
    b.set(c - 3, 1, 5, STANDING)
    for x in (c - 3, c + 3):
        bed(b, x, 1, 3, "north")
    chest(b, c - 2, 1, 1, "south", "living/smithy")
    for x, z in ((c + 3, 6), (c + 3, 7), (c + 2, 7)):
        b.set(x, 1, z, mc("black_concrete_powder"))
    b.set(c - 3, 1, 7, mc("stripped_spruce_log", axis="z"))
    b.set(c - 3, 2, 7, mc("iron_trapdoor", facing="south", half="bottom", open="false", powered="false"))
    b.set(c, 5, 5, HANGING)
    rack(b, 9, 12, 2, ("gray", "brown"))
    firewood(b, 10, 12, 5, 2)
    b.set(10, 1, 7, mc("damaged_anvil", facing="south"))
    patch(b, 0, 9, 12, 9)
    patch(b, 9, 3, 12, 8)
    signboard(b, 8, 3, 9, "east", "smithy")
    folk(b, (c - 1, 1, 5), (c + 1, 1, 6))
    return b.done(c)


def leather_tent(p, seed=5220):
    """Every hide of the herd passes through here."""
    b, c = Home(p, seed), 4
    ground(b, disc(c, c, 4.3), (c, c))
    solid = pointed(c, c, 4, 7)
    top = skin(b, solid, (3,), 1)
    poles(b, solid, c, c, mc("stripped_dark_oak_wood", axis="y"), ("s", "nw", "ne", "sw", "se"))
    smoke_hole(b, c, c, top, top - 1)
    entry(b, c, c + 4)
    plaque(b, c, 3, c + 5, "south", "furrier")
    b.put(c + 2, 1, c, mc("water_cauldron", level=3))
    b.put(c + 3, 1, c, mc("brown_wool"))
    bed(b, c - 2, 1, c, "north")
    chest(b, c, 1, c - 2, "south")
    b.put(c + 1, 1, c - 2, mc("white_wool"))
    b.set(c + 1, 2, c - 2, mc("brown_carpet"))
    b.put(c - 3, 1, c, STANDING)
    furs(b, disc(c, c, 3.2), 0.8)
    rack(b, 9, 12, 1, ("brown", "white"))
    rack(b, 9, 12, 6, ("orange", "light_gray"))
    for x, col in ((10, "brown"), (11, "white")):  # hides on the scraping beam
        b.set(x, 1, 4, mc("stripped_spruce_log", axis="x"))
        b.set(x, 2, 4, mc(col + "_carpet"))
    patch(b, 9, 0, 12, 9)
    patch(b, c - 1, c + 5, c + 1, c + 5)
    folk(b, (c + 1, 1, c + 1))
    return b.done(c)


def weaver(p, seed=5230):
    """The loom is as tall as the house; a carpet takes a winter, and there are many of those."""
    b = Home(p, seed)
    felt(b, 3, 5, 3.35)
    entry(b, 3, 8, hood=False)
    b.fill(2, 3, 9, 4, 3, 9, mc(p["trim"] + "_slab", type="top"))
    bed(b, 1, 1, 5, "north")
    b.put(5, 1, 5, mc("loom", facing="west"))
    chest(b, 3, 1, 3, "south")
    b.put(2, 1, 3, mc("orange_wool"))
    b.put(4, 1, 3, STANDING)
    furs(b, disc(3, 5, 2.4), 0.8)
    for x in (7, 12):
        b.fill(x, 1, 4, x, 6, 4, p["post"])
    for x in range(7, 13):
        b.set(x, 7, 4, mc(p["beam"], axis="x"))
    for y, row in zip(range(6, 1, -1), ("rrrr", "rwwr", "woow", "rwwr", "rrrr")):
        for x, k in zip(range(8, 12), row):
            b.set(x, y, 4, mc({"r": "red_wool", "w": "white_wool", "o": "orange_wool"}[k]))
    for x in range(8, 12):  # the threads still waiting
        b.set(x, 1, 4, mc("white_stained_glass_pane"))
    bench(b, 9, 6, "south", 2)
    b.set(8, 1, 6, mc("yellow_wool"))
    b.set(8, 2, 6, mc("red_carpet"))
    b.set(11, 1, 6, mc("decorated_pot", facing="north"))
    rack(b, 8, 12, 1, ("red", "white", "orange"), "north")
    patch(b, 7, 1, 12, 9)
    signboard(b, 7, 3, 5, "west", "carpets")
    folk(b, (3, 1, 7))
    return b.done(3)


def shaman(p, seed=5240):
    """Black hides, blue lamps. He knows when the storm comes, and he is asked first. The fire is a common one: with Cold Sweat soul fire chills."""
    q = {**p, "mix": {**p["mix"], "skin": ["gray_wool"] * 3 + ["black_wool", "brown_wool"], "soot": ["black_wool"], "band": ["cyan_wool"]},
         "dotted": False, "trim": "dark_oak", "furs": ("gray", "cyan", "black", "purple")}
    b, c = Home(q, seed), 6
    ground(b, disc(c, c, 4.9), (c, c))
    solid = pointed(c, c, 4.6, 10)
    top = skin(b, solid, (3, 7))
    poles(b, solid, c, c, mc(BONE, axis="y"))
    smoke_hole(b, c, c, top, top - 2)
    entry(b, c, c + 4)
    plaque(b, c, 3, c + 5, "south", "shaman")
    bed(b, c - 3, 1, c, "north", "cyan")
    b.put(c + 1, 1, c - 3, mc("brewing_stand", **{f"has_bottle_{i}": "true" if i else "false" for i in range(3)}))
    b.put(c, 1, c - 3, mc(BONE, axis="x"))
    b.set(c, 2, c - 3, mc("skeleton_skull", rotation=8, powered="false"))
    chest(b, c - 1, 1, c - 3, "south")
    b.put(c + 3, 1, c - 1, mc("chiseled_bookshelf", facing="west", **{f"slot_{i}_occupied": "false" for i in range(6)}))
    b.set(c + 3, 2, c - 1, candles(4, "cyan"))
    b.put(c + 3, 1, c + 1, mc("soul_lantern", hanging="false"))
    b.put(c - 2, 1, c - 2, mc("soul_lantern", hanging="false"))
    furs(b, disc(c, c, 3.7), 0.6)
    totem(b, 1, c + 4, 7)
    totem(b, 11, c + 4, 6)
    for x in (2, 10):
        b.set(x, 1, c + 5, candles(3, "white"))
    patch(b, c - 2, c + 5, c + 2, c + 6)
    folk(b, (c + 1, 1, c + 2))
    return b.done(c)


def hunters(p, seed=5250):
    """A low tent and a range: who hits three times gets the soup first."""
    b, c = Home(p, seed), 3
    solid = ridged(c, 0, 7, (3, 3, 2, 1))
    ground(b, solid[1], None, 0.3)
    skin(b, solid, soot=0)
    for z in (0, 7):
        for x in (c - 1, c + 1):
            b.fill(x, 5, z, x, 5 + (x > c), z, mc(p["fence"] + "_fence"))
    entry(b, c, 7, 1, hood=False)
    plaque(b, c, 3, 8, "south", "hunters")
    for z, col in ((2, "white"), (4, "brown"), (6, "white")):  # skins dry on the sides
        b.set(7, 2, z, mc(col + "_wall_banner", facing="east"), {"id": "minecraft:banner"})
    for x in (c - 2, c + 2):
        bed(b, x, 1, 3, "north")
    chest(b, c, 1, 1, "south")
    b.put(c - 2, 1, 5, mc("fletching_table"))
    b.put(c + 2, 1, 5, mc("hay_block", axis="z"))
    b.set(c, 3, 4, HANGING)
    furs(b, {(x, z) for x in range(1, 6) for z in range(1, 7)}, 0.5)
    for x, y in ((9, 3), (10, 2), (11, 3), (12, 2)):
        b.fill(x, 1, 0, x, y, 0, mc("hay_block", axis="x" if x % 2 else "z"))
    for x, y in ((9, 2), (11, 2)):
        b.set(x, y, 0, mc("target", power=0))
    b.set(10, 3, 0, mc("target", power=0))
    b.set(12, 1, 0, mc("target", power=0))
    b.fill(9, 1, 8, 12, 1, 8, mc("stripped_spruce_log", axis="x"))
    b.set(12, 2, 8, STANDING)
    fire(b, 10, 11)
    log_seats(b, ((12, 10, "z"), (12, 11, "z"), (8, 11, "z"), (8, 12, "z")))
    patch(b, 8, 1, 12, 9)
    patch(b, 2, 8, 12, 12)
    folk(b, (4, 1, 5))
    return b.done(c)


def fisher(p, seed=5260):
    """A tent on the ice with the hole inside: he fishes in his slippers."""
    b = Home({**p, "mix": {**p["mix"], "band": ["light_blue_wool"]}, "dotted": True}, seed)
    for x in range(0, 13):
        for z in range(0, 12):
            d = math.hypot((x - 6) / 6.6, (z - 5) / 5.6)
            if d <= 0.86:
                b.set(x, 0, z, ICE)
                b.set(x, 1, z, AIR)
            elif d <= 1.05:
                b.set(x, 0, z, SNOW)
                if not 2 < x < 7 or z < 6:
                    drift(b, x, z, 2, 5)
    tent = {1 + i: {(4 + dx, 4 + dz) for dx in range(-w, w + 1) for dz in range(-w, w + 1)} for i, w in enumerate((3, 3, 2, 1))}
    skin(b, tent, (2,), 0)
    for x in (1, 7):
        for z in (1, 7):
            b.fill(x, 1, z, x, 2, z, p["post"])
    b.set(4, 5, 4, mc(p["fence"] + "_fence"))
    flag(b, 4, 5, 5, "south", "light_blue", (("flower", "white"),))
    entry(b, 4, 7, 1, hood=False)
    plaque(b, 4, 3, 8, "south", "fishery")
    for x in range(2, 7):
        for z in range(2, 7):
            b.set(x, 0, z, mc(p["floor"]) if (x, z) not in ((4, 3), (4, 4)) else mc("water", level=0))
    bed(b, 2, 1, 4, "north")
    chest(b, 2, 1, 6, "east")
    b.put(6, 1, 3, mc("barrel", facing="west"))
    b.put(6, 1, 4, mc("decorated_pot", facing="west"))
    seat(b, 5, 1, 4, "east")
    stove(b, 6, 2, 1, "west", 1)
    b.put(3, 1, 2, STANDING)
    furs(b, {(x, z) for x in range(2, 7) for z in range(2, 7) if (x, z) not in ((4, 3), (4, 4))}, 0.5)
    for x, z in ((9, 3), (10, 7)):
        b.set(x, 0, z, mc("water", level=0))
        b.set(x + 1, 1, z, STANDING)
    b.set(9, 1, 2, mc(p["wood"] + "_stairs", facing="north"))
    fish(b, 7, 12, 11, 3)
    b.fill(3, 0, 8, 5, 0, 11, mc("dirt_path"))
    b.air(3, 1, 8, 5, 1, 11)
    folk(b, (5, 1, 6))
    return b.done(4)


def smoke_tent(p, seed=5270):
    """As narrow as a chimney, and that is what it is."""
    b, c = Home(p, seed), 4
    ground(b, disc(c, c, 3.6), (c, c))
    solid = pointed(c, c, 3.4, 10)
    top = skin(b, solid, (), 4)
    poles(b, solid, c, c, mc("stripped_spruce_wood", axis="y"))
    smoke_hole(b, c, c, top, top - 3)
    entry(b, c, c + 3)
    plaque(b, c, 3, c + 4, "south", "smokehouse")
    for dx, dz in OUT.values():  # sides of meat above the fire
        b.put(c + dx, 5, c + dz, mc("spruce_log", axis="x" if dx else "z"))
        b.put(c + dx, 4, c + dz, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    b.put(c, 1, c - 2, mc("smoker", facing="south", lit="true"))
    bed(b, c - 2, 1, c, "north")
    chest(b, c + 2, 1, c, "west")
    b.put(c + 1, 1, c - 2, STANDING)
    furs(b, disc(c, c, 2.7), 0.5)
    rack(b, 8, 12, 2, ("red", "brown", "red"))
    fish(b, 8, 12, 5)
    firewood(b, 9, 11, 8, 2)
    patch(b, 8, 1, 12, 8)
    patch(b, c - 1, c + 4, c + 1, c + 4)
    folk(b, (c + 1, 1, c + 1))
    return b.done(c)


def sweat_lodge(p, seed=5280):
    """Hot stones, hides, darkness; then out and into the hole. No one here is ever ill."""
    b, c = Home(p, seed), 4
    room = disc(c, c, 4.4)
    for x, z in sorted(room):
        b.set(x, 0, z, mc(p["floor"]))
    skin(b, dome(c, c, 4.4, 4), soot=1)
    b.set(c, 0, c, stone(b))
    b.set(c, 1, c, FIRE)
    b.set(c, 4, c, AIR)
    for dx, dz in ((-1, -1), (1, -1)):
        b.set(c + dx, 1, c + dz, mc("cobblestone_slab", type="bottom"))
    b.set(c, 1, c - 1, mc("andesite_slab", type="bottom"))
    for dx, dz in ((-5, 0), (5, 0), (0, -5), (-5, 1), (5, -1), (-1, -5), (-4, -3), (4, -3), (-3, -4), (3, -4), (-4, 3), (4, 3)):
        b.free(c + dx, 1, c + dz, mc(b.pick("cobblestone", "andesite", "mossy_cobblestone") + "_slab", type="bottom"))
    entry(b, c, c + 4, hood=False)
    plaque(b, c, 3, c + 5, "south", "bath")
    for z in (c - 1, c, c + 1):
        for x in (c - 3, c + 3):
            b.put(x, 1, z, mc(p["wood"] + "_slab", type="bottom"))
    b.set(c - 2, 0, c - 2, mc("water", level=0))
    b.put(c - 1, 1, c - 3, STANDING)
    b.put(c + 1, 1, c - 3, mc("decorated_pot", facing="south"))
    for x in (10, 11):  # the hole for afterwards
        for z in (3, 4):
            b.set(x, 0, z, mc("water", level=0))
    for x in range(9, 13):
        for z in range(2, 6):
            b.free(x, 0, z, SNOW if b.chance(0.5) else ICE)
    for x, z in ((9, 5), (12, 2)):
        b.set(x, 1, z, STANDING)
    b.set(9, 1, 2, mc(p["wood"] + "_stairs", facing="west"))
    rack(b, 9, 12, 8, ("white", "white"))
    firewood(b, 9, 12, 0, 2)
    patch(b, 9, 6, 12, 9)
    patch(b, c - 1, c + 5, c + 1, c + 5)
    return b.done(c)


def storyteller(p, seed=5290):
    """Half a tent, open to the fire: on long nights the whole camp sits here, and the night is always long."""
    b, c = Home(p, seed), 5
    solid = {y: {(x, z) for x, z in cells if z <= c} for y, cells in dome(c, c, 5.3, 6).items()}
    for x, z in sorted(solid[1]):
        b.set(x, 0, z, mc(p["floor"]))
    skin(b, solid, (4,), 1)
    opened(b, solid, c)
    b.put(c, 1, c - 2, mc("lectern", facing="south", has_book="false", powered="false"))
    for x in (c - 1, c + 1):
        b.put(x, 1, c - 4, mc("bookshelf"))
        b.set(x, 2, c - 4, mc("bookshelf"))
    chest(b, c, 1, c - 4, "south")
    b.set(c, 4, c - 2, HANGING)
    bed(b, c - 3, 1, c - 2, "north")
    bed(b, c + 3, 1, c - 2, "north")
    b.put(c - 3, 1, c - 1, STANDING)
    furs(b, solid[1], 0.6)
    signboard(b, c + 5, 2, c + 1, "west", "tales")
    fire(b, c, 9)
    log_seats(b, ((c - 3, 8, "z"), (c - 3, 9, "z"), (c + 3, 8, "z"), (c + 3, 9, "z"), (c - 2, 11, "x"), (c + 2, 11, "x"), (c + 1, 11, "x")))
    for x in (0, 10):
        lantern_post(b, x, 9)
    patch(b, 1, c + 1, 9, 12)
    folk(b, (c + 1, 1, c - 1), child=(c - 1, 1, 7))
    return b.done(c)


def mushroom_tent(p, seed=5300):
    """What needs no light can be grown even here."""
    b, c = Home(p, seed), 4
    solid = ridged(c, 0, 10, (4, 4, 3, 2))
    ground(b, solid[1], None, 0.6)
    skin(b, solid, soot=0, over=lambda x, y, z: mc("stripped_spruce_wood", axis="y") if z in (0, 5, 10) else None)
    entry(b, c, 10, 1, hood=False)
    plaque(b, c, 3, 11, "south", "mushrooms")
    for x, soil in ((1, "podzol"), (2, "podzol"), (6, "mycelium"), (7, "mycelium")):
        for z in range(3, 9):
            b.set(x, 0, z, mc(soil, snowy="false"))
            if b.chance(0.75):
                b.set(x, 1, z, mc(b.pick("brown_mushroom", "brown_mushroom", "red_mushroom")))
    for z in (3, 8):  # logs along the ends of the beds
        for x in (1, 2, 6, 7):
            b.set(x, 1, z, mc("spruce_log", axis="x"))
    b.set(2, 2, 3, HAT)
    b.set(6, 1, 5, mc("mushroom_stem"))
    b.fill(6, 2, 5, 6, 6, 5, mc("mushroom_stem"))
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) < 4:
                if 2 in (abs(dx), abs(dz)):
                    b.set(6 + dx, 6, 5 + dz, RED_HAT)
                b.set(6 + dx, 7, 5 + dz, RED_HAT)
            if abs(dx) < 2 and abs(dz) < 2:
                b.set(6 + dx, 8, 5 + dz, RED_HAT)
    for dx, dz in ((-1, 0), (0, 1)):
        b.set(6 + dx, 6, 5 + dz, mc("shroomlight"))
    bed(b, 1, 1, 2, "north")
    chest(b, 4, 1, 1, "south")
    stove(b, 5, 1, 1, "south", 1)
    b.put(3, 1, 1, mc("decorated_pot", facing="south"))
    b.put(7, 1, 1, mc("hay_block", axis="y"))
    b.put(5, 1, 9, mc("composter", level=4))
    b.put(3, 1, 9, STANDING)
    b.set(4, 3, 4, HANGING)
    furs(b, {(x, z) for x in (3, 4, 5) for z in (1, 2)}, 0.6)
    for z, kind in ((3, "red"), (7, "brown"), (8, "red")):
        b.set(9, 0, z, mc("podzol", snowy="false"))
        b.set(9, 1, z, mc(kind + "_mushroom"))
    patch(b, 3, 11, 5, 12)
    folk(b, (4, 1, 6))
    return b.done(c)


def carver(p, seed=5310):
    """Stone does not freeze and does not wander off: here stand the beasts the grandfathers told of."""
    b = Home(p, seed)
    hide = sewn(b)
    for x in range(0, 8):
        for z in range(0, 5):
            b.set(x, 0, z, stone(b))
    b.air(1, 1, 1, 6, 2, 4)
    for x in range(0, 8):
        b.fill(x, 1, 0, x, 2, 0, hide(x, 0, 0))
    for x in (0, 7):
        for z in range(1, 4):
            for y in (1, 2) if z < 3 else (1,):
                b.set(x, y, z, hide(x, y, z))
    canopy(b, 0, 7, 0, 4, 3, 1)
    for x in (0, 7):
        b.fill(x, 1, 0, x, 2, 0, mc("stripped_spruce_wood", axis="y"))
    b.set(5, 1, 1, mc("stonecutter", facing="south"))
    b.set(4, 1, 1, mc("polished_andesite"))
    b.set(4, 2, 1, mc("andesite_wall"))
    b.set(6, 1, 1, mc("andesite"))
    b.set(6, 2, 1, mc("stone_slab", type="bottom"))
    bed(b, 1, 1, 2, "north")
    chest(b, 3, 1, 1, "south")
    b.set(2, 1, 1, STANDING)
    b.set(4, 2, 3, HANGING)
    b.free(4, 3, 3, mc("chain", axis="y"))
    mammoth(b, 10, 1)
    stone_man(b, 1, 8)
    runestone(b, 7, 9, 3)
    b.set(3, 1, 7, mc("stone"))  # one just begun
    b.set(3, 2, 7, mc("stone_stairs", facing="east"))
    b.set(3, 1, 8, mc("cobblestone_slab", type="bottom"))
    b.set(2, 0, 5, mc("cobblestone"))
    b.set(2, 1, 5, FIRE)
    patch(b, 0, 5, 8, 10)
    patch(b, 8, 0, 12, 9, keep=0.6)
    folk(b, (5, 1, 3))
    return b.done(5)


WORKS = {
    # name: (weight, least in villages and towns, builder)
    "trader": (3, 1, trader), "forge_tent": (3, 1, forge_tent), "mushroom_tent": (3, 1, mushroom_tent), "leather_tent": (2, 0, leather_tent),
    "weaver": (2, 0, weaver), "shaman": (2, 0, shaman), "hunters": (2, 0, hunters), "fisher": (2, 0, fisher), "smoke_tent": (2, 0, smoke_tent),
    "sweat_lodge": (1, 0, sweat_lodge), "storyteller": (2, 0, storyteller), "carver": (1, 0, carver),
}


# ------------------------------------------------------------------ yards
def sled_dogs(p, seed=5400):
    """The dogs sleep in the snow by their own choice."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8)
    for x0 in (0, 6):
        b.fill(x0, 1, 0, x0 + 2, 2, 1, SNOW)
        b.set(x0 + 1, 3, 0, mc("snow", layers=5))
        b.set(x0 + 1, 3, 1, mc("snow", layers=3))
        b.set(x0 + 1, 1, 1, AIR)
        b.set(x0 + 1, 1, 0, mc(p["cloth"][0] + "_carpet"))
    sled(b, 3, 2, load="hay")
    for x, z, coat, collar in ((1, 3, "snowy", 14), (7, 3, "ashen", 11), (1, 6, "black", 14), (7, 6, "snowy", 1)):
        b.set(x, 1, z + 1, mc(p["fence"] + "_fence"))  # the stake it is tied to
        b.mob(x, 1, z, "wolf", Owner=NOBODY, Sitting=1, CollarColor=collar, variant="minecraft:" + coat)
    b.set(4, 1, 0, mc("decorated_pot", facing="south"))
    b.set(3, 1, 0, STANDING)
    return b.done(4, 8)


def totems(p, seed=5410):
    """Three poles, one for every family that came here first."""
    b = Home(p, seed)
    patch(b, 0, 1, 8, 8)
    totem(b, 1, 2, 6)
    totem(b, 4, 1, 9)
    totem(b, 7, 2, 7)
    b.set(4, 0, 5, mc("cobbled_deepslate"))
    b.set(4, 1, 5, FIRE)
    for x, z in ((3, 5), (5, 5), (4, 4), (4, 6)):
        b.set(x, 1, z, mc("cobblestone_slab", type="bottom"))
    b.set(2, 1, 3, candles(3, "white"))
    b.set(6, 1, 3, candles(2, "white"))
    log_seats(b, ((1, 6, "z"), (7, 5, "z"), (7, 6, "z")))
    return b.done(4, 8)


def ovoo(p, seed=5420):
    """Whoever passes adds a stone and asks the wind for a calm day."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8)
    heap(b, 4, 3, 2.7, 3)
    ribbons(b, 4, 3, 4, 7)
    for x, z, gift in ((1, 5, mc("decorated_pot", facing="south")), (2, 6, candles(3, "white")), (6, 6, candles(2, "yellow")), (7, 5, STANDING),
                       (7, 1, mc("decorated_pot", facing="west")), (1, 1, STANDING)):
        b.set(x, 1, z, gift)
    return b.done(4, 8)


def sled_park(p, seed=5430):
    """The sleds wait under hides until the camp moves on."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7)
    canopy(b, 0, 8, 0, 5, 3, 1)
    for x in (0, 8):
        b.fill(x, 1, 0, x, 2, 0, mc(p["fence"] + "_fence"))
    for x in (1, 5):
        sled(b, x, 0, load="hay")
    b.set(4, 3, 4, HANGING)
    b.set(4, 1, 0, mc("spruce_log", axis="x"))
    return b.done(4, 7)


def windbreak(p, seed=5440):
    """A wall of snow against the wind and a fire behind it: many a journey has ended well here."""
    b, c = Home(p, seed), 4
    patch(b, 1, 1, 7, 8)
    for x in range(9):
        for z in range(5):
            if 3.4 < math.hypot(x - c, z - c) <= 4.5:
                h = 3 if z < 2 else 2
                b.fill(x, 1, z, x, h, z, SNOW)
                b.set(x, h + 1, z, mc("snow", layers=b.rng.randint(2, 6)))
    fire(b, c, c)
    for x, back in ((c - 2, "west"), (c + 2, "east")):
        b.set(x, 1, c, mc(p["wood"] + "_stairs", facing=back))
        b.set(x, 1, c - 1, mc(b.pick(*p["furs"]) + "_carpet"))
    log_seats(b, ((c - 1, c - 2, "x"), (c, c - 2, "x")))
    b.set(c + 1, 1, c - 2, mc(p["cloth"][0] + "_wool"))
    firewood(b, 1, 2, 6, 2)
    b.set(7, 1, 6, STANDING)
    return b.done(4, 8)


def llama_pen(p, seed=5450):
    """The caravan rests; its beasts do not think much of anybody."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7)
    fence_line(b, 0, 6, 8, 6, gate=(4, 6))
    fence_line(b, 0, 0, 8, 0)
    for x in (0, 8):
        fence_line(b, x, 1, x, 5)
        b.set(x, 2, 6, STANDING)
    # nothing to climb on next to the fence, or they step over it
    for x, y, axis in ((2, 1, "x"), (3, 1, "z"), (2, 2, "y")):
        b.set(x, y, 2, mc("hay_block", axis=axis))
    b.set(5, 1, 4, mc("spruce_log", axis="x"))
    for (x, z), coat, carpet in zip(((3, 3), (5, 2), (6, 4)), (1, 0, 2), (p["furs"][0], "orange", "light_blue")):
        b.mob(x, 1, z, "llama", Tame=1, Variant=coat, Strength=3, ChestedHorse=1, body_armor_item={"id": f"minecraft:{carpet}_carpet", "count": 1})
    return b.done(4, 7)


def skin_boat(p, seed=5460):
    """Boats on their rack; the third one still lacks its skin."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7)
    for z in (1, 3):
        for x in (0, 4):
            b.set(x, 1, z, mc(p["fence"] + "_fence"))
        for x in range(5):
            b.set(x, 2, z, mc("stripped_spruce_log", axis="x"))
    for x, wood in ((1, "spruce"), (3, "dark_oak")):
        b.mob(x, 3, 2, "boat", Type=wood)
    ship(b, 7, 0, 7, 1, 1, "spruce", "dark_oak", 0.4)
    b.set(1, 1, 2, mc(p["cloth"][0] + "_wool"))
    b.set(2, 1, 2, mc("spruce_log", axis="x"))
    rack(b, 0, 3, 5, p["cloth"])
    b.set(5, 1, 5, STANDING)
    return b.done(4, 7)


def cook_place(p, seed=5470):
    """The pot of the camp never gets empty; what is in it today depends on the hunters."""
    b, c = Home(p, seed), 4
    patch(b, 0, 0, 8, 8)
    canopy(b, 1, 7, 0, 3, 4, -1, stripes=p["cloth"])
    for x in (1, 7):
        b.fill(x, 1, 0, x, 3, 0, mc(p["fence"] + "_fence"))
    fire(b, c, 5)
    b.set(c, 2, 5, mc("farmersdelight:cooking_pot", facing="south", support="tray"))
    counter(b, 2, 6, 1, mc("farmersdelight:cutting_board", facing="south"), candles(2), mc("red_carpet"), mc("cake", bites=2), STANDING)
    for x, back in ((2, "west"), (6, "east")):
        for z in (5, 6):
            b.set(x, 1, z, mc(p["wood"] + "_stairs", facing=back))
    for z, crop in enumerate(("beetroot", "potato", "carrot"), 1):
        b.set(0, 1, z, mc(f"farmersdelight:{crop}_crate"))
    firewood(b, 8, 8, 2, 1, axis="x")
    firewood(b, 8, 8, 3, 1, axis="x")
    b.set(c, 3, 1, HANGING)
    return b.done(4, 8)


def stone_beast(p, seed=5480):
    """Nobody has seen one alive since the great frost; the children climb on it."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8)
    mammoth(b, 4, 1)
    for x, z in ((1, 6), (7, 6)):
        b.set(x, 1, z, STANDING)
    b.set(1, 1, 2, mc("cobblestone_slab", type="bottom"))
    b.set(7, 1, 3, mc("andesite"))
    return b.done(4, 8)


YARDS = {
    # name: (weight, how many of them a camp may have, builder)
    "sled_dogs": (3, 1, sled_dogs), "totems": (2, 1, totems), "ovoo": (2, 1, ovoo), "sled_park": (3, 1, sled_park), "windbreak": (3, 2, windbreak),
    "llama_pen": (3, 1, llama_pen), "skin_boat": (2, 1, skin_boat), "cook_place": (3, 1, cook_place), "stone_beast": (1, 1, stone_beast),
}


# ------------------------------------------------------------------ squares
def drum(b, cx, z, y=2):
    """The great drum in its frame, 7 wide: on its skin the sun with four rays, as on the drums of the shamans."""
    p = b.p
    paint = {"w": "white_wool", "r": "red_wool", "o": "orange_wool", "b": "brown_wool", ".": "dark_oak_planks"}
    sun = (".wrw.", "wbrbw", "rrorr", "wbrbw", ".wrw.")
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            if math.hypot(dx, dy) <= 3.3:
                b.set(cx + dx, y + 3 + dy, z, mc(paint[sun[dy + 2][dx + 2] if abs(dx) < 3 and abs(dy) < 3 else "."]))
    for x in (cx - 4, cx + 4):
        b.set(x, 1, z, stone(b))
        b.fill(x, 2, z, x, y + 7, z, p["post"])
    for x in range(cx - 5, cx + 6):
        b.set(x, y + 8, z, mc(p["beam"], axis="x"))
    for x in (cx - 1, cx + 1):
        b.set(x, y + 7, z, mc("chain", axis="y"))
    for x in (cx - 5, cx + 5):
        b.set(x, y + 7, z, HANGING)


def totem_fire(p):
    """The fire of a small camp under the eyes of three poles."""
    b = plaza(p, 1920, 13, paved=2.3)
    fire(b, 6, 6, True)
    totem(b, 1, 6, 7)
    totem(b, 11, 6, 7)
    totem(b, 5, 1, 9)
    log_seats(b, ((6, 3, "x"), (7, 3, "x"), (5, 9, "x"), (6, 9, "x"), (3, 6, "z"), (3, 7, "z"), (9, 6, "z"), (9, 5, "z")))
    middle(b, 6, 8)
    lantern_post(b, 11, 4, 3)
    lantern_post(b, 1, 8, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_ovoo(p):
    """The camp was put up around the heap, not the other way round."""
    b = plaza(p, 1921, 13, paved=1.5)
    heap(b, 6, 6, 2.3, 3)
    ribbons(b, 6, 6, 4, 8)
    for x, z, gift in ((3, 7, mc("decorated_pot", facing="south")), (9, 7, candles(3, "white")), (4, 9, candles(2, "yellow")),
                       (9, 5, mc("decorated_pot", facing="west")), (7, 9, STANDING), (3, 5, STANDING)):
        b.set(x, 1, z, gift)
    middle(b, 6, 10)
    bench(b, 5, 1, "north", 2)
    lantern_post(b, 11, 4, 3)
    lantern_post(b, 1, 8, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 10, "iron_golem")
    return closed(b)


def great_fire(p):
    """When the drum calls, everybody comes."""
    b = plaza(p, 1922, 17, paved=3.4)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            x, z = 8 + dx, 8 + dz
            if dx and dz:
                b.fill(x, 1, z, x, 2, z, mc("spruce_log", axis="y"))
            else:
                fire(b, x, z, not (dx or dz))
    for dx, dz in OUT.values():
        for s in (-1, 0, 1):
            b.set(8 + 2 * dx + s * dz, 1, 8 + 2 * dz + s * dx, mc("cobblestone_slab", type="bottom"))
    drum(b, 6, 1)
    totem(b, 14, 8, 8)
    totem(b, 2, 9, 8)
    log_seats(b, ((7, 5, "x"), (8, 5, "x"), (9, 5, "x"), (7, 11, "x"), (8, 11, "x"), (9, 11, "x"), (5, 7, "z"), (5, 8, "z"), (11, 7, "z"), (11, 8, "z")))
    middle(b, 8, 12)
    bell_stand(b, 10, 15)
    for x, z in ((15, 6), (1, 7), (7, 14)):
        lantern_post(b, x, z, 3)
    b.mob(6, 1, 13, "iron_golem")
    return closed(b)


def council(p):
    """A roof on posts, open to all sides, for here everybody may speak."""
    b, c = plaza(p, 1923, 17, paved=0), 8
    roof = {4 + i: disc(c, c, r) for i, r in enumerate((5.4, 4.2, 3.0, 1.8))}
    for x, z in sorted(roof[4]):
        b.set(x, 0, z, mc(b.pick("coarse_dirt", "packed_mud", "dirt_path", "packed_mud")))
    top = skin(b, roof, (4, 6), 1)
    smoke_hole(b, c, c, top, top - 1)
    for x, z in ((4, 6), (10, 4), (12, 10), (6, 12), (4, 8), (8, 4), (12, 8), (8, 12)):
        b.set(x, 0, z, stone(b))
        b.fill(x, 1, z, x, 4, z, p["post"])
    fire(b, c, c)
    log_seats(b, ((8, 5, "x"), (7, 5, "x"), (9, 11, "x"), (8, 11, "x"), (5, 8, "z"), (5, 9, "z"), (11, 8, "z"), (11, 7, "z")))
    for i, (x, z) in enumerate(((7, 6), (6, 7), (10, 7), (9, 6), (10, 9), (6, 9), (7, 10), (9, 10))):
        b.set(x, 1, z, mc(p["furs"][i % len(p["furs"])] + "_carpet"))
    middle(b, 8, 10)
    totem(b, 14, 8, 7)
    totem(b, 2, 9, 7)
    bell_stand(b, 10, 0)
    for x, z in ((15, 6), (1, 7), (7, 15)):
        lantern_post(b, x, z, 3)
    b.mob(6, 1, 14, "iron_golem")
    return closed(b)


SQUARES = {"hamlet": {"totem_fire": totem_fire, "little_ovoo": little_ovoo}, "village": {"great_fire": great_fire, "council": council}}


# ------------------------------------------------------------------ roadside
def side_totem(p):
    b = Home(p, 1750)
    totem(b, 0, 0, 5)
    return spot(b)


def side_flagpole(p):
    """Ribbons for the wind, so that it leaves the camp alone."""
    b = Home(p, 1751)
    b.set(0, 1, 0, mc(p["footing"] + "_wall"))
    b.fill(0, 2, 0, 0, 6, 0, mc(p["fence"] + "_fence"))
    for y, colors in ((6, p["cloth"]), (4, ("yellow", "blue"))):
        for (side, (dx, dz)), color in zip(OUT.items(), colors * 2):
            b.set(dx, y, dz, mc(color + "_wall_banner", facing=side), {"id": "minecraft:banner"})
    b.set(0, 7, 0, STANDING)
    return spot(b)


def side_hides(p):
    b = Home(p, 1752)
    rack(b, 0, 3, 0, (p["furs"][0], p["cloth"][1]))
    return spot(b, 1)


def side_bundle(p):
    """Packed and ready: tomorrow the camp may move on."""
    b = Home(p, 1753)
    b.set(0, 1, 0, mc("hay_block", axis="x"))
    b.set(1, 1, 0, mc(p["furs"][0] + "_wool"))
    b.set(1, 2, 0, mc(p["furs"][1] + "_carpet"))
    b.set(2, 1, 0, mc("decorated_pot", facing="south"))
    b.set(0, 2, 0, STANDING)
    return spot(b, 1)


THINGS = {"totem": (3, side_totem), "flagpole": (3, side_flagpole), "hides": (3, side_hides), "bundle": (3, side_bundle)}
