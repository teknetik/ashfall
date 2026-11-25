"""Contrast of every line of lettering on the board against the art under it (review fixes 1, 2 and 10).

For each state and size: renders the board bare (art and shade only, ?bare=1) with headless Chromium, reads the
window-pixel rectangles of the lettering from the board (#rects, written by its script) through --dump-dom, and for each
rectangle takes the 95th-percentile and the brightest background pixel. The text colour is composited at its opacity
over that pixel and the WCAG contrast ratio is reported. Also: focused against idle label contrast.

Usage: uv run --with pillow --with numpy python contrast_check.py [out.json]
"""
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image

MENU = Path(__file__).resolve().parent.parent
URL = 'file://%s/board.html' % MENU
CASES = [('main', '1920,1080', ''), ('confirm', '1920,1080', ''), ('nosave', '1920,1080', ''),
         ('main', '1280,720', '&size=small'), ('confirm', '1280,720', '&size=small')]


def chromium(*args):
    return subprocess.run(['chromium', '--headless=new', '--hide-scrollbars', '--allow-file-access-from-files', *args],
                          capture_output=True, text=True, timeout=120).stdout


def lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(rgb):
    v = lin(rgb)
    return 0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2]


def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


results = []
with tempfile.TemporaryDirectory() as tmp:
    for state, size, extra in CASES:
        bare = Path(tmp) / ('bare-%s.png' % size.replace(',', 'x'))
        if not bare.exists():
            chromium('--window-size=' + size, '--screenshot=' + str(bare), URL + '?state=main&bare=1' + extra)
        img = np.asarray(Image.open(bare).convert('RGB'), float)
        dom = chromium('--window-size=' + size, '--virtual-time-budget=4000', '--dump-dom', URL + '?state=' + state + extra)
        m = re.search(r'<pre id="rects"[^>]*>(.*?)</pre>', dom, re.S)
        rects = json.loads(html.unescape(m.group(1))) if m and m.group(1).strip() else []
        print('== %s %s (%d rectangles)' % (state, size, len(rects)))
        for r in rects:
            x0, y0, x1, y1 = r['rect']
            reg = img[max(y0, 0):y1, max(x0, 0):x1].reshape(-1, 3)
            if not len(reg):
                continue
            L = lum(reg)
            order = np.argsort(L)
            col = hexrgb(r['color'])
            out = {}
            for tag, idx in (('p95', order[int(len(order) * 0.95)]), ('max', order[-1])):
                bg = reg[idx]
                fg = col * r['opacity'] + bg * (1 - r['opacity'])
                out[tag] = round(ratio(float(lum(fg)), float(lum(bg))), 2)
            row = dict(state=state, size=size, name=r['name'], rect=r['rect'], **out)
            results.append(row)
            print('  %-22s %-24s p95 %5.2f:1  max %5.2f:1' % (r['name'], r['rect'], out['p95'], out['max']))

# Focused against idle label: white at 1.0 against grey at 0.7 over the darkest arch colour.
bg = np.array([4, 10, 12], float)
idle = hexrgb('#A2B1B3') * 0.7 + bg * 0.3
focus_idle = ratio(float(lum(hexrgb('#EEF2EC'))), float(lum(idle)))
print('focused vs idle label: %.2f:1' % focus_idle)
worst = min(results, key=lambda r: r['max']) if results else None
print('worst (brightest pixel):', worst)
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(dict(rows=results, focusedVsIdle=round(focus_idle, 2)), indent=1))
