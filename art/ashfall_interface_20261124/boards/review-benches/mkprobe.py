import os, re, sys, glob
src = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/benches'
dst = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-benches/probe'
os.makedirs(dst, exist_ok=True)
for f in sorted(glob.glob(src + '/*.html')):
    h = open(f, encoding='utf-8').read()
    h = re.sub(r'<head>', '<head><base href="file://%s/">' % src, h, count=1)
    h = h.replace('</body>', '<script src="file:///home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-benches/probe.js"></script></body>')
    open(os.path.join(dst, os.path.basename(f)), 'w', encoding='utf-8').write(h)
    print(os.path.basename(f), '<base' in h)
