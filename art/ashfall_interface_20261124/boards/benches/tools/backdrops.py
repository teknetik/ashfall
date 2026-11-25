#!/usr/bin/env python3
"""Make the board backdrops: real native frames of the game with the OLD interface blurred out.

Every region listed is the old HUD or overlay in that frame (measured by eye on the frame, generous margins). The new
design is drawn over these regions, so the blur only hides the old lettering; nothing in the scene is invented.
Usage: python3 -I backdrops.py
Writes ../backdrops/<name>.png (1920 x 1080) and backdrops.json (source path and regions per backdrop).
"""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "backdrops")
EV = "/home/teknetik/code/ao2/unity/evidence"
WT = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/evidence"

DEV = (1790, 1050, 130, 30)          # "Development Build" stamp
WAY = (24, 1020, 480, 34)            # old bench way-out line
ABANDON = (1584, 1008, 316, 48)      # old pack-it-in control
NOTES_BENCH = (1450, 14, 456, 176)   # old Field Notes at the bench

BACKDROPS = {
    # Brann's bench, whole bench shot, first job, current game (24 Nov, Lattice build), before the pistol is laid down
    "bench_wide": (WT + "/lattice/20261124/bench-r4/tutor-wrapped-1080.png",
                   [(24, 66, 520, 86), (24, 124, 200, 30), (1626, 14, 280, 122), (24, 728, 480, 262),
                    (1004, 504, 472, 132), (792, 1004, 160, 54), (24, 1020, 420, 34), (1586, 1010, 312, 46), DEV]),
    # Brann's bench, the vise shot, seized lower grip screw (s1.screw_b tap), 22 Nov visibility build
    "bench_vise": (EV + "/bench_visibility/20261122/tutor/run/23-s1_screw_b_tap.png",
                   [(24, 66, 512, 62), (24, 126, 135, 32), (764, 62, 392, 60), NOTES_BENCH, WAY, ABANDON, DEV]),
    # Brann's bench, wide shot with the tool roll, housing pin step (s1.pin punch)
    "bench_pin": (EV + "/bench_visibility/20261122/tutor/run/29-s1_pin_punch.png",
                  [(24, 66, 544, 64), (24, 126, 214, 32), NOTES_BENCH, WAY, ABANDON, DEV]),
    # Brann's bench, work mat shot, screwdriver in hand over the upper grip screw (s1.screw_a)
    "bench_work": (EV + "/bench_visibility/20261122/tutor/run/20-s1_screw_a_turn.png",
                   [(24, 66, 536, 64), (24, 126, 186, 32), NOTES_BENCH, WAY, ABANDON, DEV]),
    # Torr's armour bench, the riveting stake, Field Vest job stage v6 (23 Nov art run)
    "vest_rivet": (EV + "/armour_crafting/20261123/art/vest/run/83-vest-v6_rivet_front_strike_1.png",
                   [NOTES_BENCH, WAY, ABANDON, DEV]),
    # Torr's armour bench, the forge shot (vest job), used for the repair bench board
    "vest_forge": (EV + "/armour_crafting/20261123/art/vest/run/vest-shot-forge.png",
                   [NOTES_BENCH, (24, 712, 480, 278), WAY, ABANDON, DEV]),
    # Torr's repair bench (Field Vest plate repair), drilling out the first rivet; Ossa's radio line and Field Notes blurred
    "vest_repair": (EV + "/armour_crafting/20261123/art/rough/run/03-repair-f0_rivets_out_1.png",
                    [(588, 88, 744, 72), NOTES_BENCH, WAY, ABANDON, DEV]),
    # Play view in Repairs at Torr's armour bench, 13:00 (23 Nov art build), old HUD everywhere
    "play_armoury": (EV + "/armour_crafting/20261123/art/armoury/armoury/cam_armoury_bench-1300.png",
                     [(18, 18, 350, 216), (656, 14, 608, 60), (1450, 16, 456, 186), (18, 870, 436, 192),
                      (766, 832, 388, 62), (612, 964, 696, 98), (1540, 1002, 366, 58), DEV]),
    # Play view at Brann's workbench in Salvage (third person), old HUD everywhere
    "play_bench": (EV + "/bench_visibility/20261122/tutor/run/00-at-the-bench.png",
                   [(18, 18, 350, 216), (656, 14, 608, 132), (1450, 16, 456, 234), (18, 870, 436, 192),
                    (766, 832, 388, 62), (612, 964, 696, 98), (1540, 1002, 366, 58), DEV]),
    # The Lattice Jack console at the Meshy ring, 13:00 sun (8 Sep frame: older colonist model, same ring and console)
    "jack_day": (EV + "/grounding/20260908/native-final/ring-interaction.png",
                 [(18, 18, 350, 216), (656, 14, 608, 132), (1450, 16, 456, 182), (18, 870, 436, 192),
                  (766, 832, 388, 62), (612, 964, 696, 98), (1650, 1002, 256, 58), DEV]),
    # The Lattice approach under the shade sail, 20:50 (20 Nov light-budget build)
    "jack_dusk": (EV + "/showcase_phase2/20261120/light_budget/cal2-g1/views-on/cam_ss_lattice_approach-h20.50.png",
                  [(18, 18, 350, 216), (656, 14, 608, 60), (1450, 16, 456, 280), (18, 870, 436, 192),
                   (766, 832, 388, 62), (612, 964, 696, 98), (1540, 1002, 366, 58), DEV]),
}


def blur(src, regions, dst):
    args = ["magick", src]
    for (x, y, w, h) in regions:
        geo = f"{w}x{h}+{x}+{y}"
        # three passes: the old lettering becomes a soft smear of the colours under it
        args += ["-region", geo, "-blur", "0x14", "-blur", "0x14", "-blur", "0x10", "+region"]
    args += ["-resize", "1920x1080!", dst]
    subprocess.run(args, check=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    record = {}
    for name, (src, regions) in BACKDROPS.items():
        dst = os.path.join(OUT, name + ".png")
        blur(src, regions, dst)
        record[name] = {"source": src, "blurred_regions_xywh": regions}
        print("wrote", dst)
    json.dump(record, open(os.path.join(HERE, "backdrops.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
