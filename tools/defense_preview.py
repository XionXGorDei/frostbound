#!/usr/bin/env python3
"""Pictures of the base defence ideas for the ideas board: every model large (hero), scenes in action at night,
turntables as GIF. Models and textures come from defense_models.py, pictures from model_render.py + render_fx.py.
Concept art, not the game.

Usage: python tools/defense_preview.py out_dir [names...]   (hero_*, scene_* -> .png; spin_* -> animated .webp)
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import defense_models as dm  # noqa: E402
import model_render as mr  # noqa: E402
import render_fx as fx  # noqa: E402
from model_render import Scene, translate  # noqa: E402

VANILLA = "minecraft:block/"


def resolver():
    images, models = dm.build()
    jars = [fx.mod_jar(p) for p in ("create-", "ImmersiveEngineering", "Mekanism-")]
    res = fx.JarResolver(images, jars=[j for j in jars if j])
    return res, models


def pivot_matrix(name, yaw=0.0, pitch=0.0, at=(0, 0, 0), parent=None):
    """World matrix for a turning part: yaw about y through the parent's pivot (or its own), then pitch about x
    through its own pivot, then place. yaw = where a part that points north in its model ends up pointing (degrees
    clockwise from north seen from above); positive pitch lifts it."""
    px, py, pz = dm.PIVOTS[name]
    yx, yy, yz = dm.PIVOTS[parent] if parent else (px, py, pz)
    m = translate(*at) @ translate(yx, yy, yz) @ mr.rotate_y(yaw) @ translate(-yx, -yy, -yz)
    if pitch:
        r = np.eye(4)
        r[:3, :3] = mr.rotation_matrix("x", pitch)
        m = m @ translate(px, py, pz) @ r @ translate(-px, -py, -pz)
    return m


# ------------------------------------------------------------------ terrain
def full_block(textures):
    return mr.cube(textures)


SNOW = {"all": VANILLA + "snow"}
STONE_BRICKS = {"all": VANILLA + "stone_bricks"}
COBBLE = {"all": VANILLA + "cobblestone"}
SPRUCE_PLANKS = {"all": VANILLA + "spruce_planks"}
SPRUCE_LOG = {"side": VANILLA + "spruce_log", "end": VANILLA + "spruce_log_top"}
DEEPSLATE_BRICKS = {"all": VANILLA + "deepslate_bricks"}
POLISHED_ANDESITE = {"all": VANILLA + "polished_andesite"}
PACKED_ICE = {"all": VANILLA + "packed_ice"}
GLASS = {"all": VANILLA + "glass"}


def add_blocks(sc, blocks, tint=None):
    """blocks: {(x, y, z): textures dict}; faces between two full blocks are skipped."""
    occupied = set(blocks)
    for (x, y, z), tex in blocks.items():
        m = full_block(tex)
        faces = m["elements"][0]["faces"]
        for face, (dx, dy, dz) in (("north", (0, 0, -1)), ("south", (0, 0, 1)), ("east", (1, 0, 0)),
                                   ("west", (-1, 0, 0)), ("up", (0, 1, 0)), ("down", (0, -1, 0))):
            if (x + dx, y + dy, z + dz) in occupied:
                faces.pop(face, None)
        if faces:
            sc.add(m, translate(x * 16, y * 16, z * 16), tint=tint or (1.0, 1.0, 1.0))


SNOW_TINT = (0.82, 0.86, 0.94)


def snow_layer(sc, x0, z0, x1, z1, y, height=2.0):
    """A thin snow cover over a rectangle of blocks (block coords, inclusive), y = block top in blocks."""
    m = {"textures": {"s": VANILLA + "snow"}, "elements": [{"from": [0, 0, 0], "to": [16, height, 16], "faces": {
        f: {"texture": "#s", "uv": [0, 16 - height, 16, 16] if f not in ("up", "down") else [0, 0, 16, 16]}
        for f in ("north", "south", "east", "west", "up")}}]}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            sc.add(m, translate(x * 16, y * 16, z * 16), tint=SNOW_TINT)


def vanilla(res, name):
    return res.model("minecraft:block/" + name)


SPRUCE_TINT = (0.38, 0.6, 0.38)


def spruce_tree(sc, res, x, z, y=0, height=7, seed=0, snow=True):
    """A vanilla-looking spruce: a log and tiers of leaves narrowing upwards (radius 2, 1, 2, 1, 1, 0 from the
    bottom tier up), snow on the top faces."""
    add_blocks(sc, {(x, y + i, z): SPRUCE_LOG for i in range(height - 1)})
    leaves = {}
    tiers = [2, 1, 2, 1, 2, 1, 1, 0]
    for k, r in enumerate(tiers[-(height - 1):]):
        i = height - len(tiers[-(height - 1):]) + k + 1
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if r == 2 and abs(dx) == 2 and abs(dz) == 2:
                    continue
                if dx == 0 and dz == 0 and i < height - 1:
                    continue
                leaves[(x + dx, y + i, z + dz)] = {"all": VANILLA + "spruce_leaves"}
    leaves[(x, y + height, z)] = {"all": VANILLA + "spruce_leaves"}
    add_blocks(sc, leaves, tint=SPRUCE_TINT)
    if not snow:
        return
    tops = {}
    for (lx, ly, lz) in leaves:
        if (lx, ly + 1, lz) not in leaves:
            tops[(lx, lz, ly)] = True
    m = {"textures": {"s": VANILLA + "snow"}, "elements": [{"from": [0, 0, 0], "to": [16, 2, 16], "faces": {
        f: {"texture": "#s", "uv": [0, 14, 16, 16] if f not in ("up", "down") else [0, 0, 16, 16]}
        for f in ("north", "south", "east", "west", "up")}}]}
    for (lx, lz, ly) in tops:
        sc.add(m, translate(lx * 16, (ly + 1) * 16, lz * 16))


def wall_stage(sc, res, lantern=True, trees=False, width=1, depth=1):
    """The hero stage: the top of a stone brick base wall (3 x 3 blocks, two high) dusted with snow, a lantern on a
    post at one corner for warm light, spruces far behind in the fog."""
    blocks = {}
    for x in range(-width, width + 1):
        for z in range(-depth, depth + 1):
            blocks[(x, -1, z)] = STONE_BRICKS if (x + z) % 3 else COBBLE
            blocks[(x, -2, z)] = STONE_BRICKS
    add_blocks(sc, blocks)
    snow = {(-width, depth), (width, depth), (width, 0)}
    for (x, z) in snow:
        snow_layer(sc, x, z, x, z, 0, height=2)
    if lantern:
        post = {"textures": {"p": VANILLA + "spruce_planks"}, "elements": [{"from": [6, 0, 6], "to": [10, 10, 10],
                "faces": {f: {"texture": "#p"} for f in ("north", "south", "east", "west", "up")}}]}
        lx, lz = -width, -depth
        sc.add(post, translate(lx * 16, 0, lz * 16))
        sc.add(vanilla(res, "lantern"), translate(lx * 16, 10, lz * 16), emissive=True)
        sc.add_light((lx * 16 + 8, 16, lz * 16 + 8), (1.15, 0.72, 0.36), 110)
    if trees:
        for k, (tx, tz, h) in enumerate(((-14, 22, 8), (-7, 26, 9), (1, 24, 7), (7, 21, 8), (13, 27, 9),
                                         (-19, 18, 7), (19, 20, 8), (-2, 31, 9), (10, 33, 8), (-12, 34, 9))):
            spruce_tree(sc, res, tx, tz, y=-4, height=h, seed=k)
        ground = {}
        for x in range(-26, 27):
            for z in range(4, 38):
                ground[(x, -5, z)] = SNOW
        add_blocks(sc, ground)


# ------------------------------------------------------------------ hero pictures
MOON = ((-0.5, 0.7, -0.55), (0.26, 0.31, 0.48))
NIGHT_AMBIENT = (0.17, 0.2, 0.31)


def hero_scene(res, models, parts, yaw=-35, pitch=22, lights=(), zoom=1.0, center=(8, 14, 8), size=(1280, 1040),
               snow=40, fog=(fx.NIGHT_FOG, 0.0045, 140), stage=True, lantern=True, extra=None, props=None,
               stage_size=(1, 1)):
    sc = Scene(res)
    if stage:
        wall_stage(sc, res, lantern=lantern, width=stage_size[0], depth=stage_size[1])
    for name, matrix, kw in parts:
        sc.add(models[name], matrix, **kw)
    if props:
        props(sc)
    sc.set_sun(MOON[0], MOON[1], shadow=3072)
    for pos, col, rad in lights:
        sc.add_light(pos, col, rad)
    post = fx.Post(sky=fx.NIGHT_SKY, fog=fog, ao=0.9, ao_radius=4.0, bloom=0.9, bloom_radius=10, vignette=0.45,
                   stars=90)
    if snow:
        fx.snowfall(post, (-40, -10, -40), (56, 60, 56), snow, size=0.4)
    if extra:
        extra(post)
    w, h = size
    img = sc.render(w, h, yaw=yaw, pitch=pitch, center=center, ambient=NIGHT_AMBIENT, fov=28,
                    distance=150 / zoom, post=post, supersample=2)
    return img


def nailgun_parts(gun_yaw=-70, gun_pitch=8, at=(0, 0, 0)):
    return [("nailgun_base", translate(*at), {}),
            ("nailgun_head", pivot_matrix("nailgun_head", gun_yaw, at=at), {}),
            ("nailgun_gun", pivot_matrix("nailgun_gun", gun_yaw, gun_pitch, at=at, parent="nailgun_head"), {})]


def hero_nailgun(res, models, yaw=32, **kw):
    return hero_scene(res, models, nailgun_parts(), yaw=yaw, zoom=1.7, center=(8, 10, 6), **kw)


def steam_parts(gun_yaw=-65, gun_pitch=6, at=(0, 0, 0)):
    return [("steam_cannon_base", translate(*at), {}),
            ("steam_cannon_head", pivot_matrix("steam_cannon_head", gun_yaw, at=at), {}),
            ("steam_cannon_gun", pivot_matrix("steam_cannon_gun", gun_yaw, gun_pitch, at=at,
                                              parent="steam_cannon_head"), {})]


def part_point(name, local, yaw=0.0, pitch=0.0, at=(0, 0, 0), parent=None):
    """Where a point of a turning part (its model pixels) ends up in the scene."""
    m = pivot_matrix(name, yaw, pitch, at=at, parent=parent)
    return (m @ np.array([*local, 1.0]))[:3]


def steam_wisps(post, start, direction, count, spread=1.5, size=2.5, grow=0.35, seed=1, opacity=0.8):
    """A row of steam puffs leaving `start` along `direction`, growing and fading."""
    rng = np.random.default_rng(seed)
    d = np.array(direction, dtype=np.float64)
    d /= np.linalg.norm(d)
    for k in range(count):
        t = k / max(1, count - 1)
        p = np.array(start) + d * (k * 2.2 * (1 + t)) + rng.normal(0, spread * (0.3 + t), 3)
        post.sprites.append(fx.Sprite(p, size * (1 + grow * k), fx.steam_puff(seed + k),
                                      opacity=opacity * (1 - 0.75 * t)))


def hero_steam_cannon(res, models, yaw=38, **kw):
    gy, gp = -62, 8

    def extra(post):
        valve = part_point("steam_cannon_head", (8, 21, 8), gy)
        steam_wisps(post, valve, (0.1, 1, 0.05), 5, spread=0.5, size=1.4, grow=0.55, seed=4, opacity=0.7)
        mouth = part_point("steam_cannon_gun", (8, 14, -8.5), gy, gp, parent="steam_cannon_head")
        tip = part_point("steam_cannon_gun", (8, 14, -20), gy, gp, parent="steam_cannon_head")
        steam_wisps(post, mouth, tip - mouth, 4, spread=0.4, size=1.6, grow=0.5, seed=9, opacity=0.6)
    return hero_scene(res, models, steam_parts(gy, gp), yaw=yaw, zoom=1.7, center=(8, 10, 6), extra=extra, **kw)


def searchlight_parts(yaw=-60, pitch=12, at=(0, 0, 0)):
    return [("searchlight_base", translate(*at), {}),
            ("searchlight_yoke", pivot_matrix("searchlight_yoke", yaw, at=at), {}),
            ("searchlight_lamp", pivot_matrix("searchlight_lamp", yaw, pitch, at=at, parent="searchlight_yoke"), {}),
            ("searchlight_lens", pivot_matrix("searchlight_lens", yaw, pitch, at=at, parent="searchlight_yoke"),
             {"emissive": True})]


def lamp_ray(yaw, pitch, at=(0, 0, 0)):
    """Apex and direction of the searchlight beam in the scene."""
    apex = part_point("searchlight_lamp", (8, 16, 0), yaw, pitch, at=at, parent="searchlight_yoke")
    tip = part_point("searchlight_lamp", (8, 16, -10), yaw, pitch, at=at, parent="searchlight_yoke")
    d = tip - apex
    return apex, d / np.linalg.norm(d)


def hero_searchlight(res, models, yaw=40, **kw):
    ly, lp = -28, 14
    apex, d = lamp_ray(ly, lp)

    def extra(post):
        post.beam(apex + d * 0.5, d, 8.0, 320, fx.rgb("ffd79a"), strength=1.6)

    lights = [(tuple(apex + d * 6), (1.0, 0.85, 0.6), 50)]
    return hero_scene(res, models, searchlight_parts(ly, lp), yaw=yaw, zoom=1.55, center=(8, 12, 6), extra=extra,
                      lights=lights, fog=(fx.NIGHT_FOG, 0.006, 90), **kw)


def crack_box(stage, faces=("north", "east", "west", "south", "up")):
    """The crack overlay of a damaged wall block, a hair bigger than the block."""
    return {"textures": {"c": dm.ref(f"crack_{stage}")}, "elements": [{"from": [-0.02, -0.02, -0.02],
            "to": [16.02, 16.02, 16.02], "faces": {f: {"texture": "#c", "uv": [0, 0, 16, 16]} for f in faces}}]}


def flat_item(texture, size=10):
    """An item lying on the ground: one flat quad with its sprite (cut out)."""
    return {"textures": {"t": texture}, "elements": [{"from": [0, 0.1, 0], "to": [size, 0.1, size],
            "faces": {"up": {"texture": "#t", "uv": [0, 0, 16, 16]}}}]}


WALL_TYPES = (("wall_palisade", "wall_palisade_top"), ("wall_rubble", "wall_rubble"),
              ("wall_concrete", "wall_concrete"), ("wall_frost_plate", "wall_frost_plate"))


def hero_walls(res, models, yaw=28, **kw):
    """The four wall blocks two high, the lower block of each cracked a stage deeper than the last, snow on top,
    the repair hammer in front."""
    def props(sc):
        for k, (low, top) in enumerate(WALL_TYPES):
            x = (1.5 - k) * 20 - 8
            sc.add(models[low], translate(x, 0, -8))
            sc.add(models[top], translate(x, 16, -8))
            if k < 3:
                sc.add(crack_box(3 - k), translate(x, 0, -8))
                sc.add(crack_box(max(1, 2 - k)), translate(x, 16, -8)) if k == 0 else None
            if top != "wall_palisade_top":
                m = {"textures": {"s": VANILLA + "snow"}, "elements": [{"from": [0, 32, 0], "to": [16, 34, 16],
                     "faces": {f: {"texture": "#s", "uv": [0, 14, 16, 16] if f != "up" else [0, 0, 16, 16]}
                               for f in ("north", "south", "east", "west", "up")}}]}
                sc.add(m, translate(x, 0, -8), tint=SNOW_TINT)
        sc.add(flat_item(dm.ref("repair_hammer"), 11), translate(-12, 0, -24) @ mr.rotate_y(-20, 5, 5))

    return hero_scene(res, models, [], yaw=yaw, zoom=1.15, center=(0, 13, -8), props=props, lantern=True,
                      stage_size=(3, 1), **kw)


def hero_heat_pylon(res, models, yaw=35, **kw):
    parts = [("heat_pylon", None, {}), ("heat_pylon_glow", None, {"emissive": True})]
    lights = [((8, 18, 8), (1.2, 0.62, 0.25), 90), ((8, 30, 8), (0.9, 0.6, 0.3), 50)]
    return hero_scene(res, models, parts, yaw=yaw, zoom=1.25, center=(8, 16, 8), lights=lights, lantern=False, **kw)


def watch_post_parts(needle_yaw=-40, at=(0, 0, 0)):
    tilt = np.eye(4)
    tilt[:3, :3] = mr.rotation_matrix("x", 22.5)
    tilt = translate(8, 11, 8) @ tilt @ translate(-8, -11, -8)
    return [("watch_post", translate(*at), {}),
            ("watch_post_needle", translate(*at) @ tilt @ pivot_matrix("watch_post_needle", needle_yaw), {})]


def hero_watch_post(res, models, yaw=200, **kw):
    return hero_scene(res, models, watch_post_parts(), yaw=yaw, pitch=30, zoom=1.9, center=(8, 9, 8), **kw)


def ballista_parts(yaw=-35, pitch=8, at=(0, 0, 0), bolt=True):
    parts = [("ballista_base", translate(*at), {}),
             ("ballista_mount", pivot_matrix("ballista_mount", yaw, at=at), {}),
             ("ballista_bow", pivot_matrix("ballista_bow", yaw, pitch, at=at, parent="ballista_mount"), {})]
    if bolt:
        parts.append(("ballista_bolt", pivot_matrix("ballista_bolt", yaw, pitch, at=at, parent="ballista_mount"), {}))
    return parts


def hero_ballista(res, models, yaw=30, **kw):
    return hero_scene(res, models, ballista_parts(-38, 8), yaw=yaw, pitch=24, zoom=1.0, center=(8, 16, 8),
                      lights=[((20, 40, -20), (1.0, 0.72, 0.42), 90)], **kw)


def spark_burst(post, at, count, seed=1, spread=4.0, col=(1.0, 0.75, 0.3)):
    rng = np.random.default_rng(seed)
    for _ in range(count):
        p = np.array(at) + rng.normal(0, spread, 3) * np.array([1, 0.6, 1]) + np.array([0, abs(rng.normal(0, 2)), 0])
        post.sprites.append(fx.Sprite(p, rng.uniform(0.35, 0.7), fx.spark(col), additive=True, glow=True))


def casing_cracks(stage):
    return {"textures": {"c": dm.ref(f"crack_{stage}")}, "elements": [{"from": [-0.03, -0.03, -0.03],
            "to": [16.03, 8.03, 16.03], "faces": {f: {"texture": "#c", "uv": [0, 4, 16, 12]}
                                                  for f in ("north", "south", "east", "west")}}]}


def smoke(post, at, count, seed=1, dark=0.35, size=2.0):
    rng = np.random.default_rng(seed)
    for k in range(count):
        p = np.array(at) + np.array([rng.normal(0, 1.2), k * 2.6, rng.normal(0, 1.2)])
        post.sprites.append(fx.Sprite(p, size * (1 + 0.3 * k), fx.steam_puff(seed + k, tint=(dark, dark, dark + 0.03)),
                                      opacity=0.85 * (1 - k / (count + 1))))


def hero_turret_damage(res, models, yaw=20, **kw):
    """Three nailguns on the wall: whole, hit (cracks, a wisp of smoke), broken (barrels down, sparks, smoke)."""
    states = ((-22, 0, 0), (0, 2, 1), (22, 3, 2))

    def props(sc):
        for x, crack, broken in states:
            at = (x, 0, 0)
            pitch = (8, 2, -22)[broken]
            for name, m, kw2 in nailgun_parts(-60 + 15 * broken, pitch, at=at):
                sc.add(models[name], m, **kw2)
            if crack:
                sc.add(casing_cracks(crack), translate(*at))

    def extra(post):
        smoke(post, (8, 24, 8), 4, seed=3, dark=0.45, size=1.6)
        smoke(post, (30, 21, 8), 6, seed=5, dark=0.3, size=2.2)
        spark_burst(post, (30, 16, 4), 26, seed=7, spread=3.0)
        post.sprites.append(fx.Sprite((27, 16, 2), 5, fx.flash(9, core=(1, 0.95, 0.8), edge=(1, 0.5, 0.1)),
                                      additive=True, glow=True, opacity=0.9))

    lights = [((30, 17, 4), (1.0, 0.6, 0.25), 40)]
    return hero_scene(res, models, [], yaw=yaw, pitch=24, zoom=1.05, center=(8, 11, 4), props=props, extra=extra,
                      lights=lights, stage_size=(2, 1), **kw)


def hero_traps(res, models, yaw=25, **kw):
    """The four traps on a patch of the way to the gate: an open bear trap and a sprung one, stakes, the brazier
    grate glowing in the ground, the boiling cauldron on its bracket on the wall."""
    def props(sc):
        sc.add(models["trap_bear"], translate(-20, 0, -10))
        sc.add(models["trap_bear_closed"], translate(-20, 0, 10))
        sc.add(models["trap_stakes"], translate(20, 0, -8))
        sc.add(models["trap_brazier"], translate(0, -16, 0))
        sc.add(models["trap_brazier_glow"], translate(0, -16, 0), emissive=True)
        wall = {}
        for x in range(-2, 3):
            for y in range(0, 2):
                wall[(x, y, 2)] = STONE_BRICKS
        add_blocks(sc, wall)
        sc.add(models["trap_cauldron"], translate(0, 14, 16))

    def extra(post):
        steam_wisps(post, (8, 25, 24), (0.05, 1, -0.1), 6, spread=0.8, size=2.2, grow=0.45, seed=21, opacity=0.75)
        for k in range(14):
            post.sprites.append(fx.Sprite((2 + (k * 37) % 12, 1 + (k % 3), 2 + (k * 53) % 12), 0.5,
                                          fx.spark((1, 0.6, 0.2)), additive=True, glow=True))

    lights = [((8, 2, 8), (1.3, 0.55, 0.2), 60)]

    def stage(sc):
        blocks = {}
        for x in range(-2, 3):
            for z in range(-2, 2):
                if (x, z) != (0, 0):
                    blocks[(x, -1, z)] = COBBLE if (x == 0 or dm._hash(x, z, 5) > 0.75) else SNOW
                blocks[(x, -2, z)] = STONE_BRICKS
        add_blocks(sc, blocks)
        props(sc)

    return hero_scene(res, models, [], yaw=yaw, pitch=30, zoom=1.15, center=(0, 8, 2), props=stage, stage=False,
                      extra=extra, lights=lights + [((-30, 30, -30), (0.8, 0.6, 0.4), 80)], **kw)


PICTURES = {
    "hero_ballista": hero_ballista,
    "hero_turret_damage": hero_turret_damage,
    "hero_traps": hero_traps,
    "hero_walls": hero_walls,
    "hero_heat_pylon": hero_heat_pylon,
    "hero_watch_post": hero_watch_post,
    "hero_searchlight": hero_searchlight,
    "hero_nailgun": hero_nailgun,
    "hero_steam_cannon": hero_steam_cannon,
}


# ------------------------------------------------------------------ scenes in action (Frost Night)
FROST_AMBIENT = (0.24, 0.21, 0.36)
FROST_MOON = ((-0.35, 0.75, 0.55), (0.3, 0.28, 0.5))


def base_wall(sc, x0=-10, x1=10, z=0, height=3, crenel=True, gate=None, kind=STONE_BRICKS):
    """The base wall along x at block z: `height` blocks of stone bricks, merlons on every other block; gate = x
    range left open."""
    blocks = {}
    for x in range(x0, x1 + 1):
        if gate and gate[0] <= x <= gate[1]:
            continue
        for y in range(height):
            blocks[(x, y, z)] = kind if (x + y) % 5 else COBBLE
        if crenel and x % 2 == 0:
            blocks[(x, height, z)] = kind
    add_blocks(sc, blocks)
    snow_layer(sc, x0, z, x1, z, height, height=1.5)


def ground(sc, x0, x1, z0, z1, y=-1, inside_from=None):
    """Snow ground; from block z = inside_from on a trodden cobblestone yard."""
    blocks = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            yard = inside_from is not None and z >= inside_from and dm._hash(x, z, 17) > 0.22
            blocks[(x, y, z)] = COBBLE if yard else SNOW
    add_blocks(sc, blocks, tint=None)


def greenhouse(sc, x0, z0, w=5, d=4, h=3):
    """A small greenhouse of the base: spruce frame, glass walls and roof (the first target of the breakers)."""
    blocks = {}
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            for y in range(h):
                edge_x = x in (x0, x0 + w - 1)
                edge_z = z in (z0, z0 + d - 1)
                if not (edge_x or edge_z):
                    continue
                post = edge_x and edge_z
                blocks[(x, y, z)] = SPRUCE_LOG if post else GLASS
            blocks[(x, h, z)] = GLASS if (x not in (x0, x0 + w - 1) and z not in (z0, z0 + d - 1)) else SPRUCE_PLANKS
    add_blocks(sc, blocks)


def hut(sc, x0, z0, w=5, d=4, h=3):
    blocks = {}
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            for y in range(h):
                if x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1):
                    blocks[(x, y, z)] = SPRUCE_LOG if (x in (x0, x0 + w - 1) and z in (z0, z0 + d - 1)) else SPRUCE_PLANKS
            blocks[(x, h, z)] = SPRUCE_PLANKS
    add_blocks(sc, blocks)
    snow_layer(sc, x0, z0, x0 + w - 1, z0 + d - 1, h + 1, height=2)


def lantern_at(sc, res, x, y, z, light=True):
    sc.add(vanilla(res, "lantern"), translate(x, y, z), emissive=True)
    if light:
        sc.add_light((x + 8, y + 5, z + 8), (1.1, 0.7, 0.35), 90)


def mob_group(sc, spots, seed=0):
    """spots: (kind, x, z, yaw, pose) in model pixels; mobs face +z (south, towards the wall) at yaw 0."""
    for kind, x, z, yaw, pose in spots:
        sc.add_quads(fx.mob(kind, pose, at=(x, 0, z), yaw=yaw))


def far_trees(sc, res, z_from=-32, count=9, seed=3, x_range=(-22, 22)):
    rng = np.random.default_rng(seed)
    for k in range(count):
        tx = int(rng.integers(x_range[0], x_range[1]))
        tz = z_from - int(rng.integers(0, 12))
        spruce_tree(sc, res, tx, tz, y=0, height=int(rng.integers(6, 9)), seed=k)


def tracer(post, a, b, n=40, col=(1.0, 0.85, 0.5), size=0.45):
    a, b = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
    img = fx.spark(col)
    for k in range(n):
        t = k / (n - 1)
        post.sprites.append(fx.Sprite(a + (b - a) * t, size * (0.6 + 0.6 * t), img, additive=True, glow=True,
                                      opacity=0.35 + 0.65 * t))


def siege_scene(res, models, build, extra=None, yaw=-140, pitch=24, center=(0, 40, -20), distance=420, fov=34,
                size=(1280, 720), fog=(fx.FROST_FOG, 0.0042, 140), lights=(), snow=260, frost_night=True):
    sc = Scene(res)
    build(sc)
    moon = FROST_MOON if frost_night else MOON
    sc.set_sun(moon[0], moon[1], shadow=3072)
    for pos, col, rad in lights:
        sc.add_light(pos, col, rad)
    post = fx.Post(sky=fx.FROST_NIGHT_SKY if frost_night else fx.NIGHT_SKY, fog=fog, ao=0.8, ao_radius=5.0,
                   bloom=1.0, bloom_radius=12, vignette=0.5, stars=60 if not frost_night else 25)
    if snow:
        fx.snowfall(post, (-200, 0, -260), (200, 140, 120), snow, size=0.9, seed=11)
    if extra:
        extra(post)
    w, h = size
    return sc.render(w, h, yaw=yaw, pitch=pitch, center=center, ambient=FROST_AMBIENT if frost_night else NIGHT_AMBIENT,
                     fov=fov, distance=distance, post=post, supersample=2)


def zombies_approach(seed=0, n=6, x_range=(-90, 60), z_range=(-200, -70), kinds=("zombie", "zombie", "stray",
                     "skeleton", "husk", "zombie")):
    rng = np.random.default_rng(seed)
    spots = []
    for k in range(n):
        kind = kinds[k % len(kinds)]
        x = float(rng.uniform(*x_range))
        z = float(rng.uniform(*z_range))
        pose = fx.ZOMBIE_WALK if kind in ("zombie", "husk") else (fx.ARCHER if k % 2 else
                                                                   {"right_leg": (20, 0, 0), "left_leg": (-20, 0, 0)})
        spots.append((kind, x, z, float(rng.uniform(-25, 25)), pose))
    return spots


def scene_nailgun(res, models):
    gy, gp = -8, 4
    at = (-8, 48, -8)
    targets = [("zombie", -20, -120, 8, fx.ZOMBIE_WALK), ("zombie", 14, -150, -12, fx.ZOMBIE_WALK),
               ("husk", -52, -170, 20, fx.ZOMBIE_WALK), ("stray", 40, -190, -20, fx.ARCHER),
               ("skeleton", -70, -215, 10, fx.ARCHER), ("zombie", 66, -140, -30, fx.ZOMBIE_WALK)]

    def build(sc):
        ground(sc, -14, 12, -16, 8, inside_from=1)
        base_wall(sc, -12, 10, z=0)
        for name, m, kw in nailgun_parts(gy, gp, at=at):
            sc.add(models[name], m, **kw)
        greenhouse(sc, -9, 3)
        hut(sc, 3, 3)
        lantern_at(sc, res, 24, 48, -8)
        lantern_at(sc, res, -40, 48, -8)
        mob_group(sc, targets)
        far_trees(sc, res, count=10)

    def extra(post):
        muzzle = part_point("nailgun_gun", (8, 16, -9.5), gy, gp, at=at, parent="nailgun_head")
        fwd = part_point("nailgun_gun", (8, 16, -13), gy, gp, at=at, parent="nailgun_head")
        post.sprites.append(fx.Sprite(fwd, 9, fx.flash(11), additive=True, glow=True))
        for k, (kind, x, z, *_rest) in enumerate(targets[:3]):
            hit = np.array([x + 2, 20 + 3 * k, z + 4])
            tracer(post, muzzle, hit, n=18)
            spark_burst(post, hit, 8, seed=30 + k, spread=1.5)

    muzzle = part_point("nailgun_gun", (8, 16, -9.5), gy, gp, at=at, parent="nailgun_head")
    cold = [((x, 22, z), (0.25, 0.45, 0.8), 70) for _, x, z, *_r in targets[:4]]
    return siege_scene(res, models, build, extra, yaw=-160, pitch=16, center=(-2, 46, -60), distance=165, fov=42,
                       lights=[(tuple(muzzle), (1.8, 1.2, 0.55), 130)] + cold)


PICTURES.update({"scene_nailgun": scene_nailgun})


def scene_steam_cannon(res, models):
    """«Кипяток» on the wall sprays a cone of steam over the strays at the foot of the wall; the heat main runs along
    the wall walk into its flange."""
    gy, gp = 0, -12
    at = (-8, 48, -8)
    strays = [("stray", -14, -48, 5, fx.ARCHER), ("stray", 12, -60, -15, {"right_arm": (-60, 0, 0), "left_arm": (-30, 0, 0)}),
              ("zombie", -34, -70, 18, fx.ZOMBIE_WALK), ("stray", 30, -92, -25, fx.ARCHER),
              ("skeleton", -60, -110, 10, fx.ARCHER), ("zombie", 52, -120, -20, fx.ZOMBIE_WALK)]

    def build(sc):
        ground(sc, -14, 12, -16, 8, inside_from=1)
        base_wall(sc, -12, 10, z=0)
        for name, m, kw in steam_parts(gy, gp, at=at):
            sc.add(models[name], m, **kw)
        lantern_at(sc, res, 24, 48, -8)
        lantern_at(sc, res, -40, 48, -8)
        mob_group(sc, strays)
        far_trees(sc, res, count=9, seed=5)

    def extra(post):
        mouth = part_point("steam_cannon_gun", (8, 14, -8.5), gy, gp, at=at, parent="steam_cannon_head")
        tip = part_point("steam_cannon_gun", (8, 14, -30), gy, gp, at=at, parent="steam_cannon_head")
        d = tip - mouth
        d /= np.linalg.norm(d)
        rng = np.random.default_rng(12)
        for k in range(46):
            t = k / 45
            dist = 4 + t * 70
            spread = 1.5 + t * 14
            p = mouth + d * dist + rng.normal(0, spread * 0.45, 3)
            post.sprites.append(fx.Sprite(p, 3 + t * 9, fx.steam_puff(100 + k), opacity=0.85 - 0.5 * t))
        steam_wisps(post, part_point("steam_cannon_head", (8, 21, 8), gy, at=at), (0.1, 1, 0), 5, size=1.6,
                    grow=0.5, seed=4, opacity=0.6)

    return siege_scene(res, models, build, extra, yaw=-72, pitch=14, center=(-12, 34, -36), distance=140, fov=44,
                       lights=[((0, 60, -20), (0.9, 0.75, 0.6), 110), ((-10, 30, -50), (0.6, 0.6, 0.7), 70)])


def aim(part, parent, target, at, local=(8, 16, 0)):
    """Yaw and pitch that point a part (north-facing in its model) from its pivot at a scene point."""
    yaw = pitch = 0.0
    for _ in range(3):
        src = part_point(part, local, yaw, pitch, at=at, parent=parent)
        d = np.array(target, dtype=np.float64) - src
        d /= np.linalg.norm(d)
        yaw = math.degrees(math.atan2(d[0], -d[2]))
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, d[1]))))
    return yaw, pitch


def scene_searchlight(res, models):
    """The searchlight on a wall tower cuts the violet murk of the Frost Night and pins a stray: the beam, the pool
    of light on the snow, the mob lit up."""
    at = (-8, 64, -8)
    ly, lp = aim("searchlight_lamp", "searchlight_yoke", (-52, 18, -146), at)
    mobs = [("stray", -60, -150, 20, fx.ARCHER), ("zombie", -20, -200, 5, fx.ZOMBIE_WALK),
            ("zombie", 30, -180, -10, fx.ZOMBIE_WALK), ("skeleton", 70, -230, -20, fx.ARCHER),
            ("husk", -100, -240, 25, fx.ZOMBIE_WALK)]

    def build(sc):
        ground(sc, -16, 14, -20, 6, inside_from=1)
        base_wall(sc, -14, 12, z=0)
        tower = {}
        for x in range(-1, 1):
            for z in range(-1, 1):
                for y in range(4):
                    tower[(x, y, z)] = STONE_BRICKS
        add_blocks(sc, tower)
        for name, m, kw in searchlight_parts(ly, lp, at=at):
            sc.add(models[name], m, **kw)
        mob_group(sc, mobs)
        far_trees(sc, res, count=10, seed=8)

    apex, d = lamp_ray(ly, lp, at=at)
    target = np.array([-52, 18, -146], dtype=np.float64)

    def extra(post):
        post.beam(apex + d * 0.5, d, 6.5, 420, fx.rgb("ffe2b0"), strength=2.2, slices=140)

    return siege_scene(res, models, build, extra, yaw=-125, pitch=14, center=(-20, 40, -80), distance=250, fov=40,
                       lights=[(tuple(target + np.array([0, 20, 10])), (1.6, 1.3, 0.9), 70),
                               (tuple(apex + d * 8), (0.8, 0.7, 0.5), 50)],
                       fog=(fx.FROST_FOG, 0.0055, 120))


PICTURES.update({"scene_steam_cannon": scene_steam_cannon, "scene_searchlight": scene_searchlight})


def bell_quads(at, swing=0.0):
    """The vanilla bell body (entity model: a 6x7x6 box and an 8x2x8 lip) hanging with its top at `at`."""
    x, y, z = at
    m = translate(x, y, z) @ fx._rot("x", swing, (0, 0, 0))
    q = fx._box_quads((-3, -7, -3), (3, 0, 3), fx.box_uv(0, 0, 6, 7, 6), "minecraft:entity/bell/bell_body", m, (32, 32))
    q += fx._box_quads((-4, -9, -4), (4, -7, 4), fx.box_uv(0, 13, 8, 2, 8), "minecraft:entity/bell/bell_body", m,
                       (32, 32))
    return q


def player_quads(at, yaw=0.0, pose=None):
    """Steve (vanilla player skin on the humanoid boxes) for a sense of scale."""
    q = []
    world = translate(*at) @ fx._rot("y", -yaw, (0, 0, 0))
    pose = pose or {}
    for name, (frm, sz, (u, v), pivot) in fx.HUMANOID.items():
        m = world
        rx, ry, rz = pose.get(name, (0, 0, 0))
        for axis, ang in (("z", rz), ("y", ry), ("x", rx)):
            if ang:
                m = m @ fx._rot(axis, ang, pivot)
        uv = {"right_leg": (0, 16), "left_leg": (16, 48), "right_arm": (40, 16), "left_arm": (32, 48)}.get(name, (u, v))
        q += fx._box_quads(frm, [frm[i] + sz[i] for i in range(3)], fx.box_uv(uv[0], uv[1], *sz),
                           "minecraft:entity/player/wide/steve", m, (64, 64))
    return q


def fence(sc, x0, z0, x1, z1, y):
    """A low rail of spruce (posts and two rails) round a platform edge, block coords, y = block level."""
    tex = {"p": VANILLA + "spruce_planks"}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x not in (x0, x1) and z not in (z0, z1):
                continue
            els = [{"from": [6, 0, 6], "to": [10, 16, 10], "faces": {f: {"texture": "#p"} for f in FACES_ALL}}]
            for (fx0, fz0, fx1, fz1) in ((0, 7, 16, 9),) if z in (z0, z1) else ((7, 0, 9, 16),):
                for ry in (6, 12):
                    els.append({"from": [fx0, ry, fz0], "to": [fx1, ry + 3, fz1],
                                "faces": {f: {"texture": "#p"} for f in FACES_ALL}})
            sc.add({"textures": tex, "elements": els}, translate(x * 16, y * 16, z * 16))


FACES_ALL = ("north", "south", "east", "west", "up", "down")


def watchtower(sc, res, models, x0, z0, height=8, needle=-40):
    """The watchtower multiblock of the idea: four spruce log posts, a plank platform at `height`, a rail, a roof, the
    bell under it and our post block on the platform; a ladder up the south side."""
    posts = {}
    for x in (x0, x0 + 2):
        for z in (z0, z0 + 2):
            for y in range(height + 3):
                posts[(x, y, z)] = SPRUCE_LOG
    for y in (3, 6):
        for k in range(3):
            posts[(x0 + k, y, z0)] = SPRUCE_PLANKS
            posts[(x0 + k, y, z0 + 2)] = SPRUCE_PLANKS
    add_blocks(sc, posts)
    deck = {(x, height, z): SPRUCE_PLANKS for x in range(x0 - 1, x0 + 4) for z in range(z0 - 1, z0 + 4)}
    add_blocks(sc, deck)
    fence(sc, x0 - 1, z0 - 1, x0 + 3, z0 + 3, height + 1)
    roof = {}
    for k, r in enumerate((2, 1, 0)):
        for x in range(x0 + 1 - r, x0 + 2 + r):
            for z in range(z0 + 1 - r, z0 + 2 + r):
                roof[(x, height + 3 + k, z)] = SPRUCE_PLANKS
    add_blocks(sc, roof)
    snow_layer(sc, x0 - 1, z0 - 1, x0 + 3, z0 + 3, height + 4, height=1.5)
    sc.add_quads(bell_quads(((x0 + 1) * 16 + 8, (height + 3) * 16, (z0 + 1) * 16 + 8), swing=18))
    for name, m, kw in watch_post_parts(needle, at=((x0 + 1) * 16, (height + 1) * 16, (z0 - 1) * 16 + 2)):
        sc.add(models[name], m, **kw)
    ladder = vanilla(res, "ladder")
    for y in range(height):
        sc.add(ladder, translate((x0 + 1) * 16, y * 16, (z0 + 3) * 16) @ mr.rotate_y(180, 8, 8))
    lantern_at(sc, res, (x0 + 1) * 16, (height + 1) * 16, (z0 + 3) * 16 - 12)


def hud_arrow(img, angle_deg, secs=30):
    """The watchtower's warning in the HUD: a ring next to the day counter with a red arrow to where the wave
    comes from and a bell with the seconds left (numbers only, no words)."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    cx, cy, r = 70, 64, 34
    d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(12, 14, 28, 170), outline=(160, 180, 220, 200),
              width=2)
    for k in range(8):
        a = math.radians(k * 45)
        x0, y0 = cx + math.sin(a) * (r - 2), cy - math.cos(a) * (r - 2)
        x1, y1 = cx + math.sin(a) * (r + 3), cy - math.cos(a) * (r + 3)
        d.line((x0, y0, x1, y1), fill=(200, 210, 235, 220), width=2)
    a = math.radians(angle_deg)
    tip = (cx + math.sin(a) * (r - 4), cy - math.cos(a) * (r - 4))
    left = (cx + math.sin(a - 2.6) * 12, cy - math.cos(a - 2.6) * 12)
    right = (cx + math.sin(a + 2.6) * 12, cy - math.cos(a + 2.6) * 12)
    d.polygon([tip, left, (cx, cy), right], fill=(235, 70, 60, 255), outline=(255, 190, 170, 255))
    bx, by = cx + r + 24, cy - 14
    d.rounded_rectangle((bx, by, bx + 64, by + 28), radius=6, fill=(12, 14, 28, 170), outline=(160, 180, 220, 200))
    d.polygon([(bx + 10, by + 21), (bx + 14, by + 7), (bx + 22, by + 7), (bx + 26, by + 21)], fill=(240, 200, 90, 255))
    d.ellipse((bx + 15, by + 20, bx + 21, by + 26), fill=(240, 200, 90, 255))
    d.text((bx + 34, by + 7), str(secs), fill=(255, 235, 200, 255))


