#!/usr/bin/env python3
"""Pixel art for the KubeJS parts (frostbound:*), 16x16 in the same style as the old-world loot of the mod.

Usage: python tools/parts_art.py [assets_dir] [--preview file.png]
Default assets_dir: pack/kubejs/assets. Deterministic.
"""
import os
import sys

from PIL import Image

from settlement_art import ITEM_PAL, ITEMS as LOOT, img, rgb, sprite

PAL = dict(ITEM_PAL)
PAL.update({
    "1": rgb(240, 233, 220), "2": rgb(214, 203, 185), "3": rgb(176, 162, 143), "4": rgb(98, 86, 76),  # felt
    "l": rgb(190, 122, 70), "L": rgb(150, 90, 50), "5": rgb(98, 56, 32),  # leather
    "6": rgb(150, 62, 44), "7": rgb(112, 40, 32), "8": rgb(186, 92, 62),  # dried meat
    "u": rgb(206, 156, 122), "U": rgb(226, 184, 152), "v": rgb(172, 120, 90), "V": rgb(118, 78, 60),  # fire clay
    "i": rgb(196, 228, 244), "I": rgb(238, 250, 255), "j": rgb(134, 182, 214), "J": rgb(84, 130, 172), "z": rgb(38, 62, 96),  # frost steel
    "a": rgb(182, 146, 226), "A": rgb(222, 200, 250),  # amethyst glint
})


def outline(rows, ch):
    """Puts ch on every empty pixel that touches the shape from a side."""
    n = len(rows)
    full = lambda x, y: 0 <= x < n and 0 <= y < n and rows[y][x] != "."
    return ["".join(rows[y][x] if full(x, y) else
                    ch if full(x - 1, y) or full(x + 1, y) or full(x, y - 1) or full(x, y + 1) else "."
                    for x in range(n)) for y in range(n)]


def recolor(rows, mapping):
    return ["".join(mapping.get(ch, ch) for ch in row) for row in rows]


