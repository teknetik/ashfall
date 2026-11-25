#!/usr/bin/env python3
"""Labelled contact sheet of a list of images (ImageMagick montage), for choosing backdrops.
Usage: contact.py OUT.jpg TILEW IMG [IMG...]"""
import subprocess, sys, os
out, w, imgs = sys.argv[1], sys.argv[2], sys.argv[3:]
args = ["magick", "montage"]
for p in imgs:
    args += ["-label", os.path.basename(os.path.dirname(p)) + "/" + os.path.basename(p), p]
args += ["-tile", "4x", "-geometry", f"{w}x{int(int(w)*9/16)}+4+4", "-pointsize", "14", "-background", "#222", "-fill", "#ddd", out]
subprocess.run(args, check=True)
print("wrote", out)
