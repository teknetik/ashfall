"""A sawtooth-roof cable test house on the north apron of the existing relay knoll."""
import math
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import bar, box, ivory, label, part, path, pipe, rust, steel, teal
from exploration import brass, copper, ochre, wood

aggregate,slab,ashlar,sheet,glass="DP_Concrete","DP_ApronConcrete","VH_AshlarRough","WS_Corrugated","WS_ClearGlass"
for name,rgb in [(aggregate,(.51,.49,.43)),(slab,(.45,.43,.38)),(ashlar,(.50,.39,.27)),
                 (sheet,(.34,.38,.36)),(glass,(.67,.76,.79))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*rgb,1)


def wedge(name,plan,heights,mat,base):
    verts=[(x,y,base) for x,y in plan]+[(x,y,h) for (x,y),h in zip(plan,heights)]
    faces=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    return part(name,verts,faces,mat,collision=True)


def house():
    floor=.48
    box("Pad on the prepared apron",(0,0,-.215),(5.60,7.34,1.35),aggregate,collision=True)
    box("Trowelled floor",(0,0,.467),(5.48,7.22,.026),slab,collision=True)
    wedge("Entrance ramp",[(-1.43,-5.70),(.73,-5.70),(.73,-3.52),(-1.43,-3.52)],
          [-.08,-.08,floor,floor],slab,-.80)
    wedge("Side passage ramp",[(2.65,.92),(4.52,.92),(4.52,2.52),(2.65,2.52)],
          [floor,-.09,-.09,floor],slab,-.78)
    for x in (-1.48,.78):
        bar("Ramp kerb",(x,-5.50,-.02),(x,-3.65,.50),.09,.115,ashlar,collision=True)
    # Tall wall panels stop at the open front bay and east service door.
    for x,w in [(-2.00,1.38),(1.61,2.19)]:
        box("Front pier",(x,-3.53,1.54),(w,.26,2.12),aggregate,collision=True)
    box("Door lintel",(0,-3.53,2.788),(5.45,.26,.386),aggregate,collision=True)
    box("West lower wall",(-2.62,0,.993),(.24,7.18,1.026),aggregate,collision=True)
    box("East lower wall",(2.62,-1.36,1.10),(.24,4.45,1.24),aggregate,collision=True)
    box("East return pier",(2.62,3.06,1.54),(.24,1.05,2.12),aggregate,collision=True)
    box("East door head",(2.62,1.70,2.72),(.24,1.82,.32),aggregate,collision=True)
    box("Rear panel",(0,3.53,1.59),(5.44,.26,2.22),aggregate,collision=True)
    # Low plinth seating follows the openings. Individual faces have visible mortar joints.
    for side in (-1,1):
        for j in range(10):
            y=-3.28+j*.73
            if side>0 and .66<y<2.88:continue
            box("Rough plinth", (side*2.747,y,.638),(.072,.712,.31),ashlar)
    for x in (-2.58,-1.31,.53,2.59):
        box("Jamb or corner post",(x,-3.64,1.55),(.15,.17,2.15),teal,collision=True)
    for x in (-1.30,.54):
        for z in (.74,1.50,2.36):
            pipe("Jamb fixing",(x,-3.725,z),(x,-3.749,z),.029,rust,6,fine=True)
    # Three north-facing monitor lights. Each roof falls back to a separate gutter.
    for bay in range(3):
        start=-3.60+bay*2.40
        end=start+2.40
        low,high=2.79,3.86
        verts=[(x,y,z) for x,y,z in [(-2.86,start-.10,low),(2.86,start-.10,low),
               (2.86,end+.07,high),(-2.86,end+.07,high)]]
        verts+= [(x,y,z-.083) for x,y,z in verts[:]]
        part("Zinc roof sheet",verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
             sheet,collision=True)
        for x in (-2.79,-1.86,-.93,0,.93,1.86,2.79):
            bar("Standing seam",(x,start-.10,low+.021),(x,end+.07,high+.021),.035,.045,rust)
        for x in (-2.62,2.62):
            part("Monitor cheek",[(x-.055,start,low),(x-.055,end,low),(x-.055,end,high-.05),
                 (x+.055,start,low),(x+.055,end,low),(x+.055,end,high-.05)],
                 [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(0,3,5,2)],aggregate,collision=True)
            bar("Rafter seat",(x,start,low-.16),(x,end,high-.18),.13,.13,teal)
        plane_y=end-.035
        box("Monitor sill",(0,plane_y,low+.037),(5.44,.117,.074),teal)
        box("Monitor head",(0,plane_y,high-.089),(5.45,.12,.080),teal)
        for pane in range(7):
            x=-2.64+.755*pane
            box("Glazing bar",(x,plane_y,(low+high)/2),(.04,.105,high-low-.09),steel)
            if bay==1 and pane==5:
                for j in range(4):
                    box("Boarded pane",(x+.372,plane_y+.011,low+.156+j*.22),(.703,.072,.197),wood)
            else:
                box("Clerestory pane",(x+.377,plane_y,(low+high)/2-.028),(.716,.027,high-low-.182),glass,collision=True)
        box("Far glazing bar",(2.644,plane_y,(low+high)/2),(.04,.105,high-low-.09),steel)
        bar("Inside roof tie",(-2.61,start+.04,low-.19),(2.61,start+.04,low-.19),.10,.13,teal)
        for x in (-2.81,2.81):
            path("Gutter and downpipe",[(x-.09*math.copysign(1,x),start,low),(x,start,low-.08),
                 (x,start+.07,low-.19),(x,start+.07,.62),(x+.14*math.copysign(1,x),start+.07,.48)],.045,rust)
    # Recessed west windows and continuous heavy sills let the test benches see daylight.
    for side in (-1,1):
        bays=[(-2.29,2.25),(0,2.17),(2.29,2.25)] if side<0 else [(-2.29,2.25),(-.17,1.81)]
        for cy,span in bays:
            for y in (cy-span/2,cy+span/2):
                box("Window post",(side*2.62,y,2.08),(.235,.135,1.22),aggregate,collision=True)
            z=1.534 if side<0 else 1.72
            box("Drip sill",(side*2.68,cy,z),(.31,span,.096),ashlar)
            box("Steel window head",(side*2.62,cy,2.57),(.13,span,.105),steel)
            height=2.514-z-.066
            for k in range(3):
                spacing=(span-.10)/3
                y=cy+(k-1)*spacing
                box("Sash return",(side*2.62,y-spacing/2,z+.059+height/2),(.105,.041,height),teal)
                box("Window glass",(side*2.62,y,z+.059+height/2),(.024,spacing-.038,height),glass,collision=True)
    for z in (1.25,1.61,1.97):
        for j in range(5):
            x=-1.20+j*.19+(0.07 if z==1.61 else 0)
            box("Repaired rear masonry",(x,3.674,z),(.175,.042,.12),ashlar)
    # The sliding leaf is parked over the wall on the east of the main opening.
    box("Sliding door", (1.55,-3.747,1.525),(1.82,.094,2.06),teal,collision=True)
    for x in (.692,2.406):
        bar("Door stile",(x,-3.816,.52),(x,-3.816,2.55),.069,.069,steel)
    bar("Door diagonal",(.70,-3.816,.55),(2.40,-3.816,2.52),.063,.072,steel)
    bar("Sliding rail",(-1.47,-3.776,2.662),(2.64,-3.776,2.662),.085,.10,rust)
    for x in (.86,2.22):
        pipe("Hanger roller",(x,-3.731,2.65),(x,-3.844,2.65),.073,steel,20)
    path("Door handle",[(.78,-3.804,1.27),(.78,-3.908,1.29),(.78,-3.908,1.54),(.78,-3.804,1.56)],.016,brass)
    box("Enamel nameplate",(-1.98,-3.695,2.04),(1.13,.055,.50),teal)
    label("LINE TEST",(-1.98,-3.73,2.11),.94,ivory)
    label("RELAY  04",(-1.98,-3.73,1.92),.64,ivory)
    # Access lids run down the centre of the room and turn toward the transformer apron.
    for j in range(9):
        y=-3.12+j*.77
        box("Recessed lid",(-.49,y,.485),(.66,.733,.015),steel)
        for x in (-.72,-.26):
            for off in (-.275,.275):
                pipe("Cover screw",(x,y+off,.490),(x,y+off,.498),.017,brass,6,fine=True)
    for x in (-2.57,2.57):
        bar("Upper wall rail",(x,-3.5,2.68),(x,3.51,2.68),.14,.16,teal)
    for x,z in [(-1.83,1.28),(-1.58,1.37),(-1.44,1.48)]:
        path("Mended cast seam",[(x,-3.674,z),(x+.074,-3.674,z+.08),(x+.151,-3.674,z+.047)],.0071,rust,True)

    # A high task light clears the operator's eye-line and picks up both instruments.
    from knoll_instruments import bulb
    path("Lamp conduit",[(-.18,3.35,2.36),(-.18,3.13,2.70),(-.18,1.52,2.70),(-.18,1.34,2.59)],.022,steel)
    aim=(.10,.870,-.483)
    kit.lathe("Lamp shade",(-.18,1.34,2.59),aim,[(0,.040),(.037,.061),(.139,.151),(.153,.154)],teal,36)
    kit.lathe("Opal lens",(-.18,1.34,2.59),aim,[(.151,.139),(.167,.134),(.179,.084)],bulb,36)


if __name__=="__main__":
    destination=Path(sys.argv[-1]) if "--" in sys.argv else kit.OUT
    from knoll_instruments import bridge,recorder,cable_frame
    kit.build_collection([("RelayTestHouse",house),("BridgeTestBench",bridge),
                          ("RoundChartRecorder",recorder),("CableHeadFrame",cable_frame)],
                         HERE/"KnollTestHouse.blend",destination)
