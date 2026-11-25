"""Cut the reference crops given to Codex: world-only regions of the two concepts and one game capture.

Run: uv run --with pillow python make_refs.py
Outputs go to ../ref/. HUD-free regions only, so the image model is not invited to paint interface.
"""
from pathlib import Path
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # art/ashfall_interface_20261124
OUT = HERE.parent / "ref"
OUT.mkdir(exist_ok=True)

c1 = Image.open(ROOT / "concepts/concept-1-first-person-anchor.png").convert("RGB")
c2 = Image.open(ROOT / "concepts/concept-2-ocular-hud-and-device.png").convert("RGB")
game = Image.open(Path("/home/teknetik/code/ao2/unity/evidence/gemini_merge/20261121/native/real12/look-b/"
                       "cam_night_avenue_west-h20.50.png")).convert("RGB")

# Concept 1: the street, banners, moon and the broken ring (left HUD ends near x=315, inventory starts near x=860).
c1.crop((330, 85, 860, 560)).save(OUT / "ref-concept1-world.png")
# Concept 2 top band, left of the reticle and right of the mission/threat lists.
c2.crop((300, 85, 790, 335)).save(OUT / "ref-concept2-world.png")

# Game: Hill Tree on its stepped plinth with the hall-district shops, 20:50. HUD-free middle of the frame.
g = game.crop((365, 235, 1455, 835))
# Soften the in-world "HILL TREE · 44 m" marker so no lettering is offered as reference.
box = (505, 200, 690, 228)
region = g.crop(box).filter(ImageFilter.GaussianBlur(10))
g.paste(region, box)
g.save(OUT / "ref-game-hill-dusk.png")
print("ok", [p.name for p in sorted(OUT.glob("*.png"))])
