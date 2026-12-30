"""Kit of the living winter villages: a canvas without borders, palettes, roofs that grow into one another, the one fire of a hut under its
open shaft, snow, people. The huts live in structures_living_huts.py and structures_living_<style>.py, pools and structures in
structures_living_datagen.py.

Huts face south, the trail. `f` is the floor level: 0 in place of the surface block, below that the hut is dug in."""
from ruins_datagen import AIR, autoconnect, mc
from structures_kit import BACK, F, OUT, TURN, House, _remap, jigsaw, log_walls

VOID = "minecraft:structure_void"
SNOWY = "grass_block[snowy=true]"
# What the palettes of all styles start from. `wall` is log, turf or boards; `board`, `gable`, `post` and `old` are finished states, everything else is
# a name. A block called mix_<name> is drawn from `mix`, each one anew.
LAND = dict(herd=("sheep",), log="spruce_log", wood="spruce", floor="packed_mud", footing="cobblestone", roof="mix_turf", trim="mix_turf",
            cap="cobblestone", base=("cobblestone", "cobblestone", "andesite", "mossy_cobblestone", "stone"),
            mix={"turf": (SNOWY,) * 6 + ("coarse_dirt", "rooted_dirt")})


def whole(family):
    """The full block of a family of stairs and slabs."""
    return "spruce_planks" if family == "spruce" else family


def cut(family, shape):
    """The stairs or the slab of a family; mixed families have neither and build in full blocks."""
    return family if family.startswith("mix_") else f"{family}_{shape}"


# ------------------------------------------------------------------ canvas
class Home(House):
    """Grows in any direction; `done` cuts it to what was built and puts the entrance on the side of the trail."""

    def __init__(self, p, seed):
        super().__init__(0, 0, 0, seed)
        self.p = p
        self.soft = set()  # log ends give way to a roof
        self.trodden = set()  # columns where people keep the snow off
        self.room = {}  # what `settle` has to know about a hut

    def inside(self, x, y, z):
        return y >= -4

    def set(self, x, y, z, state, nbt=None):
        if self.sx:
            raise ValueError(f"{state} comes after done(): it would stand outside the piece")
        super().set(x, y, z, state, nbt)

    def top(self, x, z):
        for y in range(63, -1, -1):
            if self.get(x, y, z) not in (None, AIR):
                return y
        return -1

    def _like(self, other):
        out = Home(self.p, 0)
        out.rng, out.cells, out.mobs = self.rng, other.cells, other.mobs
        return out

    def mirrored(self):
        return self._like(super().mirrored())

    def free(self, x, y, z, state, nbt=None, soft=False):
        """Only where nothing was built yet."""
        if self.get(x, y, z) in (None, AIR):
            self.set(x, y, z, state, nbt)
            if soft:
                self.soft.add((x, y, z))

    def done(self, x=None):
        """Cuts the canvas. With `x` the jigsaw to the trail goes to that column of the last row."""
        for c, (s, nbt) in self.cells.items():  # "mix_sod" and the like stand for a block out of a mixture of the palette
            if s.startswith("minecraft:mix_"):
                self.cells[c] = (mc(self.rng.choice(self.p["mix"][s[14:].split("[")[0]])), nbt)
        x0, x1 = min(c[0] for c in self.cells), max(c[0] for c in self.cells)
        z0, z1 = min(c[2] for c in self.cells), max(c[2] for c in self.cells)
        if x is not None:
            jigsaw(self, x, 1, z1, "south", F("building_entrance"), F("lot"), "minecraft:empty", self.get(x, 1, z1) or AIR)
        autoconnect(self)
        y0 = min(0, min(c[1] for c in self.cells))
        self.depth = -y0  # how far the lowest layer lies below the ground of the trail, see LimitedPoolElement
        self.sx, self.sy, self.sz = x1 - x0 + 1, max(c[1] for c in self.cells) + 1 - y0, z1 - z0 + 1
        self.cells = {(a - x0, y - y0, c - z0): v for (a, y, c), v in self.cells.items()}
        self.mobs = [(a - x0, y - y0, c - z0, kind, nbt) for (a, y, c, kind, nbt) in self.mobs]
        return self


# ------------------------------------------------------------------ walls
def stone(b):
    return mc(b.rng.choice(b.p["base"]))


