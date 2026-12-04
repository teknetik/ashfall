"""Rebuild every combat asset export in order (plain python; the SalvageCache FBX conversion needs Blender once).

python3 port/tools/combat/build_assets.py [--fbx]
  --fbx   also re-run the headless Blender FBX -> GLB conversion of SalvageCache.fbx (blender.sh wrapper, CPU only)
Then import: ~/.local/state/ward-programme/unreal-slice/ue_pass.sh combat-assets <tag>
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    if '--fbx' in sys.argv or not (ROOT / 'port/export/combat/cache/SalvageCache_geom.glb').exists():
        c = ROOT / 'port/export/combat/cache'; c.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(Path.home() / '.local/state/ward-programme/blender.sh'), str(HERE / 'fbx_to_glb.py'), '--',
                        str(ROOT / 'unity/AthenHill/Assets/AthenHill/Art/Loot/SalvageCache/SalvageCache.fbx'),
                        str(c / 'SalvageCache_geom.glb'), str(c / 'SalvageCache_fbx.json')], check=True)
    for s in ('build_droids.py', 'validate_droids.py', 'build_fx_weapons.py', 'build_audio.py'):
        subprocess.run([sys.executable, str(HERE / s)], check=True, cwd=HERE)


if __name__ == '__main__':
    main()
