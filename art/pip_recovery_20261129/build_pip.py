"""Build the articulated Pip scout in Blender using Ward's pinned AnyMachine kit."""
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "art/karaveen_yard_mule_20261128/source"))
from anymachine_hs import Build

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
kit = Build("Pip")
palette = {  # linear RGB, metal, roughness
    "porcelain": ((.52, .429, .282), .48, .45),
    "edge": ((.43, .372, .255), .12, .71),
    "gunmetal": ((.072, .078, .068), .79, .43),
    "iron": ((.17, .182, .161), .88, .32),
    "rubber": ((.030, .035, .031), .16, .62),
    "repair": ((.062, .245, .222), .52, .47),
    "cobalt": ((.038, .137, .37), .35, .37),
    "copper": ((.46, .221, .075), .76, .37),
    "lamp": ((.12, .40, .32), .16, .46),
    "wrap": ((.25, .185, .112), .0, .91),
}
for name, (color, metallic, roughness) in palette.items():
    m = kit.mat(name)
    m.diffuse_color = (*color, 1)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if name == "lamp":
        bsdf.inputs["Emission Color"].default_value = (.18, .55, .39, 1)
        bsdf.inputs["Emission Strength"].default_value = .75

pivots = {}
pieces = {}
def joint(name, point, parent=None):
    pivot = bpy.data.objects.new(name, None)
    scene.collection.objects.link(pivot)
    pivot.empty_display_size = .035
    if parent:
        pivot.parent = pivots[parent][0]
        pivot.location = Vector(point) - pivots[parent][1]
    else:
        pivot.location = point
    pivots[name] = (pivot, Vector(point))
    pieces[name] = []

def piece(j, mesh):
    pieces[j].append(mesh)
    return mesh

def rod(j, name, p, q, radius, mat, end=None, n=16):
    return piece(j, kit.cyl(name, p, q, radius, n=n, mat=mat, r1=end, bev=.0012))

def box(j, name, center, size, mat, bevel=.004):
    c, h = Vector(center), Vector(size) * .5
    return piece(j, kit.box(name, c-h, c+h, mat, bev=bevel, seg=2))

def section(j, name, rings, mat, bevel=.0015):
    # Rounded octagonal stations yield a tapered housing with a visible overhanging lip.
    verts = []
    for x, y, z, half_x, half_z in rings:
        verts.extend([(x+half_x*u, y, z+half_z*v) for u,v in
                      [(-.73,1),(.73,1),(1,.52),(1,-.5),(.69,-1),(-.69,-1),(-1,-.5),(-1,.52)]])
    faces = [tuple(range(7,-1,-1)), tuple(range(len(verts)-8,len(verts)))]
    for k in range(len(rings)-1):
        for i in range(8):
            a, b = k*8+i, k*8+(i+1)%8
            faces.append((a,b,b+8,a+8))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(kit.mat(mat))
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    return piece(j, obj)

def panel(j,name,yz,x,width,mat,bev=.002):
    # The sheet lies in the Y/Z plane with its outside face on the X side of the joint.
    return piece(j, kit.prism(name,(x,0,0),(0,1,0),(0,0,1),yz,-width/2,width/2,mat,bev=bev))

def bearing(j,name,p,r,w):
    x,y,z = p
    for off,rad,depth,mat in [(0,r,w,"rubber"),(w*.43,r*.86,w*.26,"iron"),(-w*.43,r*.86,w*.26,"iron")]:
        rod(j,name+" race",(x+off-depth/2,y,z),(x+off+depth/2,y,z),rad,mat,n=24)
    for side in (-1,1):
        a=x+side*w*.57
        # A load on the trapped left leg distorted the dust cap. The drive axis
        # and both blue spindle marks keep their true centres for the repair.
        sag = -.004 if j=="KneeL" and side>0 else 0.
        rod(j,name+" seal",(a,y,z),(a+side*.003,y,z+sag),r*.60,"copper",n=20)
        rod(j,name+" axle nut",(a+side*.003,y,z+sag),(a+side*.007,y,z+sag*1.4),r*.40,"gunmetal",n=6)

def shaft_frame(axis):
    z = axis.normalized()
    ref = Vector((1,0,0)) if abs(z.x) < .85 else Vector((0,0,1))
    x = ref.cross(z).normalized()
    return Matrix((x,z.cross(x),z)).transposed()

