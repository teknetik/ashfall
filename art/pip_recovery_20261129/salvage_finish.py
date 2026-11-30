"""Bake Pip's fitted box-projection charts to glTF base colour, metal/rough and normal maps.

Run from build_pip.py. Chart coordinates are metres in the robot's standing frame.
Paint loss, oxidation, grease and dust drive the metal and roughness channels independently.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

SIZE = 2048
GUTTER = 6
AXES = ((1, 2), (0, 2), (0, 1))
# Intact surface sRGB, substrate type. Metal is exposed only where the coating actually breaks.
FINISH = {
    'porcelain': ((178, 166, 133), 'enamel'),
    'repair': ((53, 105, 99), 'enamel'),
    'iron': ((132, 133, 123), 'steel'),
    'gunmetal': ((73, 78, 75), 'steel'),
    'copper': ((149, 100, 62), 'copper'),
    'rubber': ((47, 50, 46), 'rubber'),
    'wrap': ((144, 117, 73), 'cloth'),
}
DENSITY = {'enamel': 2350, 'cloth': 1950, 'steel': 1500, 'copper': 1500, 'rubber': 1050}


def pack(charts):
    """Shelf-pack at the highest density that fits, leaving a mip gutter on every side."""
    for factor in np.arange(1.0, .19, -.025):
        layouts = {}
        for ident, chart in charts.items():
            points = np.array([p for face in chart['faces'] for p in face])
            lower, upper = points.min(0), points.max(0)
            density = DENSITY[FINISH[chart['mat']][1]] * factor
            width, height = np.maximum(3, np.ceil((upper-lower)*density).astype(int) + 1)
            layouts[ident] = dict(lower=lower.tolist(), density=density, w=int(width)+2*GUTTER,
                                  h=int(height)+2*GUTTER)
        x = y = row = 0
        for rect in sorted(layouts.values(), key=lambda r: (-r['h'], -r['w'])):
            if x + rect['w'] > SIZE:
                x, y, row = 0, y + row, 0
            rect['x'], rect['y'] = x, y
            x += rect['w']
            row = max(row, rect['h'])
        if y + row <= SIZE:
            return layouts
    raise ValueError('Surface charts exceed the atlas budget')


def cloud(rng, shape, px, py=None):
    """Smooth signed noise at a physical scale, with independent horizontal and vertical periods."""
    h, w = shape
    py = px if py is None else py
    small = np.clip(rng.normal(127, 50, (max(3, math.ceil(h/py)+1), max(3, math.ceil(w/px)+1))), 0, 255)
    image = Image.fromarray(small.astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC)
    return (np.asarray(image, dtype=np.float32)-127)/52


def ramp(value, low, high):
    return np.clip((value-low)/(high-low), 0, 1)


def mix(color, target, amount):
    a = np.asarray(amount, dtype=np.float32)[..., None]
    return color*(1-a) + np.asarray(target, dtype=np.float32)*a


def bake(ident, chart, rect):
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(ident.encode()).digest()[:8], 'little'))
    h, w, d = rect['h'], rect['w'], rect['density']
    y, x = np.mgrid[:h, :w]
    lower = np.array(rect['lower'])
    # Rows increase upward in this local chart. The finished sheet is flipped once for PNG.
    u, v = (x-GUTTER)/d + lower[0], (y-GUTTER)/d + lower[1]
    mask_image = Image.new('L', (w, h))
    draw = ImageDraw.Draw(mask_image)
    for face in chart['faces']:
        xy = np.round((np.asarray(face)-lower)*d + GUTTER).astype(int)
        draw.polygon([tuple(p) for p in xy], fill=255)
    mask = np.array(mask_image) > 0
    edge = (distance_transform_edt(mask)-.5)/d
    axis = int(chart['axis'])
    vertical = axis != 2
    z = v if vertical else np.full_like(v, chart['z'])
    base, kind = FINISH[chart['mat']]
    broad = cloud(rng, (h,w), max(2,d*.039))
    fleck = cloud(rng, (h,w), max(1.5,d*.0033))
    medium = cloud(rng, (h,w), max(2,d*.012))
    grit = rng.normal(0, 1, (h,w)).astype(np.float32)
    scratch = Image.new('L', (w,h))
    pen = ImageDraw.Draw(scratch)
    for _ in range(int(w*h/(d*d)*1450)):
        sx, sy = rng.integers(w), rng.integers(h)
        size = rng.uniform(.003,.032)*d
        dx, dy = size*rng.uniform(.15,.9), size*rng.uniform(-1,.2)
        pen.line((sx,sy,sx+dx,sy+dy),fill=int(rng.integers(70,239)),width=max(1,round(d*.0006)))
    scores = np.asarray(scratch)/255.
    # Water tracks follow gravity on side walls. Broad flat plates retain islands of their old paint.
    streak = np.maximum(cloud(rng,(h,w),max(2,d*.0035),max(3,d*.064))+.18, 0) if vertical else 0
    tide = ramp(.123-z + broad*.017 + medium*.007, -.010, .075)
    bottom = ramp((h-GUTTER-y)/(max(1,h-2*GUTTER)), .36, 1) if vertical else .15
    chipfield = (.56*broad + .34*medium + .20*fleck + .10*grit
                 + 1.58*np.exp(-np.maximum(0,edge)/.0035) + .24*bottom)
    soot = ramp(.46*broad+.35*medium+.28*streak+.27*bottom, -.24, 1.08)
    oxide = np.clip(115+17*medium+9*grit, 60, 170)
    rust = np.stack((oxide, oxide*.54+3, oxide*.30+5), axis=-1)
    if kind == 'enamel':
        chip = ramp(chipfield,.62,.77)
        primer = ramp(chipfield,.47,.60)
        bright = chip*ramp(.7*fleck+.5*medium-np.maximum(0,edge)*185, .52,1.15)
        color = mix(base,(91,83,66),soot*.68)
        color = mix(color,(85,74,64),primer)
        color = mix(color,rust,chip)
        color = mix(color,(139,139,125),bright*.87)
        metal = .08 + chip*.20 + bright*.58
        rough = .62 + soot*.20 + chip*.10 - bright*.32
        relief = -.16*chip - .11*scores + .04*fleck
    elif kind in ('steel','copper'):
        oxidation = ramp(.50*broad+.38*medium+.20*fleck+.28*bottom, -.38,.68)
        polish = ramp(1-np.maximum(0,edge)*155+.28*fleck, .61, 1.18)
        if kind == 'copper':
            rust = mix((79,51,37),(65,90,77),ramp(broad,.35,1.0))
        color = mix(base,rust,oxidation*.83)
        color = mix(color,(144,136,111) if kind=='copper' else (153,153,140),polish*.53)
        metal = .82 - .63*oxidation + .13*polish
        rough = .42 + .40*oxidation - .12*polish
        relief = .14*oxidation + fleck*.056
    else:
        fiber = np.sin((x+y*.27)*2.1)*np.sin((y-x*.22)*1.4) if kind=='cloth' else .0
        color = mix(base,(55,52,46),ramp(broad*.6+bottom*.2, -.7,.7)*.73)
        color = color + np.asarray(fiber)[...,None]*7
        metal = np.zeros((h,w))
        rough = np.full((h,w), .93 if kind=='cloth' else .83)
        relief = .05*fleck + .075*fiber
    # Dark old grease under drips and dry buff silt on soles and raised surfaces.
    oil = ramp(.30*streak + .44*medium + .18*broad + .24*bottom, .28, .96)*.57
    dust = np.clip(.60*tide + .19*ramp(medium+fleck*.3,-.2,1.1) + (.09 if axis==2 and chart['positive'] else 0),0,.86)
    # Local history on top of the general exposure. These stains cross material
    # boundaries in model space and stop at the assembly on which the failure occurred.
    joint = chart.get('joint')
    scorch = np.zeros_like(u)
    if joint in ('Chassis','Head','KneeL'):
        hotspot,extent = {
            'Chassis': ((.081,-.087,.915),(.068,.063,.065)),
            'Head': ((.024,-.154,1.147),(.031,.041,.033)),
            'KneeL': ((.128,-.052,.331),(.043,.047,.059)),
        }[joint]
        a,b = AXES[axis]
        radius = np.sqrt(((u-hotspot[a])/extent[a])**2+((v-hotspot[b])/extent[b])**2)
        scorch = ramp(1-radius+.12*medium+.047*fleck,.02,.80)
        if joint == 'KneeL':
            oil = np.maximum(oil,scorch*.70)
            scorch *= .28
        color = mix(color,(41,36,33),scorch*.82)
    color = mix(color,(42,39,32),oil)
    color = mix(color,(129,109,79),dust)
    if chart.get('joint','').startswith('Ankle'):
        # Compacted oily dirt sticks above the sole, especially on the dragged foot.
        dragged = .018 if chart['joint']=='AnkleR' else .009
        crust = ramp(.020+dragged+.010*medium+.007*fleck-z,-.004,.019)
        color = mix(color,(62,55,42),crust*.84)
    color = mix(color,(139,132,113),scores*.47)
    color += (grit*3.1+fleck*3.7+medium*3.1)[...,None]
    rough = np.clip(rough-oil*.22+scorch*.08+dust*.14+grit*.025,.26,.98)
    metal = np.clip(metal*(1-dust)*(1-oil),0,1)
    orm = np.stack((np.ones_like(metal),rough,metal),axis=-1)*255
    height = gaussian_filter(relief + .08*grit + .10*dust - scores*.25, .55)
    dy, dx = np.gradient(height)
    n = np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    n /= np.linalg.norm(n,axis=-1)[...,None]
    normal = (n*.5+.5)*255
    # Dilate actual surface colours over their gutter so filtered mips have usable neighbours.
    outside = ~mask
    if outside.any() and mask.any():
        near = distance_transform_edt(outside,return_distances=False,return_indices=True)
        for data in (color,orm,normal):
            data[outside] = data[near[0][outside],near[1][outside]]
    return [np.clip(a,0,255).astype(np.uint8) for a in (color,orm,normal)]


def main(folder):
    charts = json.loads((folder/'charts.json').read_text())
    layout = pack(charts)
    atlases = [Image.new('RGB',(SIZE,SIZE),c) for c in ((87,77,62),(255,193,33),(128,128,255))]
    for ident, chart in charts.items():
        rect = layout[ident]
        for sheet, pixels in zip(atlases, bake(ident,chart,rect)):
            sheet.paste(Image.fromarray(pixels),(rect['x'],rect['y']))
    for sheet, name in zip(atlases, ('Colour','RoughMetal','Normal')):
        sheet.transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(folder/f'Pip-{name}.png',compress_level=4)
    (folder/'layout.json').write_text(json.dumps(dict(size=SIZE,gutter=GUTTER,charts=layout)))
    print(f'Baked {len(charts)} fitted charts at {SIZE} square',flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
