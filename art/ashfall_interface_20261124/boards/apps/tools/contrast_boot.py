"""Contrast of the first start's lettering against the brightest pixel under each line (WCAG ratio, sRGB, board alphas):
reads the backdrop-only renders (png/check/check-boot-*-bg-*.png: the same board with the lettering hidden, scrim and
vignette in place) and writes png/check/boot-contrast.txt. The text halo is not counted (a conservative reading)."""
import subprocess

P = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/png/check/"
HEX = {"white": "#EEF2EC", "white-dim": "#C8DCDF", "amber-text": "#F4CF8E", "cyan-bright": "#CFFBFF", "mint": "#6CD9BF"}


def lum(r, g, b):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def hexlum(h):
    return lum(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def brightest(img, x, y, w, h):
    out = subprocess.run(["magick", img, "-crop", "%dx%d+%d+%d" % (w, h, x, y), "+repage", "-depth", "8", "txt:-"], capture_output=True, text=True).stdout
    best, bp = 0, None
    for ln in out.splitlines()[1:]:
        rgb = ln.split("(")[1].split(")")[0].split(",")[:3]
        r, g, b = [float(v) for v in rgb]
        L = lum(r, g, b)
        if L > best:
            best, bp = L, (int(r), int(g), int(b))
    return best, bp


# (label, tone, box x, y, w, h) at normal text: rows 34 high from y 446, text from x 1274; module lines 26 high from 662;
# the skip row at 730
ROWS = [("OPTICAL INTERFACE DETECTED", "white", 1274, 452, 250, 22), ("NEURAL LINK: DEGRADED", "amber-text", 1274, 486, 200, 22),
        ("EXTERNAL PROCESSOR: SEARCHING", "amber-text", 1274, 520, 280, 22), ("LATTICE INTERFACE DETECTED", "white", 1274, 554, 240, 22),
        ("LINKING...", "cyan-bright", 1274, 588, 90, 22), ("LATTICE ONLINE", "mint", 1274, 622, 130, 22),
        ("CARTOGRAPHY · MODULE NOT INSTALLED", "white-dim", 1272, 667, 255, 17), ("THREAT ANALYSIS · MODULE NOT INSTALLED", "white-dim", 1272, 693, 275, 17),
        ("Any key (cap glyph)", "white", 1244, 731, 54, 20), ("Skip", "white", 1305, 731, 32, 20)]
lines = []
for img, name in (("check-boot-2-bg-1700.png", "17:00 spawn (a7, patched)"), ("check-boot-2-bg-1300.png", "13:00 first person, Lattice Jack court")):
    lines.append("== backdrop: %s (%s)" % (name, img))
    worst = 99
    for label, tone, x, y, w, h in ROWS:
        b, px = brightest(P + img, x, y, w, h)
        ratio = (hexlum(HEX[tone]) + 0.05) / (b + 0.05)
        worst = min(worst, ratio)
        lines.append("  %-42s %-11s brightest %s  %.2f:1" % (label, tone, px, ratio))
    lines.append("  worst %.2f:1" % worst)
open(P + "boot-contrast.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