def loom(j, name, points, radius, material):
    """Sweep a cable through its anchors, with a continuous tube around each elbow."""
    points = [Vector(p) for p in points]
    path = [points[0]]
    for i in range(1, len(points)-1):
        a = points[i].lerp(points[i-1], .22)
        b = points[i].lerp(points[i+1], .22)
        for t in (0, .25, .5, .75, 1):
            path.append(a.lerp(points[i],t).lerp(points[i].lerp(b,t),t))
    path.append(points[-1])
    verts = []
    previous = None
    count = 8
    for i, point in enumerate(path):
        tangent = (path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if previous is None:
            previous = tangent.orthogonal()
        normal = (previous - tangent*previous.dot(tangent)).normalized()
        across = tangent.cross(normal)
        for k in range(count):
            angle = 2*math.pi*k/count
            verts.append(point + radius*(math.cos(angle)*normal + math.sin(angle)*across))
        previous = normal
    faces = [tuple(reversed(range(count))), tuple(range(len(verts)-count,len(verts)))]
    for i in range(len(path)-1):
        for k in range(count):
            a,b=i*count+k,i*count+(k+1)%count
            faces.append((a,b,b+count,a+count))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(kit.mat(material))
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    return piece(j,obj)


def crushed_shell(j, name, rings, cut_axes, outline, limits, dent):
    """Form a thin-walled casting around the original stations and shear a bite through it."""
    import bmesh
    outer = section(j,name,rings,"porcelain",.0018)
    # A second, reversed surface makes the newly visible break a sheet-metal lip.
    bm = bmesh.new()
    bm.from_mesh(outer.data)
    center = sum((v.co for v in bm.verts),Vector())/len(bm.verts)
    dent_center, dent_radius, dent_depth = dent
    for v in bm.verts:
        dist = (v.co-Vector(dent_center)).length/dent_radius
        if dist < 1:
            v.co += Vector(dent_depth)*(1-dist*dist)**2
    inner = bmesh.ops.duplicate(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:])['geom']
    for v in (g for g in inner if isinstance(g,bmesh.types.BMVert)):
        v.co = center + Vector([(v.co[i]-center[i])*k for i,k in enumerate((.94,.94,.90))])
    bmesh.ops.reverse_faces(bm,faces=[g for g in inner if isinstance(g,bmesh.types.BMFace)])
    bm.to_mesh(outer.data)
    bm.free()
    outer.data.update()
    u,v,depth = cut_axes
    cutter_verts = []
    for d in limits:
        for a,b in outline:
            xyz=[0.,0.,0.]
            xyz[u],xyz[v],xyz[depth]=a,b,d
            cutter_verts.append(xyz)
    n=len(outline)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new(name+" impact tool")
    mesh.from_pydata(cutter_verts,[],faces)
    mesh.update()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    cutter=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(cutter)
    mod=outer.modifiers.new("Torn edge",'BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.solver='EXACT'
    mod.object=cutter
    bpy.context.view_layer.objects.active=outer
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return outer


def lens(j,name,x,y,z,r,live=False):
    rod(j,name+" socket",(x,y+.011,z),(x,y-.003,z),r,"gunmetal",n=24)
    rod(j,name+" bezel",(x,y-.003,z),(x,y-.008,z),r*.8,"copper",n=24)
    rod(j,name+" optic",(x,y-.008,z),(x,y-.012,z),r*.63,"lamp" if live else "rubber",end=r*.44,n=24)

joint("Chassis",(0,0,.62))
spine="Chassis"
bearing(spine,"pelvic drive",(0,.010,.632),.049,.213)
section(spine,"split pelvic casting",[(0,-.061,.65,.073,.047),(0,-.014,.65,.096,.054),
  (0,.046,.656,.081,.045),(0,.069,.659,.05,.023)],"porcelain")
for side in (-1,1):
    s=side
    rod(spine,"spine strut",(s*.053,.03,.677),(s*.085,.017,.877),.012,"iron")
    rod(spine,"abdominal leads",(s*.034,-.035,.681),(s*.057,-.045,.833),.007,"copper")
rod(spine,"spine trunk",(0,.018,.66),(0,.03,.867),.033,"gunmetal",end=.043)
for i in range(6):
    z=.70+i*.020
    rod(spine,"spine bellows",(0,.02,z),(0,.02,z+.009),.040,"rubber")
section(spine,"thorax underframe",[(0,-.086,.903,.087,.047),(0,-.053,.915,.121,.068),
   (0,.036,.917,.136,.067),(0,.086,.902,.108,.044)],"gunmetal")
crushed_shell(spine,"buckled breastplate",[(0,-.103,.903,.071,.050),(0,-.085,.914,.102,.067),
   (0,-.04,.931,.13,.064),(0,.033,.94,.125,.057),(0,.070,.931,.111,.042)],
    (0,2,1), [(-.034,.817),(-.030,.867),(-.012,.875),(-.018,.889),
              (.007,.883),(.016,.910),(.029,.899),(.052,.910),(.066,.903),
              (.078,.923),(.074,.947),(.089,.938),(.105,.963),(.119,.952),
              (.128,.969),(.172,.976),(.174,.818)], (-.14,.014),
    ((.075,-.065,.944),.095,(-.009,.012,-.017)))
for s in (-1,1):
    rod(spine,"collar trim",(s*.043,-.073,.958),(s*.120,-.031,.963),.0035,"edge")
    for k in range(3 if s < 0 else 0):
        box(spine,"voice reed",(s*.039,-.105,.889+k*.010),(.037,.005,.0034),"gunmetal",.0008)
    rod(spine,"neck guide",(s*.036,.023,.968),(s*.028,-.038,1.116),.0085,"iron")
rod(spine,"gooseneck spine",(0,.033,.975),(0,-.025,1.126),.020,"gunmetal",end=.016)
rod(spine,"neck signal braid",(0,-.008,.979),(0,-.057,1.102),.0065,"copper")
# The bolted service cover interrupts the ceramic casting on one side.
section(spine,"access cover gasket",[(.047,-.107,.931,.032,.014),(.047,-.097,.933,.041,.020)],"rubber")
section(spine,"short access cover",[(.047,-.110,.931,.030,.012),(.047,-.105,.933,.036,.017)],"repair")
for dx in (-.024,.024):
    rod(spine,"cover fastener",(.047+dx,-.108,.932),(.047+dx,-.113,.932),.002,"iron",n=6)
# The broken corner exposes the edge of the regulator and its burned brush carrier.
# Two copper windings sit on an insulated ferrite mandrel behind the missing grille.
rod(spine,"regulator former",(-.008,-.088,.885),(.084,-.088,.885),.014,"rubber")
for i in range(12):
    x=.002+i*.006
    rod(spine,"regulator winding",(x,-.088,.885),(x+.004,-.088,.885),.0148,"copper",n=14)
box(spine,"carbon brush holder",(.085,-.066,.920),(.022,.030,.041),"gunmetal",.002)
for dx in (-.006,.006):
    box(spine,"burned contact leaf",(.085+dx,-.084,.920),(.004,.013,.023),"copper",.0008)
loom(spine,"fallen signal harness",[(.085,-.073,.917),(.105,-.084,.894),(.095,-.103,.848),
    (.063,-.096,.820),(.038,-.074,.809),(.019,-.055,.838)],.0048,"rubber")
loom(spine,"signal tracer",[(.091,-.071,.918),(.108,-.080,.895),(.100,-.098,.850),
    (.069,-.095,.816),(.042,-.075,.810),(.024,-.054,.832)],.0021,"copper")
# The small torn end alongside the retained harness shows the strands of conductor.
loom(spine,"torn brush lead",[(.081,-.078,.920),(.068,-.093,.908),(.068,-.103,.899)],.003,"rubber")
for i in (-1,0,1):
    loom(spine,"exposed filament",[(.068,-.103,.899),(.068+i*.002,-.106,.892),
        (.070+i*.003,-.105,.886+i*.002)],.0007,"copper")
# Two small cowl ribs protect the voice reeds under the chin.
for side in (-1,1):
    rod(spine,"formed cowl seam",(side*.018,-.088,.965),(side*.101,-.057,.962),.0026,"gunmetal")
for k in range(3):
    a=Vector((0,.033,.975)).lerp(Vector((0,-.025,1.126)),.48+k*.10)
    rod(spine,"neck cable retainer",a,a+Vector((0,-.002,.005)),.0215,"iron")

for i in range(4):
    box(spine,"back heat exchanger",(0,.080,.879+i*.014),(.167,.023,.006),"iron",.002)

joint("Head",(0,-.028,1.12),"Chassis")
head="Head"
bearing(head,"pan bearing",(0,-.029,1.126),.032,.084)
crushed_shell(head,"broken ceramic brow",[(0,-.188,1.151,.032,.014),(0,-.161,1.164,.047,.030),
    (0,-.082,1.190,.059,.045),(0,-.020,1.188,.061,.047),(0,.043,1.156,.049,.036),
    (0,.061,1.140,.031,.019)],
    (0,1,2), [(-.002,-.209),(.001,-.174),(.015,-.159),(.007,-.148),
        (.026,-.134),(.022,-.123),(.037,-.126),(.034,-.108),(.044,-.103),
        (.042,-.090),(.063,-.081),(.091,-.075),(.091,-.209)], (1.095,1.26),
    ((.042,-.128,1.176),.082,(-.008,.005,-.016)))
section(head,"optics underslung",[(0,-.178,1.123,.035,.016),(0,-.144,1.135,.044,.024),
    (0,-.073,1.151,.047,.028),(0,-.048,1.151,.035,.018)],"gunmetal",.002)
lens(head,"survey eye",-.017,-.180,1.123,.016,live=True)
# The second glass is gone. The remaining socket has a scorched recessed stop and a bent rim.
rod(head,"dead optic well",(.018,-.162,1.127),(.022,-.178,1.122),.011,"gunmetal",n=20)
piece(head,kit.ring_plate("empty lens rim",(.022,-.179,1.122),(1,0,0),(0,0,1),
    [(math.cos(k*math.pi/9)*.013,math.sin(k*math.pi/9)*.012) for k in range(18)],
    [(math.cos(k*math.pi/9)*.009,math.sin(k*math.pi/9)*.008) for k in range(18)],
    -.001,.002,"iron",bev=.0005))
for k in range(5):
    y=-.151+k*.009
    box(head,"exposed optic cooling fins",(.022,y,1.150+k*.0037),
        (.032,.0035,.018),"gunmetal",.0007)
loom(head,"optic jumper",[(.034,-.153,1.143),(.043,-.139,1.158),
    (.038,-.123,1.177),(.042,-.103,1.174)],.0024,"copper")
for s in (-1,1):
    ear = ([(.007,1.174),(.038,1.166),(.046,1.146),(.032,1.110),(.018,1.095),(.010,1.104),(.017,1.138)]
           if s<0 else [(.007,1.174),(.038,1.166),(.044,1.144),(.030,1.147),
                       (.025,1.137),(.023,1.151),(.014,1.147)])
    panel(head,"torn hinge shield",ear,s*.054,.008,"porcelain")
    bearing(head,"ear bearing",(s*.058,.026,1.155),.013,.011)
    for k in range(3):
        rod(head,"cheek slots",(s*.055,-.060+k*.014,1.158),(s*.060,-.056+k*.014,1.172),.0022,"gunmetal",n=8)
for k in range(2):
    y = -.072+k*.022
    # These two U-staples anchor into the side cheek above the exposed fins.
    loom(head,"old cheek staple",[(.050,y-.006,1.179),(.061,y-.006,1.182),
        (.063,y+.003,1.190),(.052,y+.005,1.197)],.0018,"iron")
rod(head,"aerial socket",(.030,.035,1.171),(.030,.043,1.195),.008,"gunmetal")
loom(head,"buckled aerial",[(.030,.043,1.195),(.032,.048,1.225),
    (.041,.054,1.231),(.072,.064,1.204)],.0022,"iron")
rod(head,"aerial dielectric stub",(.067,.062,1.209),(.074,.065,1.202),.0032,"rubber",n=10)

for side, suffix in [(1,"L"),(-1,"R")]:
    s=side
    x=s*.090
    hip=(x,.011,.626); knee=(s*.117,-.054,.344); ankle=(s*.134,.024,.084)
    thigh="Hip"+suffix; shin="Knee"+suffix; foot="Ankle"+suffix
    joint(thigh,hip,spine);joint(shin,knee,thigh);joint(foot,ankle,shin)
    bearing(thigh,"hip",hip,.038,.064)
    rod(thigh,"upper leg beam",hip,knee,.024,"gunmetal",end=.017)
    if s < 0:
        # A dragged thigh has shed the bottom two thirds of its faired cover.
        panel(thigh,"torn thigh cap",[(-.012,.599),(.021,.573),(.008,.518),(-.002,.529),
              (-.012,.507),(-.016,.532),(-.027,.519),(-.044,.526)],s*.105,.045,"porcelain",.002)
        rod(thigh,"splint rail",(s*.120,.005,.538),(s*.131,-.045,.378),.009,"iron",end=.006,n=8)
        for f in (.49,.75):
            clamp=Vector(hip).lerp(Vector(knee),f)
            rod(thigh,"salvage clamp",clamp,clamp+Vector((0,-.003,-.010)),.032,"gunmetal",n=12)
    else:
        panel(thigh,"thigh ceramic spar",[(-.012,.599),(.021,.573),(-.002,.483),
              (-.041,.391),(-.059,.378),(-.064,.413),(-.044,.526)],s*.105,.045,"porcelain",.004)
    rod(thigh,"upper piston",(s*.098,.035,.576),(s*.116,.000,.486),.010,"iron")
    rod(thigh,"upper piston rod",(s*.116,.000,.486),(s*.119,-.032,.371),.005,"copper")
    bearing(shin,"knee spindle",knee,.036,.067)
    if suffix=="L":
        for k in (.017,.029):
            rod(shin,"blue witness mark",(knee[0]+s*k,knee[1],knee[2]),
                (knee[0]+s*(k+.005),knee[1],knee[2]),.0365,"cobalt",n=24)
    rod(shin,"shin truss",knee,ankle,.017,"iron",end=.011)
    guard = ([(-.065,.301),(-.043,.307),(-.016,.272),(.028,.149),
              (.013,.157),(.017,.141),(.003,.148),(-.002,.138),(-.018,.177),(-.055,.248)]
             if s>0 else [(-.065,.301),(-.043,.307),(-.016,.272),(.030,.137),(.020,.113),(.001,.139),(-.055,.248)])
    panel(shin,"torn replacement shin",guard,s*.128,.037,"repair" if s>0 else "porcelain",.002)
    if s>0:
        # Frayed canvas wound diagonally around the teal guard. Both ends remain on the shin.
        for index in range(3):
            z=.243-index*.010
            y=-.037+index*.003
            stations=[(.151,y-.019,z+.005),(.151,y+.018,z+.013),(.113,y+.021,z+.010),
                      (.104,y+.006,z+.004),(.106,y-.019,z-.001),(.150,y-.019,z-.005)]
            pairs=[(x,yy,zz+v) for x,yy,zz in stations for v in (-.004,.004)]
            mesh=bpy.data.meshes.new("woven turn")
            mesh.from_pydata(pairs,[],[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(stations)-1)])
            mesh.update()
            obj=bpy.data.objects.new("field dressing turn",mesh)
            scene.collection.objects.link(obj)
            mesh.materials.append(kit.mat("wrap"))
            piece(shin,obj)
        panel(shin,"loose end of binding",[(-.048,.226),(-.042,.228),(-.023,.207),
            (-.019,.183),(-.024,.188),(-.026,.185),(-.031,.206)],.151,.0015,"wrap",.0003)
    tendon_top = Vector((s*.118,-.023,.308))
    tendon_foot = Vector((s*.138,.049,.112))
    tendon = rod(shin,"exposed tendon",tendon_top,tendon_foot,.006,"copper")
    # Both eyes terminate on welded ears on the moving shin spar.
    for eye, along in [(tendon_top,.13), (tendon_foot,.89)]:
        mount = Vector(knee).lerp(Vector(ankle),along)
        across = Vector((.010,0,0))
        for title, a, b, r, material in [
            ("tendon stand-off",mount,eye,.009,"gunmetal"),
            ("tendon pivot pin",eye-across,eye+across,.008,"iron"),
        ]:
            # Reuse the turned AnyMachine cylinder, including its rim bevel, on the new pin axis.
            axis = tendon_foot-tendon_top
            target = b-a
            xf = shaft_frame(target) @ Matrix.Diagonal(Vector((r/.006,r/.006,target.length/axis.length))) @ shaft_frame(axis).transposed()
            mesh = tendon.data.copy()
            mesh.transform(Matrix.Translation(a) @ xf.to_4x4() @ Matrix.Translation(-tendon_top))
            mesh.materials[0] = kit.mat(material)
            pin = bpy.data.objects.new(title,mesh)
            scene.collection.objects.link(pin);piece(shin,pin)
    bearing(foot,"ankle",ankle,.021,.042)
    section(foot,"broad three-point toe",[(s*.14,-.095,.022,.036,.015),
        (s*.14,-.075,.026,.044,.020),(s*.134,.019,.044,.027,.040),
        (s*.131,.059,.031,.024,.021)],"porcelain")
    for y,w in [(-.068,.074),(.042,.040)]:
        box(foot,"nonslip sole",(s*.138,y,.007),(w,.047,.012),"rubber",.003)
    # Rest poses put the probe at waist height and leave both hands visibly separate.
    shoulder=(s*.151,.009,.928); elbow=(s*.190,.033,.737)
    wrist=(s*.166,-.104,.685) if s<0 else (s*.172,-.047,.597)
    hum="Shoulder"+suffix; fore="Elbow"+suffix
    joint(hum,shoulder,spine);joint(fore,elbow,hum)
    bearing(hum,"shoulder clutch",shoulder,.039,.063)
    rod(hum,"upper arm link",shoulder,elbow,.016,"iron",end=.011)
    cowl = ([(-.017,.951),(.022,.965),(.042,.944),(.047,.917),(.034,.922),
              (.035,.906),(.019,.917),(.013,.895),(-.003,.911)] if s>0 else
            [(-.017,.951),(.022,.965),(.042,.944),(.054,.894),(.037,.851),(.020,.857),(-.003,.911)])
    panel(hum,"sheared shoulder cowl",cowl,s*.173,.030,"porcelain",.002)
    if s>0:
        loom(hum,"bare clutch loom",[(.173,.013,.917),(.191,.011,.894),(.197,.007,.871),
             (.187,.005,.847),(.179,.015,.830)],.0034,"rubber")
    rod(hum,"arm tendon",(s*.169,-.006,.893),(s*.190,.018,.753),.0065,"copper")
    bearing(fore,"elbow",elbow,.023,.044)
    rod(fore,"forearm housing",elbow,wrist,.0175,"gunmetal",end=.011)
    p,q=Vector(elbow),Vector(wrist)
    rod(fore,"inspection cuff",p.lerp(q,.15),p.lerp(q,.62),.024,"porcelain",end=.020,n=10)
    box(fore,"palm",wrist,(.034,.040,.039),"iron")
    if s<0:
        y=wrist[1];z=wrist[2]
        # Portable continuity tester with spool, handle and two brass meter probes.
        box(fore,"handheld continuity tester",(s*.157,y-.025,z+.015),(.072,.049,.046),"repair",.005)
        for i in (-1,1):
            rod(fore,"blunt test contact",(s*.157+.016*i,y-.049,z+.018),
                (s*.157+.016*i,y-.085,z+.032),.0036,"copper",n=10)
        lens(fore,"meter pilot",s*.157,y-.051,z+.012,.006)
    for digit in (-1,1):
        a=(wrist[0]+.012*digit,wrist[1]-.004,wrist[2]-.015)
        b=(wrist[0]+.015*digit,wrist[1]-.022,wrist[2]-.041)
        c=(wrist[0]+.009*digit,wrist[1]-.041,wrist[2]-.035)
        rod(fore,"finger link",a,b,.005,"porcelain",n=10)
        rod(fore,"finger pad",b,c,.0045,"gunmetal",n=10)

