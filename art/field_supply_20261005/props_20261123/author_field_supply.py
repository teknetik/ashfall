"""Re-author the Field Supply shop only (23 Nov 2026 props overhaul), Blender 5.2 headless.

Run:  ~/.local/state/ward-programme/blender.sh art/field_supply_20261005/props_20261123/author_field_supply.py [-- OUTDIR]
Runs art/hall_district_20260930/author_ward_shops.py for field_supply alone, writing FieldSupply_LOD0/1.glb and
field_supply.json to OUTDIR (default: the Unity Models folder) and the source .blend to OUTDIR (or, for the default, to
this folder as fieldsupply-source.blend) so the hall district's shops-source.blend is not overwritten.
The exterior is re-authored from the unchanged script (same triangles; bevel vertex order can differ between runs).
"""
import sys, types
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "art/hall_district_20260930/author_ward_shops.py"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = Path(args[0]) if args else ROOT / "unity/AthenHill/Assets/AthenHill/Art/WardShops/Models"
blend = (out / "fieldsupply-source.blend") if args else (HERE / "fieldsupply-source.blend")
code = SRC.read_text()
a = 'OUT = ROOT / "unity/AthenHill/Assets/AthenHill/Art/WardShops/Models"'
b = 'filepath=str(HERE / "shops-source.blend")'
assert a in code and b in code
code = code.replace(a, f"OUT = Path({str(out)!r})").replace(b, f"filepath={str(blend)!r}")
code = code.replace('if __name__ == "__main__":', "if True:")
sys.argv = [sys.argv[0], "--", "field_supply"]
mod = types.ModuleType("author_ward_shops")
mod.__file__ = str(SRC)
sys.modules["author_ward_shops"] = mod
exec(compile(code, str(SRC), "exec"), mod.__dict__)