def boss_bar(img, frac, color=(120, 200, 255), label=None):
    """A boss bar at the top of the picture (the Frost Herald's): a frame and a fill, the vanilla way."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    w, h = 420, 12
    x0, y0 = (W - w) // 2, 34
    d.rectangle((x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), fill=(10, 10, 20, 200))
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(40, 46, 64, 255))
    d.rectangle((x0, y0, x0 + int(w * frac), y0 + h), fill=color + (255,))
    for k in range(1, 20):
        xx = x0 + k * w // 20
        d.line((xx, y0, xx, y0 + h), fill=(0, 0, 0, 60))
    if label:
        tw = d.textlength(label)
        d.text(((W - tw) / 2, y0 - 18), label, fill=(210, 235, 255, 255))


def durability_bar(img, x, y, frac):
    """A Jade-style look at the turret: a small dark panel with a wrench icon and a bar, red when low."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((x - 70, y - 16, x + 70, y + 16), radius=5, fill=(14, 12, 24, 200), outline=(120, 110, 170, 220))
    d.line((x - 60, y + 6, x - 48, y - 6), fill=(200, 200, 210, 255), width=4)
    d.ellipse((x - 52, y - 10, x - 44, y - 2), outline=(200, 200, 210, 255), width=3)
    col = (220, 60, 50) if frac < 0.35 else ((230, 190, 60) if frac < 0.7 else (120, 210, 90))
    d.rectangle((x - 36, y - 5, x + 60, y + 5), fill=(50, 44, 70, 255))
    d.rectangle((x - 36, y - 5, x - 36 + int(96 * frac), y + 5), fill=col + (255,))


