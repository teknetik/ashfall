"""Northgate's sloping field board, with an actual survey of the walk to the seam."""
import math

import bpy
from mathutils import Vector

from author import box,bar,part,pipe,rust,steel
from exploration import wood,brass
import author as kit


def field_board():
    chart="BO_PillarChart"
    kit.mats[chart]=bpy.data.materials.new(chart)
    kit.mats[chart].diffuse_color=(.77,.71,.53,1)
    # Two old rail chairs grip the table legs. The top tips towards the reader at the west end of the office.
    for x in (-.34,.34):
        box("Stone foot",(x,.12,-.068),(.35,.46,.35),"WG_Concrete",collision=True)
        box("Iron shoe",(x,.12,.117),(.172,.168,.105),rust)
        bar("Raked oak standard",(x,.14,.09),(x,.004,.979),.097,.100,wood,collision=True)
        bar("Diagonal knee",(x,.082,.485),(x,.24,1.091),.060,.064,wood)
    bar("Cross tie",(-.389,.076,.606),(.389,.076,.606),.070,.068,wood)
    angle=math.radians(38)
    origin=Vector((0,0,1.023))
    across=Vector((1,0,0));rise=Vector((0,math.cos(angle),math.sin(angle)))
    normal=across.cross(rise)
    def at(x,y,h=0):
        return origin+x*across+y*rise+h*normal
    def board(name,left,right,bottom,top,back,front,material,solid=False):
        verts=[at(x,y,z) for z in (back,front) for x,y in [(left,bottom),(right,bottom),(right,top),(left,top)]]
        return part(name,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material,collision=solid)
    for i in range(4):
        board("Scrap board",-.537+i*.269,-.272+i*.269,-.334,.334,-.057,0,wood,True)
    for x in (-.481,.481):
        bar("Rear strap",at(x,-.286,-.069),at(x,.285,-.069),.060,.014,rust)
    board("Field card backing",-.443,.431,-.293,.293,.001,.010,steel)
    corners=[at(x,y,.013) for x,y in [(-.424,-.282),(.422,-.282),(.422,.282),(-.424,.282)]]
    paper=part("Contour sheet and specimen drawing",corners,[(0,1,2,3)],chart)
    for loop,uv in zip(paper.data.uv_layers.active.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=uv
    for x in (-.429,.427):
        for y in (-.286,.286):
            pipe("Washers",at(x,y,.011),at(x,y,.023),.016,brass,16)
            pipe("Round head screw",at(x,y,.022),at(x,y,.027),.008,rust,12)
    # A clipped piece of the seam lies beside its sketch. Sun on its bevel helps the reader recognise it in the field.
    pts=[(.455,-.062),(.469,-.083),(.495,-.070),(.500,.127),(.484,.161),(.479,.149),(.469,.155),(.458,.124)]
    n=len(pts)
    verts=[at(x,y,z) for z in (.012,.029) for x,y in pts]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    part("Clipped cleavage blade",verts,faces,"BO_PillarGypsum")
    for y in (-.04,.09):
        bar("Folded specimen keeper",at(.448,y,.006),at(.465,y,.038),.009,.009,brass)
        bar("Folded specimen keeper",at(.465,y,.038),at(.497,y,.038),.009,.009,brass)
        bar("Folded specimen keeper",at(.497,y,.038),at(.511,y,.006),.009,.009,brass)

    # A pair of brass goose-necks carries a small hood above the card. The old rail shoe holds its battery case.
    bulb="SS_FestoonBulb"
    if bulb not in kit.mats:
        kit.mats[bulb]=bpy.data.materials.new(bulb)
        kit.mats[bulb].diffuse_color=(.92,.79,.53,1)
    for x in (-.275,.275):
        kit.path("Bent brass lamp arm",[(x,.269,1.19),(x,.289,1.47),(x,.227,1.60),
                                        (x,-.106,1.60),(x,-.159,1.556)],.014,brass)
    box("Hood over the map",(0,-.162,1.554),(.66,.095,.042),steel,collision=True)
    box("Opal strip",(0,-.158,1.528),(.57,.068,.014),bulb)
    bar("Rain lip",(-.33,-.208,1.548),(.33,-.208,1.548),.022,.045,steel)
    box("Lamp battery case",(-.338,.215,.62),(.206,.133,.303),rust)
    kit.path("Lamp flex",[(-.323,.236,.75),(-.304,.212,.91),(-.274,.235,1.12),(-.276,.264,1.26)],.008,"WG_Rubber")
