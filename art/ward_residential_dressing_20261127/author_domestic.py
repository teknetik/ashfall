"""Two supported balconies and window/rail textiles; static drape, no runtime cloth."""
import bpy,bmesh,json,math,sys,random
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/ward_masonry_kit'));sys.path.insert(0,str(R/'art/ward_residential_greybox_20261127'))
import ward_masonry as W
from ward_masonry import Part,Frame,U,export,tri_count
from author_residential import framebox
from clean_geometry import clean
OUT=R/'unity/AthenHill/Assets/AthenHill/Art/ResidentialDressing20261127/Models';OUT.mkdir(parents=True,exist_ok=True)
BALCONIES=[dict(name='West balcony',origin=(-16,0,-72),u=(0,0,1),n=(1,0,0),center=11.25),dict(name='East balcony',origin=(-2,0,-54),u=(0,0,-1),n=(-1,0,0),center=15.75)]

def textile(F,name,center,width,height,anchor,mat,kind='drape',lod=0,depth=.22):
    verts=[];faces=[];uv=[]
    if kind=='drape':
        nx,ny=(24,28) if lod==0 else (12,14)
        for j in range(ny+1):
            t=j/ny
            for i in range(nx+1):
                q=i/nx;u=center+(q-.5)*width
                if t<.25:
                    a=t/.25;d=-.14+a*(depth+.14);y=anchor+.004*math.sin(math.pi*a)
                else:
                    a=(t-.25)/.75;d=depth+.025+(.018+ .018*a)*math.sin(q*math.pi*10+.4)*a
                    y=anchor-height*a+.015*math.sin(q*math.pi*7)*a*a
                verts.append(U(F.P(u,y,d)));uv.append((q*width,t*(height+.38)))
        for j in range(ny):
            for i in range(nx):
                a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
    else:
        # A single connected garment outline with actual sleeve/leg silhouettes.
        outline=[(-.16,0),(-.30,-.045),(-.54,-.25),(-.40,-.40),(-.29,-.30),(-.27,-.78),(.27,-.78),(.29,-.30),(.40,-.40),(.54,-.25),(.30,-.045),(.16,0),(.10,-.10),(-.10,-.10)] if kind=='shirt' else [(-.29,0),(-.27,-.98),(-.07,-.98),(0,-.35),(.07,-.98),(.27,-.98),(.29,0)]
        for u,y in outline:verts.append(U(F.P(center+u*width,anchor+y*height,depth)));uv.append((u*width,y*height))
        faces=[tuple(range(len(verts)))]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    layer=mesh.uv_layers.new(name='UVMap')
    for f in mesh.polygons:
        for li in f.loop_indices:layer.data[li].uv=uv[mesh.loops[li].vertex_index]
    if kind!='drape':
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.triangulate(bm,faces=list(bm.faces));bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=3 if lod==0 else 1,use_grid_fill=True)
        for v in bm.verts:v.co+=U(F.n)*(.018*math.sin(v.co.z*24+v.co.x*8)*math.sin((anchor-v.co.z)*3))
        bm.to_mesh(mesh);bm.free()
    mesh.materials.append(W.material(mat));sol=ob.modifiers.new('Woven cloth thickness','SOLIDIFY');sol.thickness=.003;sol.offset=0
    bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.modifier_apply(modifier=sol.name)
    mesh=ob.data
    for f in mesh.polygons:f.use_smooth=True
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    for o in bpy.context.selected_objects:o.select_set(False)
    return ob

