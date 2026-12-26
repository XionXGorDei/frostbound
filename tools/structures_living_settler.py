"""Homes of the settlers, people who came late and brought their machines along. Some live in brick houses under green copper roofs, others in
what they found: containers, tanks, railway cars, polar modules. Workshops are in structures_living_colony.py, yards and squares in
structures_living_engines.py."""
import math

from ruins_datagen import AIR, mc
from structures_kit import OUT, hip_ring
from structures_living import (Home, bed, chest, cone, door, firewood, folk, lamp, leanto, lift, plaque, roof, rug, seat, shelf, steps, stone, stove,
                               table, whole, win)
from structures_living_nomads import HANGING, dome, entry, ground, opened, ridged, sewn, skin

BRICK = {
    "style": "settler", "wall": "frame", "fill": mc("mix_brick"), "board": mc("mix_brick"), "gable": mc("mix_brick"), "shell": mc("mix_brick"),
    "post": mc("dark_oak_log", axis="y"), "beam": "dark_oak_log", "log": "dark_oak_log",
    "mix": {"brick": ["bricks"] * 7 + ["granite", "mud_bricks"], "scrap": ["bricks"] * 2 + ["spruce_planks"] * 3 + ["waxed_weathered_cut_copper"],
            "skin": ["brown_terracotta"] * 4 + ["terracotta"], "soot": ["brown_terracotta"], "band": ["orange_terracotta"], "turf": ["moss_block"]},
    "base": ["stone_bricks"] * 4 + ["cracked_stone_bricks", "cobblestone", "andesite"], "step": "stone_brick", "plinth": "stone_brick",
    "footing": "stone_brick", "floor": "spruce_planks", "wood": "spruce", "fence": "dark_oak", "roof": "waxed_weathered_cut_copper",
    "trim": "dark_oak", "lining": "spruce", "ridge": True, "shutter": "dark_oak", "door": "waxed_oxidized_copper", "flue": "bricks",
    "lid": "iron", "stove": "bricks", "pane": "yellow_stained_glass_pane", "sheet": ("waxed_weathered_cut_copper", "waxed_oxidized_cut_copper"),
    "cloth": ("yellow", "gray"), "furs": ("brown", "gray", "orange"), "dotted": False, "beds": ("brown", "orange", "gray", "yellow"),
}
SLATE = {
    **BRICK, "fill": mc("mix_slate"), "board": mc("mix_slate"), "gable": mc("mix_slate"), "shell": mc("mix_slate"),
    "post": mc("stripped_spruce_log", axis="y"), "beam": "stripped_spruce_log", "log": "stripped_spruce_log",
    "mix": {**BRICK["mix"], "slate": ["tuff_bricks"] * 6 + ["polished_tuff", "tuff"]},
    "roof": "waxed_oxidized_cut_copper", "trim": "spruce", "fence": "spruce", "shutter": "spruce", "flue": "tuff_bricks", "stove": "stone_bricks",
    "cloth": ("orange", "light_gray"), "beds": ("orange", "light_gray", "red", "brown"),
}
PANEL = {
    "style": "settler", "wall": "boards", "fill": mc("mix_panel"), "board": mc("mix_panel"), "gable": mc("mix_panel"), "shell": mc("mix_panel"),
    "post": mc("polished_basalt", axis="y"), "beam": "polished_basalt", "log": "polished_basalt",
    "mix": {"panel": ["polished_andesite"] * 4 + ["smooth_stone"] * 2 + ["light_gray_concrete", "frostescalation:rusty_casing"],
            "scrap": ["frostescalation:rusty_casing"] * 2 + ["spruce_planks"] * 3 + ["polished_andesite", "waxed_weathered_cut_copper"],
            "skin": ["green_terracotta"] * 4 + ["lime_terracotta"] * 2 + ["brown_terracotta", "gray_terracotta"], "soot": ["green_terracotta"],
            "band": ["brown_terracotta"], "turf": ["moss_block"]},
    "base": ["polished_andesite"] * 3 + ["smooth_stone", "stone"], "step": "polished_andesite", "plinth": "polished_andesite", "footing": "andesite",
    "floor": "spruce_planks", "wood": "spruce", "fence": "spruce", "roof": "waxed_exposed_cut_copper", "trim": "polished_deepslate",
    "lining": "spruce", "ridge": True, "shutter": "waxed_exposed_copper", "door": "waxed_oxidized_copper", "flue": "polished_blackstone_wall",
    "lid": "iron", "stove": "stone_bricks", "sheet": ("polished_tuff", "polished_andesite"), "cloth": ("orange", "gray"), "tank": ("light_gray_concrete", "orange_terracotta"),
    "furs": ("gray", "light_gray", "orange"), "dotted": False, "beds": ("gray", "light_gray", "orange", "cyan"),
}
RUST = {
    **PANEL, "mix": {**PANEL["mix"], "panel": ["frostescalation:rusty_casing"] * 3 + ["brown_terracotta", "terracotta", "waxed_exposed_cut_copper"]},
    "roof": "polished_tuff", "sheet": ("waxed_exposed_cut_copper", "waxed_weathered_cut_copper"), "shutter": "iron", "door": "waxed_exposed_copper",
    "cloth": ("red", "gray"), "beds": ("brown", "red", "gray", "orange"), "tank": ("red_terracotta", "light_gray_concrete"),
}
PALETTES = {"brick": BRICK, "slate": SLATE, "panel": PANEL, "rust": RUST}
LAMP = mc("waxed_copper_bulb", lit="true", powered="false")
GIRDER = "polished_basalt"
SHEETS = {"teal": ("stripped_warped_stem", "waxed_oxidized_copper"), "red": ("stripped_mangrove_log", "mangrove"),
          "orange": ("stripped_acacia_log", "acacia"), "white": ("quartz_pillar", "iron")}  # the ribbed sheet and the leaves of the gates


