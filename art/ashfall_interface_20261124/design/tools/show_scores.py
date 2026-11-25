#!/usr/bin/env python3
"""Print the per-sample scores of chosen families from type-match/results.json.

usage: python3 -I show_scores.py <family> [<family> ...]
"""
import json
import pathlib
import sys

TM = pathlib.Path(__file__).resolve().parent.parent / "type-match"


def main():
    res = json.loads((TM / "results.json").read_text())
    fams = sys.argv[1:]
    for sid, s in res["samples"].items():
        print("%-20s %-32r ink %s px" % (sid, s["text"], s["ink_px"]))
        for fam in fams:
            row = []
            for k, v in sorted(s["scores"].items()):
                f, w = k.split("|")
                if f == fam and "ncc" in v:
                    row.append("%s: w%.2f t%+.3f n%.3f m%.2f" % (w, v["width"], v["track"], v["ncc"], v["mass"]))
            print("   %-26s %s" % (fam, "  ".join(row)))


if __name__ == "__main__":
    main()
