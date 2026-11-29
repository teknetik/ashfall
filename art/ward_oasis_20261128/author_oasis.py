"""Editable Ward food-stall kit; original geometry, existing Ward material families."""
import bpy,sys,random,math,json
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path[:0]=[str(R/'art/ward_masonry_kit'),str(R/'art/ward_residential_greybox_20261127')]
import ward_masonry as W
from ward_masonry import Part,U,export,tri_count
from author_residential import box
OUT=R/'unity/AthenHill/Assets/AthenHill/Art/Oasis20261128/Models';OUT.mkdir(parents=True,exist_ok=True)

def canopy(name,lod):
 nx,ny=(30,18) if lod==0 else (15,9);vs=[];fs=[];uv=[]
 for j in range(ny+1):
  t=j/ny
  for i in range(nx+1):
   s=i/nx;x=(s-.5)*4.3;z=-1.35+t*3.0
   y=2.92-.28*t-.20*math.sin(math.pi*s)*math.sin(math.pi*t)+.025*math.sin(s*57+t*8)
   vs.append(U((x,y,z)));uv.append((s*4.3,t*3))
 for j in range(ny):
  for i in range(nx):
   a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
 m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update();layer=m.uv_layers.new(name='UVMap')
 for p in m.polygons:
  for k in p.loop_indices:layer.data[k].uv=uv[m.loops[k].vertex_index]
 m.materials.append(W.material('WS_Canvas'));o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
 bpy.context.view_layer.objects.active=o;o.select_set(True);mod=o.modifiers.new('Canvas sewn thickness','SOLIDIFY');mod.thickness=.009;bpy.ops.object.modifier_apply(modifier=mod.name);o.select_set(False)
 return o

def make(lod):
 W.set_state(lod,random.Random(281128),'OasisFood');W.reset_materials()
 col=bpy.data.collections.new('FoodStall_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
 timber=Part('Oasis_StallTimber_LOD'+str(lod));steel=Part('Oasis_StallMetal_LOD'+str(lod));panels=Part('Oasis_StallPaint_LOD'+str(lod))
 for x in [-1.92,1.92]:
  for z in [-1.12,1.48]:
   box(timber,(x-.055,0,z-.055),(x+.055,2.93 if z<0 else 2.66,z+.055),'WS_Deck',.012)
 for z,y in [(-1.12,2.92),(1.48,2.65)]:box(timber,(-2.1,y-.055,z-.06),(2.1,y+.055,z+.06),'WS_Deck',.01)
 # Front counter: separately visible uneven boards, metal corner repairs and shelf.
 for i in range(12):
  x=-1.75+i*.30;top=1.04+(.006 if i%3==0 else 0)
  box(timber,(x,top, .43),(x+.283,top+.055,1.23),'WS_Deck',.007)
  box(panels,(x,.18,1.15),(x+.283,1.025,1.20),'WS_CladTeal' if i%4 else 'WS_ContainerRust',.004)
 for x in [-1.75,1.75]:
  box(timber,(x-.05,0,.49),(x+.05,1.06,.59),'WS_Deck')
  box(timber,(x-.05,0,1.09),(x+.05,1.06,1.19),'WS_Deck')
 for y in [.21,.82]:box(steel,(-1.78,y,1.203),(1.78,y+.04,1.23),'VH_Steel',.003)
 for x in [-1.3,0,1.3]:box(timber,(x-.035,.15,-1.13),(x+.035,2.12,-1.05),'WS_Deck')
 for y in [.45,1.22,1.96]:box(timber,(-1.72,y,-1.15),(1.72,y+.055,-.69),'WS_Deck')
 # Signboard and irregular patches under a visibly sagging canvas canopy.
 box(panels,(-1.47,2.12,1.51),(1.47,2.61,1.57),'WS_ContainerRust',.01)
 for x in [-1.6,1.6]:box(steel,(x-.018,2.58,1.51),(x+.018,2.73,1.55),'VH_Steel',.003)
 objects=[p.build(col,ground_y=0,macro=.17,splash=.42) for p in [timber,steel,panels]]+[canopy('Oasis_Canvas_LOD'+str(lod),lod)]
 export(objects,OUT/('FoodStall_LOD'+str(lod)+'.glb'))
 return {'lod':lod,'triangles':tri_count(objects),'objects':[o.name for o in objects]}
rows=[make(i) for i in range(2)]
bpy.ops.wm.save_as_mainfile(filepath=str(H/'oasis-food-stall.blend'))
(H/'model-audit.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows))
