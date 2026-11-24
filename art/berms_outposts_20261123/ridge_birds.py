"""Hand-built ridge birds, with folded and extended wings sharing a feather atlas."""
import math
import bpy
from mathutils import Vector
import author as kit

MAT="BO_RidgePlumage"
kit.mats[MAT]=bpy.data.materials.new(MAT)
kit.mats[MAT].diffuse_color=(.22,.29,.34,1)


def swatch(obj,index):
    for loop in obj.data.uv_layers.active.data:loop.uv=((index+.5)/4,.495)
    return obj


def rings(name,rows,area,solid=False):
    count=32
    verts=[]
    for y,z,w,h in rows:
        for j in range(count):
            a=math.tau*j/count
            verts.append((w*math.sin(a),y,z-h*math.cos(a)))
    faces=[(k*count+j,(k+1)*count+j,(k+1)*count+(j+1)%count,k*count+(j+1)%count)
           for k in range(len(rows)-1) for j in range(count)]
    faces.extend([tuple(range(count)),tuple(reversed(range(len(verts)-count,len(verts))))])
    obj=kit.part(name,verts,faces,MAT,smooth=True,collision=solid)
    u0,v0,u1,v1=area
    for k in range(len(rows)-1):
        for j in range(count):
            face=obj.data.polygons[k*count+j]
            for li,(q,p) in zip(face.loop_indices,[(j,k),(j,k+1),(j+1,k+1),(j+1,k)]):
                obj.data.uv_layers.active.data[li].uv=(u0+(u1-u0)*q/count,v0+(v1-v0)*p/(len(rows)-1))
    for face in list(obj.data.polygons)[-2:]:
        for li in face.loop_indices:obj.data.uv_layers.active.data[li].uv=(u0+.09*(u1-u0),v0+.01)
    return obj


def feather(name,start,tip,across,width,camber=0):
    start,tip,across=Vector(start),Vector(tip),Vector(across).normalized()
    axis=(tip-start).normalized()
    normal=across.cross(axis).normalized()
    if normal.z<0:normal=-normal
    verts=[];uv=[]
    for j,(t,w) in enumerate([(0,.16),(.15,.73),(.37,1),(.68,.82),(.88,.50),(1,.025)]):
        centre=start.lerp(tip,t)+normal*camber*math.sin(t*math.pi)
        for side,u in [(-1,0),(0,.5),(1,1)]:
            verts.append(centre+across*(side*width*w)-normal*(.0018*w*abs(side)))
            uv.append((.503+.494*u,.527+.467*t))
    faces=[(j*3+i,j*3+i+1,j*3+i+4,j*3+i+3) for j in range(5) for i in range(2)]
    if (verts[1]-verts[0]).cross(verts[3]-verts[0]).dot(normal)<0:
        faces=[tuple(reversed(f)) for f in faces]
    # The ventral face shares the same pale terminal fringe.
    n=len(verts)
    edge=[0,1,2,5,8,11,14,17,16,15,12,9,6,3]
    verts.extend(v-normal*.0005 for v in verts[:])
    uv.extend(uv[:])
    faces=faces+[tuple(i+n for i in reversed(f)) for f in faces]
    faces.extend((b,a,a+n,b+n) for a,b in zip(edge,edge[1:]+edge[:1]))
    obj=kit.part(name,verts,faces,MAT,smooth=False)
    for loop in obj.data.loops:obj.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]


def eye(side):
    # A narrow warm orbital ring, dark cornea, and a small reflection up toward the opening.
    for name,x,y,z,ry,rz,depth,colour in [
        ("Orbital rim",.0270,-.047,.097,.0066,.0061,.0027,1),
        ("Cornea",.0289,-.047,.097,.00525,.00505,.0028,0),
        ("Catchlight",.0312,-.0485,.099,.00097,.00094,.0007,3)]:
        vs=[(side*(x+depth),y,z)]
        for i in range(16):
            a=math.tau*i/16
            vs.append((side*x,y+ry*math.cos(a),z+rz*math.sin(a)))
        faces=[(0,j+1,(j+1)%16+1) for j in range(16)]
        if side<0:faces=[tuple(reversed(f)) for f in faces]
        swatch(kit.part(name,vs,faces,MAT,smooth=True),colour)