def make(lod):
    W.set_state(lod,random.Random(271128),'Domestic');W.reset_materials()
    col=bpy.data.collections.new('Domestic_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
    part=Part('RD_BalconyHardware_LOD'+str(lod),False)
    for b in BALCONIES:
        F=Frame(Vector(b['origin'])-Vector(b['n'])*.075,b['u'],b['n']);c=b['center']
        framebox(part,F,c-1.25,c+1.25,3.04,3.2,-.05,1.0,'VH_PodiumSlab')
        for u in [c-1.2,c+1.2]:
            framebox(part,F,u-.025,u+.025,3.18,4.22,.90,.98,'VH_Steel')
            framebox(part,F,u-.025,u+.025,4.22,4.27,-.04,.91,'VH_PaintedSteel')
            # Cantilever diagonal penetrates the wall and supports the deck's outer beam.
            part.tube([F.P(u,2.4,.015),F.P(u,3.05,.9)],.045,'VH_Steel',8)
        framebox(part,F,c-1.25,c+1.25,4.22,4.27,.91,.97,'VH_PaintedSteel')
        framebox(part,F,c-1.25,c+1.25,3.3,3.34,.91,.97,'VH_Steel')
        for i in range(11):
            u=c-1.1+i*.22;framebox(part,F,u-.012,u+.012,3.34,4.22,.93,.95,'VH_Steel',.002)
        for side in [-1,1]:
            for j in range(4):framebox(part,F,c+side*1.2-.012,c+side*1.2+.012,3.34,4.22,.15+j*.2,.17+j*.2,'VH_Steel',.002)
    # Four sill drapes, a striped-width neighbour towel, a higher cloth, and a rail throw.
    cloth=[]
    west=Frame((-16.075,0,-72),(0,0,1),(1,0,0));east=Frame((-1.925,0,-54),(0,0,-1),(-1,0,0));rear=Frame((-16,0,-72.075),(1,0,0),(0,0,1));north=Frame((-24,0,-54.075),(1,0,0),(0,0,1))
    for F,c,w,h,y,mat,name in [(west,2.25,.92,1.04,4.218,'WS_ClothMadder','Madder blanket'),(west,15.75,.66,.87,7.418,'WS_ClothBone','Upper linen'),(east,6.75,.85,1.08,4.218,'WS_ClothIndigo','Indigo towel'),(rear,2.3333,1.1,1.05,4.218,'WS_ClothOchre','Woven ochre blanket'),(north,2,.78,.96,4.218,'WS_ClothBone','North household sheet')]:
        cloth.append(textile(F,'RD_'+name+'_LOD'+str(lod),c,w,h,y,mat,lod=lod))
    cloth.append(textile(west,'RD_BalconyThrow_LOD'+str(lod),11.05,1.0,.84,4.273,'WS_ClothIndigo',lod=lod,depth=.98))
    # Short window lines, supported at both jambs, with two pegs per garment.
    for F,c,kind,mat in [(west,6.75,'shirt','WS_ClothBone'),(east,2.25,'trousers','WS_ClothIndigo'),(rear,7,'shirt','WS_ClothMadder')]:
        for u in [c-.8,c+.8]:
            part.tube([F.P(u,5.0,.04),F.P(u,5.0,.32)],.015,'VH_Steel',8)
        part.tube([F.P(c-.8,5,.32),F.P(c,4.98,.32),F.P(c+.8,5,.32)],.006,'VH_Steel',6)
        for u in [c-.16,c+.16]:framebox(part,F,u-.018,u+.018,4.95,5.04,.305,.34,'VH_Brass',.002)
        cloth.append(textile(F,'RD_'+kind+'_'+str(c)+'_LOD'+str(lod),c,.95,1,4.99,mat,kind,lod,.32))
    part.finalize();ob=part.build(col,ground_y=0,macro=.02);objects=[ob]+cloth
    for ob in cloth:
        for other in list(ob.users_collection):other.objects.unlink(ob)
        col.objects.link(ob)
    for ob in objects:
        clean(ob)
        bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    export(objects,OUT/('Domestic_LOD'+str(lod)+'.glb'))
    return objects

for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
reports=[]
for level in [0,1]:
    objects=make(level);reports.append({'lod':level,'triangles':tri_count(objects),'meshes':len(objects)})
bpy.ops.wm.save_as_mainfile(filepath=str(H/'domestic.blend'));(H/'domestic-models.json').write_text(json.dumps(reports,indent=1));print('RESULT '+json.dumps(reports),flush=True)
