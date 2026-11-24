"""Thrown slipware and its rush packing at the Karaveen carriage."""
import math
import random
import sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import TAU,part,path,box,bar,foot,pipe
from washes import heart
from exploration import wood,brass,ochre,madder,indigo
slip="BO_CaravanSlipware"
kit.mats[slip]=bpy.data.materials.new(slip)
kit.mats[slip].diffuse_color=(.61,.32,.16,1)
jar_profile=[(0,.112),(.021,.137),(.041,.125),(.063,.125),(.123,.174),(.201,.240),
             (.322,.298),(.455,.326),(.586,.320),(.697,.286),(.755,.237),(.798,.168),
             (.832,.115),(.885,.113),(.907,.132),(.923,.135),(.932,.122)]
bowl_profile=[(0,.147),(.021,.158),(.038,.137),(.061,.183),(.103,.249),
              (.158,.307),(.224,.355),(.285,.389),(.302,.394),(.317,.387)]


def thrown(name,base,profile,scale,seed,uv_height=None,collide=False):
    # A full revolving wall folds over the lip and down to an interior floor. The footring stands proud.
    h=profile[-1][0];thickness=.009 if h<.5 else .014
    rings=[(z,r) for z,r in profile]
    rings += [(z,max(.012,r-thickness)) for z,r in reversed(profile[2:])]
    rings += [(profile[2][0],.008)]
    base=Vector(base);vs=[];uv=[];faces=[];n=72
    for k,(z,r) in enumerate(rings):
        for j in range(n+1):
            a=TAU*j/n
            # A slight lean and broad wheel wobble survive the wet clay and the kiln.
            wobble=.009*math.sin(3*a+seed+.8*z)+.003*math.cos(9*a+2*z+seed)
            slip_z=z+.0018*math.sin(3*a+seed)*min(z/.13,1)
            vs.append(base+scale*Vector((r*(1+wobble)*math.cos(a)+.007*z*math.cos(seed),
                                         r*(1+wobble)*math.sin(a)+.007*z*math.sin(seed),slip_z)))
            v=z/h if uv_height is None else uv_height(z/h)
            uv.append((j/n, v if k<len(profile) else .13+.076*z/h))
        if k:
            for j in range(n):
                b=(k-1)*(n+1)+j
                faces.append((b,b+1,b+n+2,b+n+1))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((len(rings)-1)*(n+1),(len(rings)-1)*(n+1)+n)))
    obj=part(name,vs,faces,slip,smooth=True,collision=collide)
    for loop in obj.data.loops:
        obj.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]
    return obj


def ribbon_handle(base,angle,scale):
    origin=Vector(base);out=Vector((math.cos(angle),math.sin(angle),0))
    side=Vector((-out.y,out.x,0))
    profile=[(.263,.682,.044),(.307,.707,.035),(.318,.762,.030),(.314,.831,.026),
             (.282,.899,.026),(.230,.920,.030),(.159,.904,.034),(.115,.881,.044)]
    vs=[];faces=[];uv=[]
    for k,(r,z,w) in enumerate(profile):
        a,b=profile[max(0,k-1)],profile[min(k+1,len(profile)-1)]
        dr=b[0]-a[0];dh=b[1]-a[1];norm=math.hypot(dr,dh)
        normal=(out*dh-Vector((0,0,dr)))/norm
        for j in range(17):
            theta=TAU*j/16
            offset=side*(w*math.cos(theta))+normal*(.014*math.sin(theta))
            vs.append(origin+scale*(r*out+Vector((0,0,z))+offset))
            uv.append((j/16,.771+.092*k/(len(profile)-1)))
        if k:
            for j in range(16):
                i=(k-1)*17+j
                faces.append((i,i+17,i+18,i+1))
    out_obj=part("Pulled strap handle",vs,faces,slip,smooth=True)
    for l in out_obj.data.loops:out_obj.data.uv_layers.active.data[l.index].uv=uv[l.vertex_index]


def amphora(base,scale,seed):
    thrown("Banded water jar",base,jar_profile,scale,seed,collide=True)
    for theta in (seed,seed+math.pi):ribbon_handle(base,theta,scale)


