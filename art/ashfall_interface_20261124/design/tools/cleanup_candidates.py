#!/usr/bin/env python3
"""Remove the downloaded candidate fonts that were not chosen (refetch with fetch_fonts.py + make_instances.py).

Keeps type-match/candidates/sofiasanssemicondensed (the source of design/fonts), manifest.json and faces.json.
usage: python3 cleanup_candidates.py
"""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAND = ROOT / "type-match" / "candidates"
KEEP = {"sofiasanssemicondensed", "manifest.json", "faces.json"}

for p in sorted(CAND.iterdir()):
    if p.name in KEEP:
        continue
    if p.is_dir():
        shutil.rmtree(p)
    else:
        p.unlink()
    print("removed", p.relative_to(ROOT))
for extra in (ROOT / "tools" / "__pycache__", ROOT / "type-match" / "results_partial.json"):
    if extra.is_dir():
        shutil.rmtree(extra)
    elif extra.exists():
        extra.unlink()
