"""Contrast of the lettering on the conversation and bark boards against the real frame under it, on the boards and as
the game would blend it.

For each board: renders a bare copy (frame, falloff, focus band, hint fill and bench plate; lettering transparent, no
halo) and a scene-only copy (the frame alone) with the shared shoot.sh, reads the window rectangles and colours of the
lettering through headless Chromium's --dump-dom (under the same render lock), and for each rectangle reports the WCAG
ratio of the text colour against the 95th-percentile and the brightest background pixel:

- board: the bare render as drawn (sRGB blending, as the HTML boards blend);
- game estimate: the game blends UI in linear light with alphas the token generator converts so that a backing gives
  the board's luminance over the reference sand #A88462 (design/tokens.json "blending"). Per pixel, the board alpha a is
  recovered from the two renders on the red channel, a = (scene - bare) / (scene - 4) (red is the channel where the
  halo, band and plate colours differ least), converted to the game alpha by that rule, and the scene's linear
  luminance is blended with the halo colour's at that alpha. Approximations: every backing is treated as the halo colour
  (the focus band and plate are slightly lighter, so the estimate is a little kind there); pixels whose scene red is
  under 24 keep a = 0 (dark either way).

The text's own dark halo is left out of both, so the numbers are a floor. Writes check/contrast.json and prints the
weakest lines. Usage: python3 -I contrast_check.py [board-id ...]   (a partial run only prints)
"""
import json
import re
import html as H
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_boards as B  # noqa: E402

LOCK = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/render.lock"
PROFILE = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/chromium-boards"
BOARDS = ["c01-short-day", "c02-long-day", "c03-replies-dusk", "c04-lease-day", "c05-lease-refused-day", "c06-handin-day",
          "c07-eyeline-standin", "c09-larger-day", "c10-longest-reply", "c11-longest-larger", "c12-close-focus-dusk",
          "c13-longest-plate-day", "c14-longest-plate-larger", "c15-real-framing-day", "c16-longest-notice-larger",
          "c17-first-person-centred", "b01-bark-day", "b02-bark-night-offscreen", "b03-bark-larger-day", "b04-bark-shared"]
BARE_CSS = ('<style>#frame.bare .halo, #frame.bare .halo * { color: transparent !important; text-shadow: none !important; }'
            '#frame.bare .keycap { border-color: transparent !important; box-shadow: none !important; }'
            '#frame.bare svg, #frame.bare .cv-bracket, #frame.bare .cv-bar, #frame.bare img, #frame.bare .board-note,'
            '#frame.bare .strip-label, #frame.bare .red, #frame.bare .red-t, #frame.bare .ctx-slot { visibility: hidden !important; }'
            '#frame.bare .bark-plate svg { visibility: visible !important; }</style>')
SCENE_CSS = ('<style>#frame.scene .cv-falloff, #frame.scene .bark-falloff, #frame.scene .bark-plate { display: none !important; }'
             '#frame.scene .cv-reply, #frame.scene .cv-hint.button { background: none !important; }</style>')
DUMP_JS = r"""<script>
document.fonts.ready.then(() => {   // registered after MEASURE_JS, so it runs after the measured widths are applied
  const out = [];
  for (const el of document.querySelectorAll('.halo')) {
    if (el.closest('.ctx')) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const r = document.createRange(); r.selectNodeContents(el);
    const t = (el.textContent || '').trim(); if (!t) continue;
    for (const q of r.getClientRects()) {
      if (q.width < 2 || q.height < 2) continue;
      out.push({text: t.slice(0, 48), color: cs.color, size: cs.fontSize,
                rect: [Math.floor(q.left), Math.floor(q.top), Math.ceil(q.right), Math.ceil(q.bottom)]});
    }
  }
  const p = document.createElement('pre'); p.id = 'rects'; p.textContent = JSON.stringify(out); document.body.appendChild(p);
});
</script>"""
SAND = np.array([0xA8, 0x84, 0x62], float)
HALO = np.array([2, 8, 9], float)


def lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(rgb):
    v = lin(rgb)
    return 0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2]


def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def read_png(path):
    ppm = subprocess.run(["magick", str(path), "-depth", "8", "ppm:-"], capture_output=True, check=True).stdout
    parts = ppm.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], dtype=np.uint8).reshape(h, w, 3).astype(float)


