#!/usr/bin/env python3
"""Sample colours from the concepts for the palette in tokens.json.

For lettering and lines: the mean of the most saturated-and-bright pixels in a small box (the glyph cores, not the
anti-aliased edges or the glow). For backings: the median of the box. Prints hex values and writes
type-match/palette_samples.json.

usage: uv run --with pillow --with numpy python -I sample_palette.py
"""
import json
import pathlib

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
CON = ROOT.parent / "concepts"
IMG = {
    "c1": CON / "concept-1-first-person-anchor.png",
    "c2a": CON / "concept-2a-ocular-hud.png",
    "c2b": CON / "concept-2b-anchor-device.png",
}

# name: (image, (x0, y0, x1, y1), mode)   mode: core = bright glyph core, median = backing, dark = darkest decile
BOXES = {
    "cyan_optional_text": ("c1", (92, 197, 160, 211), "core"),
    "cyan_slots_text": ("c1", (1256, 215, 1352, 231), "core"),
    "cyan_weight_text": ("c1", (1470, 215, 1556, 231), "core"),
    "cyan_lattice_online": ("c1", (1310, 40, 1366, 56), "core"),
    "cyan_tab_label_c1": ("c1", (1012, 172, 1084, 188), "core"),
    "cyan_mission_active_c2a": ("c2a", (66, 141, 216, 158), "core"),
    "cyan_threats_c2a": ("c2a", (68, 242, 192, 258), "core"),
    "cyan_scan_result_c2a": ("c2a", (1374, 84, 1478, 101), "core"),
    "focus_selected_cell_edge": ("c1", (1137, 248, 1252, 254), "core"),
    "focus_inventory_tab": ("c1", (888, 142, 998, 150), "core"),
    "focus_device_glow": ("c1", (880, 615, 960, 640), "core"),
    "dim_separator_mission": ("c1", (130, 186, 290, 190), "core"),
    "dim_cell_border": ("c1", (1260, 312, 1320, 316), "core"),
    "dim_panel_frame": ("c1", (1120, 440, 1530, 446), "core"),
    "white_backpack": ("c1", (1145, 215, 1230, 231), "core"),
    "white_return_city": ("c1", (126, 164, 238, 178), "core"),
    "white_courier_c2a": ("c2a", (1470, 107, 1582, 122), "core"),
    "white_kar7c": ("c1", (1118, 454, 1186, 470), "core"),
    "white_vitals_72": ("c1", (148, 376, 168, 390), "core"),
    "grey_implant_status": ("c1", (1436, 35, 1530, 46), "core"),
    "grey_neural_sync": ("c1", (1436, 15, 1514, 27), "core"),
    "grey_assault_rifle": ("c1", (1198, 456, 1278, 467), "core"),
    "grey_coords": ("c1", (76, 738, 196, 750), "core"),
    "grey_weapon_labels": ("c1", (1405, 482, 1440, 580), "core"),
    "mint_stable": ("c1", (1555, 35, 1615, 47), "core"),
    "mint_locked": ("c1", (1555, 53, 1615, 66), "core"),
    "mint_energy_bar": ("c1", (1360, 801, 1530, 806), "core"),
    "mint_hydration_bar": ("c1", (1360, 835, 1520, 840), "core"),
    "amber_primary": ("c1", (108, 135, 175, 149), "core"),
    "amber_notice_title": ("c1", (1445, 693, 1550, 707), "core"),
    "amber_notice_bar": ("c1", (1446, 741, 1540, 746), "core"),
    "amber_notice_frame": ("c1", (1405, 683, 1650, 688), "core"),
    "amber_inventory_tab_c2b": ("c2b", (760, 37, 860, 53), "core"),
    "amber_primary_c2b": ("c2b", (470, 95, 600, 112), "core"),
    "red_medkit_c1": ("c1", (1410, 262, 1460, 290), "core"),
    "red_medkit_hotbar": ("c1", (694, 868, 726, 890), "core"),
    "teal_backing_mission": ("c1", (80, 210, 300, 222), "median"),
    "teal_backing_inventory": ("c1", (1140, 320, 1540, 330), "median"),
    "teal_backing_weapon": ("c1", (1120, 475, 1380, 485), "median"),
    "teal_backing_cell": ("c1", (1150, 345, 1240, 360), "median"),
    "teal_backing_c2b_panel": ("c2b", (950, 265, 1270, 365), "median"),
    "teal_backing_c2b_side": ("c2b", (470, 300, 590, 310), "median"),
    "scene_behind_mission": ("c1", (330, 160, 380, 260), "median"),
    "scene_sand_bright": ("c1", (420, 600, 560, 680), "median"),
}


def hexs(rgb):
    return "#%02X%02X%02X" % tuple(int(round(c)) for c in rgb)


def main():
    imgs = {k: np.asarray(Image.open(v).convert("RGB")).astype(np.float64) for k, v in IMG.items()}
    out = {}
    for name, (img, (x0, y0, x1, y1), mode) in BOXES.items():
        px = imgs[img][y0:y1, x0:x1].reshape(-1, 3)
        if mode == "median":
            rgb = np.median(px, axis=0)
        else:
            lum = px.max(axis=1)
            k = max(4, len(px) // 12)
            order = np.argsort(lum)
            idx = order[-k:]
            rgb = px[idx].mean(axis=0)
            # "body": the stroke body below the bloomed core (75th-92nd percentile of the brighter half);
            # it carries the hue the eye reads, the core is washed towards white by the concept's glow
            top = order[len(order) // 2:]
            body = top[int(len(top) * 0.5):int(len(top) * 0.84)]
            if len(body) == 0:
                body = top
            rgb_body = px[body].mean(axis=0)
        entry = {"hex": hexs(rgb), "rgb": [round(float(c), 1) for c in rgb], "image": img,
                 "box": [x0, y0, x1, y1], "mode": mode}
        if mode != "median":
            entry["body_hex"] = hexs(rgb_body)
        out[name] = entry
        print("%-28s %s  body %s  %s" % (name, hexs(rgb), entry.get("body_hex", "-------"), mode))
    (ROOT / "type-match" / "palette_samples.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
