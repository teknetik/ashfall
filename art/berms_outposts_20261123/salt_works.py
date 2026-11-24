"""Mineral terraces and drying screens for the broken delivery main at the south wash."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import bar, box, part, path, pipe, lathe, steel, rust, stone, teal, ivory, TAU
from exploration import wood, madder

crust = "BO_MineralCrust"
lip = "BO_MineralLip"
sand = "WFD_Sand"
for name,rgb in [(crust,(.74,.66,.54)),(lip,(.88,.82,.67)),(sand,(.48,.34,.22))]:
    kit.mats[name] = bpy.data.materials.new(name)
    kit.mats[name].diffuse_color = (*rgb,1)


# Ground LOD0 sampled at metre intervals in the installed plot, relative to its Unity pivot.
# Columns span Blender x=-3..3, rows y=-4..4. At yaw 180 these coincide with game X and Z.
BED = [
    (.091,.079,.045,.011,-.021,-.070,-.111),
    (.048,.042,.026,-.006,-.036,-.089,-.143),
    (.004,-.002,.005,-.003,-.033,-.087,-.152),
    (-.039,-.029,-.002,-.005,-.019,-.080,-.155),
    (-.025,-.024,.003,.000,-.019,-.096,-.171),
    (.014,.009,.016,.003,-.029,-.109,-.195),
    (.053,.048,.032,-.004,-.036,-.120,-.212),
    (.092,.070,.033,-.004,-.040,-.117,-.196),
    (.108,.063,.025,-.012,-.050,-.110,-.171),
]


def ground(x,y):
    i,j=math.floor(x)+3,math.floor(y)+4
    u,v=x-math.floor(x),y-math.floor(y)
    return ((1-u)*BED[j][i]+u*BED[j][i+1])*(1-v)+((1-u)*BED[j+1][i]+u*BED[j+1][i+1])*v


def basin(name, center, radii, angle, seed):
    """Broad shelves with a dry interior. The last course disappears below grade."""
    rng = random.Random(seed)
    count = 58
    phases = [rng.uniform(0,TAU) for _ in range(4)]
    heights = [rng.uniform(-.014,.014) for _ in range(count)]
    vertices = [(center[0],center[1],ground(*center)+.024)]
    courses = [(.26,.024),(.51,.029),(.61,.045),(.65,.048),(.75,.057),
               (.83,.056),(.88,.080),(.901,.077),(.97,.047),(1.10,.014),(1.26,-.048)]
    for radius, height in courses:
        for i in range(count):
            t = TAU*i/count
            wobble = 1+sum(k*math.sin(n*t+p) for n,k,p in zip((2,3,5,9),(.08,.147,.071,.039),phases))+.017*math.sin(17*t+phases[1])
            a = radii[0]*radius*wobble*math.cos(t)
            b = radii[1]*radius*wobble*math.sin(t)
            x = center[0]+a*math.cos(angle)-b*math.sin(angle)
            y = center[1]+a*math.sin(angle)+b*math.cos(angle)
            h = ground(x,y)+height+heights[i]*radius+.023*math.sin(t+phases[1])*radius
            vertices.append((x,y,h))
    faces = [(0,i+1,1+(i+1)%count) for i in range(count)]
    for row in range(len(courses)-1):
        for i in range(count):
            a = 1+row*count+i
            b = 1+row*count+(i+1)%count
            faces.append((a,a+count,b+count,b))
    obj = part(name,vertices,faces,crust,collision=True,smooth=True)
    obj.data.materials.append(kit.mats[lip])
    obj.data.materials.append(kit.mats[sand])
    for row in range(len(courses)-1):
        for i in range(count):
            t=TAU*i/count
            poly=obj.data.polygons[count*(row+1)+i]
            if row == len(courses)-2:
                poly.material_index=2
            elif row in (2,6) and math.sin(2*t+phases[1])+.64*math.cos(5*t+phases[2])>.06:
                poly.material_index=1
    # Broad scale variation around the pan keeps adjacent shelves from sharing a repeated stamp.
    for loop in obj.data.uv_layers.active.data:
        loop.uv = loop.uv*.49 + Vector((seed*.17,seed*.08))


def crystal_cluster(rng, x, y, z, pieces, scale=1):
    verts, faces = [], []
    for _ in range(pieces):
        cx,cy = x+rng.uniform(-.16,.16),y+rng.uniform(-.12,.12)
        size = rng.uniform(.021,.068)*scale
        yaw = rng.uniform(-.8,.8)
        base = len(verts)
        for tier,w,dz in [(0,.80,0),(1,1,.57),(2,.72,.88)]:
            for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                dx,dy = size*u*w,size*.84*v*w
                verts.append((cx+dx*math.cos(yaw)-dy*math.sin(yaw)+size*tier*.10,
                              cy+dx*math.sin(yaw)+dy*math.cos(yaw),z+size*(dz+.18*v+.09*u)))
        for j in range(8):
            k=(j//4)*4+(j+1)%4
            faces.append((base+j,base+k,base+k+4,base+j+4))
        faces.append(tuple(base+i for i in (8,9,10,11)))
    part("Cleaved mineral grains",verts,faces,lip,fine=True)


def runoff():
    # At placement the south end is directly below the fractured pipe mouth.
    basin("Scalloped rim of the upper pool",(-.32,-1.44),(.94,1.18),-.42,39)
    basin("Middle evaporation shelf",(.18,.16),(1.25,1.11),.42,81)
    basin("Fan at the dry spillway",(-.50,1.71),(1.39,.86),-.25,52)
    rng=random.Random(493)
    for x,y in [(-.31,-1.39),(-.08,.10),(.28,.38),(-.47,1.74)]:
        crystal_cluster(rng,x,y,ground(x,y)+.027,18,.63)


def drain_tray(x, y, z, width, length):
    # Alder slats leave narrow air gaps. Residue is thicker at the lower outside end.
    for side in (-1,1):
        box("Tray end",(x+side*width*.5,y,z+.08),(.064,length+.10,.16),wood,collision=True)
        box("Tray rail",(x,y+side*length*.5,z+.08),(width,.052,.16),wood)
    for j in range(8):
        dx=width*((j+.5)/8-.5)
        box("Drying slat",(x+dx,y,z),(width/8-.018,length,.043),wood)
    rng=random.Random(round(330*x))
    for i in range(6):
        crystal_cluster(rng,x+rng.uniform(-.32,.27),y+rng.uniform(-.15,.17),z+.038,14)


def drying_rack():
    for x in (-1.25,1.25):
        for y in (-.41,.41):
            bar("Splayed trestle",(x*1.08,y*1.36,-.25),(x,y,.91),.105,.115,wood,collision=True)
        bar("Trestle bearer",(x,-.56,.88),(x,.56,.88),.115,.143,teal,collision=True)
    for y in (-.40,.40):
        bar("Drying bed rail",(-1.41,y,.84),(1.41,y,.84),.134,.153,wood,collision=True)
        bar("Trestle diagonal",(-1.312,y*1.229,.17),(1.260,y*1.039,.79),.062,.078,teal)
    drain_tray(-.66,0,.943,1.19,.84)
    drain_tray(.66,0,.943,1.19,.84)
    # Leaning sieve, roughly 55 degrees: the diamond weave is clipped to the rectangular wooden rim.
    def sieve(u,v):
        return Vector((.74+u,.48+.48*v,1.02+.85*v))
    corners=[(-.49,0),(.49,0),(.49,.96),(-.49,.96)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        bar("Hand sieve rail",sieve(*a),sieve(*b),.045,.056,wood,collision=True)
    for slope in (-1,1):
        for n in range(-14,29):
            intercept=n*.058
            ends=[]
            for u in (-.46,.46):
                v=intercept+slope*u
                if .028<=v<=.935: ends.append((u,v))
            for v in (.028,.935):
                u=(v-intercept)/slope
                if -.46<=u<=.46: ends.append((u,v))
            if len(ends)==2:
                pipe("Galvanized sieve wire",sieve(*ends[0]),sieve(*ends[1]),.0045,steel,6,fine=True)
    bar("Screen rest",(.74,.49,.84),(.74,.94,1.82),.053,.07,teal)
    # A rake rests diagonally against the side of the bed, with a forged ferrule and bent teeth.
    start=Vector((-1.56,-.61,.07)); end=Vector((-.62,-.54,1.23))
    pipe("Worn rake handle",start,end,.029,wood,14)
    pipe("Rake ferrule",start,start.lerp(end,.12),.043,rust,12)
    bar("Rake back",start+Vector((0,-.21,0)),start+Vector((0,.21,0)),.038,.047,rust)
    for n in range(7):
        y=start.y+(n-3)*.065
        path("Rake tooth",[(start.x,y,start.z),(start.x-.102,y,.053),(start.x-.157,y,.004)],.012,steel)
    # Cloth tag tied to the upper frame. One corner has curled up in the wind.
    part("Knotted madder tag",[(.26,.89,1.80),(.31,.88,1.84),(.38,.80,1.67),
         (.44,.78,1.62),(.37,.78,1.61),(.33,.81,1.65)],[(0,1,2,5),(5,2,3,4)],madder)


if __name__ == "__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("MineralRunoff",runoff),("SaltDryingRack",drying_rack)],HERE/"SaltWorks.blend",destination)