PARTS = {
    "felt": [
        "................",
        "................",
        ".....4444444444.",
        "....411111111234",
        "...4111211121234",
        "..41111111112344",
        ".411211121123424",
        ".444444444444324",
        ".411111111124344",
        ".422222222234424",
        ".444444444444324",
        ".411111111124344",
        ".42222222223444.",
        ".4444444444444..",
        "................",
        "................",
    ],
    "lining": [
        "................",
        "..555555555555..",
        ".5llllllllllll5.",
        ".5l1111211112L5.",
        ".5l1112321122L5.",
        ".5l1123132122L5.",
        ".5l1231113212L5.",
        ".5l2311111322L5.",
        ".5l1231113212L5.",
        ".5l1123132122L5.",
        ".5l1112321122L5.",
        ".5l2222222222L5.",
        ".5lLLLLLLLLLLL5.",
        "..555555555555..",
        "................",
        "................",
    ],
    "pemmican": [
        "................",
        "................",
        "........kkkk....",
        "......kk8868k...",
        "....kk886x867k..",
        "...k88x8686867k.",
        "..k886688x6677k.",
        "..kP68868667x7k.",
        ".kPPPp8666x77k..",
        ".kPppmpp6677k...",
        ".kpppmpppmk.....",
        "..kppmppmMk.....",
        "..kmppmpMk......",
        "...kkmmMk.......",
        ".....kkk........",
        "................",
    ],
    "fireclay": [
        "................",
        "................",
        "................",
        "......VVVVV.....",
        ".....VUUUUuV....",
        "....VUUuuuuvV...",
        "..VVVUuuuuvvVV..",
        ".VUUuVuuuvvVuvV.",
        ".VUuuuVvvvVuuuvV",
        ".VuuuuuVVVuuuvvV",
        ".VuuuvuuuuuuvvvV",
        ".VvuuuuuvuuvvvV.",
        "..VvvuuuuvvvvVV.",
        "...VVVvvvvVVV...",
        "......VVVV......",
        "................",
    ],
    "heating_coil": [
        "................",
        "..kkk...........",
        ".kCcek..........",
        ".kceekoo........",
        "..kkoFFo.oo.....",
        "...oFo.ooFFo....",
        "...oFo.oFo.oo...",
        "....oFooFo.oFo..",
        ".....oFFo.oFFo..",
        "......oo.oFo.o..",
        ".........oFooo..",
        "..........oFFokk",
        "...........ookCc",
        ".............kce",
        ".............kkk",
        "................",
    ],
    "patched_plate": [
        "................",
        "................",
        "...kkkkkkkkkkk..",
        "..kSSSSSSSSSSsk.",
        "..kSTsssssssTtk.",
        "..kSssrRRRsssTk.",
        "..kSsrRddRRsstk.",
        "..kSsRdRRdRsstk.",
        "..kSssRRRRsSStk.",
        "..kSssssssStttk.",
        "..kSsssssSstTtk.",
        "..kSTsssssstTtk.",
        "..ksttttttttttk.",
        "...kkkkkkkkkkk..",
        "................",
        "................",
    ],
    "cleaned_gear": outline(recolor(LOOT["rusty_gear"], {"r": "S", "R": "s", "d": "t", "D": "T"}), "k"),
    "restored_mechanism": [
        "................",
        "......kkk.......",
        "...kkkBBbkkk....",
        "..kBkBbbbnkbk...",
        "..kBbbnnnbbnk...",
        "...kbnkkknbnkk..",
        "..kBbnkSsknbnkk.",
        ".kBbbkSsstkbbnSk",
        ".kBbbksstTkbbnsk",
        ".kbbnkkttknnnkk.",
        "..kkbnnkknnnkStk",
        "...kbbnnnbbnksTk",
        "..kbbknbbnkbnkk.",
        "..kbkSkkkknkk...",
        "...kksTk.kk.....",
        "................",
    ],
    "restored_board": [
        "................",
        "................",
        ".hhhhhhhhhhhhhh.",
        ".hGGGcccGGGGGgh.",
        ".hGkkkGcyyGSSgh.",
        ".hGkSkCgggGsTgh.",
        ".hgcccCGggycccC.",
        ".hgggGgyGggGgCh.",
        ".hGSSGgyGkkkGCh.",
        ".hGsTGgyykSkgCh.",
        ".hgggyyGgkkkccC.",
        ".hGGgyGGGgggggh.",
        ".hhhhhhhhhhhhhh.",
        "..B.B.B.B.B.B...",
        "................",
        "................",
    ],
    "control_unit": [
        "................",
        "..........k.....",
        "..kkkkkkkkTkkk..",
        ".kSSSSSSSSSSSsk.",
        ".kSkkkkkkkksssk.",
        ".kSkhhGhhhksyTk.",
        ".kskhGhGhhksssk.",
        ".kskGhhhGhksxTk.",
        ".kskhhhhhGksssk.",
        ".kskkkkkkkksGTk.",
        ".kssssssssssssk.",
        ".ksbnbnbnbsTTtk.",
        ".ksnbnbnbnsttTk.",
        ".kttttttttttTTk.",
        "..kkkkkkkkkkkk..",
        "................",
    ],
    "frost_dust": [
        "................",
        "...........W....",
        "....I.....WIW...",
        "...........W....",
        "................",
        ".......I........",
        "......IIi...i...",
        ".....IIiij......",
        "..I.IiIiiij.....",
        "....IiiiIiji....",
        "...IIiIiiijjj...",
        "..IiiiiijiijjJ..",
        ".IiIiijiijijjJJ.",
        ".jiijiijijjJjJJ.",
        "..JJjJJjJJJJJJ..",
        "................",
    ],
    "frost_steel": [
        "................",
        "................",
        "................",
        "........zzzzz...",
        ".....zzzIIIWiz..",
        "...zzIIIIIWiijz.",
        "..zIIIIIIIIiijz.",
        ".zIWWWWWWWWzijJz",
        ".zIiiiiiiijzjjJz",
        ".zIiiWiiijjzjJz.",
        "zIiiiiiijjjjzJz.",
        "zIiiijjjjjjJzz..",
        "zijjjjjjJJJJz...",
        "zzzzzzzzzzzzz...",
        "................",
        "................",
    ],
    "ice_lens": [
        "................",
        ".....nnnnnn.....",
        "...nnBBBBBbnn...",
        "..nBBQqqqqQbbn..",
        "..nBQWWqqqqQbn..",
        ".nBQWWqqqqqqQbn.",
        ".nBqWqqqqqaqqbn.",
        ".nBqqqqqqaAaqbn.",
        ".nBqqqqqqqaqqbn.",
        ".nBqqqqqqqqwqbn.",
        ".nbQqqqqqqwwQnn.",
        "..nbQqqqqwwQnn..",
        "..nbbQqqqqQnnn..",
        "...nnbbbbnnnn...",
        ".....nnnnnn.....",
        "................",
    ],
}


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i:i + 2]
    root = args[0] if args else os.path.join("pack", "kubejs", "assets")
    out = os.path.join(root, "frostbound", "textures", "item")
    os.makedirs(out, exist_ok=True)
    pics = []
    for name, rows in PARTS.items():
        bad = [i for i, r in enumerate(rows) if len(r) != 16]
        assert len(rows) == 16 and not bad, (name, len(rows), bad)
        im = img(sprite(rows, PAL))
        im.save(os.path.join(out, name + ".png"))
        pics.append(im)
    if preview:
        cell, cols = 144, 7
        sheet = Image.new("RGBA", (cell * cols, cell * -(-len(pics) // cols)), (92, 92, 98, 255))
        for i, im in enumerate(pics):
            big = im.resize((128, 128), Image.NEAREST)
            sheet.alpha_composite(big, (i % cols * cell + 8, i // cols * cell + 8))
        sheet.save(preview)
    print(f"wrote {len(pics)} textures under {out}")


if __name__ == "__main__":
    main()
