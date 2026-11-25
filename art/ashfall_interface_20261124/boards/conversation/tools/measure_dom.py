"""Print the laid-out rectangles of the conversation block's parts on chosen boards (headless Chromium --dump-dom under
the shared render lock), for the numbers in SPEC.md. Usage: python3 -I measure_dom.py board-id ...
"""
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
document.fonts.ready.then(() => {
  const out = {};
  const sel = ['#modal', '.modal-heading', '.cv-voice', '#dialogue-text', '.cv-responses', '#modal-notice', '.cv-hints', '#close',
               '#bark-caption', '.bark-falloff', '.bark-plate', '#bark-text'];
  for (const s of sel) {
    const els = [...document.querySelectorAll(s)].filter(e => getComputedStyle(e).display !== 'none'); if (!els.length) continue;
    const rr = els.map(el => { const r = el.getBoundingClientRect();
      return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; });
    out[s] = rr.length === 1 ? rr[0] : rr;
  }
  const h = document.querySelector('.modal-heading');
  if (h) { const v = h.querySelector('.cv-voice'); const r = h.getBoundingClientRect();
           out['plate+voice width'] = Math.round((v ? v.getBoundingClientRect().right : r.right) - r.left); }
  const p = document.createElement('pre'); p.id = 'rects'; p.textContent = JSON.stringify(out); document.body.appendChild(p);
});
</script>"""

for bid in sys.argv[1:]:
    page = B.BOARDS[bid]
    tmp = B.HTML / f"_m-{bid}.html"
    tmp.write_text(page.replace("</body>", JS + "</body>"), encoding="utf-8")
    dom = subprocess.run(["flock", LOCK, "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                          "--force-device-scale-factor=1", f"--user-data-dir={PROFILE}", "--window-size=1920,1080",
                          "--virtual-time-budget=4000", "--dump-dom", "file://" + str(tmp)],
                         capture_output=True, text=True, timeout=180).stdout
    tmp.unlink()
    m = re.search(r'<pre id="rects">(.*?)</pre>', dom, re.S)
    print(bid, json.loads(H.unescape(m.group(1))) if m else "no data")
