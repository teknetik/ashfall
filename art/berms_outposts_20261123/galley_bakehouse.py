"""Camp bake oven and meal equipment for the pressure-vessel galley."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import box,bar,lathe,pipe,part,path,rust,steel,ivory,rubber,TAU
from exploration import wood,ochre,brass

lime="HeroLimePlaster"
brick="BGC_Clay"
ashlar="VH_AshlarRough"
char="TR_Timber"
for name,rgb in [(lime,(.73,.65,.49)),(brick,(.54,.26,.15)),(ashlar,(.42,.36,.28)),(char,(.26,.16,.09))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*rgb,1)


def bake_oven():
    rng=random.Random(63)
    # The split fieldstone base leaves an open wood store beneath the hearth slab.
    for side in (-1,1):
        for course in range(4):
            for i,(a,b) in enumerate([(-1.01,-.35),(-.33,.32),(.34,1.01)] if course%2==0 else [(-1.01,-.63),(-.61,.03),(.05,.67),(.69,1.01)]):
                box("Coursed oven foot",(side*(.83+rng.uniform(-.015,.015)),(a+b)/2,-.19+course*.259),
                    (.39+rng.uniform(-.035,.032),b-a,.251),ashlar,collision=True)
    box("Rear foundation",(0,.84,.219),(1.54,.35,1.06),ashlar,collision=True)
    for i in range(12):
        x=-.50+(i%5)*.22+(i//5)*.042
        z=.055+(i//5)*.115
        pipe("Split fuel billet",(x,-.78+rng.uniform(-.18,.15),z),(x+rng.uniform(-.09,.09),.51,z+.03),
             rng.uniform(.057,.10),char,7)
    for i in range(4):
        box("Hearthstone",(0,-.95+i*.557,.776),(2.36,.554,.192),ashlar,collision=True)
    # Successive horseshoe sections make a hollow chamber with a recessed, soot-black mouth.
    def arc(y,w,h,base,rough=0):
        points=[(-w,y,.869)]
        for i in range(33):
            a=math.pi-i*math.pi/32
            d=1+rough*(.60*math.sin(7*a+y)+.34*math.sin(11*a-y*2))
            points.append((w*math.cos(a)*d,y,base+h*math.sin(a)*d))
        return points+[(w,y,.869)]
    def vault(name,sections,mat,solid=False,inward=False):
        n=len(sections[0])
        faces=[]
        for k in range(len(sections)-1):
            for i in range(n-1):
                a=k*n+i
                f=(a,a+n,a+n+1,a+1)
                faces.append(f[::-1] if inward else f)
        return part(name,[p for ring in sections for p in ring],faces,mat,collision=solid,smooth=True)
    outer=[arc(*spec,.012) for spec in [(-.758,.839,.646,1.06),(-.49,1.01,.844,1.075),
           (-.08,1.112,1.001,1.08),(.33,1.09,.978,1.06),(.61,.960,.870,1.04),(.86,.720,.617,1.04),
           (1.011,.461,.406,1.019),(1.087,.173,.170,.985),(1.10,.024,.030,.941)]]
    # Winding follows the outward normal on the front apron, outer shell and lining.
    vault("Hand-smoothed lime shell",outer,lime,True,True)
    def on_dome(k,t,offset=.004):
        row=int(k);column=int(t)
        a=Vector(outer[row][column]).lerp(Vector(outer[row][column+1]),t-column)
        b=Vector(outer[row+1][column]).lerp(Vector(outer[row+1][column+1]),t-column)
        v=a.lerp(b,k-row)
        return v+Vector((v.x,.35*v.y,v.z-1.06)).normalized()*offset
    for trail in [[(1.15,16.4),(1.41,17.4),(1.48,17.8),(1.78,18.1),(1.98,19.3),(2.26,20.1),(2.41,21.1)],
                  [(1.78,18.1),(1.92,17.8),(2.04,17.9),(2.37,17.4)],
                  [(3.89,24.0),(3.68,25.3),(3.97,25.9),(3.81,27.1),(3.91,28.2)]]:
        verts=[]
        for i,(k,t) in enumerate(trail):
            half=.006 if i not in (0,len(trail)-1) else .001
            verts.extend([on_dome(k-half,t),on_dome(k+half,t)])
        part("Hairline in fired render",verts,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(trail)-1)],char,fine=True)
    throat=arc(-.758,.438,.324,1.045)
    vault("Lime front apron",[throat,outer[0]],lime,True,True)
    sections=[arc(-.944,.438,.324,1.045),throat,arc(-.41,.676,.540,1.049),arc(.30,.62,.534,1.039),arc(.64,.321,.311,1.011)]
    vault("Refractory lining",sections,char,False)
    part("Dark back of firebox",sections[-1],[tuple(reversed(range(len(throat))))],char)
    box("Firebrick floor",(0,-.19,.889),(1.35,1.65,.035),brick,collision=True)
    for side in (-1,1):
        for i in range(2):
            box("Brick springer",(side*.514,-.857,.918+i*.10),(.149,.268,.096),brick,collision=True)
    for i in range(13):
        a=math.pi*i/13+.008;b=math.pi*(i+1)/13-.008
        coords=[(radius*math.cos(t),1.046+height*math.sin(t)) for radius,height,t in
                [(.438,.324,a),(.590,.476,a),(.590,.476,b),(.438,.324,b)]]
        verts=[(x,y,z) for y in (-.995,-.727) for x,z in coords]
        part("Hand-set firebrick voussoir",verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],brick,collision=True)
    for x in (-.84,.84):
        bar("Peel ledge bracket",(x,-.90,.51),(x,-1.36,.77),.048,.06,rust)
    box("Peel landing",(0,-1.213,.825),(1.95,.55,.10),ashlar,collision=True)
    lathe("Smoke collar",(0,-.47,1.865),(0,0,1),[(0,.217),(.13,.217),(.166,.145)],brick,32)
    lathe("Smoke stack",(0,-.47,1.989),(0,0,1),[(0,.133),(.51,.134),(.535,.147),(.568,.148),(.565,.116),(.46,.115)],rust,32,collision=True)
    # Soot darkens the brick throat. The empty bake chamber stays visible behind the landing.
    for x in (-.10,.10):
        bar("Chimney hood strap",(x,-.47,2.50),(x,-.47,2.70),.021,.030,steel)
    lathe("Rain hood",(0,-.47,2.657),(0,0,1),[(0,.208),(.028,.219),(.15,.026)],steel,24)


def hand_mill():
    # A scooped mill table keeps the meal coming off the stones and funnels it into the bowl.
    for x in (-.54,.54):
        for y in (-.405,.405):
            bar("Splayed mill leg",(x*1.17,y*1.16,-.27),(x*.94,y*.90,.86),.125,.14,wood,collision=True)
        bar("Foot rest",(x,-.4,.29),(x,.40,.29),.076,.098,wood)
    for i in range(7):
        box("Mill table board",(0,(i-3)*.144,.854),(1.39,.142,.101),wood,collision=True)
    for x in (-.70,.70):
        box("Meal table cheek",(x,0,.966),(.057,1.03,.194),wood,collision=True)
    box("Back of table",(0,.51,.964),(1.40,.050,.18),wood,collision=True)
    for x in (-.46,.46):
        box("Low table lip",(x,-.509,.940),(.475,.054,.104),wood)
    grit="HeroExposedStone"
    kit.mats[grit]=bpy.data.materials.new(grit)
    kit.mats[grit].diffuse_color=(.365,.347,.312,1)
    def stone(name,profile,seed):
        n=50
        verts=[];faces=[]
        for r,z in profile:
            for j in range(n):
                a=TAU*j/n
                d=1+.014*math.sin(5*a+seed)+.008*math.cos(9*a-.3*seed)
                verts.append((r*d*math.cos(a),r*d*math.sin(a),z+.0023*math.sin(7*a+.2*seed)))
        for k in range(len(profile)):
            l=(k+1)%len(profile)
            for j in range(n):
                i=(j+1)%n
                faces.append((k*n+j,k*n+i,l*n+i,l*n+j))
        part(name,verts,faces,grit,collision=True)
    stone("Bedstone",[(.041,.908),(.39,.908),(.436,.944),(.437,1.071),(.417,1.093),(.041,1.093)],8)
    stone("Beehive runner",[(.102,1.099),(.402,1.099),(.421,1.12),(.383,1.224),(.302,1.292),
                           (.162,1.318),(.135,1.302),(.107,1.245)],19)
    pipe("Lifting spindle",(0,0,.930),(0,0,1.176),.020,steel,14)
    lathe("Hand socket",(.259,-.152,1.272),(0,0,1),[(0,.060),(.094,.055),(.104,.047)],rust,22)
    lathe("Polished oak handle",(.259,-.152,1.338),(.08,-.04,1),[(0,.034),(.058,.038),(.18,.031),
          (.25,.038),(.27,.032),(.276,.023)],wood,24,collision=True)
    # The miller's wooden flour bowl sits on a low shelf directly under the gap in the table lip.
    for x in (-.205,.205):
        bar("Bowl shelf bracket",(x,-.38,.315),(x,-.746,.598),.062,.074,wood)
    box("Bowl shelf",(0,-.575,.614),(.66,.56,.063),wood,collision=True)
    lathe("Flour bowl",(0,-.62,.646),(0,0,1),[(0,.109),(.030,.137),(.12,.20),(.161,.217),(.170,.214),
          (.166,.201),(.055,.136),(.039,.118)],wood,38)
    lathe("Milled grain",(0,-.62,.705),(0,0,1),[(0,.145),(.046,.171),(.067,.130),(.084,.046),(.084,.012)],lime,38)



def peel_stand():
    # The loading peel and an iron ash rake lean in the notches of a low timber rest.
    for x in (-.39,.39):
        box("Rest foot",(x,0,-.027),(.28,.64,.28),ashlar,collision=True)
        bar("Leaned rack standard",(x,-.13,.015),(x,.149,1.14),.071,.073,wood,collision=True)
    for z,y in [(.211,-.091),(.903,.087)]:
        box("Tool rest",(0,y,z),(.91,.078,.095),wood,collision=True)
    for x in (-.31,-.088,.16,.33):
        pipe("Forged peg",(x,.078,.924),(x,-.076,.947),.016,rust,12)
    # Flat peel with a chamfered nose and raised central rib to take the threaded replacement handle.
    outline=[(-.194,0),(.194,0),(.236,.068),(.231,.379),(.147,.477),(.050,.536),
             (.035,.603),(-.035,.603),(-.050,.536),(-.147,.477),(-.231,.379),(-.236,.068)]
    def point(x,h,off=0):
        return (x-.172,-.38+.252*h+off,.095+h)
    n=len(outline)
    verts=[point(x,h,off) for off in (0,.030) for x,h in outline]
    faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(k,n+k,n+(k+1)%n,(k+1)%n) for k in range(n)]
    part("Pale wooden bread peel",verts,faces,wood,collision=True)
    bar("Blade spine",point(0,.25,-.016),point(0,.70,-.017),.053,.029,wood)
    pipe("Peel handle",point(0,.536),point(0,1.989),.025,wood,18,collision=True)
    pipe("Handle ferrule",point(0,.519),point(0,.674),.032,rust,20)
    for h in (.387,.483):pipe("Peened fixing",point(0,h,-.025),point(0,h,.039),.009,brass,12)
    bar("Rake shank",(.250,-.294,.130),(.22,.184,1.84),.023,.026,steel,collision=True)
    pipe("Rake grip",(.221,.133,1.657),(.219,.204,1.913),.028,wood,18)
    bar("Rake head",(.113,-.306,.129),(.389,-.306,.129),.030,.039,steel)
    for i in range(6):
        x=.117+i*.053
        bar("Ash rake tooth",(x,-.303,.137),(x,-.393,.067),.015,.017,steel)


def serving_lamp():
    bulb="SS_FestoonBulb"
    kit.mats[bulb]=bpy.data.materials.new(bulb)
    kit.mats[bulb].diffuse_color=(.92,.79,.53,1)
    axis=(0,0,-1)
    # The saddle straps attach to the inside of the pressure shell. Its salvaged cable feeds a spun dome.
    box("Shell saddle",(0,0,-.007),(.31,.118,.041),steel,collision=True)
    for x in (-.124,.124):
        pipe("Saddle bolt",(x,0,.004),(x,0,-.038),.018,brass,8)
    lathe("Suspension eye",(0,0,-.023),axis,[(0,.051),(.042,.045),(.06,.026)],rust,22)
    pipe("Flexible drop",(0,0,-.064),(0,0,-.448),.011,rubber,14)
    path("Braided return",[(.135,-.012,-.018),(.128,-.024,-.097),(.083,-.031,-.152),
         (.042,-.016,-.22),(.025,0,-.368),(0,0,-.421)],.009,rubber)
    lathe("Bayonet holder",(0,0,-.407),axis,[(0,.027),(.065,.041),(.090,.039)],brass,24)
    lathe("Pressed enamel shade",(0,0,-.469),axis,[(0,.035),(.032,.082),(.067,.137),(.139,.190),
          (.163,.206),(.179,.207),(.181,.195),(.154,.186),(.078,.120),(.037,.062)],"WB_TankTeal",36,collision=True)
    lathe("Opal spreader",(0,0,-.497),axis,[(0,.036),(.041,.064),(.089,.074),(.132,.054),(.147,.021)],bulb,28)
    for i in range(3):
        a=i*TAU/3
        def point(r,z):return (r*math.cos(a),r*math.sin(a),z)
        path("Copper wire guard",[point(.198,-.639),point(.159,-.682),point(.062,-.698)],.0048,brass,True)

def seed_loaf():
    bread="BO_CampLoaf"
    kit.mats[bread]=bpy.data.materials.new(bread)
    kit.mats[bread].diffuse_color=(.66,.42,.18,1)
    # Each slice has its own toast edge, interior pore map and irregular bottom crust.
    def loaf(name,sections,offset,angle):
        seg=56
        verts=[];faces=[];uvs=[]
        rotate=Matrix.Rotation(angle,3,'Z')
        def local(x,w,h,a):
            d=1+.014*math.sin(3*a+1.8*x)+.012*math.sin(7*a+5*x)
            elev=(1-math.cos(a))*.5
            z=max(.009,h*elev**1.10)
            y=w*math.sin(a)*d
            return Vector((x,y,z+(.005*math.sin(17*x+3*a)+.003*math.cos(7*a))*elev))
        for x,w,h in sections:
            for j in range(seg):
                verts.append(Vector(offset)+rotate@local(x,w,h,TAU*j/seg))
        def uv(x,j):
            return (.009+.48*(x+.246)/.501,.987-.974*j/seg)
        for k in range(len(sections)-1):
            for j in range(seg):
                n=(j+1)%seg
                faces.append((k*seg+j,k*seg+n,(k+1)*seg+n,(k+1)*seg+j))
                uvs.append([uv(sections[k][0],j),uv(sections[k][0],j+1),
                            uv(sections[k+1][0],j+1),uv(sections[k+1][0],j)])
        for end,k in enumerate((0,len(sections)-1)):
            ids=[k*seg+j for j in (range(seg-1,-1,-1) if end==0 else range(seg))]
            faces.append(tuple(ids))
            pixels=[]
            x,w,h=sections[k]
            for index in ids:
                pt=local(x,w,h,TAU*(index%seg)/seg)
                pixels.append((.75+.234*pt.y/.117,.085+.83*pt.z/.142))
            uvs.append(pixels)
        obj=part(name,verts,faces,bread,collision=True)
        layer=obj.data.uv_layers.active.data
        for face,coords in zip(obj.data.polygons,uvs):
            face.use_smooth=len(face.vertices)==4
            for i,coord in zip(face.loop_indices,coords):layer[i].uv=coord
    loaf("Cut seed loaf",[(-.245,.012,.026),(-.233,.049,.069),(-.215,.081,.106),(-.177,.102,.129),
         (-.11,.111,.143),(-.019,.116,.146),(.039,.113,.144),(.075,.112,.143)],(0,0,0),.08)
    loaf("Heelward bread slice",[(.077,.111,.142),(.095,.111,.141),(.101,.110,.140)],(.064,-.043,0),-.17)
    loaf("Second slice",[(.105,.110,.141),(.124,.109,.140),(.131,.108,.139)],(.125,-.062,0),-.31)
    # A few coarse crumbs on the bare chopping block make the separated slices read at standing height.
    rng=random.Random(439)
    for i in range(18):
        x=rng.uniform(.056,.265);y=rng.uniform(-.162,.103)
        if y>-.06 and x>.138:continue
        r=rng.uniform(.0015,.0047)
        part("Fallen crumb",[(x-r,y,0),(x,y-r,0),(x+r,y+.5*r,.001),(x+.4*r,y,r*1.45)],
             [(0,2,1),(0,1,3),(1,2,3),(2,0,3)],lime,fine=True)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    kit.build_collection([("CampBakeOven",bake_oven),("RotaryHandQuern",hand_mill),("GalleySeedLoaf",seed_loaf),("BakePeelStand",peel_stand),("GalleyServingLamp",serving_lamp)],
                         HERE/"FansBakehouse.blend",destination)
