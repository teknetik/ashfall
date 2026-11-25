#!/usr/bin/env python3
"""The three soft textures the trade boards use (ImageMagick -fx, colour halo #020809, alpha only varies). In the game
each is one stretched texture on a full-panel element (ARCHITECTURE 4.2: "one stretched texture each, no visible edge"),
so no USS gradient is needed. Writes boards/trade/tex/*.png.
  shade-counter.png  counter: clear over the trader on the left, darker behind the counter display on the right
  falloff-right.png  Lattice overlays: soft dark lens falloff behind a readout on the right half (peak alpha 1;
                     the element's opacity sets the strength: day 0.55, night 0.30, the kit's vignette alphas)
  falloff-left.png   the same, mirrored, for the locker's pack column"""
import os, subprocess

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tex")
os.makedirs(OUT, exist_ok=True)
W, H = 960, 540          # drawn at half size; stretched to the panel (soft, so no visible loss)


def make(name, fx):
    out = os.path.join(OUT, name)
    subprocess.run(["magick", "-size", f"{W}x{H}", "xc:#020809", "-alpha", "set", "-channel", "A", "-fx", fx,
                    "+channel", out], check=True)
    print("wrote", out)


# smoothstep from x=470 to x=820 (in 1920 px), 0.10 at the left edge to 0.62 behind the display
make("shade-counter.png", "sv=clamp((i*2-470)/350); 0.10+0.52*sv*sv*(3-2*sv)")
# a wide soft ellipse centred on the right readout (x 1460, y 560 in 1920 x 1080)
make("falloff-right.png", "ax=(i*2-1460)/560; ay=(j*2-560)/520; exp(-1.6*(ax*ax+ay*ay))")
make("falloff-left.png", "ax=(i*2-420)/560; ay=(j*2-560)/520; exp(-1.6*(ax*ax+ay*ay))")
