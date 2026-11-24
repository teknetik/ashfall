"""A mineral-lined oval header trough, a brass delivery head and the draw point's measuring pail."""
from pathlib import Path
import math
import sys
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import TAU, bar, box, label, lathe, part, path, pipe, steel, rust, stone, teal, bone
from exploration import brass, copper, wood

water,deposit,enamel="HY_Water","BO_MineralLip","BGC_Enamel_Bone"
for name,colour in [(water,(.20,.24,.17)),(deposit,(.80,.75,.62)),(enamel,(.79,.74,.6)),("WS_ClearGlass",(.70,.82,.80))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*colour,1)


def perimeter():
    points=[]
    for end in (1,-1):
        start=-math.pi/2 if end==1 else math.pi/2
        for j in range(25):
            a=start+math.pi*j/24
            points.append((end*.85+.65*math.cos(a),.65*math.sin(a)))
        for j in range(1,32):
            points.append((end*(.85-1.70*j/32),end*.65))
    return points


def trough():
    rim=perimeter()
    n=len(rim)
    # Closed section through footing, exterior, chamfered lip, inner sill and floor.
    rows=[(.84,-.22),(.88,.13),(.994,.76),(1,.804),(.977,.842),(.897,.828),
          (.875,.797),(.863,.684),(.831,.476),(.795,.244),(.745,.178)]
    shell=[]
    for row,(scale,h) in enumerate(rows):
        for j,(x,y) in enumerate(rim):
            chip=.008*math.sin(j*.93)+.005*math.cos(j*1.79)
            shell.append((x*scale,y*scale,h+chip*(1 if row in (3,4,5) else .27)))
    quads=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
           for k in range(len(rows)-1) for j in range(n)]
    quads.append(tuple(range((len(rows)-1)*n,len(rows)*n)))
    part("Cast header trough",shell,quads,stone,collision=True)
    # Two historic waterlines taper out against the shaded end.
    for k,level in enumerate((.641,.712)):
        vv=[]
        for j,(x,y) in enumerate(rim):
            z=level+.008*math.sin(.23*j+k)+.002*math.sin(j)
            width=(.018+.008*math.sin(j*.17))*(1 if k==0 else .43)
            for h in (z,z+width):
                scale=.831+(h-.476)*(.863-.831)/(.684-.476)-.002
                vv.append((x*scale,y*scale,h))
        fs=[(2*j+1,2*((j+1)%n)+1,2*((j+1)%n),2*j) for j in range(n) if j%31!=20]
        part("Mineral tide mark",vv,fs+list(map(tuple,map(reversed,fs))),deposit)
    # Tight radial ripples break up near the outlet, then flatten across the quiet end.
    surface=[]
    for ring in range(1,28):
        t=ring/27
        for x,y in rim:
            x,y=x*.851*t,y*.851*t
            r=math.hypot(x+.95,y)
            h=.605+.0060*math.sin(r*58)*math.exp(-2.8*r)+.0028*math.sin(13*x+6*y)
            surface.append((x,y,h))
    centre=len(surface);surface.append((0,0,.605))
    fs=[(centre,j,(j+1)%n) for j in range(n)]
    fs.extend((k*n+j,(k+1)*n+j,(k+1)*n+(j+1)%n,k*n+(j+1)%n) for k in range(26) for j in range(n))
    part("Rippled water surface",surface,fs,water,smooth=True)
    for y in (-1,1):
        for x in (-.54,.43):
            bar("Clamp strap",(x,y*.57,.17),(x,y*.647,.746),.080,.027,rust)
            for z in (.265,.677):
                by=y*(.58+.065*(z-.17)/.576)
                pipe("Clamp bolt",(x,by,z),(x,by+y*.036,z),.028,steel,6,fine=True)
    for i in range(3):
        box("Pail stand course",(.99+(i-1)*.23,.92,.094),(.225,.44,.35),stone,collision=True)
    # A runner polished along the spot where heavy pails are set down.
    for x in (.81,1.16):
        box("Oak runner",(x,.92,.289),(.10,.40,.044),wood,collision=True)
    box("Cast number plate",(0,-.631,.53),(.75,.031,.135),teal)
    label("HEADER  03",(0,-.651,.53),.61,bone)
    box("Draw side plate",(0,.631,.53),(.75,.031,.135),teal)
    label("HEADER  03",(0,.651,.53),.61,bone).rotation_euler.z=math.pi


