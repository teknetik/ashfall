#!/usr/bin/env python3
"""Offline compile check that includes the Unreal exporter (Editor/UnrealExport/*.cs).

unity/tools/compile_check.py refreshes each assembly's sources from the folders its last Unity response file listed.
Assembly-CSharp-Editor has no asmdef, so a brand-new subfolder such as Assets/AthenHill/Editor/UnrealExport is not
found until Unity has run once. This wrapper reuses compile_check.py unchanged and only adds that folder to the
Editor assembly's source list. Unity itself compiles the folder into Assembly-CSharp-Editor (any folder under an
"Editor" folder), so this mirrors what Unity will do.

  python3 port/tools/compile_check_unreal_export.py     # runtime, then Editor (with the exporter)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "unity", "tools"))
import compile_check as cc  # noqa: E402

EXTRA = "Assets/AthenHill/Editor/UnrealExport"
_orig = cc.refreshed_sources


def refreshed_sources(old):
    out = set(_orig(old))
    if any(s.startswith("Assets/AthenHill/Editor/") for s in old):
        full = os.path.join(cc.PROJECT, EXTRA)
        if os.path.isdir(full):
            for f in sorted(os.listdir(full)):
                if f.endswith(".cs"):
                    out.add(EXTRA + "/" + f)
    return sorted(out)


cc.refreshed_sources = refreshed_sources

if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + (sys.argv[1:] or ["runtime", "editor"])
    cc.main()
