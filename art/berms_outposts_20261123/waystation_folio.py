"""Flat-file cabinet, bound field folio, shale specimen tray and folding field loupe."""
import math
import sys
from pathlib import Path

import bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author as kit
from author import TAU, bar, box, ivory, label, lathe, part, path, pipe, steel, teal, rubber
from exploration import brass, indigo, madder, wood

page, kraft, fossil, glass, bulb='BO_FieldFolio','BO_ParcelPaper','BO_ShoreShale','WS_ClearGlass','SS_FestoonBulb'
for name,col in [(page,(.86,.80,.65)),(kraft,(.58,.44,.29)),(fossil,(.55,.46,.35)),
                 (glass,(.64,.76,.77)),(bulb,(.94,.88,.67))]:
    kit.mats[name]=bpy.data.materials.new(name)
    kit.mats[name].diffuse_color=(*col,1)


def cabinet():
    for x in (-.91,.91):
        for y in (-.33,.33):
            box('Shoe',(x,y,.034),(.145,.145,.068),steel,collision=True)
            bar('Cabinet foot',(x,y,.048),(x*.987,y*.953,.318),.088,.090,wood,collision=True)
    box('Carcass base',(0,0,.281),(1.98,.793,.09),wood,collision=True)
    for x in (-.951,.951):
        box('Framed gable',(x,0,.578),(.074,.788,.586),teal,collision=True)
        for y in (-.369,.369):
            bar('Corner angle',(x,y,.244),(x,y,.913),.052,.059,brass)
    box('Cabinet back',(0,.37,.589),(1.88,.054,.61),wood,collision=True)
    for row in range(4):
        z=.344+row*.146
        # One narrow drawer sits slightly open with a folded sheet protruding.
        pull=.107 if row==2 else 0
        box('Drawer front',(0,-.373-pull,z),(1.85,.065,.132),teal,collision=True)
        if pull:
            box('Drawer bed',(0,-.374,z-.047),(1.76,.182,.025),wood)
            box('Folded sheet',(.23,-.406,z-.024),(1.09,.118,.016),kraft)
        for x in (-.61,.61):
            path('Bow pull',[(x-.086,-.410-pull,z+.016),(x-.069,-.45-pull,z-.016),
                             (x+.062,-.45-pull,z-.016),(x+.086,-.410-pull,z+.016)],.010,brass)
        box('Card holder',(0,-.413-pull,z),(.25,.013,.072),brass)
        box('Index slip',(0,-.422-pull,z),(.216,.004,.048),kraft)
        label(['SECTIONS','MAPS','RUBBINGS','PLATES'][row],(0,-.426-pull,z),.171,steel)
    box('Desk top',(0,0,.920),(2.04,.86,.073),wood,collision=True)
    # A shaded strip lamp between the folio and the sample drawer.
    for x in (-.86,.055):
        path('Adjustable lamp arm',[(x,.30,.956),(x,.30,1.69),(x,.261,1.79),
             (x,.17,1.815),(x,-.23,1.815),(x,-.27,1.779)],.019,brass)
        lathe('Lamp socket foot',(x,.30,.954),(0,0,1),[(0,.057),(.020,.057),(.046,.032)],teal,20)
    vs=[]
    for x in (-.92,.112):
        for j in range(19):
            a=j*math.pi/18
            vs.append((x,-.263+.092*math.cos(a),1.739+.062*math.sin(a)))
    faces=[(j,j+1,j+20,j+19) for j in range(18)]
    part('Enamel hood',vs,faces+[tuple(reversed(f)) for f in faces],teal)
    for x in (-.92,.112):
        verts=[(x,-.263+.092*math.cos(j*math.pi/18),1.739+.062*math.sin(j*math.pi/18)) for j in range(19)]
        part('Hood end',verts,[tuple(range(19)),tuple(reversed(range(19)))],teal)
    pipe('Opal strip',(-.883,-.264,1.741),(.070,-.264,1.741),.023,bulb,20)


