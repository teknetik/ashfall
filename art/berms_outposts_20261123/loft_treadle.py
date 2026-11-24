"""Treadle-driven heavy canvas machine and its work surface for the West Fans sail loft."""
import math
from author import TAU,box,bar,pipe,part,path,lathe,steel,rust,teal,bone,rubber
from exploration import wood,brass,madder


def plate_profile(name,outline,y,depth,material,solid=False):
    n=len(outline)
    vs=[(x,plane,z) for plane in (y-depth*.5,y+depth*.5) for x,z in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return part(name,vs,faces,material,collision=solid)


def treadle_machine():
    # Two splayed cast end frames and the rocker leave the operator's knees clear.
    for x in (-.77,.77):
        for sign in (-1,1):
            bar("Splayed cast leg",(x,sign*.408,-.04),(x,sign*.251,.836),.065,.068,teal,collision=True)
            box("Flared foot",(x,sign*.405,.006),(.172,.141,.056),teal)
        bar("Cross rail on end frame",(x,-.357,.275),(x,.357,.275),.055,.062,teal)
        bar("Upper rail",(x,-.357,.783),(x,.357,.783),.066,.068,teal)
    bar("Knee rail",(-.791,.267,.591),(.791,.267,.591),.057,.072,teal)
    for j in range(5):
        y=(j-2)*.174
        box("Canvas table board",(0,y,.868),(1.89,.172,.070),wood,collision=True)
    def wheel(name,x,y,z,radius):
        n=48;vs=[];faces=[]
        for axial,r in [(-.027,radius-.026),(-.027,radius),(-.012,radius+.003),(0,radius-.008),
                        (.012,radius+.003),(.027,radius),(.027,radius-.026)]:
            vs += [(x+axial,y+r*math.cos(j*TAU/n),z+r*math.sin(j*TAU/n)) for j in range(n)]
        for k in range(7):
            for i in range(n):
                a=k*n+i;b=k*n+(i+1)%n;c=((k+1)%7)*n+(i+1)%n;d=((k+1)%7)*n+i
                faces.append((a,b,c,d))
        part(name,vs,faces,teal,smooth=True)
        for i in range(6):
            a=i*TAU/6+.2
            bar("Lightened wheel spoke",(x,y+.16*radius*math.cos(a-.19),z+.16*radius*math.sin(a-.19)),
                 (x,y+(radius-.02)*math.cos(a),z+(radius-.02)*math.sin(a)),.021,.030,teal)
        pipe("Oiled hub",(x-.051,y,z),(x+.048,y,z),radius*.16,brass,16)
    wheel("Large treadle flywheel",.665,.041,.438,.321)
    wheel("Machine handwheel",.665,.041,1.236,.139)
    # A wooden treadle is slatted so sand drops through. Its pitman lands off-centre on the wheel.
    for i in range(8):
        bar("Treadle slat",(-.382,-.272+i*.042,.162+i*.004),
            (.326,-.272+i*.042,.162+i*.004),.025,.023,wood)
    for x in (-.337,.286):
        bar("Treadle side lever",(x,-.287,.129),(x,.18,.187),.033,.051,teal)
    pipe("Treadle axle",(-.78,.023,.148),(.78,.023,.148),.025,steel,18)
    bar("Rocker link",(.29,-.191,.144),(.606,-.141,.347),.020,.024,brass)
    path("Leather drive belt",[(.666,-.271,.432),(.666,-.091,1.249),(.666,-.051,1.339),
         (.666,.039,1.377),(.666,.147,1.317),(.666,.180,1.242),(.666,.360,.439),
         (.666,.281,.220),(.666,.044,.118),(.666,-.171,.201),(.666,-.271,.432)],.009,rubber)
    box("Let-in bed casting",(.046,.035,.902),(1.06,.309,.035),teal)
    # Contiguous C-shaped cast iron arm. The high throat clears a rolled seam under the presser foot.
    outline=[(-.411,1.104),(-.431,1.316),(-.380,1.389),(-.180,1.395),(.030,1.368),(.265,1.363),
             (.376,1.323),(.453,1.248),(.454,1.046),(.496,.978),(.493,.928),(.141,.928),
             (.144,.989),(.208,1.048),(.201,1.168),(.134,1.214),(-.168,1.234),(-.238,1.194),(-.239,1.109)]
    casting=plate_profile("Enamelled long arm",outline,.045,.143,teal,True)
    rounding=casting.modifiers.new("Rounded edges of casting","BEVEL")
    rounding.width=.017
    rounding.segments=3
    rounding.affect="EDGES"
    rounding.harden_normals=True
    # Narrow raised pin-lines follow the cast shoulder; each side carries the same rubbed paint.
    for y in (-.028,.119):
        path("Double lining on shoulder",[(-.366,y,1.343),(-.210,y,1.358),(.039,y,1.333),
             (.266,y,1.325),(.341,y,1.293),(.385,y,1.241)],.004,brass,True)
    pipe("Drive spindle",(.413,.041,1.236),(.691,.041,1.236),.032,steel,18)
    for x in (-.372,-.310):
        pipe("Polished needle bar",(x,.024,1.262),(x,.024,1.003),.012,steel,14)
    pipe("Presser shank",(-.310,.024,1.015),(-.310,.024,.938),.009,steel,12)
    pipe("Needle",(-.37,.024,1.013),(-.37,.024,.935),.0034,steel,10,fine=True)
    from sail_loft_shell import board
    board("Presser foot",[(-.332,-.019,.939),(-.297,-.019,.939),(-.294,.058,.936),(-.333,.058,.936)],(0,1,2,3),.003,brass)
    box("Polished throat plate",(-.333,.028,.925),(.197,.181,.010),brass)
    for x in (.019,.183):
        pipe("Spool pin",(x,.044,1.357),(x,.044,1.527),.006,brass,12)
        lathe("Spool of sail twine",(x,.044,1.37),(0,0,1),[(0,.038),(.012,.039),(.014,.028),
              (.091,.029),(.095,.039),(.105,.039)],bone,20)
    path("Upper thread",[(.016,.015,1.42),(-.069,-.040,1.412),(-.151,-.06,1.247),
         (-.282,-.051,1.304),(-.364,-.040,1.112),(-.37,.024,.931)],.0019,bone,True)
    # The lamp is clamped to the table. Its shade throws a small pool across the stitch line.
    from mathutils import Vector
    import bpy
    import author as kit
    warm="SS_FestoonBulb"
    if warm not in kit.mats:
        kit.mats[warm]=bpy.data.materials.new(warm)
        kit.mats[warm].diffuse_color=(.92,.79,.53,1)
    box("Enamel lamp foot",(-.785,.31,.934),(.146,.111,.059),teal)
    path("Bent lamp neck",[(-.785,.31,.947),(-.785,.31,1.39),(-.756,.30,1.52),
         (-.695,.269,1.57),(-.586,.181,1.565)],.014,brass)
    axis=Vector((.162,-.108,-.38)).normalized()
    lathe("Flared enamel shade",(-.586,.181,1.565),axis,[(0,.033),(.032,.038),
          (.115,.125),(.121,.124),(.119,.114),(.038,.030)],teal,40)
    p=Vector((-.586,.181,1.565))+axis*.119
    pipe("Opal task lens",p-axis*.01,p,.091,warm,32)
