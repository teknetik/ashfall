"""Write review.html: every icon at 96 px on its 24-unit grid with the margin marked,
for judging shapes.  Run: python3 review.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = json.loads((HERE / "icons.json").read_text())


def svg(name, px):
    out = ['<rect x="2" y="2" width="20" height="20" fill="none" stroke="#1d4146" stroke-width="0.1"/>']
    for p in ICONS[name]["paths"]:
        if p["mode"] == "fill":
            rule = ' fill-rule="evenodd"' if p.get("rule") == "evenodd" else ""
            out.append(f'<path d="{p["d"]}" fill="#6FE3F0"{rule}/>')
        else:
            out.append(f'<path d="{p["d"]}" fill="none" stroke="#6FE3F0" stroke-width="{p["width"]}" '
                       'stroke-linecap="square" stroke-linejoin="miter" stroke-miterlimit="4"/>')
    return f'<svg width="{px}" height="{px}" viewBox="0 0 24 24">{"".join(out)}</svg>'


cells = "".join(f'<div class=c>{svg(n, 96)}<span>{n}</span></div>' for n in ICONS)
html = ("<!doctype html><html><head><meta charset=utf-8><title>Icon review</title><style>"
        "body{margin:0;background:#071A1D;font:12px sans-serif;color:#9fc4c8;padding:10px;width:1380px}"
        ".g{display:grid;grid-template-columns:repeat(12,1fr);gap:6px}"
        ".c{display:flex;flex-direction:column;align-items:center;background:#0B2428;padding:4px}"
        "</style></head><body><div class=g>" + cells + "</div></body></html>")
(HERE / "review.html").write_text(html)
print("wrote review.html")
