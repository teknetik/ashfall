"""Karaveen arrival-yard kit. Original editable geometry, existing Ward PBR.

Run only after shared-scene/GPU ownership release, through capped Blender MCP.
World metres are Unity X/Y/Z; each assembly exports independently at two LODs.
"""
import ast,bpy,json,math,random,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path.insert(0,str(R/'art/ward_masonry_kit'))
sys.path.insert(0,str(R/'art/ward_residential_greybox_20261127'))
import ward_masonry as W
from ward_masonry import Part,Frame,fill_wall,finalize_parts,stone_tint,U,export,tri_count
from clean_geometry import clean
_tree=ast.parse((R/'art/ward_residential_greybox_20261127/author_residential.py').read_text())
exec(compile(ast.Module(body=[n for n in _tree.body if isinstance(n,ast.FunctionDef) and n.name in ['box','framebox']],type_ignores=[]),'box-library','exec'))
OUT=H/'staged-models'

def cloth(col,name,x0,x1,z0,z1,y,mat,lod):
    nx,nz=(20,16) if lod==0 else (10,8);vs=[];uv=[];faces=[]
    for j in range(nz+1):
        t=j/nz
        for i in range(nx+1):
            s=i/nx
            sag=.22*math.sin(math.pi*s)*math.sin(math.pi*t)
            vs.append(U((x0+s*(x1-x0),y-.13*t-sag+.017*math.sin(s*43+t*17),z0+t*(z1-z0))))
            uv.append((s*(x1-x0),t*(z1-z0)))
    for j in range(nz):
        for i in range(nx):
            a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],faces);m.update();layer=m.uv_layers.new(name='UVMap')
    for p in m.polygons:
        for k in p.loop_indices:layer.data[k].uv=uv[m.loops[k].vertex_index]
    m.materials.append(W.material(mat));o=bpy.data.objects.new(name,m);col.objects.link(o)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    mod=o.modifiers.new('Sewn canvas thickness','SOLIDIFY');mod.thickness=.009;bpy.ops.object.modifier_apply(modifier=mod.name);o.select_set(False)
    return o

