#!/usr/bin/env python3
"""Pictures of the settlement furnace for the concept board and checks (model_render.py, not the game).

Usage: python tools/furnace_model.py --preview out_dir   (renders everything below)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_render import Resolver, Scene, cube, translate  # noqa: E402

NIGHT = (0.30, 0.36, 0.52)
NIGHT_BG = (17, 23, 38, 255)
DAY = (0.95, 0.97, 1.0)
WARM = (1.25, 0.62, 0.26)
FE = "frostescalation:block/"


def assets(repo):
    return os.path.join(repo, "mods/frost-escalation/src/main/resources/assets")


def block(scene, tex, x, y, z, **kw):
    scene.add(cube(tex if isinstance(tex, dict) else {"all": tex}), translate(x * 16, y * 16, z * 16), **kw)


def snow_ground(scene, x0, x1, z0, z1, y=-1, skip=()):
    for x in range(x0, x1):
        for z in range(z0, z1):
            if (x, z) not in skip:
                block(scene, {"up": "minecraft:block/snow", "side": "minecraft:block/snow",
                              "down": "minecraft:block/dirt"}, x, y, z)


def bloom(img, glow, colour=(255, 150, 60), radius=18, strength=0.9):
    """Soft light around the full-bright parts: blur their mask and add it in a warm colour."""
    g = glow.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(g, dtype=np.float32)[..., None] / 255.0 * strength
    base = np.asarray(img.convert("RGB"), dtype=np.float32)
    out = base + a * np.array(colour, dtype=np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def snowfall(img, seed, count=420):
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    for _ in range(count):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.8, 2.2)
        a = int(rng.uniform(110, 230))
        dx, dy = rng.uniform(1.5, 4.0) * 0.6, rng.uniform(1.5, 4.0)
        d.line((x, y, x + dx, y + dy), fill=(235, 242, 255, a), width=max(1, int(r)))
    return img


def furnace(scene, models, tier, origin=(0, 0, 0), lit=True, snow=False):
    import furnace_model
    m = furnace_model.structure_matrix(origin)
    scene.add(models[f"t{tier}"].json(), m)
    if lit:
        scene.add(models[f"t{tier}_glow"].json(), m, emissive=True)
        scene.add_light((origin[0] + 24, origin[1] + 24, origin[2] - 2), WARM, 70)
        scene.add_light((origin[0] + 24, origin[1] + 35, origin[2] - 3), (0.7, 0.4, 0.15), 40)
    if snow:
        scene.add(models["snow"].json(), m)


def render_tiers(res, models, out):
    for lit in (True, False):
        sc = Scene(res)
        snow_ground(sc, -2, 13, -2, 5)
        for i, tier in enumerate((1, 2, 3)):
            # +x runs to the left in this view: T1 goes east so it ends up on the left
            furnace(sc, models, tier, origin=((2 - i) * 64, 0, 0), lit=lit, snow=not lit)
        img = sc.render(1300, 560, yaw=-28, pitch=24, scale=4.4, center=(88, 38, 24),
                        ambient=NIGHT if lit else DAY, background=NIGHT_BG if lit else (196, 212, 228, 255))
        if lit:
            img = snowfall(bloom(img, sc.last_glow), 7, count=380)
        img.save(os.path.join(out, "tiers_night.png" if lit else "tiers_day.png"))


# The pattern the player builds: y layer -> rows from the front (z = 0) to the back, columns west to east.
PATTERN = {
    0: [["casing", "firebrick", "casing"], ["firebrick", "firebrick", "firebrick"], ["casing", "firebrick", "casing"]],
    1: [["casing", "heart", "casing"], ["grate", "firebrick", "grate"], ["casing", "grate", "casing"]],
    2: [["casing", "casing", "casing"], ["casing", "firebrick", "casing"], ["casing", "casing", "casing"]],
    3: [[None, None, None], [None, "flue", None], [None, None, None]],
    4: [[None, None, None], [None, "flue", None], [None, None, None]],
}


def component_model(kind):
    if kind == "firebrick":
        return cube({"all": FE + "furnace_firebrick"})
    if kind == "casing":
        return cube({"side": FE + "furnace_casing", "end": FE + "furnace_casing_top"})
    if kind == "grate":
        return cube({"side": FE + "furnace_grate", "end": FE + "furnace_casing_top"})
    if kind == "heart":
        return cube({"north": FE + "furnace_heart_front", "side": FE + "furnace_casing",
                     "end": FE + "furnace_casing_top"})
    if kind == "flue":
        faces = {f: {"texture": FE + "furnace_flue_side", "uv": [4, 0, 12, 16]}
                 for f in ("north", "south", "east", "west")}
        faces["up"] = {"texture": FE + "furnace_flue_top", "uv": [4, 4, 12, 12]}
        return {"elements": [{"from": [4, 0, 4], "to": [12, 16, 12], "faces": faces}]}
    raise KeyError(kind)


def pattern_blocks(skip=(), spread=0.0):
    for y, rows in PATTERN.items():
        for z, row in enumerate(rows):
            for x, kind in enumerate(row):
                if kind and (x, y, z) not in skip:
                    yield kind, x, y, z, translate(x * 16, y * (16 + spread), z * 16)


def render_assembly(res, models, out):
    cam = dict(yaw=-35, pitch=26, scale=5.2, center=(24, 40, 24), ambient=DAY, background=(0, 0, 0, 0))
    # 1. the layers apart
    sc = Scene(res)
    for kind, x, y, z, m in pattern_blocks(spread=9):
        sc.add(component_model(kind), m)
    sc.render(420, 560, **{**cam, "center": (24, 52, 24), "scale": 4.6}).save(os.path.join(out, "assembly_layers.png"))
    # 2. built with three blocks missing: the ghosts the heart shows
    missing = {(2, 1, 1), (0, 2, 2), (1, 4, 1)}
    sc = Scene(res)
    snow_ground(sc, -1, 4, -1, 4)
    for kind, x, y, z, m in pattern_blocks(skip=missing):
        sc.add(component_model(kind), m)
    base = sc.render(420, 560, **cam)
    gs = Scene(res)
    for kind, x, y, z, m in pattern_blocks():
        if (x, y, z) in missing:
            gs.add(component_model(kind), m)
    g = np.asarray(gs.render(420, 560, **cam), dtype=np.float32)
    tint = g.copy()
    tint[..., :3] = tint[..., :3] * 0.45 + np.array([120, 190, 255]) * 0.55
    tint[..., 3] = g[..., 3] * 0.55
    Image.alpha_composite(base, Image.fromarray(tint.astype(np.uint8), "RGBA")).save(
        os.path.join(out, "assembly_ghost.png"))
    # 3. formed
    sc = Scene(res)
    snow_ground(sc, -1, 4, -1, 4)
    furnace(sc, models, 1, lit=True)
    sc.render(420, 560, **cam).save(os.path.join(out, "assembly_formed.png"))


def render_hero(res, models, out):
    """Night: a log cabin cut open, the furnace burning inside, the door open, snow outside."""
    sc = Scene(res)
    sp = "minecraft:block/spruce_planks"
    log = {"side": "minecraft:block/spruce_log", "end": "minecraft:block/spruce_log_top"}
    floor = "minecraft:block/stone_bricks"
    snow_ground(sc, -9, 12, -8, 12)
    for x in range(-3, 6):
        for z in range(-3, 7):
            block(sc, floor, x, -1, z)
    # back wall (south, z = 6) and the east wall (x = 5) stand; the front and the west wall are cut down
    for y in range(0, 5):
        for x in range(-3, 6):
            block(sc, "minecraft:block/glass" if y == 2 and x in (0, 1, 2) else (log if x in (-3, 5) else sp), x, y, 6)
        for z in range(-3, 6):
            if y in (0, 1) and z == 1:
                continue  # an open door: the cold comes in here
            block(sc, log if z in (-3, 6) else sp, 5, y, z)
    for x in range(-3, 6):
        block(sc, log, x, 0, -3)
    for z in range(-3, 6):
        block(sc, log, -3, 0, z)
    furnace(sc, models, 1, origin=(0, 0, 0), lit=True)
    sc.add_light((36, 30, 36), (1.1, 0.55, 0.22), 190)
    img = sc.render(960, 540, yaw=-40, pitch=27, scale=3.6, center=(30, 30, 40), ambient=NIGHT,
                    background=NIGHT_BG)
    img = bloom(img, sc.last_glow, radius=22).convert("RGBA")
    # at the open door: warm air streams out under the lintel, cold air slides in along the floor
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(3)
    door_x, door_z = 5 * 16, 1.5 * 16
    for k in range(22):
        px, py, _ = sc.project((door_x - 22 + k * 1.1, 27 + rng.uniform(-2, 3), door_z + rng.uniform(-6, 6)))
        r = 2.0 + k * 0.18
        d.ellipse((px - r, py - r, px + r, py + r), fill=(250, 238, 222, int(60 + k * 4)))
    for k in range(16):
        px, py, _ = sc.project((door_x - k * 2.6, 2.5 + rng.uniform(-1.5, 1.5), door_z + rng.uniform(-6, 6)))
        d.line((px, py, px + 10, py - 3), fill=(170, 214, 255, int(200 - k * 11)), width=2)
    snowfall(img.convert("RGB"), 11, count=520).save(os.path.join(out, "hero.png"))


def render_all(repo, models, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    res = Resolver(assets(repo))
    for tier in (1, 2, 3):
        for yaw, tag in ((-35, "nw"), (35, "ne"), (145, "se")):
            sc = Scene(res)
            snow_ground(sc, -1, 4, -1, 4)
            furnace(sc, models, tier, lit=True)
            img = sc.render(700, 800, yaw=yaw, pitch=28, scale=6.5, center=(24, 36, 24),
                            background=(28, 34, 48, 255))
            img.save(os.path.join(out_dir, f"t{tier}_{tag}.png"))
    render_tiers(res, models, out_dir)
    render_assembly(res, models, out_dir)
    render_hero(res, models, out_dir)