def scene_watchtower(res, models):
    """The watchtower at the corner of the base before the wave: the bell swinging, the watchman at the post, the
    HUD arrow to the side the wave will come from, the first mobs far out in the murk."""
    mobs = [(k % 2 and "zombie" or "stray", -170 - 14 * k, -200 - 10 * (k % 3), 35, fx.ZOMBIE_WALK) for k in range(6)]

    def build(sc):
        ground(sc, -16, 14, -18, 10, inside_from=1)
        base_wall(sc, -14, 12, z=0)
        watchtower(sc, res, models, 2, 2, needle=-50)
        hut(sc, -9, 4)
        sc.add_quads(player_quads((48 + 4, 9 * 16, 24 + 8), yaw=-140))
        mob_group(sc, mobs)
        far_trees(sc, res, count=10, seed=9)

    img = siege_scene(res, models, build, None, yaw=-25, pitch=8, center=(44, 100, 40), distance=250, fov=42,
                      frost_night=True, fog=(fx.FROST_FOG, 0.0028, 200),
                      lights=[((56, 150, 56), (1.3, 0.85, 0.45), 120), ((56, 196, 40), (1.0, 0.7, 0.4), 80),
                              ((56, 120, -10), (0.7, 0.6, 0.8), 120)])
    img = img.convert("RGB")
    hud_arrow(img, -55, secs=30)
    return img


