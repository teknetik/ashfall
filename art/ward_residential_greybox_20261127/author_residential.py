"""Blender finish of the measured residential block, on the existing Ward masonry kit.

Unity coordinates and the tested collision envelope are retained. The model uses
existing VH_/WS_ material names; no texture set is duplicated in the game.
"""
import bpy, json, math, random, sys
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from clean_geometry import clean
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'art/ward_masonry_kit'))
import ward_masonry as W
from ward_masonry import Part,Frame,fill_wall,finalize_parts,AOBaker,DripSet,stone_tint,U,export,tri_count

DOMESTIC='--domestic' in sys.argv
OUT=ROOT/'unity/AthenHill/Assets/AthenHill/Art/ResidentialGreybox20261127/Models'
if DOMESTIC:OUT=ROOT/'unity/AthenHill/Assets/AthenHill/Art/ResidentialDressing20261127/Architecture'
OUT.mkdir(parents=True,exist_ok=True)

def box(part,lo,hi,mat,bevel=.008):
    bid=part.new_block(tint=stone_tint(W.S.LAYOUT) if mat.startswith('VH_Ashlar') else (.5,.5,.5),erode=.002)
    vs,faces=part.box(lo,hi,mat,bid)
    if bevel:part.bevel_edges(list({e for f in faces.values() for e in f.edges}),bevel,1)

def framebox(part,F,u0,u1,y0,y1,d0,d1,mat,bevel=.006):
    bid=part.new_block(tint=(.5,.5,.5),erode=.001)
    vs,faces=F.box(part,u0,u1,y0,y1,d0,d1,mat,bid)
    if bevel:part.bevel_edges(list({e for f in faces.values() for e in f.edges}),bevel,1)

