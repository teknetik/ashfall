"""Author the outpost kit in metres. Run with the Ward headless Blender wrapper."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
TAU = math.tau
sin, cos, pi = math.sin, math.cos, math.pi

# Runtime slots bind to these existing Ward PBR materials. Source colours are for solid-mode review.
palette = {
    "WB_BlackSteel": (.10,.12,.12), "WG_RustSteel": (.39,.20,.11),
    "WB_TankBone": (.69,.62,.47), "WB_TankTeal": (.14,.35,.33),
    "WG_Concrete": (.40,.36,.29), "WG_Rubber": (.075,.069,.060),
    "WG_BonePaint": (.82,.74,.56), "SS_Sail_Market": (.16,.23,.30),
    "WG_OlivePaint": (.31,.32,.17), "WS_ContainerRust": (.45,.20,.12),
}
steel,rust,bone,teal,stone,rubber,ivory,canvas,olive,oxide = palette
rock = "BermsVarietyRock"
palette[rock] = (.46,.29,.16)
mats = {}
for name, rgb in palette.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mats[name] = mat

def part(name, verts, faces, mat, *, fine=False, collision=False, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    kit.objects.link(obj)
    mesh.materials.append(mats[mat])
    obj["near_only"] = fine
    obj["solid"] = collision
    # Metre-scale box projection. Loft sides receive continuous circumferential UVs below.
    uv = mesh.uv_layers.new()
    for face in mesh.polygons:
        face.use_smooth = smooth
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for li in face.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((p.y, p.z), (p.x, p.z), (p.x, p.y))[axis]
    return obj

def box(name, p, size, mat, *, rotation=None, **kw):
    sx, sy, sz = (v/2 for v in size)
    corners = [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
               (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
    rot = rotation or Matrix.Identity(3)
    pts = [Vector(p) + rot @ Vector(c) for c in corners]
    return part(name,pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,**kw)

def bar(name, a, b, w, d, mat=steel, **kw):
    a,b = Vector(a),Vector(b)
    axis = b-a
    return box(name,(a+b)*.5,(w,d,axis.length),mat,
               rotation=axis.to_track_quat('Z','Y').to_matrix(),**kw)

def lathe(name, base, direction, profile, mat, n=32, **kw):
    axis = Vector(direction).normalized()
    rot = axis.to_track_quat('Z','Y').to_matrix()
    vs = [Vector(base)+rot@Vector((r*cos(TAU*i/n),r*sin(TAU*i/n),h))
          for h,r in profile for i in range(n)]
    faces = [tuple(reversed(range(n)))]
    for ring in range(len(profile)-1):
        for i in range(n):
            j = ring*n+i
            k = ring*n+(i+1)%n
            faces.append((j,k,k+n,j+n))
    faces.append(tuple(range(len(vs)-n,len(vs))))
    obj = part(name,vs,faces,mat,**kw)
    uv = obj.data.uv_layers.active.data
    for f in list(obj.data.polygons)[1:-1]:
        band, i = divmod(f.index-1,n)
        h,r = profile[band]
        h2,r2 = profile[band+1]
        for li, xy in zip(f.loop_indices,[(i/n*TAU*r,h),((i+1)/n*TAU*r,h),((i+1)/n*TAU*r2,h2),(i/n*TAU*r2,h2)]):
            uv[li].uv = xy
        f.use_smooth = abs(h2-h) > abs(r2-r)*.3
    return obj

def pipe(name,a,b,r,mat=steel,n=12,**kw):
    vec = Vector(b)-Vector(a)
    return lathe(name,a,vec,[(0,r),(vec.length,r)],mat,n,**kw)

def path(name,points,r,mat=steel,fine=False):
    # Ring loft along the centreline with bisecting normals at each bend.
    pts = list(map(Vector,points))
    n = 10
    rings=[]
    ref = Vector((0,1,0))
    if max(abs((b-a).normalized().dot(ref)) for a,b in zip(pts,pts[1:])) > .9:
        ref = Vector((1,0,0))
    for i,p in enumerate(pts):
        tangent = (pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u = ref.cross(tangent).normalized()
        v = tangent.cross(u)
        rings.extend(p+r*(cos(j*TAU/n)*u+sin(j*TAU/n)*v) for j in range(n))
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(pts)-1) for j in range(n)]
    return part(name,rings,faces,mat,fine=fine,smooth=True)

def foot(x,y,height=.25):
    box("Cast pier", (x,y,(height-.65)/2), (.60,.58,height+.65),stone,collision=True)
    box("Anchor shoe",(x,y,height+.026),(.41,.40,.052),rust)
    for dx in [-.147,.147]:
        for dy in [-.137,.137]:
            pipe("Anchor nut",(x+dx,y+dy,height+.045),(x+dx,y+dy,height+.096),.032,steel,n=6,fine=True)

def label(text,p,width,mat=ivory):
    curve=bpy.data.curves.new(text,"FONT")
    curve.body=text
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    curve.extrude=.001
    curve.resolution_u=3
    obj=bpy.data.objects.new(text,curve)
    kit.objects.link(obj)
    obj.rotation_euler.x=pi/2
    obj.location=p
    curve.materials.append(mats[mat])
    bpy.context.view_layer.update()
    obj.scale=(width/max(.001,obj.dimensions.x),)*3
    obj["near_only"]=True
    obj["solid"]=False
    return obj

def plate(text,x,y,z,w,h,mat):
    box("Enamel plate",(x,y,z),(w,.07,h),mat)
    label(text,(x,y-.039,z),w*.85)
    for side in [-1,1]:
        pipe("Plate fastener",(x+side*w*.46,y-.036,z),(x+side*w*.46,y-.049,z),.035,steel,8,fine=True)

def gate():
    # Two cyclone separators on a common skid. Underflow cones terminate in collection drums.
    for x in [-2.45,2.45]:
        for y in [-.91,.91]:
            foot(x,y)
            bar("Skid leg",(x,y,.25),(x,y,2.17),.15,.18,collision=True)
        bar("End bearer",(x,-1.05,2.12),(x,1.05,2.12),.19,.17)
    for y in [-.91,.91]:
        bar("Channel rail",(-2.55,y,2.16),(2.55,y,2.16),.19,.19)
    bar("Rear rack brace",(-2.45,.91,.36),(2.45,.91,2.13),.10,.11)
    for i,x in enumerate([-1.13,1.13]):
        top=4.65-i*.58
        lathe("Cyclone body",(x,0,0),(0,0,1),[(1.04,.14),(1.18,.17),(2.46,.76),(top-.23,.76),(top,.62)],bone if i==0 else teal,collision=True)
        lathe("Top lid",(x,0,top),(0,0,1),[(0,.65),(.065,.68),(.16,.42),(.21,.29)],steel)
        for h in [2.48,top-.64,top-.26]:
            lathe("Bolted shell seam",(x,0,h),(0,0,1),[(0,.768),(.055,.768)],rust)
        lathe("Dust cartridge",(x,0,-.32),(0,0,1),[(0,.43),(.48,.46),(1.26,.46),(1.32,.38)],olive,collision=True)
        for h in [.25,.76]:
            lathe("Rolled cartridge hoop",(x,0,h),(0,0,1),[(0,.47),(.043,.47)],steel,fine=True)
        # A rolled elbow and flanged discharge stack.
        path("Exhaust riser",[(x,0,top+.10),(x,0,top+.48),(x,0,top+.60),(x+.10,0,top+.72),(x+.28,0,top+.78),(x+.68,0,top+.78)],.235,bone)
        pipe("Exhaust lip",(x+.60,0,top+.78),(x+.72,0,top+.78),.27,rust)
        pipe("Dark exhaust throat",(x+.72,0,top+.78),(x+.727,0,top+.78),.208,rubber,24)
        for j in range(12):
            angle=j*TAU/12
            pipe("Lid stud",(x+cos(angle)*.61,sin(angle)*.61,top+.045),(x+cos(angle)*.61,sin(angle)*.61,top+.095),.028,steel,6,fine=True)
    path("Dust main",[(-2.62,0,-.38),(-2.62,0,3.14),(-2.54,0,3.39),(-2.34,0,3.52),(-1.65,0,3.52)],.215,teal)
    for h in [.7,2.63]:
        lathe("Main flange",(-2.62,0,h),(0,0,1),[(0,.27),(.09,.27)],rust,fine=True)
    for x in [-1.13,1.13]:
        for dx in [-.54,.54]:
            bar("Separator cradle",(x+dx,-.93,2.19),(x+dx,.93,2.19),.14,.18)
        for y in [-.69,.69]:
            box("Shell mounting lug",(x,y,2.35),(.35,.38,.24),steel)
    path("Balanced inlet header",[(-1.13,.61,3.18),(-1.13,1.02,3.18),(-1.01,1.19,3.18),
         (-.81,1.25,3.18),(.85,1.25,3.18),(1.05,1.19,3.18),(1.13,1.02,3.18),(1.13,.61,3.18)],.195,teal)
    plate("INTAKE   /   02",0,-1.05,2.2,2.22,.44,steel)

def cloth(u,v):
    # Four tied corners, a loaded centre and one higher outside corner.
    x=(u-.5)*8.5
    y=(v-.5)*5.4
    z=(3.2+.72*u+.46*v+1.14*u*v
       -.56*sin(pi*u)-.46*sin(pi*v)+.058*sin(5*pi*u+.65*v)*sin(pi*v))
    return (x,y,z)

def sail():
    nx,ny=36,16
    grid=[cloth(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    faces = []
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i
            faces.append((a,a+1,a+nx+2,a+nx+1))
    sheet = part("Tensioned flysheet",grid,faces,canvas,smooth=True)
    for loop in sheet.data.loops:
        row,col=divmod(loop.vertex_index,nx+1)
        sheet.data.uv_layers.active.data[loop.index].uv=(col/nx,row/ny)
    for u in [0,.25,.5,.75,1]:
        path("Felled canvas seam",[(x,y,z+.016) for x,y,z in [cloth(u,i/16) for i in range(17)]],.022,bone,fine=u not in (0,1))
    for v in [0,1]:
        path("Roped selvage",[cloth(i/32,v) for i in range(33)],.033,bone)
    for u in [0,1]:
        for v in [0,1]:
            x,y,z=cloth(u,v)
            dx=(u-.5)*.6
            dy=(v-.5)*.6
            foot(x+dx,y+dy)
            pipe("Raked shade mast",(x+dx,y+dy,.24),(x+dx*.32,y+dy*.32,z+.10),.087,olive,16,collision=True)
            pipe("Lashing", (x,y,z),(x+dx*.32,y+dy*.32,z+.04),.033,rubber)
            pipe("Mast collar",(x+dx*.32,y+dy*.32,z-.17),(x+dx*.32,y+dy*.32,z+.13),.116,bone)
    for x in [-2.7,-1.15]:
        for y in [-.45,.45]:
            foot(x,y,.29)
            box("Cistern saddle",(x,y,.57),(.31,.39,.58),steel,collision=True)
    lathe("Enamel water bowser",(-3.25,0,1.38),(1,0,0),[(0,.37),(.12,.56),(.35,.73),(2.45,.73),(2.66,.59),(2.78,.35)],teal,collision=True)
    for x in [-2.69,-1.15]:
        pipe("Tank strap",(x-.055,0,1.38),(x+.055,0,1.38),.747,bone,40)
    lathe("Inspection hatch",(-2.05,0,2.06),(0,0,1),[(0,.27),(.11,.27),(.13,.33),(.17,.33)],steel)
    path("Water outlet",[(-.55,0,1.15),(-.20,0,1.15),(-.08,0,1.03),(-.08,0,.49),(.04,0,.35),(1.28,0,.35),(1.44,0,.54),(1.44,0,1.10)],.083,bone)
    pipe("Valve wheel stem",(1.43,0,.87),(1.43,-.26,.87),.045,steel)
    path("Valve wheel",[(1.43+.23*cos(i*TAU/24),-.27,.87+.23*sin(i*TAU/24)) for i in range(25)],.035,oxide)
    for i in range(3):
        pipe("Valve spoke",(1.43,-.27,.87),(1.43+.23*cos(i*TAU/3),-.27,.87+.23*sin(i*TAU/3)),.021,rust,fine=True)
    path("Draw spout",[(1.44,0,1.06),(1.44,0,1.27),(1.44,-.08,1.38),
         (1.44,-.18,1.40),(1.44,-.39,1.40),(1.44,-.47,1.31),(1.44,-.47,1.21)],.063,bone)
    for x in [1.01,1.84]:
        box("Trough sleeper",(x,-.47,.02),(.29,.65,.47),stone,collision=True)
    box("Catch trough floor",(1.43,-.47,.32),(1.35,.75,.15),stone,collision=True)
    for y in [-.82,-.12]:
        box("Trough rim",(1.43,y,.45),(1.35,.09,.21),steel)
    for x in [.80,2.06]:
        box("Trough end",(x,-.47,.45),(.09,.69,.21),steel)
    for x in [.45,2.34]:
        box("Rest bench pier",(x,1.59,.0),(.29,.51,.78),stone,collision=True)
    for y in [1.38,1.59,1.80]:
        box("Rest bench slat",(1.40,y,.45),(2.5,.18,.12),olive,collision=True)
    for x,y in [(2.92,-.42),(3.29,-.23)]:
        box("Refill can",(x,y,.25),(.28,.28,.64),bone,collision=True)
        pipe("Mouth",(x-.075,y,.55),(x-.075,y,.64),.052,teal,fine=True)
        path("Can handle",[(x+.00,y,.56),(x+.00,y,.69),(x+.1,y,.69),(x+.1,y,.56)],.022,steel,fine=True)
    plate("WATER   /   04",-1.96,-.755,1.38,1.3,.32,steel)

def archpt(y,t):
    return (4.10*cos(t),y,1.6+3.08*sin(t))

def fans():
    # The intact bays carry corrugated barrel-vault segments. The last bay is stripped to its ribs.
    bays=[-4.5,-1.5,1.5,4.5]
    for j,y in enumerate(bays):
        for x in [-4.1,4.1]:
            foot(x,y,.32)
            bar("Stanchion",(x,y,.31),(x,y,1.64),.21,.21,rust,collision=True)
        for k in range(14):
            a,b=archpt(y,k*pi/14),archpt(y,(k+1)*pi/14)
            bar("Rolled arch",a,b,.21,.18,steel,collision=True)
        if j in (0,2):
            bar("Tie chord",(-3.87,y,2.55),(3.87,y,2.55),.11,.11,rust)
            for x in [-2.75,-1.2,1.2,2.75]:
                bar("Truss drop",(x,y,2.55),(x,y,1.6+3.0*math.sqrt(1-(x/4.1)**2)),.067,.067,steel)
    for k in [1,4,7,10,13]:
        bar("Roof purlin",archpt(-4.53,k*pi/14),archpt(4.53,k*pi/14),.10,.11,rust)
    for bay in range(3):
        for strip in range(7):
            if (bay==2 and strip not in (0,1,6)) or (bay==1 and strip==5):
                continue
            # Profiled iron sheets with a torn, uneven eave at the open end.
            ny,na=30,5
            vs=[]; faces=[]
            for j in range(ny+1):
                y=bays[bay]+j*3/ny
                corr=.035*cos(j*pi)
                for i in range(na+1):
                    t=(strip+i/na)*pi/7
                    edge=(.32+.18*sin(i*5.1+strip)) if bay==2 and j==ny else 0
                    vs.append(((4.24+corr)*cos(t),y-edge,1.60+(3.21+corr)*sin(t)))
            for j in range(ny):
                for i in range(na):
                    a=j*(na+1)+i
                    faces.append((a,a+na+1,a+na+2,a+1))
            m=[bone,oxide,olive][(bay*2+strip//3)%3]
            part("Corrugated roof course",vs,faces,m)
            part("Roof underside",vs,[tuple(reversed(f)) for f in faces],m)
    for y in [-3.0,0,3.0]:
        box("Windward toe wall",(-4.1,y,.46),(.24,2.82,1.72),stone,collision=True)
    path("Slack lighting conduit",[(-3.26,-4.5,3.22),(-3,-3,2.93),(-2.81,-1.5,2.80),(-2.46,0,2.78),(-2.09,1.5,2.98),(-1.8,3.1,3.4),(-1.59,4.5,3.91)],.042,rubber)
    plate("WEST FANS   /   SERVICE",0,-4.63,2.73,3.62,.45,teal)
    for x in [-1.35,1.35]:
        bar("Sign hanger",(x,-4.56,2.85),(x,-4.56,4.36),.06,.06,rust)
    # Salvaged extraction blower with a recessed impeller, on a low service skid.
    x,y,z=1.86,2.92,1.17
    for dx in [-.53,.53]:
        box("Blower foot",(x+dx,y,.03),(.35,1.30,.72),stone,collision=True)
        bar("Blower bracket",(x+dx,y,.35),(x+dx,y,.79),.17,.19,olive)
    lathe("Blower casing",(x,y-.50,z),(0,1,0),[(0,.79),(.09,.85),(.16,.79),(.89,.79),(1.03,.64)],teal,48,collision=True)
    pipe("Fan well",(x,y-.51,z),(x,y-.53,z),.73,rubber,48)
    for i in range(8):
        a=i*TAU/8
        profile=[(.14,-.19),(.57,-.23),(.68,.15),(.57,.26),(.18,.15)]
        pts=[(x+r*cos(a+d),y-.57-.06*r,z+r*sin(a+d)) for r,d in profile]
        part("Pressed impeller blade",pts,[(4,3,2,1,0)],bone)
        part("Impeller reverse",pts,[(0,1,2,3,4)],bone)
    pipe("Hub",(x,y-.58,z),(x,y-.68,z),.16,rust)
    for radius in [.31,.51,.72]:
        path("Blower guard",[(x+radius*cos(i*TAU/40),y-.70,z+radius*sin(i*TAU/40)) for i in range(41)],.018,steel,fine=True)
    for i in range(4):
        a=(i+.5)*TAU/4
        pipe("Guard stay",(x,y-.70,z),(x+.74*cos(a),y-.70,z+.74*sin(a)),.024,steel,fine=True)
    # Recessed service rack against the windward side.
    for y in [-2,1]:
        for x in [-3.64,-2.85]:
            bar("Rack leg",(x,y,-.32),(x,y,1.24),.08,.08,steel)
    box("Workbench top",(-3.25,-.5,1.25),(1.03,3.39,.14),olive,collision=True)
    for y in [-1.47,-.92,-.37]:
        pipe("Stored conduit",(-3.57,y,1.47),(-2.92,y,1.47),.14,rust)

def marker():
    foot(0,0,.24)
    bar("Enamel trail standard",(0,0,.23),(.11,0,2.95),.14,.12,olive,collision=True)
    for h in [.78,.98,2.53]:
        box("Visibility band",(.11*h/2.95,0,h),(.153,.134,.09),ivory)
    # Local +X points west after glTF conversion. The lower blade points back to Ward.
    for z,w,west,text in [(1.98,1.27,False,"WEST GATE"),(2.36,1.43,True,"WEST FANS")]:
        side=1 if west else -1
        vs=[(side*x,-.089,z+h) for x,h in [(-w/2,-.153),(w*.28,-.153),(w/2,0),(w*.28,.153),(-w/2,.153)]]
        vs += [(x,y+.026,h) for x,y,h in vs]
        faces=[(0,1,2,3,4),(9,8,7,6,5)]+[(i,i+5,5+(i+1)%5,(i+1)%5) for i in range(5)]
        if not west: faces=[tuple(reversed(f)) for f in faces]
        backing=teal if west else bone
        letters=ivory if west else steel
        part("Pressed destination blade",vs,faces,backing)
        # Independent pierced enamel faces stand on either side of the timber post.
        # A reader approaching from the back can see the complete destination.
        part("Reverse destination blade",[(x,-y,h) for x,y,h in vs],
             [tuple(reversed(f)) for f in faces],bone)
        for dx in [-.30,.30]:
            pipe("Blade spacer",(dx,-.064,z),(dx,.064,z),.032,steel,10)
        offset=-side*w*.095
        label(text,(offset,-.095,z),w*.70,letters)
        back=label(text,(offset,.096,z),w*.70,steel)
        back.rotation_euler.z=pi
        for y,end in [(-.092,-.107),(.092,.107)]:
            pipe("Blade rivet",(-side*w*.45,y,z),(-side*w*.45,end,z),.023,rust,8,fine=True)
    for j in range(2):
        vs=[(.12+i*.16,-.01+.12*sin(i*.82+j),2.91-j*.18-i*.046) for i in range(7)]
        vs += [(x,y,z-.14*(1-i/7)) for i,(x,y,z) in enumerate(vs)]
        faces=[(i,i+1,i+8,i+7) for i in range(6)]
        part("Survey pennant",vs,faces,canvas)

def awning():
    # A sloping inspection roof drops dust and rain behind the counter.
    for x in [-1.63,1.63]:
        for y,h in [(-1.20,3.02),(1.20,2.57)]:
            foot(x,y)
            bar("Pressed steel upright",(x,y,.24),(x,y,h),.10,.16,olive,collision=True)
            bar("Knee brace",(x,y,h-.52),(x*.70,y,h-.07),.065,.085,steel)
        bar("Sloping rafter",(x,-1.47,3.08),(x,1.47,2.53),.12,.15,steel)
    for y in [-1.25,0,1.25]:
        z=2.84-.1875*y
        bar("Roof purlin",(-1.85,y,z),(1.85,y,z),.10,.10,rust)
    for course in range(3):
        vs=[]
        for j in range(29):
            x=-1.99+course*1.33+j*1.33/28
            for y in [-1.53,1.53]:
                vs.append((x,y,2.97-.1875*y+.032*cos(j*pi/2)))
        faces=[(j*2,j*2+2,j*2+3,j*2+1) for j in range(28)]
        color=[olive,bone,olive][course]
        part("Overlap roof sheet",vs,faces,color)
        part("Sheet soffit",vs,[tuple(reversed(f)) for f in faces],color)
    bar("Rolled fascia",(-2,-1.53,3.23),(2,-1.53,3.23),.10,.12,bone)
    bar("Gutter",(-2,1.53,2.60),(2,1.53,2.60),.14,.12,steel)
    path("Downpipe",[(1.77,1.53,2.62),(1.77,1.53,2.39),(1.65,1.35,2.26),
         (1.65,1.35,.24),(1.65,1.48,.14)],.058,teal)
    for x in [-1.2,1.2]:
        for y in [.45,.99]:
            box("Inspection counter leg",(x,y,.38),(.11,.11,1.47),steel)
    box("Counter folded top",(0,.74,1.12),(2.73,.77,.14),bone,collision=True)
    box("Rubber work mat",(-.32,.70,1.20),(1.35,.47,.027),rubber)
    for x in [-.75,0,.75]:
        box("Document pigeonhole",(x,1.05,1.33),(.70,.17,.17),teal,fine=True)
    plate("INSPECTION",0,-1.49,2.98,1.78,.34,steel)
    for x in [-.63,.63]:
        bar("Plate hanger",(x,-1.48,2.99),(x,-1.48,3.24),.04,.04,steel)

def filter_rack():
    for x in [-1.16,1.16]:
        for y in [-.47,.47]:
            foot(x,y,.18)
            bar("Angle iron",(x,y,.16),(x,y,2.03),.075,.095,olive,collision=True)
        bar("Rack end tie",(x,-.49,1.98),(x,.49,1.98),.083,.09,steel)
    for z in [.48,1.83]:
        box("Folded cassette tray",(0,0,z),(2.50,1.05,.09),steel,collision=True)
    for x in [-.76,0,.76]:
        # Actual folded media seen between the rolled caps.
        n=80
        vs=[(x+(.266 if j%2 else .22)*cos(j*TAU/n),(.266 if j%2 else .22)*sin(j*TAU/n),h)
            for h in [.55,1.54] for j in range(n)]
        part("Pleated dust element",vs,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],bone)
        for h in [.52,1.53]:
            lathe("Pressed cartridge end",(x,0,h),(0,0,1),[(0,.287),(.052,.287),(.08,.25)],teal)
        lathe("Cartridge socket",(x,0,1.60),(0,0,1),[(0,.105),(.08,.105)],rubber)
    bar("Rack back brace",(-1.13,.46,.51),(1.13,.46,1.82),.08,.04,rust)
    plate("SPARES",0,-.55,1.80,1.22,.25,steel)

def bunks():
    # Two field berths face an open veranda. The rear wall is assembled from mismatched insulated panels.
    for x in [-2.93,0,2.93]:
        for y in [-1.69,1.69]:
            foot(x,y)
            h=2.75 if y<0 else 2.38
            bar("Cabin post",(x,y,.21),(x,y,h),.13,.16,teal,collision=True)
        bar("Roof joist",(x,-1.90,2.81),(x,1.88,2.42),.14,.11,steel)
    for y,h in [(-1.69,2.76),(1.69,2.40)]:
        bar("Eave stringer",(-3.01,y,h),(3.01,y,h),.14,.13,steel)
    for i in range(6):
        x=-2.53+i*1.01
        box("Pressed insulated rear panel",(x,1.70,1.02),(.985,.15,2.83),bone if i not in (1,5) else teal,collision=True)
        for dx in [-.39,.39]:
            bar("Stiffening channel",(x+dx,1.60,.27),(x+dx,1.60,2.18),.043,.038,steel,fine=True)
    for side in [-1,1]:
        x=side*2.93
        box("End windbreak",(x,.14,.50),(.13,2.96,1.62),teal,collision=True)
        for j in range(6):
            box("Louvred end shutter",(x,.70,1.50+j*.125),(.20,1.70,.082),olive,
                rotation=Matrix.Rotation(-side*.28,3,'Y'))
    for lane in range(4):
        x=-2.32+lane*1.55
        box("Standing seam roof",(x,0,2.66),(1.57,4.03,.108),[bone,olive,bone,bone][lane],
            rotation=Matrix.Rotation(-.106,3,'X'))
        bar("Roof welt",(x-.77,-2,2.93),(x-.77,2,2.50),.048,.071,rust)
    for x in [-1.51,1.51]:
        for dx in [-.85,.85]:
            for y in [.02,.79]:
                bar("Tubular bunk frame",(x+dx,y,-.28),(x+dx,y,.55),.067,.067,steel)
        box("Stretcher",(x,.40,.52),(2.17,.91,.12),olive,collision=True)
        for label_name,xx,w,z,h,mat in [("Canvas mattress",x,2.06,.65,.19,bone),
                ("Folded blanket",x+.38,.92,.77,.14,olive),("Head roll",x-.71,.49,.81,.22,ivory)]:
            obj=box(label_name,(xx,.40,z),(w,.85,h),mat)
            bevel=obj.modifiers.new("Soft corners","BEVEL")
            bevel.width=min(.078,h*.35);bevel.segments=3
            obj.modifiers.new("Fabric normals","WEIGHTED_NORMAL")
    for x in [-2.20,2.20]:
        bar("Hatch rail",(x,-1.65,2.71),(x,-1.65,2.40),.05,.05,steel)
    plate("FIELD BERTHS",1.80,-1.72,2.63,1.91,.28,steel)

def can_stand():
    for x in [-1.06,1.06]:
        for y in [-.43,.43]:
            foot(x,y,.17)
            bar("Basket upright",(x,y,.16),(x,y,1.04),.074,.083,steel,collision=True)
    box("Pallet base",(0,0,.34),(2.29,.93,.10),olive,collision=True)
    for y in [-.45,.45]:
        for z in [.51,.96]:
            bar("Basket rail",(-1.12,y,z),(1.12,y,z),.055,.066,rust)
    for x,y in [(-.77,-.15),(-.38,-.13),(.07,-.12),(.73,.13),(-.67,.22),(.21,.23)]:
        obj=box("Refill can body",(x,y,.74),(.32,.25,.69),teal if x<.1 else bone)
        bevel=obj.modifiers.new("Pressed corners","BEVEL");bevel.width=.045;bevel.segments=2
        obj.modifiers.new("Can normals","WEIGHTED_NORMAL")
        for sign in [-1,1]:
            bar("Pressed can cross",(x-.12,y-.133,.74-.19*sign),(x+.12,y-.133,.74+.19*sign),.026,.022,olive,fine=True)
        pipe("Cap",(x-.083,y,1.07),(x-.083,y,1.14),.060,steel,12)
        path("Carry handle",[(x+.013,y,1.06),(x+.019,y,1.19),(x+.120,y,1.19),(x+.126,y,1.06)],.022,steel)
    plate("EMPTY",0,-.48,.61,.77,.22,steel)

def receiver():
    # Azimuth ring and tilted, incomplete segmented parabolic reflector.
    for x in [-1.36,1.36]:
        for y in [-1.15,1.15]:
            foot(x,y)
            bar("Mount trestle",(x,y,.21),(x*.28,y*.23,3.06),.14,.16,steel,collision=True)
    lathe("Slew drive",(0,0,2.98),(0,0,1),[(0,.61),(.13,.64),(.17,.52),(.50,.52),(.54,.64),(.65,.64)],olive)
    for j in range(24):
        a=j*TAU/24
        box("Azimuth tooth",(.62*cos(a),.62*sin(a),3.09),(.10,.09,.14),rust,rotation=Matrix.Rotation(a,3,'Z'),fine=True)
    for x in [-.52,.52]:
        bar("Elevation fork",(x,0,3.58),(x,-.11,4.31),.175,.24,teal)
    pipe("Elevation axle",(-.76,-.11,4.28),(.76,-.11,4.28),.22,rust,24)
    origin=Vector((0,-.20,4.42))
    rot=Matrix.Rotation(math.radians(56),3,'X') @ Matrix.Rotation(math.radians(14),3,'Z')
    def surface(a,r,offset=0):
        return origin+rot@Vector((r*cos(a),r*sin(a),.128*r*r+offset))
    for j in range(12):
        a=j*TAU/12
        for n in range(4):
            bar("Back rib",surface(a,n*.53+.24,-.09),surface(a,(n+1)*.53+.24,-.09),.085,.085,steel)
        if j in (2,3,8): continue
        vs=[]
        for k in range(6):
            r=.25+k*.426
            for h in range(5):
                ang=a+(h/4*.985+.006)*TAU/12
                crease=-.25*(h/4)*(k/5)**3 if j==4 else 0
                vs.append(surface(ang,r,crease))
        faces=[(k*5+h,k*5+h+5,k*5+h+6,k*5+h+1) for k in range(5) for h in range(4)]
        mat=bone if j not in (1,9) else oxide
        part("Reflector petal",vs,faces,mat)
        part("Petal back",vs,[tuple(reversed(f)) for f in faces],mat)
    focus=origin+rot@Vector((0,0,2.07))
    for j in [0,4,8]:
        pipe("Feed horn strut",surface(j*TAU/12,2.17),focus,.037,steel)
    lathe("Feed horn",focus,rot@Vector((0,0,-1)),[(0,.08),(.15,.09),(.31,.22),(.35,.22)],teal)
    path("Receiver trunk",[(.32,-.22,4.1),(.75,.22,3.85),(.82,.41,3.3),
        (.63,.57,2.78),(.76,.70,2.01),(1.12,.96,.81),(1.22,1.03,.10)],.061,rubber)

def reel():
    for x in [-.78,.78]:
        for y in [-.74,.74]:
            foot(x,y,.18)
            bar("A frame",(x,y,.19),(x,0,1.21),.12,.16,olive,collision=True)
    pipe("Spindle",(-1.01,0,1.16),(1.01,0,1.16),.104,steel)
    pipe("Cable core",(-.55,0,1.16),(.55,0,1.16),.57,rubber,40,collision=True)
    for x in [-.62,.62]:
        pipe("Flange ring",(x-.05,0,1.16),(x+.05,0,1.16),.88,teal,40)
        for j in range(8):
            a=j*TAU/8
            xx=x+math.copysign(.067,x)
            bar("Drum flange rib",(xx,.20*cos(a),1.16+.20*sin(a)),(xx,.82*cos(a),1.16+.82*sin(a)),.072,.064,rust)
    coils=[]
    for i in range(15*24+1):
        a=i*TAU/24
        coils.append((-.53+i/360*1.06,.61*cos(a),1.16+.61*sin(a)))
    path("Wound feeder",coils,.042,rubber)
    path("Free cable end",[(.53,.61,1.16),(.57,.66,.77),(.65,.88,.35),(.77,1.04,.09),
        (.94,1.18,.07),(1.35,1.28,.07),(1.62,1.14,.08)],.042,rubber)
    pipe("Insulated plug",(1.54,1.20,.09),(1.75,1.10,.09),.082,bone)


def windstone(cx,cy,length,width,height,bearing,seed):
    # An upwind bluff, a narrow throat under a resistant bed, and an extended lee tail.
    # The beds share a dip across separate fragments, while joints cut the edge irregularly.
    ring_count=20
    levels=[(-.78,.92),(.04,1.00),(.22,.86),(.39,.76),(.48,.90),(.56,.94),(.68,.78),(.92,.71),(1,.56)]
    vs=[]
    for k,(h,reach) in enumerate(levels):
        for j in range(ring_count):
            a=TAU*j/ring_count
            lobes=1+.10*sin(3*a+seed)+.055*cos(7*a+seed*.63)+.027*sin(k+4*a)
            xx=length*.5*reach*lobes*cos(a)
            yy=width*.5*reach*lobes*sin(a)*(1-.47*cos(a))
            crest=height*(.83-.24*cos(a)+.095*sin(3*a+seed))
            zz=h if h<0 else h*crest
            vs.append((cx+xx*cos(bearing)-yy*sin(bearing),cy+xx*sin(bearing)+yy*cos(bearing),
                       zz+.08*xx+.04*yy+.028*sin(5*a+k*.65)))
    faces=[tuple(reversed(range(ring_count)))]
    for k in range(len(levels)-1):
        for j in range(ring_count):
            a=k*ring_count+j;b=k*ring_count+(j+1)%ring_count
            faces.extend([(a,b,b+ring_count),(a,b+ring_count,a+ring_count)])
    # Faceted crown, without the broad flat n-gon on top of an extruded rock.
    centre=len(vs);vs.append((cx-length*.06,cy,height*.94))
    last=centre-ring_count
    faces.extend((last+j,last+(j+1)%ring_count,centre) for j in range(ring_count))
    part("Jointed windstone",vs,faces,rock,collision=True)

def fins():
    windstone(-.6,.55,6.7,2.26,2.3,.12,1.7)
    windstone(1.84,-1.38,4.05,1.35,1.04,.21,3.2)
    windstone(-2.75,-1.23,2.04,1.59,.61,.06,4.1)
    windstone(3.75,.32,1.42,.88,.36,.08,2.5)

def shelves():
    windstone(-1.3,.36,4.69,2.01,1.16,.18,2.6)
    windstone(2.08,.95,3.49,1.25,.76,.23,1.3)
    windstone(-.5,-1.00,3.34,1.06,.48,.40,5.6)
    windstone(2.55,-1.33,1.38,.89,.31,-.12,4.23)

def export(kit, destination, *, origin=(0,0,0), mesh_names=None):
    originals=[o for o in kit.all_objects if o.type in {"MESH","FONT","CURVE","SURFACE"}]
    to_local=Matrix.Translation(-Vector(origin))
    deps=bpy.context.evaluated_depsgraph_get()
    exports=[]
    motion_groups=sorted({o["motion_group"] for o in originals if "motion_group" in o})
    batches=[]
    for group in ["", *motion_groups]:
        members=[o for o in originals if o.get("motion_group","")==group]
        batches.append((group+"Near",members))
        batches.append((group+"Far",[o for o in members if not o.get("near_only",False)]))
    batches.append(("Solid",[o for o in originals if o.get("solid",False)]))
    for suffix,pieces in batches:
        if not pieces:
            raise ValueError(f"{kit.name} has no geometry for {suffix}")
        copies=[]
        for obj in pieces:
            mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(deps),depsgraph=deps)
            mesh.transform(to_local @ obj.matrix_world)
            copy=bpy.data.objects.new("ExportPart",mesh)
            bpy.context.scene.collection.objects.link(copy)
            copies.append(copy)
        bpy.ops.object.select_all(action='DESELECT')
        for obj in copies: obj.select_set(True)
        bpy.context.view_layer.objects.active=copies[0]
        bpy.ops.object.join()
        obj=copies[0]
        obj.name=suffix
        obj.data.name=mesh_names.get(suffix,suffix) if mesh_names else suffix
        ratio=kit.get("collision_ratio",1.0) if suffix=="Solid" else 1.0
        if suffix.endswith("Far"):
            ratio=.78 if kit.name == "TrailStandard" else .30
        if ratio < 1.0:
            mod=obj.modifiers.new("Mesh simplification","DECIMATE")
            mod.ratio=ratio
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.data.validate(clean_customdata=False)
        if suffix in ("CorollaNear","CorollaFar"):
            from trumpet_fold import folded_bud
            folded_bud(obj,kit["corolla_base"],kit["corolla_axis"])
        exports.append(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in exports: obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(destination/(kit.name+".glb")),use_selection=True,
                              export_format='GLB',export_yup=True,export_extras=False)
    for obj in exports: bpy.data.objects.remove(obj,do_unlink=True)

def build_collection(definitions, blend, destination=OUT):
    global kit
    destination.mkdir(exist_ok=True, parents=True)
    for i,(name,build) in enumerate(definitions):
        kit=bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(kit)
        build()
        bpy.context.view_layer.update()
        export(kit, destination)
        for obj in kit.objects: obj.location.x += (i-1)*13
    bpy.ops.object.select_all(action='DESELECT')
    sys.path.insert(0, str(HERE))
    from source_materials import link_surfaces
    link_surfaces(OUT.parent, blend.parent, (mat for mat in mats.values() if mat.users))
    from source_catalog import prepare
    bpy.context.view_layer.update()
    prepare(blend)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)

if __name__ == "__main__":
    build_collection([
        ("GateIntake",gate),("WaystationWater",sail),("FansService",fans),("TrailStandard",marker),
        ("WindstoneFins",fins),("WindstoneShelves",shelves),("InspectionAwning",awning),
        ("CartridgeRack",filter_rack),("FieldBerths",bunks),("RefillBasket",can_stand),
        ("FansReceiver",receiver),("FeederReel",reel)
    ], HERE/"Outposts.blend")
