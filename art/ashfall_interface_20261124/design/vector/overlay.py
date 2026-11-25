"""Write wordmark_overlay.html: the wordmark outline over the 5x concept-1 crop.

ref/c1_wordmark_x5.png is concept 1 cropped at 360x70+75+8 and enlarged 5x.
The wordmark's origin is concept pixel (89.94, 19), so it sits at
((89.94-75)*5, (19-8)*5) in the crop.  Run: python3 overlay.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WM = json.loads((HERE / "wordmark.json").read_text())
S = 5
X, Y = (89.94 - 75) * S, (19 - 8) * S
w, h = WM["viewBox"]["width"], WM["viewBox"]["height"]
outline = "".join(f'<path d="{p["d"]}" fill="none" stroke="#ff2a55" stroke-width="0.35"/>'
                  for p in WM["paths"])
solid = "".join(f'<path d="{p["d"]}" fill="{"#A9DCE0" if p.get("role") else "#E9ECEA"}"/>'
                for p in WM["paths"])
html = f"""<!doctype html><html><head><meta charset=utf-8><title>Wordmark overlay</title>
<style>body{{margin:0;background:#05090a}} .box{{position:relative;width:1800px;height:350px}}
.box img{{position:absolute;left:0;top:0}} .box svg{{position:absolute;left:{X:.1f}px;top:{Y:.1f}px}}</style>
</head><body>
<div class=box><img src="ref/c1_wordmark_x5.png"><svg width="{w * S:.1f}" height="{h * S}" viewBox="0 0 {w} {h}">{outline}</svg></div>
<div class=box style="height:170px"><svg width="{w * S:.1f}" height="{h * S}" viewBox="0 0 {w} {h}" style="top:-20px">{solid}</svg></div>
</body></html>"""
(HERE / "wordmark_overlay.html").write_text(html)
print("wrote wordmark_overlay.html")
