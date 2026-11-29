"""Adjoining repair court: Ward masonry kit, three independently culled buildings.
Reuses the accepted block's facade construction; exact opening-height courses retained.
Source metres use Unity X/Y/Z and the kit's normal glTF coordinate conversion.
"""
import bpy,bmesh,ast,json,sys,random,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1]
sys.path[:0]=[str(R/'art/ward_masonry_kit'),str(R/'art/ward_residential_greybox_20261127'),str(R/'art/ward_residential_dressing_20261127')]
import ward_masonry as W
from ward_masonry import Part,Frame,fill_wall,finalize_parts,AOBaker,DripSet,stone_tint,U,export,tri_count
from author_residential import box,framebox
# Extract the reusable function: the legacy author has top-level export side effects.
_domestic=ast.parse((R/'art/ward_residential_dressing_20261127/author_domestic.py').read_text())
exec(compile(ast.Module(body=[n for n in _domestic.body if isinstance(n,ast.FunctionDef) and n.name=='textile'],type_ignores=[]),'textile-library','exec'))
from clean_geometry import clean
DOMESTIC=True
OUT=R/'unity/AthenHill/Assets/AthenHill/Art/RepairCourt20261127/Models';OUT.mkdir(parents=True,exist_ok=True)
BUILDINGS=[('NorthHomes',22,-61,40,-54,6.4),('SouthHomes',22,-80,39,-72,9.6),('Workshop',46,-77,56,-60,4.8)]
def make(name,x0,z0,x1,z1,height,lod):
    W.set_state(lod,random.Random(271129+len(name)),name);W.reset_materials();W.TINT[:]=[1.01,1,.96];W.WEAR['ground_y']=0
    collection=bpy.data.collections.new(name+'_LOD'+str(lod));bpy.context.scene.collection.children.link(collection)
    mas=Part(name+'_Masonry_LOD'+str(lod));trim=Part(name+'_Trim_LOD'+str(lod));fittings=Part(name+'_Fittings_LOD'+str(lod),False);glass=Part(name+'_Windows_LOD'+str(lod),False);room=Part(name+'_Interior_LOD'+str(lod))
    parts=[mas,trim,fittings,glass,room];cloth=[];drips=DripSet(base=.15,base_top=height,ground_y=0)
    def face(name,origin,u,n,length,height,doors=(),room_door=None,real_windows=False,balcony_centers=()):
        # Keep dressed block faces within the tested solid envelope; trims project by a few centimetres.
        o=Vector(origin)-Vector(n)*.075;F=Frame(o,u,n)
        floors=int(round(height/3.2));holes=[];windows=[]
        for floor in range(floors):
            count=max(1,int(round(length/4.3)))
            for k in range(count):
                center=(k+.5)*length/count
                if floor==0 and any(abs(center-d)<1.6 for d in doors):continue
                if floor==0 and room_door is not None and abs(center-room_door)<1.6:continue
                balcony=DOMESTIC and floor==1 and any(abs(center-b)<.01 for b in balcony_centers)
                h=(center-.675,center+.675,floor*3.2 if balcony else floor*3.2+1.0,floor*3.2+2.25)
                holes.append(h);windows.append((h,floor,k))
        for d in doors:holes.append((d-.525,d+.525,0,2.2))
        if room_door is not None:holes.append((room_door-.6,room_door+.6,0,2.2))
        courses=[round(.44*i,3) for i in range(int((height-.24)/.44)+1)]+[height-.24]
        # Cut courses at exact opening heights, so partially removed courses
        # cannot leave sky strips above lintels or below sills.
        if True:courses.extend(v for h in holes for v in h[2:] if 0<v<height-.24)
        courses=sorted(set(courses))
        fill_wall(mas,F,0,length,courses,holes,lmin=.66,lmax=1.3,key=name,depth=.062)
        for h,floor,k in windows:
            a,b,y0,y1=h
            balcony=DOMESTIC and floor==1 and any(abs((a+b)/2-v)<.01 for v in balcony_centers)
            # Recessed reveal, dark metal frame, weathered stone sill and hood.
            framebox(trim,F,a-.11,a,y0-.08,y1+.1,-.13,.10,'VH_Ashlar')
            framebox(trim,F,b,b+.11,y0-.08,y1+.1,-.13,.10,'VH_Ashlar')
            framebox(trim,F,a,b,y0-.13,y0+.015,-.15,.20,'VH_PodiumSlab')
            framebox(trim,F,a-.13,b+.13,y1,y1+.13,-.12,.12,'VH_Ashlar')
            for aa,bb,ya,yb in [(a,a+.045,y0,y1),(b-.045,b,y0,y1),(a+.045,b-.045,y0,y0+.045),(a+.045,b-.045,y1-.045,y1)]:
                framebox(fittings,F,aa,bb,ya,yb,-.20,-.08,'VH_Steel',.003)
            framebox(glass,F,a+.04,b-.04,y0+.04,y1-.04,-.19,-.17,'WS_CladTeal' if balcony else 'WS_ClearGlass' if real_windows and floor==0 else 'WS_Glass',0)
            framebox(fittings,F,(a+b)/2-.018,(a+b)/2+.018,y0+.045,y1-.045,-.17,-.10,'VH_Steel',.002)
            # Open shutters on selected windows; compact folded returns, clear of the street.
            if (floor+k+len(name))%3==0:
                framebox(fittings,F,a-.28,a-.14,y0,y1,-.04,.08,'WS_CladTeal')
                framebox(fittings,F,b+.14,b+.28,y0,y1,-.04,.08,'WS_CladTeal')
                for y in [y0+.18,y1-.22]:
                    framebox(fittings,F,a-.22,a+.03,y,y+.04,-.10,.14,'VH_Steel',.003)
                    framebox(fittings,F,b-.03,b+.22,y,y+.04,-.10,.14,'VH_Steel',.003)
            p0,p1=F.P(a-.15,0,.10),F.P(b+.15,0,.10)
            axis=0 if abs(n[0])>.5 else 2
            drips.add(n,p0[axis],p0[2 if axis==0 else 0],p1[2 if axis==0 else 0],y0-.07,.9,.48)
        for d in list(doors)+([] if room_door is None else [room_door]):
            half=.6 if d==room_door else .525
            for aa,bb in [(d-half-.13,d-half),(d+half,d+half+.13)]:framebox(trim,F,aa,bb,0,2.2,-.14,.13,'VH_AshlarRough')
            framebox(trim,F,d-half-.13,d+half+.13,2.2,2.43,-.14,.16,'VH_Ashlar')
            framebox(fittings,F,d-half-.02,d-half+.025,.015,2.185,-.09,.025,'VH_Steel',.003)
            framebox(fittings,F,d+half-.025,d+half+.02,.015,2.185,-.09,.025,'VH_Steel',.003)
            if d!=room_door:
                framebox(fittings,F,d-half+.025,d+half-.025,.025,2.18,-.12,-.065,'WS_CladTeal')
                framebox(fittings,F,d+.25,d+.29,.9,1.08,-.06,.02,'VH_Brass')
                for y in [.18,1.1,2.0]:framebox(fittings,F,d-half+.06,d+half-.06,y,y+.045,-.065,-.02,'VH_Steel')
            # Small salvaged-metal hood, above the camera's normal walk height.
            framebox(fittings,F,d-.85,d+.85,2.95,3.03,-.02,.6,'VH_PaintedSteel')
        # Storey bands and a restrained coped roof edge.
        for y in [3.2,6.4]:
            if y<height-.3:framebox(trim,F,0,length,y-.055,y+.055,.02,.15,'VH_PodiumSlab')
        framebox(trim,F,-.08,length+.08,height-.24,height-.06,-.04,.16,'VH_Ashlar')
        framebox(trim,F,-.12,length+.12,height-.06,height,-.06,.21,'VH_PodiumSlab')
        return F

    if name!='Workshop':
        length=x1-x0;depth=z1-z0
        # Each row has its own entrances and a different roofline facing the public court.
        front_n=(0,0,-1) if name=='NorthHomes' else (0,0,1)
        F=face(name+'_court',(x1 if front_n[2]<0 else x0,0,z0 if front_n[2]<0 else z1),(-1,0,0) if front_n[2]<0 else (1,0,0),front_n,length,height,doors=(3.1,length-3.1),balcony_centers=(length*.375,) if name=='NorthHomes' else ())
        face(name+'_back',(x0 if front_n[2]<0 else x1,0,z1 if front_n[2]<0 else z0),(1,0,0) if front_n[2]<0 else (-1,0,0),tuple(-v for v in front_n),length,height,doors=(length*.5,))
        face(name+'_west',(x0,0,z1),(0,0,-1),(-1,0,0),depth,height)
        face(name+'_east',(x1,0,z0),(0,0,1),(1,0,0),depth,height)
        box(fittings,(x0+.025,height-.40,z0+.025),(x1-.025,height-.20,z1-.025),'VH_Roof')
        for x in [x0,x1]:
            for z in [z0,z1]:box(trim,(x-.08,0,z-.08),(x+.08,height-.24,z+.08),'VH_AshlarRough')
        # A single supported balcony, with the matching closed full-height door.
        if name=='NorthHomes':
            c=length*.375
            framebox(fittings,F,c-1.25,c+1.25,3.04,3.2,-.05,1.0,'VH_PodiumSlab')
            for u in [c-1.2,c+1.2]:
                fittings.tube([F.P(u,2.4,.015),F.P(u,3.05,.9)],.045,'VH_Steel',8)
                framebox(fittings,F,u-.025,u+.025,3.2,4.27,.92,.98,'VH_Steel')
                framebox(fittings,F,u-.025,u+.025,4.22,4.27,0,.94,'VH_Steel')
            framebox(fittings,F,c-1.25,c+1.25,4.22,4.27,.91,.97,'VH_PaintedSteel')
            framebox(fittings,F,c-1.25,c+1.25,3.3,3.34,.91,.97,'VH_Steel')
            for i in range(11):
                u=c-1.1+i*.22;framebox(fittings,F,u-.012,u+.012,3.34,4.22,.93,.95,'VH_Steel',.002)
            cloth.append(textile(F,name+'_balcony_throw_LOD'+str(lod),c,1,.8,4.273,'WS_ClothIndigo',lod=lod,depth=.98))
        count=round(length/4.3)
        for k in ([0,3] if name=='NorthHomes' else [0,2]):
            c=(k+.5)*length/count
            cloth.append(textile(F,name+'_sill_cloth_'+str(k)+'_LOD'+str(lod),c,.8,1.0,4.218,'WS_ClothMadder' if k==0 else 'WS_ClothBone',lod=lod))
        for x,z in [(x0-.06,z0-.06),(x1+.06,z1+.06)]:
            fittings.tube([(x,height-.4,z),(x,.4,z),(x+.15,.16,z)],.045,'VH_Steel',8,clamps=1.5,clamp_mat='VH_PaintedSteel')
        box(fittings,(x0+2,height-.20,z0+2),(x0+3.3,height-.05,z0+3.3),'VH_Steel')
    else:
        # A genuine walk-in repair bay: 3.2 m wide western opening, no fake dark panel.
        for key,origin,u,n,length,hole in [
            ('west',(x0,0,z1),(0,0,-1),(-1,0,0),z1-z0,(4.4,7.6,0,3.2)),
            ('east',(x1,0,z0),(0,0,1),(1,0,0),z1-z0,None),
            ('north',(x0,0,z1),(1,0,0),(0,0,1),x1-x0,None),
            ('south',(x1,0,z0),(-1,0,0),(0,0,-1),x1-x0,None)]:
            F=Frame(Vector(origin)-Vector(n)*.075,u,n)
            courses=sorted(set([0,.4,.8,1.2,1.6,2,2.4,2.8,3.2,3.6,4,4.4,4.56]))
            fill_wall(mas,F,0,length,courses,[] if hole is None else [hole],key=key)
            framebox(trim,F,0,length,4.56,4.8,-.12,.18,'VH_PodiumSlab')
            if hole:
                a,b,_,_=hole
                for aa,bb in [(a-.2,a),(b,b+.2)]:framebox(trim,F,aa,bb,0,3.2,-.30,.15,'VH_AshlarRough')
                framebox(trim,F,a-.2,b+.2,3.2,3.45,-.3,.2,'VH_PodiumSlab')
                # Rolled steel shutter and a broad metal service awning, tied back with steel struts.
                framebox(fittings,F,a-.2,b+.2,3.46,3.78,-.03,.30,'VH_Steel')
                framebox(fittings,F,a-.8,b+.8,3.38,3.48,0,1.7,'VH_PaintedSteel')
                for t in [a-.7,b+.7]:fittings.tube([F.P(t,4.05,.01),F.P(t,3.4,1.6)],.035,'VH_Steel',8)
        # Interior skins are deliberately thick, shadowed masonry; modest ceiling height.
        box(room,(x0+.3,.025,z0+.3),(x1-.3,.045,z1-.3),'VH_PodiumSlab',0)
        box(room,(x1-.32,.045,z0+.3),(x1-.30,4.48,z1-.3),'VH_Mortar',0)
        box(room,(x0+.3,.045,z0+.3),(x1-.3,4.48,z0+.32),'VH_Mortar',0)
        box(room,(x0+.3,.045,z1-.32),(x1-.3,4.48,z1-.3),'VH_Mortar',0)
        for a,b in [(z0+.3,z1-7.6),(z1-4.4,z1-.3)]:box(room,(x0+.30,.045,a),(x0+.32,4.48,b),'VH_Mortar',0)
        box(room,(x0+.3,3.2,z1-7.6),(x0+.32,4.48,z1-4.4),'VH_Mortar',0)
        box(fittings,(x0+.025,4.5,z0+.025),(x1-.025,4.65,z1-.025),'VH_Roof')
        box(room,(x0+.3,4.46,z0+.3),(x1-.3,4.5,z1-.3),'VH_Steel')
        for z in [z0+2,z0+7,z0+12]:box(fittings,(x0+.25,4.28,z-.07),(x1-.25,4.5,z+.07),'VH_Steel')
        for x in [x0,x1]:
            for z in [z0,z1]:box(trim,(x-.09,0,z-.09),(x+.09,4.6,z+.09),'VH_AshlarRough')
        # Braced, ground-bolted anvil pedestal at the central repair station.
        box(fittings,(51.625,0,-71.675),(52.175,.04,-71.125),'VH_Steel')
        box(fittings,(51.65,.74,-71.65),(52.15,.80,-71.15),'VH_PaintedSteel')
        for x in [51.70,52.10]:
            for z in [-71.60,-71.20]:box(fittings,(x-.025,.04,z-.025),(x+.025,.74,z+.025),'VH_Steel',.004)
        fittings.tube([(51.70,.08,-71.6),(52.10,.70,-71.6)],.025,'VH_Steel',8)
        fittings.tube([(52.10,.08,-71.2),(51.70,.70,-71.2)],.025,'VH_Steel',8)
        # Roof vent and a patched service duct establish an industrial silhouette.
        box(fittings,(50,4.65,-74),(51.4,5.15,-72.5),'WS_PanelDark')
        fittings.tube([(54,4.65,-74),(54,6.2,-74),(53.6,6.2,-74)],.20,'VH_Steel',12,clamps=.8)
    finalize_parts(parts)
    ao=AOBaker(parts,ground_y=0,samples=10 if lod==0 else 5,ground_size=160)
    objects=[p.build(collection,ao=ao,drips=drips,ground_y=0,macro=.075,splash=.3) for p in parts if len(p.bm.faces)]
    for o in cloth:
        for col in list(o.users_collection):col.objects.unlink(o)
        collection.objects.link(o)
    objects+=cloth
    cleanup={o.name:clean(o) for o in objects}
    bpy.context.view_layer.update();export(objects,OUT/(name+'_LOD'+str(lod)+'.glb'))
    return {'building':name,'lod':lod,'triangles':tri_count(objects),'cleanup':cleanup,'materials':sorted({m.name for o in objects for m in o.data.materials})}