def scene_walls(res, models):
    """Outside the base: the breakers of the wave at a wall of mixed sections — the palisade gives first (cracks),
    the rubble holds longer, the frost steel gate hardly notices; the glass of the greenhouse shows behind."""
    def build(sc):
        ground(sc, -14, 12, -14, 8, inside_from=1)
        for k, x in enumerate(range(-10, 11)):
            kind = WALL_TYPES[0] if x < -4 else (WALL_TYPES[1] if x < 1 else (WALL_TYPES[2] if x < 5 else WALL_TYPES[3]))
            low, top = kind
            sc.add(models[low], translate(x * 16, 0, 0))
            sc.add(models[top], translate(x * 16, 16, 0))
            if x in (-8, -7):
                sc.add(crack_box(3), translate(x * 16, 0, 0))
                sc.add(crack_box(2), translate(x * 16, 16, 0))
            if x in (-2, -1):
                sc.add(crack_box(1), translate(x * 16, 0, 0))
        greenhouse(sc, -9, 3)
        mob_group(sc, [("zombie", -118, -14, 0, {"right_arm": (-120, 0, 0), "left_arm": (-60, 0, 0)}),
                       ("husk", -100, -18, -10, {"right_arm": (-70, 0, 0), "left_arm": (-130, 0, 0)}),
                       ("zombie", -40, -40, 10, fx.ZOMBIE_WALK), ("stray", 20, -70, -10, fx.ARCHER),
                       ("zombie", 60, -30, -20, {"right_arm": (-110, 0, 0), "left_arm": (-90, 0, 0)})])
        lantern_at(sc, res, -40, 32, 0)
        lantern_at(sc, res, 56, 32, 0)
        far_trees(sc, res, z_from=-30, count=8, seed=2)

    def extra(post):
        spark_burst(post, (-116, 20, -2), 10, seed=4, spread=2, col=(0.8, 0.75, 0.7))

    return siege_scene(res, models, build, extra, yaw=-25, pitch=14, center=(-40, 20, 0), distance=185, fov=40)