# The two stencilled digits are mesh outlines so the tiny number stays legible at arm's length.
font=bpy.data.curves.new("enamel mark",type='FONT')
font.body="07";font.size=.017;font.align_x='CENTER';font.align_y='CENTER'
font.resolution_u=3;font.extrude=.00015
label=bpy.data.objects.new("bench designation 07",font)
scene.collection.objects.link(label)
label.location=(.047,-.1114,.931);label.rotation_euler.x=math.pi/2
bpy.context.view_layer.update()
evaluated=label.evaluated_get(bpy.context.evaluated_depsgraph_get())
label_mesh=bpy.data.meshes.new_from_object(evaluated)
label_mesh.transform(label.matrix_world)
label_mesh.materials.clear();label_mesh.materials.append(kit.mat("edge"))
stencil=bpy.data.objects.new("inspection number",label_mesh)
scene.collection.objects.link(stencil);piece(spine,stencil)
bpy.data.objects.remove(label,do_unlink=True)

# Keep unique UV charts per piece and projection direction. Adjacent faces share
# their chart so the baker can find a real panel boundary without painting polygon seams.
axes = ((1,2),(0,2),(0,1))
textured = {"porcelain","repair","iron","gunmetal","copper","rubber","wrap"}
def chart_for(obj, poly):
    axis = max(range(3),key=lambda i:abs(poly.normal[i]))
    positive = poly.normal[axis] >= 0
    return f"{obj.name}/{axis}/{int(positive)}", axis, positive

