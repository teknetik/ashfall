"""Relay test instruments, with engraved scales, a clock chart and three ceramic cable heads."""
import math
import bpy
import author as kit
from author import bar,box,ivory,label,lathe,part,path,pipe,rubber,rust,steel,teal,bone
from exploration import brass,copper,ochre,wood

chart="BO_KnollCharts"
bulb="SS_FestoonBulb"
for name,rgb in [(chart,(.82,.77,.62)),(bulb,(1,.90,.70))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*rgb,1)


def printed_face(name,verts,coords):
    obj=part(name,verts,[tuple(range(len(verts)))],chart)
    uv=obj.data.uv_layers.active.data
    for i,(u,v) in enumerate(coords):
        uv[i].uv=(u/2048,1-v/1024)


def bridge():
    for x in (-1.08,1.08):
        for y in (-.341,.341):
            box("Flanged foot",(x,y,.028),(.127,.12,.055),steel,collision=True)
            bar("Square angle leg",(x,y,.051),(x,y,.91),.069,.080,teal,collision=True)
        bar("Bench end stretcher",(x,-.341,.219),(x,.341,.219),.067,.06,teal)
    for y in (-.34,.34):
        bar("Bench apron",(-1.14,y,.855),(1.14,y,.855),.074,.102,teal)
    bar("Low back stretcher",(-1.09,.34,.224),(1.09,.34,.224),.065,.065,teal)
    for i in range(5):
        box("Oiled hardwood top",(0,-.34+i*.17,.93),(2.39,.168,.073),wood,collision=True)
    for x in (-.72,-.08):
        box("Tool drawer",(x,-.025,.714),(.62,.63,.236),teal,collision=True)
        path("Drawer pull",[(x-.092,-.346,.75),(x-.089,-.388,.738),(x+.089,-.388,.738),(x+.092,-.346,.75)],.012,brass)
    box("Two meter bridge",(-.42,.115,1.172),(1.35,.42,.41),steel,collision=True)
    box("Instrument panel",(-.42,-.102,1.177),(1.29,.021,.346),teal)
    for j,x in enumerate((-.751,-.096)):
        box("Meter rim",(x,-.128,1.204),(.519,.048,.263),brass)
        w,h=.491,.240
        printed_face("Printed bridge scale",[(x-w/2,-.154,1.204-h/2),(x+w/2,-.154,1.204-h/2),
            (x+w/2,-.154,1.204+h/2),(x-w/2,-.154,1.204+h/2)],
            [(1024,512*(j+1)),(2048,512*(j+1)),(2048,512*j),(1024,512*j)])
        bar("Meter needle",(x,-.159,1.094),(x+(.078 if j else -.032),-.159,1.274),.005,.005,rust)
        for xx in (-.28,.28):
            for zz in (-.127,.127):
                pipe("Meter screw",(x+xx,-.116,1.204+zz),(x+xx,-.125,1.204+zz),.010,brass,8,fine=True)
    box("Socket block",(.66,.070,1.037),(.66,.49,.14),bone,collision=True)
    for i in range(6):
        x=.423+i*.093
        lathe("Test socket",(x,.161,1.106),(0,0,1),[(0,.030),(.018,.031),(.028,.023)],brass,16)
        pipe("Socket recess",(x,.161,1.131),(x,.161,1.137),.013,rubber,12)
    lathe("Selector",(.785,-.04,1.106),(0,0,1),[(0,.076),(.027,.076),(.037,.065)],steel,24)
    box("Selector pointer",(.785,-.016,1.150),(.022,.089,.027),ivory)
    for x,m,s in [(.423,rust,-1),(.609,rubber,1)]:
        lathe("Plug sleeve",(x,.161,1.131),(0,0,1),[(0,.021),(.045,.029),(.074,.022)],m,16)
        path("Loose patch lead",[(x,.161,1.2),(x+s*.053,.13,1.23),(x+s*.135,-.055,1.2),
            (x+s*.17,-.226,1.04),(x+s*.12,-.388,.991),(x+s*.012,-.483,.889),
            (x-s*.045,-.489,.845),(x-s*.087,-.456,.926),(x-s*.110,-.374,.981)],.009,m)
    # The recorder and its chart sit on the right end of the bench's back shelf.
    box("Raised recorder shelf",(.70,.20,1.415),(.89,.405,.05),wood,collision=True)
    for x in (.31,1.09):
        bar("Shelf bracket",(x,.332,.969),(x,.332,1.389),.041,.045,steel)
        bar("Shelf brace",(x,.332,1.198),(x,.031,1.389),.025,.025,steel)


