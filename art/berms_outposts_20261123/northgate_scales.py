"""Beam balance, ticket stamping clock and boxed check weights for the mineral tram."""
import math
import bpy
from mathutils import Vector
import author as kit
from author import bar,box,bone,ivory,label,lathe,part,path,pipe,rubber,rust,steel,teal
from exploration import brass,ochre,wood

paper="BO_WeighTicket"
kit.mats[paper]=bpy.data.materials.new(paper)
kit.mats[paper].diffuse_color=(.74,.66,.47,1)


def printed(name,verts,pixels):
    obj=part(name,verts,[(0,1,2,3)],paper)
    uv=obj.data.uv_layers.active.data
    for i,(x,y) in enumerate(pixels):uv[i].uv=(x/1536,1-y/1024)


def scale():
    # The rod emerges from the floor at the heel of the beam. A free-standing A frame carries the fulcrum.
    box("Cast sole plate",(0,.0,.048),(1.68,.59,.096),teal,collision=True)
    box("Inlaid access panel",(-.40,0,.104),(.48,.32,.024),steel)
    for x in (-.72,.72):
        for y in (-.215,.215):pipe("Anchor nut",(x,y,.09),(x,y,.133),.039,rust,6)
    for y in (-.12,.12):
        bar("Fork of scale standard",(-.62,y,.109),(-.355,y,1.32),.071,.080,teal,collision=True)
        bar("Fork of scale standard",(-.08,y,.109),(-.32,y,1.32),.071,.080,teal,collision=True)
        bar("Cross web",(-.50,y,.56),(-.19,y,.56),.049,.049,teal)
    pipe("Hardened knife edge",(-.342,-.19,1.31),(-.342,.19,1.31),.043,brass,20)
    pipe("Scale linkage rod",(-.610,0,.10),(-.610,0,1.285),.021,steel,18)
    for z in (.235,1.234):
        lathe("Link adjuster",(-.610,0,z),(0,0,1),[(0,.031),(.072,.032),(.08,.024)],brass,8)
    # Two independent poises resolve coarse and fine load on the same casting.
    for row,(z,lo,hi,reading,capacity) in enumerate([(1.332,-.67,.742,3.5,5),(1.159,-.21,.723,360,500)]):
        box("Weigh beam",((lo+hi)/2,0,z),(hi-lo,.104,.109),steel,collision=True)
        draw_lo=-.172
        verts=[(draw_lo,-.054,z-.040),(hi-.046,-.054,z-.040),(hi-.046,-.054,z+.040),(draw_lo,-.054,z+.040)]
        edge=1024+row*256
        printed("Graduation strip",verts,[(edge+245,1020),(edge+245,3),(edge+4,3),(edge+4,1020)])
        # The red index fingers retain the last gross load on ticket 00417.
        tick_pixel=32+950*reading/capacity
        finger=draw_lo+(hi-.046-draw_lo)*(tick_pixel-3)/(1020-3)
        poise=finger-.068
        box("Sliding poise",(poise,0,z+.018),(.119,.16,.185),brass,collision=True)
        box("Poise finger",(poise+.068,-.086,z-.002),(.020,.015,.063),rust)
        lathe("Lock knob",(poise,0,z+.113),(0,0,1),[(0,.015),(.025,.018),(.030,.036),(.050,.036)],steel,16)
    box("Beam coaming",(.764,0,1.294),(.065,.10,.251),teal)
    bar("Pointer arm",(.782,0,1.31),(.887,0,1.327),.013,.018,brass)
    for x in (.858,.909):
        bar("End support",(x,0,.103),(x,0,1.274),.031,.042,teal,collision=True)
    box("Zero line",(.890,.042,1.330),(.107,.020,.211),ivory)
    box("Index mark",(.89,.029,1.329),(.103,.012,.010),steel)
    lathe("Balancing counterweight",(-.655,0,1.307),(0,0,-1),[(0,.028),(.072,.031),(.084,.095),(.167,.088),(.18,.067)],rust,24)
    box("Scale plate",(-.342,-.173,.844),(.264,.03,.098),brass)
    label("T  /  5",(-.342,-.193,.844),.196,steel)