def coir_ring(base,radius,seed):
    rng=random.Random(seed);base=Vector(base)
    # Three twisted rush bundles form a genuine open doughnut under the jar's narrow foot.
    for strand in range(3):
        vs=[];faces=[];steps=64
        for i in range(steps):
            a=TAU*i/steps
            twist=14*a+strand*TAU/3
            radial=Vector((math.cos(a),math.sin(a),0));up=Vector((0,0,1))
            centre=base+radial*(radius+.010*math.cos(twist))+up*.008*math.sin(twist)
            for j in range(6):
                phase=TAU*j/6
                vs.append(centre+.013*(radial*math.cos(phase)+up*math.sin(phase)))
        for i in range(steps):
            for j in range(6):
                faces.append((6*i+j,6*((i+1)%steps)+j,6*((i+1)%steps)+(j+1)%6,6*i+(j+1)%6))
        part("Braided rush strand",vs,faces,heart,fine=strand>0,smooth=True)
    for j in range(6):
        a=j*TAU/6+rng.uniform(-.04,.04)
        radial=Vector((math.cos(a),math.sin(a),0))
        p=base+radius*radial
        path("Linen cord keeper",[p+radial*.026*math.cos(i*TAU/8)+Vector((0,0,.027*math.sin(i*TAU/8))) for i in range(9)],.004,"WG_BonePaint",fine=True)


def jar_pair():
    kit.kit["collision_ratio"]=.085
    # The first jar travels sealed, the second stands open for a look into its neck.
    for x,y,s,heading in [(-.32,.09,1.0,.27),(.34,-.08,.78,1.44)]:
        z=.019
        coir_ring((x,y,z+.09*s),.165*s,17)
        amphora((x,y,z),s,heading)
        if s==1:
            kit.lathe("Turned wood stopper",(x,y,z+.89),(0,0,1),[(0,.100),(.038,.116),(.055,.128),(.062,.122)],wood,40)


def nested_bowls():
    kit.kit["collision_ratio"]=.13
    for i in range(4):
        scale=1-i*.064
        thrown("Nested open bowl",(-.002*i,.009*i,.012+i*.046),bowl_profile,scale,55+i,
               uv_height=lambda t:.17+.66*t,collide=i==0)
    coir_ring((0,0,.050),.166,44)


def pottery_sherds():
    kit.kit["collision_ratio"]=.15
    from mathutils import Matrix
    # A blow took the neck off above the waist. The packed lower half and two fallen pieces
    # come from the same vessel, so the wheel marks and the painted band meet at the break.
    pieces=(("Remaining belly",0,72,0,7,(.02,.12,0),(.06,.10,-.10)),
            ("Neck and lifted rim",9,47,7,16,(.54,-.225,-.017),(.09,1.39,-.37)),
            ("Dropped shoulder",47,66,7,12,(-.26,-.26,-.012),(1.18,.22,.64)),
            ("Loose fan fragment",0,9,7,11,(-.51,.30,-.007),(-.80,.41,.36)))
    for name,start,end,bottom,top,target,angles in pieces:
        vs=[];coords=[];faces=[];material_slots=[];n=end-start+1
        for shell in range(2):
            for k in range(bottom,top+1):
                z,r=jar_profile[k]
                for j in range(start,end+1):
                    a=TAU*j/72
                    height=z
                    if k==7:
                        height+=.072*math.sin(3*a+1.8)+.029*math.sin(11*a)+.017*math.cos(19*a+.7)
                    wobble=.007*math.sin(3*a+z)
                    rad=r*(1+wobble)-.013*shell
                    dx=.018*math.sin(k*1.71+j*.36) if j in (9,47,66) else 0
                    vs.append(Vector((rad*math.cos(a+dx),rad*math.sin(a+dx),height)))
                    coords.append((j/72,height/.932) if not shell else (j/72,.12+.055*height))
            for k in range(top-bottom):
                for j in range(n-1):
                    i=shell*n*(top-bottom+1)+k*n+j
                    face=(i,i+1,i+n+1,i+n)
                    faces.append(tuple(reversed(face)) if shell else face)
                    material_slots.append(False)
        m=n*(top-bottom+1)
        for j in range(n-1):
            for i in (j,m-n+j):
                faces.append((i,i+m,i+m+1,i+1) if i==j else (i,i+1,i+m+1,i+m))
                material_slots.append(True)
        if end-start<72:
            for k in range(top-bottom):
                for j in (0,n-1):
                    i=k*n+j
                    faces.append((i,i+n,i+n+m,i+m) if j==0 else (i,i+m,i+n+m,i+n))
                    material_slots.append(True)
        rot=Matrix.Rotation(angles[2],3,'Z')@Matrix.Rotation(angles[1],3,'Y')@Matrix.Rotation(angles[0],3,'X')
        vs=[rot@v for v in vs]
        cx=sum(v.x for v in vs)/len(vs);cy=sum(v.y for v in vs)/len(vs);h=min(v.z for v in vs)
        vs=[Vector(target)+v-Vector((cx,cy,h)) for v in vs]
        obj=part(name,vs,faces,slip,smooth=True,collision=bottom==0 or name.startswith("Neck"))
        for poly,cut in zip(obj.data.polygons,material_slots):
            if cut:poly.use_smooth=False
            for j in poly.loop_indices:
                vertex=obj.data.loops[j].vertex_index
                u,v=coords[vertex]
                obj.data.uv_layers.active.data[j].uv=(u,.12+.014*v) if cut else (u,v)