charts = {}
for joint_name,members in pieces.items():
    for obj in members:
        mesh=obj.data
        material=mesh.materials[0].name.removeprefix('Pip_')
        if material not in textured:
            continue
        for poly in mesh.polygons:
            key,axis,positive=chart_for(obj,poly)
            chart=charts.setdefault(key,dict(mat=material,joint=joint_name,axis=axis,positive=positive,z=poly.center.z,faces=[]))
            u,v=axes[axis]
            chart['faces'].append([[round(mesh.vertices[i].co[u],6),round(mesh.vertices[i].co[v],6)] for i in poly.vertices])
with tempfile.TemporaryDirectory(prefix="pip-finish-") as folder:
    folder=Path(folder)
    (folder/'charts.json').write_text(json.dumps(charts,separators=(',',':')))
    subprocess.run([os.environ.get('PIP_FINISH_PYTHON','python3'),str(HERE/'salvage_finish.py'),str(folder)],check=True)
    layout=json.loads((folder/'layout.json').read_text())
    maps={}
    for suffix in ('Colour','RoughMetal','Normal'):
        image=bpy.data.images.load(str(folder/f'Pip-{suffix}.png'))
        if suffix!='Colour':
            image.colorspace_settings.name='Non-Color'
        image.pack()
        image.filepath=f'//Pip-{suffix}.png'
        maps[suffix]=image
    for name in sorted(textured):
        tree=kit.mat(name).node_tree
        shader=tree.nodes.get("Principled BSDF")
        textures={}
        for level,(suffix,image) in enumerate(maps.items()):
            textures[suffix]=tree.nodes.new("ShaderNodeTexImage")
            textures[suffix].image=image
            textures[suffix].location=(-640,280-level*270)
        tree.nodes.active=textures['Colour']
        tree.links.new(textures['Colour'].outputs['Color'],shader.inputs['Base Color'])
        channels=tree.nodes.new("ShaderNodeSeparateColor")
        channels.location=(-315,10)
        tree.links.new(textures['RoughMetal'].outputs['Color'],channels.inputs['Color'])
        tree.links.new(channels.outputs['Green'],shader.inputs['Roughness'])
        tree.links.new(channels.outputs['Blue'],shader.inputs['Metallic'])
        normal=tree.nodes.new("ShaderNodeNormalMap")
        normal.location=(-315,-250)
        tree.links.new(textures['Normal'].outputs['Color'],normal.inputs['Color'])
        tree.links.new(normal.outputs['Normal'],shader.inputs['Normal'])

