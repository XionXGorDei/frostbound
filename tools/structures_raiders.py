"""The raiders' fort that replaces the pillager outpost: two variants on a 31x31 yard, gate to the south.
The manor that replaces the woodland mansion is in structures_manor.py."""
import math

from ruins_datagen import AIR, mc
from structures_kit import (F, OUT, House, banner, barrel, bed, chest, door, ground, hip, middle, seat, sled, spike, table,
                            woodpile)

RUBBLE = ["cobbled_deepslate"] * 4 + ["cobblestone"] * 3 + ["stone_bricks"] * 3 + ["cracked_stone_bricks"] * 2 + ["packed_ice"]
YARD = ["snow_block"] * 5 + ["packed_ice"] * 2 + ["coarse_dirt"] * 3 + ["gravel"] * 3
C = 15  # centre of the yard


def mix(b, x0, y0, z0, x1, y1, z1, options):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                b.set(x, y, z, mc(b.rng.choice(options)))


def mix_walls(b, x0, z0, x1, z1, y0, y1, options):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1):
                    b.set(x, y, z, mc(b.rng.choice(options)))


def cage(b, x, z, w, prisoner):
    """An iron cage with log corners."""
    h = 4 if w > 2 else 3
    b.fill(x, 0, z, x + w, 0, z + w, mc("spruce_planks"))
    for i in range(w + 1):
        for j in range(w + 1):
            sides = (i in (0, w)) + (j in (0, w))
            for y in range(1, h + 1):
                b.set(x + i, y, z + j, mc("stripped_dark_oak_log", axis="y") if sides == 2 else mc("iron_bars") if sides else AIR)
            b.set(x + i, h + 1, z + j, mc("dark_oak_slab", type="bottom"))
    b.mob(x + w // 2, 1, z + w // 2, prisoner)


def in_yard(x, z):
    dx, dz = abs(x - C), abs(z - C)
    return max(dx, dz) <= 14 and dx + dz <= 21


def on_wall(x, z):
    return in_yard(x, z) and not all(in_yard(x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1))


def palisade_post(b, x, z, h):
    for y in range(0, h + 1):
        b.set(x, y, z, mc(b.pick("spruce_log", "spruce_log", "stripped_spruce_log", "dark_oak_log"), axis="y"))
    if b.chance(0.55):
        spike(b, x, h + 1, z)


def hide_tent(b, x, z, along_z=True):
    """Hides over a ridge pole, 5 wide and 6 long, open to the south (or east)."""
    def at(i, y, j, s):
        b.set(x + (i if along_z else j), y, z + (j if along_z else i), s)

    def hide():
        return mc(b.pick("brown_wool", "brown_wool", "gray_wool", "brown_terracotta"))

    for j in range(6):
        for i, y in ((0, 1), (1, 2), (2, 3), (3, 2), (4, 1)):
            at(i, y, j, hide())
        for i in (1, 2, 3):
            at(i, 0, j, mc("spruce_planks"))
            at(i, 1, j, AIR)
        at(2, 2, j, AIR)
        if j in (0, 5):
            at(2, 4, j, mc("spruce_fence"))
    for i in (1, 2, 3):
        at(i, 1, 0, hide())
    at(2, 2, 0, hide())


def brazier(b, x, y, z, soul=False):
    b.set(x, y, z, mc("cobbled_deepslate_wall"))
    b.set(x, y + 1, z, mc("soul_campfire" if soul else "campfire", facing="north", lit="true", signal_fire="false"))


def yard_base(b):
    for x in range(b.sx):
        for z in range(b.sz):
            if in_yard(x, z):
                b.set(x, 0, z, mc(b.rng.choice(YARD)))
                b.fill(x, 1, z, x, 6, z, AIR)


def yard_things(b):
    """The camp inside the walls: tents, a fire with a pot, cages, sleds, trophies, the raiders themselves."""
    hide_tent(b, 3, 9)
    hide_tent(b, 22, 18, False)
    bed(b, 4, 1, 11, "north", "brown")
    barrel(b, 6, 1, 10, "raiders/fort_supplies")
    bed(b, 25, 1, 19, "west", "gray")
    barrel(b, 24, 1, 21, "raiders/fort_supplies")
    for x in (8, 9, 10):
        for z in (20, 21, 22):
            b.set(x, 0, z, mc(b.pick("cobbled_deepslate", "gravel", "blackstone")))
    b.set(9, 0, 21, mc("hay_block", axis="y"))
    b.set(9, 1, 21, mc("campfire", facing="north", lit="true", signal_fire="true"))
    for (x, z, axis) in ((9, 23, "x"), (10, 23, "x"), (7, 20, "z"), (7, 21, "z")):
        b.set(x, 1, z, mc("stripped_spruce_log", axis=axis))
    b.set(12, 1, 21, mc("cauldron"))
    b.set(12, 1, 22, mc("barrel", facing="up"))
    cage(b, 23, 8, 4, "iron_golem")
    cage(b, 4, 17, 2, "allay")
    sled(b, 19, 20)
    b.set(20, 2, 21, mc("barrel", facing="up"), {"LootTable": F("raiders/fort_supplies")})
    woodpile(b, 9, 13, 1, 3, 3)
    woodpile(b, 9, 13, 1, 2, 2)
    # trophies: skulls on poles, the ribs of something large
    for (x, z, r) in ((12, 25, 9), (18, 25, 7), (17, 4, 1)):
        b.fill(x, 1, z, x, 2, z, mc("spruce_fence"))
        b.set(x, 3, z, mc("skeleton_skull", rotation=r))
    for z in (4, 6):
        for x in (20, 23):
            b.fill(x, 1, z, x, 2, z, mc("bone_block", axis="y"))
        for x in (21, 22):
            b.set(x, 3, z, mc("bone_block", axis="x"))
    # practice dummies
    for (x, z) in ((5, 22), (7, 24)):
        b.set(x, 1, z, mc("spruce_fence"))
        b.set(x, 2, z, mc("target", power=0))
        b.set(x, 3, z, mc("carved_pumpkin", facing="south"))
    for (x, z, kind) in ((13, 23, "pillager"), (17, 23, "pillager"), (8, 18, "pillager"), (21, 16, "vindicator"), (10, 7, "vindicator")):
        b.mob(x, 1, z, kind)


def catwalk(b):
    """Planks along the inside of the wall for the archers."""
    for x in range(b.sx):
        for z in range(b.sz):
            near = in_yard(x, z) and not on_wall(x, z) and any(on_wall(x + i, z + j) for i, j in OUT.values())
            if near and z <= 24 and b.get(x, 3, z) == AIR and b.get(x, 1, z) == AIR:
                b.set(x, 3, z, mc("spruce_slab", type="top"))
                if (x * 3 + z * 5) % 7 == 0:
                    b.fill(x, 1, z, x, 2, z, mc("spruce_fence"))


def gate(b, x0, x1, z, h):
    """Opening x0..x1 in the south wall under a beam with a raised grille and skulls."""
    b.fill(x0, 1, z - 1, x1, h, 30, AIR)
    ground(b, x0, z - 3, x1, 30, ["gravel", "coarse_dirt", "packed_ice", "gravel"])
    for x in (x0 - 1, x1 + 1):
        b.fill(x, 0, z, x, h + 2, z, mc("dark_oak_log", axis="y"))
        spike(b, x, h + 3, z, 2)
    for x in range(x0 - 1, x1 + 2):
        b.set(x, h + 1, z, mc("stripped_dark_oak_log", axis="x"))
    for x in range(x0, x1 + 1):
        b.set(x, h, z, mc("iron_bars"))
        b.set(x, h - 1, z, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
        b.set(x, h + 2, z, mc("skeleton_skull", rotation=0) if x % 2 else mc("spruce_fence"))


def gate_tower(b, x0):
    x1, z0, z1 = x0 + 3, 26, 29
    for x in (x0, x1):
        for z in (z0, z1):
            b.fill(x, 0, z, x, 10, z, mc("dark_oak_log", axis="y"))
    for y in range(1, 6):
        for i in (1, 2):
            for (x, z) in ((x0 + i, z1), (x0, z0 + i), (x1, z0 + i)):
                b.set(x, y, z, mc("stripped_spruce_log", axis="y"))
    b.fill(x0, 6, z0, x1, 6, z1, mc("spruce_planks"))
    b.air(x0 + 1, 7, z0 + 1, x1 - 1, 10, z1 - 1)
    for i in (1, 2):
        for (x, z, s) in ((x0 + i, z1, "spruce_planks"), (x0, z0 + i, "spruce_fence"), (x1, z0 + i, "spruce_fence"), (x0 + i, z0, "spruce_fence")):
            b.set(x, 7, z, mc(s))
            b.fill(x, 8, z, x, 10, z, AIR)
        banner(b, x0 + i, 5, z1 + 1, "south")
    for y in range(1, 7):
        b.set(x0 + 1, y, z0, mc("spruce_log", axis="y"))
        b.set(x0 + 1, y, z0 - 1, mc("ladder", facing="north"))
    b.set(x0 + 1, 7, z0, AIR)
    hip(b, x0 - 1, z0 - 1, x1 + 1, z1 + 1, 11, "dark_oak_planks", "dark_oak_stairs", "dark_oak_slab", 1)
    b.mob(x0 + 2, 7, z0 + 2, "pillager")


def fort_palisade():
    """Log palisade with a gate between two towers and a tall timber watchtower."""
    b = House(31, 32, 31, 900)
    yard_base(b)
    for x in range(31):
        for z in range(31):
            if on_wall(x, z):
                palisade_post(b, x, z, b.pick(4, 5, 5, 6))
    yard_things(b)
    gate_tower(b, 9)
    gate_tower(b, 18)
    gate(b, 14, 16, 29, 5)
    brazier(b, 9, 1, 30)
    brazier(b, 21, 1, 30)
    # the watchtower: a stone foot, a planked shaft, an overhanging platform
    x0, x1, z0, z1 = 12, 18, 9, 15
    mix(b, x0, 0, z0, x1, 0, z1, RUBBLE)
    mix_walls(b, x0, z0, x1, z1, 1, 4, RUBBLE)
    b.air(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1)
    b.fill(x0, 5, z0, x1, 5, z1, mc("spruce_planks"))
    for y in range(6, 16):
        for i in range(1, 6):
            for (x, z, axis) in ((x0 + i, z0, "x"), (x0 + i, z1, "x"), (x0, z0 + i, "z"), (x1, z0 + i, "z")):
                b.set(x, y, z, mc("stripped_dark_oak_log", axis=axis) if y in (10, 15) else mc("spruce_planks"))
        b.air(x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1)
    for y in (7, 12):
        for i in (2, 4):
            for (x, z) in ((x0 + i, z0), (x0 + i, z1), (x0, z0 + i), (x1, z0 + i)):
                b.fill(x, y, z, x, y + 1, z, mc("spruce_fence"))
    for x in (x0, x1):
        for z in (z0, z1):
            b.fill(x, 1, z, x, 15, z, mc("dark_oak_log", axis="y"))
    b.fill(x0 + 1, 10, z0 + 1, x1 - 1, 10, z1 - 1, mc("spruce_planks"))
    b.fill(x0 - 2, 16, z0 - 2, x1 + 2, 16, z1 + 2, mc("spruce_planks"))
    b.air(x0 - 2, 17, z0 - 2, x1 + 2, 20, z1 + 2)
    for i in range(-2, 9):
        for (x, z) in ((x0 + i, z0 - 2), (x0 + i, z1 + 2), (x0 - 2, z0 + i), (x1 + 2, z0 + i)):
            b.set(x, 17, z, mc("spruce_fence") if i % 2 else mc("stripped_spruce_log", axis="y"))
            if i % 2 == 0:
                spike(b, x, 18, z)
    for x in (x0 - 1, x1 + 1):
        for z in (z0 - 1, z1 + 1):
            b.fill(x, 17, z, x, 20, z, mc("dark_oak_log", axis="y"))
    for i in (0, 3, 6):  # struts under the platform
        for (x, z, f) in ((x0 + i, z0 - 1, "south"), (x0 + i, z1 + 1, "north"), (x0 - 1, z0 + i, "east"), (x1 + 1, z0 + i, "west")):
            b.set(x, 15, z, mc("dark_oak_stairs", facing=f, half="top"))
    for i in (1, 5):
        for (x, z, f) in ((x0 + i, z0 - 1, "north"), (x0 + i, z1 + 1, "south"), (x0 - 1, z0 + i, "west"), (x1 + 1, z0 + i, "east")):
            banner(b, x, 14, z, f)
    hip(b, x0 - 2, z0 - 2, x1 + 2, z1 + 2, 21, "dark_oak_planks", "dark_oak_stairs", "dark_oak_slab", 3)
    for y in range(1, 17):
        b.set(13, y, 11, mc("ladder", facing="east"))
    door(b, 15, 1, z1, "south", "dark_oak", True)
    # stores below, bunks in the middle, the chief's chests above
    for (x, z) in ((17, 10), (17, 11), (16, 10)):
        b.put(x, 1, z, mc("barrel", facing="up"))
    barrel(b, 17, 2, 10, "raiders/fort_supplies")
    b.put(17, 1, 14, mc("smithing_table"))
    b.put(13, 1, 14, mc("grindstone", face="floor", facing="north"))
    bed(b, 17, 6, 12, "north", "gray")
    bed(b, 15, 6, 11, "north", "brown")
    barrel(b, 17, 6, 14, "raiders/fort_supplies")
    chest(b, 15, 11, 10, "south", "raiders/fort_chief")
    table(b, 17, 11, 12, "dark_oak")
    seat(b, 17, 11, 13, "south", "dark_oak")
    b.put(16, 11, 14, mc("lectern", facing="north", has_book="false"))
    chest(b, 17, 17, 10, "west", "raiders/fort_chief")
    brazier(b, 15, 17, 14, True)
    b.mob(14, 17, 13, "pillager")
    b.mob(16, 17, 11, "pillager")
    b.mob(15, 11, 13, "vindicator")
    middle(b, 15, 18)
    catwalk(b)
    return b.done()


def fort_keep():
    """An old stone keep, half of it down and frozen over; the raiders patched it with logs and hides."""
    b = House(31, 32, 31, 950)
    yard_base(b)
    for x in range(31):
        for z in range(31):
            if not on_wall(x, z):
                continue
            a = math.atan2(z - C, x - C)
            h = 4.6 + 1.6 * math.sin(a * 3 + 1) + 1.1 * math.sin(a * 7)
            if h < 3.4:
                palisade_post(b, x, z, b.pick(4, 5, 5))
            else:
                mix(b, x, 0, z, x, int(h), z, RUBBLE)
                if (x + z) % 2 == 0 and h > 4.5:
                    b.set(x, int(h) + 1, z, mc(b.rng.choice(RUBBLE)))
    yard_things(b)
    # gate posts of stone with fires on them
    for x0 in (10, 18):
        mix(b, x0, 0, 27, x0 + 2, 7, 29, RUBBLE)
        b.set(x0 + 1, 8, 28, mc("hay_block", axis="y"))
        b.set(x0 + 1, 9, 28, mc("campfire", facing="north", lit="true", signal_fire="false"))
        for (x, z) in ((x0, 27), (x0 + 2, 27), (x0, 29), (x0 + 2, 29)):
            b.set(x, 8, z, mc("cobbled_deepslate_wall"))
        banner(b, x0 + 1, 5, 30, "south")
    gate(b, 14, 16, 29, 5)
    # the keep: radius 5, the north-west side fell away
    cx, cz = 15, 11
    for y in range(0, 20):
        for dx in range(-6, 7):
            for dz in range(-6, 7):
                d = math.hypot(dx, dz)
                if d > 5.6:
                    continue
                x, z = cx + dx, cz + dz
                h = 19 - 9 * max(0.0, math.cos(math.atan2(dz, dx) + 2.4)) ** 1.5 - (dx + dz) % 2
                if d > 4.5:
                    b.set(x, y, z, mc("blue_ice" if b.chance(0.05) else b.rng.choice(RUBBLE)) if y <= h else AIR)
                elif y == 0:
                    b.set(x, y, z, mc(b.rng.choice(RUBBLE)))
                elif y in (5, 10) or y == 15 and dx + dz > -2:
                    b.set(x, y, z, mc(b.pick("spruce_planks", "spruce_planks", "dark_oak_planks")))
                else:
                    b.set(x, y, z, AIR)
    # rubble of the fallen side, an icefall down the other
    for (x, z) in ((9, 5), (10, 4), (9, 6), (8, 6), (10, 5), (11, 5), (8, 7), (9, 4)):
        mix(b, x, 1, z, x, b.pick(1, 1, 2), z, RUBBLE)
    for (dx, dz) in ((5, 3), (4, 4), (3, 5), (6, 1), (5, 2), (6, 0)):
        for y in range(1, 14 - abs(dx - dz) * 2 + b.pick(0, 1, 2)):
            if b.get(cx + dx, y, cz + dz) in (None, AIR):
                b.set(cx + dx, y, cz + dz, mc(b.pick("packed_ice", "packed_ice", "blue_ice", "snow_block")))
    # timber hoarding round the top of the standing half
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            d = math.hypot(dx, dz)
            if not (5.6 < d <= 7.3 and dx + dz > -3):
                continue
            x, z = cx + dx, cz + dz
            b.set(x, 15, z, mc("spruce_planks"))
            b.fill(x, 16, z, x, 18, z, AIR)
            if d > 6.3:
                if (dx + dz) % 2:
                    b.set(x, 16, z, mc("spruce_planks"))
                else:
                    b.fill(x, 16, z, x, 17, z, mc("stripped_spruce_log", axis="y"))
                    spike(b, x, 18, z)
            else:
                b.set(x, 14, z, mc("stripped_dark_oak_log", axis="y"))
    for (x, z) in ((15, 16), (20, 11)):  # doorways out to it
        b.fill(x, 16, z, x, 17, z, AIR)
    for y in (2, 7, 12):
        for (x, z) in ((10, 11), (20, 11), (15, 6)):
            b.fill(x, y, z, x, y + 1, z, mc("iron_bars"))
    for x in (14, 15, 16):
        b.fill(x, 1, 16, x, 3, 16, mc("dark_oak_log", axis="y"))
    door(b, 15, 1, 16, "south", "dark_oak", True)
    for y in range(1, 16):
        b.set(18, y, 13, mc("spruce_log", axis="y"))
        b.set(17, y, 13, mc("ladder", facing="west"))
    for x in (13, 17):
        banner(b, x, 9, 17, "south")
    for x in (14, 16):
        banner(b, x, 12, 17, "south")
    for (x, z) in ((12, 9), (12, 10), (13, 8)):
        b.put(x, 1, z, mc("barrel", facing="up"))
    barrel(b, 12, 1, 12, "raiders/fort_supplies")
    b.put(17, 1, 9, mc("smithing_table"))
    b.put(16, 1, 8, mc("grindstone", face="floor", facing="south"))
    bed(b, 17, 6, 10, "north", "brown")
    bed(b, 15, 6, 9, "north", "gray")
    barrel(b, 13, 6, 9, "raiders/fort_supplies")
    chest(b, 18, 11, 10, "west", "raiders/fort_chief")
    table(b, 16, 11, 8, "dark_oak")
    seat(b, 15, 11, 8, "west", "dark_oak")
    chest(b, 18, 16, 10, "west", "raiders/fort_chief")
    brazier(b, 15, 16, 13, True)
    for (x, y, z, k) in ((16, 16, 11, "pillager"), (17, 16, 12, "pillager"), (15, 11, 11, "vindicator"), (15, 6, 11, "pillager")):
        b.mob(x, y, z, k)
    middle(b, 15, 19)
    catwalk(b)
    return b.done()


FORTS = {"palisade": fort_palisade, "keep": fort_keep}
