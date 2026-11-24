"""A repaired wind sleeve on the approach to the checkpoint's dust intake."""
import math
import sys
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar,box,ivory,label,lathe,part,path,pipe,rust,steel,teal
from exploration import brass,madder,ochre

canvas="WS_ClothBone"
kit.mats[canvas]=bpy.data.materials.new(canvas)
kit.mats[canvas].diffuse_color=(.79,.71,.53,1)


def ring(name,x,z,r,section,mat):
    pts=[(x,r*math.cos(i*math.tau/48),z+r*math.sin(i*math.tau/48)) for i in range(49)]
    return path(name,pts,section,mat)


def mast():
    kit.foot(0,0,.20)
    box("Hinged mast chair",(0,0,.377),(.437,.386,.293),teal,collision=True)
    for y in (-.142,.142):
        box("Cheek of raising hinge",(0,y,.69),(.268,.061,.61),steel,collision=True)
    pipe("Heel pin",(0,-.233,.804),(0,.233,.804),.069,brass,20)
    lathe("Telescopic mast",(0,0,.49),(0,0,1),[(0,.105),(.65,.106),(.70,.089),(2.28,.089),
          (2.31,.073),(4.11,.073),(4.14,.054),(5.22,.054)],teal,36,collision=True)
    for z,r in ((1.17,.109),(2.78,.094),(4.59,.078)):
        lathe("Bolted mast collar",(0,0,z),(0,0,1),[(0,r),(.084,r+.014),(.112,r)],rust,28)
        pipe("Clamp screw",(0,-r-.019,z+.055),(0,-r-.080,z+.055),.021,brass,8)
    box("Lowering winch",(0,-.125,1.21),(.28,.189,.226),steel)
    lathe("Cable on winch",(-.134,-.249,1.22),(1,0,0),[(0,.083),(.024,.105),(.044,.064),(.209,.064),(.227,.105),(.25,.083)],rust,28)
    path("Folded crank",[(.133,-.247,1.22),(.183,-.247,1.22),(.183,-.315,1.104),(.245,-.315,1.104)],.015,brass)
    path("Halyard",[(0,-.254,1.269),(.059,-.127,2.61),(.075,-.094,4.55),(.052,-.078,5.62)],.008,ivory,fine=True)
    box("Wind service plate",(0,-.113,1.67),(.322,.026,.207),ochre)
    label("WIND",(0,-.13,1.704),.250,steel)
    label("02",(0,-.13,1.626),.081,steel)
    z=5.77
    lathe("Bearing housing",(0,0,z-.10),(0,0,1),[(0,.081),(.026,.123),(.113,.119),(.149,.087)],steel,28)
    before=set(kit.kit.objects)
    lathe("Bearing cap",(0,0,z+.027),(0,0,1),[(0,.081),(.039,.081),(.065,.057)],brass,24)
    pipe("Rotating yoke",(0,0,z+.034),(.173,0,z+.034),.036,steel,16)
    for i in range(4):
        a=(i+.5)*math.pi/2
        point=(.478,.287*math.cos(a),z+.287*math.sin(a))
        path("Sprung bridle",[(.157,0,z+.034),(.246,.103*math.cos(a),z+.103*math.sin(a)),point],.013,steel)
    ring("Mouth hoop",.482,z,.302,.016,steel)
    def profile(t,a):
        rad=.298*(1-t)+.126*t
        crease=.029*math.sin(6*a+1.26*math.sin(t*5))+.027*t*math.sin(10*a-t*11)
        radius=rad*(1+crease)
        return (.485+t*2.19,.058*math.sin(t*5.7)*t+radius*math.cos(a),
                z-.233*t*t+radius*math.sin(a)*(1-.15*t))
    n=40
    for j,(begin,end,mat) in enumerate([(0,.19,madder),(.19,.39,canvas),(.39,.60,madder),
                                        (.60,.81,canvas),(.81,1,madder)]):
        verts=[];uv=[];faces=[]
        for k in range(5):
            t=begin+(end-begin)*k/4
            for i in range(n+1):
                angle=i*math.tau/n
                verts.append(profile(t,angle))
                uv.append((i/n*1.45,t*2.19))
                if k and i:
                    q=k*(n+1)+i
                    faces.append((q-n-2,q-n-1,q,q-1))
        obj=part("Madder stripe" if mat==madder else "Unbleached stripe",verts,faces,mat,smooth=True)
        for loop in obj.data.loops:obj.data.uv_layers.active.data[loop.index].uv=uv[loop.vertex_index]
        # Overlocked seams cast a fine shadow where the stripes join.
        if j:
            seam=[profile(begin,i*math.tau/n) for i in range(n+1)]
            path("Rolled seam",seam,.0055,ivory,True)
    for t in (0,1):
        path("Sleeve hem",[profile(t,i*math.tau/n) for i in range(n+1)],.011 if t==0 else .008,canvas)
    # A sewn patch straddles the underside of the second faded stripe.
    verts=[profile(t,a) for t,a in ((.686,4.0),(.773,4.11),(.756,4.68),(.677,4.63))]
    verts=[(x,y*1.018,z0-.003) for x,y,z0 in verts]
    part("Darned linen patch",verts,[(0,1,2,3)],canvas,fine=True)
    for o in set(kit.kit.objects)-before:o["motion_group"]="Sleeve"


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("GateWindSleeve",mast)],HERE/"GateWeather.blend",destination)