# Batch static fasteners and plates into each actual moving member.
for name,(pivot,origin) in pivots.items():
    vertices, faces, slots, indices, uv = [], [], [], [], []
    part_ranges = []
    for obj in pieces[name]:
        mesh = obj.data
        offset = len(vertices)
        part_ranges.append((obj.name,offset,offset+len(mesh.vertices)))
        local = [v.co - origin for v in mesh.vertices]
        if name == "Head":
            # The crushed pan mount sits low on the broken-optic side even after the drive is repaired.
            crooked = Matrix.Rotation(math.radians(8),3,'Y') @ Matrix.Rotation(math.radians(7),3,'X')
            local = [crooked @ v for v in local]
        vertices.extend(local)
        mat = mesh.materials[0]
        if mat not in slots: slots.append(mat)
        for poly in mesh.polygons:
            faces.append(tuple(offset + i for i in poly.vertices))
            indices.append(slots.index(mat))
            key, axis, positive = chart_for(obj,poly)
            tile=layout['charts'].get(key)
            u,v=axes[axis]
            for i in poly.vertices:
                pos=mesh.vertices[i].co
                if tile:
                    coord = tuple((tile[origin]+layout['gutter']+.5+
                        (pos[component]-tile['lower'][k])*tile['density'])/layout['size']
                        for k,(component,origin) in enumerate(((u,'x'),(v,'y'))))
                else:
                    coord = (pos[u],pos[v])
                uv.append(coord)
    merged=bpy.data.meshes.new(name+" casting")
    merged.from_pydata(vertices,[],faces)
    merged.update()
    for m in slots: merged.materials.append(m)
    uvs=merged.uv_layers.new(name="Service finish")
    for entry, coord in zip(uvs.data,uv):entry.uv=coord
    for face,idx in zip(merged.polygons,indices):face.material_index=idx
    obj=bpy.data.objects.new(name+" parts",merged)
    scene.collection.objects.link(obj);obj.parent=pivot
    for part_name,start,end in part_ranges:
        obj.vertex_groups.new(name=part_name).add(list(range(start,end)),1,'REPLACE')
    for src in pieces[name]:
        part_mesh=src.data
        bpy.data.objects.remove(src,do_unlink=True)
        if part_mesh.users==0:
            bpy.data.meshes.remove(part_mesh)