def scene_heat_pylon(res, models):
    """The pylon in the yard by the greenhouse: the ground thawed round it, frost mobs at the edge of its reach
    catch fire, the player stands in the warm."""
    def build(sc):
        blocks = {}
        for x in range(-14, 13):
            for z in range(-14, 10):
                r = math.hypot(x, z - 0)
                blocks[(x, -1, z)] = ({"all": VANILLA + "coarse_dirt"} if r < 4.5 else
                                      ({"all": VANILLA + "podzol_top"} if r < 6 else SNOW))
        add_blocks(sc, blocks)
        sc.add(models["heat_pylon"], translate(-8, 0, -8))
        sc.add(models["heat_pylon_glow"], translate(-8, 0, -8), emissive=True)
        greenhouse(sc, 3, -3)
        base_wall(sc, -14, 12, z=-10)
        sc.add_quads(player_quads((-40, 0, 26), yaw=160))
        mob_group(sc, [("stray", -60, -90, 10, fx.ARCHER), ("stray", 40, -100, -15, fx.ARCHER),
                       ("zombie", -100, -70, 30, fx.ZOMBIE_WALK)])

    def extra(post):
        rng = np.random.default_rng(3)
        for sx, sz in ((-60, -90), (40, -100)):
            for k in range(16):
                p = (sx + rng.normal(0, 3), 6 + rng.uniform(0, 26), sz + rng.normal(0, 3))
                post.sprites.append(fx.Sprite(p, rng.uniform(1.0, 2.2), fx.flash(5, core=(1, 0.9, 0.4),
                                                                                  edge=(1, 0.35, 0.05)),
                                              additive=True, glow=True, opacity=0.8))

    lights = [((0, 20, 0), (1.5, 0.75, 0.3), 160), ((0, 30, 0), (1.0, 0.6, 0.3), 90),
              ((-52, 20, -90), (1.0, 0.5, 0.15), 50), ((48, 20, -100), (1.0, 0.5, 0.15), 50)]
    return siege_scene(res, models, build, extra, yaw=-160, pitch=24, center=(-6, 20, -30), distance=260, fov=40,
                       lights=lights)


