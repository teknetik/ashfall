import bpy,sys,json,math
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.append(str(H.parents[1]/'.claude/skills/scenario-blender-expert/scripts'));import bx_audit as A
bpy.ops.wm.open_mainfile(filepath=str(H/'domestic.blend'))
for name in ['RD_BalconyHardware_LOD0','RD_BalconyHardware_LOD1']:
 o=bpy.data.objects[name];bm=A._welded(o,True,.000062)[0]
 for p in A._islands(bm,1.0):
  if p['closed'] and p['volume']<0:
   center=sum(p['coords'],p['coords'][0]*0)/len(p['coords']);volume=0
   for ids in p['polys']:
    co=[[float(v) for v in (p['coords'][i]-center)] for i in ids]
    for k in range(1,len(co)-1):
     a,b,c=co[0],co[k],co[k+1];volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
   print(name,'bounds',p['lo'],p['hi'],'world_volume',p['volume'],'centered_volume',volume,'faces',p['faces'],flush=True)
 bm.free()