for s,side in [(1,"L"),(-1,"R")]:
    joint("Sole"+side,(s*.138,-.045,.001),"Ankle"+side)

scene.name="Pip"
pivots["Chassis"][0]["purpose"] = "Ward maintenance walker"
pivots["Chassis"][0]["authoring"] = "AnyMachine rigid-part build, Ward source"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            region = area.spaces.active.region_3d
            region.view_location = (0,0,.63)
            region.view_rotation = Vector((-1.8,2.45,-.80)).to_track_quat('-Z','Y')
            region.view_distance = 2.05
            area.spaces.active.shading.color_type='TEXTURE' 
            area.spaces.active.overlay.show_extras = False
bpy.context.view_layer.update()
out=REPO/"unity/AthenHill/Assets/AthenHill/Resources/PipMaintenance.glb"
# Tangents must follow the actual game triangles, including the concave torn edges.
# Keep the editable surface under a non-destructive triangulation modifier.
for component in scene.objects:
    if component.type=='MESH' and any(len(face.vertices)>4 for face in component.data.polygons):
        component.modifiers.new("Game triangles",'TRIANGULATE').min_vertices=5
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_yup=True, export_animations=False, export_tangents=True, export_apply=True, export_extras=True)
for image in bpy.data.images:
    if image.filepath and not image.packed_file:image.pack()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Pip.blend"),compress=True)
