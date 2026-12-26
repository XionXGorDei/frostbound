"""Kit of the living winter villages: a canvas without borders, palettes, roofs that grow into one another, warm stoves, smoking
chimneys, people. The buildings live in structures_living_<style>.py, pools and structures in structures_living_datagen.py.

Houses face south, the street. `f` is the floor level: 0 in place of the surface block, 1 on a stone base with steps."""
import math

from ruins_datagen import AIR, NS, autoconnect, mc
from structures_kit import BACK, F, OUT, TURN, House, _remap, hip, hip_ring, jigsaw, log_walls

VOID = "minecraft:structure_void"
WOODS = {"oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "bamboo", "crimson", "warped"}
WHOLE = {"stone_brick": "stone_bricks", "mossy_stone_brick": "mossy_stone_bricks", "brick": "bricks", "deepslate_tile": "deepslate_tiles",
         "deepslate_brick": "deepslate_bricks", "mud_brick": "mud_bricks", "tuff_brick": "tuff_bricks"}
WHOLE_STAIRS = {block: family for family, block in WHOLE.items()}
CHEST = "living/home"


def whole(family):
    """The full block of a family of stairs and slabs."""
    return f"{family}_planks" if family in WOODS else WHOLE.get(family, family)


def cut(family, shape):
    """The stairs or the slab of a family; mixed families have neither and build in full blocks."""
    return family if family.startswith("mix_") else f"{family}_{shape}"


def cap(p):
    """What small roofs are made of: slabs and stairs in any case."""
    return p.get("cap", p["roof"])


def hangs(s):
    """Whether a lantern holds under this block."""
    return s not in (None, AIR) and not any(k in s for k in ("_leaves", "half=top", "type=top"))


def stands(s):
    """Whether a lantern holds on this block; None is the ground."""
    lower = any(k in s for k in ("_stairs", "_trapdoor")) and "half=top" not in s if s else False
    return s != AIR and not lower and not any(k in (s or "") for k in ("_leaves", "dirt_path", "type=bottom", "_carpet", "chest["))


# ------------------------------------------------------------------ canvas
class Home(House):
    """Grows in any direction; `done` cuts it to what was built and puts the entrance on the street side."""

    def __init__(self, p, seed):
        super().__init__(0, 0, 0, seed)
        self.p = p
        self.soft = set()  # log ends, shutters and sills give way to a roof

    def inside(self, x, y, z):
        return y >= 0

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

    def turned(self):
        return self._like(super().turned())

    def mirrored(self):
        return self._like(super().mirrored())

    def free(self, x, y, z, state, nbt=None, soft=False):
        """Only where nothing was built yet."""
        if self.get(x, y, z) in (None, AIR):
            self.set(x, y, z, state, nbt)
            if soft:
                self.soft.add((x, y, z))

    def done(self, x=None, z=None, pad=0):
        """Cuts the canvas. With `x` the jigsaw to the street goes to that column of the last row, `z` moves the row outwards."""
        for c, (s, nbt) in self.cells.items():  # "mix_sod" and the like stand for a block out of a mixture of the palette
            if s.startswith("minecraft:mix_"):
                self.cells[c] = (mc(self.rng.choice(self.p["mix"][s[14:].split("[")[0]])), nbt)
        x0, x1 = min(c[0] for c in self.cells) - pad, max(c[0] for c in self.cells) + pad
        z0, z1 = min(c[2] for c in self.cells), max(c[2] for c in self.cells)
        if x is not None:
            z1 = max(z1, z if z is not None else z1)
            if self.get(x, 0, z1) is None:
                self.set(x, 0, z1, mc("coarse_dirt" if "_door[" in (self.get(x, 1, z1) or "") else "dirt_path"))  # a path holds no door
            jigsaw(self, x, 1, z1, "south", F("building_entrance"), F("lot"), "minecraft:empty", self.get(x, 1, z1) or AIR)
        self.hold()
        autoconnect(self)
        self.sx, self.sy, self.sz = x1 - x0 + 1, max(c[1] for c in self.cells) + 1, z1 - z0 + 1
        self.cells = {(a - x0, y, c - z0): v for (a, y, c), v in self.cells.items()}
        self.mobs = [(a - x0, y, c - z0, kind, nbt) for (a, y, c, kind, nbt) in self.mobs]
        return self

    def hold(self):
        """What nothing firm holds falls off at the first look, without a word: chains up to a high ceiling, full slabs above
        lanterns and roots, gravel under a lantern on a path."""
        for (x, y, z), (s, _) in list(self.cells.items()):
            light = s.startswith(("minecraft:lantern[", "minecraft:soul_lantern["))
            if s.startswith("minecraft:hanging_roots") or light and "hanging=true" in s:
                top = y + 1
                while self.get(x, top, z) == AIR:
                    top += 1
                above = self.get(x, top, z)
                if above and "type=top" in above:
                    self.set(x, top, z, above.replace("type=top", "type=double"))
                elif not hangs(above):
                    if not any("_leaves" in (self.get(x + d, y, z) or "") for d in (-1, 1)):
                        raise ValueError(f"nothing holds {s} at {x} {y} {z}: {above} above")
                    self.set(x, y, z, mc("ochre_froglight"))  # in a garland
                    continue
                for yy in range(y + 1, top):
                    self.set(x, yy, z, mc("chain", axis="y"))
            elif light:
                below = self.get(x, y - 1, z)
                if below and "dirt_path" in below:
                    self.set(x, y - 1, z, mc("coarse_dirt"))
                elif not stands(below) or below is None and y > 1:
                    raise ValueError(f"nothing holds {s} at {x} {y} {z}: {below} below")


# ------------------------------------------------------------------ walls
def stone(b):
    return mc(b.rng.choice(b.p["base"]))


def base(b, x0, z0, x1, z1, f=1, plinth=False):
    """Stone foundation up to the floor level, planks inside; a plinth is a step of stairs around it."""
    p = b.p
    for y in range(f + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                rim = x in (x0, x1) or z in (z0, z1)
                b.set(x, y, z, stone(b) if rim or y < f else mc(p["floor"]))
    if plinth and f:
        for x in range(x0 - 1, x1 + 2):
            b.free(x, 1, z0 - 1, mc(p["plinth"] + "_stairs", facing="south"))
            b.free(x, 1, z1 + 1, mc(p["plinth"] + "_stairs", facing="north"))
        for z in range(z0, z1 + 1):
            b.free(x0 - 1, 1, z, mc(p["plinth"] + "_stairs", facing="east"))
            b.free(x1 + 1, 1, z, mc(p["plinth"] + "_stairs", facing="west"))


def walls(b, x0, z0, x1, z1, y0, y1, posts=((), ()), kind=None):
    """Walls of the palette's kind: logs crossing in the corners, a frame with pale panels, painted boards, sod behind a wooden front."""
    p = b.p
    kind = kind or p["wall"]
    if kind == "log":
        log_walls(b, x0, z0, x1, z1, y0, y1, p["log"])
        for y in range(y0, y1 + 1):  # the ends stick out
            for x in (x0, x1):
                for z in (z0, z1):
                    if y % 2 == 0:
                        b.free(x, y, z + (1 if z == z1 else -1), mc(p["log"], axis="z"), soft=True)
                    else:
                        b.free(x + (1 if x == x1 else -1), y, z, mc(p["log"], axis="x"), soft=True)
    else:
        sod = kind == "turf"
        b.walls(x0, z0, x1, z1, y0, y1, p["fill"] if kind == "frame" else mc("mix_sod") if sod else p["board"])
        if sod:
            b.fill(x0, y0, z1, x1, y1, z1, p["board"])
        for x in (x0, x1, *posts[0]):
            for z in (z1,) if sod else (z0, z1):
                b.fill(x, y0, z, x, y1, z, p["post"])
        for z in () if sod else posts[1]:
            for x in (x0, x1):
                b.fill(x, y0, z, x, y1, z, p["post"])
        if kind == "frame":
            for x in range(x0 + 1, x1):
                for z in (z0, z1):
                    b.set(x, y1, z, mc(p["beam"], axis="x"))
            for z in range(z0 + 1, z1):
                for x in (x0, x1):
                    b.set(x, y1, z, mc(p["beam"], axis="z"))
    b.air(x0 + 1, y0, z0 + 1, x1 - 1, y1, z1 - 1)


def masonry(b, x0, z0, x1, z1, y0, y1):
    """Stone walls around an empty room."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                b.set(x, y, z, stone(b) if x in (x0, x1) or z in (z0, z1) else AIR)


def storey(b, x0, z0, x1, z1, y):
    """The floor of an upper storey: beams along the walls, planks between them."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            rim = x in (x0, x1) or z in (z0, z1)
            b.set(x, y, z, mc(b.p["beam"], axis="x" if z in (z0, z1) else "z") if rim else mc(whole(b.p["wood"])))


def win(b, x, y, z, side, w=1, h=1, trim="sill", shutters=True, pot=False):
    """Window of w x h panes from (x, y, z) to the right (east or south) with shutters and a sill in the accent colour, "both" adds a cornice."""
    p = b.p
    dx, dz = OUT[side]
    ax, az = abs(dz), abs(dx)
    for i in range(w):
        for j in range(h):
            b.set(x + ax * i, y + j, z + az * i, mc(p.get("pane", "glass_pane")))
        ox, oz = x + ax * i + dx, z + az * i + dz
        if trim:
            b.free(ox, y - 1, oz, mc(p["shutter"] + "_trapdoor", facing=side, half="top", open="false"), soft=True)
        if trim == "both":
            b.free(ox, y + h, oz, mc(p["shutter"] + "_trapdoor", facing=side, half="bottom", open="false"), soft=True)
        if pot and i % 2 == 0:
            b.free(ox, y, oz, mc(b.pick("potted_spruce_sapling", "potted_red_tulip", "potted_fern", "potted_poppy")), soft=True)
    if shutters:
        for j in range(h):
            for s in (-1, w):
                b.free(x + ax * s + dx, y + j, z + az * s + dz, mc(p["shutter"] + "_trapdoor", facing=side, half="bottom", open="true"), soft=True)


def door(b, x, y, z, side, hinge="left", wood=None):
    for half, dy in (("lower", 0), ("upper", 1)):
        b.set(x, y + dy, z, mc(f"{wood or b.p['door']}_door", facing=BACK[side], half=half, hinge=hinge, open="false"))


# ------------------------------------------------------------------ roofs
RISE = {"h": 1, "s": 2, "f": 4}  # a slab, a stair, a block with a stair on it, in half blocks


def _columns(part, eave, pitch):
    """What a gable does in each row across its ridge: {c: (side, k, under, [(y, piece)], top)}; side -1, 0 (ridge) or 1."""
    axis, a0, a1, c0, c1, y, ends = part
    n = c1 - c0
    rises = [RISE[r] for r in eave] + [RISE[pitch[min(i, len(pitch) - 1)]] for i in range(n // 2 + 1)]
    h = 2 * y - sum(rises[:len(eave)])
    out = {}
    for i, r in enumerate(rises):
        k = i - len(eave)
        ridge = n % 2 == 0 and k == n // 2
        half, odd = h // 2, h % 2
        if ridge:
            blocks = [(half, "whole"), (half + 1, "bottom")] if r == 4 else [(half, "top" if odd else "bottom")]
            top = h + (3 if r == 4 else 1)
        elif r == 1:
            blocks, top = [(half, "top" if odd else "bottom")], h + 1
        elif r == 2:
            blocks, top = [(half, "stair")], h + 2
        else:
            blocks, top = [(half, "whole"), (half + 1, "stair")], h + 4
        if ridge:
            out[c0 + k] = (0, k, half, blocks, top)
        else:
            out[c0 + k] = (-1, k, half, blocks, top)
            out[c1 - k] = (1, k, half, blocks, top)
        h = top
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


def roof(b, parts, eave="s", pitch="s", family=None, trim=None, lining=True, board=True):
    """Gable roofs that grow into one another. A part is (axis, a0, a1, c0, c1, y, ends): the ridge runs along `axis` over a0..a1, the walls
    stand at c0 and c1 and reach up to y - 1. `ends` names the gable ends that get a wall and an overhang: "<" at a0, ">" at a1;
    round brackets leave the gable open.
    `eave` and `pitch` are rows from the outside in: h a slab, s a stair, f a block with a stair on it (the last one repeats). Slopes get a
    smooth lower side, steep rows are smooth as they are and leave the attic one block more."""
    p = b.p
    family, trim = family or p["roof"], trim or p["trim"]
    best = {}
    for part in parts:
        axis, a0, a1, c0, c1, y, ends = part[:7]
        e, t = (part[7:] + (eave, pitch)[len(part) - 7:])[:2] if len(part) > 7 else (eave, pitch)
        cols = _columns(part[:7], e, t)
        for a in range(a0 - ("<" in ends or "(" in ends), a1 + (">" in ends or ")" in ends) + 1):
            edge = a < a0 or a > a1
            wall = (a == a0 and "<" in ends) or (a == a1 and ">" in ends)
            for c, (side, k, under, blocks, top) in cols.items():
                up = "south" if side < 0 else "north"
                cells = []
                for (yy, kind) in blocks:
                    cells.append((yy, _piece(kind, trim if edge or (side == 0 and p.get("ridge") and kind != "whole") else family, up)))
                if edge and board and k > -len(e):
                    cells.append((under - 1, _piece("under", trim, up) if side else mc(f"{trim}_slab", type="top")))
                elif not edge and k >= 0:
                    for yy in range(y, under):
                        if wall:
                            cells.append((yy, p["gable"]))
                        elif lining and yy == under - 1 and blocks[0][1] != "whole":
                            cells.append((yy, _piece("under", p["lining"], up) if side else mc(f"{p['lining']}_slab", type="top")))
                        else:
                            cells.append((yy, AIR))
                over = edge or k < 0
                if axis == "z":
                    cells = [(yy, _remap(s, TURN, True)) for (yy, s) in cells]
                key = (a, c) if axis == "x" else (c, a)
                best.setdefault(key, []).append((over, top, cells, wall))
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


def leanto(b, a0, a1, c, y, side, rows, pitch="h", half="top", family=None, trim=None):
    """A roof falling away from a wall towards `side`: a0..a1 along the wall, c the row next to it at height y. "h" falls half a block a row, "s" a
    whole one."""
    p = b.p
    family, trim = family or p["roof"], trim or p["trim"]
    dx, dz = OUT[side]
    level = 2 * y + (half == "top")
    for i in range(rows):
        for a in range(a0, a1 + 1):
            kind = trim if a in (a0, a1) else family
            x, z = (a, c + dz * i) if dz else (c + dx * i, a)
            if pitch == "s":
                b.set(x, y - i, z, mc(cut(kind, "stairs"), facing=BACK[side]))
            else:
                b.set(x, (level - i) // 2, z, mc(cut(kind, "slab"), type="top" if (level - i) % 2 else "bottom"))


def tent(b, x0, z0, x1, z1, y, steep=9, family=None, tip="lantern"):
    """Steep pyramid over a tower with a one block overhang, `steep` rings of two blocks each. Returns the height of the top."""
    family = family or b.p["roof"]
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                b.set(x, y - 1, z, mc(b.p["trim"] + "_slab", type="top"))
    top = hip(b, x0, z0, x1, z1, y, whole(family), cut(family, "stairs"), cut(family, "slab"), steep)
    if tip and x0 + x1 == 2 * ((x0 + x1) // 2) and x1 - x0 == z1 - z0:
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        b.set(cx, top, cz, mc(whole(b.p["trim"])))
        b.set(cx, top + 1, cz, mc(b.p["fence"] + "_fence"))
        b.set(cx, top + 2, cz, mc(tip, hanging="false") if tip == "lantern" else mc(tip))
    return top


def steeple(b, x0, z0, x1, z1, y, rise=3, family=None, tip="end_rod"):
    """A needle over a square tower: every ring climbs `rise` blocks. Returns the height of the tip."""
    family = family or b.p["roof"]
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                b.set(x, y - 1, z, mc(b.p["trim"] + "_slab", type="top"))
    while x0 < x1:
        b.walls(x0, z0, x1, z1, y, y + rise - 2, mc(whole(family)))
        hip_ring(b, x0, z0, x1, z1, y + rise - 1, cut(family, "stairs"))
        b.air(x0 + 1, y, z0 + 1, x1 - 1, y + rise - 1, z1 - 1)
        x0, z0, x1, z1, y = x0 + 1, z0 + 1, x1 - 1, z1 - 1, y + rise
    b.fill(x0, y, z0, x0, y + 1, z0, mc(whole(b.p["trim"])))
    b.set(x0, y + 2, z0, mc(b.p["fence"] + "_fence"))
    b.set(x0, y + 3, z0, mc(tip, hanging="false") if tip == "lantern" else mc(tip))
    return y + 3


def cone(b, cx, cz, r, y, pitch="s", family=None, tip=None):
    """Round roof, its eaves at radius `r`; every ring inwards climbs as the letters of `pitch` say, see `roof`. Returns the height of the top."""
    family = family or b.p["roof"]
    i = 0
    while r - i > 0:
        steep = pitch[min(i, len(pitch) - 1)] == "f"
        n = int(r - i) + 1
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                d = math.hypot(dx, dz)
                if d > r - i:
                    continue
                if d <= r - i - 1:
                    b.air(cx + dx, y, cz + dz, cx + dx, y + steep, cz + dz)
                    continue
                up = ("east" if dx < 0 else "west") if abs(dx) > abs(dz) else "south" if dz < 0 else "north"
                if steep:
                    b.set(cx + dx, y, cz + dz, mc(whole(family)))
                b.set(cx + dx, y + steep, cz + dz, mc(cut(family, "stairs"), facing=up) if dx or dz else mc(whole(family)))
                if i and b.get(cx + dx, y - 1, cz + dz) == AIR:  # a stair on the diagonal leaves a gap
                    b.set(cx + dx, y - 1, cz + dz, mc(b.p["lining"] + "_slab", type="top"))
        y += 1 + steep
        i += 1
    if tip:
        b.set(cx, y, cz, mc(tip))
    return y - 1


def dragon(b, x, y, z, side="south", wood=None):
    """A carved head at the end of a ridge; (x, y, z) is the place on top of its last block."""
    wood = wood or b.p["trim"]
    b.set(x, y, z, mc(f"{wood}_stairs", facing=BACK[side], half="top"))
    b.set(x, y + 1, z, mc(f"{wood}_stairs", facing=BACK[side]))
    b.set(x, y + 1, z - OUT[side][1], mc(f"{wood}_slab", type="bottom"))


def dormer(b, cx, z, y, side="south", h=1, family=None):
    """A gabled window in the slope of a finished roof: its front stands at z, the panes start at y."""
    p = b.p
    family = family or p["roof"]
    s = 1 if side == "south" else -1
    tops = {(x, zz): b.top(x, zz) for x in range(cx - 2, cx + 3) for zz in range(z - 12 * s, z + 2 * s, s)}
    ridge = max(range(12), key=lambda i: tops[(cx, z - i * s)])
    for i in range(ridge + 1):
        zz = z - i * s
        if tops[(cx, zz)] > y + h:
            break
        for x in (cx - 1, cx + 1):
            for yy in range(y, y + h):
                if yy > tops[(x, zz)]:
                    b.set(x, yy, zz, p["gable"])
        for yy in range(y, y + h + 1):
            b.set(cx, yy, zz, AIR if i else (mc(p.get("pane", "glass_pane")) if yy < y + h else p["gable"]))
        if i:
            b.set(cx, y + h, zz, mc(f"{p['lining']}_slab", type="top"))
    for i in range(-1, ridge + 1):
        zz = z - i * s
        kind = p["trim"] if i < 0 else family
        for (x, yy, state) in ((cx - 2, y + h - 1, mc(f"{kind}_stairs", facing="east")), (cx + 2, y + h - 1, mc(f"{kind}_stairs", facing="west")),
                               (cx - 1, y + h, mc(f"{kind}_stairs", facing="east")), (cx + 1, y + h, mc(f"{kind}_stairs", facing="west")),
                               (cx, y + h + 1, mc(f"{kind}_slab", type="bottom"))):
            if yy > tops.get((x, zz), -1):
                b.set(x, yy, zz, state)
    b.free(cx, y + h, z + s, mc(f"{p['trim']}_slab", type="top"))


# ------------------------------------------------------------------ porches, stairs, chimneys, stoves
def steps(b, x0, x1, z, f=1, side="south"):
    """Steps up to the floor level in front of a door or a porch."""
    dx, dz = OUT[side]
    for i in range(f):
        for x in range(x0, x1 + 1):
            b.set(x + dx * i, f - i, z + dz * i, mc(b.p["step"] + "_stairs", facing=BACK[side]))
            for y in range(1, f - i):
                b.set(x + dx * i, y, z + dz * i, stone(b))


def porch(b, cx, z, f, w=1, d=2, rail=True, lamp=True, post=None):
    """Deck and posts of a porch in front of the south wall at z - 1. Returns its gable, a part for `roof`."""
    p = b.p
    x0, x1, z1 = cx - w, cx + w, z + d - 1
    for x in range(x0, x1 + 1):
        for zz in range(z, z1 + 1):
            for y in range(f):
                b.set(x, y, zz, stone(b))
            b.set(x, f, zz, mc(p["floor"]))
            for y in range(f + 1, f + 4):
                b.set(x, y, zz, AIR)
    post = post or mc(p["fence"] + "_fence")
    for x in (x0, x1):
        b.fill(x, f + 1, z1, x, f + 2, z1, post)
        for zz in range(z, z1 + 1):
            b.set(x, f + 3, zz, mc(p["beam"], axis="z"))
            if rail and zz < z1:
                b.set(x, f + 1, zz, mc(p["fence"] + "_fence"))
    for x in range(x0 + 1, x1):
        b.set(x, f + 3, z1, mc(p["beam"], axis="x"))
    if f:
        steps(b, cx - w + 1, cx + w - 1, z1 + 1, f)
    if lamp:
        b.set(cx, f + 3, z, mc("lantern", hanging="true"))
        b.set(cx, f + 4, z, mc(whole(p["lining"])))
    return ("z", z, z1, x0, x1, f + 4, ">")


def deck(b, x0, z0, x1, z1, y, rail="nsew", under=None):
    """Planks of a balcony or a gallery at height y; `rail` names the sides with a railing, `under` puts posts below the outer corners."""
    p = b.p
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, y, z, mc(whole(p["wood"])))
            if (z == z0 and "n" in rail) or (z == z1 and "s" in rail) or (x == x0 and "w" in rail) or (x == x1 and "e" in rail):
                b.free(x, y + 1, z, mc(p["fence"] + "_fence"))
    if under is not None:
        for (x, z) in under:
            for yy in range(1, y):
                b.set(x, yy, z, p["post"])


def lift(b, x, y, z, facing, n, family=None):
    """A flight of stairs inside a house climbing towards `facing`; opens the floor above."""
    p = b.p
    dx, dz = OUT[facing]
    for i in range(n):
        xx, zz = x + dx * i, z + dz * i
        b.set(xx, y + i, zz, mc(f"{family or p['wood']}_stairs", facing=facing))
        for yy in range(y, y + i):
            b.set(xx, yy, zz, mc(whole(family or p["wood"])))
        for yy in range(y + i + 1, y + n + 1):
            if b.get(xx, yy, zz) is not None:
                b.set(xx, yy, zz, AIR)


def flue(b, x, z, y0, above=2, block=None, lid=None):
    """Chimney from y0 through the roof with a small fire on top that smokes all day."""
    p = b.p
    block, lid = block or p["flue"], lid or p["lid"]
    top = max(b.top(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
    for y in range(y0, top + above):
        b.set(x, y, z, mc(block))
    y = top + above
    b.set(x, y, z, mc("campfire", lit="true", signal_fire="false", facing="north", waterlogged="false"))
    for side, (dx, dz) in OUT.items():
        b.set(x + dx, y, z + dz, mc(lid + "_trapdoor", facing=side, half="bottom", open="true"))
    return y


def stack(b, x, z, side, y1, above=2, block=None):
    """A broad stone chimney outside the wall at (x, z) behind it: three blocks wide up to y1, then one. The fire inside is open to the room."""
    dx, dz = OUT[side]
    ax, az = abs(dz), abs(dx)
    rock = (lambda: mc(block)) if block else (lambda: stone(b))
    for i in (-1, 0, 1):
        for y in range(0, y1 + 1):
            b.set(x + ax * i, y, z + az * i, rock())
        if i:
            b.set(x + ax * i, y1 + 1, z + az * i, mc(b.p["step"] + "_stairs", facing={(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[(ax * i, az * i)]))
    y = flue(b, x, z, y1 + 1, above, block)
    if not block:
        for yy in range(y1 + 1, y):
            b.set(x, yy, z, rock())
    return y


def fireplace(b, x, z, side, y):
    """Opens the wall in front of a `stack` whose core stands at (x, z): the fire burns in the thickness of the wall."""
    dx, dz = OUT[side]
    x, z = x - dx, z - dz
    b.set(x, y - 1, z, stone(b))
    b.set(x, y, z, mc("campfire", lit="true", signal_fire="false", facing=BACK[side], waterlogged="false"))
    b.set(x, y + 1, z, AIR)
    b.set(x, y + 2, z, stone(b))
    for i in (-1, 1):
        for yy in (y, y + 1):
            b.set(x + abs(dz) * i, yy, z + abs(dx) * i, stone(b))


def pech(b, x, z, y=1, wide=3, side="south", above=2, body=None):
    """Whitewashed stove against the back wall, always lit: firebox in front, a warm ledge on top, the chimney in its left corner."""
    body = body or b.p["stove"]
    for i in range(wide):
        for d in range(2):
            for yy in (y, y + 1):
                b.set(x + i, yy, z + d, mc(body if yy > y or i != 1 else "bricks"))
    b.set(x + 1, y, z + 1, mc("furnace", facing="south", lit="true"))
    b.put(x + 1, y + 1, z + 2, AIR)
    for i in range(1, wide):
        for d in range(2):
            b.put(x + i, y + 2, z + d, mc(b.p["cloth"][0] + "_carpet"))
    return flue(b, x, z, y + 2, above)


def stove(b, x, z, y=2, facing="south", above=2):
    """A small stove with its pipe, for narrow rooms."""
    b.set(x, y, z, mc("furnace", facing=facing, lit="true"))
    return flue(b, x, z, y + 1, above)


def hearth(b, x0, x1, z, y=1, above=2, block="bricks"):
    """Open fireplace in the back wall: a campfire between brick cheeks under a hood, its back stands out of the wall."""
    b.fill(x0, 0, z - 1, x1, y + 1, z - 1, mc(block))
    for x in range(x0, x1 + 1):
        b.free(x, y + 2, z - 1, mc(WHOLE_STAIRS.get(block, "brick") + "_stairs", facing="south"))
    for x in (x0, x1):
        b.fill(x, y, z, x, y + 2, z, mc(block))
    for x in range(x0 + 1, x1):
        b.set(x, y - 1, z, mc(block))
        b.set(x, y, z, mc("campfire", lit="true", signal_fire="false", facing="south", waterlogged="false"))
        b.set(x, y + 1, z, AIR)
        b.set(x, y + 2, z, mc(block))
    return flue(b, (x0 + x1) // 2, z, y + 3, above, block)


# ------------------------------------------------------------------ furniture and people
def beams(b, xs, z0, z1, y, lamps=()):
    """Tie beams across the house under an open roof, lanterns hanging from some of them."""
    for i, x in enumerate(xs):
        for z in range(z0, z1 + 1):
            b.set(x, y, z, mc(b.p["beam"], axis="z"))
        if i in lamps:
            b.put(x, y - 1, (z0 + z1) // 2, mc("lantern", hanging="true"))


def lamp(b, x, y, z):
    """A lantern under the ceiling, on a chain when the ceiling is high."""
    top = y
    while b.get(x, top + 1, z) == AIR and top < y + 6:
        top += 1
    for yy in range(y + 1, top + 1):
        b.put(x, yy, z, mc("chain", axis="y"))
    b.put(x, y, z, mc("lantern", hanging="true"))


def rug(b, x0, z0, x1, z1, y, colors=None):
    a, c = colors or b.p["cloth"]
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            rim = x in (x0, x1) or z in (z0, z1)
            b.put(x, y, z, mc((a if rim else c) + "_carpet"))


def bed(b, x, y, z, head, color=None):
    """(x, z) is the foot, the head lies one block towards `head`."""
    dx, dz = OUT[head]
    color = color or b.rng.choice(b.p["beds"])
    b.set(x, y, z, mc(f"{color}_bed", facing=head, part="foot"))
    b.set(x + dx, y, z + dz, mc(f"{color}_bed", facing=head, part="head"))


def chest(b, x, y, z, facing, table=CHEST, kind="chest"):
    b.set(x, y, z, mc(kind, facing=facing), {"LootTable": F(table)})


def table(b, x, y, z, on=None, wood=None):
    wood = wood or b.p["wood"]
    b.put(x, y, z, mc(f"{wood}_fence"))
    b.put(x, y + 1, z, mc(f"{wood}_pressure_plate"))
    if on:
        b.set(x, y + 1, z, mc(f"{b.pick('white', 'red', *b.p['cloth'])}_carpet") if on == "cloth" else on)


def seat(b, x, y, z, back, wood=None):
    b.put(x, y, z, mc(f"{wood or b.p['wood']}_stairs", facing=back))


def candles(n=1, color=None):
    return mc(f"{color}_candle" if color else "candle", candles=n, lit="true", waterlogged="false")


def shelf(b, x0, x1, y, z, facing, things=None):
    """Shelf of trapdoors with pots and candles."""
    things = things or ("flower_pot", "potted_fern", "decorated_pot", "potted_red_mushroom", "candle", None)
    for x in range(x0, x1 + 1):
        b.put(x, y, z, mc(f"{b.p['wood']}_trapdoor", facing=facing, half="top", open="false"))
        t = b.rng.choice(things)
        if t:
            b.put(x, y + 1, z, candles(b.rng.randint(1, 3)) if t == "candle" else mc(t))


# key: (English, Russian), up to four lines of about 14 letters: a sign cuts off what does not fit
SIGNS = {
    "notice_1": (["Lost: a mitten,", "red, left hand.", "Reward: tea"], ["Потеряна", "варежка, левая.", "Нашедшему чай"]),
    "notice_2": (["We light the", "fir at dusk.", "Bring a toy"], ["Ёлку зажигаем", "в сумерках.", "Игрушки с собой"]),
    "notice_3": (["Do not lick", "the bell!"], ["Колокол", "не лизать!"]),
    "notice_4": (["Chimney sweep", "wanted.", "Urgently"], ["Срочно нужен", "трубочист"]),
    "notice_5": (["Firewood:", "one armful", "per house"], ["Дрова:", "по охапке", "на двор"]),
    "notice_6": (["Shut the gate:", "it is cold", "out there"], ["Закрывайте", "ворота:", "дует"]),
    "notice_7": (["Will trade", "skates for", "a warm hat"], ["Меняю коньки", "на тёплую", "шапку"]),
    "notice_8": (["Give the nose", "back to the", "snowman!"], ["Верните", "снеговику", "нос!"]),
    # shops; those on hanging signs have to stay below ten letters
    "tavern_1": (["The Warm", "Bear"], ["Тёплый", "медведь"]), "tavern_2": (["Three", "Icicles"], ["Три", "сосульки"]),
    "tavern_3": (["The Hot", "Kettle"], ["Горячий", "чайник"]),
    "mead": (["Mead hall"], ["Медовуха"]), "smithy": (["Smithy"], ["Кузница"]), "bath": (["Bath"], ["Баня"]), "library": (["Books"], ["Книги"]), "bakery": (["Bakery"], ["Пекарня"]),
    "sawmill": (["Sawmill"], ["Лесопилка"]), "furrier": (["Furs"], ["Меха"]), "felt": (["Felt boots"], ["Валенки"]),
    "smokehouse": (["Smoked", "goods"], ["Коптильня"]), "mason": (["Mason"], ["Каменщик"]), "post": (["Post"], ["Почта"]),
    "fishery": (["Fish"], ["Рыба"]), "healer": (["Healer"], ["Лекарь"]), "toys": (["Toys"], ["Игрушки"]), "school": (["School"], ["Школа"]),
    "greenhouse": (["Greenhouse", "Shut the door!"], ["Теплица", "Дверь закрывай!"]), "kennel": (["Sled dogs", "Do not feed"], ["Ездовые собаки", "Не кормить"]),
    "firs": (["New Year firs", "Bring an axe"], ["Ёлки на выбор", "Топор свой"]),
    "caravan": (["Caravan"], ["Караван"]), "shaman": (["Shaman"], ["Шаман"]), "hunters": (["Hunters"], ["Охотники"]), "tales": (["Tales"], ["Сказки"]),
    "mushrooms": (["Mushrooms"], ["Грибы"]), "carver": (["Carver"], ["Резчик"]), "carpets": (["Carpets"], ["Ковры"]),
    "bus": (["Route 7", "Terminus"], ["Маршрут 7", "Конечная"]), "canteen": (["Canteen"], ["Столовая"]),
    "menu": (["Today: borscht", "Tomorrow:", "borscht again"], ["Сегодня борщ.", "Завтра", "тоже борщ"]), "foundry": (["Foundry"], ["Литейная"]),
    "workshop": (["Repairs"], ["Ремонт"]), "infirmary": (["Infirmary"], ["Лазарет"]), "radio": (["Radio"], ["Радио"]),
    "tailor": (["Tailor"], ["Портной"]), "garage": (["Garage"], ["Гараж"]), "armory": (["Gunsmith"], ["Оружейник"]),
    "range": (["Never stand", "between him", "and his target"], ["Не стойте", "между мишенью", "и стрелком"]), "mine": (["Mine"], ["Шахта"]), "stars": (["Stars"], ["Звёзды"]),
    "station": (["Trains today:", "none"], ["Поездов", "сегодня нет"]),
}


def rack(b, x0, x1, z, colors, side="south", y=1):
    """Drying frame along x: two posts and a rail with hides or cloth hanging from it."""
    rail = mc(b.p["fence"] + "_fence")
    for x in range(x0, x1 + 1):
        b.set(x, y + 2, z, rail)
        if x in (x0, x1):
            b.fill(x, y, z, x, y + 1, z, rail)
        else:
            c = colors[(x - x0 - 1) % len(colors)]
            if c:
                b.set(x, y + 2, z + OUT[side][1], mc(f"{c}_wall_banner", facing=side), {"id": "minecraft:banner"})


def boots(b, x, y, z, color=0xD8D3C8):
    """A pair of boots: worn by a stand nobody sees."""
    b.mob(x, y, z, "armor_stand", Invisible=1, Small=1, NoBasePlate=1, ArmorItems=[
        {"id": "minecraft:leather_boots", "count": 1, "components": {"minecraft:dyed_color": {"rgb": color}}}, {}, {}, {}])


def plaque(b, x, y, z, facing, key, wood=None, color="black", glow=0, kind="wall_sign"):
    """A wall sign with a text from SIGNS."""
    n = max(map(len, SIGNS[key]))
    text = [f"sign.{NS}.{key}.{i + 1}" for i in range(n)]
    text = ([""] * ((4 - n) // 2) + text + [""] * 4)[:4]
    b.set(x, y, z, mc(f"{wood or b.p['wood']}_{kind}", facing=facing), {
        "id": "minecraft:sign" if kind == "wall_sign" else "minecraft:hanging_sign", "is_waxed": 1,
        "front_text": {"messages": ['{"translate":"%s"}' % t if t else '{"text":""}' for t in text], "color": color, "has_glowing_text": glow}})


def folk(b, *spots, child=None, style=None):
    """Villagers of the style standing at the given places; `child` is one more place for a child."""
    data = {"type": F(style or b.p["style"]), "profession": "minecraft:none", "level": 1}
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


def lantern_post(b, x, z, h=2, y=1, wood=None, foot=True):
    """A lantern on a post."""
    wood = wood or b.p["fence"]
    if foot:
        b.set(x, y, z, mc(b.p["footing"] + "_wall"))
    for i in range(1 if foot else 0, h):
        b.set(x, y + i, z, mc(wood + "_fence"))
    b.set(x, y + h, z, mc("lantern", hanging="false"))


def firewood(b, x0, x1, z, height=2, y=1, log=None, axis="z"):
    """Split wood stacked with the cut ends to the front."""
    for x in range(x0, x1 + 1):
        cut = 1 if x in (x0, x1) and height > 1 and b.chance(0.5) else 0
        for dy in range(height - cut):
            b.set(x, y + dy, z, mc(log or b.rng.choice(("spruce_log", "birch_log", "spruce_log")), axis=axis))


def awning(b, x0, x1, z, y, color="red", rows=2, side="south"):
    """Striped cloth over a window or a counter: hangs on the wall behind row z and falls half a block a row."""
    tone = {"red": "mangrove", "teal": "warped", "yellow": "bamboo", "dark": "dark_oak"}[color]
    dz = OUT[side][1]
    for i in range(rows):
        for x in range(x0, x1 + 1):
            b.set(x, y - i // 2, z + dz * i, mc(("smooth_quartz" if (x - x0) % 2 else tone) + "_slab", type="bottom" if i % 2 else "top"))


def garland(b, x0, x1, y, z, step=2):
    """Fir twigs along a wall with small lamps in them."""
    for x in range(x0, x1 + 1):
        if (x - x0) % step == 0:
            b.free(x, y, z, mc("lantern", hanging="true"), soft=True)
        else:
            b.free(x, y, z, mc("spruce_leaves", persistent="true", distance=7), soft=True)


def partition(b, x, z0, z1, y, state=None):
    """Closes the open attic above a cross wall."""
    for z in range(z0, z1 + 1):
        yy = y
        while b.get(x, yy, z) == AIR:
            b.set(x, yy, z, state or b.p["gable"])
            yy += 1


def signboard(b, x, y, z, facing, key, wood=None):
    """A hanging sign sticking out of a wall: lines of about 9 letters."""
    plaque(b, x, y, z, facing, key, wood, kind="wall_hanging_sign")


def flag(b, x, y, z, facing, color="light_blue", patterns=(("flower", "white"), ("border", "white"))):
    """A cloth on the wall; the usual one shows a snowflake."""
    b.set(x, y, z, mc(f"{color}_wall_banner", facing=facing),
          {"id": "minecraft:banner", "patterns": [{"pattern": mc(q), "color": c} for q, c in patterns]})


def fence_line(b, x0, z0, x1, z1, wood=None, y=1, gate=None):
    wood = wood or b.p["fence"]
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if (x, z) == gate:
                b.set(x, y, z, mc(wood + "_fence_gate", facing="south" if x0 != x1 else "east", open="false"))
            else:
                b.free(x, y, z, mc(wood + "_fence"))


def small_fir(b, x, z, h=4, y=1, lights=False):
    """A slender spruce for yards, h rings of leaves high; the leaves never decay. Its lanterns stand on branches: leaves hold nothing."""
    leaf = mc("spruce_leaves", persistent="true", distance=7)
    for i in range(h + 1):
        b.set(x, y + i, z, mc("spruce_log", axis="y"))
    for i in range(h):
        r = 1 if i >= h // 2 or i % 2 else 2
        own = []
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if 0 < abs(dx) + abs(dz) <= r and b.get(x + dx, y + 1 + i, z + dz) in (None, AIR):
                    b.free(x + dx, y + 1 + i, z + dz, leaf, soft=True)
                    own.append((dx, dz))
        if lights and r == 2:
            for dx, dz in ((1, 1), (-1, -1)) if i % 4 == 0 else ((1, -1), (-1, 1)):
                if (dx, dz) in own and b.get(x + dx, y + 2 + i, z + dz) in (None, AIR):
                    b.set(x + dx, y + 1 + i, z + dz, mc("spruce_log", axis="x"))
                    b.set(x + dx, y + 2 + i, z + dz, mc("lantern", hanging="false"))
        elif lights and i < h - 1:
            dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[i % 4]
            if (dx, dz) in own:
                b.set(x + dx, y + 1 + i, z + dz, mc("pearlescent_froglight" if i % 3 else "ochre_froglight", axis="y"))
    b.set(x, y + h + 1, z, leaf)
    b.set(x, y + h + 2, z, mc("end_rod", facing="up") if lights else leaf)


def snowman(b, x, z, y=1, facing="south"):
    b.set(x, y, z, mc("snow_block"))
    b.set(x, y + 1, z, mc("carved_pumpkin", facing=facing))


# ------------------------------------------------------------------ squares and yards
def bell_stand(b, x, z):
    """The village bell under its own little roof, 3 wide along x."""
    p = b.p
    for i in (-1, 1):
        b.set(x + i, 1, z, mc(p["footing"] + "_wall"))
        b.fill(x + i, 2, z, x + i, 3, z, mc(p["fence"] + "_fence"))
    for i in (-2, -1, 0, 1, 2):
        b.set(x + i, 4, z, mc(p["beam"], axis="x") if abs(i) < 2 else mc(p["trim"] + "_slab", type="top"))
        b.set(x + i, 5, z, mc(cap(p) + "_slab", type="bottom"))
        if abs(i) < 2:
            b.set(x + i, 4, z - 1, mc(cap(p) + "_stairs", facing="south"))
            b.set(x + i, 4, z + 1, mc(cap(p) + "_stairs", facing="north"))
    b.set(x, 3, z, mc("bell", attachment="ceiling", facing="north", powered="false"))


def bench(b, x, z, back, n=3):
    dx, dz = OUT[back]
    for i in range(n):
        b.set(x + i * abs(dz), 1, z + i * abs(dx), mc(b.p["wood"] + "_stairs", facing=back))


def dress(b, share=0.2):
    """Lamps and glass baubles on the outside of a fir."""
    for (x, y, z), (s, _) in list(b.cells.items()):
        if "spruce_leaves" in s and any(b.get(x + dx, y, z + dz) is None for dx, dz in OUT.values() if dx or dz) and b.chance(share):
            b.set(x, y, z, mc(b.pick("ochre_froglight", "pearlescent_froglight", "verdant_froglight", "red_stained_glass", "yellow_stained_glass",
                                     "blue_stained_glass", "ochre_froglight")))


def star(b, x, y, z):
    b.set(x, y, z, mc("gold_block"))
    for side, (dx, dz) in OUT.items():
        if side in ("north", "south", "east", "west"):
            b.set(x + dx, y, z + dz, mc("end_rod", facing=side))
    b.set(x, y + 1, z, mc("end_rod", facing="up"))


def presents(b, *spots):
    for i, (x, z) in enumerate(spots):
        if "_log" in (b.get(x, 2, z) or ""):  # a branch of the fir with its lantern: a chest would not open below it
            b.set(x, 2, z, AIR)
            b.set(x, 3, z, AIR)
        if i % 3 == 0:
            chest(b, x, 1, z, b.pick("north", "south", "east", "west"), "living/present")
        else:
            b.set(x, 1, z, mc(b.pick("red", "green", "light_blue", "yellow", "white") + "_wool"))
            b.set(x, 2, z, mc(b.pick("red", "yellow", "white") + "_carpet"))


def stall(b, x, z, side, goods, colors=("red", "white")):
    """Market stall, 5 wide and 3 deep with its counter towards `side`; (x, z) is the middle of its back row."""
    p = b.p
    s = 1 if side == "south" else -1
    for i in (-2, 2):
        for d in (0, 2):
            b.fill(x + i, 1, z + d * s, x + i, 3 if d == 0 else 2, z + d * s, mc(p["fence"] + "_fence"))
    for i in range(-1, 2):
        b.set(x + i, 1, z + 2 * s, mc(p["wood"] + "_trapdoor", facing=side, half="top", open="false") if i == 0 else mc(whole(p["wood"])))
        b.set(x + i, 1, z + s, AIR)
        g = goods[(i + 1) % len(goods)]
        if i:
            b.set(x + i, 2, z + 2 * s, g)
    for i in range(-2, 3):
        c = colors[i % 2]
        b.set(x + i, 4, z, mc(c + "_wool"))
        b.set(x + i, 4, z + s, mc(c + "_wool"))
        b.set(x + i, 3, z + 2 * s, mc(c + "_wool"))
        b.set(x + i, 3, z + 3 * s, mc(c + "_carpet") if b.get(x + i, 2, z + 3 * s) else mc(p["wood"] + "_trapdoor", facing=side, half="top", open="false"))
    b.set(x, 3, z + s, mc("lantern", hanging="true"))
    chest(b, x - 1, 1, z, side, "living/market")


def bell_post(b, x, z, arm=1):
    """A bell on a post with an arm, for places too small for a stand."""
    p = b.p
    b.set(x, 1, z, mc(p["footing"] + "_wall"))
    b.fill(x, 2, z, x, 3, z, p["post"])
    b.set(x, 4, z, mc(p["beam"], axis="x"))
    b.set(x + arm, 4, z, mc(p["beam"], axis="x"))
    b.set(x + arm, 3, z, mc("bell", attachment="ceiling", facing="north", powered="false"))
    for i in (-1, 0, 1, 2):
        b.set(x + arm * i, 5, z, mc(cap(p) + "_slab", type="bottom"))


def tall_fir(b, x, z, h, y=1, slim=0.28, start=3):
    """A spruce in tiers, each hanging over the one below it; one can walk under the lowest. Returns the height of its tip."""
    leaf = mc("spruce_leaves", persistent="true", distance=7)
    for i in range(h):
        b.set(x, y + i, z, mc("spruce_log", axis="y"))
    for i in range(start, h + 1):
        left = h - i
        r = 0.6 + left * slim + (left % 3) * 0.6
        n = int(r) + 1
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                if (dx or dz or i >= h) and dx * dx + dz * dz <= r * r + 0.3:
                    b.set(x + dx, y + i, z + dz, leaf)
    b.set(x, y + h + 1, z, leaf)
    return y + h + 1


def stamp(b, part, x, z):
    """Copies another canvas into this one."""
    for (a, y, c), (state, nbt) in part.cells.items():
        b.set(a + x, y, c + z, state, nbt)
    b.mobs += [(a + x, y, c + z, kind, nbt) for (a, y, c, kind, nbt) in part.mobs]
