"""Labelled contact sheets of the conversation boards (ImageMagick montage, 3 columns of 1264 x 711 tiles, 3840 wide,
8-bit RGB).

Usage: python3 -I make_sheets.py
"""
import subprocess
from pathlib import Path

AREA = Path(__file__).resolve().parent.parent
PNG, CHECK = AREA / "png", AREA / "check"

SHEET1 = [
    ("c01-short-day", "c01 Lower third, day: short exchange (Linn, again), focus on choice0, voiced"),
    ("c02-long-day", "c02 Lower third, day: the longest line (Ossa, long_arm, 335 chars)"),
    ("c03-replies-dusk", "c03 Lower third, 20:30: three replies, counter + bench tags, pointer hover"),
    ("c04-lease-day", "c04 Housing lease offer (Linn, housing): lease_home tag (home + Container home)"),
    ("c05-lease-refused-day", "c05 Lease refused with 25 cr: shortfall tag + the game's own reason"),
    ("c06-handin-day", "c06 Errand handed in: reward notice; radio line held until close"),
    ("c07-eyeline-standin", "c07 Eye-line LowerThird shot standing in for Centred first person: gift notice"),
    ("c08-capacity-four", "c08 LAYOUT CHECK: four replies (MaxChoices); not a reachable state"),
    ("c09-larger-day", "c09 Larger Text: the longest line"),
    ("c10-longest-reply", "c10 Camera off (Centred): longest reply, unvoiced (Daro)"),
    ("c11-longest-larger", "c11 Camera off, Larger Text: longest reply"),
    ("c12-close-focus-dusk", "c12 20:30: keyboard focus on #close, the last hint (RULES 2.2 brackets)"),
    ("c13-longest-plate-day", "c13 The widest plate: WARDEN OSSA // West Gate watch · Safe range practice"),
    ("c14-longest-plate-larger", "c14 The widest plate at Larger Text"),
    ("c15-real-framing-day", "c15 Real 1:1 conversation framing, 13:00 (legibility worst case)"),
    ("c16-longest-notice-larger", "c16 The longest notice found (lease taken), Larger Text"),
    ("c17-first-person-centred", "c17 First person (Centred) at the real 1:1 framing (Vex)"),
]
SHEET2 = [
    ("d01-speaker-id", "d01 Speaker identification before and after meeting"),
    ("d02-reply-states", "d02 Replies: idle, focus, hover, pressed, refused; tags; the close hint's states"),
    ("d03-redline", "d03 Redline: sizes and positions at 1920 x 1080"),
    ("d04-plate-states", "d04 Name plate: take playing, take finished (no shift), unvoiced, 20:30"),
    ("b01-bark-day", "b01 Bark caption in play, day, quiet Lattice HUD"),
    ("b02-bark-night-offscreen", "b02 Bark, night, speaker off screen left (chevron), longest bark"),
    ("b03-bark-larger-day", "b03 Bark caption, Larger Text, day"),
    ("b04-bark-shared", "b04 The shared #bark-caption: in play and at the bench (RULES 5)"),
    ("check/c01-short-day-720", "1280 x 720 (small-window): c01"),
    ("check/c03-replies-dusk-720", "1280 x 720 (small-window): c03"),
    ("check/c05-lease-refused-day-720", "1280 x 720 (small-window): c05, lease refused"),
    ("check/c07-eyeline-standin-720", "1280 x 720 (small-window): c07"),
    ("check/c12-close-focus-dusk-720", "1280 x 720 (small-window): c12, focus on close"),
    ("check/c17-first-person-centred-720", "1280 x 720 (small-window): c17, first person"),
    ("check/b01-bark-day-720", "1280 x 720 (small-window): b01"),
    ("check/b02-bark-night-offscreen-720", "1280 x 720 (small-window): b02"),
]


def sheet(items, out):
    args = ["magick", "montage"]
    for name, label in items:
        p = (AREA / f"{name}.png") if name.startswith("check/") else (PNG / f"{name}.png")
        args += ["-label", label, str(p)]
    args += ["-tile", "3x", "-geometry", "1264x711+8+8", "-background", "#0b0f10", "-fill", "#d8e4e6",
             "-font", str(AREA.parent.parent / "design" / "fonts" / "SofiaSansSemiCondensed-Medium.ttf"), "-pointsize", "24",
             "-depth", "8", "-define", "png:color-type=2", str(out)]
    subprocess.run(args, check=True)
    print("wrote", out)


sheet(SHEET1, AREA / "sheet-1.png")
sheet(SHEET2, AREA / "sheet-2.png")
