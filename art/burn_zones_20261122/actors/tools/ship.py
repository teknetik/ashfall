"""Copies build/out/Actors into the Unity project (only these three actors; the unused skink never goes there).
Unchanged files are left alone, so GUIDs and import times are kept. python3 ship.py [--check]"""
import sys, filecmp, shutil, json
from pathlib import Path
H = Path(__file__).resolve().parents[1]
SRC = H / 'build/out/Actors'
DST = H.parents[2] / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Actors'
CLIPS = dict(CinderHound=('idle', 'walk', 'run', 'attack', 'hit', 'death'),
             ScavengerGun=('idle', 'aim', 'attack', 'walk', 'run', 'strafe_left', 'strafe_right', 'hit', 'death'),
             ScavengerBlade=('idle', 'walk', 'run', 'attack', 'hit', 'death'))
files = [Path('actors.json'), Path('Textures/CinderHound_Emission.png')]
for n, cs in CLIPS.items():
    files.append(Path(f'Models/{n}.glb'))
    files += [Path(f'Source/{n}_{c}.glb') for c in cs]
for n in (*CLIPS, 'ScavengerWeapons'):
    files += [Path(f'Textures/{n}_{k}.png') for k in ('BaseMap', 'Normal', 'Mask')]
missing = [str(f) for f in files if not (SRC / f).exists()]
if missing:
    sys.exit(f'missing: {missing}')
stale = [f for f in files if not (DST / f).exists() or not filecmp.cmp(SRC / f, DST / f, False)]
if '--check' not in sys.argv:
    for f in stale:
        (DST / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SRC / f, DST / f)
    stale_after = [f for f in files if not filecmp.cmp(SRC / f, DST / f, False)]
    assert not stale_after, stale_after
size = sum((SRC / f).stat().st_size for f in files)
print('SHIP', len(files), 'files,', len(stale), 'stale' if '--check' in sys.argv else 'copied', f'{size / 1e6:.1f} MB')