def folio():
    for x in (-.38,.38):
        box('Lectern foot',(x,-.281,.023),(.095,.129,.046),wood,collision=True)
    # The book and cover follow a tilted plane. The paper rises away from the gutter on either side.
    def surface(u,v,layer=0):
        x=(u-.5)*.99
        ridge=.042*math.sin(abs(x)*6.1)+.010*math.cos(abs(x)*16)*math.sin(v*math.pi)
        return (x,-.304+.389*v,.095+.350*v+ridge+layer)
    for s in (-1,1):
        x=.38*s
        bar('Folding desk stay',(x,.214,.004),(x,.060,.378),.033,.039,brass,collision=True)
    p0=[(-.526,-.331,.057),(.526,-.331,.057),(.526,.123,.455),(-.526,.123,.455)]
    b=[(x,y+.021,z-.025) for x,y,z in p0]
    part('Clothbound cover',p0+b,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
         indigo,collision=True)
    # Each leaf block has its own edges, with thin signatures visible at the foot.
    for side in (0,1):
        def coord(u,v,h=0):return surface((side+u)/2,v,h)
        rows,cols=12,19
        vv=[coord(i/cols,j/rows) for j in range(rows+1) for i in range(cols+1)]
        faces=[(j*(cols+1)+i,j*(cols+1)+i+1,(j+1)*(cols+1)+i+1,(j+1)*(cols+1)+i)
               for j in range(rows) for i in range(cols)]
        sheet=part('Bound page '+str(22+side),vv,faces,page,smooth=True)
        for loop in sheet.data.loops:
            j,i=divmod(loop.vertex_index,cols+1)
            sheet.data.uv_layers.active.data[loop.index].uv=((side+i/cols)/2,j/rows)
        boundary=[*range(cols+1),*[j*(cols+1)+cols for j in range(1,rows+1)],
                  *[rows*(cols+1)+i for i in range(cols-1,-1,-1)],*[j*(cols+1) for j in range(rows-1,0,-1)]]
        n=len(boundary)
        edges=[]
        for level in (0,.009,.012,.020,.024,.041):
            for k in boundary:
                x,y,z=vv[k]
                edges.append((x,y+level*.51,z-level*.65))
        edgefaces=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(5) for i in range(n)]
        block=part('Sewn signatures',edges,edgefaces,ivory)
        block.data.materials.append(kit.mats[kraft])
        for f in block.data.polygons:
            if f.index//n in (1,3):f.material_index=1
    # A cloth bookmark drapes below the gutter, clear of the drawing.
    part('Ribbon bookmark',[(-.014,-.299,.101),(.014,-.299,.101),(.029,-.383,.051),
                            (.027,-.39,.013),(.009,-.39,.028),(-.002,-.39,.016),(-.003,-.381,.050)],
         [(0,1,2,3,4,5,6),(6,5,4,3,2,1,0)],madder)
    bar('Lectern stop',(-.52,-.33,.052),(.52,-.33,.052),.043,.054,wood,collision=True)


