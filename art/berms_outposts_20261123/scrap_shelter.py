"""A discarded cooling-bank louvre serves as the roof over the scrapper's sorting bench."""
import math
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import part, bar, box, path, pipe, lathe, foot, plate, bone, steel, teal, rust, ivory, oxide, TAU, sin, cos
from exploration import wood, brass, copper, ochre

ceramic="RT_Ceramic"
enamel="SS_Enamel"
for name,color in [(ceramic,(.78,.75,.69)),(enamel,(.63,.68,.62))]:
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    kit.mats[name]=mat


def shade():
    # The old duct frame slopes towards the rear. The front is clear to work the bins.
    def roof(y):
        return 2.93-.24*y
    for x,y in [(-2.20,1.05),(2.20,1.05),(-2.16,-1.40),(2.16,-1.40)]:
        foot(x,y,.13)
        top=(x*.985,y*.95,roof(y)-.08)
        bar("Salvaged standard",(x,y,.12),top,.12,.14,teal,collision=True)
        box("Shoe collar",(x,y,.27),(.19,.20,.17),rust)
        bar("Eave knee",(x,y,roof(y)-.68),(x-math.copysign(.45,x),y,roof(y)-.07),.071,.078,steel)
        bar("Return knee",(x,y,roof(y)-.56),(x,y-math.copysign(.37,y),roof(y)-.035),.066,.071,rust)
    # Opposed angle rails and a projecting curved cheek preserve the outline of the original housing.
    for sign in [-1,1]:
        x=sign*2.30
        bar("Rolled side channel",(x,-1.73,roof(-1.73)),(x,1.50,roof(1.50)),.14,.14,oxide,collision=True)
        form=[(-1.75,-.15),(-1.81,.10),(-1.68,.24),(-.70,.31),(.62,.23),(1.47,.15),(1.60,-.12)]
        for y0,y1 in zip(form,form[1:]):
            a,b=(x,y0[0],roof(y0[0])+y0[1]),(x,y1[0],roof(y1[0])+y1[1])
            bar("Rolled cheek return",a,b,.082,.071,ochre)
        vv=[(x+side*.032,y,roof(y)+h) for side in [-1,1] for y,h in form]
        n=len(form)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n))
        part("Pressed taper cheek",vv,faces,teal)
        for j in range(8):
            y=-1.53+j*.40
            pipe("Side flange bolt",(x,y,roof(y)+.055),(x+sign*.09,y,roof(y)+.055),.043,steel,6,fine=True)
    for y in [-1.70,1.46]:
        bar("Frame end channel",(-2.31,y,roof(y)),(2.31,y,roof(y)),.15,.14,steel)
    for x in [-.76,.76]:
        bar("Louvre divider",(x,-1.73,roof(-1.73)),(x,1.49,roof(1.49)),.069,.11,oxide)
    # Each slat has a curved aerofoil section with a folded leading edge. A corner bank is stripped bare.
    for j in range(12):
        y=-1.58+j*.256
        for bay,(lo,hi) in enumerate([(-2.25,-.80),(-.72,.72),(.80,2.25)]):
            if bay==2 and j in [2,3,4]: continue
            profile=[(-.142,-.060),(-.159,-.026),(-.143,.008),(-.083,.037),
                     (.054,.067),(.159,.101),(.155,.084),(.044,.048),(-.122,-.018)]
            vs=[]
            for k in range(6):
                t=k/5;x=lo+(hi-lo)*t
                twist=.081*sin(t*math.pi)*sin(j*.8+bay)*(.45 if j<9 else .85)
                if bay==2 and j==1: twist+=.27*t*t
                vs.extend((x,y+dy,roof(y)+dz+twist) for dy,dz in profile)
            n=len(profile)
            faces=[tuple(reversed(range(n))),tuple(range(5*n,6*n))]
            faces.extend((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(5) for i in range(n))
            part("Rolled and folded cooling louvre",vs,faces,bone if (j+bay)%5 else oxide)
    # An old handwheel still hangs off the seized pitch linkage.
    for j in range(5):
        y=-.84+j*.39
        bar("Seized crank finger",(2.37,y,roof(y)+.06),(2.42,y+.11,roof(y)-.12),.032,.037,rust,fine=True)
    bar("Pitch tie rod",(2.42,-.83,roof(-.83)-.12),(2.42,.89,roof(.89)-.12),.036,.040,steel)
    pipe("Drive spindle",(2.30,-.72,roof(-.72)),(2.55,-.72,roof(-.72)),.056,steel)
    kit.path("Adjustment wheel",[(2.57,-.72+.17*cos(TAU*j/25),roof(-.72)+.17*sin(TAU*j/25)) for j in range(26)],.024,ochre)
    for j in range(3):
        pipe("Spoke",(2.57,-.72,roof(-.72)),(2.57,-.72+.17*cos(TAU*j/3),roof(-.72)+.17*sin(TAU*j/3)),.015,ochre)
    plate("SORT   /   RECOVERY",0,-1.79,roof(-1.70),1.67,.23,teal)


def insulator_stock():
    # Translucent glaze is suggested by the doubled skirts and warm edge on each porcelain disc.
    def disc(x,y,z,ma,scale=1):
        shape=[(-.092,.076),(-.083,.125),(-.057,.218),(-.014,.223),(.007,.236),
               (.024,.228),(.029,.176),(.065,.103),(.103,.079)]
        lathe("Porcelain skirt",(x,y,z),(0,0,1),[(a*scale,b*scale) for a,b in shape],ma,28)
        lathe("Galvanised socket",(x,y,z+.078*scale),(0,0,1),[(0,.063*scale),(.061*scale,.065*scale)],steel,16)
    for x in [-1.06,1.06]:
        box("Rack sleeper",(x,0,-.07),(.31,1.05,.46),wood,collision=True)
        bar("Reclaimed upright",(x,.24,.14),(x,.24,1.80),.12,.121,wood,collision=True)
        bar("Rack diagonal foot",(x,-.43,.15),(x,.24,.77),.079,.077,teal)
    bar("Head rail",(-1.22,.24,1.69),(1.22,.24,1.69),.15,.14,teal)
    bar("Rail brace",(-1.04,.29,.49),(1.03,.29,1.53),.067,.059,rust)
    for i,(x,n,mat) in enumerate([(-.71,5,ceramic),(0,4,enamel),(.70,3,ceramic)]):
        bar("Cantilever hook",(x,.27,1.70),(x,-.22,1.70),.055,.065,steel)
        path("Pinned clevis",[(x,-.08,1.72),(x,-.16,1.70),(x,-.19,1.60),(x,-.16,1.55),(x,-.11,1.54)],.021,brass)
        pipe("Suspension pin",(x,-.15,1.56),(x,-.15,1.46-.172*n),.028,steel)
        for j in range(n): disc(x,-.15,1.45-.172*j,mat,.84 if i==1 else 1)
        if i<2:
            z=1.45-.172*(n-1)-.14
            path("Cut conductor",[(x,-.15,z+.03),(x+.07,-.18,z),(x+.14,-.20,z-.07),(x+.15,-.22,z-.16)],.033,copper)
    box("Spare tray",(0,0,.23),(1.76,.67,.10),wood,collision=True)
    for x in [-.54,.04]: disc(x,-.11,.41,ceramic)
    for y in [-.33,.33]:box("Tray edging",(0,y,.31),(1.79,.056,.13),oxide)


if __name__=="__main__":
    target=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("ScrapperLouvre",shade),("PorcelainRecovery",insulator_stock)],HERE/"ScrapperShelter.blend",target)
