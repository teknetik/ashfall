"""Write gen/prompt-<name>.txt from gen/common.txt plus one composition variant each.

Run: python3 build_prompts.py
"""
from pathlib import Path

GEN = Path(__file__).resolve().parent.parent / "gen"
common = (GEN / "common.txt").read_text()

VARIANTS = {
    "cand-a-wallwalk": (
        "VARIANT (elevated view): we stand on the wall walk of Ward's eastern rampart at dusk, looking west across the "
        "city. The left third is the near rampart: a dark merlon and the shadowed sandstone parapet with a blackened "
        "steel band and one torn indigo banner hanging still, all in deep teal shade. From the centre to the right the "
        "city falls away below: lamp-lit market awnings, the salvage yard hoist, service lines, rooftop tanks, and the "
        "great tree on its stepped hill right of centre glowing from warm uplights. Basin mountains behind, the broken "
        "ring huge in the upper right sky, the moon near it."
    ),
    "cand-b-colonist": (
        "VARIANT (street level with a figure): a broad paved avenue leads from a heavy sandstone gate arch toward the "
        "lamp-lit market and the great tree on its stepped hill, right of centre in the middle distance. The left third "
        "is the inside face of the gate arch and a tall wall in deep teal shadow, almost black at the edge. Small, at "
        "about 60 percent across the picture and low, one colonist in worn field gear and a light pack stands seen from "
        "behind, looking toward the tree; a faint pale-cyan light glows on the device on their LEFT wrist. A few "
        "townspeople under the awnings. The broken ring rises above the mountains in the upper right."
    ),
    "cand-c-berms": (
        "VARIANT (from outside the walls): we are on the dusty road in the desert just outside Ward, looking at the city "
        "walls and the great double gate arches lit by warm lamps, right of centre. Above the walls the crown of the "
        "great tree and the rooftops, tanks and service masts of the city show against the dusk. The left third is open "
        "desert ground and a low dune in deep teal shadow with a dark rock outcrop at the very edge, calm and simple. "
        "Wheel ruts in the road lead the eye to the gate. Basin mountains behind the city, the broken ring rising huge "
        "over them, the moon above."
    ),
    "cand-d-rooftop": (
        "VARIANT (rooftop): we look out from a flat sandstone rooftop terrace at dusk. In the left third the near "
        "parapet, a water tank and a canvas shade are dark silhouettes in teal shadow. Beyond, below, the market "
        "street glows with amber lamp pools and festoon lights under patched awnings; right of centre the great tree on "
        "its stepped stone hill is lit from below; across the city the old perimeter wall with a repaired breach and a "
        "watchtower. Mountains, the broken ring in the upper right and the moon in a deepening teal sky."
    ),
}

for name, variant in VARIANTS.items():
    text = common.replace("{NAME}", name).replace("{VARIANT}", variant)
    (GEN / f"prompt-{name}.txt").write_text(text)
    print("wrote", f"prompt-{name}.txt")
