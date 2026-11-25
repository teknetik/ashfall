#!/usr/bin/env python3
"""Make a measuring copy of a board: the same HTML with a <base> back to its folder and a script that, after load,
measures every KeyCap and the hint word after it (box, glyph, outline, gaps) and the focus marks, then replaces the page
with a plain table so a render can be read. Usage: measure.py BOARD.html OUT.html"""
import sys, os, re

src, out = sys.argv[1], sys.argv[2]
base = "file://" + os.path.dirname(os.path.abspath(src)) + "/"
html = open(src, encoding="utf-8").read()
JS = r"""
<script>
window.addEventListener('load', () => ((f) => f())(() => {
  const rows = [];
  const px = v => Math.round(parseFloat(v) * 10) / 10;
  const caps = [...document.querySelectorAll('.kc, .keycap, .key')].filter(e => {
    const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 40; });
  const texty = e => e && e.textContent.trim().length > 0;
  const all = [...document.querySelectorAll('body *')];
  const capSet = new Set(caps);
  caps.slice(0, 18).forEach((c, i) => {
    const r = c.getBoundingClientRect(), cs = getComputedStyle(c);
    // the word: the first following element in document order, not a cap and not inside a cap, with text, on the row
    const idx = all.indexOf(c);
    let w = null, nextCap = null;
    for (let k = idx + 1; k < all.length; k++) {
      const e = all[k];
      if (c.contains(e)) continue;
      const er = e.getBoundingClientRect();
      if (er.width === 0 || Math.abs((er.top + er.bottom) / 2 - (r.top + r.bottom) / 2) > 8) continue;
      if (capSet.has(e)) { if (!w) continue; nextCap = e; break; }
      if (!w && e.children.length === 0 && texty(e) && !['/', '+', '–', '-'].includes(e.textContent.trim())) w = e;
    }
    let line = `#${i} cap "${c.textContent.trim()}" ${px(r.width)}x${px(r.height)} glyph ${cs.fontSize} ${cs.fontWeight} ${cs.color} border ${cs.borderTopWidth} ${cs.borderTopColor} rad ${cs.borderTopLeftRadius}`;
    if (w) {
      const wr = w.getBoundingClientRect(), ws = getComputedStyle(w);
      line += ` | word "${w.textContent.trim().slice(0, 22)}" ${ws.fontSize} ${ws.fontWeight} ${ws.color} gap ${px(wr.left - r.right)}`;
      if (nextCap) line += ` | to next cap ${px(nextCap.getBoundingClientRect().left - wr.right)}`;
    }
    rows.push(line);
  });
  document.body.innerHTML = '';
  document.body.style.cssText = 'background:#fff;color:#000;margin:0;overflow:visible';
  const pre = document.createElement('pre');
  pre.style.cssText = 'font:15px/19px DejaVu Sans Mono, monospace;white-space:pre-wrap;margin:8px;color:#000';
  pre.textContent = (rows.join('\n') || 'no caps');
  document.body.appendChild(pre);
}));
</script>
"""
if "<head>" in html:
    html = html.replace("<head>", f'<head><base href="{base}">', 1)
else:
    html = f'<base href="{base}">' + html
html = html.replace("</body>", JS + "</body>") if "</body>" in html else html + JS
open(out, "w", encoding="utf-8").write(html)
print("wrote", out)
