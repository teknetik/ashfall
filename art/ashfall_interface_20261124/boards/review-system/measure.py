"""Independent contrast check. For each region of a render, find the brightest pixel by true relative luminance
(sRGB -> linear, per pixel, after a 1 px blur), then the WCAG ratio of the lettering colour (blended at its opacity
over that pixel) against it. Compares with the board's own method (-colorspace Gray maxima treated as an sRGB level)."""
import subprocess, sys

def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)

def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def ratio(a, b):
    a, b = max(a, b), min(a, b)
    return (a + 0.05) / (b + 0.05)

def pixels(png, x, y, w, h):
    raw = subprocess.run(['magick', png, '-crop', f'{w}x{h}+{x}+{y}', '+repage', '-blur', '0x1', '-depth', '8', 'rgb:-'],
                         capture_output=True, check=True).stdout
    return [tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]

def board_method(png, x, y, w, h):
    out = subprocess.run(['magick', png, '-crop', f'{w}x{h}+{x}+{y}', '+repage', '-blur', '0x1',
                          '-colorspace', 'Gray', '-format', '%[fx:maxima]', 'info:'], capture_output=True, text=True, check=True)
    g = float(out.stdout.strip()) * 255
    return (g, g, g)

def check(png, regions):
    for name, (x, y, w, h, col, op) in regions.items():
        px = pixels(png, x, y, w, h)
        best = max(px, key=lum)
        fg = hexrgb(col)
        bl = tuple(op * f + (1 - op) * b for f, b in zip(fg, best))
        bm = board_method(png, x, y, w, h)
        bl2 = tuple(op * f + (1 - op) * b for f, b in zip(fg, bm))
        print(f'{name:30s} brightest {best} ratio {ratio(lum(bl), lum(best)):.2f} | board method {ratio(lum(bl2), lum(bm)):.2f}')

if __name__ == '__main__':
    base = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/'
    if sys.argv[1] == 'pause':
        check(base + 'system/work/bare-01-pause.png', {
            'command idle (grey 0.7)': (128, 400, 330, 380, '#A2B1B3', 0.7),
            'toggle state word': (500, 520, 70, 80, '#A2B1B3', 1.0),
            'keys labels': (772, 380, 220, 330, '#C8DCDF', 1.0),
            'location caption': (128, 288, 170, 14, '#C8DCDF', 1.0),
        })
    elif sys.argv[1] == 'raw':
        # arbitrary png, region list from argv: x y w h colour opacity
        png = sys.argv[2]; a = sys.argv[3:]
        check(png, {'region': (int(a[0]), int(a[1]), int(a[2]), int(a[3]), a[4], float(a[5]))})
