"""Building blocks for tools/structures_datagen.py: houses, roofs, furniture, jigsaws. Same template conventions as
ruins_datagen.py (y=0 is the floor in place of the surface block, inside air is explicit, outside is structure void)."""
import math
import re

from ruins_datagen import AIR, NS, Build, autoconnect, mc

TURN = {"north": "west", "west": "north", "south": "east", "east": "south", "up": "up", "down": "down"}
FLIP = {"north": "north", "south": "south", "east": "west", "west": "east", "up": "up", "down": "down"}
SWAP = {"left": "right", "right": "left"}


def F(n):
    return f"{NS}:{n}"


def _remap(state, faces, transpose):
    """Block state after a reflection: facings, log axes, jigsaw orientation, stair corners, door hinges, 16-step rotation."""
    if "[" not in state:
        return state
    name, props = state[:-1].split("[", 1)
    out = []
    for p in props.split(","):
        k, v = p.split("=")
        if k == "facing":
            v = faces[v]
        elif k == "axis" and transpose:
            v = {"x": "z", "z": "x", "y": "y"}[v]
        elif k == "orientation":
            a, c = v.split("_")
            v = f"{faces[a]}_{faces[c]}"
        elif k == "shape" and re.search("left|right", v):
            v = re.sub("left|right", lambda m: SWAP[m.group()], v)
        elif k == "hinge":
            v = SWAP[v]
        elif k == "rotation":
            v = str((12 - int(v)) % 16 if transpose else (16 - int(v)) % 16)
        out.append(f"{k}={v}")
    return f"{name}[{','.join(out)}]"


class House(Build):
    """Build with entities and reflections."""

    def __init__(self, sx, sy, sz, seed):
        super().__init__(sx, sy, sz, seed)
        self.mobs = []

    def mob(self, x, y, z, kind, **nbt):
        self.mobs.append((x, y, z, kind, nbt))

    def entities(self):
        return [{"pos": [x + 0.5, float(y), z + 0.5], "blockPos": [x, y, z],
                 "nbt": {"id": mc(kind), "PersistenceRequired": 1, **nbt}} for (x, y, z, kind, nbt) in self.mobs]

    def turned(self):
        """Swaps x and z: a house built facing east faces south."""
        out = House(self.sz, self.sy, self.sx, 0)
        out.rng = self.rng
        out.cells = {(z, y, x): (_remap(s, TURN, True), n) for (x, y, z), (s, n) in self.cells.items()}
        out.mobs = [(z, y, x, k, n) for (x, y, z, k, n) in self.mobs]
        return out

    def mirrored(self):
        """Swaps east and west."""
        w = self.sx - 1
        out = House(self.sx, self.sy, self.sz, 0)
        out.rng = self.rng
        out.cells = {(w - x, y, z): (_remap(s, FLIP, False), n) for (x, y, z), (s, n) in self.cells.items()}
        out.mobs = [(w - x, y, z, k, n) for (x, y, z, k, n) in self.mobs]
        return out

    def top(self, x, z):
        for y in range(self.sy - 1, -1, -1):
            if self.get(x, y, z) not in (None, AIR):
                return y
        return -1

    def put(self, x, y, z, state, nbt=None):
        """Furniture: only into free inside space."""
        if self.get(x, y, z) == AIR:
            self.set(x, y, z, state, nbt)

    def done(self):
        autoconnect(self)
        return self


# ------------------------------------------------------------------ jigsaws
def jigsaw(b, x, y, z, facing, name, target, pool, final=AIR, joint="aligned", priority=0):
    b.set(x, y, z, mc("jigsaw", orientation=f"{facing}_up"), {
        "id": "minecraft:jigsaw", "name": name, "target": target, "pool": pool, "final_state": final, "joint": joint,
        "placement_priority": priority, "selection_priority": priority})


def middle(b, x, z, final=AIR):
    """SettlementStructure centres the start piece on this one."""
    jigsaw(b, x, 1, z, "north", F("middle"), "minecraft:empty", "minecraft:empty", final)


def entrance(b, x=None):
    """The street side of a house: middle of the last z row."""
    x = b.sx // 2 if x is None else x
    jigsaw(b, x, 1, b.sz - 1, "south", F("building_entrance"), F("lot"), "minecraft:empty")


