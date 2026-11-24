"""West Fans sail loft. The treadle and the mending job share a registration point."""
import math
import sys
from pathlib import Path

from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import box,pipe,part,path,lathe,bar,TAU,steel,teal,ivory
from exploration import wood,brass,madder,indigo,ochre
from loft_sail import hoisting_frame,sail_for_repair,cloth
from loft_treadle import treadle_machine
from sail_loft_shell import loft_floor


def mending_job():
    # Feed runs from the operator over the table edge. The top of the lap passes under the foot.
    def panel(u,v):
        x=-.854+.605*u+.011*math.sin(6*v+u)
        y=.249-1.10*v+.009*math.sin(9*u+3*v)
        fold=.014*math.sin(13*u+.42*math.sin(7*v))*(.4+.60*math.sin(math.pi*v))
        z=.915+.020*u+fold
        # The throat plate sits above the table. The guided corner bears on it beneath the foot.
        contact=max(0,min(1,(x+.47)/.040,(.168-y)/.045,(y+.128)/.045))
        z+=contact*(.933-z)
        if y<-.415:
            drop=-.415-y
            y=-.415-.068*(1-math.exp(-drop*12))-.027*math.sin(12*u)*min(1,drop/.19)
            z-=drop*.94
        return Vector((x,y,z))
    kit.kit["collision_ratio"]=.055
    nx,ny=26,42
    vs=[panel(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    quads=[(j*(nx+1)+i,j*(nx+1)+i+nx+1,j*(nx+1)+i+nx+2,j*(nx+1)+i+1)
           for j in range(ny) for i in range(nx)]
    def skin(name,verts,faces,mat,solid=False):
        part(name,verts,faces,mat,collision=solid,smooth=True)
    skin("Pulled canvas panel",vs,quads,madder,True)
    # Unsewn corner of the replacement gore turns back to expose its pale underside.
    w,h=16,26;patch=[]
    for j in range(h+1):
        for i in range(w+1):
            u,v=i/w,j/h
            lift=.048*u**5*v**4
            q=panel(.31+.52*u,.19+.54*v)
            patch.append(q+Vector((-.019*lift/.048,0,.006+lift)))
    fs=[(j*(w+1)+i,j*(w+1)+i+w+1,j*(w+1)+i+w+2,j*(w+1)+i+1) for j in range(h) for i in range(w)]
    skin("Diagonal reinforcing gore",patch,fs,cloth)
    for seam in (.32,.796):
        for n in range(22):
            v=.213+n*.0215
            p=panel(seam,v);q=panel(seam,v+.012)
            path("Lockstitch in repair patch",[p+Vector((0,0,.010)),q+Vector((0,0,.011))],.0025,ochre,True)


def lofting_battens():
    # Floor mould of a sail with a hollow leech. Cast ducks grip the sprung batten with tapered bills.
    kit.kit["collision_ratio"]=.16
    def leech(t):
        return Vector((2.47-1.97*t-.167*math.sin(math.pi*t),-1.66+3.49*t,.012))
    tack=Vector((.36,-1.59,.012));head=leech(1);clew=leech(0)
    for a,b in ((tack,head),(tack,clew)):
        path("Chalk strike",[a,a.lerp(b,.48)+Vector((.004,0,0)),b],.008,ivory)
    for k in (0,.046):
        path("Chalk seam allowance",[leech(i/55)+Vector((k,0,-.003)) for i in range(56)],.006,ivory)
    points=[leech(i/48)+Vector((.023,0,.004)) for i in range(49)]
    path("Sprung ash batten",points,.011,ochre)
    for t in (.06,.27,.49,.70,.92):
        q=leech(t)
        path("Witness mark",[q+Vector((-.058,-.029,0)),q+Vector((.085,.044,0))],.006,ivory)
        centre=q+Vector((.232,.078,.017))
        # Low domed iron body and swept clamping hook are separate castings.
        lathe("Batten weight",centre,(0,0,1),[(0,.087),(.021,.099),(.055,.090),(.081,.061),(.09,.035)],teal,24,collision=True)
        path("Duck bill",[centre+Vector((0,0,.074)),centre+Vector((-.078,-.026,.087)),
             q+Vector((.03,.010,.051)),q+Vector((.022,0,.016))],.010,brass)
    box("Tailor chalk stub",(.51,-1.47,.022),(.056,.033,.020),ivory,rotation=kit.Matrix.Rotation(.47,3,'Z'))


def bolt_rack():
    # Open spiral cross-sections leave the wood mandrels and cut bolt ends visible.
    for x in (-1.03,1.03):
        box("Rack upright",(x,0,.78),(.099,.102,1.61),wood,collision=True)
        bar("Low splayed foot",(x,-.36,.041),(x,.17,.041),.122,.080,wood,collision=True)
        bar("Side knee",(x,-.31,.065),(x,0,.515),.078,.076,wood)
    bar("Rear tie",(-1.08,.045,1.37),(1.08,.045,1.37),.078,.111,teal)
    for height,r,mat in ((.44,.163,indigo),(.88,.143,cloth),(1.325,.139,madder)):
        for x in (-1.03,1.03):
            bar("Roll arm",(x,0,height-.06),(x,-.27,height-.06),.057,.064,teal)
        pipe("Exposed spindle",(-1.10,-.226,height),(1.10,-.226,height),.033,wood,20)
        pipe("Wound canvas",(-.905,-.226,height),(.901,-.226,height),r,mat,44,collision=True)
        for side in (-1,1):
            x=side*.910
            steps=106
            path("Spiral cut selvage",[(x,-.226+(r-.003-(r-.043)*n/steps)*math.cos(n*TAU*3.3/steps),
                 height+(r-.003-(r-.043)*n/steps)*math.sin(n*TAU*3.3/steps)) for n in range(steps+1)],.0038,ochre,True)
        vs=[]
        for j in range(8):
            v=j/7
            for i in range(24):
                u=i/23
                vs.append((-.90+1.8*u,-.226-r-.025*math.sin(math.pi*v)-.006*math.sin(TAU*u*3)*v,
                           height-.125*v-.019*math.sin(math.pi*u)*v))
        fs=[(j*24+i,j*24+i+24,j*24+i+25,j*24+i+1) for j in range(7) for i in range(23)]
        part("Free edge of bolt",vs,fs,mat,smooth=True)


if __name__=="__main__":
    kits=[("FansSailLoft",loft_floor),("SailHoistFrame",hoisting_frame),("TornMadderSail",sail_for_repair),
          ("CanvasTreadle",treadle_machine),("SailMendingJob",mending_job),("LoftingBattens",lofting_battens),
          ("CanvasBoltRack",bolt_rack)]
    kit.build_collection(kits,HERE/"FansSailLoft.blend",Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT)