def press():
    # A slotted cast head and a long hand lever stamp the copy that travels with the load.
    box("Press foot",(-.178,.055,.035),(.328,.324,.070),steel,collision=True)
    for x in (-.302,-.050):
        for y in (-.070,.157):pipe("Fixing", (x,y,.065),(x,y,.083),.015,brass,8)
    box("Anvil",(-.176,.04,.100),(.28,.216,.062),brass)
    box("Press back",(-.176,.148,.239),(.249,.092,.335),teal,collision=True)
    box("Type case",(-.176,.048,.353),(.285,.213,.134),teal,collision=True)
    for x in (-.241,-.118):
        pipe("Plunger",(x,-.005,.215),(x,-.005,.314),.020,steel,16)
    box("Number head",(-.176,-.004,.199),(.223,.097,.045),steel)
    pipe("Lever fulcrum",(-.341,.051,.383),(-.021,.051,.383),.034,brass,18)
    bar("Pump handle",(-.028,.05,.384),(.013,-.125,.511),.030,.037,rust)
    pipe("Oak grip",(.013,-.125,.511),(.024,-.238,.580),.027,wood,16)
    # The carbon copy protrudes under the platen. The original lies on the sloping ticket board.
    box("Copy at the anvil",(-.176,-.086,.134),(.199,.239,.006),ivory)
    w,h=.245,.222
    tilt=math.radians(32)
    base=Vector((.167,-.069,.037))
    dx=Vector((w/2,0,0));up=Vector((0,math.cos(tilt)*h,math.sin(tilt)*h))
    a,b=base-dx,base+dx
    verts=[a,b,b+up,a+up]
    part("Oak ticket board",[a-Vector((.02,.014,.013)),b+Vector((.02,-.014,-.013)),
         b+up+Vector((.02,.014,-.013)),a+up+Vector((-.02,.014,-.013))],[(0,1,2,3)],wood,collision=True)
    printed("Stamped weigh ticket",verts,[(1,1023),(1023,1023),(1023,1),(1,1)])
    for x in (.083,.246):
        pipe("Ticket bar post",(x,.107,.115),(x,.107,.153),.006,brass,10)
    pipe("Top clip",(.074,.107,.152),(.256,.107,.152),.006,brass,12)


def weights():
    box("Bench plinth",(0,0,-.185),(1.14,.68,.61),"DP_Concrete",collision=True)
    for i in range(5):
        box("Recovered bedboard",(-.448+i*.224,0,.168),(.215,.72,.096),wood,collision=True)
    for x,y,r,h,num in [(-.32,.007,.18,.235,"50"),(.072,.072,.141,.189,"20"),(.379,-.075,.097,.155,"10")]:
        lathe("Cast bell weight",(x,y,.216),(0,0,1),[(0,r*.86),(.021,r),(.051,r*1.012),(h*.73,r*.80),(h*.93,r*.68),(h,r*.55)],steel,26,collision=True)
        z=.215+h
        pts=[(x-r*.47,y,z-.015),(x-r*.50,y,z+.051),(x-r*.37,y,z+.095),
             (x+r*.37,y,z+.095),(x+r*.50,y,z+.051),(x+r*.47,y,z-.015)]
        path("Cast lifting bow",pts,.020 if num=="50" else .014,rust)
        box("Raised boss",(x,y-r*.89,.216+h*.504),(r*1.11,.029,h*.39),teal)
        label(num,(x,y-r*.89-.018,.216+h*.506),r*.79,ivory)
    for x in (-.50,.50):
        pipe("Lashing pin",(x,-.31,.209),(x,-.31,.231),.024,rust,8)