def base(b, x0, z0, x1, z1, f):
    """The floor of a room at the level `f`, stones around it."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, f, z, stone(b) if x in (x0, x1) or z in (z0, z1) else mc(b.p["floor"]))


def walls(b, x0, z0, x1, z1, y0, y1):
    """Walls of the palette's kind around an empty room: logs crossing in the corners, sod behind a wooden front, or nothing but `board`."""
    p = b.p
    if p["wall"] == "log":
        log_walls(b, x0, z0, x1, z1, y0, y1, p["log"])
        for y in range(y0, y1 + 1):  # the ends stick out
            for x in (x0, x1):
                for z in (z0, z1):
                    if y % 2 == 0:
                        b.free(x, y, z + (1 if z == z1 else -1), mc(p["log"], axis="z"), soft=True)
                    else:
                        b.free(x + (1 if x == x1 else -1), y, z, mc(p["log"], axis="x"), soft=True)
    else:
        sod = p["wall"] == "turf"
        b.walls(x0, z0, x1, z1, y0, y1, mc("mix_sod") if sod else p["board"])
        if sod:
            b.fill(x0, y0, z1, x1, y1, z1, p["board"])
        for x in (x0, x1):
            for z in (z1,) if sod else (z0, z1):
                b.fill(x, y0, z, x, y1, z, p["post"])
    b.air(x0 + 1, y0, z0 + 1, x1 - 1, y1, z1 - 1)


def beam(b, axis):
    """One block of a wall that `walls` does not build: a log lying along `axis`, sod or stone."""
    wall = b.p["wall"]
    return mc("mix_sod") if wall == "turf" else b.p["board"] if wall == "boards" else mc(b.p["log"], axis=axis)