def unpacking_fly():
    # Two folding timber trestles at each end support the removable display boards.
    for x in (-1.14,1.14):
        for front in (-1,1):
            bar("Trestle leg",(x+front*.04,front*.58,-.17),(x,front*.24,.91),.104,.124,wood,collision=True)
        bar("Trestle bearer",(x,-.53,.886),(x,.53,.886),.11,.14,wood,collision=True)
        bar("Trestle cross tie",(x,-.485,.344),(x,.485,.344),.071,.078,wood)
        pipe("Bolt through the trestle",(x-.081,0,.85),(x+.084,0,.85),.024,brass,12)
    for i in range(6):
        y=(i-2.5)*.164
        box("Removable trestle board",(0,y,.981),(3.28,.157,.062),wood,collision=True)
        for x in (-1.14,1.14):
            pipe("Board screw",(x,y,1.012),(x,y,1.015),.009,brass,10,fine=True)
    # The lee of the canvas stays open above the counter. The middle seam forms the ridge,
    # with a scalloped valance, contrasting end gores and a rope hem along the low edge.
    for x in (-1.78,1.78):
        for y,h in [(-.91,2.25),(1.0,2.39)]:
            bar("Canted ash standard",(x*1.05,y*1.06,-.17),(x,y,h),.065,.080,wood,collision=True)
            pipe("Canvas cleat",(x,y,h-.22),(x+.11,y,h-.22),.011,brass,10)
        bar("Gable ridge fork",(x,1.0,2.23),(x,.11,2.78),.054,.058,wood)
        bar("Gable fork",(x,-.91,2.19),(x,.11,2.78),.054,.058,wood)
    bar("Canvas ridge pole",(-1.88,.11,2.77),(1.88,.11,2.77),.052,.052,wood)
    def roof(x,y):
        end=.5+.5*math.cos(math.pi*x/1.88)
        f=(y+.96)/1.07 if y<.11 else (1.055-y)/.945
        return 2.25+.14*(y+.96)/2.015+.485*f-.107*end*(.4+.6*(1-f))-.05*math.sin(math.pi*f)
    for i,mat in enumerate([indigo,madder,madder,indigo,madder,madder,indigo]):
        vs=[];faces=[]
        for k in range(13):
            y=-.96+k*(1.07/6) if k<=6 else .11+(k-6)*(.945/6)
            for j in range(6):
                x=-1.88+(i+j/5)*3.76/7
                vs.append((x,y,roof(x,y)-.027*math.sin(math.pi*j/5)*math.sin(math.pi*k/12)))
            if k:
                for j in range(5):
                    b=(k-1)*6+j
                    faces.append((b,b+1,b+7,b+6))
        part("Pieced canopy gore",vs,faces,mat,smooth=True)
        part("Canvas lining",vs,[f[::-1] for f in faces],mat,smooth=True)
        for j in range(5):
            x0=-1.88+(i+j/5)*3.76/7;x1=x0+3.76/35
            z0=roof(x0,-.96);z1=roof(x1,-.96)
            vs=[(x0,-.96,z0),(x1,-.96,z1),(x1,-.956,z1-.076-.029*math.sin((j+1)*math.pi/5)),
                (x0,-.956,z0-.076-.029*math.sin(j*math.pi/5))]
            part("Scalloped rain edge",vs,[(0,3,2,1),(0,1,2,3)],mat)
    path("Hemp edge rope",[(x,-.96,roof(x,-.96)) for x in [(-1.88+i*3.76/32) for i in range(33)]],.013,heart)

if __name__=="__main__":
    from freight_hamper import freight_hamper
    dest=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("CaravanUnpackingFly",unpacking_fly),("SlipwareJarPair",jar_pair),
                          ("NestedSlipBowls",nested_bowls),("BrokenFreightJar",pottery_sherds),("RushFreightHamper",lambda:freight_hamper(coir_ring))],HERE/"KaraveenPottery.blend",dest)