def css_rgb(s):
    return np.array([float(x) for x in re.findall(r"[\d.]+", s)[:3]])


def game_luminance(scene, bare):
    """Per-pixel luminance the game would show (see the module note)."""
    sr, br = scene[..., 0], bare[..., 0]
    a = np.where(sr >= 24, np.clip((sr - br) / np.maximum(sr - HALO[0], 1e-6), 0, 1), 0.0)
    y_sand, y_halo = float(lum(SAND)), float(lum(HALO))
    board_mix = SAND[None, None, :] * (1 - a[..., None]) + HALO[None, None, :] * a[..., None]   # sRGB blend over sand
    y_board = lum(board_mix)
    a_game = np.clip((y_sand - y_board) / (y_sand - y_halo), 0, 1)
    return lum(scene) * (1 - a_game) + y_halo * a_game


def shoot(page, cls, css, name):
    html_path = B.HTML / f"_{name}.html"
    html_path.write_text(page.replace('<div id="frame" class="', f'<div id="frame" class="{cls} ').replace("</head>", css + "</head>"),
                         encoding="utf-8")
    png = B.CHECK / f"_{name}.png"
    subprocess.run(["bash", str(B.SHOOT), str(html_path), str(png)], check=True, capture_output=True)
    html_path.unlink()
    return png


ALL = not sys.argv[1:]
BOARDS = sys.argv[1:] or BOARDS
results = []
for bid in BOARDS:
    page = B.BOARDS[bid]
    bare_png = shoot(page, "bare", BARE_CSS, f"bare-{bid}")
    scene_png = shoot(page, "bare scene", BARE_CSS + SCENE_CSS, f"scene-{bid}")
    dump_html = B.HTML / f"_dump-{bid}.html"
    dump_html.write_text(page.replace("</body>", DUMP_JS + "</body>"), encoding="utf-8")
    dom = subprocess.run(["flock", LOCK, "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                          "--force-device-scale-factor=1", f"--user-data-dir={PROFILE}", "--window-size=1920,1080",
                          "--virtual-time-budget=4000", "--dump-dom", "file://" + str(dump_html)],
                         capture_output=True, text=True, timeout=180).stdout
    dump_html.unlink()
    m = re.search(r'<pre id="rects">(.*?)</pre>', dom, re.S)
    rects = json.loads(H.unescape(m.group(1))) if m else []
    if not rects:
        print("no lettering rectangles read on", bid)
    bare = read_png(bare_png)
    L = lum(bare)
    G = game_luminance(read_png(scene_png), bare)
    scene_png.unlink()
    for r in rects:
        x0, y0, x1, y1 = r["rect"]
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(bare.shape[1], x1), min(bare.shape[0], y1)
        if x1 <= x0 or y1 <= y0:
            continue
        patch, gpatch = L[y0:y1, x0:x1].ravel(), G[y0:y1, x0:x1].ravel()
        tl = float(lum(css_rgb(r["color"])[None, :])[0])
        p95, mx = float(np.percentile(patch, 95)), float(patch.max())
        g95, gmx = float(np.percentile(gpatch, 95)), float(gpatch.max())
        results.append({"board": bid, "text": r["text"], "size": r["size"], "color": r["color"], "rect": r["rect"],
                        "bg_p95_lum": round(p95, 4), "ratio_p95": round(ratio(tl, p95), 2), "ratio_brightest": round(ratio(tl, mx), 2),
                        "game_ratio_p95": round(ratio(tl, g95), 2), "game_ratio_brightest": round(ratio(tl, gmx), 2)})

if ALL:
    (B.CHECK / "contrast.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
for key, title in (("ratio_brightest", "board, against the brightest pixel"), ("game_ratio_brightest", "game estimate, brightest pixel")):
    results.sort(key=lambda x: x[key])
    print(f"weakest ({title}; halo not counted):")
    for r in results[:12]:
        print(f'  {r[key]:5.2f} (p95 board {r["ratio_p95"]:5.2f}, game {r["game_ratio_p95"]:5.2f})  {r["board"]:26} {r["size"]:>5}  {r["text"]}')
print("boards (min board brightest / min game brightest):",
      {b: (round(min(x["ratio_brightest"] for x in results if x["board"] == b), 2),
           round(min(x["game_ratio_brightest"] for x in results if x["board"] == b), 2)) for b in BOARDS
       if any(x["board"] == b for x in results)})
