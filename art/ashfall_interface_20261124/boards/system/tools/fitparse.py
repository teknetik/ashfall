"""Reads a dumped board DOM on stdin and prints the #fitcheck JSON in one line (overflow count, smallest font)."""
import html
import json
import re
import sys

dom = sys.stdin.read()
m = re.search(r'<pre id="fitcheck">(.*?)</pre>', dom, re.S)
if not m or not m.group(1).strip():
    print('NO-REPORT')
    sys.exit(0)
data = json.loads(html.unescape(m.group(1)))
over = data['overflow']
line = f"overflow={len(over)} minFont={data['minFont']} ({data['minText']!r})"
if data.get('boxes'):
    line += ' boxes=' + json.dumps(data['boxes'], separators=(',', ':'))
for o in over:
    line += f"\n    OVER {o['sw']}>{o['cw']} [{o['cls']}] {o['text']!r}"
print(line)
