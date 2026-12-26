"""Yards, squares and roadside things of the settlers: a boiler in the middle of everything, pipes, rails, scrap, and coal in every corner."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT, middle
from structures_living import (Home, bell_post, bell_stand, bench, cap, cone, dress, flue, lantern_post, path, plaque, presents, roof, small_fir,
                               snowman, stall, stone, whole)
from structures_living_colony import COAL, GLOW, kitchen, snowcat
from structures_living_nomads import disc, skin
from structures_living_settler import GIRDER, LAMP, SHEETS, bevel, box, mast, panels
from structures_living_squares import CAKES, WOOL, closed, plaza
from structures_living_streets import spot
from structures_living_yards import drift, patch

DRUMS = ("stripped_mangrove_log", "stripped_warped_stem", "stripped_acacia_log", "polished_basalt")
PARTS = (LAMP, mc("waxed_chiseled_copper"), mc("piston", facing="up", extended="false"))
SOUP = (kitchen("cooking_pot", facing="south", support="none"), mc("candle", candles=2, lit="true", waterlogged="false"), kitchen("cooking_pot", facing="south", support="none"))
YARD = ["dirt_path"] * 3 + ["gravel"] * 3 + ["coarse_dirt"] * 2 + ["andesite"]
SCRAP = ["frostescalation:rusty_casing"] * 4 + ["waxed_exposed_cut_copper", "waxed_weathered_cut_copper", "polished_deepslate", "waxed_exposed_copper_grate"]


def flame(signal=False):
    return mc("campfire", lit="true", signal_fire="true" if signal else "false", facing="south", waterlogged="false")


def drums(b, *cells):
    """Fuel drums, every one from another place."""
    for x, z in cells:
        b.set(x, 1, z, mc(b.pick(*DRUMS), axis="y"))


def barrel_fire(b, x, z, sides=tuple(OUT)):
    """A fire in a drum with holes in it."""
    b.set(x, 0, z, mc("coarse_dirt"))
    b.set(x, 1, z, flame())
    for side in sides:
        dx, dz = OUT[side]
        b.set(x + dx, 1, z + dz, mc("waxed_exposed_copper_trapdoor", facing=side, half="bottom", open="true"))


def heater(b, x, z):
    """Warm air comes out of a grate, people sit around it."""
    b.set(x, 0, z, flame())
    b.set(x, 1, z, mc("waxed_copper_grate"))


def bulb_post(b, x, z, arm=1, h=4):
    """A copper lamp hanging on an arm of bars."""
    b.set(x, 1, z, mc(b.p["footing"] + "_wall"))
    b.fill(x, 2, z, x, h, z, mc("iron_bars"))
    b.set(x + arm, h, z, mc("iron_bars"))
    b.set(x + arm, h - 1, z, LAMP)


def rails(b, x0, x1, z):
    """A railway track along x, its rails in the rows z and z + 2."""
    for x in range(x0, x1 + 1):
        for zz in (z, z + 2):
            b.set(x, 0, zz, mc(GIRDER, axis="x"))
        b.set(x, 0, z + 1, mc("dark_oak_log", axis="z") if x % 2 else mc("gravel"))


def track(b, cells, shape):
    """Rails for mine carts."""
    for x, z in cells:
        b.set(x, 0, z, mc("gravel"))
        b.set(x, 1, z, mc("rail", shape=shape, waterlogged="false"))


def cart(b, x, z, load="minecraft:black_concrete_powder"):
    b.mob(x, 1, z, "minecart", CustomDisplayTile=1, DisplayOffset=6, DisplayState={"Name": load})


def pipe(b, metal, x0, x1, y, z):
    """Comes out of the ground at x0, goes back into it at x1."""
    for x in (x0, x1):
        b.fill(x, 0, z, x, y - 1, z, mc(metal))
    b.fill(x0 + 1, y, z, x1 - 1, y, z, mc(metal))
    b.set(x0, y, z, mc(metal + "_stairs", facing="east"))
    b.set(x1, y, z, mc(metal + "_stairs", facing="west"))


def bowl(b, x, y, z, r=2):
    """A dish that listens to the sky; its foot ends at y - 1."""
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            far = max(abs(dx), abs(dz))
            if far < r:
                b.set(x + dx, y, z + dz, mc("smooth_quartz_slab", type="top"))
            elif abs(dx) + abs(dz) < 2 * r:
                b.set(x + dx, y + 1, z + dz, mc("smooth_quartz_stairs", facing="west" if dx == -r else "east" if dx == r else "north" if dz < 0 else "south"))
    b.set(x, y + 1, z, mc("end_rod", facing="up"))


# ------------------------------------------------------------------ yards: fuel and heat
def bunker(p, seed=6500):
    """Coal for the winter. For this winter, nobody asks about the next one."""
    b = Home(p, seed)
    patch(b, 0, 5, 9, 7, YARD)
    for x in range(10):
        for z in range(5):
            if z == 0 or x in (0, 9):
                for y in range((4 if z == 0 else 4 - (z + 1) // 2) + 1):
                    b.set(x, y, z, stone(b))
            else:
                b.set(x, 0, z, COAL)
                h = round(3.4 - 0.8 * (z - 1) - 0.25 * abs(x - 4) + b.rng.random() * 0.8)
                if h > 0:
                    b.fill(x, 1, z, x, min(h, 3), z, COAL)
    for x in (0, 9):
        b.set(x, 5, 0, mc(p["step"] + "_slab", type="bottom"))
    track(b, [(x, 6) for x in range(1, 9)], "east_west")
    cart(b, 3, 6)
    cart(b, 4, 6)
    b.set(9, 1, 6, mc(whole(p["trim"])))
    bulb_post(b, 0, 6)
    path(b, 4, 5, 7, 8)
    return b.done(5, 8)


def manifold(p, seed=6510):
    """Where the pipes of the village meet. The hissing is normal."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 6, YARD)
    pipe(b, "waxed_weathered_cut_copper", 0, 8, 4, 1)
    pipe(b, "waxed_exposed_cut_copper", 1, 7, 3, 2)
    pipe(b, "waxed_oxidized_cut_copper", 2, 6, 2, 3)
    for x, y, z in ((0, 2, 1), (8, 2, 1), (4, 4, 1), (1, 1, 2), (7, 1, 2), (3, 3, 2), (5, 2, 3)):
        b.set(x, y, z, mc("waxed_chiseled_copper"))
    b.set(6, 4, 1, flame())
    b.set(6, 5, 1, mc("waxed_weathered_copper_grate"))
    for x, y, z in ((3, 2, 4), (6, 1, 4), (1, 2, 3)):
        b.set(x, y, z, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    b.set(4, 2, 4, mc("lever", face="wall", facing="south", powered="false"))
    bulb_post(b, 8, 5, -1)
    drums(b, (0, 4))
    path(b, 4, 5, 6, 7)
    return b.done(4, 7)


def fires(p, seed=6520):
    """Three drums, one for each shift."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8, YARD)
    for x, z in ((2, 3), (6, 2), (5, 6)):
        barrel_fire(b, x, z)
    bench(b, 1, 0, "north")
    bench(b, 8, 2, "east", 2)
    bench(b, 0, 5, "west", 2)
    drums(b, (4, 0), (7, 5))
    b.set(8, 1, 6, kitchen("potato_crate"))
    snowman(b, 2, 6, facing="east")
    bulb_post(b, 8, 0, -1)
    path(b, 3, 5, 8, 8)
    return b.done(3, 9)


def water_tower(p, seed=6530):
    """The tap drips, the ice below it grows."""
    b, c = Home(p, seed), 4
    patch(b, 0, 0, 8, 8, YARD)
    legs = [(x, z) for x in (2, 6) for z in (2, 6)]
    for x, z in legs:
        b.set(x, 0, z, stone(b))
        b.fill(x, 1, z, x, 7, z, mc(GIRDER, axis="y"))
    for y in (4, 7):
        for i in (3, 4, 5):
            for j in (2, 6):
                b.set(i, y, j, mc(GIRDER, axis="x"))
                b.set(j, y, i, mc(GIRDER, axis="z"))
    trim, plate = mc(whole(p["trim"])), mc(p["sheet"][0])
    b.vcyl(c, c, 8, 8, 3.4, trim, inside=trim)
    b.vcyl(c, c, 9, 12, 3.4, lambda y: mc(p["sheet"][1]) if y in (9, 12) else plate, inside=mc("packed_ice"))
    cone(b, c, c, 3.8, 13)
    b.fill(c, 1, c, c, 7, c, mc("waxed_weathered_cut_copper"))
    b.set(c + 1, 2, c, mc("waxed_weathered_cut_copper_stairs", facing="west", half="top"))
    b.set(c + 1, 1, c, mc("packed_ice"))
    b.set(c + 1, 0, c, mc("packed_ice"))
    b.set(c + 1, 0, c + 1, mc("packed_ice"))
    b.set(c, 2, c + 1, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    b.set(c, 6, c + 2, LAMP)
    drift(b, c + 2, c + 1, 1, 3)
    drums(b, (0, 3), (1, 3))
    return b.done(4, 9)


# ------------------------------------------------------------------ yards: power and radio
def generator(p, seed=6540):
    """It hums day and night. When it stops, everybody wakes up."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7, YARD)
    b.fill(1, 0, 1, 7, 0, 3, mc("smooth_stone"))
    b.fill(2, 1, 1, 6, 1, 3, mc("polished_deepslate"))
    b.fill(2, 2, 1, 6, 2, 3, mc(p["sheet"][0]))
    for x, thing in ((2, mc("dropper", facing="south")), (3, mc("observer", facing="south", powered="false")), (4, LAMP),
                     (5, mc("observer", facing="south", powered="false")), (6, mc("dispenser", facing="south"))):
        b.set(x, 2, 3, thing)
    bevel(b, 2, 1, 6, 3, 3, cap(p))
    b.fill(3, 3, 2, 5, 3, 2, mc(whole(cap(p))))
    for z in (1, 2, 3):
        b.fill(1, 1, z, 1, 2, z, mc("waxed_exposed_copper_grate"))
    flue(b, 3, 2, 4, 1, "polished_blackstone_wall")
    b.set(8, 0, 2, stone(b))
    b.fill(8, 1, 2, 8, 6, 2, mc(GIRDER, axis="y"))
    for x in (6, 7):
        b.set(x, 6, 2, mc("iron_bars"))
    b.fill(6, 4, 2, 6, 5, 2, mc("chain", axis="y"))
    b.set(8, 7, 2, LAMP)
    drums(b, (0, 5), (1, 5), (1, 6))
    b.set(6, 1, 5, mc("spruce_stairs", facing="south"))
    path(b, 3, 5, 6, 8)
    return b.done(4, 8)


def aerials(p, seed=6550):
    """The tallest thing within a day's walk."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8, YARD)
    for x in (1, 3):
        for z in (1, 3):
            b.set(x, 0, z, stone(b))
            b.fill(x, 1, z, x, 9, z, mc("iron_bars"))
    for y in (3, 6, 9):
        for i in (1, 2, 3):
            for j in (1, 3):
                b.set(i, y, j, mc(p["trim"] + "_slab", type="bottom") if i == 2 else mc("iron_bars"))
                b.set(j, y, i, mc(p["trim"] + "_slab", type="bottom") if i == 2 else mc("iron_bars"))
    b.set(2, 9, 2, mc(whole(p["trim"])))
    mast(b, 2, 10, 2, 6)
    b.set(2, 14, 2, LAMP)
    for x in (1, 3):
        b.set(x, 12, 2, mc("iron_bars"))
    b.fill(6, 1, 3, 6, 3, 3, mc(GIRDER, axis="y"))
    bowl(b, 6, 4, 3)
    b.set(6, 0, 3, stone(b))
    b.set(3, 1, 6, mc("dropper", facing="south"))
    b.set(3, 2, 6, mc("comparator", facing="south", mode="subtract", powered="true"))
    b.set(2, 1, 6, mc("observer", facing="south", powered="false"))
    panels(b, [(2, 6)], 2)
    return b.done(5, 8)


def turbine(p, seed=6560):
    """There is always enough wind."""
    b, c = Home(p, seed), 4
    patch(b, 1, 0, 7, 7, YARD)
    b.fill(3, 0, 2, 5, 0, 4, mc("smooth_stone"))
    bevel(b, 3, 2, 5, 4, 1, "polished_andesite")
    b.fill(c, 1, 3, c, 12, 3, mc("white_concrete"))
    for z in (2, 3, 4):
        b.set(c, 13, z, mc("white_concrete"))
    b.set(c, 13, 5, mc(GIRDER, axis="z"))
    b.fill(c, 14, 5, c, 16, 5, mc("smooth_quartz"))
    b.set(c, 17, 5, mc("red_concrete"))
    for s in (-1, 1):
        for i, y, half in ((1, 12, "top"), (2, 12, "bottom"), (3, 11, "top")):
            b.set(c + s * i, y, 5, mc("smooth_quartz_slab", type=half))
        b.set(c + s * 4, 11, 5, mc("mangrove_slab", type="bottom"))
    b.set(c, 14, 2, mc("lightning_rod", facing="up", powered="false", waterlogged="false"))
    b.set(6, 1, 2, mc("dropper", facing="south"))
    b.set(6, 2, 2, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    b.set(7, 1, 2, mc("observer", facing="south", powered="false"))
    b.set(c, 2, 4, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    lantern_post(b, 1, 5)
    return b.done(4, 8)


def solar(p, seed=6570):
    """The sun shines for nothing, somebody only has to sweep the snow off."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7, YARD)
    trim = p["trim"]
    for z in (1, 4):
        for x in range(1, 8):
            b.set(x, 2, z, mc(whole(trim)))
            b.set(x, 1, z + 1, mc(trim + "_slab", type="top"))
        for x in (1, 4, 7):
            b.set(x, 1, z, mc(p["footing"] + "_wall"))
        panels(b, [(x, z) for x in range(1, 8)], 3)
        panels(b, [(x, z + 1) for x in range(1, 8)], 2)
    b.set(8, 1, 1, mc("dropper", facing="south"))
    b.set(8, 2, 1, LAMP)
    drift(b, 0, 2, 2, 4)
    drift(b, 0, 3, 1, 3)
    path(b, 3, 5, 6, 7)
    return b.done(4, 8)


# ------------------------------------------------------------------ yards: iron
def containers(p, seed=6580):
    """Nobody has the keys any more."""
    b = Home(p, seed)
    colors = b.rng.sample(["teal", "red", "orange", "white"], 3)
    patch(b, 0, 0, 8, 8, YARD)
    for x, color in ((0, colors[0]), (4, colors[1])):
        box(b, x, 1, 0, x + 2, 3, 6, color)
        b.fill(x, 1, 6, x + 2, 3, 6, mc(SHEETS[color][0], axis="y"))
        b.fill(x + 1, 1, 7, x + 1, 3, 7, mc("chain", axis="y"))
    box(b, 0, 4, 2, 6, 6, 4, colors[2])
    b.fill(6, 4, 2, 6, 6, 4, mc(SHEETS[colors[2]][0], axis="y"))
    b.set(7, 5, 3, mc("iron_trapdoor", facing="east", half="bottom", open="true"))
    drums(b, (3, 1), (8, 3), (8, 4))
    bulb_post(b, 8, 6, -1)
    drift(b, 3, 4, 3, 6)
    drift(b, 3, 5, 2, 4)
    return b.done(4, 8)


def scrapyard(p, seed=6590):
    """Nothing is thrown away here, it only waits."""
    b = Home(p, seed)
    patch(b, 0, 0, 9, 7, YARD)
    for x in range(0, 6):
        for z in range(0, 5):
            h = 2.6 - 0.9 * math.hypot((x - 2.2) / 1.2, z - 1.6) + b.rng.random() * 1.2
            for y in range(1, int(h) + 1):
                b.set(x, y, z, mc(b.pick(*SCRAP)))
            if h > 0.5 and h % 1 > 0.5:
                b.set(x, int(h) + 1, z, mc(b.pick("waxed_weathered_cut_copper_slab", "waxed_exposed_cut_copper_slab", "polished_tuff_slab"), type="bottom"))
    for x, y, z in ((1, 1, 5), (5, 1, 1)):
        b.set(x, y, z, mc("frostescalation:broken_plating"))
    # the hand crane
    b.set(8, 0, 2, stone(b))
    b.fill(8, 1, 2, 8, 6, 2, mc(GIRDER, axis="y"))
    b.fill(4, 7, 2, 8, 7, 2, mc(GIRDER, axis="x"))
    b.set(9, 7, 2, mc("polished_deepslate"))
    b.set(7, 6, 2, mc(p["trim"] + "_stairs", facing="east", half="top"))
    b.fill(4, 5, 2, 4, 6, 2, mc("chain", axis="y"))
    b.set(4, 4, 2, mc("frostescalation:rusty_casing"))
    b.set(8, 2, 3, mc("lever", face="wall", facing="south", powered="false"))
    b.set(8, 1, 3, mc("polished_andesite_slab", type="bottom"))
    drums(b, (7, 5), (8, 5))
    bulb_post(b, 0, 6)
    return b.done(5, 8)


def siding(p, seed=6600):
    """The end of the line. The last car came with coal."""
    b = Home(p, seed)
    patch(b, 0, 4, 9, 6, YARD)
    rails(b, 0, 9, 0)
    for x in range(1, 7):
        for z in range(3):
            wheel = z != 1 and x in (1, 2, 5, 6)
            b.set(x, 1, z, mc(GIRDER, axis="z") if wheel else mc("polished_deepslate"))
            side = z != 1 or x in (1, 6)
            b.set(x, 2, z, mc(p["sheet"][0]) if side else COAL)
            b.set(x, 3, z, mc(p["trim"] + "_slab", type="bottom") if side else COAL)
    b.fill(3, 4, 1, 4, 4, 1, COAL)
    for z in (0, 2):
        b.set(9, 1, z, mc(GIRDER, axis="y"))
        b.set(8, 1, z, mc(p["trim"] + "_stairs", facing="east"))
    for z in range(3):
        b.set(9, 2, z, mc("red_concrete" if z != 1 else "white_concrete"))
    for x in (2, 3):
        b.set(x, 0, 4, COAL)
        b.set(x, 1, 4, COAL)
    b.set(4, 1, 4, COAL)
    bulb_post(b, 9, 4, -1)
    drums(b, (0, 5))
    b.set(7, 1, 4, kitchen("cabbage_crate"))
    path(b, 4, 6, 6, 7)
    return b.done(5, 7)


def snowcats(p, seed=6610):
    """It starts at the third try, in a good winter."""
    b = Home(p, seed)
    patch(b, 0, 0, 9, 8, YARD)
    snowcat(b, 1, 1)
    drums(b, (5, 1), (6, 1), (5, 2))
    b.set(7, 1, 1, mc("dropper", facing="south"))
    b.set(7, 2, 1, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    for x in (6, 7, 8):  # a track on the bench
        b.set(x, 1, 5, mc("polished_blackstone_brick_slab", type="top"))
    b.set(7, 2, 5, mc("waxed_exposed_cut_copper_stairs", facing="west"))
    barrel_fire(b, 7, 3, ("north", "east", "west"))
    bulb_post(b, 9, 7, -1)
    drift(b, 0, 2, 2, 5)
    drift(b, 0, 3, 1, 3)
    return b.done(5, 9)


def drill(p, seed=6620):
    """Two thousand years of snow, one metre a day."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 7, YARD)
    for x in range(1, 6):
        for z in range(1, 6):
            if abs(x - 3) + abs(z - 3) < 4:
                b.set(x, 0, z, mc("packed_ice" if (x, z) != (3, 3) else "blue_ice"))
    for x in (1, 5):
        for z in (1, 5):
            b.set(x, 0, z, stone(b))
            b.fill(x, 1, z, x, 4, z, mc(GIRDER, axis="y"))
    bevel(b, 1, 1, 5, 5, 5, p["trim"])
    for i in (2, 3, 4):
        for j in (2, 3, 4):
            if (i, j) != (3, 3):
                b.fill(i, 6, j, i, 9, j, mc("iron_bars") if i != 3 and j != 3 else AIR)
                b.set(i, 8 if i == 3 or j == 3 else 10, j, mc(p["trim"] + "_slab", type="bottom"))
                b.set(i, 10, j, mc(p["trim"] + "_slab", type="bottom"))
    b.set(3, 10, 3, LAMP)
    b.set(3, 11, 3, mc("lightning_rod", facing="up", powered="false", waterlogged="false"))
    b.fill(3, 3, 3, 3, 9, 3, mc("chain", axis="y"))
    b.set(3, 2, 3, mc("observer", facing="up", powered="false"))
    b.set(3, 1, 3, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
    for z, core in ((1, "blue_ice"), (2, "packed_ice"), (3, "white_concrete"), (4, "packed_ice")):  # what came up, tray by tray
        b.set(7, 1, z, mc(p["trim"] + "_slab", type="bottom"))
        b.set(8, 1, z, mc(p["trim"] + "_slab", type="bottom"))
        if z % 2:
            for x in (7, 8):
                b.set(x, 1, z, mc(core))
    plaque(b, 5, 2, 6, "south", "notice_3")
    path(b, 3, 5, 6, 7)
    return b.done(4, 8)


# ------------------------------------------------------------------ yards: free time
def rocket(p, seed=6630):
    """Every town of these people had one. The children decided long ago where it flies."""
    b = Home(p, seed)
    patch(b, 0, 0, 8, 8, YARD)
    c = 3
    b.fill(2, 0, 2, 4, 0, 4, mc("smooth_stone"))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            corner = dx and dz
            if not corner and not (dx or dz):
                continue
            for y in range(1, 9):
                state = mc("white_concrete")
                if y == 4 or y == 8:
                    state = mc("red_concrete")
                elif not corner and y < 7:
                    state = mc("light_blue_stained_glass" if y == 6 else "iron_bars") if y != 5 and (y == 6 or dz >= 0) else mc("white_concrete")
                b.set(c + dx, y, c + dz, state)
    for y in (1, 2):
        b.air(c, y, c + 1, c, y, c + 1)
    b.fill(c, 1, c, c, 7, c, mc("ladder", facing="south", waterlogged="false"))
    bevel(b, 2, 2, 4, 4, 9, "mangrove")
    b.set(c, 9, c, mc("red_concrete"))
    b.set(c, 10, c, mc("red_concrete"))
    b.set(c, 11, c, mc("mangrove_fence"))
    b.set(c, 12, c, mc("end_rod", facing="up"))
    for side, (dx, dz) in OUT.items():
        if side != "south":
            b.fill(c + 2 * dx, 1, c + 2 * dz, c + 2 * dx, 2, c + 2 * dz, mc("red_concrete"))
            b.set(c + 2 * dx, 3, c + 2 * dz, mc("mangrove_stairs", facing={"north": "south", "east": "west", "west": "east"}[side]))
    # the seesaw
    for i, half in ((-1, "bottom"), (0, "bottom"), (1, "top")):
        b.set(7, 1, 4 + i, mc(p["wood"] + "_slab", type=half))
    b.set(7, 1, 2, mc(p["wood"] + "_stairs", facing="north"))
    snowman(b, 1, 7, facing="east")
    bulb_post(b, 8, 7, -1)
    path(b, 3, 5, 6, 8)
    return b.done(4, 9)


def balloon(p, seed=6640):
    """On clear days it goes up and looks for smoke. Today it is moored."""
    b, c = Home(p, seed), 4
    patch(b, 0, 0, 8, 8, YARD)
    b.fill(3, 0, 3, 5, 0, 5, mc("smooth_stone"))
    for x in (3, 5):
        b.set(x, 1, c, mc(p["footing"] + "_wall"))
    b.set(c, 1, c, mc("stripped_spruce_log", axis="x"))
    b.fill(c, 2, c, c, 6, c, mc("chain", axis="y"))
    # the basket
    b.fill(3, 7, 3, 5, 7, 5, mc("spruce_planks"))
    for x in range(3, 6):
        for z in range(3, 6):
            if (x, z) != (c, c):
                b.set(x, 8, z, mc("stripped_spruce_wood", axis="y") if x == c or z == c else mc("spruce_fence"))
                if x != c and z != c:
                    b.fill(x, 9, z, x, 11, z, mc("chain", axis="y"))
    b.set(c, 8, c, mc("lantern", hanging="false"))
    b.set(c, 11, c, flame())
    b.set(c, 10, c, mc("waxed_copper_grate"))
    colors = b.pick(("orange", "white"), ("red", "white"), ("yellow", "gray"))

    def cloth(x, y, z):
        return mc(colors[int((math.atan2(z - c, x - c) + math.pi) / math.pi * 4 + 0.5) % 2] + "_wool")
    skin(b, {12 + i: disc(c, c, r) for i, r in enumerate((1.5, 2.3, 3.2, 3.7, 4.5, 4.5, 4.5, 3.7, 2.9, 1.5))}, soot=0, over=cloth)
    for x, z in ((1, 1), (7, 1), (1, 7), (7, 7)):  # sandbags
        b.set(x, 1, z, mc("packed_mud"))
    drums(b, (0, 4))
    return b.done(4, 9)


# ------------------------------------------------------------------ the machine in the middle
def glowing(b, cx, cz, r, y0, y1):
    """Copper grates with a glow behind them around a tower of radius r."""
    for y in range(y0, y1 + 1):
        for i in range(-r + 1, r):
            for dx, dz in ((i, -r), (i, r), (-r, i), (r, i)):
                b.set(cx + dx, y, cz + dz, mc("waxed_copper_grate"))
                b.set(cx + dx - (dx == r) + (dx == -r), y, cz + dz - (dz == r) + (dz == -r), GLOW)


def lines(b, c, near, far):
    """Copper pipes run just below the snow from the tower to four warm places."""
    for i in range(near, far):
        for dx, dz in OUT.values():
            b.set(c + dx * i, 0, c + dz * i, mc("waxed_cut_copper"))
    for dx, dz in OUT.values():
        heater(b, c + dx * far, c + dz * far)


def engine(b, x, z):
    """A steam engine eleven blocks long and three wide, its nose looks east. It has not moved for years, but it heats."""
    green, dark, brass = "dark_prismarine", "polished_blackstone", "waxed_cut_copper"
    rails(b, x, x + 10, z)
    for i in range(10):
        b.set(x + i, 1, z + 1, mc("polished_deepslate"))
        for j in (0, 2):
            b.set(x + i, 1, z + j, mc(GIRDER, axis="z") if i in (1, 4, 6, 8) else mc(dark + "_slab", type="top"))
    for j in range(3):
        b.set(x + 10, 1, z + j, mc(dark + "_stairs", facing="west"))
    for i in range(3, 10):
        metal = brass if i in (5, 8) else dark if i == 9 else green
        for j, side in ((0, "south"), (2, "north")):
            b.set(x + i, 2, z + j, mc(metal + "_stairs", facing=side, half="top"))
            b.set(x + i, 3, z + j, mc(metal))
            b.set(x + i, 4, z + j, mc(metal + "_stairs", facing=side))
        b.fill(x + i, 2, z + 1, x + i, 4, z + 1, mc(metal))
    b.set(x + 9, 3, z + 1, LAMP)
    b.set(x + 8, 5, z + 1, mc(dark))
    b.set(x + 8, 6, z + 1, mc(dark + "_wall"))
    b.set(x + 8, 7, z + 1, flame())
    for side, (dx, dz) in OUT.items():
        b.set(x + 8 + dx, 7, z + 1 + dz, mc("iron_trapdoor", facing=side, half="bottom", open="true"))
    b.set(x + 6, 5, z + 1, mc(brass))
    b.set(x + 6, 6, z + 1, mc(brass + "_slab", type="bottom"))
    b.set(x + 4, 5, z + 1, mc(brass + "_slab", type="bottom"))
    # the cab, open at the back; the fire looks into it
    b.set(x + 3, 2, z + 1, mc("furnace", facing="west", lit="true"))
    for i in range(3):
        for j in (0, 2):
            b.set(x + i, 2, z + j, mc(green))
            b.set(x + i, 3, z + j, mc("iron_bars") if i == 1 else mc(green))
            b.set(x + i, 4, z + j, mc(green))
        b.air(x + i, 2, z + 1, x + i, 4, z + 1)
        for j in range(3):
            b.set(x + i, 5, z + j, mc(dark + "_slab", type="bottom"))
    b.set(x + 1, 4, z + 1, mc("lantern", hanging="true"))


def crane(b, c, h=11, reach=6):
    """A crane on a lattice mast, its jib looks east."""
    trim = b.p["trim"]
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            b.set(c + dx, 0, c + dz, stone(b))
            if dx and dz:
                b.fill(c + dx, 1, c + dz, c + dx, h - 1, c + dz, mc("iron_bars"))
            elif dx or dz:
                for y in range(1, h, 3):
                    b.set(c + dx, y, c + dz, mc(trim + "_slab", type="top"))
            else:
                b.fill(c, 1, c, c, h - 1, c, mc(GIRDER, axis="y"))
            b.set(c + dx, h, c + dz, mc(whole(trim)))
    b.fill(c + 1, h + 1, c, c + 1, h + 2, c, mc(b.p["sheet"][0]))  # the cabin and what keeps it from falling over
    b.set(c + 1, h + 1, c + 1, mc("light_blue_stained_glass"))
    b.set(c + 1, h + 2, c + 1, mc(cap(b.p) + "_slab", type="bottom"))
    b.fill(c - 4, h + 1, c, c, h + 1, c, mc(GIRDER, axis="x"))
    b.fill(c - 4, h, c, c - 3, h, c, mc("polished_deepslate"))
    b.fill(c + 2, h + 1, c, c + reach, h + 1, c, mc(GIRDER, axis="x"))
    b.set(c, h + 2, c, mc(GIRDER, axis="y"))
    b.set(c, h + 3, c, LAMP)
    b.fill(c + reach, h - 4, c, c + reach, h, c, mc("chain", axis="y"))
    for y, state in ((h - 5, mc("iron_bars")), (h - 6, kitchen("potato_crate"))):
        b.set(c + reach, y, c, state)


# ------------------------------------------------------------------ hamlets, 13 x 13
def little_boiler(p):
    """One boiler, six houses."""
    b, c = plaza(p, 1930, 13, paved=2.6), 6
    b.fill(5, 1, 5, 7, 4, 7, mc(p["stove"]))
    for y in (1, 4):
        for x in (5, 6, 7):
            for z in (5, 6, 7):
                b.set(x, y, z, mc(p["sheet"][1]) if y > 1 else stone(b))
    glowing(b, c, c, 1, 2, 3)
    b.fill(6, 2, 6, 6, 3, 6, GLOW)
    bevel(b, 5, 5, 7, 7, 5, cap(p))
    b.set(6, 5, 6, mc(p["stove"]))
    flue(b, 6, 6, 5, 3)
    lines(b, c, 2, 5)
    bench(b, 5, 0, "north")
    bench(b, 5, 12, "south")
    bench(b, 12, 5, "east")
    bench(b, 0, 6, "west", 2)
    middle(b, 6, 8)
    lantern_post(b, 11, 4, 3)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_pump(p):
    """Water comes when one warms the pump first."""
    b = plaza(p, 1931, 13, paved=2.4)
    b.fill(5, 0, 5, 7, 0, 7, mc("smooth_stone"))
    for x in (5, 7):
        for z in (5, 7):
            b.fill(x, 1, z, x, 9, z, mc("iron_bars"))
    for y in (3, 6, 9):
        for x, z in ((5, 6), (7, 6), (6, 5), (6, 7)):
            b.set(x, y, z, mc(p["trim"] + "_slab", type="bottom"))
    b.set(6, 9, 6, mc(whole(p["trim"])))
    b.fill(6, 1, 6, 6, 8, 6, mc("chain", axis="y"))
    b.set(6, 1, 6, mc("waxed_weathered_cut_copper"))
    # the wheel in the wind and its tail
    b.fill(6, 10, 4, 6, 10, 7, mc(GIRDER, axis="z"))
    b.set(6, 10, 8, mc("waxed_chiseled_copper"))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                b.set(6 + dx, 10 + dy, 8, mc("iron_trapdoor", facing="south", half="bottom", open="true"))
    for z in (2, 3):
        b.fill(6, 10, z, 6, 11, z, mc("red_concrete"))
    b.set(6, 0, 7, mc("water", level=0))
    b.set(6, 1, 7, mc("tripwire_hook", facing="south", attached="false", powered="false"))
    b.set(6, 3, 6, LAMP)  # keeps the water open
    middle(b, 6, 9)
    barrel_fire(b, 6, 2, ("north", "east", "west"))
    barrel_fire(b, 11, 6)
    bench(b, 5, 0, "north")
    bench(b, 1, 6, "west")
    b.set(0, 1, 9, kitchen("carrot_crate"))
    bulb_post(b, 6, 11, 1)
    bulb_post(b, 0, 10, 1)
    drums(b, (12, 4), (12, 3))
    snowman(b, 11, 2, facing="west")
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


def little_tree(p):
    """There were no firs left, so somebody welded one."""
    b, c = plaza(p, 1932, 13, paved=2.2), 6
    b.set(c, 0, c, stone(b))
    for side, (dx, dz) in OUT.items():
        b.set(c + dx, 1, c + dz, mc(p["step"] + "_stairs", facing={"north": "south", "south": "north", "east": "west", "west": "east"}[side]))
    for r, y in ((3.4, 4), (2.4, 7), (1.5, 9)):
        cone(b, c, c, r, y, family="waxed_oxidized_cut_copper")
        for dx, dz in OUT.values():
            b.set(c + dx, y, c + dz, LAMP if r > 2 else mc("waxed_oxidized_cut_copper"))
            b.set(c + dx * int(r), y - 1, c + dz * int(r), mc("lantern", hanging="true"))
    b.fill(c, 1, c, c, 10, c, mc(GIRDER, axis="y"))
    b.set(c, 11, c, LAMP)
    b.set(c, 12, c, mc("end_rod", facing="up"))
    middle(b, 6, 8)
    presents(b, (5, 5), (7, 5), (7, 7))
    bench(b, 5, 11, "south")
    bench(b, 4, 0, "north")
    bulb_post(b, 11, 5, -1)
    bulb_post(b, 1, 7, 1)
    bell_post(b, 11, 12, -1)
    b.mob(10, 1, 9, "iron_golem")
    return closed(b)


# ------------------------------------------------------------------ villages, 17 x 17
def heat_tower(p):
    """All streets lead to the heat."""
    b, c = plaza(p, 1933, paved=3.4), 8
    core, plate, band = mc(p["stove"]), mc(p["sheet"][0]), mc(whole(p["trim"]))
    b.vcyl(c, c, 1, 1, 2.4, lambda y: stone(b), inside=core)
    b.vcyl(c, c, 2, 4, 2.4, lambda y: band if y == 4 else plate, inside=core)
    glowing(b, c, c, 2, 2, 3)
    b.vcyl(c, c, 5, 6, 2.4, lambda y: plate, inside=core)
    bevel(b, 6, 6, 10, 10, 7, cap(p))
    b.vcyl(c, c, 7, 11, 1.5, lambda y: band if y in (7, 11) else mc(p["stove"]), inside=core)
    for dx, dz in OUT.values():
        b.set(c + 2 * dx, 5, c + 2 * dz, LAMP)
        b.set(c + dx, 9, c + dz, mc("waxed_copper_grate"))
    b.set(c, 9, c, GLOW)
    for dx in (-2, 2):
        for dz in (-2, 2):
            b.fill(c + dx, 1, c + dz, c + dx, 5, c + dz, mc(GIRDER, axis="y"))
            b.set(c + dx, 6, c + dz, band)
    b.set(c, 11, c, mc("hay_block", axis="y"))
    b.set(c, 12, c, flame(True))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                b.set(c + dx, 12, c + dz, mc(p["footing"] + "_wall") if dx and dz else mc("iron_bars"))
    lines(b, c, 3, 6)
    bench(b, 7, 0, "north")
    bench(b, 16, 7, "east")
    bench(b, 7, 16, "south")
    bench(b, 0, 7, "west")
    bell_stand(b, 3, 1)
    for x, z, arm in ((14, 3, 1), (13, 15, 1), (1, 13, 1)):
        bulb_post(b, x, z, arm)
    b.fill(15, 1, 15, 15, 2, 15, COAL)
    b.set(16, 1, 15, COAL)
    b.set(15, 1, 14, COAL)
    snowman(b, 2, 11, facing="east")
    middle(b, 8, 11)
    b.mob(5, 1, 12, "iron_golem")
    return closed(b)


def crane_market(p):
    """What the crane lifts off the sledges is sold right below it."""
    b = plaza(p, 1934, paved=4.4)
    crane(b, 8, 11, 6)
    stall(b, 4, 6, "south", SOUP, ("yellow", "gray"))
    stall(b, 12, 10, "north", PARTS, ("orange", "light_gray"))
    stall(b, 11, 3, "south", CAKES, ("red", "light_gray"))
    stall(b, 5, 13, "north", WOOL, ("cyan", "light_gray"))
    middle(b, 8, 11)
    bell_stand(b, 14, 14)
    drums(b, (1, 1), (2, 1), (1, 2))
    b.set(15, 1, 2, kitchen("beetroot_crate"))
    b.set(15, 1, 3, kitchen("cabbage_crate"))
    b.set(15, 2, 2, kitchen("carrot_crate"))
    barrel_fire(b, 8, 15, ("south", "east", "west"))
    bulb_post(b, 1, 12, 1)
    b.mob(9, 1, 12, "iron_golem")
    return closed(b)


def locomotive(p):
    """The train got this far. The people stayed with the engine, because it was warm."""
    b = plaza(p, 1935, paved=1.6)
    engine(b, 6, 14)
    small_fir(b, 8, 8, 7, lights=True)
    dress(b)
    middle(b, 8, 10)
    presents(b, (7, 7), (9, 9))
    # a shelter for those who still wait
    for x in (1, 7):
        b.fill(x, 1, 1, x, 3, 1, mc(GIRDER, axis="y"))
    b.fill(1, 4, 1, 7, 4, 1, mc(GIRDER, axis="x"))
    for x in range(0, 9):
        for z, half in ((0, "top"), (1, None), (2, "top")):
            if half:
                b.set(x, 4, z, mc(cap(p) + "_slab", type=half))
            else:
                b.set(x, 5, z, mc(cap(p) + "_slab", type="bottom"))
    bench(b, 2, 1, "north", 5)
    plaque(b, 7, 2, 2, "south", "station")
    b.set(4, 3, 1, LAMP)
    bell_post(b, 15, 3, -1)
    barrel_fire(b, 15, 7, ("north", "east", "south"))
    b.set(16, 1, 9, kitchen("potato_crate"))
    drums(b, (0, 8), (0, 9), (1, 8))
    bulb_post(b, 1, 13, 1)
    snowman(b, 1, 11, facing="east")
    b.mob(5, 1, 8, "iron_golem")
    return closed(b)


# ------------------------------------------------------------------ towns, 21 x 21
def great_tower(p):
    """The generator. Everything else was built around it, the closer the warmer."""
    b, c = plaza(p, 1936, 21, paved=4.6), 10
    core, plate, second, band = mc(p["stove"]), mc(p["sheet"][0]), mc(p["sheet"][1]), mc(whole(p["trim"]))
    b.vcyl(c, c, 1, 1, 3.4, lambda y: stone(b), inside=core)
    b.vcyl(c, c, 2, 5, 3.4, lambda y: band if y == 5 else plate, inside=core)
    glowing(b, c, c, 3, 2, 4)
    bevel(b, 7, 7, 13, 13, 6, cap(p))
    b.vcyl(c, c, 6, 11, 2.4, lambda y: band if y in (6, 11) else second if y == 8 else plate, inside=core)
    for y in (9, 10):
        for dx, dz in OUT.values():
            b.set(c + 2 * dx, y, c + 2 * dz, mc("waxed_copper_grate"))
            b.set(c + dx, y, c + dz, GLOW)
    bevel(b, 8, 8, 12, 12, 12, cap(p))
    b.vcyl(c, c, 12, 16, 1.5, lambda y: band if y in (12, 16) else core, inside=core)
    b.set(c, 16, c, mc("hay_block", axis="y"))
    b.set(c, 17, c, flame(True))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                b.set(c + dx, 17, c + dz, mc(p["footing"] + "_wall") if dx and dz else mc("iron_bars"))
    for dx in (-3, 3):  # four pillars hold it
        for dz in (-3, 3):
            b.fill(c + dx, 1, c + dz, c + dx, 8, c + dz, mc(GIRDER, axis="y"))
            b.set(c + dx, 9, c + dz, LAMP)
            b.set(c + dx, 10, c + dz, mc(cap(p) + "_slab", type="bottom"))
            b.set(c + dx * 2 // 3, 8, c + dz, mc(GIRDER, axis="x"))
            b.set(c + dx, 8, c + dz * 2 // 3, mc(GIRDER, axis="z"))
    lines(b, c, 4, 8)
    bench(b, 9, 0, "north")
    bench(b, 20, 9, "east")
    bench(b, 9, 20, "south")
    bench(b, 0, 9, "west")
    bell_stand(b, 4, 1)
    for x, z, arm in ((18, 3, 1), (2, 14, 1), (13, 18, 1), (12, 2, 1)):
        bulb_post(b, x, z, arm)
    for x, z, h in ((17, 18, 3), (18, 18, 2), (17, 19, 2), (18, 19, 2), (16, 19, 1), (19, 18, 1)):
        b.set(x, 0, z, COAL)
        b.fill(x, 1, z, x, h, z, COAL)
    snowman(b, 2, 18, facing="east")
    small_fir(b, 18, 7, 5, lights=True)
    middle(b, 10, 14)
    b.mob(12, 1, 15, "iron_golem")
    b.mob(5, 1, 8, "iron_golem")
    return closed(b)


def station(p):
    """The end of the line became the middle of a town."""
    b = plaza(p, 1937, 21, paved=0)
    engine(b, 8, 17)
    b.set(7, 0, 17, mc(GIRDER, axis="x"))
    b.set(7, 0, 19, mc(GIRDER, axis="x"))
    # the hall, open to all sides
    for x in range(7, 14):
        for z in range(7, 14):
            b.set(x, 0, z, stone(b))
    for x in (7, 10, 13):
        for z in (8, 12):
            b.fill(x, 1, z, x, 4, z, p["post"])
    roof(b, [("x", 7, 13, 8, 12, 5, "<>")], pitch="s")
    for x in range(8, 13):
        for z in (8, 12):
            b.free(x, 4, z, mc(p["trim"] + "_stairs", facing="north" if z == 8 else "south", half="top"))
    heater(b, 10, 10)
    middle(b, 10, 11)
    bench(b, 8, 9, "west", 2)
    bench(b, 12, 10, "east", 2)
    for x in (8, 12):
        b.set(x, 4, 10, mc("lantern", hanging="true"))
        b.set(x, 5, 10, mc("chain", axis="y"))
    plaque(b, 10, 3, 13, "south", "station")
    # the last cars, one with coal and one with everything else
    rails(b, 0, 12, 0)
    for x0, sheet in ((0, p["sheet"][0]), (7, p["sheet"][1])):
        for x in range(x0, x0 + 6):
            for z in range(3):
                b.set(x, 1, z, mc(GIRDER, axis="z") if z != 1 and x - x0 in (1, 4) else mc("polished_deepslate"))
                side = z != 1 or x in (x0, x0 + 5)
                load = COAL if x0 == 0 else kitchen(b.pick("potato_crate", "beetroot_crate", "carrot_crate", "cabbage_crate"))
                b.set(x, 2, z, mc(sheet) if side else load)
                b.set(x, 3, z, mc(p["trim"] + "_slab", type="bottom") if side else load)
    b.set(6, 1, 1, mc("chain", axis="x"))
    for z in (0, 2):
        b.set(13, 1, z, mc(GIRDER, axis="y"))
    for z in range(3):
        b.set(13, 2, z, mc("red_concrete" if z != 1 else "white_concrete"))
    # the water crane
    b.set(18, 0, 4, stone(b))
    b.fill(18, 1, 4, 18, 5, 4, mc("waxed_weathered_cut_copper"))
    b.set(18, 6, 4, mc("waxed_weathered_cut_copper_slab", type="bottom"))
    b.set(18, 5, 5, mc("waxed_weathered_cut_copper"))
    b.set(18, 5, 6, mc("waxed_weathered_cut_copper_stairs", facing="north"))
    b.set(18, 4, 6, mc("chain", axis="y"))
    b.fill(18, 1, 6, 18, 2, 6, mc("packed_ice"))
    drums(b, (19, 2), (20, 2), (20, 3))
    bell_stand(b, 2, 9)
    b.fill(1, 1, 14, 2, 1, 15, kitchen("onion_crate"))
    b.set(1, 2, 14, kitchen("carrot_crate"))
    small_fir(b, 2, 18, 6, lights=True)
    for x, z, arm in ((18, 11, 1), (2, 12, 1), (7, 20, 1)):
        bulb_post(b, x, z, arm)
    snowman(b, 19, 8, facing="west")
    b.mob(12, 1, 15, "iron_golem")
    b.mob(5, 1, 8, "iron_golem")
    return closed(b)


# ------------------------------------------------------------------ along the road
def side_bulb(p):
    b = Home(p, 1760)
    bulb_post(b, 0, 0)
    return spot(b)


def side_heater(p):
    b = Home(p, 1761)
    heater(b, 0, 0)
    for x, side in ((-1, "west"), (1, "east")):
        b.set(x, 1, 0, mc(p["wood"] + "_stairs", facing=side))
        b.set(x, 0, 0, mc("gravel"))
    b.set(0, 1, -1, mc(p["footing"] + "_wall"))
    b.set(0, 2, -1, LAMP)
    return spot(b)


def side_barrel(p):
    b = Home(p, 1762)
    barrel_fire(b, 0, 0, ("north", "east", "west"))
    drums(b, (2, 0))
    b.set(-2, 1, 0, mc(p["wood"] + "_stairs", facing="west"))
    return spot(b)


def side_valve(p):
    """A pipe looks out of the snow."""
    b = Home(p, 1763)
    pipe(b, "waxed_weathered_cut_copper", 0, 3, 2, 0)
    b.set(1, 2, 0, mc("waxed_chiseled_copper"))
    b.set(2, 3, 0, mc("polished_blackstone_wall"))
    b.set(2, 4, 0, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    return spot(b, 1)


def side_drums(p):
    b = Home(p, 1764)
    drums(b, (0, 0), (1, 0), (0, -1))
    b.set(2, 1, 0, mc(b.pick(*DRUMS), axis="x"))
    b.set(0, 2, 0, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    return spot(b, 1)


def side_crates(p):
    b = Home(p, 1765)
    for x, y, crop in ((0, 1, "potato"), (1, 1, "beetroot"), (0, 2, "carrot"), (2, 1, "cabbage")):
        b.set(x, y, 0, kitchen(crop + "_crate"))
    b.set(1, 2, 0, mc("decorated_pot", facing="south"))
    return spot(b, 1)


def side_cable(p):
    """A drum of cable that somebody will need one day."""
    b = Home(p, 1766)
    b.set(0, 1, 0, mc("stripped_dark_oak_log", axis="x"))
    for x, side in ((-1, "west"), (1, "east")):
        b.set(x, 1, 0, mc("spruce_trapdoor", facing=side, half="bottom", open="true"))
    b.set(2, 1, 0, mc("chain", axis="x"))
    b.set(3, 1, 0, mc("polished_andesite_slab", type="bottom"))
    return spot(b)


def side_signal(p):
    """It still says stop."""
    b = Home(p, 1767)
    b.set(0, 1, 0, mc(p["footing"] + "_wall"))
    b.fill(0, 2, 0, 0, 3, 0, mc("iron_bars"))
    b.set(0, 4, 0, mc("polished_blackstone"))
    for x, side in ((-1, "west"), (1, "east")):
        b.set(x, 4, 0, mc("redstone_wall_torch", facing=side, lit="true"))
    b.set(0, 5, 0, mc(cap(p) + "_slab", type="bottom"))
    return spot(b)


def side_box(p):
    """A small machine with one lamp that must never go out."""
    b = Home(p, 1768)
    for x, thing in enumerate((mc("observer", facing="south", powered="false"), LAMP, mc("dropper", facing="south"))):
        b.set(x, 1, 0, thing)
        b.set(x, 0, 0, mc("smooth_stone"))
        b.set(x, 2, 0, mc("polished_deepslate_slab", type="bottom") if x < 2 else mc("polished_blackstone_wall"))
    return spot(b, 1)


YARDS = {  # weight, how many at most, builder
    "bunker": (3, 2, bunker), "manifold": (3, 2, manifold), "fires": (3, 2, fires), "water_tower": (2, 1, water_tower),
    "generator": (2, 1, generator), "aerials": (2, 1, aerials), "turbine": (2, 1, turbine), "solar": (2, 2, solar),
    "containers": (3, 2, containers), "scrapyard": (2, 1, scrapyard), "siding": (2, 1, siding), "snowcats": (2, 1, snowcats),
    "drill": (2, 1, drill), "rocket": (2, 1, rocket), "balloon": (1, 1, balloon),
}
SQUARES = {
    "hamlet": {"little_boiler": little_boiler, "little_pump": little_pump, "little_tree": little_tree},
    "village": {"heat_tower": heat_tower, "crane_market": crane_market, "locomotive": locomotive},
    "town": {"great_tower": great_tower, "station": station},
}
THINGS = {  # weight, builder
    "bulb": (4, side_bulb), "heater": (3, side_heater), "barrel_fire": (2, side_barrel), "valve": (2, side_valve), "drums": (2, side_drums),
    "crates": (2, side_crates), "cable": (1, side_cable), "signal": (1, side_signal), "box": (1, side_box),
}
