"""Print each reply row's rectangle and its tag's rectangle on a board, at 1920 x 1080 and in the small-window variant
(the 1280 x 720 check before its 2/3 scale), so board furniture such as the pointer can be kept off real lettering.
Usage: python3 -I measure_rows.py board-id ..."""
import json
import re
import html as H
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_boards as B  # noqa: E402

LOCK = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/render.lock"
PROFILE = "/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/chromium-boards"
JS = r"""<script>
document.fonts.ready.then(() => { (() => {   // registered after MEASURE_JS, so it runs after the measured widths
  const R = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; };
  const out = [];
  for (const row of document.querySelectorAll('.cv-reply')) {
    const t = row.querySelector('.cv-tag'), l = row.querySelector('.cv-reply-label');
    out.push({id: row.id, cls: row.className, row: R(row), label: R(l), tag: t ? R(t) : null});
  }
  const c = document.querySelector('.cursor'); if (c) out.push({cursor: R(c)});
  const p = document.createElement('pre'); p.id = 'rects'; p.textContent = JSON.stringify(out); document.body.appendChild(p);
})();});
</script>"""

for bid in sys.argv[1:]:
    for variant in ("", "small-window "):
        page = B.BOARDS[bid].replace('<div id="frame" class="', '<div id="frame" class="' + variant)
        tmp = B.HTML / f"_r-{bid}.html"
        tmp.write_text(page.replace("</body>", JS + "</body>"), encoding="utf-8")
        dom = subprocess.run(["flock", LOCK, "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                              "--force-device-scale-factor=1", f"--user-data-dir={PROFILE}", "--window-size=1920,1080",
                              "--virtual-time-budget=4000", "--dump-dom", "file://" + str(tmp)],
                             capture_output=True, text=True, timeout=180).stdout
        tmp.unlink()
        m = re.search(r'<pre id="rects">(.*?)</pre>', dom, re.S)
        print(bid, variant or "normal", json.dumps(json.loads(H.unescape(m.group(1)))) if m else "no data")