def tray():
    box('Tray floor',(0,0,.022),(.738,.55,.044),wood,collision=True)
    box('Felt cushion',(0,0,.054),(.683,.498,.024),indigo)
    for x in (-.354,.354):
        box('Dovetailed end',(x,0,.070),(.037,.55,.105),wood,collision=True)
    for y in (-.259,.259):
        box('Tray lip',(0,y,.067),(.692,.031,.096),wood,collision=True)
    # This accession sample shares the actual shale atlas and the division in the South Ridge fan.
    def fissure(v):
        return .45+.055*math.sin(11*v)+.042*math.cos(19*v)+.020*math.sin(37*v)
    for side in (0,1):
        count=12; vs=[]; tex=[]
        for j in range(count+1):
            v=j/count; cut=fissure(v)
            for i in range(count+1):
                q=i/count;u=q*cut if side==0 else cut+q*(1-cut)
                x=(u-.5)*.586*(1-.16*abs(2*v-1)**4)+(-.013 if not side else .013)
                y=(v-.5)*.429*(1-.1*abs(2*u-1)**3)
                vs.append((x,y,.113+.028*v+.004*math.sin(4*u+v)+side*.006))
                tex.append(((1+.008+.984*u)/2,(1+.008+.984*v)/2))
        faces=[(j*(count+1)+i,j*(count+1)+i+1,(j+1)*(count+1)+i+1,(j+1)*(count+1)+i)
               for j in range(count) for i in range(count)]
        top=part('Mated shale fragment',vs,faces,fossil,collision=True)
        for loop in top.data.loops:top.data.uv_layers.active.data[loop.index].uv=tex[loop.vertex_index]
        edge=[*range(count+1),*[j*(count+1)+count for j in range(1,count+1)],
              *[count*(count+1)+i for i in range(count-1,-1,-1)],*[j*(count+1) for j in range(count-1,0,-1)]]
        ring=[vs[k] for k in edge];n=len(ring)
        side_mesh=part('Broken shale edge',ring+[(x*.977,y*.974,.059) for x,y,z in ring],
             [(k,n+k,n+(k+1)%n,(k+1)%n) for k in range(n)],fossil)
        for uv in side_mesh.data.uv_layers.active.data:uv.uv=(.525+uv.uv.x*.04,.938+uv.uv.y*.012)
    box('Accession frame',(0,-.280,.072),(.34,.018,.087),brass)
    box('Accession label',(0,-.291,.072),(.309,.005,.063),kraft)
    label('S. RIDGE   11',(0,-.295,.072),.256,steel)


def loupe():
    # Folding brass stand straddles the tray and the transparent lens looks down onto the stone.
    for x in (-.141,.141):
        for y in (-.114,.114):
            box('Felt foot',(x,y,.012),(.049,.048,.024),indigo)
        bar('Base rail',(x,-.132,.031),(x,.132,.031),.031,.029,brass)
    for y in (-.122,.122):
        bar('Base rail',(-.15,y,.031),(.15,y,.031),.028,.026,brass)
    for x in (-.14,.14):
        bar('Folding strut',(x,.112,.039),(x,-.008,.26),.024,.022,brass)
        pipe('Pivot',(x-.018,.111,.047),(x+.018,.111,.047),.026,teal,14)
        bar('Upper strap',(x,-.008,.259),(x*.68,-.035,.274),.032,.022,teal)
    n=48
    vs=[]
    for z,r in [(.261,.102),(.261,.132),(.277,.140),(.301,.140),(.309,.131),(.309,.100)]:
        vs.extend((r*math.cos(TAU*i/n),-.037+r*math.sin(TAU*i/n),z) for i in range(n))
    faces=[(j*n+i,j*n+(i+1)%n,((j+1)%6)*n+(i+1)%n,((j+1)%6)*n+i) for j in range(6) for i in range(n)]
    part('Knurled lens rim',vs,faces,brass,collision=True)
    for i in range(30):
        a=i*TAU/30
        pipe('Rim knurl',(.14*math.cos(a),-.037+.14*math.sin(a),.281),
             (.14*math.cos(a+.034),-.037+.14*math.sin(a+.034),.297),.0023,teal,6,fine=True)
    lathe('Biconvex glass',(0,-.037,.272),(0,0,1),[(0,.020),(.005,.067),(.015,.105),
          (.025,.105),(.035,.067),(.04,.020)],glass,40)


if __name__=='__main__':
    kit.build_collection([('SpecimenCabinet',cabinet),('RidgeFieldFolio',folio),('FanSpecimenTray',tray),
                          ('FoldingFieldLoupe',loupe)],HERE/'WaystationFolio.blend',kit.OUT)