def start(name,lod):
    W.set_state(lod,random.Random('karaveen-'+name),'Karaveen'+name);W.reset_materials();W.WEAR['ground_y']=0
    col=bpy.data.collections.new(name+'_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
    return col,Part(name+'_Masonry_LOD'+str(lod)),Part(name+'_Structure_LOD'+str(lod),False),Part(name+'_Repairs_LOD'+str(lod),False)

def finish(name,lod,col,parts,extras=()):
    finalize_parts(parts)
    obs=[p.build(col,ground_y=0,macro=.12,splash=.38) for p in parts if p.bm.faces]+list(extras)
    audit={o.name:clean(o) for o in obs};export(obs,OUT/(name+'_LOD'+str(lod)+'.glb'))
    return dict(name=name,lod=lod,triangles=tri_count(obs),cleanup=audit)

def shed(name,x0,z0,x1,z1,height,front,lod):
    col,stone,frame,patch=start(name,lod);parts=[stone,frame,patch]
    # Reused corporate plinth survives under a patched, low industrial shelter.
    faces=[('south',(x1,0,z0),(-1,0,0),(0,0,-1),x1-x0),('north',(x0,0,z1),(1,0,0),(0,0,1),x1-x0),('west',(x0,0,z0),(0,0,1),(-1,0,0),z1-z0),('east',(x1,0,z1),(0,0,-1),(1,0,0),z1-z0)]
    for side,o,u,n,length in faces:
        F=Frame(o,u,n)
        if side==front:
            # Broad working entrance: jambs remain, the frontage is open.
            for a,b in [(0,.8),(length-.8,length)]:
                courses=[0,.4,.8,1.2,1.6,2.0,2.4]
                fill_wall(stone,F,a,b,courses,[],key=side+str(a))
                framebox(stone,F,a,b,0,2.4,-.20,.025,'VH_Mortar',.002)
                inner=Frame(F.o-F.n*.20,F.u,-F.n)
                fill_wall(stone,inner,a,b,courses,[],mat='VH_AshlarRough',key=side+'inside'+str(a))
            framebox(frame,F,-.1,length+.1,height-.3,height-.12,-.26,.10,'VH_Steel')
            continue
        base=1.2 if side in ['south','north'] else 1.6
        courses=[i*.4 for i in range(round(base/.4)+1)]
        fill_wall(stone,F,0,length,courses,[],key=side)
        # fill_wall is an exterior veneer. Real cores and inward facings keep
        # the walk-in room opaque and supported from both sides.
        framebox(stone,F,0,length,0,base,-.20,.025,'VH_Mortar',.002)
        inner=Frame(F.o-F.n*.20,F.u,-F.n)
        fill_wall(stone,inner,0,length,courses,[],mat='VH_AshlarRough',key=side+'inside')
        for k in range(math.ceil(length/.72)):
            a=k*.72;b=min(length,a+.70)
            # Long gaps near roof ventilate the shelter. Different salvage sheets
            # overlap at joints; repaired fronts avoid identical house facades.
            top=height-.42-(.24 if k%5==0 else 0)
            framebox(patch,F,a,b,base,top,-.16,-.11,'WS_ContainerRust' if k%4==0 else 'WS_CladTeal',.003)
            for du in [.06,.35,.63]:
                if a+du<b:framebox(patch,F,a+du,a+du+.025,base,top,-.11,-.075,'VH_PaintedSteel',.002)
        for a in [.14,length/2,length-.14]:framebox(frame,F,a-.045,a+.045,0,height,-.2,-.08,'VH_Steel')
        framebox(frame,F,0,length,base-.04,base+.04,-.20,-.06,'VH_Steel')
        if side!=front and length>8:
            framebox(patch,F,length*.35,length*.35+1.65,.55,2.13,-.05,.015,'WS_Deck')
            frame.tube([F.P(length*.35,.6,.05),F.P(length*.35+1.65,2.08,.05)],.035,'VH_Steel',6)
    # Three visible steel roof trusses, patched corrugated roof and skylight strips.
    for z in [z0+.15,(z0+z1)/2,z1-.15]:
        box(frame,(x0-.15,height-.3,z-.05),(x1+.15,height-.16,z+.05),'VH_Steel')
        frame.tube([(x0+.12,height-.82,z),(x1-.12,height-.82,z)],.045,'VH_Steel',8)
        for i in range(4):
            a=x0+.12+i*(x1-x0-.24)/4;b=x0+.12+(i+1)*(x1-x0-.24)/4
            frame.tube([(a,height-.22,z),((a+b)/2,height-.82,z),(b,height-.22,z)],.035,'VH_Steel',8)
        for x in [x0+.12,x1-.12]:
            if abs(z-(z0+z1)/2)<.01 and ((front=='west' and x<x0+.2) or (front=='east' and x>x1-.2)):continue
            box(frame,(x-.055,0,z-.055),(x+.055,height-.16,z+.055),'VH_Steel')
    count=math.ceil((x1-x0+.5)/1.03)
    for i in range(count):
        x=x0-.25+i*1.03;end=min(x+(1.01 if lod==0 else 1.03),x1+.25)
        # A few skylights retain structural ribs; no unsupported floating roof.
        spans=[(z0-.25,z0+1.0),(z0+2.7,z1+.25)] if i%5==2 else [(z0-.25,z1+.25)]
        for za,zb in spans:
            box(patch,(x,height-.1,za),(end,height-.045,zb),'WS_ContainerRust' if i%4==0 else 'VH_PaintedSteel',.003)
            for xx in ([x+.03,x+.28,x+.54,x+.8] if lod==0 else [x+.03,x+.54]):
                if xx<end:box(patch,(xx,height-.045,za),(min(xx+.025,end),height+.005,zb),'VH_Steel',.002)
        if i%5==2:
            for zz in [z0+1.2,z0+1.9,z0+2.55]:box(frame,(x,height-.11,zz-.02),(end,height-.03,zz+.02),'VH_Steel')
    # Gutters, working downpipe and corner stays expose a believable repair.
    frame.tube([(x0-.16,height-.12,z0-.19),(x1+.16,height-.12,z0-.19)],.07,'VH_Steel',8)
    frame.tube([(x1+.12,height-.12,z0-.19),(x1+.12,.32,z0-.19),(x1+.30,.16,z0-.19)],.045,'VH_Steel',8,clamps=1.2)
    for x,s in [(x0+.12,1),(x1-.12,-1)]:
        for z in [z0+.16,z1-.16]:frame.tube([(x,height-1.1,z),(x+s*.8,height-.24,z)],.035,'VH_Steel',8)
    return finish(name,lod,col,parts)

def rest(lod):
    name='RestShade';col,stone,frame,patch=start(name,lod)
    # No enclosing wall. Salvaged posts, irregular canvas patch and low seating.
    for x in [85.5,95.5]:
        for z in [17,28]:
            box(stone,(x-.18,0,z-.18),(x+.18,.18,z+.18),'VH_AshlarRough')
            frame.tube([(x,.1,z),(x,3.2,z)],.065,'WS_Deck',8)
    for z in [17,28]:frame.tube([(85.5,3.2,z),(95.5,3.2,z)],.05,'VH_Steel',8)
    for x in [85.5,95.5]:frame.tube([(x,3.2,17),(x,3.2,28)],.035,'VH_Steel',8)
    extras=[cloth(col,name+'_canvas_LOD'+str(lod),85.25,95.75,16.75,28.25,3.22,'WS_ClothBone',lod),cloth(col,name+'_patch_LOD'+str(lod),90.1,92.6,20,23,3.235,'WS_ClothIndigo',lod)]
    return finish(name,lod,col,[stone,frame,patch],extras)

def cart(lod):
    name='CargoCart';col,stone,frame,patch=start(name,lod)
    # Unpowered caravan trailer, not an interactive vehicle. Local coordinates.
    for x in [-.86,.86]:
        box(frame,(x-.055,.43,-2.0),(x+.055,.56,2.0),'VH_Steel')
    for z in [-1.65,1.4]:frame.tube([(-1.12,.55,z),(1.12,.55,z)],.055,'VH_Steel',8)
    for i in range(12):
        z=-1.95+i*.33;box(patch,(-.94,.56,z),(.94,.64,z+.31),'WS_Deck',.006)
    for x in [-.98,.98]:
        for z in [-1.88,0,1.88]:box(frame,(x-.04,.55,z-.04),(x+.04,1.45,z+.04),'VH_Steel')
        for y in [.7,1.04,1.37]:box(patch,(x-.025,y,-1.96),(x+.025,y+.19,1.96),'WS_Deck')
    box(patch,(-.96,.7,1.94),(.96,1.4,1.99),'WS_CladTeal')
    # Tread tyres, inset rims and real hubs retain volume at pedestrian distance.
    for x in [-1.10,1.10]:
        for z in [-1.55,1.38]:
            direction=1 if x>0 else -1
            frame.tube([(x-.10,.55,z),(x+.10,.55,z)],.54,'WG_Rubber',20 if lod==0 else 12)
            frame.tube([(x+direction*.105,.55,z),(x+direction*.12,.55,z)],.32,'VH_PaintedSteel',16 if lod==0 else 10)
            frame.tube([(x+direction*.12,.55,z),(x+direction*.20,.55,z)],.11,'VH_Steel',10)
    for x in [-.65,.65]:frame.tube([(x,.5,-1.8),(x*.5,.43,-3.5)],.045,'VH_Steel',8)
    frame.tube([(-.32,.43,-3.5),(.32,.43,-3.5)],.04,'VH_Steel',8)
    return finish(name,lod,col,[stone,frame,patch])

def remnants(lod):
    name='BrokenRemnants';col,stone,frame,patch=start(name,lod)
    # Short remnants with obvious breaches; never a district-dividing wall.
    for k,(a,b,h) in enumerate([(65,66.4,.85),(66.4,67.5,1.3),(67.5,68.4,.45),(71.6,72.5,.55),(72.5,74,1.6)]):
        F=Frame((a,0,-7),(1,0,0),(0,0,1));levels=sorted(set([0]+[i*.4 for i in range(1,int(h/.4)+1)]+[h]))
        fill_wall(stone,F,0,b-a,levels,[],key='broken'+str(k))
        fill_wall(stone,Frame((a,0,-7.35),(1,0,0),(0,0,-1)),0,b-a,levels,[],key='brokenBack'+str(k))
    box(patch,(72.4,.75,-7.41),(73.8,1.15,-7.37),'WS_ContainerRust')
    frame.tube([(73,0,-7.7),(73,1.2,-7.32)],.055,'WS_Deck',8)
    return finish(name,lod,col,[stone,frame,patch])

def apron(lod):
    name='ArrivalApron';col,stone,frame,patch=start(name,lod)
    # Texture coordinates come from the metre-scaled authored mesh. Reclaimed
    # stone bands cross compacted sand; a Unity cube's stretched UVs are avoided.
    box(patch,(58,-.22,-28),(98,.016,32),'VH_Sand',0)
    # Begin beyond the existing steel thresholds (which end at X49.0).
    for z in [0,12]:box(patch,(49.05,-.20,z-2.08),(77.9,.025,z+2.08),'VH_PodiumSlab',0)
    box(patch,(77.9,0,-28),(82.1,.025,32),'VH_PodiumSlab',0)
    for x,z,sx,sz in [(62,-14,13,1.2),(62,20.7,14,1.2),(85.7,-23,1.2,14),(85.5,16.6,10,1.2)]:
        box(patch,(x,0,z),(x+sx,.028,z+sz),'VH_PodiumSlab',0)
    # A few uneven repair slabs and metal trench covers explain the yard's use.
    for x,z in [(70,-.9),(79,-18),(79.2,18.5),(60.4,11.2),(78.4,6)]:
        for i in range(4):box(stone,(x+i*.49,.028,z),(x+i*.49+.47,.04,z+.85),'VH_AshlarRough',.006)
    for x,z in [(74,10.8),(79,-5.3)]:
        box(frame,(x,.025,z),(x+1.4,.04,z+.72),'VH_Steel')
        for i in range(5):box(frame,(x+.12+i*.26,.04,z+.08),(x+.15+i*.26,.05,z+.64),'VH_PaintedSteel',.002)
    return finish(name,lod,col,[stone,frame,patch])

def shoulder(lod):
    name='EastShoulder';col,stone,frame,patch=start(name,lod)
    survey=json.loads((H/'saved-terrain-survey.json').read_text())
    for z in range(-28,32,2):
        edge=[a['y'] for a in survey['samples'] if a['x']==98 and z<=a['z']<=z+2 and a['y'] is not None]
        height=max(.7,max(edge,default=0)+.45)
        # This is an external slope support, not a separator between districts.
        F=Frame((97.98,0,z),(0,0,1),(-1,0,0));levels=sorted(set([0]+[i*.4 for i in range(1,int(height/.4)+1)]+[height]))
        fill_wall(stone,F,0,2,levels,[],key='slope'+str(z))
        framebox(stone,F,0,2,-2,0,-.35,0,'VH_AshlarRough',.003)
        if z%6==0:framebox(patch,F,.2,1.7,.25,min(height,.9),.02,.045,'WS_ContainerRust')
    return finish(name,lod,col,[stone,frame,patch])

def main():
    OUT.mkdir(exist_ok=True)
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    rows=[]
    for lod in [0,1]:
        rows.append(shed('PackingShelter',62,-25,75,-15,4.15,'north',lod))
        rows.append(shed('TradeRow',62,22,76,29,3.55,'south',lod))
        rows.append(shed('CartRepair',87,-23,96,-9,4.5,'west',lod))
        rows.extend([rest(lod),cart(lod),remnants(lod),apron(lod),shoulder(lod)])
    bpy.ops.wm.save_as_mainfile(filepath=str(H/'karaveen.blend'))
    (H/'model-audit.json').write_text(json.dumps(rows,indent=2));print('RESULT '+json.dumps(rows),flush=True)
if __name__=='__main__':main()