# ------------------------------------------------------------------ sheets, girders, pipes
def box(b, x0, y0, z0, x1, y1, z1, color):
    """A shipping container: girders along its edges, ribbed sheets between them, planks on the floor."""
    sheet, across = SHEETS[color][0], "x" if z1 - z0 > x1 - x0 else "z"
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                rims = (x in (x0, x1)) + (y in (y0, y1)) + (z in (z0, z1))
                if rims > 1:
                    state = mc(GIRDER, axis="x" if x not in (x0, x1) else "y" if y not in (y0, y1) else "z")
                elif rims:
                    state = mc(b.p["floor"]) if y == y0 else mc(sheet, axis=across if y == y1 else "y")
                else:
                    state = AIR
                b.set(x, y, z, state)


def shut(b, z, state):
    """Closes the end of a vault or a tank in row z."""
    for (x, y, zz), (s, _) in list(b.cells.items()):
        if zz == z and s == AIR:
            b.set(x, y, z, state)


def vault(b, x0, x1, z0, z1, ends, y=1):
    """A half-round hut of bent sheets, nine blocks wide, closed in the rows `ends`."""
    for z in range(z0, z1 + 1):
        family = b.p["trim"] if z in (z0, z1) else b.p["sheet"][z % 2]
        roof(b, [("z", z, z, x0, x1, y, "")], "", "ffsh", family, family, lining=z not in ends)
    for z in ends:
        shut(b, z, b.p["gable"])


def flight(b, x, y, z, facing, n, rails=(), family=None):
    """Open steel stairs of n steps climbing towards `facing`; `rails` = the sides with a railing, -1 and 1."""
    dx, dz = OUT[facing]
    for i in range(n):
        xx, zz = x + dx * i, z + dz * i
        b.set(xx, y + i, zz, mc((family or b.p["trim"]) + "_stairs", facing=facing))
        for s in rails:
            for yy in (y + i, y + i + 1):
                b.free(xx + s * abs(dz), yy, zz + s * abs(dx), mc("iron_bars"))


def mast(b, x, y, z, h):
    """An aerial of bars."""
    b.fill(x, y, z, x, y + h - 1, z, mc("iron_bars"))
    b.set(x, y + h, z, mc("lightning_rod", facing="up", powered="false", waterlogged="false"))


def bevel(b, x0, z0, x1, z1, y, family, half="bottom"):
    """A ring of stairs that rounds off the edges of a box, half="top" for the lower ones."""
    hip_ring(b, x0, z0, x1, z1, y, family + "_stairs")
    if half == "top":
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or z in (z0, z1):
                    b.set(x, y, z, b.get(x, y, z)[:-1] + ",half=top]")


