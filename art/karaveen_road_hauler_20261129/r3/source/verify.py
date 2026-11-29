"""Run in a fresh Blender process after the R3 source is saved."""
import json
import runpy
import sys
from pathlib import Path

import bpy

revision = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).resolve() == revision/'road-hauler-r3.blend'
sys.path.insert(0, str(revision/'source'))
import export_hauler
import review_hauler

packed = [i for i in bpy.data.images if i.source == 'FILE' and i.users]
assert packed and all(i.packed_file for i in packed)
runpy.run_path(str(revision/'source/check_hauler.py'), run_name='__main__')
assert json.loads((revision/'review/mechanical-check.json').read_text())['passed']
export_hauler.main()
for scene, views in [('RH_SOURCE', [('front_three_quarter',1), ('cargo_detail',1), ('cab_service',151)]),
                     ('RH_VERIFY_IMPORT', [('front_three_quarter',1)])]:
    review_hauler.setup(scene)
    for name, frame in views:
        review_hauler.render(name, scene, frame)
