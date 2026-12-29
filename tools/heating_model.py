#!/usr/bin/env python3
"""Models and textures of furnace II (the boiler house) and furnace III (the thaw reactor), formed, per tier.

Usage: python tools/heating_model.py [repo_dir] [--preview out_dir]
Writes textures/block/heating/*.png and models/block/heating/{boiler,reactor}_t{1,2,3}[_glow].json; with --preview
also renders pictures with model_render.py (not the game: no smooth light, no shadows).

Geometry is in pixels of the whole structure (1 block = 16; x and z from its north-west corner, y up from its floor,
the front faces north). Vanilla elements must stay within -16..32, so the boiler is stored at 1/3 and the reactor at
1/4 around an offset; the block entity renderer scales them back (client/heating/MachineRenderer). Glowing parts go
into a separate _glow model drawn full bright while the machine works; the main model has them dark.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heating_lib as C  # noqa: E402
from heating_lib import box, octo, ring  # noqa: E402
import furnace_art as fa  # noqa: E402

FIRE = "frostescalation:block/furnace_firebrick"
BOILER_OFFSET, BOILER_SCALE = (40.0, 48.0, 24.0), 3.0
REACTOR_OFFSET, REACTOR_SCALE = (40.0, 64.0, 40.0), 4.0
WARM = (1.25, 0.62, 0.26)


def textures():
    T = {}
    T["plate1"] = C.tex_plate("boiler_plate_t1", "gunmetal", base=4, wear=1.0, seed=11)
    T["plate2"] = C.tex_plate("boiler_plate_t2", "steel", base=4, wear=0.0, seed=12)
    T["plate3"] = C.tex_lagging("boiler_lagging_t3")
    T["end1"] = C.tex_octagon_end("boiler_end_t1", "gunmetal", 3, door=("iron", 8.5))
    T["end2"] = C.tex_octagon_end("boiler_end_t2", "steel", 3, door=("iron", 8.5))
    T["end3"] = C.tex_octagon_end("boiler_end_t3", "blued_steel", 4, door=("brass", 8.5))
    T["iron_band"] = C.tex_strip("iron_band", "gunmetal", 2)
    T["brass_band"] = C.tex_strip("brass_band", "brass", 4)
    T["soot_col"] = C.tex_column("soot_pipe", "soot", 3)
    T["steel_col"] = C.tex_column("steel_pipe", "gunmetal", 4)
    T["blued_col"] = C.tex_column("blued_pipe", "blued_steel", 4)
    T["copper_col"] = C.tex_column("copper_pipe", "copper", 4, bands=False)
    T["brass_col"] = C.tex_column("brass_pipe", "brass", 4, bands=False)
    T["felt_col"] = C.tex_column("felt_pipe", "felt", 4)
    T["steel_top"] = C.tex_octagon_top("steel_top", "gunmetal", 3)
    T["brass_top"] = C.tex_octagon_top("brass_top", "brass", 4)
    T["blued_top"] = C.tex_octagon_top("blued_top", "blued_steel", 4)
    T["copper_top"] = C.tex_octagon_top("copper_top", "copper", 4)
    T["ledge"] = C.tex_strip("ledge", "iron", 3)
    t = C.NS("gunmetal", 0.6, 3, 1)
    T["door"] = C.put("fire_door", fa.door(t))
    T["door_glow"] = C.put("fire_door_glow", fa.door_glow(t))
    T["gauge"] = C.put("gauge", fa.gauge(t))
    T["wheel"] = C.put("valve_wheel", fa.wheel(C.NS("brass", 0, 4, 2)))
    T["mesh"] = C.tex_mesh("mesh", "gunmetal", 3)
    T["amber_glow"] = C.tex_plasma("amber_glow", "amber", 9)
    T["amber_off"] = C.tex_plasma("amber_off", "soot", 9)
    T["panel"] = C.tex_panel("frost_panel", "frost_steel", 4)
    T["panel_dark"] = C.tex_panel("frost_panel_dark", "blued_steel", 3)
    T["top"] = C.tex_octagon_top("frost_top", "frost_steel", 4)
    T["top_dark"] = C.tex_octagon_top("frost_top_dark", "blued_steel", 3)
    T["coil"] = C.tex_coil("coil", "copper")
    T["coil_glow"] = C.tex_coil("coil_glow", "amber", "fire")
    T["core"] = C.tex_plasma("core", "fire", 5)
    T["core_off"] = C.tex_plasma("core_off", "rust", 5)
    T["cryo_glow"] = C.tex_plasma("cryo_glow", "cryo", 6)
    T["cryo_off"] = C.tex_plasma("cryo_off", "blued_steel", 6)
    T["frost_col"] = C.tex_column("frost_pipe", "frost_steel", 4)
    T["glass"] = C.tex_glass("cryo_glass", "frost_steel", 5)
    T["radiator"] = C.tex_radiator("radiator", "steel", 4)
    T["controller"] = C.tex_controller("climate_controller")
    return T


TEX = textures()
# what a glowing face shows while the machine stands cold
OFF = {TEX["core"]: TEX["core_off"], TEX["cryo_glow"]: TEX["cryo_off"], TEX["amber_glow"]: TEX["amber_off"],
       TEX["coil_glow"]: TEX["coil"], "frostescalation:block/frostlight": "frostescalation:block/frostlight",
       "minecraft:block/copper_bulb_lit": "minecraft:block/copper_bulb"}


class GameSink(C.ModelSink):
    """Glow elements go into the glow model a hair larger, and into the main model with their dark texture."""

    def add(self, model, matrix=None, emissive=False, tint=(1, 1, 1)):
        if not emissive:
            self.main.extend(model["elements"])
            return
        for el in model["elements"]:
            dark = {f: dict(spec, texture=OFF[spec["texture"]]) for f, spec in el["faces"].items() if spec["texture"] in OFF}
            if dark:
                self.main.append(dict(el, faces=dark))
            g = dict(el, shade=False)
            if "rotation" not in el:
                g["from"] = [v - 0.05 for v in el["from"]]
                g["to"] = [v + 0.05 for v in el["to"]]
            self.glow.append(g)


# ------------------------------------------------------------------ furnace II: the boiler house (5 x 3)

def boiler(sc, tier, lit=True):
    """The heart (fire door) in the middle of the front of the firebox, flue at x 48..64 of the middle row."""
    T = TEX
    plate = T[f"plate{tier}"]
    end = T[f"end{tier}"]
    band = T["iron_band"] if tier == 1 else T["brass_band"]
    trim = T["iron_band"] if tier == 1 else T["brass_band"]
    # brick firebox with a steel ledge
    box(sc, (0, 0, 2), (80, 18, 46), FIRE)
    box(sc, (-1, 18, 1), (81, 20, 47), T["ledge"])
    for x0, x1, y0, y1 in ((33, 47, 3, 15), (8, 22, 4, 12), (58, 72, 4, 12)):
        box(sc, (x0, y0, 0.5), (x1, y1, 2), {"north": T["door"], "side": T["ledge"], "up": T["ledge"]},
            faces=("north", "east", "west", "up"), mode="fit")
        box(sc, (x0 + 1, y0 + 1, 0.46), (x1 - 1, y1 - 1, 0.46), T["door_glow"], faces=("north",), mode="fit", emissive=lit)
    # the drum along x, its ends are the heat outlets
    octo(sc, "x", (36, 24), 2, 78, 32, plate, end0=end, end1=end)
    for bx in (12, 40, 66):
        octo(sc, "x", (36, 24), bx, bx + 3, 34, band, seg=3)
    for x0, x1 in ((-0.5, 2), (78, 80.5)):
        box(sc, (x0, 20, 20), (x1, 28, 28), T["copper_col"] if tier == 1 else T["brass_col"], mode="fit")
    # gauges on the front flat (z = 8) and a valve wheel
    for k in range(tier):
        gx = 30 + k * 10
        box(sc, (gx, 38, 6.5), (gx + 8, 46, 8.3), {"north": T["gauge"], "side": trim, "up": trim},
            faces=("north", "east", "west", "up"), mode="fit")
    if tier >= 2:
        box(sc, (16, 32, 6), (24, 40, 8.2), {"north": T["wheel"], "side": T["brass_band"]}, faces=("north", "east", "west"),
            mode="fit")
    if tier == 1:
        octo(sc, "y", (28, 24), 50, 60, 12, T["plate1"], end1=T["steel_top"])
        box(sc, (27, 60, 23), (29, 66, 25), T["steel_col"], mode="fit")
        box(sc, (25, 65, 23.5), (33, 66, 24.5), T["steel_col"], mode="fit")
        chimneys = [(56, 8, 104, T["soot_col"])]
    else:
        drum = "minecraft:block/cut_copper" if tier == 2 else T["plate2"]
        cap = T["copper_top"] if tier == 2 else T["blued_top"]
        octo(sc, "x", (66, 24), 6, 46, 16, drum, end0=cap, end1=cap)
        for rx in (10, 24, 38):
            box(sc, (rx, 50, 22), (rx + 4, 59, 26), T["copper_col"] if tier == 2 else T["brass_col"], mode="fit")
        for bx in (16, 34):
            octo(sc, "x", (66, 24), bx, bx + 2, 18, T["brass_band"], seg=2)
        box(sc, (25, 74, 23), (27, 80, 25), T["brass_col"], mode="fit")
        chimneys = [(56, 10, 112, T["steel_col"])] if tier == 2 else [(56, 8, 112, T["blued_col"]), (68, 7, 104, T["blued_col"])]
    for cx, w, top, tex in chimneys:
        box(sc, (cx - w / 2, 50, 24 - w / 2), (cx + w / 2, top, 24 + w / 2), tex)
        box(sc, (cx - w / 2 - 1, top - 3, 24 - w / 2 - 1), (cx + w / 2 + 1, top, 24 + w / 2 + 1), trim, mode="fit")
        if lit:
            sc.add_light((cx, top + 6, 24), (0.25, 0.18, 0.12), 30)
    if tier == 3:
        # the superheater glows between the firebox and the drum
        box(sc, (8, 20.5, 7.6), (72, 26, 8.6), T["amber_glow"], faces=("north",), mode="fit", emissive=lit)
        for k in range(4):
            box(sc, (8 + k * 16, 20.5, 7), (24 + k * 16, 26, 7.6), T["mesh"], faces=("north", "up"), mode="fit")
    if lit:
        sc.add_light((40, 10, -6), WARM, 60)
        if tier == 3:
            sc.add_light((40, 24, -6), (1.0, 0.55, 0.2), 70)


# ------------------------------------------------------------------ furnace III: the thaw reactor (5 x 5)

def reactor(sc, tier, lit=True):
    """The controller in the middle of the front of the base; the 3x3 tower in the middle: core, ports, glass, coils."""
    T = TEX
    cx = cz = 40
    octo(sc, "y", (cx, cz), 0, 12, 80, "minecraft:block/polished_deepslate", end1=T["top_dark"], across=3, seg=12)
    octo(sc, "y", (cx, cz), 12, 14, 70, T["panel_dark"], end1=T["top_dark"], across=2, seg=2)
    octo(sc, "y", (cx, cz), 14, 32, 50, T["panel"], end1=T["top"], across=2, seg=18)
    # ports of the lower ring: energy west, nitrogen east, the heat outlet at the back
    box(sc, (13.5, 18, 35), (15.6, 28, 45), {"west": "minecraft:block/redstone_block", "side": T["panel_dark"]}, mode="fit")
    box(sc, (64.4, 18, 35), (66.5, 28, 45), {"east": T["cryo_glow"], "side": T["panel_dark"]}, mode="fit")
    box(sc, (35, 18, 64.4), (45, 28, 66.6), {"south": T["brass_top"], "side": T["brass_band"]}, mode="fit")
    # glass with the core
    octo(sc, "y", (cx, cz), 32, 64, 46, T["glass"], across=2)
    octo(sc, "y", (cx, cz), 32, 64, 16 if tier == 1 else 20, T["core"], emissive=lit)
    coils = [(66, 70), (74, 78)] + ([(40, 44), (52, 56)] if tier >= 2 else [])
    for y0, y1 in coils:
        octo(sc, "y", (cx, cz), y0, y1, 52 if y0 >= 64 else 50, T["coil_glow"] if tier == 3 else T["coil"], seg=4, across=2,
             emissive=(tier == 3 and lit))
    octo(sc, "y", (cx, cz), 64, 80, 48, T["panel_dark"], across=2, seg=16)
    octo(sc, "y", (cx, cz), 80, 96, 50, T["panel"], end1=T["top"], across=2)
    # emitter on top
    octo(sc, "y", (cx, cz), 96, 99, 30, T["panel_dark"], end1=T["top_dark"], seg=3)
    box(sc, (cx - 2, 99, cz - 2), (cx + 2, 120, cz + 2), T["frost_col"], mode="fit")
    box(sc, (cx - 3, 120, cz - 3), (cx + 3, 126, cz + 3), "frostescalation:block/frostlight", mode="fit", emissive=lit)
    if tier >= 2:
        ring(sc, 110, 112, cx, cz, 34, 2.5, T["brass_band"])
        ring(sc, 110.2, 111.8, cx, cz, 31, 1.2, T["cryo_glow"], emissive=lit)
    if tier >= 3:
        ring(sc, 130, 132, cx, cz, 26, 2.5, T["brass_band"])
        ring(sc, 130.2, 131.8, cx, cz, 23, 1.2, T["cryo_glow"], emissive=lit)
        box(sc, (cx - 1, 126, cz - 1), (cx + 1, 150, cz + 1), T["cryo_glow"], mode="fit", emissive=lit)
    if lit:
        sc.add_light((cx, 48, cz - 30), (1.3, 0.7, 0.3), 110)
        sc.add_light((cx, 124, cz - 4), (0.5, 0.8, 1.2), 50)
    # corner pylons: posts with lamps on T1, nitrogen tanks on T2 and T3, ice crystals on T3
    for qx, qz in ((8, 8), (72, 8), (72, 72), (8, 72)):
        if tier == 1:
            box(sc, (qx - 5, 12, qz - 5), (qx + 5, 40, qz + 5), "minecraft:block/polished_deepslate")
            box(sc, (qx - 4, 40, qz - 4), (qx + 4, 46, qz + 4), "minecraft:block/copper_bulb_lit", mode="fit", emissive=lit)
        else:
            octo(sc, "y", (qx, qz), 12, 52, 12, "minecraft:block/packed_ice", end1=T["top"], seg=10)
            ring(sc, 22, 24, qx, qz, 13, 1.5, T["brass_band"])
            ring(sc, 40, 42, qx, qz, 13, 1.5, T["brass_band"])
            box(sc, (qx - 1.5, 52, qz - 1.5), (qx + 1.5, 58, qz + 1.5), T["frost_col"], mode="fit")
        mx, mz = (qx + cx) / 2, (qz + cz) / 2
        L = math.hypot(qx - cx, qz - cz) - 24
        box(sc, (mx - L / 2, 24, mz - 1.5), (mx + L / 2, 27, mz + 1.5), T["frost_col"], mode="fit",
            rot=("y", 45 if (qx - cx) * (qz - cz) < 0 else -45, (mx, 24, mz)))
        if tier >= 3:
            for dx, dz, h, lean, ax in ((7, 0, 20, 1, "z"), (0, 7, 14, -1, "x"), (9, 8, 10, 1, "x")):
                sx = qx + dx * (1 if qx < cx else -1)
                sz = qz + dz * (1 if qz < cz else -1)
                tilt = 22.5 * lean
                box(sc, (sx - 2.5, 12, sz - 2.5), (sx + 2.5, 12 + h, sz + 2.5), "minecraft:block/blue_ice", mode="fit",
                    rot=(ax, tilt, (sx, 12, sz)))
                box(sc, (sx - 1.5, 12 + h - 5, sz - 1.5), (sx + 1.5, 12 + h + 3, sz + 1.5), T["cryo_glow"], mode="fit",
                    rot=(ax, tilt, (sx, 12, sz)), emissive=lit)
    # the controller: a console on the base and a screen on its front edge
    box(sc, (cx - 10, 14, 4), (cx + 10, 24, 12), {"north": T["panel"], "up": T["panel_dark"], "side": T["panel_dark"]}, mode="fit")
    box(sc, (cx - 7, 17, 3.9), (cx + 7, 22, 3.9), T["cryo_glow"], faces=("north",), mode="fit", emissive=lit)
    box(sc, (cx - 9, 3, -0.4), (cx + 9, 10, -0.4), T["cryo_glow"], faces=("north",), mode="fit", emissive=lit)


# ------------------------------------------------------------------ writing

def write_models(repo):
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/models/block/heating")
    os.makedirs(out, exist_ok=True)
    stats = {}
    for name, fn, offset, scale, particle in (("boiler", boiler, BOILER_OFFSET, BOILER_SCALE, TEX["plate2"]),
                                              ("reactor", reactor, REACTOR_OFFSET, REACTOR_SCALE, TEX["panel"])):
        for tier in (1, 2, 3):
            sink = GameSink()
            fn(sink, tier, lit=True)
            for suffix, elements in (("", sink.main), ("_glow", sink.glow)):
                model = C.model_json(elements, offset, scale, particle)
                with open(os.path.join(out, f"{name}_t{tier}{suffix}.json"), "w", encoding="utf-8", newline="\n") as fh:
                    json.dump(model, fh, separators=(",", ":"))
                    fh.write("\n")
                stats[f"{name}_t{tier}{suffix}"] = len(elements)
    return stats


def preview(out_dir):
    import furnace_preview as FP
    from model_render import Scene
    os.makedirs(out_dir, exist_ok=True)
    night, bg = (0.36, 0.42, 0.58), (17, 23, 38, 255)
    for name, fn, spacing, depth, center, scale in (("boiler", boiler, 150, 50, (196, 52, 24), 3.15),
                                                    ("reactor", reactor, 128, 80, (170, 58, 40), 3.0)):
        sc = Scene(C.resolver())
        C.ground(sc, -24, spacing * 2 + depth + 24, -24, depth + 24)
        for i, tier in enumerate((1, 2, 3)):
            sub = Scene(sc.resolver)
            fn(sub, tier, lit=True)
            from model_render import translate
            ox = (2 - i) * spacing
            for quads, emissive, tint in sub.items:
                moved = [(q[0] + [ox, 0, 0], q[1], q[2], q[3], q[4]) for q in quads]
                sc.items.append((moved, emissive, tint))
            for lpos, lcol, lrad in sub.lights:
                sc.lights.append((lpos + [ox, 0, 0], lcol, lrad))
        img = sc.render(1300, 600, yaw=-28, pitch=24, scale=scale, center=center, ambient=night, background=bg)
        img = FP.snowfall(FP.bloom(img, sc.last_glow), 7, count=300)
        img.save(os.path.join(out_dir, f"{name}_tiers.png"))


def main():
    args = sys.argv[1:]
    out = None
    if "--preview" in args:
        i = args.index("--preview")
        out = args[i + 1]
        del args[i:i + 2]
    repo = args[0] if args else os.path.dirname(HERE)
    stats = write_models(repo)
    C.save_textures(repo)
    print(stats)
    if out:
        preview(out)


if __name__ == "__main__":
    main()
