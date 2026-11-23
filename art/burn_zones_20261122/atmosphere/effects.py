"""The fourteen burn-zone effects and their materials, as data.

  python3 effects.py     writes Art/BurnZones/Atmosphere/effects.json

Editor/BurnFxBuilder20261122.cs builds the prefabs from that file and preview.py simulates the same file, so there is
one place to tune. Units are metres, seconds and degrees. +Y of the prefab is the emission axis.

Material colours: `base` is sRGB albedo or tint (hex, optional alpha); the lists are linear HDR values.
Layer keys
  mat, rate, bursts [[time, count]], duration, delay, max, life, speed, size, gravity
  shape {type cone|circle|sphere|hemisphere|box, radius, angle, box [x,y,z], pos, thickness}
  vel [x0,x1,y0,y1,z0,z1] in world space (wind is toward ENE: +X, +Z about 0.38 of it)
  noise [strength, frequency, scroll], damp [speed limit, dampen]
  rot, spin, grow [size over life, evenly spaced], start [two sRGB colours], fade [[t, colour, alpha], ...]
  sheet {tiles, span (sheets per life) or still}, stretch [velocity scale, length scale], flip, order (higher = behind)
  screen [min, max] size as a fraction of the screen, detail (named "(detail)": the first thing to drop)
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Atmosphere/effects.json'
FLAME_FADE = [[0, '#FFFFFF', 0], [.14, '#FFFFFF', 1], [.6, '#FFFFFF', .85], [1, '#FFFFFF', 0]]
PUFF_FADE = [[0, '#FFFFFF', 0], [.15, '#FFFFFF', 1], [.6, '#FFFFFF', .7], [1, '#FFFFFF', 0]]
SPARK_FADE = [[0, '#FFFFFF', 1], [.5, '#FFD0A0', 1], [1, '#C04020', 0]]
EMBER_FADE = [[0, '#FFFFFF', 0], [.06, '#FFFFFF', 1], [.35, '#FFE0C0', .8], [.45, '#FFD0A0', 1], [.8, '#D06030', .7], [1, '#803020', 0]]
ALL = {'tiles': 8, 'span': .5}
JET = {'tiles': 4, 'span': .5}
ATLAS = {'tiles': 4, 'still': True}

M = {}


def flame(name, tex, cool, body, core, occlusion, soft=.35, **more):
    M[name] = dict(shader='BurnFlame', texture=tex, colors=dict(_CoolColor=cool, _BodyColor=body, _CoreColor=core),
                   floats=dict(_Occlusion=occlusion, _SoftDistance=soft, **more.pop('floats', {})), **more)


def lit(name, tex, base, soft=.6, **more):
    floats = dict(_SoftDistance=soft, **more.pop('floats', {}))
    M[name] = dict(shader='BurnSmoke', texture=tex, base=base, floats=floats, **more)


def glow(name, tex, core, halo, occlusion, alt=None, soft=.08, **more):
    M[name] = dict(shader='BurnGlow', texture=tex, colors=dict(_CoreColor=core, _HaloColor=halo, _AltColor=alt or core),
                   floats=dict(_Occlusion=occlusion, _SoftDistance=soft, **more.pop('floats', {})), **more)


flame('BurnFire', 'Flame', [.7, .035, .002], [2.5, .34, .012], [4.6, 1.75, .22], .9, far=[90, 130])
flame('BurnFireball', 'Blast', [.5, .03, .004], [2.8, .4, .015], [7.5, 3.4, .7], .93, soft=.8, near=[.6, 1.6])
flame('BurnJet', 'Jet', [.8, .04, .002], [2.7, .38, .014], [5.2, 2.0, .28], .9, soft=.2)
flame('BurnJetRoot', 'Jet', [.004, .06, 1.1], [.01, .35, 3.2], [.15, 1.2, 4.5], .85, soft=.06, floats=dict(_Erosion=.3))
flame('BurnPilot', 'Flame', [.005, .08, 1.2], [.015, .4, 3.2], [.2, 1.4, 4.6], .85, soft=.04, near=[.12, .35],
      floats=dict(_Erosion=.4))
flame('BurnFlare', 'Flame', [.9, .04, .002], [3.4, .5, .016], [6.5, 2.6, .35], .92, soft=1.0, far=[420, 520],
      floats=dict(_FogResist=.65, _Erosion=.6))
flame('BurnFlareStreak', 'Jet', [.9, .04, .002], [3.4, .5, .016], [5.5, 2.2, .3], .9, soft=1.0, far=[420, 520],
      floats=dict(_FogResist=.65, _Erosion=.55))
flame('BurnFlareRoot', 'Flame', [.9, .04, .002], [3.4, .5, .016], [7, 2.9, .45], .92, soft=1.0, far=[420, 520],
      floats=dict(_FogResist=.65))

lit('BurnSoot', 'Smoke', '#34302D', soft=.8, near=[.6, 2.0], far=[100, 150])
lit('BurnFlareSmoke', 'Smoke', '#262220', soft=1.5, near=[2, 5], far=[300, 420],
    colors=dict(_Emission=[.004, .002, .001]))
lit('BurnGas', 'Gas', '#9B8450', soft=.7, near=[.7, 2.0], far=[70, 110], colors=dict(_Emission=[.014, .0095, .0017]),
    floats=dict(_Wrap=.65, _AO=.6, _Scatter=.35, _Ambient=1.25))
lit('BurnDust', 'Smoke', '#968775', soft=.8, near=[.5, 1.6], floats=dict(_AO=.3, _Wrap=.65, _Scatter=.3))
lit('BurnThread', 'Thread', '#8A7764', soft=.05, colors=dict(_Emission=[.014, .012, .009]), floats=dict(_FlipbookBlend=0, _AO=.2, _Wrap=.8, _Ambient=1.3))
lit('BurnAsh', 'Flakes', '#8C8A86', soft=.05, near=[.35, 1.1], far=[26, 40],
    floats=dict(_FlipbookBlend=0, _AO=.5, _Wrap=.7, _Ambient=1.2))
lit('BurnGrit', 'Grit', '#4A433C', soft=.04, far=[50, 70], floats=dict(_FlipbookBlend=0, _AO=.6))

glow('BurnEmber', 'Streak', [5.0, 1.3, .12], [1.0, .16, .01], .65, far=[55, 80])
glow('BurnSpark', 'Spark', [8, 4.2, 1.2], [1.6, .4, .04], .5, far=[50, 70])
glow('BurnNanite', 'Glint', [.0, 1.1, .95], [.0, .3, .27], .95, alt=[.03, 1.9, 1.75], soft=.1, far=[40, 60],
     floats=dict(_FlipbookBlend=0))


def cone(radius, angle, pos=(0, 0, 0), thickness=1.0):
    return dict(type='cone', radius=radius, angle=angle, pos=list(pos), thickness=thickness)


def circle(radius, pos=(0, 0, 0), thickness=1.0):
    return dict(type='circle', radius=radius, pos=list(pos), thickness=thickness)


def box(x, y, z, pos=(0, 0, 0)):
    return dict(type='box', box=[x, y, z], pos=list(pos))


def ball(kind, radius, pos=(0, 0, 0)):
    return dict(type=kind, radius=radius, pos=list(pos), thickness=1.0)


def layer(name, mat, **kw):
    return dict(name=name, mat=mat, **kw)


E = {}

# A pool fire about 1.2 m in radius: many low licking tongues, a few tall ones and a dark lean of smoke above.
E['Fire'] = dict(loop=True, prewarm=True, layers=[
    layer('Flames', 'BurnFire', rate=19, max=28, life=[.55, .95], speed=[0, .12], size=[.65, 1.1],
          shape=circle(.85, (0, .4, 0)), vel=[.04, .2, .25, .55, .02, .08], rot=[-9, 9], grow=[.6, 1, .85, .5],
          fade=FLAME_FADE, sheet=ALL, flip=True, screen=[0, 1.2]),
    layer('Tall tongues', 'BurnFire', rate=5, max=10, life=[.6, 1.0], speed=[0, .05], size=[1.2, 1.7],
          shape=circle(.35, (0, .72, 0)), vel=[.1, .3, .5, 1.0, .03, .12], rot=[-7, 7], grow=[.65, 1, .8],
          fade=FLAME_FADE, sheet=ALL, flip=True, order=-2, screen=[0, 1.2]),
    layer('Coals', 'BurnEmber', rate=22, max=44, life=[.8, 1.8], speed=[0, .02], size=[.1, .22],
          shape=circle(1.1, (0, .07, 0)), rot=[0, 180], fade=EMBER_FADE, order=-3),
    layer('Smoke', 'BurnSoot', rate=4, max=22, life=[3, 4.6], speed=[0, .1], size=[1.5, 2.2],
          shape=circle(.4, (0, 1.5, 0)), vel=[.35, .6, .65, 1.0, .12, .25], noise=[.18, .3, .2], rot=[0, 360],
          spin=[-14, 14], grow=[.45, .8, 1.3, 1.8], start=['#FFFFFFB8', '#B8B0A880'], fade=PUFF_FADE,
          sheet={'tiles': 8, 'span': .7}, order=8, screen=[0, .7]),
    layer('Embers', 'BurnEmber', detail=True, rate=7, max=22, life=[1.1, 2.4], speed=[.4, 1.0], size=[.03, .05],
          shape=cone(.5, 12, (0, .4, 0)), vel=[.2, .5, .2, .6, .06, .18], noise=[.5, .8, .4], stretch=[.04, 1.6],
          fade=EMBER_FADE, screen=[.0012, .3]),
])

# A narrow pressurised cone along +Y, 2.6 m: blue at the flange, torn orange to the tip.
E['FuelJet'] = dict(loop=True, duration=1, layers=[
    layer('Jet', 'BurnJet', rate=52, max=20, life=[.2, .26], speed=[8, 10.5], size=[.42, .66], shape=cone(.04, 4),
          grow=[.25, .6, .9, 1.15], fade=[[0, '#B0C8FF', 0], [.1, '#FFFFFF', 1], [.65, '#FFFFFF', .95], [1, '#FFFFFF', 0]],
          sheet=JET, stretch=[.03, 1.7], order=2, screen=[0, 1.2]),
    layer('Hot core', 'BurnJet', rate=30, max=10, life=[.1, .15], speed=[9, 11], size=[.13, .22], shape=cone(.02, 1.5, (0, .45, 0)),
          fade=[[0, '#FFFFFF', .4], [.3, '#FFFFFF', 1], [1, '#FFFFFF', .2]], sheet=JET, stretch=[.04, 1.8], order=-2,
          screen=[0, 1]),
    layer('Blue root', 'BurnJetRoot', rate=52, max=12, life=[.07, .12], speed=[6.5, 8], size=[.24, .36], shape=cone(.025, 2),
          fade=[[0, '#FFFFFF', .9], [.6, '#FFFFFF', 1], [1, '#FFFFFF', 0]], sheet=JET, stretch=[.02, 1.5], order=-4,
          screen=[0, 1]),
    layer('Tip smoke', 'BurnSoot', rate=7, max=14, life=[.9, 1.5], speed=[1, 1.8], size=[.5, .8],
          shape=cone(.12, 10, (0, 2.1, 0)), vel=[.2, .4, .7, 1.1, .05, .15], rot=[0, 360], spin=[-40, 40],
          grow=[.4, 1, 1.6], start=['#FFFFFF80', '#FFFFFF55'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .4}, order=8),
    layer('Spits', 'BurnSpark', detail=True, rate=18, max=14, life=[.2, .45], speed=[7, 11], size=[.025, .04],
          shape=cone(.05, 9), gravity=.8, stretch=[.025, 1.2], fade=SPARK_FADE),
])

E['JetPilot'] = dict(loop=True, prewarm=True, duration=1, layers=[
    layer('Pilot', 'BurnPilot', rate=12, max=10, life=[.35, .55], speed=[.02, .06], size=[.22, .32],
          shape=cone(.015, 3, (0, .07, 0)), rot=[-6, 6], grow=[.7, 1, .7], fade=FLAME_FADE, sheet=ALL, flip=True,
          screen=[.004, .5]),
    layer('Root', 'BurnJetRoot', rate=20, max=8, life=[.12, .18], speed=[.7, 1.0], size=[.08, .12], shape=cone(.012, 3),
          fade=FLAME_FADE, sheet=JET, stretch=[.02, 1.6], order=-1),
])

# Seen from the West Gate: a torn banner of flame laid over by the wind, and the long dark plume that marks the pocket.
E['FlareTip'] = dict(loop=True, prewarm=True, duration=10, layers=[
    layer('Banner', 'BurnFlare', rate=20, max=30, life=[.8, 1.3], speed=[.2, .6], size=[2.4, 3.4],
          shape=cone(.3, 10, (.1, 1.1, 0)), vel=[2.8, 4.0, 1.0, 1.7, .9, 1.4], noise=[.4, .5, .5], rot=[-28, 28],
          grow=[.9, 1.0, .75, .4], fade=FLAME_FADE, sheet=ALL, flip=True, order=-3, screen=[.008, 1]),
    # stretched along its own path, so the sheet of flame lies downwind from every side
    layer('Banner streak', 'BurnFlareStreak', rate=10, max=16, life=[.7, 1.1], speed=[0, .2], size=[1.3, 1.9],
          shape=circle(.2, (0, .9, 0)), vel=[3.2, 4.4, 1.2, 1.8, 1.0, 1.5], grow=[.6, 1, .7], fade=FLAME_FADE,
          sheet=JET, stretch=[.15, 1.8], order=-2, screen=[.006, 1]),
    layer('Root flame', 'BurnFlareRoot', rate=6, max=12, life=[.6, .9], speed=[0, .1], size=[2.6, 3.4],
          shape=circle(.25, (0, 1.2, 0)), vel=[.7, 1.2, .5, .9, .25, .45], rot=[-14, 14], grow=[.8, 1, .7],
          fade=FLAME_FADE, sheet=ALL, order=-1, screen=[.006, 1]),
    layer('Plume', 'BurnFlareSmoke', rate=2.8, max=36, life=[9, 12], speed=[0, .3], size=[3.4, 4.6],
          shape=circle(.5, (1.8, 2.3, .6)), vel=[2.0, 2.8, 1.1, 1.6, .7, 1.1], noise=[.45, .12, .1], rot=[0, 360],
          spin=[-7, 7], grow=[.4, .9, 1.5, 2.1, 2.6], start=['#FFFFFFE6', '#D0C8C0B0'],
          fade=[[0, '#FFFFFF', 0], [.06, '#FFFFFF', 1], [.45, '#FFFFFF', .6], [1, '#C8C0B8', 0]],
          sheet={'tiles': 8, 'span': 1}, order=10, screen=[0, .6]),
    layer('Cinders', 'BurnEmber', detail=True, rate=6, max=24, life=[1.5, 3], speed=[.5, 1.5], size=[.1, .18],
          shape=cone(.4, 20, (0, 1.2, 0)), vel=[1.8, 3, .2, 1.4, .6, 1.2], noise=[.8, .5, .3], stretch=[.06, 1.5],
          fade=EMBER_FADE, screen=[.001, .2]),
])

# Slow, ochre and lying on the ground. Not prewarmed: the cloud visibly builds while the grate vents.
E['Gas'] = dict(loop=True, layers=[
    layer('Blanket', 'BurnGas', rate=8.0, max=44, life=[3.6, 5.2], speed=[.03, .22], size=[2.0, 3.0],
          shape=circle(3.0, (0, .4, 0)), vel=[.02, .12, -.03, .04, 0, .05], noise=[.1, .25, .08], rot=[-8, 8],
          grow=[.6, .9, 1.1, 1.25], start=['#FFFFFFD8', '#B8B070C0'],
          fade=[[0, '#FFFFFF', 0], [.16, '#FFFFFF', 1], [.65, '#FFFFFF', .85], [1, '#FFFFFF', 0]],
          sheet={'tiles': 8, 'span': .45}, flip=True, order=4, screen=[0, .55]),
    layer('Vent', 'BurnGas', rate=6, max=20, life=[1.7, 2.5], speed=[.9, 1.3], size=[.9, 1.3],
          shape=cone(.15, 14, (0, .15, 0)), gravity=.045, noise=[.15, .5, .2], rot=[-20, 20], grow=[.4, .9, 1.4, 1.8],
          start=['#FFFFFFE8', '#E0D890D0'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .35}, flip=True, order=2,
          screen=[0, .45]),
])

# Ignited gas, 5 m: a flash, a front racing over the ground, a rolling fireball, then soot and falling cinders.
E['GasBlast'] = dict(loop=False, duration=3, layers=[
    layer('Fireball', 'BurnFireball', bursts=[[0, 14], [.1, 6]], max=20, life=[.45, .9], speed=[3, 6], size=[2.2, 3.4],
          shape=ball('hemisphere', 1.2, (0, .6, 0)), damp=[.8, .12], gravity=-.12, rot=[0, 360], spin=[-60, 60], grow=[.35, 1, 1.2, 1.3],
          fade=[[0, '#FFFFFF', 1], [.4, '#FFFFFF', .95], [1, '#D06040', 0]], sheet={'tiles': 8, 'span': .3}, flip=True,
          order=-2, screen=[0, 1.1]),
    layer('Front', 'BurnJet', bursts=[[0, 26]], max=26, life=[.28, .42], speed=[11, 15], size=[.8, 1.2],
          shape=circle(.4, (0, .35, 0), 0), damp=[3, .1], grow=[.5, 1, .9], fade=FLAME_FADE, sheet=JET,
          stretch=[.06, 1.5], order=-4, screen=[0, 1]),
    layer('Soot', 'BurnSoot', bursts=[[.18, 12]], max=12, life=[2.0, 3.2], speed=[1.2, 2.2], size=[2.0, 2.8],
          shape=ball('hemisphere', 1.6, (0, .6, 0)), damp=[.4, .06], vel=[.3, .6, .6, 1.2, .1, .3], rot=[0, 360],
          spin=[-25, 25], grow=[.5, 1.1, 1.5], start=['#FFFFFFD0', '#C0B8B0A0'], fade=PUFF_FADE,
          sheet={'tiles': 8, 'span': .5}, order=8, screen=[0, 1]),
    layer('Kicked dust', 'BurnDust', bursts=[[.05, 14]], max=14, life=[1.2, 2.0], speed=[3, 5], size=[1.2, 1.8],
          shape=circle(1.0, (0, .3, 0), 0), damp=[.3, .08], rot=[0, 360], grow=[.5, 1.2, 1.6],
          start=['#FFFFFF90', '#FFFFFF60'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .4}, order=6),
    layer('Cinders', 'BurnEmber', detail=True, bursts=[[.05, 50]], max=50, life=[.8, 2.2], speed=[3, 8], size=[.04, .08],
          shape=ball('hemisphere', .8, (0, .4, 0)), gravity=.6, noise=[.4, .7, .3], stretch=[.05, 1.4], fade=EMBER_FADE,
          screen=[.0012, .3]),
])

E['HeatHaze'] = dict(loop=True, haze=True, layers=[])

E['NaniteMotes'] = dict(loop=True, prewarm=True, duration=6, scaling='shape', layers=[
    layer('Glints', 'BurnNanite', rate=28, max=190, life=[4.5, 7], speed=[0, 0], size=[.11, .2],
          shape=box(8, .8, 8, (0, .2, 0)), vel=[.01, .05, .02, .1, 0, .02], noise=[.12, .5, .12], rot=[0, 360],
          spin=[-50, 50],
          fade=[[0, '#FFFFFF', 0], [.1, '#FFFFFF', 1], [.28, '#FFFFFF', .15], [.4, '#FFFFFF', 1], [.58, '#FFFFFF', .3],
                [.72, '#FFFFFF', 1], [1, '#FFFFFF', 0]],
          sheet=ATLAS, screen=[.0022, .2]),
    layer('Pinpricks', 'BurnNanite', detail=True, rate=48, max=150, life=[1.2, 2.8], speed=[0, 0], size=[.05, .1],
          shape=box(8, .5, 8, (0, -.15, 0)), rot=[0, 360],
          fade=[[0, '#FFFFFF', 0], [.3, '#FFFFFF', 1], [.5, '#FFFFFF', .2], [.7, '#FFFFFF', 1], [1, '#FFFFFF', 0]],
          sheet=ATLAS, screen=[.0013, .1]),
])

# The "failing structure" tell: straight threads that fall, broken by a spit of grit every couple of seconds.
E['DustFall'] = dict(loop=True, prewarm=True, duration=2.3, layers=[
    layer('Threads', 'BurnThread', rate=44, max=80, life=[.8, 1.4], speed=[0, 0], size=[.12, .21],
          shape=box(1.7, .04, 1.2), vel=[0, .06, -1.6, -1.1, 0, .03], gravity=.22, stretch=[.16, 4.5],
          start=['#FFFFFFFF', '#3C3631FF'], fade=[[0, '#FFFFFF', 0], [.07, '#FFFFFF', 1], [.8, '#FFFFFF', 1], [1, '#FFFFFF', 0]],
          screen=[.0015, .3]),
    layer('Grit', 'BurnGrit', rate=14, bursts=[[1.3, 18]], max=60, life=[.8, 1.3], speed=[0, 0], size=[.05, .12],
          shape=box(1.5, .04, 1.0), vel=[-.03, .05, -.5, -.2, -.03, .03], gravity=.7, rot=[0, 360], spin=[-260, 260],
          sheet=ATLAS, fade=[[0, '#FFFFFF', 1], [.85, '#FFFFFF', 1], [1, '#FFFFFF', 0]], screen=[.0013, .2]),
    layer('Veil', 'BurnDust', detail=True, rate=2.2, max=12, life=[1.8, 2.8], speed=[0, 0], size=[.7, 1.1],
          shape=box(1.0, .05, .8, (0, -.4, 0)), vel=[.05, .12, -.9, -.6, .02, .05], rot=[0, 360], grow=[.5, 1, 1.4],
          start=['#FFFFFF55', '#FFFFFF38'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .4}, order=6),
])

E['Collapse'] = dict(loop=False, duration=3, layers=[
    layer('Break', 'BurnDust', bursts=[[0, 14]], max=14, life=[1.6, 2.6], speed=[.6, 1.6], size=[1.2, 1.9],
          shape=ball('sphere', 1.1, (0, .3, 0)), damp=[.2, .08], vel=[.2, .4, -.35, .2, .05, .15], rot=[0, 360], spin=[-30, 30],
          grow=[.4, 1, 1.4], start=['#FFFFFFE0', '#C8C0B8B0'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .5},
          order=6, screen=[0, 1]),
    layer('Falling curtain', 'BurnDust', bursts=[[.08, 8], [.25, 8], [.45, 6]], max=22, life=[1.5, 2.4], speed=[0, .3],
          size=[1.2, 2.0], shape=box(3.2, 2.0, 1.8, (0, .7, 0)), vel=[.05, .3, -1.2, -.3, .02, .1], rot=[0, 360],
          grow=[.5, 1.1, 1.6], start=['#FFFFFFD0', '#A89C90A0'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .5},
          order=5, screen=[0, 1]),
    layer('Chunks', 'BurnGrit', bursts=[[0, 50], [.2, 20]], max=70, life=[.8, 1.3], speed=[.5, 2.2], size=[.06, .2],
          shape=ball('sphere', 1.0), gravity=1.2, rot=[0, 360], spin=[-400, 400], sheet=ATLAS,
          fade=[[0, '#FFFFFF', 1], [.9, '#FFFFFF', 1], [1, '#FFFFFF', 0]]),
    layer('Threads', 'BurnThread', detail=True, bursts=[[.2, 20], [.6, 18], [1.1, 14]], max=52, life=[.7, 1.2], speed=[0, 0],
          size=[.08, .14], shape=box(3.0, .05, 1.6, (0, 1.6, 0)), vel=[0, .08, -2.4, -1.4, 0, .04], gravity=.3, stretch=[.18, 4],
          fade=FLAME_FADE),
])

# Follows the player in world space. A thin far field, and a few flakes near enough to have a shape.
E['AshField'] = dict(loop=True, prewarm=True, duration=10, scaling='shape', follows=True, layers=[
    layer('Field', 'BurnAsh', rate=75, max=720, life=[7, 10], speed=[0, 0], size=[.07, .14],
          shape=box(36, 7, 36, (-3, 4.6, -1.2)), vel=[.45, .85, -.5, -.26, .16, .32], noise=[.16, .4, .1],
          rot=[0, 360], spin=[-90, 90], start=['#FFFFFFF0', '#4A4846F0'],
          fade=[[0, '#FFFFFF', 0], [.1, '#FFFFFF', 1], [.85, '#FFFFFF', 1], [1, '#FFFFFF', 0]],
          sheet=ATLAS, screen=[.0032, .03]),
    layer('Near flakes', 'BurnAsh', detail=True, rate=18, max=120, life=[4.5, 6.5], speed=[0, 0], size=[.09, .17],
          shape=box(14, 4, 14, (-1.5, 2.8, -.6)), vel=[.4, .8, -.45, -.22, .14, .3], noise=[.3, .6, .15],
          rot=[0, 360], spin=[-140, 140], start=['#FFFFFFF8', '#575553F8'],
          fade=[[0, '#FFFFFF', 0], [.12, '#FFFFFF', 1], [.85, '#FFFFFF', 1], [1, '#FFFFFF', 0]],
          sheet=ATLAS, screen=[.004, .05]),
])

E['EmberColumn'] = dict(loop=True, prewarm=True, layers=[
    layer('Embers', 'BurnEmber', rate=11, max=44, life=[1.8, 3.6], speed=[.5, 1.1], size=[.035, .065],
          shape=cone(.35, 8), vel=[.12, .4, .2, .65, .04, .15], noise=[.55, .7, .3], stretch=[.04, 1.7],
          fade=EMBER_FADE, screen=[.0014, .2]),
])

E['WorkSparks'] = dict(loop=False, duration=.5, layers=[
    layer('Sparks', 'BurnSpark', bursts=[[0, 22], [.08, 10], [.17, 7]], max=40, life=[.25, .6], speed=[2.2, 5.5],
          size=[.014, .024], shape=cone(.03, 38), gravity=1.4, stretch=[.03, 1.3], fade=SPARK_FADE, screen=[.001, .2]),
    layer('Hot bits', 'BurnEmber', detail=True, bursts=[[.02, 6]], max=8, life=[.5, .9], speed=[1, 2.2], size=[.035, .06],
          shape=cone(.03, 30), gravity=1.2, stretch=[.02, 1.2], fade=EMBER_FADE),
])

E['WorkDust'] = dict(loop=False, duration=.8, layers=[
    layer('Dust', 'BurnDust', bursts=[[0, 7], [.15, 3]], max=10, life=[.8, 1.4], speed=[.4, 1.0], size=[.4, .65],
          shape=cone(.08, 35), damp=[.12, .08], vel=[.1, .2, .02, .12, .03, .08], rot=[0, 360], spin=[-40, 40],
          grow=[.4, 1, 1.4], start=['#FFFFFFC8', '#D0C8C090'], fade=PUFF_FADE, sheet={'tiles': 8, 'span': .35}, order=4),
    layer('Bits', 'BurnGrit', bursts=[[0, 14]], max=14, life=[.4, .7], speed=[1.2, 2.6], size=[.03, .06],
          shape=cone(.05, 35), gravity=1.3, rot=[0, 360], spin=[-300, 300], sheet=ATLAS,
          fade=[[0, '#FFFFFF', 1], [.8, '#FFFFFF', 1], [1, '#FFFFFF', 0]]),
])

if __name__ == '__main__':
    OUT.write_text(json.dumps({'materials': M, 'effects': E}, indent=1) + '\n')
    print('wrote', OUT, len(M), 'materials', len(E), 'effects')
    for name, e in E.items():
        steady = sum(l.get('rate', 0) * sum(l['life']) / 2 + sum(b[1] for b in l.get('bursts', [])) for l in e['layers'])
        print('  %-12s %d systems, max %4d, typical %4d' % (name, len(e['layers']), sum(l['max'] for l in e['layers']), steady))