def make_model(lod):
    W.set_state(lod,random.Random(271127),'ResidentialCourts')
    W.reset_materials();W.TINT[:]=[1.02,1.0,.96];W.WEAR['ground_y']=0
    collection=bpy.data.collections.new('Residential_LOD'+str(lod));bpy.context.scene.collection.children.link(collection)
    mas=Part('Residential_Masonry_LOD'+str(lod));trim=Part('Residential_Trim_LOD'+str(lod))
    fittings=Part('Residential_Fittings_LOD'+str(lod),False);glass=Part('Residential_Windows_LOD'+str(lod),False)
    room=Part('Residential_Room_LOD'+str(lod));site=Part('Residential_Site_LOD'+str(lod))
    parts=[mas,trim,fittings,glass,room,site]
    drips=DripSet(base=.15,base_top=9.6,ground_y=0)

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
        if DOMESTIC:courses.extend(v for h in holes for v in h[2:] if 0<v<height-.24)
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

    # Courtyard-facing walls: these provide the close-range architectural standard.
    face('west_court',(-16,0,-72),(0,0,1),(1,0,0),18,9.6,doors=(2.5,7,14),balcony_centers=(11.25,))
    face('east_court',(-2,0,-54),(0,0,-1),(-1,0,0),18,9.6,doors=(12,16),room_door=4,balcony_centers=(15.75,))
    face('south_court',(-16,0,-72),(1,0,0),(0,0,1),14,6.4,doors=(3,10.5))
    # Street-facing elevations and the north end walls.
    face('west_street',(-24,0,-54),(0,0,-1),(-1,0,0),26,9.6,doors=(5,18))
    face('east_street',(6,0,-80),(0,0,1),(1,0,0),26,9.6,doors=(6,19))
    face('north_west',(-24,0,-54),(1,0,0),(0,0,1),8,9.6)
    face('north_east',(-2,0,-54),(1,0,0),(0,0,1),8,9.6,real_windows=True)
    face('rear_west',(-16,0,-80),(-1,0,0),(0,0,-1),8,9.6)
    face('rear_middle',(-2,0,-80),(-1,0,0),(0,0,-1),14,6.4,doors=(7,))
    face('rear_east',(6,0,-80),(-1,0,0),(0,0,-1),8,9.6)
    # The two exposed upper returns above the lower rear wing.
    for x,n in [(-16,(1,0,0)),(-2,(-1,0,0))]:
        F=Frame((x,0,-80),(0,0,1),n)
        fill_wall(mas,F,0,8,[6.4+i*.4 for i in range(9)],[],key=('upper_return',x))
    # Flat roofs, hatch, compact vents and short parapets within the tested height.
    for name,x0,z0,x1,z1,top in [('west',-24,-80,-16,-54,9.6),('east',-2,-80,6,-54,9.6),('rear',-16,-80,-2,-72,6.4)]:
        # The domestic revision seats the roof under the coping with a small perimeter rebate.
        # This prevents the roof edge coinciding with the changed, weathered rear masonry skin.
        inset=.025 if DOMESTIC else 0
        box(fittings,(x0+inset,top-.40,z0+inset),(x1-inset,top-.20,z1-inset),'VH_Roof',.01)
        # Facade copings already close both roof ends.
        cx=(x0+x1)/2;cz=(z0+z1)/2
        box(fittings,(cx-.6,top-.20,cz-.8),(cx+.6,top-.10,cz+.8),'VH_Steel')
        box(fittings,(cx+.9,top-.20,cz+1),(cx+1.5,top-.02,cz+1.7),'WS_PanelDark')
    # Rainwater/service lines on outer corners, mounted to the facade.
    for x,z in [(-24.08,-53.92),(-24.08,-80.08),(6.08,-53.92),(6.08,-80.08)]:
        fittings.tube([(x,9.3,z),(x,1,z),(x+.10,.25,z)],.045,'VH_Steel',8,clamps=1.5,clamp_mat='VH_PaintedSteel')
        for y in [1.0,3.0,6.0,8.5]:box(fittings,(x-.12,y-.035,z-.12),(x+.12,y+.035,z+.12),'VH_Steel',.004)
    # Real room lining, metre UVs and the two north-facing window holes.
    F=Frame((-2,0,-54.25),(1,0,0),(0,0,-1))
    holes=[(1.325,2.675,1,2.25),(5.325,6.675,1,2.25)]
    for y0,y1 in [(0,1),(1,2.25),(2.25,2.9)]:
        for a,b in W.course_intervals(.27,7.73,holes,y0,y1):framebox(room,F,a,b,max(.03,y0),min(2.88,y1),0,.02,'VH_Mortar',0)
    box(room,(5.73,.03,-61.73),(5.75,2.88,-54.27),'VH_Mortar',0)
    box(room,(-1.73,.03,-61.75),(5.73,2.88,-61.73),'VH_Mortar',0)
    for za,zb in [(-61.73,-58.6),(-57.4,-54.25)]:box(room,(-1.75,.03,za),(-1.73,2.88,zb),'VH_Mortar',0)
    box(room,(-1.75,2.2,-58.6),(-1.73,2.88,-57.4),'VH_Mortar',0)
    box(room,(-1.75,.025,-61.75),(5.75,.03,-54.25),'VH_PodiumSlab',0)
    box(room,(-1.75,2.88,-61.75),(5.75,2.9,-54.25),'VH_Mortar',0)
    # Roof-to-floor spine at corners and broad base courses give the block a grounded reading.
    for x0,z0,x1,z1,top in [(-24,-80,-16,-54,9.6),(-2,-80,6,-54,9.6)]:
        for x in [x0,x1]:
            for z in [z0,z1]:
                box(trim,(x-.06,0,z-.06),(x+.06,top-.24,z+.06),'VH_AshlarRough',.015)
    if DOMESTIC:
        # The rear wing meets recessed side-wing skins at two inside corners.
        # Close those junctions with matching stone returns, rather than exposing sky.
        for x in [-16,-2]:
            box(trim,(x-.10,0,-72.10),(x+.10,6.24,-71.90),'VH_AshlarRough',.006)
    # Temporary perimeter and the replacement portals get the same material/UV standard.
    for name,origin,u,n,length in [('west_edge',(-30,0,-86),(0,0,1),(1,0,0),41.5),('east_edge',(16,0,-44.5),(0,0,-1),(-1,0,0),41.5),('south_edge',(-30,0,-86),(1,0,0),(0,0,1),46)]:
        F=Frame(origin,u,n)
        fill_wall(site,F,0,length,[i*.4 for i in range(8)]+[3],[],lmin=.8,lmax=1.5,key=name)
        framebox(site,F,0,length,2.85,3,-.3,.1,'VH_PodiumSlab')
    for lo,hi in [((-30.3,-2.4,-86.3),(-30,0,-44.5)),((16,-2.4,-86.3),(16.3,0,-44.5)),((-30.3,-2.4,-86.3),(16.3,0,-86))]:
        box(site,lo,hi,'VH_AshlarRough',.005)
    # The existing wall lamp now hangs from the new west lintel via a steel strap.
    box(fittings,(-22.10,3.18,-44.01),(-21.90,3.77,-43.97),'VH_Steel',.006)
    # Portal skins face the current city and terrace; the tested massing supplies collision.
    for name,left,right,a,b in [('portal_west',-28,-14,-24,-20),('portal_east',7,14,8.5,12.5)]:
        for north in [True,False]:
            n=(0,0,1 if north else -1);F=Frame((left,0,-44 if north else -45),(1,0,0),n)
            fill_wall(site,F,0,right-left,[i*.4 for i in range(14)]+[5.53],[(a-left,b-left,0,3.6)],key=(name,north))
            for aa,bb in [(a-left-.2,a-left),(b-left,b-left+.2)]:framebox(site,F,aa,bb,0,3.6,-.02,.16,'VH_AshlarRough')
            framebox(site,F,a-left-.2,b-left+.2,3.6,3.85,-.02,.19,'VH_PodiumSlab')
            framebox(site,F,0,right-left,5.3,5.53,-.02,.16,'VH_PodiumSlab')
        # Deep passage reveals close the gap between the two facade skins.
        box(site,(a-.18,0,-45),(a,3.6,-44),'VH_AshlarRough')
        box(site,(b,0,-45),(b+.18,3.6,-44),'VH_AshlarRough')
        box(site,(a,3.6,-45),(b,3.77,-44),'VH_PodiumSlab')
        box(site,(left,5.53,-45),(right,5.56,-44),'VH_PodiumSlab')
    finalize_parts(parts)
    ao=AOBaker(parts,ground_y=0,samples=12 if lod==0 else 6,ground_size=120)
    objects=[p.build(collection,ao=ao,drips=drips,ground_y=0,macro=.075,splash=.3) for p in parts if len(p.bm.faces)]
    cleanup={o.name:clean(o) for o in objects}
    bpy.context.view_layer.update()
    export(objects,OUT/('Residential_LOD'+str(lod)+'.glb'))
    rec={'cleanup':cleanup,'lod':lod,'triangles':tri_count(objects),'objects':len(objects),'materials':sorted({m.name for o in objects for m in o.data.materials}),'ao_rays':ao.rays,'blender':bpy.app.version_string}
    return collection,objects,rec

def main():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    records=[]
    for lod in [0,1]:
        collection,objects,record=make_model(lod);records.append(record)
        print('RESULT '+json.dumps(record),flush=True)
    dest=ROOT/'art/ward_residential_dressing_20261127' if DOMESTIC else HERE
    (dest/'blender-models.json').write_text(json.dumps(records,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'residential-finish.blend'))

if __name__=='__main__':main()
