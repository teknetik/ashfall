"""Full-size repair sail hung for inspection, in metres above the loft's hoisting apron."""
import math
import bpy
from mathutils import Vector
import author as kit
from author import part,path,pipe,TAU
from exploration import madder,brass,wood

cloth="WS_ClothBone"
if cloth not in kit.mats:
    kit.mats[cloth]=bpy.data.materials.new(cloth)
    kit.mats[cloth].diffuse_color=(.79,.73,.57,1)


def surface(u,v):
    # The luff is held nearly vertical. The free leech is cut in a shallow hollow.
    tack=Vector((-.98,-.02,.84));clew=Vector((1.73,-.08,1.10));head=Vector((-.925,.035,4.69))
    q=tack.lerp(head,v).lerp(clew.lerp(head,v),u)
    q.x-=.12*u*u*math.sin(math.pi*v)
    q.z-=.085*math.sin(math.pi*u)*(1-v)
    camber=.31*math.sin(math.pi*u)**.80*math.sin(math.pi*(.10+.84*v))*(1-v)**.45
    fold=.042*math.sin(15*u+11*v)*math.sin(math.pi*u)*math.sin(math.pi*v)
    q.y-=camber+fold
    return q


def sail_for_repair():
    kit.kit["collision_ratio"]=.06
    nu,nv=40,48
    def torn_edge(v,side):
        t=max(0,min(1,(v*nv-11)/17))
        bulge=math.sin(math.pi*t)
        centre=.61-.10*t+.028*math.sin(9*t)*bulge
        ripple=(.0034*math.sin(138*t)+.002*math.cos(93*t))*bulge
        return centre+side*(.036*bulge**.78+ripple),bulge

    def cut_vertex(i,j,side):
        v=j/nv
        edge,pull=torn_edge(v,side)
        u=edge*i/24 if side<0 else edge+(1-edge)*(i-24)/16
        p=surface(u,v)
        if side>0:
            p.y-=.098*pull*math.exp(-((i-24)/1.85)**2)
        return p

    faces=[];slots=[];vs=[]
    for side,start,end in [(-1,0,24),(1,24,40)]:
        base=len(vs);stride=end-start+1
        for j in range(nv):
            vs.extend(cut_vertex(i,j,side) for i in range(start,end+1))
        tip=len(vs);vs.append(surface(.5,1))
        for j in range(nv):
            for i in range(start,end):
                a=base+j*stride+i-start
                faces.append((a,a+1,tip) if j==nv-1 else (a,a+1,a+1+stride,a+stride))
                slots.append(int(i in (5,6,7,8,33,34)))
    sail=part("Madder cotton with torn panel",vs,faces,madder,smooth=True,collision=True)
    sail.data.materials.append(kit.mats[cloth])
    for face,slot in zip(sail.data.polygons,slots):
        face.material_index=slot
    for idx in (0,10,21,31,40):
        t=idx/nu
        for v0,v1 in ([(.015,.225),(.61,.915)] if idx==21 else [(.013,.95)]):
            path("Felled vertical seam",[surface(t,v0+(v1-v0)*k/36)+Vector((0,-.005,0)) for k in range(37)],
                 .0075,cloth if idx in (0,40) else madder)
    path("Bolt rope on foot",[surface(j/40,0) for j in range(41)],.021,wood)
    path("Luff bolt rope",[surface(0,j/40) for j in range(41)],.019,wood)
    for j in (0,5,11,17,23,29,35,41):
        p=surface(.011,j/nv)+Vector((-.019,-.022,0))
        path("Pressed brass sail eye",[p+Vector((.024*math.cos(i*TAU/16),0,.025*math.sin(i*TAU/16))) for i in range(17)],.006,brass,True)
    # Visible ragged warp ends and a few long threads bridging the split.
    for j in range(13,28,2):
        p=cut_vertex(24,j,-1);q=cut_vertex(24,j,1)
        end=p.lerp(q,.89 if j%3 else .42)
        drop=.023 if j%3 else .071
        path("Loose warp end",[p,p.lerp(end,.45)+Vector((0,-.016,-drop)),end+Vector((0,-.005,-drop*.28))],.0028,cloth,True)


def hoisting_frame():
    from author import box,bar,lathe,steel,rust,stone
    from exploration import ochre
    for x in (-1.61,2.07):
        for sign in (-1,1):
            base=Vector((x,sign*.61,-.06));shoulder=Vector((x*.98,sign*.12,4.92))
            box("Sleeper below bipod",(x,base.y,-.145),(.45,.49,.42),stone,collision=True)
            bar("Bipod leg",base,shoulder,.145,.164,wood,collision=True)
            bar("Slotted foot shoe",base+Vector((0,.01,0)),base.lerp(shoulder,.065),.161,.179,rust)
        bar("Tie across bipod",(x,-.54,.56),(x,.54,.56),.106,.121,wood)
        pipe("Hinge pin",(x-.12,0,4.79),(x+.12,0,4.79),.051,steel,18)
        box("Cap over bipod",(x*.98,0,4.91),(.25,.24,.20),rust)
    bar("Spar across gallows",(-1.81,0,5.025),(2.23,0,5.025),.19,.20,wood,collision=True)
    for x,dx in [(-1.59,.49),(2.03,-.49)]:
        bar("Head knee",(x,0,4.40),(x+dx,0,4.95),.089,.10,wood)
    def block(x,z):
        for y in (-.072,.072):
            box("Sheave cheek",(x,y,z),(.146,.030,.225),wood)
            pipe("Iron strap rivet",(x,y-.022,z),(x,y+.022,z),.023,brass,12)
        lathe("Grooved bronze sheave",(x,-.055,z),(0,1,0),[(0,.083),(.012,.084),(.041,.067),
              (.083,.067),(.101,.084),(.110,.083)],brass,24)
    block(-.925,4.843)
    # The loaded vertical leg supports the head. The fall returns below the left cleat.
    path("Halyard over sheave",[(-.925,.032,4.684),(-.848,.030,4.80),(-.85,.026,4.868),
         (-.88,.022,4.907),(-.94,.020,4.919),(-.996,.015,4.886),(-1.009,0,4.851),
         (-1.43,-.094,2.22),(-1.54,-.207,1.22)],.013,wood)
    for x,z in ((-1.55,1.09),(2.03,1.1)):
        bar("Rope cleat",(x-.094,-.196,z-.052),(x+.094,-.196,z+.052),.037,.044,ochre)
    path("Tack lashing",[(-.98,-.02,.84),(-1.21,-.12,.74),(-1.58,-.22,.67)],.011,wood)
    path("Clew lashing",[(1.73,-.08,1.10),(1.89,-.15,1.075),(2.03,-.196,1.10)],.011,wood)
