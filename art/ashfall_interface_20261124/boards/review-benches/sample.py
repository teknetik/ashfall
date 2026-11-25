import subprocess, sys, re
# usage: sample.py PNG X Y W H [label]   -> text (99th pct luminance) vs background (median) and contrast
def lum(r, g, b):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)
def box(png, x, y, w, h):
    out = subprocess.run(['magick', png, '-crop', f'{w}x{h}+{x}+{y}', '+repage', '-depth', '8', 'txt:-'], capture_output=True, text=True).stdout
    px = []
    for line in out.splitlines()[1:]:
        m = re.search(r'\((\d+),(\d+),(\d+)', line)
        if m:
            r, g, b = map(int, m.groups()); px.append((lum(r, g, b), (r, g, b)))
    px.sort()
    return px
args = sys.argv[1:]
png = args[0]
x, y, w, h = map(int, args[1:5])
px = box(png, x, y, w, h)
n = len(px)
hi = px[int(n * 0.99) - 1]; med = px[n // 2]; lo = px[int(n * 0.05)]
c = (hi[0] + 0.05) / (med[0] + 0.05)
print(f'{" ".join(args[5:])}: text~{hi[1]} bg-median {med[1]} contrast {c:.2f}  (max {px[-1][1]})')
