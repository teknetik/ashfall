"""A freight receiving shed and equipment reclaimed from the fallen goods Tube."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import bar, box, foot, ivory, label, lathe, part, path, pipe, plate, rubber, rust, steel, teal, bone
from exploration import brass, copper, ochre, wood

pleat = 'SS_Enamel'
kit.mats[pleat] = bpy.data.materials.new(pleat)
kit.mats[pleat].diffuse_color = (.84,.78,.63,1)


def vault_point(angle, y, inset=0):
    return Vector(((2.46+inset)*math.cos(angle),y,1.36+(2.06+inset)*math.sin(angle)))


def shell_strip(name, a, b, y0, y1, inside, thickness, surface, count, **flags):
    verts=[]
    for i in range(count+1):
        angle=a+(b-a)*i/count
        for y,r in [(y0,inside),(y1,inside),(y1,inside+thickness),(y0,inside+thickness)]:
            verts.append(vault_point(angle,y,r))
    faces=[tuple(reversed(range(4)))]
    for i in range(count):
        for j in range(4):
            left=i*4+j
            right=i*4+(j+1)%4
            faces.append((left,right,right+4,left+4))
    faces.append(tuple(range(count*4,count*4+4)))
    # At the crown, across the inner face is +Y and along the arch is -X.
    return part(name,verts,[tuple(reversed(f)) for f in faces],surface,**flags)


def receiving_shed():
    y_stations=[-3.04,-1.03,.98,3.00]
    for y in y_stations:
        for side in (-1,1):
            x=side*2.43
            foot(x,y,.18)
            box('Flanged jamb',(x,y,.84),(.157,.177,1.43),teal,collision=True)
            box('Jamb stiffener',(x+side*.102,y,.84),(.052,.142,1.44),steel)
            box('Anchor collar',(x,y,.26),(.26,.27,.12),rust)
        shell_strip('Rolled portal web',0,math.pi,y-.045,y+.045,-.078,.176,steel,42,collision=True)
        for dy in (-.076,.076):
            shell_strip('Hoop flange',0,math.pi,y+dy-.022,y+dy+.022,-.10,.21,teal,36)
        for j in range(13):
            angle=(j+.5)*math.pi/13
            pt=vault_point(angle,y-.108,.018)
            pipe('Splice bolt',pt,pt+Vector((0,-.045,0)),.033,brass,8,fine=True)
    # Segments of salvaged enamel outer jacket retain longitudinal seams. One missing panel
    # exposes its copper braid and leaves a broad shaft of sunlight across the roller apron.
    for bay in range(3):
        a,b=y_stations[bay]+.078,y_stations[bay+1]-.078
        for j in range(7):
            lo=.028+j*math.pi/7
            hi=(j+1)*math.pi/7-.028
            if (bay,j) in ((0,1),(1,2),(2,5)):
                for k in (1,3):
                    angle=lo+(hi-lo)*k/4
                    pts=[vault_point(angle,a+(b-a)*t,-.034-.068*math.sin(t*math.pi))
                         for t in (0,.2,.4,.6,.8,1)]
                    path('Exposed bond braid',pts,.021,copper)
                continue
            mat=teal if j in (0,6) else bone
            shell_strip('Reclaimed curved jacket',lo,hi,a,b,-.014,.071,mat,10,collision=True)
            shell_strip('Folded seam',lo,lo+.022,a,b,.049,.039,rust,2)
            if j in (0,3,6):
                shell_strip('Ochre transit band',lo,hi,a+.16,a+.265,.058,.006,ochre,10)
        for a2 in (.09,math.pi-.09):
            path('Longitudinal stringer',[vault_point(a2,a,-.096),vault_point(a2,b,-.096)],.063,steel)
    for side in (-1,1):
        x=side*2.43
        for bay in (1,2):
            if side==1 and bay==1: continue
            cy=(y_stations[bay]+y_stations[bay+1])*.5
            for k in range(3):
                box('Low side plank',(x,cy,.42+k*.22),(.060,1.91,.182),wood,collision=True)
            bar('Panel diagonal',(x-side*.067,cy-.89,.27),(x-side*.067,cy+.89,.95),.068,.071,rust)
    for x in (-.82,.82):
        bar('Sign hanger',(x,-3.055,2.828),(x,-3.055,3.24),.043,.044,brass)
    plate('FREIGHT RECEIVING',0,-3.095,2.85,2.36,.31,teal)


def roller_bed():
    def height(y): return .79-.056*y
    for y in (-1.46,0,1.46):
        for side in (-1,1):
            x=side*.515
            bar('Splayed trestle',(x*1.21,y,-.29),(x,y,height(y)-.044),.089,.094,teal,collision=True)
            box('Shoe',(x*1.13,y,.036),(.193,.19,.09),rust)
        box('Cross tie',(0,y,.31),(1.15,.075,.084),steel)
    for x in (-.55,.55):
        bar('Channel rail',(x,-1.69,height(-1.69)),(x,1.69,height(1.69)),.069,.116,teal,collision=True)
        for a,b in ((-1.60,-1.29),(1.29,1.60)):
            bar('Rail end marking',(x,a,height(a)+.035),(x,b,height(b)+.035),.076,.040,ochre)
    for i in range(15):
        y=-1.54+i*.22
        z=height(y)+.076
        pipe('Axle',(-.59,y,z),(.59,y,z),.026,steel,10,fine=True)
        lathe('Freight roller',(-.51,y,z),(1,0,0),[(0,.058),(.031,.085),(.989,.085),(1.02,.058)],
              steel if i not in (5,11) else rust,18,collision=True)
    for side in (-1,1):
        bar('Raised stop',(side*.54,1.57,.80),(side*.54,1.61,.99),.061,.064,ochre)
    pipe('Buffer bar',(-.57,1.61,.99),(.57,1.61,.99),.049,rubber)


def barrow_wheel(x, y, z):
    n=30
    verts=[]
    for dx,radius in [(-.067,.235),(-.067,.298),(-.049,.328),(.049,.328),(.067,.298),(.067,.235)]:
        verts.extend((x+dx,y+radius*math.cos(i*math.tau/n),z+radius*math.sin(i*math.tau/n)) for i in range(n))
    faces=[(j*n+i,j*n+(i+1)%n,((j+1)%6)*n+(i+1)%n,((j+1)%6)*n+i)
           for j in range(6) for i in range(n)]
    part('Solid rubber tyre',verts,faces,rubber,smooth=True,collision=True)
    for i in range(8):
        a=i*math.tau/8
        bar('Pressed wheel spoke',(x,y+.053*math.cos(a),z+.053*math.sin(a)),
            (x,y+.248*math.cos(a+.15),z+.248*math.sin(a+.15)),.037,.035,teal)
    pipe('Wheel hub',(x-.084,y,z),(x+.084,y,z),.083,teal,20)
    pipe('Axle cap',(x-.097,y,z),(x+.097,y,z),.038,brass,12)


def freight_barrow():
    for side in (-1,1):
        x=side*.365
        pts=[(x,-.227,.065),(x,-.191,.255),(x,.04,.601),(x,.24,1.318),
             (x,.317,1.55),(x,.30,1.635),(x,.23,1.68),(x,.113,1.681)]
        path('Bent tubular handle',pts,.042,teal)
        pipe('Rubber grip',(x,.19,1.682),(x,-.032,1.682),.048,rubber)
        bar('Axle fork',(x,-.13,.329),(x,.21,.31),.07,.054,teal)
        bar('Axle fork return',(x,.21,.31),(x,.052,.65),.07,.054,teal)
        barrow_wheel(side*.474,.19,.31)
        bar('Toe flange',(x,-.58,.037),(x,-.19,.102),.052,.061,steel)
    pipe('Load axle',(-.546,.19,.31),(.546,.19,.31),.033,steel)
    for y,z in [(-.166,.282),(-.045,.492),(.032,.646),(.104,.9),(.167,1.13),(.24,1.39)]:
        bar('Ash back slat',(-.361,y,z),(.361,y,z),.059,.105,wood,collision=True)
    box('Folded lifting toe',(0,-.380,.058),(.859,.52,.071),ochre,collision=True)
    for x in (-.245,.245):
        box('Toe wear strip',(x,-.376,.098),(.076,.492,.017),steel)
    path('Leather load strap',[(-.339,.088,.93),(-.20,.045,.76),(.048,-.061,.6),
         (.26,-.011,.67),(.351,.051,.82)],.021,rust)


def cartridge(cx,cy,z,r,height):
    # Forty pleats throw narrow shadows between the moulded end caps.
    n=80
    pts=[]
    for h in (.054,height-.052):
        for i in range(n):
            a=i*math.tau/n
            rr=r*(1 if i%2==0 else .82)
            pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a),z+h))
    part('Accordion filter membrane',pts,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],pleat)
    for h in (0,height-.069):
        lathe('Membrane end cap',(cx,cy,z+h),(0,0,1),
              [(0,r*.91),(.014,r*1.025),(.042,r*1.025),(.065,r*.94)],teal,36)
    lathe('Bore gasket',(cx,cy,z+height-.004),(0,0,1),[(0,r*.51),(.02,r*.49),(.024,r*.36),(.002,r*.34)],rubber,28)
    pipe('Bore recess',(cx,cy,z+height-.004),(cx,cy,z+height),r*.335,steel,24)


def membrane_case():
    for x in (-.58,0,.58):
        box('Crate runner',(x,0,-.041),(.148,1.03,.27),wood,collision=True)
    for i in range(6):
        box('Crate bottom',(-.641+.256*i,0,.106),(.25,1.06,.071),wood,collision=True)
    for x in (-.72,.72):
        for y in (-.47,.47):
            box('Corner batten',(x,y,.49),(.086,.092,.80),wood,collision=True)
        for h in (.24,.49,.76):
            box('Crate end',(x,0,h),(.062,1.01,.175),wood)
    for y in (-.50,.50):
        for h in ((.23,) if y<0 else (.23,.49,.76)):
            box('Freight slat',(0,y,h),(1.53,.055,.166),wood,collision=True)
    for i,(x,y) in enumerate([(-.426,-.204),(0,-.204),(.426,-.204),(-.426,.217),(.426,.217)]):
        cartridge(x,y,.147,.198,.64 if i!=1 else .79)
    # The loose board leans against the back of the crate, exposing the top row of filter ends.
    for y,z in ((.268,.917),(.374,1.031)):
        box('Removed cover slat',(0,y,z),(1.52,.142,.038),wood,
            rotation=kit.Matrix.Rotation(.82,3,'X'))
    for x in (-.541,.541):
        bar('Cover batten',(x,.21,.869),(x,.438,1.11),.052,.034,rust)
    plate('AQUIFER  03',0,-.545,.239,.72,.138,teal)


if __name__=='__main__':
    kit.build_collection([('ReceivingVault',receiving_shed),('FreightRollers',roller_bed),
                          ('FreightBarrow',freight_barrow),('MembraneCrate',membrane_case)],
                         HERE/'TubeReceiving.blend',kit.OUT)
