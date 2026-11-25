import sys
src = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system/html/19-knockdown-dusk.html'
out = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/review-system/t19-mk2.html'
h = open(src, encoding='utf-8').read()
h = h.replace('<head>', '<head><base href="../system/html/">', 1)
h = h.replace('Sandboxed Targeting Sub-Core', 'Neural Targeting Implant Mk II')
# make overflow visible so a too-long name shows past the card edge
h = h.replace('</head>', '<style>.kd-list .nm{outline:1px solid #f0f;} .kd-list .it{outline:1px solid #0f0;}</style></head>', 1)
open(out, 'w', encoding='utf-8').write(h)
print(out)