def panels(b, cells, y):
    """Solar cells lying on a roof."""
    for x, z in cells:
        b.set(x, y, z, mc("daylight_detector", inverted="false", power=0))


# ------------------------------------------------------------------ homes of what was found
def container(color, seed, flip=False):
    """A container as a home: its gates stand open, behind them is a wall of planks with a door in it."""
    def build(p):
        b = Home(p, seed)
        for x in (0, 4):
            for z in (0, 9):
                b.set(x, 0, z, stone(b))
        box(b, 0, 1, 0, 4, 5, 9, color)
        b.air(1, 2, 9, 3, 4, 9)
        b.fill(1, 2, 8, 3, 4, 8, mc(whole(p["wood"])))
        door(b, 2, 2, 8, "south")
        for x in (1, 3):
            win(b, x, 3, 8, "south", trim=None, shutters=False)
        b.set(2, 4, 9, HANGING)
        for x, side in ((-1, "west"), (5, "east")):
            for z in (8, 9):
                for y in (2, 3, 4):
                    b.set(x, y, z, mc(SHEETS[color][1] + "_trapdoor", facing=side, half="bottom", open="true"))
        steps(b, 1, 3, 10)
        win(b, 4, 3, 4, "east")
        win(b, 0, 3, 5, "west")
        stove(b, 3, 1)
        chest(b, 2, 2, 1, "south")
        bed(b, 1, 2, 2, "north")
        table(b, 3, 2, 4, "cloth")
        seat(b, 3, 2, 5, "south")
        shelf(b, 1, 1, 3, 7, "north")
        rug(b, 2, 3, 2, 6, 2)
        lamp(b, 2, 4, 3)
        folk(b, (2, 2, 5))
        if color == "teal":
            mast(b, 1, 6, 8, 4)
            bed(b, 1, 2, 5, "north")
        elif color == "red":
            leanto(b, 1, 6, 5, 4, "east", 3)
            for z in (1, 6):
                b.fill(7, 1, z, 7, 2, z, mc(p["fence"] + "_fence"))
            firewood(b, 7, 7, 3, 2, axis="x")
            firewood(b, 7, 7, 4, 1, axis="x")
        elif color == "orange":
            for z in range(3, 7):
                b.fill(1, 6, z, 3, 7, z, mc(p["sheet"][z % 2]))
            b.set(2, 8, 4, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
            bed(b, 1, 2, 5, "north")
        else:
            panels(b, [(x, z) for x in (1, 2, 3) for z in (4, 5, 7, 8)], 6)
        return (b.mirrored() if flip else b).done(-2 if flip else 2)
    return build


def stacked(p, seed=6040):
    """Two containers across each other: the upper one is a second home with a terrace on the roof of the lower."""
    b = Home(p, seed)
    for x in (0, 11):
        for z in (2, 6):
            b.set(x, 0, z, stone(b))
    box(b, 0, 1, 2, 11, 5, 6, "red")
    box(b, 6, 6, -1, 10, 10, 8, "white")
    for x in (6, 10):
        for z in (-1, 8):
            b.set(x, 0, z, stone(b))
            b.fill(x, 1, z, x, 5, z, mc(GIRDER, axis="y"))
    door(b, 8, 2, 6, "south")
    steps(b, 7, 9, 7)
    b.set(8, 5, 7, HANGING)
    win(b, 2, 3, 6, "south", 2)
    win(b, 5, 3, 6, "south", shutters=False)
    win(b, 3, 3, 2, "north", 2)
    stove(b, 1, 5, 2, "north")
    bed(b, 3, 2, 3, "west")
    chest(b, 10, 2, 5, "west")
    table(b, 5, 2, 3, "cloth")
    seat(b, 6, 2, 3, "east")
    lamp(b, 5, 4, 4)
    flight(b, -1, 1, 7, "north", 5, (-1,))
    for x in range(0, 6):
        for z in range(2, 7):
            if x == 0 and z != 3 or z in (2, 6):
                b.free(x, 6, z, mc("iron_bars"))
    b.set(5, 6, 4, mc(p["trim"] + "_stairs", facing="east"))
    door(b, 6, 7, 4, "west")
    win(b, 7, 8, 8, "south", 3, 2, trim=None, shutters=False)
    win(b, 10, 8, 2, "east")
    stove(b, 9, 5, 7, "west")
    bed(b, 7, 7, 1, "north")
    bed(b, 9, 7, 1, "north")
    chest(b, 8, 7, 0, "south")
    table(b, 9, 7, 7, "cloth")
    seat(b, 8, 7, 7, "west")
    lamp(b, 8, 9, 3)
    folk(b, (7, 2, 4), (8, 7, 4))
    return b.done(8, 9)


def nissen(p, seed=6050):
    """Bent sheets over two rows of beds with the stove between them."""
    b = Home(p, seed)
    for x in range(0, 9):
        for z in range(0, 11):
            b.set(x, 0, z, stone(b) if x in (0, 8) or z in (0, 1, 9, 10) else mc(p["floor"]))
    vault(b, 0, 8, 0, 10, (1, 9))
    door(b, 4, 1, 9, "south")
    for x in (2, 6):
        win(b, x, 2, 9, "south", trim=None, shutters=False)
        win(b, x, 2, 1, "north", trim=None, shutters=False)
    b.set(4, 4, 9, mc(p["pane"] if "pane" in p else "glass_pane"))
    b.set(4, 3, 10, HANGING)
    stove(b, 4, 4, 1)
    for x, z in ((1, 3), (1, 6), (7, 3)):
        bed(b, x, 1, z, "north")
    chest(b, 7, 1, 8, "west")
    table(b, 6, 1, 6, "cloth")
    seat(b, 7, 1, 6, "east")
    seat(b, 6, 1, 7, "south")
    rug(b, 3, 6, 5, 7, 1)
    lamp(b, 4, 4, 7)
    folk(b, (3, 1, 5), (5, 1, 6))
    return b.done(4)


def wagon(p, seed=6060):
    """A sleeping car that never got any further, still on its rails."""
    b, green = Home(p, seed), mc("dark_prismarine")
    for x in range(-1, 14):
        for z in range(0, 5):
            b.set(x, 0, z, mc(GIRDER, axis="x") if z in (0, 4) else mc("dark_oak_log", axis="z") if x % 2 else mc("gravel"))
    for x in (1, 2, 10, 11):
        for z in (0, 4):
            b.set(x, 1, z, mc(GIRDER, axis="z"))
        b.fill(x, 1, 1, x, 1, 3, mc("polished_deepslate"))
    b.fill(5, 1, 1, 7, 1, 3, mc("polished_deepslate"))
    for x in range(0, 13):
        for z in range(0, 5):
            rim = z in (0, 4)
            b.set(x, 2, z, mc(GIRDER, axis="x") if rim else mc(GIRDER, axis="z") if x in (0, 12) else mc(p["floor"]))
    b.walls(2, 0, 12, 4, 3, 5, green)
    b.walls(2, 0, 12, 4, 5, 5, mc("yellow_terracotta"))
    b.air(3, 3, 1, 11, 5, 3)
    roof(b, [("x", 0, 12, 0, 4, 6, "")], "", "sh", "polished_tuff", "polished_tuff")
    for x in (0, 2, 12):
        b.fill(x, 6, 1, x, 6, 3, green)
    for z in (0, 4):
        b.fill(0, 3, z, 0, 5, z, mc(GIRDER, axis="y"))
        for x in (4, 6, 8, 10):
            win(b, x, 4, z, "south" if z else "north", trim=None, shutters=False)
    for z in (1, 2, 3):
        b.set(0, 3, z, mc("iron_bars"))
    b.set(1, 3, 0, mc("iron_bars"))
    door(b, 2, 3, 2, "west")
    b.put(1, 5, 2, HANGING)
    steps(b, 1, 1, 5, 2)
    stove(b, 11, 1, 3, "west")
    chest(b, 11, 3, 3, "west")
    for x in (4, 7):
        bed(b, x + 1, 3, 1, "west")
        seat(b, x, 3, 3, "west")
        table(b, x + 1, 3, 3, "cloth")
        seat(b, x + 2, 3, 3, "east")
    lamp(b, 5, 5, 2)
    lamp(b, 9, 5, 2)
    folk(b, (6, 3, 2), (10, 3, 2))
    return b.done(1)


def bus(p, seed=6070):
    """Route 7 ends here."""
    b, paint, white = Home(p, seed), mc("yellow_terracotta"), mc("smooth_quartz")
    for x in range(0, 12):
        for z in range(0, 5):
            rim = x in (0, 11) or z in (0, 4)
            b.set(x, 1, z, paint if rim else mc(p["floor"]))
            b.set(x, 5, z, mc("smooth_quartz_slab", type="bottom"))
    b.walls(0, 0, 11, 4, 2, 2, paint)
    b.walls(0, 0, 11, 4, 3, 4, white)
    b.air(1, 2, 1, 10, 4, 3)
    for x in (3, 9):
        for z in (0, 4):
            b.set(x, 1, z, mc(GIRDER, axis="z"))
    for z in (0, 4):
        for x in (3, 4, 6, 7, 9, 10):
            win(b, x, 3, z, "south" if z else "north", trim=None, shutters=False)
        b.set(0, 2, z, LAMP)
    win(b, 0, 2, 1, "west", 3, 2, trim=None, shutters=False)
    win(b, 11, 3, 1, "east", 3, trim=None, shutters=False)
    door(b, 1, 2, 4, "south")
    steps(b, 1, 1, 5)
    plaque(b, 2, 3, 5, "south", "bus")
    seat(b, 1, 2, 1, "east")
    stove(b, 10, 1, 2, "west")
    chest(b, 10, 2, 3, "west")
    bed(b, 4, 2, 1, "west")
    bed(b, 7, 2, 1, "west")
    for x in (4, 6, 8):
        seat(b, x, 2, 3, "east")
    lamp(b, 5, 4, 2)
    for x, z in ((12, 1), (12, 2), (12, 3), (11, -1), (10, -1), (12, 0)):
        b.free(x, 1, z, mc("snow", layers=b.rng.randint(3, 7)))
    folk(b, (3, 2, 2))
    return b.done(1)


def tank_house(p, seed=6080):
    """A fuel tank lying on its side, cut open and floored."""
    b = Home(p, seed)

    def hull(a, dy, dz):
        return mc(p["trim"] if a in (0, 5, 10) else p["tank"][dy == 0])
    b.hcyl(0, 10, 3, 3, 3.5, hull, axis="z")
    b.fill(2, 1, 0, 4, 1, 10, mc(p["floor"]))
    for z in (1, 9):
        shut(b, z, p["gable"])
        for x in (1, 5):
            win(b, x, 3, z, "south" if z > 1 else "north", trim=None, shutters=False)
    door(b, 3, 2, 9, "south")
    b.set(3, 5, 10, HANGING)
    steps(b, 2, 4, 11)
    for z in (2, 8):
        for x in (-1, 7):
            b.set(x, 0, z, stone(b))
            b.fill(x, 1, z, x, 2, z, mc(GIRDER, axis="y"))
    win(b, 0, 3, 5, "west", trim=None, shutters=False)
    win(b, 6, 3, 5, "east", trim=None, shutters=False)
    stove(b, 3, 2, 2)
    for x, z in ((1, 4), (5, 4)):
        bed(b, x, 2, z, "north")
    chest(b, 5, 2, 8, "west")
    table(b, 1, 2, 6, "cloth")
    seat(b, 1, 2, 7, "south")
    lamp(b, 3, 5, 6)
    b.set(3, 7, 7, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    folk(b, (3, 2, 6))
    return b.done(3)


def module(p, seed=6090):
    """A room of a polar station on legs, so that the drifts pass below it."""
    b, white, band = Home(p, seed), mc("smooth_quartz"), mc("orange_terracotta")
    for x in (1, 9):
        for z in (1, 5):
            b.set(x, 0, z, mc("smooth_stone"))
            b.fill(x, 1, z, x, 2, z, mc(GIRDER, axis="y"))
    bevel(b, 0, 0, 10, 6, 3, "smooth_quartz", "top")
    b.fill(1, 3, 1, 9, 3, 5, mc(p["floor"]))
    b.walls(0, 0, 10, 6, 4, 6, white)
    b.walls(0, 0, 10, 6, 4, 4, band)
    b.air(1, 4, 1, 9, 6, 5)
    bevel(b, 0, 0, 10, 6, 7, "smooth_quartz")
    b.fill(1, 7, 1, 9, 7, 5, white)
    for x in (2, 7):
        win(b, x, 5, 6, "south", 2, trim=None, shutters=False)
        win(b, x, 5, 0, "north", 2, trim=None, shutters=False)
    win(b, 0, 5, 3, "west", trim=None, shutters=False)
    win(b, 10, 5, 3, "east", trim=None, shutters=False)
    door(b, 5, 4, 6, "south")
    flight(b, 5, 1, 9, "north", 3, (-1, 1))
    b.fill(5, 1, 3, 5, 2, 3, mc("waxed_weathered_copper_grate"))
    stove(b, 5, 1, 4)
    bed(b, 1, 4, 2, "north")
    bed(b, 1, 4, 5, "north")
    bed(b, 9, 4, 2, "north")
    chest(b, 9, 4, 5, "west")
    table(b, 7, 4, 1, "cloth")
    seat(b, 8, 4, 1, "east")
    rug(b, 4, 3, 6, 4, 4)
    lamp(b, 3, 6, 3)
    lamp(b, 7, 6, 3)
    mast(b, 9, 8, 1, 4)
    panels(b, [(x, z) for x in (2, 3) for z in (2, 3, 4)], 8)
    folk(b, (3, 4, 4), (7, 4, 3))
    return b.done(5)


def geodome(p, seed=6100):
    """A dome of plates and glass, warm as a greenhouse."""
    b, c = Home(p, seed), 5

    def facet(x, y, z):
        turn = int((math.atan2(z - c, x - c) / math.pi + 1) * 5 + y // 2 * 0.5)
        return mc("smooth_stone") if y == 1 else mc("light_blue_stained_glass") if turn % 2 else mc("white_concrete")
    ground(b, {(x, z) for x in range(0, 11) for z in range(0, 11) if (x - c) ** 2 + (z - c) ** 2 <= 27}, None, 1)
    skin(b, dome(c, c, 5.2, 6), over=facet)
    entry(b, c, 10)
    stove(b, c, c, 1)
    for x, z in ((2, 5), (8, 5)):
        bed(b, x, 1, z, "north")
    chest(b, c, 1, 1, "south")
    table(b, 3, 1, 7, "cloth")
    seat(b, 2, 1, 7, "west")
    b.put(7, 1, 7, mc("potted_spruce_sapling"))
    b.put(8, 1, 7, mc("potted_fern"))
    folk(b, (6, 1, 7))
    return b.done(c)


def army_tent(p, seed=6110):
    """Canvas from an army store, with a stove for the whole squad."""
    b, c = Home(p, seed), 4
    solid = ridged(c, 0, 11, (4, 4, 3, 2, 1, 0))
    ground(b, solid[1], None, 0.9)
    skin(b, solid, soot=0)
    opened(b, solid, 11)
    shut(b, 9, mc("green_terracotta"))
    door(b, c, 1, 9, "south")
    for x in (c - 1, c + 1):
        b.fill(x, 1, 9, x, 3, 9, p["post"])
        win(b, x + (x > c) - (x < c), 2, 9, "south", trim=None, shutters=False)
    b.set(c, 3, 9, mc(p["beam"], axis="x"))
    b.set(c, 4, 10, HANGING)
    stove(b, c, 4, 1)
    for x, z in ((1, 3), (1, 6), (7, 3)):
        bed(b, x, 1, z, "north")
    chest(b, 7, 1, 8, "west")
    table(b, 6, 1, 6, "cloth")
    seat(b, 7, 1, 6, "east")
    lamp(b, c, 4, 7)
    folk(b, (3, 1, 5), (5, 1, 7))
    return b.done(c)


def silo(p, seed=6120):
    """A grain bin with two floors under its pointed roof."""
    b, c = Home(p, seed), 4
    b.vcyl(c, c, 0, 0, 4.5, lambda y: stone(b), mc(p["floor"]))
    b.vcyl(c, c, 1, 1, 4.5, lambda y: stone(b), mc(p["floor"]))
    ring = whole(p["trim"])
    b.vcyl(c, c, 2, 8, 4.5, lambda y: mc(ring if y in (5, 8) else p["sheet"][y % 2]))
    b.vcyl(c, c, 5, 5, 4.5, lambda y: mc(ring), mc(p["floor"]))
    top = cone(b, c, c, 5.4, 9)
    b.set(c, top + 1, c, mc("iron_trapdoor", facing="south", half="bottom", open="false"))
    door(b, c, 2, 8, "south")
    steps(b, 3, 5, 9)
    win(b, 0, 3, c, "west")
    win(b, c, 7, 8, "south")
    win(b, 0, 7, c, "west")
    win(b, 8, 7, c, "east", shutters=False)
    stove(b, c, 1, 2)
    lift(b, 7, 2, 6, "north", 4)
    table(b, 2, 2, 3, "cloth")
    seat(b, 2, 2, 4, "south")
    chest(b, 2, 2, 6, "east")
    lamp(b, c, 4, 5)
    bed(b, 2, 6, 3, "north")
    bed(b, 2, 6, 6, "north")
    lamp(b, c, 8, c)
    folk(b, (4, 2, 4), (4, 6, 5))
    return b.done(c)


def scrap_hut(p, seed=6130):
    """Whatever the drifts gave back, for one."""
    b = Home(p, seed)
    plate = sewn(b, "scrap")
    for x in range(0, 6):
        for z in range(0, 6):
            b.set(x, 0, z, stone(b) if x in (0, 5) or z in (0, 5) else mc(p["floor"]))
    for x in range(0, 6):
        for z in range(0, 6):
            for y in range(1, 5 if z > 2 else 4):
                b.set(x, y, z, plate(x, y, z))
    b.air(1, 1, 1, 4, 3, 4)
    b.air(1, 4, 3, 4, 4, 4)
    for x in range(-1, 7):
        for i in range(8):  # falls half a block every two rows
            family = p["trim"] if x in (-1, 6) else b.pick(p["roof"], p["roof"], p["sheet"][0])
            b.set(x, 5 - i // 4, 6 - i, mc(family + "_slab", type="bottom" if i // 2 % 2 else "top"))
    door(b, 1, 1, 5, "south")
    win(b, 3, 2, 5, "south", trim=None)
    win(b, 0, 2, 3, "west", trim=None, shutters=False)
    stove(b, 4, 1, 1)
    bed(b, 1, 1, 2, "north")
    chest(b, 2, 1, 1, "south")
    table(b, 4, 1, 3)
    b.put(4, 1, 4, mc("crafting_table"))
    lamp(b, 2, 4, 4)
    folk(b, (2, 1, 3))
    return b.done(1)


def pillbox(p, seed=6140):
    """An old bunker. Nobody shoots from it any more, but it holds the warmth."""
    b, c = Home(p, seed), 4
    b.vcyl(c, c, 0, 0, 4, lambda y: stone(b), mc(p["floor"]))
    b.vcyl(c, c, 1, 3, 4, lambda y: mc("light_gray_concrete" if y != 2 else p["pane"] if "pane" in p else "glass_pane"))
    b.vcyl(c, c, 4, 4, 5, lambda y: mc("smooth_stone_slab", type="bottom"), mc("light_gray_concrete"))
    b.vcyl(c, c, 5, 5, 2, lambda y: mc(p["trim"]), mc(p["trim"]))
    b.vcyl(c, c, 6, 6, 1.2, lambda y: mc(p["trim"] + "_slab", type="bottom"), mc(p["trim"]))
    for x, z in ((1, 1), (7, 1), (1, 7), (7, 7), (2, 8), (3, 8), (5, 8), (6, 8), (0, 4), (8, 4), (4, 0)):
        b.set(x, 2, z, mc("light_gray_concrete"))
    door(b, c, 1, 8, "south")
    b.set(c, 3, 9, HANGING)
    for x in (1, 2, 6, 7):
        b.set(x, 1, 10, mc("mud_bricks"))
        b.set(x, 2, 10, mc("mud_brick_slab", type="bottom"))
    stove(b, c, 2, 1)
    bed(b, 2, 1, 3, "north")
    bed(b, 6, 1, 3, "north")
    chest(b, 6, 1, 6, "west")
    table(b, 2, 1, 5, "cloth")
    seat(b, 2, 1, 6, "south")
    lamp(b, c, 3, 5)
    folk(b, (4, 1, 5))
    return b.done(c, 10)


HOMES = {f.__name__: f for f in (stacked, nissen, wagon, bus, tank_house, module, geodome, army_tent, silo, scrap_hut, pillbox)}
HOMES.update({f"container_{color}": container(color, 6000 + 10 * i, i % 2 == 1) for i, color in enumerate(SHEETS)})
