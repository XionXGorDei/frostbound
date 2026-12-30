#!/usr/bin/env python3
"""Look for z-fighting in the beast models: faces of different cubes lying in one plane and overlapping, which flicker
or show stripes in game. mobkit writes each model's rest pose as a small Blockbench project into the temp folder and
runs the Blockbench skill's checker (find_coplanar_faces.mjs, Node) on it; write() already pulls such faces apart
(fix_overlaps), so this shows what the scripts have and what is left after the fix.

Usage: python check.py [mob ...]        (default: every mob script here)
       BB_COPLANAR=<path to find_coplanar_faces.mjs> to use another copy of the checker
"""
import glob
import importlib
import os
import sys

import mobkit as mk

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    names = sys.argv[1:] or sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "*.py"))
                                   if os.path.basename(p) not in ("mobkit.py", "check.py"))
    if not os.path.exists(mk.CHECKER):
        sys.exit(f"checker not found: {mk.CHECKER} (set BB_COPLANAR)")
    worst = 0
    for name in names:
        model = importlib.import_module(name).m
        before = mk.overlaps(model)
        left = mk.fix_overlaps(model)
        worst = max(worst, len(left or []))
        print(f"{name}: {len(before or [])} overlapping face pairs, {len(left or [])} left after mobkit.fix_overlaps")
        for a, b, faces in (left or [])[:20]:
            print(f"   {a.name} ~ {b.name}: " + ", ".join(f"{f.get('plane')}" for f in faces[:3]))
    return 1 if worst else 0


if __name__ == "__main__":
    sys.exit(main())