# ------------------------------------------------------------------ walls and roofs
def log_walls(b, x0, z0, x1, z1, y0, y1, log):
    """Log cabin walls: logs lie along the wall and cross in the corners."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                b.set(x, y, z, mc(log, axis="x"))
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                corner = z in (z0, z1)
                if not corner or y % 2 == 0:
                    b.set(x, y, z, mc(log, axis="z"))


def cabin(b, x0, z0, x1, z1, h, log, floor, foundation="cobblestone"):
    b.fill(x0, 0, z0, x1, 0, z1, mc(floor))
    b.walls(x0, z0, x1, z1, 0, 0, mc(foundation))
    log_walls(b, x0, z0, x1, z1, 1, h, log)
    b.air(x0 + 1, 1, z0 + 1, x1 - 1, h, z1 - 1)


def gable(b, x0, x1, z0, z1, y, wood, fill, overhang=1):
    """Gable roof with its ridge along x. Returns the ridge height."""
    return b.gable_x(x0, x1, z0, z1, y, f"{wood}_stairs", mc(f"{wood}_slab", type="bottom"), mc(fill), overhang)


def hip_ring(b, x0, z0, x1, z1, y, stairs):
    for x in range(x0 + 1, x1):
        b.set(x, y, z0, mc(stairs, facing="south"))
        b.set(x, y, z1, mc(stairs, facing="north"))
    for z in range(z0 + 1, z1):
        b.set(x0, y, z, mc(stairs, facing="east"))
        b.set(x1, y, z, mc(stairs, facing="west"))
    b.set(x0, y, z0, mc(stairs, facing="south", shape="outer_left"))
    b.set(x1, y, z0, mc(stairs, facing="south", shape="outer_right"))
    b.set(x0, y, z1, mc(stairs, facing="north", shape="outer_right"))
    b.set(x1, y, z1, mc(stairs, facing="north", shape="outer_left"))


def hip(b, x0, z0, x1, z1, y, block, stairs, slab, steep=2):
    """Hipped roof; the first `steep` rings rise two blocks each. Returns the height of the top."""
    i = 0
    while x0 + i <= x1 - i and z0 + i <= z1 - i:
        a, c, d, e = x0 + i, z0 + i, x1 - i, z1 - i
        if a == d or c == e:
            b.fill(a, y, c, d, y, e, mc(slab, type="bottom"))
            return y
        if i < steep:
            b.walls(a, c, d, e, y, y, mc(block))
            b.air(a + 1, y, c + 1, d - 1, y, e - 1)
            y += 1
        hip_ring(b, a, c, d, e, y, stairs)
        if d - a > 1 and e - c > 1:
            b.air(a + 1, y, c + 1, d - 1, y, e - 1)
        y += 1
        i += 1
    return y - 1


def spire(b, cx, cz, r, y, block, stairs, tip):
    """A pointed tower cap: rings of two blocks and a stair, then a tip."""
    for i in range(r, 0, -1):
        b.walls(cx - i, cz - i, cx + i, cz + i, y, y, mc(block))
        b.air(cx - i + 1, y, cz - i + 1, cx + i - 1, y, cz + i - 1)
        hip_ring(b, cx - i, cz - i, cx + i, cz + i, y + 1, stairs)
        b.air(cx - i + 1, y + 1, cz - i + 1, cx + i - 1, y + 1, cz + i - 1)
        y += 2
    b.set(cx, y, cz, mc(block))
    b.set(cx, y + 1, cz, mc(tip))
    return y + 1


OUT = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
BACK = {"north": "south", "south": "north", "east": "west", "west": "east"}


def window(b, x, y, z, side, shutters=None, height=1, pane="glass_pane"):
    """A pane in the wall facing `side`; shutters are open trapdoors on either side of it."""
    dx, dz = OUT[side]
    for h in range(height):
        b.set(x, y + h, z, mc(pane))
        if shutters:
            for s in (-1, 1):
                b.set(x + dx + s * abs(dz), y + h, z + dz + s * abs(dx),
                      mc(f"{shutters}_trapdoor", facing=side, half="bottom", open="true"))


def door(b, x, y, z, side, wood, is_open=False, hinge="left"):
    for half, dy in (("lower", 0), ("upper", 1)):
        b.set(x, y + dy, z, mc(f"{wood}_door", facing=BACK[side], half=half, hinge=hinge, open=is_open))


def chimney(b, x, z, y0, above=2, block="bricks", cap="brick_wall"):
    top = max(b.top(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
    for y in range(y0, top + above):
        b.set(x, y, z, mc(block))
    b.set(x, top + above, z, mc(cap))


# ------------------------------------------------------------------ furniture
def chest(b, x, y, z, facing, table, kind="chest"):
    b.set(x, y, z, mc(kind, facing=facing), {"LootTable": F(table)})


def barrel(b, x, y, z, table=None, facing="up"):
    b.set(x, y, z, mc("barrel", facing=facing), {"LootTable": F(table)} if table else None)


def bed(b, x, y, z, head, color):
    """(x, z) is the foot, the head lies one block towards `head`."""
    dx, dz = OUT[head]
    b.set(x, y, z, mc(f"{color}_bed", facing=head, part="foot"))
    b.set(x + dx, y, z + dz, mc(f"{color}_bed", facing=head, part="head"))


def table(b, x, y, z, wood="spruce", on=None):
    b.put(x, y, z, mc(f"{wood}_fence"))
    b.put(x, y + 1, z, mc(on) if on else mc(f"{wood}_pressure_plate"))


def seat(b, x, y, z, back, wood="spruce"):
    b.put(x, y, z, mc(f"{wood}_stairs", facing=back))


def stove(b, x, z, wide=3):
    """Whitewashed Russian stove against the back wall: firebox to the south, a sleeping ledge on top, a brick chimney."""
    for i in range(wide):
        for d in range(2):
            for y in (1, 2):
                b.set(x + i, y, z + d, mc("calcite" if y == 2 or i else "bricks"))
    b.set(x + 1, 1, z + 1, mc("furnace", facing="south"))
    b.set(x, 2, z + 1, mc("smoker", facing="south"))
    for i in range(1, wide):
        b.put(x + i, 3, z, mc("brown_carpet"))
    chimney(b, x, z, 3)


def shelf(b, x0, x1, y, z, facing, wood="spruce", things=("flower_pot", "candle", "decorated_pot", None, None)):
    for x in range(x0, x1 + 1):
        b.put(x, y, z, mc(f"{wood}_trapdoor", facing=facing, half="top", open="false"))
        thing = b.rng.choice(things)
        if thing:
            b.put(x, y + 1, z, mc(thing))


def sign(b, x, y, z, facing, lines, wood="spruce", color="black"):
    lines = (list(lines) + ["", "", "", ""])[:4]
    b.set(x, y, z, mc(f"{wood}_wall_sign", facing=facing), {
        "id": "minecraft:sign", "is_waxed": 1,
        "front_text": {"messages": ['{"text":"%s"}' % line for line in lines], "color": color, "has_glowing_text": 0}})


OMINOUS = [("rhombus", "cyan"), ("stripe_bottom", "light_gray"), ("stripe_center", "gray"), ("border", "light_gray"),
           ("stripe_middle", "black"), ("half_horizontal", "light_gray"), ("circle", "light_gray"), ("border", "black")]


def banner(b, x, y, z, facing=None, rotation=0):
    nbt = {"id": "minecraft:banner", "patterns": [{"pattern": mc(p), "color": c} for p, c in OMINOUS]}
    state = mc("white_wall_banner", facing=facing) if facing else mc("white_banner", rotation=rotation)
    b.set(x, y, z, state, nbt)


# ------------------------------------------------------------------ outdoors
def spike(b, x, y, z, height=1):
    """A stone spike standing up on a block."""
    parts = ["tip"] if height == 1 else ["frustum", "tip"]
    for i, t in enumerate(parts):
        b.set(x, y + i, z, mc("pointed_dripstone", thickness=t, vertical_direction="up", waterlogged="false"))


def dead_tree(b, x, z, h, log="spruce_log", y=1):
    """A bare trunk with a few stubs of branches."""
    for i in range(h):
        b.set(x, y + i, z, mc(log, axis="y"))
    for i in range(2, h):
        if b.chance(0.55):
            dx, dz = OUT[b.pick("north", "south", "east", "west")]
            if b.get(x + dx, y + i, z + dz) in (None, AIR):
                b.set(x + dx, y + i, z + dz, mc(log, axis="x" if dx else "z"))
    b.set(x, y + h, z, mc("spruce_fence"))


def fir(b, x, z, h, y=1, leaves="spruce_leaves"):
    """A dense spruce; the leaves never decay."""
    for i in range(h):
        b.set(x, y + i, z, mc("spruce_log", axis="y"))
    for i in range(2, h + 1):
        r = max((h + 1 - i) * (0.42 if i % 2 == 0 else 0.28), 1.0)
        n = int(math.ceil(r))
        for dx in range(-n, n + 1):
            for dz in range(-n, n + 1):
                if (dx or dz or i >= h) and math.hypot(dx, dz) <= r + 0.2:
                    b.set(x + dx, y + i, z + dz, mc(leaves, persistent="true", distance=7))
    b.set(x, y + h + 1, z, mc(leaves, persistent="true", distance=7))
    return y + h + 1


def woodpile(b, x0, x1, y, z, height, log="spruce_log"):
    """Firewood stacked with its cut ends to the front."""
    for x in range(x0, x1 + 1):
        cut = 1 if x in (x0, x1) and height > 1 and b.chance(0.6) else 0
        for dy in range(height - cut):
            b.set(x, y + dy, z, mc(log, axis="z"))


def sled(b, x, z, wood="spruce", load="barrel"):
    """A cargo sled along z, 3 wide and 5 long."""
    for dz in range(5):
        for dx in (0, 2):
            b.set(x + dx, 1, z + dz, mc(f"{wood}_trapdoor", facing="east" if dx else "west", half="bottom", open="true"))
        b.set(x + 1, 1, z + dz, mc(f"{wood}_slab", type="top"))
    b.set(x + 1, 2, z + 1, mc("hay_block", axis="z") if load == "hay" else mc("barrel", facing="up"))
    b.set(x + 1, 2, z + 3, mc(f"{wood}_fence"))


def ground(b, x0, z0, x1, z1, mix, keep=1.0, y=0):
    """A patch of trodden ground; `keep` below 1 leaves some of the terrain showing."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if b.chance(keep):
                b.set(x, y, z, mc(b.rng.choice(mix)))
