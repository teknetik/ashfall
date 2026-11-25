"""Round-three review crops (read-only helper, writes only into check/review3/): every board's lettering enlarged, so
each one can be looked at, not only c05. Usage: python3 -I review3_crops.py [board-id ...]"""
import subprocess
import sys
from pathlib import Path

AREA = Path(__file__).resolve().parent.parent
PNG = AREA / "png"
CHECK = AREA / "check"
OUT = CHECK / "review3"
OUT.mkdir(parents=True, exist_ok=True)

# (source, crop geometry WxH+X+Y, scale %); several crops per board where the lettering is spread out
CROPS = {}
for b in ["c01-short-day", "c02-long-day", "c03-replies-dusk", "c04-lease-day", "c05-lease-refused-day",
          "c06-handin-day", "c07-eyeline-standin", "c08-capacity-four", "c10-longest-reply", "c12-close-focus-dusk",
          "c13-longest-plate-day", "c15-real-framing-day"]:
    CROPS[b] = [("png", "1260x420+330+660", 150)]
for b in ["c09-larger-day", "c11-longest-larger", "c14-longest-plate-larger", "c16-longest-notice-larger"]:
    CROPS[b] = [("png", "1340x440+290+640", 140)]
CROPS["c17-first-person-centred"] = [("png", "1260x300+330+780", 150)]
for b in ["b01-bark-day", "b02-bark-night-offscreen", "b03-bark-larger-day"]:
    CROPS[b] = [("png", "1160x260+380+700", 160)]
CROPS["b04-bark-shared"] = [("png", "1920x360+0+0", 100), ("png", "1920x360+0+360", 100), ("png", "1920x360+0+720", 100)]
for b in ["d01-speaker-id", "d02-reply-states", "d03-redline", "d04-plate-states"]:
    CROPS[b] = [("png", "960x540+0+0", 190), ("png", "960x540+960+0", 190),
                ("png", "960x540+0+540", 190), ("png", "960x540+960+540", 190)]
for b in ["c01-short-day", "c03-replies-dusk", "c05-lease-refused-day", "c07-eyeline-standin", "c12-close-focus-dusk",
          "c17-first-person-centred"]:
    CROPS[b + "-720"] = [("check", "860x260+210+440", 220)]
for b in ["b01-bark-day", "b02-bark-night-offscreen"]:
    CROPS[b + "-720"] = [("check", "780x170+250+460", 230)]

want = sys.argv[1:] or list(CROPS)
for b in want:
    for i, (src, geom, pct) in enumerate(CROPS[b]):
        inp = (PNG if src == "png" else CHECK) / f"{b}.png"
        out = OUT / f"{b}-{i + 1}.png"
        subprocess.run(["magick", str(inp), "-crop", geom, "+repage", "-filter", "Lanczos", "-resize", f"{pct}%",
                        "-depth", "8", str(out)], check=True)
        print("wrote", out)
