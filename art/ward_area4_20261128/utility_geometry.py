"""Original potting shelter, raised beds and stepped retaining walls for Seed court."""
import bpy,random,json,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import author_seed_court as A
from author_seed_court import W,Part,Frame,fill_wall,framebox,box,finalize_parts,clean,export,tri_count,H,OUT

def utility(lod):
 W.set_state(lod,random.Random(281204),'SeedCourtUtility');W.reset_materials()
 col=bpy.data.collections.new('Utility_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
 stone=Part('Utility_Stone_LOD'+str(lod));steel=Part('Utility_Steel_LOD'+str(lod),False)
 # A roofed potting room, north entrance genuinely open at 3.2m width.
 for name,o,u,n,length,holes in [
  ('rear',(97,0,-79),(-1,0,0),(0,0,-1),7,[]),
  ('west',(90,0,-79),(0,0,1),(-1,0,0),6,[]),
  ('east',(97,0,-73),(0,0,-1),(1,0,0),6,[]),
  ('front',(90,0,-73),(1,0,0),(0,0,1),7,[(1.9,5.1,0,2.8)])]:
  F=Frame(o,u,n);courses=[0,.4,.8,1.2,1.6,2,2.4,2.8,3.05]
  fill_wall(stone,F,0,length,courses,holes,key=name)
  # Interior face is deliberately flat lime mortar, with deep masonry entrance reveals.
  inside=Frame(Vector(o)-Vector(n)*.24,u,tuple(-v for v in n))
  for y0,y1 in zip(courses,courses[1:]):
   for a,b in W.course_intervals(0,length,holes,y0,y1):framebox(stone,inside,a,b,y0,y1,0,.015,'VH_Mortar',0)
  if name=='front':
   for a in [1.9,5.1]:framebox(stone,F,a-.06,a+.06,0,2.8,-.25,.06,'VH_AshlarRough')
  framebox(stone,F,0,length,2.98,3.12,-.28,.10,'VH_PodiumSlab')
 # Salvaged, visibly supported shallow metal roof and gutters.
 for z in [-78.9,-76,-73.1]:box(steel,(89.9,2.96,z-.045),(97.1,3.11,z+.045),'VH_Steel')
 for i in range(7):
  x=89.8+i*1.06
  spans=[(-79.2,-78.2),(-75.5,-72.8)] if i in [2,4] else [(-79.2,-72.8)]
  for za,zb in spans:
   box(steel,(x,3.14,za),(x+1.04,3.19,zb),'VH_PaintedSteel' if i%3 else 'WS_CladTeal')
   box(steel,(x+.03,3.19,za),(x+.06,3.22,zb),'VH_Steel',.003)
  if i in [2,4]:
   for zz in [-78.2,-75.5]:box(steel,(x,3.12,zz-.025),(x+1.04,3.23,zz+.025),'VH_Steel',.003)
   for zz in [-77.9,-77.3,-76.7,-76.1]:box(steel,(x,3.15,zz-.015),(x+1.04,3.18,zz+.015),'VH_Steel',.002)
 steel.tube([(97.1,3.06,-79.1),(97.1,.25,-79.1),(97.3,.15,-79.1)],.04,'VH_Steel',8,clamps=1)
 # Rear potting counter and two wall shelves, usable approach down the middle.
 for x in [91.1,95.8]:
  for z in [-78.6,-78]:box(steel,(x-.03,0,z-.03),(x+.03,.84,z+.03),'VH_Steel')
 box(steel,(90.8,.84,-78.8),(96.1,.9,-77.8),'WS_PanelDark')
 for y in [1.5,2.12]:
  box(steel,(90.8,y,-78.94),(96.1,y+.055,-78.58),'VH_PaintedSteel')
  for x in [91.1,93.4,95.8]:steel.tube([(x,y-.28,-78.96),(x,y,-78.62)],.025,'VH_Steel',6)
 # Two off-wall propagation beds with actual hollow rims, dark soil and irrigation.
 for x0,x1 in [(91,92.7),(94,95.7)]:
  for z0,z1 in [(-68.6,-65.5)]:
   box(stone,(x0,0,z0),(x1,.16,z1),'VH_AshlarRough')
   for a,b in [(x0,x0+.14),(x1-.14,x1)]:box(stone,(a,.16,z0),(b,.64,z1),'VH_PodiumSlab')
   for a,b in [(z0,z0+.14),(z1-.14,z1)]:box(stone,(x0+.14,.16,a),(x1-.14,.64,b),'VH_PodiumSlab')
   box(stone,(x0+.14,.16,z0+.14),(x1-.14,.52,z1-.14),'HY_Soil',0)
   steel.tube([(x0+.25,.55,z0+.25),(x0+.25,.55,z1-.25)],.018,'VH_Steel',6)
 finalize_parts([stone,steel]);objects=[p.build(col,ground_y=0,macro=.05) for p in [stone,steel]]
 # Cloth drying line over the beds, edge above head height and supports outside route.
 F=Frame((90.7,0,-69.0),(1,0,0),(0,0,1))
 for i in range(2):
  ob=A.textile(F,'Utility_shade_'+str(i)+'_LOD'+str(lod),1.45+i*2.6,2.45,.6,2.65,'WS_ClothBone' if i==0 else 'WS_ClothIndigo',lod=lod,depth=0)
  for c in list(ob.users_collection):c.objects.unlink(ob)
  col.objects.link(ob);objects.append(ob)
 line=Part('Utility_Line_LOD'+str(lod),False)
 for x in [90.7,96.1]:
  line.tube([(x,0,-69),(x,2.7,-69)],.04,'VH_Steel',8)
  box(line,(x-.12,0,-69.12),(x+.12,.06,-68.88),'VH_Steel')
 line.tube([(90.7,2.7,-69),(96.1,2.65,-69)],.012,'VH_Steel',6)
 line.finalize();objects.append(line.build(col,ground_y=0))
 cleanup={o.name:clean(o) for o in objects};export(objects,OUT/('Utility_LOD'+str(lod)+'.glb'))
 return dict(building='Utility',lod=lod,triangles=tri_count(objects),cleanup=cleanup)

# Stepped top follows the measured rise outside the terrace. No wall changes to earlier areas.
WALLS=[('east-south',(110,0,-86),(0,0,1),(-1,0,0),7,7.8),('east-middle',(110,0,-79),(0,0,1),(-1,0,0),15,6.4),('east-north',(110,0,-64),(0,0,1),(-1,0,0),10,5.5),('east-end',(110,0,-54),(0,0,1),(-1,0,0),9,3.),('south',(86.3,0,-86),(1,0,0),(0,0,1),23.7,7.8),('north',(110,0,-45),(-1,0,0),(0,0,-1),23.7,3.)]
def boundary(lod):
 W.set_state(lod,random.Random(281205),'SeedCourtBoundary');W.reset_materials()
 col=bpy.data.collections.new('Boundary_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
 p=Part('Boundary_Masonry_LOD'+str(lod));trim=Part('Boundary_Coping_LOD'+str(lod))
 for name,o,u,n,length,height in WALLS:
  F=Frame(o,u,n);courses=sorted(set([i*.44 for i in range(int(height/.44)+1)]+[height]))
  fill_wall(p,F,0,length,courses,[],key=name)
  fill_wall(p,Frame(Vector(o)-Vector(n)*.3,u,tuple(-v for v in n)),0,length,courses,[],key=name+'_back')
  framebox(trim,F,0,length,height-.15,height,-.4,.15,'VH_PodiumSlab')
  framebox(trim,F,0,length,-2.4,0,-.3,0,'VH_AshlarRough',.005)
  for a in [0,length]:framebox(trim,F,a-.055,a+.055,0,height,-.31,.03,'VH_AshlarRough')
 for z in [-85.1,-80.9,-53.1,-48.9]:box(trim,(85.925,0,z-.025),(86.365,3,z+.025),'VH_AshlarRough',.005)
 finalize_parts([p,trim]);objects=[q.build(col,ground_y=0,macro=.07) for q in [p,trim]]
 cleanup={o.name:clean(o) for o in objects};export(objects,OUT/('Boundary_LOD'+str(lod)+'.glb'))
 return dict(building='Boundary',lod=lod,triangles=tri_count(objects),cleanup=cleanup)

def main():
 for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
 rows=[]
 for spec in A.BUILDINGS:
  for lod in [0,1]:rows.append(A.make(*spec,lod))
 for lod in [0,1]:rows.extend([utility(lod),boundary(lod)])
 (H/'blender-models.json').write_text(json.dumps(rows,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(H/'seed-court.blend'))
 print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
