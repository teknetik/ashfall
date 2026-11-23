"""Review renders, CPU Cycles (hlib.setup_render: CPU only, few samples), of the EXPORTED files on the hero rig.
  review.py -- piece <item> [pose=idle:0] [views=back,q_bl,left]        rows: over the plate carrier, bare body
  review.py -- modules [pose=idle:0]   the assault ruck and the belt with every module at its attach empty
  review.py -- motion <item> [poses=walk:25,run:75,clip:aim_95:50] [armour=carrier]
Writes renders/<name>_*.png and a sheet renders/<name>.jpg."""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import gear as G
import bpy
from mathutils import Vector
H = B.H
A = sys.argv[sys.argv.index('--') + 1:]; MODE = A[0]; POS = [a for a in A[1:] if '=' not in a]
OPT = dict(a.split('=', 1) for a in A[1:] if '=' in a)
RES = (int(OPT.get('w', 560)), int(OPT.get('h', 720)))
RUCK_MODS = {'pouch': 'molle_utility_pouch', 'pouch_2': 'molle_ifak_pouch', 'frame': 'molle_utility_pouch', 'molle_1': 'molle_ifak_pouch',
             'molle_2': 'molle_mag_pouch', 'molle_3': 'molle_mag_pouch', 'molle_4': 'molle_utility_pouch', 'molle_5': 'molle_ifak_pouch',
             'molle_6': 'molle_mag_pouch', 'scabbard': 'pack_rifle_scabbard'}
BELT_MODS = {'holster': 'belt_holster', 'pouch': 'belt_med_pouch', 'pouch_2': 'belt_cell_pouch'}
D = B.REND


def hide(o, h):
    o.hide_render = h
    for ch in o.children: ch.hide_render = h


def frame(objs, pad=1.25):
    lo, hi = H.eval_bounds(objs); return (lo + hi) / 2, max(hi.z - lo.z, (hi.x - lo.x) * 0.9, 0.45) * pad


arm, body = H.load_hero()
cam = H.setup_render(RES, int(OPT.get('samples', 16)))
car = B.load_armour(arm, B.CARRIER); vest = B.load_armour(arm, B.VEST); hide(vest, True)
paths = []
if MODE == 'piece':
    # rows: main file over the plate carrier | the _bare file on the bare body | the main file on the bare body
    it = POS[0]; views = OPT.get('views', 'back,q_bl,left').split(',')
    main, _ = G.load_piece(arm, B.OUT / f'BL_{it}.glb')
    bare = G.load_piece(arm, B.OUT / f'BL_{it}_bare.glb')[0] if (B.OUT / f'BL_{it}_bare.glb').exists() else None
    H.set_pose(arm, body, OPT.get('pose', 'idle:0'))
    c, size = frame([main])
    if it == B.BELT: c = Vector((0, 0.0, 1.0)); size = 0.75
    rows = [('carrier', main, True)] + ([('bare', bare, False)] if bare else []) + [('bare_mainfile', main, False)]
    for tag, piece, arm_on in rows:
        hide(car, not arm_on)
        for o in (main, bare):
            if o: o.hide_render = o is not piece
        for v in views:
            paths.append(H.shot(cam, D / 'piece' / f"{it}_{tag}_{v}.png", c, size, v, lens=55))
    H.sheet(paths, D / f'{it}_review.jpg', cols=len(views))
elif MODE == 'modules':
    ruck, re_ = G.load_piece(arm, B.OUT / 'BL_warden_assault_ruck.glb'); belt, be = G.load_piece(arm, B.OUT / 'BL_webbing_belt.glb')
    mods = []
    for sid, mod in RUCK_MODS.items():
        if sid in re_: mods.append(G.load_module(B.OUT / f'BLM_{mod}.glb', re_[sid]))
        else: B.log('NO SOCKET', sid)
    for sid, mod in BELT_MODS.items():
        if sid in be: mods.append(G.load_module(B.OUT / f'BLM_{mod}.glb', be[sid]))
    H.set_pose(arm, body, OPT.get('pose', 'idle:0'))
    c, size = frame([ruck, belt] + mods, 1.15); c = Vector((c.x, c.y, (c.z + 1.0) / 2)); size = max(size, 1.0)
    for v in OPT.get('views', 'back,q_bl,left,q_br,right,front').split(','):
        paths.append(H.shot(cam, D / 'modules' / f'modules_{v}.png', c, size, v, lens=55))
    H.sheet(paths, D / 'modules_on_ruck_and_belt.jpg', cols=3)
elif MODE == 'motion':
    it = POS[0]; mesh, emp = G.load_piece(arm, B.OUT / f'BL_{it}.glb'); hide(car, OPT.get('armour', 'carrier') != 'carrier')
    views = OPT.get('views', 'back,left,q_fr').split(',')
    for pose in OPT.get('poses', 'walk:25,run:75,clip:aim_95:50').split(','):
        H.set_pose(arm, body, pose); c, size = frame([mesh, body], 1.05)
        for v in views:
            paths.append(H.shot(cam, D / 'motion' / f"{it}_{pose.replace(':', '_')}_{v}.png", c, size, v, lens=55))
    H.sheet(paths, D / f'{it}_motion.jpg', cols=len(views))
