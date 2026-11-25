"""WCAG contrast of the kit's lettering tones on its solid backings (board blending, sRGB), worst case over a
white-ish sand pixel (255, 211, 145, the brightest sunlit paving the conversation SPEC measured) and over black."""


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    r, g, b = (lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mix(top, a, under):
    return tuple(round(t * a + u * (1 - a)) for t, u in zip(top, under))


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


tones = {k: hexrgb(v) for k, v in {
    'white': '#EEF2EC', 'white-dim': '#C8DCDF', 'grey': '#A2B1B3', 'cyan': '#8CE6EC', 'cyan-bright': '#CFFBFF',
    'cyan-dim': '#3F7C83', 'cyan-faint': '#23444A', 'amber': '#F2AA45', 'amber-text': '#F4CF8E', 'mint': '#6CD9BF',
    'red': '#F2584C'}.items()}
backings = {
    'bg-panel-deep (0.92)': (hexrgb('#061416'), 0.92),
    'bg-panel (0.84)': (hexrgb('#061416'), 0.84),
    'bg-cell (0.55)': (hexrgb('#061416'), 0.55),
    'bg-raised (0.70)': (hexrgb('#0B262B'), 0.70),
}
sand = (255, 211, 145)
black = (0, 0, 0)
print('%-14s' % 'tone' + ''.join('%22s' % k for k in backings))
for t, rgb in tones.items():
    row = '%-14s' % t
    for name, (col, a) in backings.items():
        worst = min(ratio(rgb, mix(col, a, sand)), ratio(rgb, mix(col, a, black)))
        row += '%22.2f' % worst
    print(row)
# opacity 0.45 (disabled) of white-dim lettering on bg-panel-deep over sand
for t in ('white', 'white-dim', 'cyan'):
    for name, (col, a) in backings.items():
        bg = mix(col, a, sand)
        fg = mix(tones[t], 0.45, bg)
        print('disabled 0.45 %-10s on %-22s %.2f' % (t, name, ratio(fg, bg)))