def recorder():
    # The clockwork recorder stands on its feet. A thin steel guard is swung clear of the paper.
    for x in (-.232,.232):
        box("Case foot",(x,0,.021),(.102,.232,.042),rubber,collision=True)
    box("Recorder back case",(0,.010,.373),(.642,.211,.664),teal,collision=True)
    for x in (-.294,.294):
        box("Raised case lip",(x,-.110,.381),(.050,.043,.609),steel)
    lathe("Chart drum",(0,-.101,.398),(0,-1,0),[(0,.279),(.036,.284),(.050,.271)],brass,64)
    rad=.264
    angles=[i*math.tau/96 for i in range(96)]
    printed_face("Clock chart",[(rad*math.cos(a),-.154,.398+rad*math.sin(a)) for a in angles],
                 [(512+494*math.cos(a),512-494*math.sin(a)) for a in angles])
    lathe("Spindle cap",(0,-.156,.398),(0,-1,0),[(0,.022),(.015,.016),(.021,.009)],brass,20)
    arm=[(.234,-.160,.175),(.203,-.174,.288),(.171,-.176,.375),(-.060,-.175,.401),(-.152,-.161,.434)]
    path("Recording arm",arm,.0065,steel)
    pipe("Red pen nib",arm[-1],(-.154,-.155,.435),.006,rust,12)
    lathe("Pen carriage bearing",arm[0],(0,-1,0),[(0,.029),(.018,.029),(.023,.017)],brass,18)
    for z in (.14,.55):
        pipe("Case hinge",(-.317,-.123,z),(-.317,-.123,z+.083),.019,brass,16)
    # Door open about 100 degrees; the face can be read through the opening.
    xa,ya=-.321,-.122
    xb,yb=-.411,-.686
    for z in (.085,.669):
        bar("Open case guard",(xa,ya,z),(xb,yb,z),.025,.025,teal)
    for x,y in ((xa,ya),(xb,yb)):
        bar("Guard upright",(x,y,.085),(x,y,.669),.025,.025,teal)
    label("R 04",(0,-.113,.089),.135,ivory)


def cable_frame():
    for x in (-.49,.49):
        box("Bolted sole",(x,0,.033),(.24,.52,.066),rust,collision=True)
        box("Cable riser upright",(x,.09,.85),(.075,.09,1.64),teal,collision=True)
        bar("Base knee",(x,-.176,.067),(x,.08,.35),.045,.045,steel)
    box("Headboard",(0,.075,1.21),(1.06,.082,.73),teal,collision=True)
    for z in (.34,.76,1.55):
        box("Rivet strap",(0,.011,z),(1.10,.052,.065),steel)
    for i,x in enumerate((-.32,0,.32)):
        pipe("Cable gland",(x,-.084,.025),(x,-.084,.205),.060,steel,16)
        path("Armoured cable",[(x,-.084,.052),(x,-.084,.38),(x+.040,-.11,.57),(x+.022,-.12,.76),
            (x,-.13,.87)],.042,rubber)
        bar("Porcelain seat",(x,.02,.911),(x,-.17,.911),.16,.086,rust)
        profile=[(0,.064),(.071,.064)]
        for j in range(4):
            z=.072+j*.104
            profile.extend([(z,.058),(z+.018,.087),(z+.033,.109),(z+.048,.108),(z+.067,.060),(z+.095,.053)])
        profile.extend([(.505,.051),(.535,.045)])
        lathe("Ivory bell stack",(x,-.137,.924),(0,0,1),profile,ivory,32,collision=True)
        pipe("Terminal stud",(x,-.137,1.46),(x,-.137,1.52),.023,brass,12)
        path("Copper loop",[(x,-.137,1.49),(x-.038,-.143,1.56),(x-.047,-.072,1.61),(x,.034,1.618)],.013,copper)
        box("Number tablet",(x,-.023,1.241),(.123,.030,.071),bone)
        label(str(i+1),(x,-.041,1.241),.047,steel)
    box("Maker strip",(0,-.020,.685),(.57,.025,.117),ochre)
    label("NORTH LOOP",(0,-.037,.685),.47,steel)