def scene_ballista(res, models):
    """The ballista on a tower of the base looses a bolt at the Frost Herald leading the last wave (glowing, its boss
    bar on top)."""
    at = (-8, 64, -8)
    herald = np.array([40, 0, -240], dtype=np.float64)
    by, bp = aim("ballista_bow", "ballista_mount", herald + np.array([0, 30, 0]), at, local=(8, 23, -14))

    def build(sc):
        ground(sc, -16, 14, -22, 6, inside_from=1)
        base_wall(sc, -14, 12, z=0)
        tower = {(x, y, z): STONE_BRICKS for x in range(-1, 2) for z in range(-1, 2) for y in range(4)}
        add_blocks(sc, tower)
        for name, m, kw in ballista_parts(by, bp, at=at, bolt=False):
            sc.add(models[name], m, **kw)
        # the bolt in flight a third of the way there
        start = part_point("ballista_bow", (8, 23, -14), by, bp, at=at, parent="ballista_mount")
        target = herald + np.array([0, 30, 0])
        p = start + (target - start) * 0.35
        m = translate(*p) @ mr.rotate_y(by) @ translate(-8, -23.7, 0)
        sc.add(models["ballista_bolt"], m)
        sc.add_quads(fx.mob("zombie", fx.ZOMBIE_WALK, at=tuple(herald), yaw=-10, scale_=1.35))
        mob_group(sc, [("zombie", 10, -210, 5, fx.ZOMBIE_WALK), ("stray", 80, -220, -20, fx.ARCHER),
                       ("husk", -20, -230, 10, fx.ZOMBIE_WALK)])
        far_trees(sc, res, count=9, seed=6)

    def extra(post):
        start = part_point("ballista_bow", (8, 23, -14), by, bp, at=at, parent="ballista_mount")
        target = herald + np.array([0, 30, 0])
        p = start + (target - start) * 0.35
        tracer(post, start + (target - start) * 0.05, p, n=40, col=(0.9, 0.95, 1.0), size=0.5)
        rng = np.random.default_rng(1)
        for k in range(60):
            q = herald + np.array([rng.normal(0, 9), rng.uniform(0, 44), rng.normal(0, 9)])
            post.sprites.append(fx.Sprite(q, rng.uniform(0.6, 1.4), fx.spark((0.5, 0.85, 1.0)), additive=True,
                                          glow=True, opacity=0.9))

    img = siege_scene(res, models, build, extra, yaw=165, pitch=12, center=(8, 66, -30), distance=120, fov=48,
                      lights=[(tuple(herald + np.array([0, 30, 20])), (0.4, 0.8, 1.4), 90),
                              ((8, 90, 20), (1.0, 0.75, 0.45), 90)])
    img = img.convert("RGB")
    boss_bar(img, 0.62, color=(110, 200, 255))
    return img


def scene_traps(res, models):
    """The gate of the base: the brazier grate glows in the passage and sets the wave alight, a bear trap holds a
    zombie, stakes slow the rest, the cauldron over the gate pours boiling water."""
    def build(sc):
        ground(sc, -12, 12, -14, 8, inside_from=2)
        base_wall(sc, -12, 12, z=0, gate=(-1, 0))
        arch = {(x, 3, 0): STONE_BRICKS for x in range(-2, 2)}
        add_blocks(sc, arch)
        for z in (-1, -2):
            sc.add(models["trap_brazier"], translate(-16, -16, z * 16))
            sc.add(models["trap_brazier_glow"], translate(-16, -16, z * 16), emissive=True)
            sc.add(models["trap_brazier"], translate(0, -16, z * 16))
            sc.add(models["trap_brazier_glow"], translate(0, -16, z * 16), emissive=True)
        sc.add(models["trap_cauldron"], translate(-8, 34, -16))
        sc.add(models["trap_bear_closed"], translate(-40, 0, -64))
        sc.add(models["trap_stakes"], translate(20, 0, -70))
        sc.add(models["trap_stakes"], translate(-70, 0, -60))
        sc.add(models["trap_bear"], translate(40, 0, -40))
        mob_group(sc, [("zombie", -4, -26, 0, fx.ZOMBIE_WALK), ("husk", -14, -46, 10, fx.ZOMBIE_WALK),
                       ("zombie", -32, -60, 5, {"right_arm": (-80, 0, 0), "left_arm": (-100, 0, 0),
                                                "right_leg": (0, 0, 0)}),
                       ("stray", 30, -90, -15, fx.ARCHER)])
        lantern_at(sc, res, -40, 48, -8)
        lantern_at(sc, res, 24, 48, -8)
        far_trees(sc, res, z_from=-30, count=8, seed=12)

    def extra(post):
        rng = np.random.default_rng(8)
        for (mx, mz) in ((-4, -26), (-14, -46)):
            for k in range(14):
                p = (mx + rng.normal(0, 3), 2 + rng.uniform(0, 24), mz + rng.normal(0, 3))
                post.sprites.append(fx.Sprite(p, rng.uniform(1.0, 2.4), fx.flash(5, core=(1, 0.9, 0.4),
                                                                                  edge=(1, 0.35, 0.05)),
                                              additive=True, glow=True, opacity=0.85))
        for k in range(12):
            post.sprites.append(fx.Sprite((-1 + rng.normal(0, 1.2), 44 - k * 3.2, -18 + rng.normal(0, 1)),
                                          1.6 + 0.2 * k, fx.steam_puff(50 + k, tint=(0.8, 0.9, 1.0)), opacity=0.7))
        steam_wisps(post, (0, 46, -8), (0, 1, -0.2), 6, size=2.2, grow=0.4, seed=33, opacity=0.6)

    lights = [((-8, 4, -24), (1.5, 0.6, 0.2), 90), ((-8, 20, -40), (1.0, 0.45, 0.15), 60)]
    return siege_scene(res, models, build, extra, yaw=-25, pitch=20, center=(-8, 14, -26), distance=150, fov=42,
                       lights=lights)


