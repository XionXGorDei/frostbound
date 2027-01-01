#!/usr/bin/env python3
"""Background of the 3D view on the JEI page "Multiblocks" (compat/jei/MultiblockView): a cold night-blue panel that is
lighter behind the machine, so dark blocks (the reactor plates) still stand out. The view draws it stretched.

Usage: python tools/jei_gui.py [repo_dir] -> textures/gui/jei/multiblock_view.png (128x128).
"""
import math
import os
import sys

from PIL import Image

CENTRE, EDGE = (84, 101, 118), (24, 30, 37)
SIZE = 128


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    out = os.path.join(repo, "mods/frost-escalation/src/main/resources/assets/frostescalation/textures/gui/jei/multiblock_view.png")
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            # 0 a little above the middle (where the machine stands), 1 towards the corners; smoothstep between
            t = min(1.0, math.hypot((x + 0.5) / SIZE - 0.5, (y + 0.5) / SIZE - 0.45) / 0.72)
            t = t * t * (3 - 2 * t)
            px[x, y] = tuple(round(c + (e - c) * t) for c, e in zip(CENTRE, EDGE))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out)
    print(out)


if __name__ == "__main__":
    main()
