#!/usr/bin/env python3
"""Make static test instances of the variable candidates and index every candidate face.

Variable families from the Google Fonts repository are instantiated at wght 400, 500, 600
and 700 (other axes at their defaults) into candidates/_instances/<family>/, for testing only.
The index candidates/faces.json lists every face the comparison uses.

usage: uv run --with fonttools python -I make_instances.py
"""
import json
import pathlib

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = pathlib.Path(__file__).resolve().parent
CAND = HERE.parent / "type-match" / "candidates"
WEIGHTS = [400, 500, 600, 700]
# extra width settings worth testing for families with a width axis
EXTRA_WIDTHS = {"aneklatin": [87.5], "saira": []}


def main():
    manifest = json.loads((CAND / "manifest.json").read_text())
    faces = []
    for fam, info in sorted(manifest["families"].items()):
        fdir = CAND / fam
        if not info["variable"]:
            for f in info["fonts"]:
                path = fdir / f["filename"]
                if path.exists():
                    faces.append({"family": fam, "name": info["name"], "weight": f["weight"],
                                  "path": str(path.relative_to(CAND)), "source": "static"})
            continue
        upright = [f for f in info["files"] if f["file"].endswith(".ttf")
                   and "Italic" not in f["file"]]
        if not upright:
            continue
        src = fdir / upright[0]["file"]
        vf = TTFont(src)
        axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in vf["fvar"].axes}
        out = CAND / "_instances" / fam
        out.mkdir(parents=True, exist_ok=True)
        widths = [None] + EXTRA_WIDTHS.get(fam, [])
        for wdth in widths:
            for w in WEIGHTS:
                if "wght" in axes and not (axes["wght"][0] <= w <= axes["wght"][2]):
                    continue
                loc = {tag: default for tag, (_, default, _) in axes.items()}
                if "wght" in axes:
                    loc["wght"] = w
                label = info["name"]
                suffix = ""
                if wdth is not None:
                    loc["wdth"] = wdth
                    suffix = "-wdth%s" % str(wdth).replace(".", "_")
                    label = "%s (wdth %s)" % (info["name"], wdth)
                dest = out / ("%s%s-%d.ttf" % (fam, suffix, w))
                if not dest.exists():
                    inst = instancer.instantiateVariableFont(TTFont(src), loc, inplace=False)
                    inst.save(dest)
                faces.append({"family": fam + suffix, "name": label, "weight": w,
                              "path": str(dest.relative_to(CAND)), "source": "instance of " + src.name,
                              "location": loc})
        print("instanced %-24s axes %s" % (fam, {k: v for k, v in axes.items()}))
    (CAND / "faces.json").write_text(json.dumps(faces, indent=1) + "\n")
    print(len(faces), "faces indexed")


if __name__ == "__main__":
    main()