def masonry(b, x0, z0, x1, z1, y0, y1):
    """Stone walls around an empty room."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                b.set(x, y, z, stone(b) if x in (x0, x1) or z in (z0, z1) else AIR)


def door(b, x, y, z, side):
    for half, dy in (("lower", 0), ("upper", 1)):
        b.set(x, y + dy, z, mc(b.p["wood"] + "_door", facing=BACK[side], half=half, hinge="left", open="false"))


# ------------------------------------------------------------------ roofs
def _columns(c0, c1, y, steep):
    """What a gable does in each row across its ridge: {c: (side, k, under, [(y, piece)], top)}; side -1, 0 (ridge) or 1, `k` counts from the wall in."""
    out = {}
    for k in range(steep - 1, (c1 - c0) // 2 + 1):
        ridge = k == (c1 - c0) // 2
        under = y + k * (1 + steep)
        blocks = [(under, "whole")] * steep + [(under + steep, "bottom" if ridge else "stair")]
        for side, c in ((0, c0 + k),) if ridge else ((-1, c0 + k), (1, c1 - k)):
            out[c] = side, k, under, blocks, under + steep + (0.5 if ridge else 1)
    return out


def _piece(kind, family, up):
    """`up` is the direction in which the roof climbs."""
    if kind == "whole":
        return mc(whole(family))
    if kind == "stair":
        return mc(cut(family, "stairs"), facing=up)
    if kind == "under":  # the smooth lower side of a slope
        return mc(f"{family}_stairs", facing=BACK[up], half="top")
    return mc(cut(family, "slab"), type=kind)


def roof(b, parts, steep=False):
    """Gable roofs that grow into one another. A part is (axis, a0, a1, c0, c1, y, ends): the ridge runs along `axis` over a0..a1, the walls stand at c0
    and c1, an even number of blocks apart, and reach up to y - 1. `ends` names the gable ends that get a wall and an overhang: "<" at a0, ">" at a1.
    A steep roof climbs two blocks a row and ends at the wall, the others have eaves and a smooth lower side."""
    p = b.p
    best = {}
    for axis, a0, a1, c0, c1, y, ends in parts:
        for a in range(a0 - ("<" in ends), a1 + (">" in ends) + 1):
            edge = a < a0 or a > a1
            wall = (a == a0 and "<" in ends) or (a == a1 and ">" in ends)
            for c, (side, k, under, blocks, top) in _columns(c0, c1, y, steep).items():
                up = "south" if side < 0 else "north"
                cells = [(yy, _piece(kind, p["trim" if edge else "roof"], up)) for (yy, kind) in blocks]
                below = "under" if side else "top"
                if edge and k >= 0 and not p["trim"].startswith("mix_"):
                    cells.append((under - 1, _piece(below, p["trim"], up)))
                elif not edge and k >= 0:
                    for yy in range(y, under):
                        lining = yy == under - 1 and not steep
                        cells.append((yy, p["gable"] if wall else _piece(below, p["wood"], up) if lining else AIR))
                if axis == "z":
                    cells = [(yy, _remap(s, TURN, True)) for (yy, s) in cells]
                best.setdefault((a, c) if axis == "x" else (c, a), []).append((edge or k < 0, top, cells, wall))
    for (x, z), found in best.items():
        found.sort(key=lambda v: v[1])
        cover = found[-1]
        if len(found) > 1 and cover[0]:  # an overhang above another roof
            for (over, top, cells, wall) in found[:-1]:
                for (yy, s) in cells:
                    b.set(x, yy, z, s)
        inner = any(not f[0] and not f[3] for f in found)
        for (yy, s) in cover[2]:
            if cover[3] and inner and s == p["gable"]:
                s = AIR
            if cover[0] and s != AIR and b.get(x, yy, z) not in (None, AIR) and (x, yy, z) not in b.soft and len(found) == 1:
                continue
            b.set(x, yy, z, s)


# ------------------------------------------------------------------ the fire of a hut
def nook(b, x, z, side, y):
    """The one fire of a small house burns in the thickness of its wall at (x, z), under an open shaft."""
    dx, dz = OUT[side]
    top = max(b.top(x + i, z + k) for i in (-1, 0, 1) for k in (-1, 0, 1))
    b.set(x, y - 1, z, stone(b))
    b.set(x, y, z, mc("campfire", lit="true", signal_fire="false", facing=BACK[side], waterlogged="false"))
    b.fill(x, y + 1, z, x, top + 1, z, AIR)
    for yy in range(y - 1, top + 1):
        b.set(x + dx, yy, z + dz, stone(b))
    for i in (-1, 1):
        for yy in (y, y + 1):
            b.set(x + abs(dz) * i, yy, z + abs(dx) * i, stone(b))
    vent(b, x, z, top)


def vent(b, x, z, top):
    """The mouth of a shaft: a collar of stone at the height of the ridge, a box of boards on it."""
    for side, (dx, dz) in OUT.items():
        b.put(x + dx, top, z + dz, stone(b))
        b.set(x + dx, top + 1, z + dz, mc(b.p["wood"] + "_trapdoor", facing=side, half="bottom", open="true"))


# ------------------------------------------------------------------ furniture and people
def bed(b, x, y, z, head):
    """(x, z) is the foot, the head lies one block towards `head`."""
    dx, dz = OUT[head]
    color = b.rng.choice(b.p["beds"])
    b.set(x, y, z, mc(f"{color}_bed", facing=head, part="foot"))
    b.set(x + dx, y, z + dz, mc(f"{color}_bed", facing=head, part="head"))


def chest(b, x, y, z, facing, table="living/home"):
    b.set(x, y, z, mc("chest", facing=facing), {"LootTable": F(table)})


def folk(b, *spots, child=None):
    """Villagers of the style standing at the given places; `child` is one more place for a child."""
    data = {"type": F(b.p["style"]), "profession": "minecraft:none", "level": 1}
    for (x, y, z) in spots:
        b.mob(x, y, z, "villager", VillagerData=dict(data))
    if child:
        b.mob(*child, "villager", VillagerData=dict(data), Age=-24000)


# ------------------------------------------------------------------ outdoors
def path(b, x0, x1, z0, z1, keep=1.0):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.chance(keep) and b.get(x, 0, z) is None:
                b.set(x, 0, z, mc(b.pick("dirt_path", "dirt_path", "dirt_path", "gravel", "coarse_dirt")))
                b.trodden.add((x, z))


def lawn(b, x0, z0, x1, z1):
    """Ground under the snow around a house, wherever nothing was built yet."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.get(x, 0, z) is None:
                b.set(x, 0, z, mc("grass_block", snowy="true"))