def delivery():
    lathe("Cast base",(0,0,-.27),(0,0,1),[(0,.25),(.31,.25),(.34,.208),(.43,.16)],stone,32,collision=True)
    lathe("Riser",(0,0,.12),(0,0,1),[(0,.14),(.07,.16),(.105,.102),(.70,.102),(.76,.14),(.82,.14),
          (.85,.090),(1.07,.09)],teal,32,collision=True)
    for j in range(6):
        a=TAU*j/6
        pipe("Flange stud",(.114*math.cos(a),.114*math.sin(a),.928),
             (.114*math.cos(a),.114*math.sin(a),.970),.019,steel,6)
    pts=[(0,0,1.13),(0,0,1.27)]
    pts.extend((.16-.16*math.cos(j*math.pi/20),0,1.27+.16*math.sin(j*math.pi/20)) for j in range(1,11))
    pts.extend([(.52,0,1.43),(.58,0,1.416),(.625,0,1.38),(.644,0,1.33),(.644,0,1.26)])
    path("Return spout",pts,.076,copper)
    lathe("Outlet rim",(.644,0,1.246),(0,0,1),[(0,.085),(.019,.088),(.046,.076)],brass,28)
    # A dark recess below the lip reads as the open bore from ground level.
    pipe("Outlet bore",(.644,0,1.244),(.644,0,1.247),.064,steel,24)
    path("Water from the delivery head",[(.644,0,1.244),(.645,.001,1.17),(.650,.002,1.02),
         (.653,.006,.85),(.657,.009,.70),(.66,.010,.605)],.016,"WS_ClearGlass")
    pipe("Stopcock neck",(0,0,1.00),(0,-.215,1.00),.053,brass,20)
    centre=(0,-.24,1.00)
    circle=[(.137*math.cos(TAU*j/36),-.24,1+.137*math.sin(TAU*j/36)) for j in range(37)]
    path("Handwheel rim",circle,.023,rust)
    for j in range(4):
        a=j*math.pi/2
        bar("Handwheel spoke",centre,(.128*math.cos(a),-.24,1+.128*math.sin(a)),.026,.028,rust)
    pipe("Stopcock centre",(0,-.268,1),(0,-.219,1),.035,brass,6)


def measure_pail():
    profile=[(0,.148),(.012,.155),(.034,.147),(.297,.190),(.33,.199),(.342,.196),
             (.344,.187),(.332,.183),(.294,.182),(.038,.137),(.027,.130)]
    bowl=lathe("Draw pail",(0,0,0),(0,0,1),profile,enamel,48,collision=True)
    bowl.data.materials.append(kit.mats[steel])
    for face in bowl.data.polygons:
        if 1+4*48<=face.index<1+6*48:face.material_index=1
    for x in (-.186,.186):
        bar("Rolled ear",(x,0,.246),(x*1.05,0,.329),.027,.060,steel)
        pipe("Bail swivel",(x*.95,0,.302),(x*1.10,0,.302),.020,brass,16)
    pts=[(.20*math.cos(math.pi*j/32),.058*math.sin(math.pi*j/32),.304+.195*math.sin(math.pi*j/32)) for j in range(33)]
    path("Wire bail",pts,.009,steel)
    bar("Turned grip",(-.059,.057,.491),(.059,.057,.491),.031,.031,wood)
    for i in range(4):
        z=.103+i*.054
        y=-(.147+(z-.034)*.043/.263)
        box("Graduation stamp",(-.015,y-.002,z),(.047 if i%2 else .076,.007,.006),steel,fine=True)
    box("Capacity plate",(0,-.189,.292),(.112,.012,.044),teal)
    label("25 L",(0,-.197,.292),.083,enamel)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("HeaderTrough",trough),("DeliveryHead",delivery),("DrawPail",measure_pail)],
                         HERE/"AquiferDraw.blend",destination)