print("PIP MODEL",len(pivots),"rigid assemblies",out.stat().st_size,"bytes",flush=True)

# Reopen the actual game resource for the review. This catches UV, channel and
# missing-image problems that a render of the editable material graph can hide.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(out))
pivots={o.name:(o,None) for o in scene.objects if o.type=='EMPTY'}
for pivot,_ in pivots.values():
    pivot.rotation_mode='XYZ'
kit=Build("Pip studio")
def preview(name, camera_at, target, scale, folded=False):
    if folded:
        # Rotations applied in Blender coordinates. Converted to Unity, these act on +X.
        angle={"Hip":-67,"Knee":124,"Ankle":-57,"Shoulder":-14,"Elbow":-52,"Head":20}
        for j,(p,_) in pivots.items():
            p.rotation_euler.x=math.radians(angle.get(j.rstrip("LR"),0))
        bpy.context.view_layer.update()
        elevations=[(o.matrix_world @ v.co).z for o in scene.objects if o.type=='MESH' and o.get("studio") is None for v in o.data.vertices]
        low=min(elevations)
        assert .79 < max(elevations)-low < .89, "Review is not in the mission's folded pose"
        pivots["Chassis"][0].location.z-=low
    bpy.ops.object.camera_add(location=camera_at)
    cam=bpy.context.object
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene.camera=cam
    scene.render.filepath=str(HERE/name)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam,do_unlink=True)