def bird(flying=False):
    kit.kit["collision_ratio"]=.18
    rings("Breast, mantle and rump",[
        (-.061,.084,.002,.003),(-.055,.081,.014,.017),(-.043,.076,.025,.026),(-.028,.071,.031,.031),
        (-.005,.064,.035,.035),(.020,.057,.034,.032),(.040,.055,.030,.027),
        (.064,.052,.022,.018),(.082,.049,.011,.010),(.091,.049,.003,.004)],(.006,.009,.994,.456),True)
    before=set(kit.kit.objects)
    rings("Crown and copper bib",[
        (-.077,.095,.009,.009),(-.070,.098,.020,.017),(-.059,.099,.027,.023),
        (-.046,.098,.029,.026),(-.034,.095,.027,.025),(-.023,.090,.022,.022),
        (-.017,.081,.018,.018),(-.020,.073,.010,.007)],(.005,.526,.494,.995))
    swatch(rings("Dark upper bill",[(-.094,.094,.0008,.0006),(-.086,.0945,.0075,.0025),
        (-.076,.095,.013,.004),(-.069,.094,.0145,.0042)],(0,.49,.1,.50)),0)
    for side in (-1,1):
        eye(side)
        swatch(kit.path("Gape",[(side*.011,-.077,.093),(side*.014,-.073,.092),
            (side*.019,-.068,.092)],.00085,MAT),2)
    if not flying:
        for o in set(kit.kit.objects)-before:o["motion_group"]="Head"

    for j in range(-4,5):
        f=abs(j)/4
        feather("Forked tail feather",(j*.0014,.062,.050),
                (j*(.0087 if flying else .0052),.135+.041*f,.041+.004*f),
                (1,0,.08*j),.0090 if flying else .0063,.0023)
    for side in (-1,1):
        before=set(kit.kit.objects)
        if flying:
            # Swept wrist and hand. The membrane sits under the primary and secondary vanes.
            outline=[(.014,-.023,.081),(.054,-.041,.094),(.091,-.054,.101),
                     (.123,-.037,.100),(.197,.030,.086),(.162,.050,.087),
                     (.116,.065,.088),(.074,.075,.085),(.032,.069,.072),(.015,.038,.064)]
            skin=[(side*x,y,z) for x,y,z in outline]
            skin.extend((side*x,y,z-.001-.006*max(0,1-x/.202)) for x,y,z in outline)
            skin.extend([(side*.079,.009,.101),(side*.079,.009,.085)])
            fs=[]
            for j in range(10):
                nxt=(j+1)%10
                fs.extend([(j,nxt,20),(10+nxt,10+j,21),(nxt,j,j+10,nxt+10)])
            if side<0:fs=[tuple(reversed(f)) for f in fs]
            wing=kit.part("Cambered wing cover",skin,fs,MAT,smooth=True)
            for lp in wing.data.loops:
                x,y,z=skin[lp.vertex_index]
                if 10<=lp.vertex_index<20 or lp.vertex_index==21:
                    uv=(.93+.04*(abs(x)/.202),.54+.32*(y+.06)/.14)
                else:
                    uv=(.53+.40*abs(x)/.202,.55+.30*(y+.06)/.14)
                wing.data.uv_layers.active.data[lp.index].uv=uv
            for k in range(9):
                t=k/8
                feather("Primary",(.083*side+.024*side*t,-.028-.011*t,.099+t*.0012),
                        (side*(.115+.087*t),.073-.045*t,.085+.002*t),
                        (side,.66,0),.0100-.0023*t,.0027)
            for k in range(7):
                t=k/6
                feather("Secondary",(side*(.024+.054*t),-.009-.019*t,.084+.014*t),
                        (side*(.036+.072*t),.075-.001*t,.075+.011*t),
                        (side,.32,0),.013,.007)
            for o in set(kit.kit.objects)-before:o["motion_group"]="WingPort" if side>0 else "WingStarboard"
        else:
            # A domed shoulder over the flight quills tapers into the closed wing tip.
            vv=[];uv=[]
            for row,(y,x,z,w) in enumerate([(-.032,.024,.079,.003),(-.017,.031,.074,.013),
                    (.009,.033,.070,.018),(.033,.033,.068,.018),(.059,.029,.064,.014),
                    (.086,.023,.054,.008),(.116,.017,.043,.001)]):
                for j in range(9):
                    q=(j-4)/4
                    vv.append((side*(x-.007*q+.006*(1-q*q)),y,z+w*q))
                    uv.append((.505+.49*j/8,.531+.44*row/6))
            fs=[(k*9+j,k*9+j+1,(k+1)*9+j+1,(k+1)*9+j) for k in range(6) for j in range(8)]
            if side>0:fs=[tuple(reversed(f)) for f in fs]
            mantle=kit.part("Folded wing mantle",vv,fs,MAT,smooth=True)
            for lp in mantle.data.loops:mantle.data.uv_layers.active.data[lp.index].uv=uv[lp.vertex_index]
            for j in range(8):
                t=j/7
                feather("Folded primary",(side*(.032-.013*t),.021+.010*t,.055+.023*t),
                        (side*(.017+.004*t),.104+.026*t,.042+.004*t),
                        (side*.42,0,1),.006,.001)
            for j in range(5):
                t=j/4
                feather("Scapular feather",(side*(.027+.007*t),-.021+.006*t,.083-.010*t),
                        (side*(.030+.009*t),.035+.021*t,.076-.020*t),
                        (side*.53,0,1),.0067,.002)
            x=side*.014
            swatch(kit.path("Tarsus",[(x,.005,.046),(x,.012,.029),(x,-.002,.010)],.0025,MAT),1)
            for j in (-1,0,1,2):
                end=(x+(j if j!=2 else .3)*.006,-.025+.004*abs(j) if j!=2 else .013,.002)
                swatch(kit.path("Clasping toe",[(x,-.002,.010),((x+end[0])*.5,(end[1]-.002)*.5,.008),
                    end,(end[0],end[1]-.001,-.002)],.00155,MAT),1)
