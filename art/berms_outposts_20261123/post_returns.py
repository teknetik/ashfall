"""A parcel return counter, a repaired blue cup and a courier bag for the Post relay."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar, box, label, lathe, part, path, pipe, plate, steel, teal, rust, bone, ivory, rubber
from exploration import wood, brass, madder, indigo, ochre

paper,blue,bulb='BO_ParcelLetter','BO_CobaltGlaze','SS_FestoonBulb'
kraft,enamel,webbing='BO_ParcelPaper','SS_Enamel','BGC_Webbing_Olive'
for name,rgb in [(kraft,(.65,.55,.38)),(enamel,(.87,.82,.70)),(webbing,(.22,.18,.13)),(paper,(.78,.72,.55)),(blue,(.06,.19,.53)),(bulb,(.96,.83,.61))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*rgb,1)


def letter():
    # A shallow crease, cockled corners, and a spring clip at the top of a slanted writing board.
    def page(u,v,depth=0):
        return Vector((-.14+(u-.5)*.62,-.427+.218*v-depth,1.033+.489*v))
    corners=[page(0,0),page(1,0),page(1,1),page(0,1)]
    back=[p+Vector((0,.020,0)) for p in corners]
    part('Sloped writing board',corners+back,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),
         (2,6,7,3),(3,7,4,0)],wood,collision=True)
    for side in (-1,1):
        x=-.14+side*.25
        bar('Folding board stay',(x,.12,.99),(x,-.218,1.455),.023,.032,brass)
    nx,ny=12,14
    vs=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx,j/ny
            curl=.004+.005*math.sin(u*math.pi)*math.sin(v*math.pi)+.010*(abs(u-.5)*2)**5*(1-v)**2
            vs.append(page(.025+.95*u,.025+.94*v,curl))
    faces=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    sheet=part('Nell’s unfolded letter',vs,faces,paper)
    for loop in sheet.data.loops:
        j,i=divmod(loop.vertex_index,nx+1)
        sheet.data.uv_layers.active.data[loop.index].uv=(i/nx,j/ny)
    center=page(.5,.98,.012)
    box('Clip face',center,(.116,.015,.034),brass)
    path('Clip bail',[center+Vector((a,b,c)) for a,b,c in
         [(-.031,0,.013),(-.033,0,.057),(.033,0,.057),(.031,0,.013)]],.005,steel)


def cancellation_press():
    x,y,z=-.94,-.015,1.015
    box('Press base',(x,y,z+.022),(.35,.32,.045),teal,collision=True)
    lathe('Cast rear column',(x,y+.092,z+.042),(0,0,1),[(0,.085),(.039,.083),(.095,.052),(.37,.057)],teal,20)
    bar('Press bridge',(x,y+.091,z+.39),(x,y-.061,z+.39),.112,.076,teal)
    pipe('Ram bush',(x,y-.062,z+.30),(x,y-.062,z+.426),.057,teal,20)
    pipe('Steel ram',(x,y-.061,z+.155),(x,y-.061,z+.45),.03,steel,18)
    lathe('Cancellation die',(x,y-.061,z+.114),(0,0,1),[(0,.071),(.018,.071),(.046,.032)],brass,24)
    bar('Press lever',(x,y+.06,z+.435),(x,y-.266,z+.58),.025,.032,steel)
    lathe('Turned grip',(x,y-.245,z+.57),(0,-1,.45),[(0,.024),(.016,.035),(.10,.038),(.129,.026)],wood,18)
    box('Stamp pad',(x,y-.058,z+.060),(.207,.16,.027),rubber)


def counter():
    for x in (-1.19,1.19):
        for y in (-.38,.38):
            bar('Counter post',(x,y,-.42),(x,y,.976),.087,.095,teal,collision=True)
            box('Steel post sleeve',(x,y,.12),(.103,.106,.22),rust)
        box('End bearer',(x,0,.926),(.12,.92,.10),wood,collision=True)
    for y in (-.38,.38):
        bar('Long bearer',(-1.28,y,.924),(1.28,y,.924),.086,.095,steel)
    for j in range(5):
        box('Counter board',(0,-.387+j*.194,.985),(2.65,.190,.060),wood,collision=True)
    for x in (-.8,.19):
        box('Receipt drawer',(x,-.14,.77),(.77,.49,.22),teal)
        path('Drawer pull',[(x-.089,-.389,.79),(x-.08,-.437,.79),(x+.08,-.437,.79),(x+.089,-.389,.79)],.013,brass)
    plate('PARCEL RETURNS',.90,-.40,.79,.78,.16,steel)
    letter()
    cancellation_press()
    # The hooded lamp faces the paper from the upper left, leaving the approach to the desk open.
    pipe('Lamp standard',(-.64,.31,.998),(-.64,.31,1.94),.028,teal,20)
    path('Crooked lamp arm',[(-.64,.31,1.91),(-.64,.31,2.005),(-.63,.27,2.051),
         (-.57,.16,2.076),(-.47,-.41,2.076),(-.45,-.49,2.046),(-.45,-.51,1.988)],.023,brass)
    base=Vector((-.45,-.51,1.991))
    axis=Vector((.29,.21,-.73)).normalized()
    lathe('Desk lamp shade',base,axis,[(0,.048),(.025,.062),(.065,.065),(.153,.137),(.172,.143)],teal,36)
    lathe('Inner shade',base+axis*.173,axis,[(0,.136),(.008,.134)],ivory,32)
    lathe('Opal lens',base+axis*.183,axis,[(0,.089),(.024,.067),(.038,.022)],bulb,24)


def parcel():
    # A paper-lined presentation box with one flap bent outward.
    for x in (-.263,.263):
        box('Box end',(x,.012,.075),(.014,.375,.15),kraft,collision=True)
    box('Box rear',(0,.193,.075),(.53,.015,.15),kraft)
    box('Box front',(0,-.172,.038),(.53,.014,.076),kraft)
    box('Box bottom',(0,0,.02),(.526,.37,.040),kraft,collision=True)
    part('Folded back flap',[(-.26,.20,.145),(.26,.20,.145),(.25,.28,.175),(-.23,.27,.197)],
         [(0,1,2,3),(3,2,1,0)],kraft)
    for side in (-1,1):
        vs=[(side*.052,-.14,.055),(side*.22,-.157,.106),(side*.253,.031,.142),
            (side*.222,.14,.129),(side*.075,.125,.061),(side*.17,.003,.153)]
        faces=[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5)]
        part('Crumpled packing paper',vs,faces if side>0 else [tuple(reversed(f)) for f in faces],kraft)
    # A continuous blue shell with a pale interior. The lip and foot are glazed separately.
    cx,cy,cz=-.012,-.033,.055
    profile=[(0,.089),(.013,.095),(.028,.093),(.042,.101),(.192,.115),(.197,.119),
             (.207,.119),(.212,.114),(.205,.107),(.192,.105),(.044,.084),(.037,.077)]
    cup=lathe('Cobalt cup',(cx,cy,cz),(0,0,1),profile,blue,48,collision=True)
    cup.data.materials.append(kit.mats[enamel])
    for face in cup.data.polygons:
        if face.index>1+6*48:
            face.material_index=1
    path('Mended cup handle',[(cx+.099,cy,cz+.171),(cx+.143,cy,cz+.176),(cx+.182,cy,cz+.155),
         (cx+.192,cy,cz+.118),(cx+.174,cy,cz+.079),(cx+.137,cy,cz+.059),(cx+.094,cy,cz+.061)],.018,blue)
    # Dark hairline at the face and two shallow brass staples crossing it.
    path('Old hairline',[(cx+.071,cy-.081,cz+.179),(cx+.059,cy-.089,cz+.161),(cx+.065,cy-.088,cz+.136),
         (cx+.058,cy-.089,cz+.111),(cx+.044,cy-.095,cz+.097)],.0025,rust,fine=True)
    for z in (.128,.166):
        path('Brass repair staple',[(cx+.047,cy-.093,cz+z),(cx+.049,cy-.101,cz+z+.002),
             (cx+.073,cy-.084,cz+z+.008),(cx+.074,cy-.077,cz+z+.006)],.004,brass)
    box('Numbered parcel ticket',(-.15,-.184,.074),(.135,.009,.079),teal)
    label('17',(-.15,-.192,.073),.072,ivory)
    for x in (-.205,-.095):
        pipe('Ticket eyelet',(x,-.19,.098),(x,-.195,.098),.004,brass,8,fine=True)


def bag():
    # A soft-sided dispatch pannier over a folding hardwood luggage stand.
    for y in (-.26,.26):
        for s in (-1,1):
            bar('Scissor leg',(s*.54,y,-.26),(-s*.37,y,.56),.061,.076,wood,collision=True)
        pipe('Hinge pin',(0,y-.044,.272),(0,y+.044,.272),.036,brass)
    for y in (-.26,.26):
        box('Stand rail',(0,y,.547),(1.12,.06,.076),wood)
    for x in (-.40,-.17,.06,.29):
        box('Luggage web',(x,0,.559),(.11,.56,.03),indigo)
    n=42
    rings=[(.57,.42,.21),(.63,.495,.24),(.86,.47,.245),(1.03,.45,.219),(1.105,.402,.194)]
    verts=[]
    for j,(z,w,d) in enumerate(rings):
        for i in range(n):
            a=i*math.tau/n
            def power(value):return math.copysign(abs(value)**.43,value)
            x=w*power(math.cos(a));y=d*power(math.sin(a))
            y+=.021*math.sin(5.6*x+2.6*j)*math.sin(a)
            verts.append((x,y,z+.012*math.sin(3*a+.6*j)))
    faces=[tuple(reversed(range(n)))]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;faces.append((a,b,b+n,a+n))
    part('Sagging dispatch bag',verts,faces,indigo,collision=True,smooth=True)
    box('Dark bag lining',(0,0,1.064),(.78,.34,.04),rubber)
    for i in range(4):
        box('Letter bundle',(i*.095-.158,.037,1.067+.006*i),(.245,.18,.025),kraft)
    # Flap bends forward and hangs unevenly across the two buckles.
    verts=[]
    for j,(y,z) in enumerate([(.211,1.093),(.192,1.171),(.02,1.196),(-.195,1.164),(-.278,1.051),(-.282,.896)]):
        for i in range(13):
            x=(i/12-.5)*.86
            verts.append((x,y+.014*math.cos(11*x+j*.7),z-.038*math.cos(x*4)+.018*math.sin(9*x+j*.76)))
    faces=[(j*13+i,j*13+i+1,(j+1)*13+i+1,(j+1)*13+i) for j in range(5) for i in range(12)]
    part('Waxed canvas flap',verts,[tuple(reversed(f)) for f in faces],madder,smooth=True)
    path('Bound flap hem',verts[-13:],.012,indigo)
    for x in (-.265,.265):
        bar('Closure strap',(x,-.293,.983),(x,-.277,.756),.047,.019,webbing)
        path('Buckle',[(x+dx,-.296,.832+dz) for dx,dz in [(-.039,-.032),(.039,-.032),(.039,.032),(-.039,.032),(-.039,-.032)]],.007,brass)
    points=[(-.45,0,.98),(-.56,-.01,.90),(-.63,-.055,.59),(-.61,-.12,.32),
            (-.48,-.14,.235),(-.36,-.23,.27),(-.24,-.30,.48),(.44,-.30,.987)]
    for a,b in zip(points,points[1:]):
        bar('Shoulder webbing',a,b,.044,.010,webbing)



if __name__=='__main__':
    destination=Path(sys.argv[-1]) if '--' in sys.argv else kit.OUT
    kit.build_collection([('ReturnsCounter',counter),('BlueCupParcel',parcel),('CourierPannier',bag)],
                         HERE/'PostReturns.blend',destination)
