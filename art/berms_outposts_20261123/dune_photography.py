"""The field photographer's equipment beside the survey crawler in the north dunes."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import author as kit
from author import bar, box, lathe, part, path, pipe, steel, teal, rust, rubber, ivory
from exploration import wood, brass, indigo, madder

prints, glass = 'BO_DunePrints', 'WS_Glass'
for name, colour in [(prints, (.78, .71, .53)), (glass, (.06, .11, .13))]:
    kit.mats[name] = bpy.data.materials.new(name)
    kit.mats[name].diffuse_color = (*colour, 1)


def field_camera():
    # Split wooden legs adjust around the brass centre piece.
    for i in range(3):
        a = math.tau*i/3+.26
        radial = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        for s in (-1, 1):
            top = radial*.14 + side*s*.050 + Vector((0,0,1.37))
            ankle = radial*.49 + side*s*.039 + Vector((0,0,.38))
            bar('Ash cheek', ankle, top, .050, .064, wood, collision=True)
        bar('Adjustable lower leg', radial*.68+Vector((0,0,-.19)),
            radial*.42+Vector((0,0,.68)), .063, .065, wood, collision=True)
        pipe('Tripod ferrule', radial*.66+Vector((0,0,-.16)),
             radial*.57+Vector((0,0,.106)), .047, brass)
        box('Leg clamp', radial*.47+Vector((0,0,.43)), (.14,.13,.066), teal)
    lathe('Pan platform',(0,0,1.34),(0,0,1),[(0,.17),(.044,.19),(.08,.15),(.114,.15)],brass,28)
    for x in (-.197,.197):
        bar('Focusing rail',(x,-.50,1.50),(x,.39,1.50),.040,.048,brass)
    box('Bed',(0,-.05,1.469),(.49,.91,.06),wood,collision=True)
    box('Rear standard',(0,.295,1.76),(.66,.13,.54),wood,collision=True)
    box('Frosted screen',(0,.370,1.77),(.525,.020,.391),glass)
    # Alternating pleats taper all the way from the film plane to the lens board.
    n=24
    vs=[]
    for j in range(n+1):
        t=j/n
        w=.298-.112*t-(j%2)*.036
        h=.244-.080*t-(j%2)*.030
        y=.241-.565*t
        cut=.048
        for x,z in [(-w+cut,-h),(w-cut,-h),(w,-h+cut),(w,h-cut),(w-cut,h),(-w+cut,h),(-w,h-cut),(-w,-h+cut)]:
            vs.append((x,y,1.76+z))
    shell=part('Accordion bellows',vs,[(8*j+(i+1)%8,8*(j+1)+(i+1)%8,8*(j+1)+i,8*j+i)
                                    for j in range(n) for i in range(8)],madder,collision=True)
    shell.data.materials.append(kit.mats[indigo])
    for f in shell.data.polygons:
        if (f.index//8)%2:
            f.material_index=1
    box('Lens board',(0,-.353,1.76),(.44,.069,.39),wood,collision=True)
    lathe('Brass portrait barrel',(0,-.388,1.76),(0,-1,0),
          [(0,.123),(.027,.133),(.052,.107),(.096,.103),(.11,.118),(.172,.13),(.184,.123)],brass,32)
    pipe('Front element',(0,-.571,1.76),(0,-.574,1.76),.104,glass,32)
    for x in (-.254,.254):
        bar('Rise adjustment',(x,-.341,1.496),(x,-.341,1.86),.027,.035,teal)
        pipe('Locking wheel',(x,-.342,1.64),(x*1.15,-.342,1.64),.055,brass,16)
    path('Release hose',[(.105,-.472,1.75),(.228,-.505,1.65),(.330,-.398,1.36),
         (.350,-.18,1.30),(.315,-.125,1.40)],.011,rubber)
    lathe('Release bulb',(.315,-.125,1.40),(0,.12,1),[(0,.015),(.024,.034),(.07,.037),(.10,.016)],rubber,16)


def changing_chest():
    for x in (-.52,.52):
        for y in (-.36,.36):
            bar('Chest leg',(x*1.23,y*1.23,-.23),(x,y,.79),.061,.066,wood,collision=True)
    box('Plate chest',(0,0,.81),(1.19,.85,.25),teal,collision=True)
    # Rounded hood with sewn hoops and two cloth cuffs for changing plates.
    stations=[(-.42,.92,.98),(-.38,1.26,1.42),(-.27,1.35,1.52),
              (.20,1.37,1.50),(.37,1.27,1.39),(.42,.95,.98)]
    vs=[]
    for j,(y,edge,top) in enumerate(stations):
        vs.extend([(-.57,y,.90),(-.56,y,edge),(-.43,y,top-.034),(0,y,top+.012*math.sin(j)),
                   (.43,y,top-.035),(.56,y,edge),(.57,y,.90)])
    faces=[(7*j+i,7*j+i+1,7*(j+1)+i+1,7*(j+1)+i) for j in range(5) for i in range(6)]
    part('Waxed dark hood',vs,faces,indigo,collision=True)
    for j in (1,4):
        path('Bound hoop seam',vs[j*7:j*7+7],.014,madder)
    for x in (-.245,.245):
        axis=Vector((x*.49,-.94,-.31)).normalized()
        p=Vector((x,-.373,1.195))
        lathe('Fabric arm sleeve',p,axis,[(0,.152),(.075,.166),(.13,.132),(.18,.135),(.24,.099),
              (.275,.095),(.273,.077),(.193,.081)],rubber,26)
        pipe('Cuff binding',p+axis*.250,p+axis*.262,.102,madder,26)
        pipe('Sleeve opening',p+axis*.270,p+axis*.274,.079,steel,24)
    for x in (-.45,.45):
        box('Brass chest latch',(x,-.435,.817),(.08,.023,.117),brass)


def print_line():
    for x in (-1.16,1.16):
        bar('Trestle upright',(x,.09,-.28),(x,.09,1.99),.074,.087,wood,collision=True)
        for y in (-.36,.47):
            bar('Outrigger foot',(x,y,-.22),(x,.09,.46),.071,.071,teal,collision=True)
    def sag(x): return 1.89-.105*(1-(x/1.16)**2)
    path('Print cord',[(x,.064,sag(x)) for x in [-1.16,-.86,-.6,-.3,0,.3,.6,.86,1.16]],.013,rubber)
    for idx,xc in enumerate((-.711,0,.711)):
        points=[]
        for j in range(6):
            v=j/5
            for i in range(9):
                u=i/8
                x=xc+(u-.5)*.60
                points.append((x,.048+.046*(1-v)*math.sin(u*4+idx),
                               sag(x)-.70*(1-v)-.015*math.sin(u*math.pi)))
        faces=[(j*9+i,j*9+i+1,(j+1)*9+i+1,(j+1)*9+i) for j in range(5) for i in range(8)]
        photo=part('Contact print '+str(idx+11),points,faces,prints)
        for l in photo.data.loops:
            j,i=divmod(l.vertex_index,9)
            photo.data.uv_layers.active.data[l.index].uv=((idx+i/8)/3,j/5)
        back=[(x,y+.003,z) for x,y,z in points]
        part('Paper reverse',back,[tuple(reversed(f)) for f in faces],ivory)
        for x in (xc-.20,xc+.20):
            for dy in (-.012,.012):
                box('Split print peg',(x,.052+dy,sag(x)-.010),(.032,.014,.099),wood)
            pipe('Spring pin',(x-.019,.054,sag(x)),(x+.019,.054,sag(x)),.008,brass,8)


def plate_carrier():
    # A partly withdrawn dark slide makes the spare glass visible in the carrying case.
    for x in (-.42,.42):
        for y in (-.23,.23):
            bar('Travel stool leg',(x,y,-.21),(-x*.83,y,.57),.054,.055,wood,collision=True)
    box('Folding seat',(0,0,.549),(1.0,.55,.061),wood,collision=True)
    box('Case floor',(0,0,.625),(.78,.45,.094),indigo,collision=True)
    for x in (-.37,.37):
        box('Case end',(x,0,.764),(.052,.453,.30),indigo,collision=True)
    for y in (-.206,.206):
        box('Case wall',(0,y,.739),(.745,.038,.244),indigo)
    for i in range(4):
        x=-.279+i*.163
        h=.93+.023*i
        box('Loaded plate holder',(x,0,(.651+h)/2),(.107,.351,h-.651),wood)
        box('Draw slide handle',(x,0,h+.013),(.129,.116,.028),brass)
    box('Withdrawn dark slide',(.209,0,1.059),(.036,.305,.23),rubber)
    box('Slide tab',(.209,0,1.183),(.048,.123,.020),brass)
    bar('Lid upright',(-.375,.212,.81),(-.375,.318,1.219),.053,.055,wood)
    bar('Lid upright',(.375,.212,.81),(.375,.318,1.219),.053,.055,wood)
    part('Open lid',[(-.40,.209,.817),(.40,.209,.817),(.40,.32,1.225),(-.40,.32,1.225)],
         [(0,1,2,3),(3,2,1,0)],teal)
    kit.label('DRY PLATES',(0,-.229,.753),.51,ivory)


if __name__ == '__main__':
    kit.build_collection([('DuneFieldCamera',field_camera),('PlateChangingChest',changing_chest),
                          ('SurveyPrintLine',print_line),('DryPlateCarrier',plate_carrier)],
                         HERE/'DunePhotography.blend',kit.OUT)