def scene_mobs_hit_turrets(res, models):
    """A turret outside the gate with the wave round it: zombies beat on it, its casing cracks, sparks fly; the
    Jade look shows how much it has left."""
    at = (-8, 0, -56)
    spots = [("zombie", -26, -52, 90, {"right_arm": (-130, 0, 0), "left_arm": (-70, 0, 0)}),
             ("husk", 14, -40, -120, {"right_arm": (-70, 0, 0), "left_arm": (-140, 0, 0)}),
             ("zombie", 10, -76, -40, {"right_arm": (-120, 0, 0), "left_arm": (-100, 0, 0)}),
             ("zombie", -30, -80, 40, fx.ZOMBIE_WALK), ("stray", 50, -120, -20, fx.ARCHER)]

    def build(sc):
        ground(sc, -12, 12, -14, 8, inside_from=2)
        base_wall(sc, -12, 12, z=0)
        ped = {(x, -1, z): STONE_BRICKS for x in range(-1, 1) for z in range(-4, -2)}
        add_blocks(sc, ped)
        for name, m, kw in nailgun_parts(-130, -10, at=at):
            sc.add(models[name], m, **kw)
        sc.add(casing_cracks(3), translate(*at))
        mob_group(sc, spots)
        lantern_at(sc, res, -40, 48, -8)
        far_trees(sc, res, z_from=-30, count=8, seed=14)

    def extra(post):
        spark_burst(post, (-10, 14, -48), 24, seed=9, spread=3)
        spark_burst(post, (6, 16, -60), 14, seed=10, spread=2.5)
        smoke(post, (0, 24, -48), 6, seed=11, dark=0.32, size=2.4)

    img = siege_scene(res, models, build, extra, yaw=-20, pitch=22, center=(0, 14, -56), distance=130, fov=40,
                      lights=[((0, 14, -50), (1.2, 0.7, 0.3), 60), ((0, 40, -100), (0.6, 0.55, 0.8), 90)])
    img = img.convert("RGB")
    durability_bar(img, img.size[0] // 2 + 10, 120, 0.28)
    return img


PICTURES.update({"scene_watchtower": scene_watchtower, "scene_walls": scene_walls,
                 "scene_heat_pylon": scene_heat_pylon, "scene_ballista": scene_ballista,
                 "scene_traps": scene_traps, "scene_mobs_hit_turrets": scene_mobs_hit_turrets})


# ------------------------------------------------------------------ the guardian (GeckoLib model)
import defense_guardian as dg  # noqa: E402

GUARDIAN = {}


def guardian_model():
    if not GUARDIAN:
        m = dg.build()
        m.pack()
        img, glow = dg.paint(m)
        dg.animations(m)
        GUARDIAN.update(model=m, img=img, glow=glow)
    return GUARDIAN["model"]


def _euler(rot):
    rx, ry, rz = rot
    R = np.eye(3)
    for axis, ang in (("x", rx), ("y", ry), ("z", rz)):
        if ang:
            R = mr.rotation_matrix(axis, ang) @ R
    return R


def _molang(expr, t):
    if isinstance(expr, (int, float)):
        return float(expr)
    e = expr.replace("query.anim_time", f"({t})").replace("math.sin(", "_msin(").replace("math.max(", "max(")
    e = e.replace("math.min(", "min(").replace("math.abs(", "abs(")
    return float(eval(e, {"_msin": lambda d: math.sin(math.radians(d)), "max": max, "min": min, "abs": abs}))


def _channel(spec, t):
    if isinstance(spec, dict):
        keys = sorted((float(k), v) for k, v in spec.items())
        if t <= keys[0][0]:
            return [float(x) for x in keys[0][1]]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / (t1 - t0) if t1 > t0 else 0
                return [float(a) + (float(b) - float(a)) * k for a, b in zip(v0, v1)]
        return [float(x) for x in keys[-1][1]]
    return [_molang(v, t) for v in spec]


def guardian_pose(anim, t):
    """{bone: (rotation, position)} of an animation at time t."""
    m = guardian_model()
    a = m.animations[f"animation.guardian.{anim}"]["bones"]
    out = {}
    for bone, ch in a.items():
        rot = _channel(ch["rotation"], t) if "rotation" in ch else None
        pos = _channel(ch["position"], t) if "position" in ch else None
        out[bone] = (rot, pos)
    return out


def guardian_quads(res, at=(0, 0, 0), yaw=0.0, anim=None, t=0.0, scale_=1.0):
    """Quads of the guardian in Blockbench space (faces -Z), posed by an animation, then turned to `yaw` (degrees
    clockwise from north, like pivot_matrix) and placed. Returns (plain quads, glowing quads)."""
    m = guardian_model()
    tex = "frostescalation:entity/guardian"
    res.images[tex] = GUARDIAN["img"]
    res.cache.pop(tex, None)
    pose = guardian_pose(anim, t) if anim else {}
    bones = {b.name: b for b in m.bones}

    def bone_apply(bname, v):
        b = bones[bname]
        rot = list(b.rot or (0, 0, 0))
        pos = [0, 0, 0]
        if bname in pose:
            r, p = pose[bname]
            if r is not None:
                rot = [rot[i] + r[i] for i in range(3)]  # GeckoLib adds keyframes to the rest pose
            if p is not None:
                pos = p
        piv = np.array(b.pivot, dtype=np.float64)
        v = (v - piv) @ _euler(rot).T + piv + np.array(pos)
        return bone_apply(b.parent, v) if b.parent else v

    world = translate(*at) @ mr.rotate_y(yaw) @ mr.scale(scale_)
    plain, glow = [], []
    tw, th = m.tw, m.th
    for b in m.bones:
        for c in b.cubes:
            f = [c.frm[i] - c.inflate for i in range(3)]
            to = [c.to[i] + c.inflate for i in range(3)]
            for face, (x0, y0, w, h) in dg.faces(c).items():
                corners = np.array(mr.FACE_CORNERS[face](f, to), dtype=np.float64)
                if c.rot:
                    piv = np.array(c.piv, dtype=np.float64)
                    corners = (corners - piv) @ _euler(c.rot).T + piv
                corners = bone_apply(b.name, corners)
                h4 = np.hstack([corners, np.ones((4, 1))]) @ world.T
                u0, v0, u1, v1 = x0 * 16 / tw, y0 * 16 / th, (x0 + w) * 16 / tw, (y0 + h) * 16 / th
                if face in ("up", "down"):
                    uv = np.array([(u1, v1), (u0, v1), (u0, v0), (u1, v0)])
                else:
                    uv = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                q = (h4[:, :3], uv, tex, True, -1)
                (glow if c.mat in ("glow", "eyes") else plain).append(q)
    return plain, glow


def add_guardian(sc, res, **kw):
    plain, glow = guardian_quads(res, **kw)
    sc.add_quads(plain)
    sc.add_quads(glow, emissive=True)


def hero_guardian(res, models, yaw=30, **kw):
    def props(sc):
        add_guardian(sc, res, at=(8, 0, 8), yaw=12, anim="idle", t=0.6)

    def extra(post):
        for sx in (-3.5, 3.5):
            steam_wisps(post, (8 + sx, 45, 8 + 9), (0.1, 1, 0.3), 5, size=1.4, grow=0.5, seed=int(sx * 3 + 20),
                        opacity=0.6)

    lights = [((8, 24, -4), (1.2, 0.6, 0.25), 60)]
    return hero_scene(res, models, [], yaw=yaw, pitch=14, zoom=1.05, center=(8, 22, 8), props=props, extra=extra,
                      lights=lights, **kw)


def scene_guardian(res, models):
    """The guardian walks its round along the wall walk at night, a zombie that climbed in goes down under the
    hammer; a radiator by the gate house keeps it warm."""
    def build(sc):
        ground(sc, -14, 12, -12, 10, inside_from=1)
        base_wall(sc, -12, 10, z=0)
        hut(sc, 3, 3)
        add_guardian(sc, res, at=(-24, 0, 40), yaw=-50, anim="attack", t=0.45)
        sc.add_quads(fx.mob("zombie", {"right_arm": (-90, 0, 0), "left_arm": (-100, 0, 0), "head": (20, 0, 0)},
                            at=(-50, 0, 16), yaw=150))
        mob_group(sc, [("zombie", -20, -60, 0, fx.ZOMBIE_WALK), ("stray", 30, -80, -10, fx.ARCHER)])
        lantern_at(sc, res, 24, 48, -8)
        lantern_at(sc, res, -40, 48, -8)
        far_trees(sc, res, count=8, seed=15)

    def extra(post):
        spark_burst(post, (-44, 22, 20), 18, seed=5, spread=2.5)

    return siege_scene(res, models, build, extra, yaw=-105, pitch=14, center=(-34, 24, 26), distance=150, fov=40,
                       lights=[((-24, 24, 30), (1.2, 0.6, 0.25), 70), ((-70, 40, 40), (0.6, 0.55, 0.8), 90)])


PICTURES.update({"hero_guardian": hero_guardian, "scene_guardian": scene_guardian})


# ------------------------------------------------------------------ geothermal well
def heat_pipe_run(sc, points):
    """A copper heat pipe (6 x 6, like the heat main of the furnace branch) along axis-aligned runs between points
    (model pixels), built from pieces no longer than a model element may be."""
    c = dm.UV["steam_copper"]
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        lo = [min(x0, x1) - 3, min(y0, y1) - 3, min(z0, z1) - 3]
        hi = [max(x0, x1) + 3, max(y0, y1) + 3, max(z0, z1) + 3]
        axis = "x" if x0 != x1 else ("y" if y0 != y1 else "z")
        a = "xyz".index(axis)
        length = hi[a] - lo[a]
        n = max(1, int(math.ceil(length / 30)))
        for k in range(n):
            f, t = list(lo), list(hi)
            f[a] = lo[a] + length * k / n
            t[a] = lo[a] + length * (k + 1) / n
            mm = dm.Model(dm.slots(cu="steam_copper"))
            mm.rod([0, 0, 0], [t[i] - f[i] for i in range(3)], axis, "cu", c["pipe"])
            sc.add(mm.json(), translate(*f))


def derrick(sc, models, at=(0, 0, 0), storeys=6, hook_height=40, kelly_turn=20):
    x, y, z = at
    sc.add(models["derrick_floor"], translate(x, y, z))
    for k in range(storeys):
        sc.add(models["derrick_section"], translate(x, y + 7.5 + 16 * k, z))
    top = y + 7.5 + 16 * storeys
    sc.add(models["derrick_crown"], translate(x, top, z))
    sc.add(models["derrick_hook"], translate(x, y + hook_height, z))
    for k in range(int(hook_height // 16) + 1):
        h = min(16, hook_height - 16 * k - 7.5)
        if h <= 0:
            break
        m = mr.rotate_y(kelly_turn, 8, 8)
        sc.add(models["well_kelly"], translate(x, y + 7.5 + 16 * k, z) @ m @ mr.scale(1, h / 16, 1))
    # drilling line from the crown down to the travelling block
    return top


def pipe_rack(sc, at, n=5):
    c = dm.UV["well_steel"]
    x, y, z = at
    for k in range(n):
        mm = dm.Model(dm.slots(st="well_steel"))
        mm.rod([0, 0, 0], [3, 3, 30], "z", "st", c["casing"])
        sc.add(mm.json(), translate(x + k * 3.4, y + (1.6 if k % 2 else 0), z))
    for dz in (3, 24):
        mm = dm.Model(dm.slots(st="well_steel"))
        mm.box((0, 0, 0), (n * 3.4 + 1, 1.5, 2), ("st", c["beam"]))
        sc.add(mm.json(), translate(x - 1, y - 1.5, z + dz))


def hero_well(res, models, **kw):
    """The rig while it drills: the mast over the drill floor, the travelling block on its line, the kelly turning
    in the rotary table, the drawworks and motor at the back, casing pipes on a rack, the mud pit steaming, the
    driller's warm hut."""
    def build(sc):
        blocks = {(x, -1, z): SNOW for x in range(-6, 7) for z in range(-6, 7)}
        add_blocks(sc, blocks)
        derrick(sc, models, at=(0, 0, 0), storeys=6, hook_height=46)
        pipe_rack(sc, (40, 0, -12))
        hut(sc, -5, 2, w=3, d=3, h=2)
        mud = {(x, -1, z): {"all": VANILLA + "mud"} for x in range(-4, -2) for z in range(-4, -2)}
        add_blocks(sc, mud)
        lantern_at(sc, res, -16, 18, -16)
        lantern_at(sc, res, 8, 111, 8)

    def extra(post):
        steam_wisps(post, (-44, 2, -44), (0.1, 1, 0.1), 7, spread=1.5, size=3, grow=0.4, seed=40, opacity=0.6)
        steam_wisps(post, (8, 10, 8), (0.05, 1, 0), 4, spread=0.8, size=2, grow=0.5, seed=41, opacity=0.5)

    sc_lights = [((8, 20, 8), (1.0, 0.7, 0.35), 90), ((8, 110, 8), (1.0, 0.7, 0.35), 70)]
    return siege_scene(res, models, build, extra, yaw=35, pitch=12, center=(8, 50, 8), distance=260, fov=40,
                       size=(1280, 1040), lights=sc_lights, frost_night=False, fog=(fx.NIGHT_FOG, 0.0025, 200),
                       snow=200)


def scene_well_cut(res, models):
    """The well cut open: from the wellhead down through snow, soil, stone and deepslate to the warm rock near the
    bottom of the world; cold water goes down, hot water comes up and goes along the heat main to the radiators of
    a house. Depth shortened (about 1 : 4)."""
    depth = 22
    layers = [(1, SNOW), (3, {"all": VANILLA + "dirt"}), (8, {"all": VANILLA + "stone"}),
              (7, {"all": VANILLA + "deepslate"}), (3, {"all": VANILLA + "magma"})]

    def layer_at(d):
        acc = 0
        for n, tex in layers:
            acc += n
            if d < acc:
                return tex
        return layers[-1][1]

    def build(sc):
        blocks = {}
        for x in range(-10, 11):
            for d in range(depth):
                for z in range(0, 6):
                    if x == 0 and z == 0:
                        continue
                    blocks[(x, -1 - d, z)] = layer_at(d)
        add_blocks(sc, blocks)
        snow_layer(sc, -10, 0, 10, 5, 0, height=2)
        for d in range(depth):
            sc.add(models["casing_cut"], translate(0, -16 * (d + 1), 0))
        sc.add(models["wellhead"], translate(0, 0, 0))
        heat_pipe_run(sc, [(16, 15, 8), (112, 15, 8)])
        hut(sc, 7, 1, w=4, d=4, h=3)

    def extra(post):
        rng = np.random.default_rng(4)
        for k in range(40):
            p = (rng.uniform(-150, 160), -16 * depth + rng.uniform(2, 40), -1)
            post.sprites.append(fx.Sprite(p, rng.uniform(1.5, 3.5), fx.flash(5, core=(1, 0.85, 0.4),
                                                                              edge=(1, 0.4, 0.1)),
                                          additive=True, glow=True, opacity=0.35))
        steam_wisps(post, (8, 22, 8), (0.05, 1, 0), 5, spread=0.6, size=1.8, grow=0.5, seed=7, opacity=0.6)

    lights = [((0, -16 * depth + 24, -20), (1.6, 0.6, 0.2), 160), ((0, 30, -10), (0.8, 0.7, 0.5), 80)]
    img = siege_scene(res, models, build, extra, yaw=-8, pitch=6, center=(30, -150, 0), distance=520, fov=42,
                      size=(1280, 1040), lights=lights, frost_night=False, fog=None, snow=0).convert("RGB")
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(img, "RGBA")
    try:
        font = ImageFont.truetype("segoeui.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    cam = mr.Camera(1280, 1040, -8, 6, (30, -150, 0), fov=42, distance=520)
    for label, yy in (("y 64", 0), ("y 0", -16 * 5), ("y −30", -16 * 13), ("y −55", -16 * 20)):
        x, y, _ = cam.project(np.array([[-162.0, yy, -2.0]]))
        d.line((float(x[0]), float(y[0]), float(x[0]) + 16, float(y[0])), fill=(230, 236, 250, 230), width=2)
        d.text((float(x[0]) + 22, float(y[0]) - 14), label, fill=(230, 236, 250, 255), font=font)
    for (px, col, down) in ((-2.0, (110, 200, 255, 255), True), (18.0, (255, 120, 90, 255), False)):
        x0, y0, _ = cam.project(np.array([[px, -60.0, -2.0]]))
        x1, y1, _ = cam.project(np.array([[px, -300.0, -2.0]]))
        a_, b_ = ((x0, y0), (x1, y1)) if down else ((x1, y1), (x0, y0))
        d.line((float(a_[0][0]), float(a_[1][0]), float(b_[0][0]), float(b_[1][0])), fill=col, width=3)
        tx, ty = float(b_[0][0]), float(b_[1][0])
        s_ = 9 if down else -9
        d.polygon([(tx - 7, ty - s_), (tx + 7, ty - s_), (tx, ty)], fill=col)
    return img


PICTURES.update({"hero_well": hero_well, "scene_well_cut": scene_well_cut})


# ------------------------------------------------------------------ turntables (animated WebP)
def turntable(res, models, parts, frames=24, size=(480, 400), center=(8, 11, 8), distance=110, pitch=20, glow=(),
              lights=(), props=None):
    """Frames of the camera going once round a model on a small snowy stone plinth."""
    out = []
    for k in range(frames):
        sc = Scene(res)
        blocks = {(0, -1, 0): STONE_BRICKS}
        add_blocks(sc, blocks)
        for name, m, kw in parts:
            sc.add(models[name], m, **kw)
        if props:
            props(sc, k)
        sc.set_sun((-0.5, 0.75, -0.45), (0.4, 0.45, 0.62), shadow=1024)
        sc.add_light((40, 30, 40), (0.9, 0.62, 0.32), 90)
        for pos, col, rad in lights:
            sc.add_light(pos, col, rad)
        post = fx.Post(sky=fx.NIGHT_SKY, ao=0.8, ao_radius=3.0, bloom=0.8, bloom_radius=8, vignette=0.3)
        img = sc.render(size[0], size[1], yaw=k * 360 / frames, pitch=pitch, center=center,
                        ambient=(0.3, 0.33, 0.45), fov=30, distance=distance, post=post, supersample=2)
        out.append(img.convert("RGB"))
    return out


def save_webp(frames, path, ms=90):
    frames[0].save(path, format="WEBP", save_all=True, append_images=frames[1:], duration=ms, loop=0, quality=82,
                   method=4)


def spin_nailgun(res, models):
    return turntable(res, models, nailgun_parts(-20, 6), distance=74, center=(8, 10, 5))


def spin_steam_cannon(res, models):
    return turntable(res, models, steam_parts(-20, 6), distance=74, center=(8, 10, 6))


def spin_searchlight(res, models):
    return turntable(res, models, searchlight_parts(0, 12), distance=80, center=(8, 12, 7))


def spin_heat_pylon(res, models):
    return turntable(res, models, [("heat_pylon", None, {}), ("heat_pylon_glow", None, {"emissive": True})],
                     distance=108, center=(8, 15, 8), lights=[((8, 18, 8), (1.2, 0.6, 0.25), 70)])


def spin_guardian_walk(res, models, frames=24):
    out = []
    for k in range(frames):
        t = 1.2 * (k % 12) / 12
        sc = Scene(res)
        add_blocks(sc, {(x, -1, z): SNOW for x in (-1, 0) for z in (-1, 0)})
        add_guardian(sc, res, at=(0, 0, 0), yaw=k * 360 / frames, anim="walk", t=t)
        sc.set_sun((-0.5, 0.75, -0.45), (0.45, 0.5, 0.66), shadow=1024)
        sc.add_light((30, 30, 30), (0.9, 0.62, 0.32), 80)
        post = fx.Post(sky=fx.NIGHT_SKY, ao=0.7, bloom=0.8, bloom_radius=8, vignette=0.3)
        img = sc.render(420, 480, yaw=25, pitch=10, center=(0, 22, 0), ambient=(0.32, 0.35, 0.47), fov=30,
                        distance=118, post=post, supersample=2)
        out.append(img.convert("RGB"))
    return out


SPINS = {"spin_nailgun": spin_nailgun, "spin_steam_cannon": spin_steam_cannon, "spin_searchlight": spin_searchlight,
         "spin_heat_pylon": spin_heat_pylon, "spin_guardian": spin_guardian_walk}


def main():
    out = sys.argv[1]
    names = sys.argv[2:] or list(PICTURES)
    os.makedirs(out, exist_ok=True)
    res, models = resolver()
    for n in names:
        t = time.time()
        if n in SPINS:
            save_webp(SPINS[n](res, models), os.path.join(out, n + ".webp"))
        else:
            img = PICTURES[n](res, models)
            img.convert("RGB").save(os.path.join(out, n + ".png"))
        print(f"{n}: {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