world=bpy.data.worlds.new("Service bay")
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.36,.41,.46,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.42
scene.world=world
bpy.ops.mesh.primitive_plane_add(size=200)
floor=bpy.context.object;floor["studio"]=True
floor.location.z=-.001
floor.data.materials.append(kit.mat("floor"))
kit.mat("floor").node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.052,.071,.073,1)
def softbox(name,pos,target,power,size,color):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=pos
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
softbox("warm key",(-1.7,-2.1,2.7),(0,0,.63),200,1.6,(1,.88,.69))
softbox("cool fill",(1.7,-1.3,1.5),(0,0,.65),92,1.5,(.71,.88,1))
softbox("rim",(.2,1.25,2.10),(0,0,.85),240,1.1,(1,.92,.78))
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=16
scene.cycles.use_denoising=True;scene.render.resolution_percentage=100
scene.render.resolution_x=780;scene.render.resolution_y=900
scene.render.image_settings.file_format='PNG'
# Bring the head round toward the work light and let the hands sit asymmetrically in the portrait.
pivots['Head'][0].rotation_euler.z=math.radians(9)
preview('Pip-standing.png',(2.20,-2.4,1.42),(0,-.015,.61),1.52)
preview('Pip-damage-detail.png',(.64,-1.12,1.23),(.014,-.04,.993),.54)
preview('Pip-folded.png',(1.9,-2.5,1.15),(0,-.015,.45),1.21,True)