def boundary(lod):
    W.set_state(lod,random.Random(271130),'RepairCourtBoundary');W.reset_materials()
    col=bpy.data.collections.new('Boundary_LOD'+str(lod));bpy.context.scene.collection.children.link(col)
    p=Part('Boundary_Masonry_LOD'+str(lod));trim=Part('Boundary_Coping_LOD'+str(lod))
    for name,o,u,n,length in [('east',(60,0,-86),(0,0,1),(-1,0,0),41),('south',(16,0,-86),(1,0,0),(0,0,1),44),('north',(60,0,-45),(-1,0,0),(0,0,-1),44)]:
        F=Frame(o,u,n);fill_wall(p,F,0,length,[i*.4 for i in range(8)]+[3],[],key=name)
        # Both sides have dressed stone; solid volumes remain the measured collision proxies.
        out=Frame(Vector(o)-Vector(n)*.3,u,tuple(-v for v in n));fill_wall(p,out,0,length,[i*.4 for i in range(8)]+[3],[],key=name+'_outside')
        framebox(trim,F,0,length,2.85,3,-.4,.15,'VH_PodiumSlab')
        framebox(trim,F,0,length,-2.4,0,-.30,0,'VH_AshlarRough',.005)
    # Expansion exposes the back of the first block's one-sided perimeter.
    # Finish that newly visible eastern face and close the two cut end reveals.
    for a,b in [(-86,-85.1),(-80.9,-53.1),(-48.9,-45)]:
        F=Frame((16.3,0,a),(0,0,1),(1,0,0));fill_wall(p,F,0,b-a,[i*.4 for i in range(8)]+[3],[],key=('shared',a))
    for z in [-85.1,-80.9,-53.1,-48.9]:
        box(trim,(15.925,0,z-.025),(16.365,3,z+.025),'VH_AshlarRough',.005)
    finalize_parts([p,trim]);objects=[q.build(col,ground_y=0,macro=.07) for q in [p,trim]]
    cleanup={o.name:clean(o) for o in objects};export(objects,OUT/('Boundary_LOD'+str(lod)+'.glb'))
    return {'building':'Boundary','lod':lod,'triangles':tri_count(objects),'cleanup':cleanup,'materials':sorted({m.name for o in objects for m in o.data.materials})}
def main():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    rows=[]
    for spec in BUILDINGS:
        for lod in [0,1]:
            rec=make(*spec,lod);rows.append(rec);print('RESULT '+json.dumps(rec),flush=True)
    for lod in [0,1]:rows.append(boundary(lod))
    (H/'blender-models.json').write_text(json.dumps(rows,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(H/'repair-court.blend'))
if __name__=='__main__':main()