def heap(b, x0, z0, x1, z1, y=1, keep=1.0):
    """Snow a block high, shovelled or blown against a wall."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.get(x, y, z) is None and (x, z) not in b.trodden and b.chance(keep):
                b.set(x, y, z, mc("snow_block"))


NARROW = ("_slab", "_stairs", "_fence", "_wall", "_trapdoor", "_door", "campfire", "torch", "ladder", "_banner", "_bed", "chest", "snow[", "dirt_path",
          "_pane", "bell", "roots", "pot", "candle", "lectern", "ice", "water", "composter", "cauldron", "mushroom", "stonecutter", "grindstone",
          "dripstone")


def wide(s):
    """Whether the block fills its place, so that snow can lie on it and against it."""
    return s not in (None, AIR, VOID) and not any(k in s for k in NARROW)


def snowfall(b, rim=None):
    """Lays snow on everything flat under the open sky. The wind sweeps one side of a house nearly bare and piles the snow up on the others. Towards
    `rim`, the last columns of the piece, it thins out to the single layer of the world, here sooner and there later, or one sees where the piece ends."""
    top = {}
    for (x, y, z), (s, _) in b.cells.items():
        if s not in (AIR, VOID):
            top[(x, z)] = max(top.get((x, z), -99), y)
    wx, wz = OUT[b.pick("north", "south", "east", "west")]
    deep, reach = {}, {}
    for (x, z), y in sorted(top.items()):
        if (x, z) in b.trodden or not wide(b.get(x, y, z)):
            continue
        higher = lambda dx, dz: top.get((x + dx, z + dz), 0) > y and wide(b.get(x + dx, y + 1, z + dz))
        beside = [side for side in OUT.values() if higher(*side)]
        if (wx, wz) in beside:
            low, high = 1, 2
        elif beside:
            low, high = 5, 7
        elif any(higher(dx, dz) for dx in (-1, 1) for dz in (-1, 1)):
            low, high = 3, 5
        elif any(top.get((x + dx, z + dz), 0) < y for dx, dz in OUT.values()):
            low, high = 1, 3
        else:
            low, high = 2, 4
        deep[(x, z)] = b.rng.randint(low, high)
    for (x, z), n in deep.items():
        y = top[(x, z)]
        same = [deep[c] for c in ((x + dx, z + dz) for dx, dz in OUT.values()) if c in deep and top[c] == y]
        if same:
            n = round((2 * n + sum(same)) / (2 + len(same)))
        if rim and y < 2:
            dx, dz = min(x - rim[0], rim[2] - x), min(z - rim[1], rim[3] - z)
            patch = x // 3, z // 3
            if patch not in reach:
                reach[patch] = b.rng.randint(-2, 1)
            n = min(n, 1 + 2 * min(dx, dz, dx + dz - 2) + reach[patch])
        b.set(x, y + 1, z, mc("snow", layers=max(1, min(7, n))))


# ------------------------------------------------------------------ who lives in a hut
TRADES = {  # the block of the trade; what stands outside tells of it as well, see `gear`
    "fisher": ("barrel", dict(facing="up", open="false")), "hunter": ("fletching_table", {}), "furrier": ("cauldron", {}), "weaver": ("loom", "facing"),
    "gardener": ("composter", dict(level=0)), "wayfarer": ("cartography_table", {}), "stover": ("stonecutter", "facing"),
    "mechanic": ("smithing_table", {}), "armsman": ("grindstone", "facing"), "reader": ("lectern", "facing"),
}


def cairn(b, x, z, h=3):
    for i in range(h):
        b.set(x, 1 + i, z, mc(b.pick("cobblestone_wall", "andesite_wall", "mossy_cobblestone_wall")) if i and i >= h // 2 else stone(b))
    b.set(x, 1 + h, z, mc(b.pick("stone_slab", "andesite_slab", "cobblestone_slab"), type="bottom"))


def rail(b, x, z, side, *hung):
    """A pole on two posts along a wall, three blocks from (x, z) on, with hides or cloth hanging from it."""
    post = mc(b.p["wood"] + "_fence")
    for i in range(3):
        b.set(x, 3, z + i, post)
        if i != 1:
            b.fill(x, 1, z + i, x, 2, z + i, post)
    for i, color in enumerate(hung):
        if color:
            b.set(x + OUT[side][0], 3, z + i, mc(f"{color}_wall_banner", facing=side), {"id": "minecraft:banner"})


def gear(b, trade, x, z, side):
    """What lies about outside: three blocks along a side wall, (x, z) is the one farthest from the trail, `side` looks away from the hut."""
    if trade == "fisher":  # split fish on a board
        for i in range(3):
            b.set(x, 3, z + i, mc("spruce_slab", type="bottom"))
            if i == 1:
                b.set(x, 2, z + i, mc("pointed_dripstone", thickness="tip", vertical_direction="down", waterlogged="false"))
            else:
                b.fill(x, 1, z + i, x, 2, z + i, mc(b.p["wood"] + "_fence"))
    elif trade == "hunter":
        rail(b, x, z, side, None, "brown")
    elif trade == "furrier":
        rail(b, x, z, side, "brown", None, "light_gray")
    elif trade == "weaver":
        rail(b, x, z, side, "light_gray", "white", "gray")
    elif trade == "gardener":  # a bed of mushrooms, the only thing that grows without the sun
        for i in range(3):
            b.set(x, 1, z + i, mc("podzol", snowy="false"))
            if i != b.rng.randint(0, 3):
                b.set(x, 2, z + i, mc("brown_mushroom"))
    elif trade == "wayfarer":
        cairn(b, x, z + 1)
    elif trade == "stover":  # stones for the next hearth
        b.set(x, 1, z, stone(b))
        b.set(x, 1, z + 1, mc("cobblestone_slab", type="bottom"))
        b.set(x, 1, z + 2, mc("cobblestone_wall"))
    elif trade == "mechanic":  # a log on trestles
        for i in range(3):
            b.set(x, 2, z + i, mc("stripped_spruce_log", axis="z"))
            if i != 1:
                b.set(x, 1, z + i, mc(b.p["wood"] + "_fence"))
    elif trade == "armsman":  # a wall of snow to stand behind
        b.fill(x, 1, z, x, 1, z + 2, mc("snow_block"))
        b.set(x, 2, z, mc("snow_block"))
        b.set(x, 2, z + 2, mc("snow_block"))
    elif trade is None:  # brushwood, burnt before the logs
        b.set(x, 1, z + 1, mc("mangrove_roots", waterlogged="false"))
        b.set(x, 1, z + 2, mc("mangrove_roots", waterlogged="false"))
        if b.chance(0.5):
            b.set(x, 2, z + 1, mc("mangrove_roots", waterlogged="false"))


def settle(b, trade=None, beds=1, child=False, store=None):
    """Moves people into a hut: a bed for each, the block of the trade, hardly any belongings. The hut names the places: `beds`, `jobs` by the
    number of beds, `store`, `stand` and the side wall for the `gear`."""
    room = b.room
    for (x, y, z, head) in room["beds"][:beds]:
        bed(b, x, y, z, head)
    if trade:
        x, y, z, facing = room["jobs"][beds - 1]
        name, props = TRADES[trade]
        b.set(x, y, z, mc(name, **({"facing": facing} if props == "facing" else props)))
    if store:
        x, y, z, facing = room["store"]
        if store == "chest":
            chest(b, x, y, z, facing)
        else:
            b.set(x, y, z, mc(store))
    if room.get("gear"):
        gear(b, trade, *room["gear"])
    spots = room["stand"][:beds]
    folk(b, *(spots[:-1] if child else spots), child=spots[-1] if child else None)
    return b


def finish(b, flip=False):
    """Ground around the hut, snow on everything, the way to the trail."""
    x0, z0, x1, z1 = b.room["ground"]
    x = b.room["way"]
    lawn(b, x0, z0, x1, z1)
    for y in range(min(c[1] for c in b.cells), 0):  # the ground out there may be lower, and a dugout needs walls
        for xx in range(x0, x1 + 1):
            for zz in range(z0, z1 + 1):
                if b.get(xx, y, zz) is None:
                    b.set(xx, y, zz, mc("dirt"))
    snowfall(b, b.room["ground"])
    if flip:
        b, x = b.mirrored(), -1 - x
    return b.done(x)


def dwellings(shapes, plan):
    """Every shape with everybody who may live in it, each also mirrored: {name: (shape, trade, builder)}."""
    out = {}
    for s, (shape, entries) in enumerate(plan.items()):
        for i, (trade, beds, child, store) in enumerate(entries):
            for flip in (False, True):
                def build(p, shape=shape, trade=trade, beds=beds, child=child, store=store, flip=flip, seed=9000 + 100 * s + 10 * i + flip):
                    return finish(settle(shapes[shape](p, seed), trade, beds, child, store), flip)
                out[f"{shape}_{trade or 'none'}" + ("_m" if flip else "")] = (shape, trade, build)
    return out


def fence_line(b, x0, z0, x1, z1, gate=None):
    wood = b.p["wood"]
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if (x, z) == gate:
                b.set(x, 1, z, mc(wood + "_fence_gate", facing="south" if x0 != x1 else "east", open="false"))
            else:
                b.free(x, 1, z, mc(wood + "_fence"))


def bell_post(b, x, z):
    """A bell on a post with an arm."""
    p = b.p
    b.set(x, 1, z, mc(p["footing"] + "_wall"))
    b.fill(x, 2, z, x, 3, z, p["post"])
    for i in (0, 1):
        b.set(x + i, 4, z, mc(p["log"], axis="x"))
    b.set(x + 1, 3, z, mc("bell", attachment="ceiling", facing="north", powered="false"))
    for i in (-1, 0, 1, 2):
        b.set(x + i, 5, z, mc(p["cap"] + "_slab", type="bottom"))
