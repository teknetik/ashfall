"""Wide lofting floor, north-lit work roof, folding draught screens and a low cart ramp."""
from mathutils import Vector
from author import box,bar,part,pipe,steel,rust,teal,bone,stone
from exploration import wood,brass,ochre
from washes import heart


def board(name,vertices,face,thickness,material,solid=False):
    vs=[vertices[i] for i in face]
    vs.extend((x,y,z-thickness) for x,y,z in vs[:4])
    faces=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]
    return part(name,vs,faces,material,collision=solid)


def loft_floor():
    # The long boards preserve a clear area for laying out a small sail at full size.
    for x in (-2.78,0,2.78):
        for y in (-2.22,0,2.22):
            box("Pier block",(x,y,-.19),(.45,.45,.69),stone,collision=True)
    for y in (-2.22,-1.18,0,1.18,2.22):
        box("Floor bearer",(0,y,.163),(5.92,.132,.146),wood)
    for i in range(21):
        x=(i-10)*.289
        joint=((-1,1,-.40,.66,-1.62)[i%5])
        for start,end in ((-2.42,joint-.005),(joint+.005,2.42)):
            box("Loft floor plank",(x,(end+start)/2,.274),(.284,end-start,.079),wood,collision=True)
    for x in (-2.91,2.91):
        box("Curb ledger",(x,0,.33),(.086,4.86,.111),teal)
    # Two columns stay well outside the cart entrance in the long front wall.
    for x in (-2.81,2.81):
        for y,h in ((-2.23,2.58),(2.24,3.77)):
            box("Iron shoe",(x,y,.39),(.267,.26,.218),rust)
            bar("Square corner post",(x,y,.37),(x,y,h),.176,.176,wood,collision=True)
    for y,h in ((-2.23,2.57),(2.24,3.78)):
        bar("Deep eave beam",(-2.98,y,h),(2.98,y,h),.175,.185,wood,collision=True)
    for x in (-2.82,-1.42,0,1.42,2.82):
        bar("Roof rafter",(x,-2.47,2.56),(x,2.58,3.90),.104,.138,heart)
        if abs(x)>2:
            bar("Corner knee",(x,-2.22,1.95),(x,-1.54,2.83),.095,.115,wood)
            bar("Corner knee",(x,2.23,3.08),(x,1.67,3.63),.095,.115,wood)
    for y in (-2.40,-1.20,0,1.2,2.46):
        h=2.56+(y+2.47)*1.34/5.05
        box("Roof batten",(0,y,h+.074),(6.15,.080,.056),wood)
    def cover(name,x0,x1,y0,y1,material):
        vs=[]
        for y in (y0,y1):
            for x in (x0,x1):
                z=2.70+(y+2.47)*1.34/5.05
                vs.append((x,y,z))
        board(name,vs,(0,1,3,2),.012,material)
    for i in range(12):
        x=-3.22+i*.536
        cover("Standing seam roof",x,x+.535,-2.63,2.56,teal if i in (1,7,8) else steel)
        bar("Folded roof seam",(x,-2.63,2.68),(x,2.56,4.055),.026,.032,rust)
    # Spaced larch louvres under the high wall admit diffuse light on both faces of a pale sail.
    for x in (-2.80,0,2.8):
        bar("High wall mullion",(x,2.22,.35),(x,2.22,3.83),.109,.123,wood)
    for row in range(10):
        z=.48+.195*row
        box("Windward plank wall",(0,2.235,z),(5.70,.097,.190),wood,collision=True)
    for j in range(5):
        z=2.43+j*.24
        for xa,xb in ((-2.78,-.06),(.06,2.78)):
            vs=[(xa,2.16,z),(xb,2.16,z),(xb,2.31,z+.085),(xa,2.31,z+.085)]
            board("Angled timber louvre",vs,(0,1,2,3),.044,heart)
    for x in (-2.82,2.82):
        for j in range(5):
            h=.52+j*.246
            box("End screen plank",(x,1.04,h),(.09,2.46,.221),wood,collision=True)
        bar("End screen diagonal",(x,.04,.45),(x,2.16,1.56),.068,.086,teal)
    # Flared approach board is continuous at the deck sill and runs below grade at the toe.
    for i in range(8):
        x0=-1.04+i*.26;x1=x0+.255
        vs=[(x0,-4.20,-.13),(x1,-4.20,-.13),(x1,-2.42,.311),(x0,-2.42,.311)]
        board("Long ramp board",vs,(0,1,2,3),.039,wood,True)
    for x in (-1.05,1.05):
        bar("Raised ramp edge",(x,-4.16,-.077),(x,-2.40,.354),.075,.061,teal)
    from author import label
    box("Painted fascia",(-1.60,-2.336,2.55),(2.16,.056,.287),bone)
    label("SAIL LOFT",(-1.60,-2.367,2.55),1.52,steel)
    for x in (-2.58,-.62):
        pipe("Fascia nail",(x,-2.373,2.55),(x,-2.365,2.55),.016,brass,10)
