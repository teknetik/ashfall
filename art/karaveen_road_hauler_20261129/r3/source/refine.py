"""Apply the R3 exterior edit once, to a copy of the packed R2."""
import math
import sys
from pathlib import Path

import bpy

revision = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).resolve() == revision / 'road-hauler-r2-working-copy.blend'
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.data.scenes['RH_SOURCE']
bpy.context.window.scene = scene
for stale in ('RH_EXPORT', 'RH_VERIFY_IMPORT'):
    old = bpy.data.scenes.get(stale)
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.scenes.remove(old)

sys.path.insert(0, str(revision.parent / 'source'))
import build_hauler as h
h.COL = bpy.data.collections['Road Hauler 02']
assert not any('R3_' in o.name for o in h.COL.objects)
for mat in bpy.data.materials:
    if mat.name.startswith('RH_') and '.' not in mat.name:
        h.S.matdb[mat.name[3:]] = mat

h.PARENT = bpy.data.objects['RH_cab_tilt']
# The sheet-metal sunshield is cranked over the glass. Split the outer skins
# around a recessed dark centre with vertical ribs, as in the reference.
h.profile('R3_brow_backing', [(-3.66,3.16),(-3.22,3.46),(-3.15,3.40),(-3.63,3.10)],
          -1.22,1.22,'steel')
for s in (-1,1):
    a,b = sorted((s*.29,s*1.25))
    h.profile('R3_brow_cheek',[(-3.69,3.13),(-3.65,3.24),(-3.24,3.49),(-3.12,3.45),(-3.26,3.38)],
              a,b,'ivory_lower',.012)
    h.pipe('R3_gutter',[(-3.68,s*1.245,3.15),(-3.21,s*1.245,3.46),(-1.22,s*1.245,3.44)],
           .021,'rust')
    for y in (.45,.86,1.14):
        h.bolt('R3_brow_bolt',(-3.47,s*y,3.354),(-.52,0,.85),.016)
    h.worn_edge('R3_brow_lip',(-3.657,a+.012,3.243),(-3.657,b-.012,3.243),
                (.85,0,.52),(-.52,0,.85),.042,16)
for j in range(-2,3):
    h.pipe('R3_intake_divider',[(-3.63,j*.105,3.188),(-3.27,j*.105,3.434)],.013,'alloy')
# Stepped, riveted roof seam makes the crown legible from the three-quarter
# camera; it belongs to the tilting cab and clears both door hinges.
h.box('R3_roof_seal',(-2.21,0,3.458),(1.46,1.81,.035),'rubber',.014)
h.box('R3_roof_infill',(-2.21,0,3.482),(1.42,1.77,.035),'ivory_lower',.014)
for s in (-1,1):
    for x in (-2.83,-2.19,-1.58):
        h.bolt('R3_roof_rivet',(x,s*.83,3.50),r=.014)
    h.worn_edge('R3_roof_seam',(-2.88,s*.87,3.502),(-1.55,s*.87,3.502),
                (0,-s,0),(0,0,1),.035,23)

# Compressor discharge pipes stay entirely on the removable power module.
h.PARENT = bpy.data.objects['RH_power_core']
for s in (-1,1):
    path = [(-.92,s*.93,2.61),(-.96,s*1.039,2.57),(-.96,s*1.076,2.48),
            (-.96,s*1.076,2.15),(-.91,s*1.076,2.08),(-.81,s*1.076,2.04),
            (-.15,s*1.076,2.04),(-.07,s*1.045,2.08),(-.03,s*.82,2.19)]
    h.pipe('R3_discharge_elbow',path,.048,'rust',20)
    for x in (-.78,-.31,-.15):
        h.cyl('R3_pipe_ferrule',(x-.025,s*1.076,2.04),(x+.025,s*1.076,2.04),.058,'alloy',16)

# Outer canvas wraps carry diagonal creases which subside under the original
# tapes. Leave the spiral ends, straps and underlying rolled cores in place.
h.PARENT = bpy.data.objects['RH_tied_load']
for idx,(x,mat) in enumerate(((1.,'canvas'),(1.6,'bluecloth'))):
    verts,faces=[],[]
    rings,sides=48,56
    for j in range(rings+1):
        y=-.952+1.904*j/rings
        release=1-math.exp(-((abs(y)-.67)/.09)**2)
        end=min(1,(.954-abs(y))/.10)
        for i in range(sides):
            t=math.tau*i/sides
            folds=.010*math.sin(t*7+y*9+idx)+.007*math.cos(t*11-y*15)+.014*math.sin(t*3-y*7)
            radius=.201+end*release*(.040+folds)
            # The longitudinal webbing crosses the crown at z=3.11.
            # Press the cloth beneath it and blend into the free shoulders.
            dx=radius*math.cos(t)
            rise=radius*math.sin(t)
            limit=.208 + 2.0*max(0.,abs(dx)-.050)
            verts.append((x+dx,y,2.89+min(rise,limit)))
    for j in range(rings):
        for i in range(sides):
            a=j*sides+i;b=j*sides+(i+1)%sides
            faces.append((a,a+sides,b+sides,b))
    mesh=bpy.data.meshes.new('R3_canvas_wrap')
    mesh.from_pydata(verts,[],faces);mesh.materials.append(h.S.mat(mat));mesh.update()
    for p in mesh.polygons:p.use_smooth=True
    obj=bpy.data.objects.new('R3_canvas_wrap',mesh);h.COL.objects.link(obj);h.adopt(obj)
bpy.context.view_layer.update()
sys.path.insert(0,str(revision/'source'))
import cab_finish
cab_finish.install(h, bpy)
bpy.context.view_layer.update()
import surface_finish
surface_finish.paint()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(revision/'road-hauler-r3.blend'))
