"""Rectify concept 1's workspace and ours to the same size (W x H px) with -distort Perspective (the match-reference
rectify.py, imported unchanged), draw a grid in fractions of the panel (every 0.05, labelled every 0.1) and put them
side by side; also write each rectified panel alone, plain, for measuring.

  python frac_sheet.py OUTDIR W H OURS.png TLx,TLy TRx,TRy BRx,BRy BLx,BLy [TAG]
"""
import sys
from pathlib import Path

sys.path.insert(0, '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/'
                   'evidence/match-reference/tools')
import rectify  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

C1 = ('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/concepts/'
      'concept-1-first-person-anchor.png')
C1_CORNERS = [(0.5156, 0.1126), (0.9575, 0.0983), (0.9121, 0.6993), (0.4659, 0.6642)]


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def grid(im, label):
    M = 36
    c = Image.new('RGB', (im.width + M, im.height + M + 20), (12, 12, 12))
    c.paste(im, (M, M + 20))
    d = ImageDraw.Draw(c, 'RGBA')
    f = font(12)
    d.text((M, 2), label, fill=(255, 230, 120), font=font(14))
    for i in range(0, 21):
        u = i / 20
        x = M + u * (im.width - 1)
        big = i % 2 == 0
        d.line([(x, M + 20), (x, c.height)], fill=(255, 0, 255, 90 if big else 45), width=1)
        if big:
            d.text((x - 10, M + 2), '%.1f' % u, fill=(255, 220, 0), font=f)
        y = M + 20 + u * (im.height - 1)
        d.line([(M, y), (c.width, y)], fill=(255, 0, 255, 90 if big else 45), width=1)
        if big:
            d.text((2, y - 7), '%.1f' % u, fill=(255, 220, 0), font=f)
    return c


def main():
    out = Path(sys.argv[1])
    W, H = int(sys.argv[2]), int(sys.argv[3])
    ours = sys.argv[4]
    corners = [tuple(map(float, c.split(','))) for c in sys.argv[5:9]]
    tag = sys.argv[9] if len(sys.argv) > 9 else 'ours'
    out.mkdir(parents=True, exist_ok=True)
    a = out / ('rect-concept1-%dx%d.png' % (W, H))
    b = out / ('rect-%s-%dx%d.png' % (tag, W, H))
    rectify.rectify(C1, str(a), W, H, C1_CORNERS, 1.0, rulers=False)
    rectify.rectify(ours, str(b), W, H, corners, 1.0, rulers=False)
    A = grid(Image.open(a).convert('RGB'), 'concept 1 workspace, rectified (u, v fractions)')
    B = grid(Image.open(b).convert('RGB'), '%s workspace, rectified (u, v fractions)' % tag)
    s = Image.new('RGB', (A.width + B.width + 16, max(A.height, B.height)), (40, 40, 40))
    s.paste(A, (0, 0))
    s.paste(B, (A.width + 16, 0))
    p = out / ('ws-pair-%s.png' % tag)
    s.save(p)
    print(p, s.size)


if __name__ == '__main__':
    main()
