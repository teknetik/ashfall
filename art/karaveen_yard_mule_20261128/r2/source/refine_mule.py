"""Use in the original Yard Mule scene, at rest. Write a separate editable R2 asset."""
from pathlib import Path
import math
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, geometry

HERE=Path(__file__).resolve().parent
OUT=HERE.parent
R1=OUT.parent
sys.path.insert(0,str(R1/'source'))
from anymachine_hs import Build

V=Vector
TAU=math.tau
COL=bpy.data.collections['Karaveen Yard Mule 20261128']
SC=bpy.context.scene
KIT=Build('YM_Finish')
MAT={}
parent=None
atlas=None

def atlas_material():
    m=bpy.data.materials.new('YM_workshop_enamel_and_trim')
    m.use_nodes=True
    m.diffuse_color=(.46,.34,.23,1)
    tree=m.node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    for channel in ('colour','orm'):
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(OUT/'textures'/f'yard_mule_finish_{channel}.png'))
        if channel=='colour':
            tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        else:
            tex.image.colorspace_settings.name='Non-Color'
            split=tree.nodes.new('ShaderNodeSeparateColor')
            tree.links.new(tex.outputs['Color'],split.inputs[0])
            tree.links.new(split.outputs[1],shader.inputs['Roughness'])
            tree.links.new(split.outputs[2],shader.inputs['Metallic'])
        tex.image.pack()
    return m

def set_parent(id):
    global parent
    parent=bpy.data.objects['YM_'+id]

def delete_parts(prefixes):
    for o in list(COL.all_objects):
        if o.type=='MESH' and o.name.partition('.')[0] in prefixes:
            bpy.data.objects.remove(o,do_unlink=True)

def mapped_uv(polygon,mesh,world,lo,hi,axes,tile,reverse):
    normal=(world.to_3x3().inverted().transposed()@polygon.normal).normalized()
    dominant=max(range(3),key=lambda k:abs(normal[k]))
    ij=axes if axes and dominant not in axes else [(1,2),(0,2),(0,1)][dominant]
    layer=mesh.uv_layers.active.data
    for li in polygon.loop_indices:
        p=world@mesh.vertices[mesh.loops[li].vertex_index].co
        if tile is not None:
            a,b=[(p[j]-lo[j])/max(hi[j]-lo[j],1e-5) for j in ij]
            if tile not in (4,5,7,12):
                width,height=[max(hi[j]-lo[j],1e-5) for j in ij]
                a=.5+(a-.5)*min(1,width/height)
                b=.5+(b-.5)*min(1,height/width)
            if reverse:a=1-a
            layer[li].uv=((tile%4+(.024+.952*a))/4,(3-tile//4+(.024+.952*b))/4)
        else: layer[li].uv=(p[ij[0]]*.84,p[ij[1]]*.84)

def finish(o,material,axes=None,reverse=False):
    # All construction vertices are written in rest-space metres; keep each service pivot intact.
    for col in list(o.users_collection):col.objects.unlink(o)
    COL.objects.link(o)
    o.parent=parent
    o.matrix_parent_inverse=parent.matrix_world.inverted()
    o['component_id']=parent['component_id'];o['part_id']=o.name;o['finish_revision']=2
    me=o.data
    me.materials.clear()
    tile=material if isinstance(material,int) else None
    me.materials.append(atlas if tile is not None else MAT[material])
    if not me.uv_layers:me.uv_layers.new(name='UVMap')
    world=Matrix.Identity(4)
    lo=[min(v.co[j] for v in me.vertices) for j in range(3)]
    hi=[max(v.co[j] for v in me.vertices) for j in range(3)]
    for p in me.polygons:mapped_uv(p,me,world,lo,hi,axes,tile,reverse)
    return o

def restyle(o,tile,axes=None,reverse=False):
    me=o.data
    pts=[o.matrix_world@v.co for v in me.vertices]
    lo=[min(p[j] for p in pts) for j in range(3)]
    hi=[max(p[j] for p in pts) for j in range(3)]
    me.materials.clear();me.materials.append(atlas)
    for p in me.polygons:mapped_uv(p,me,o.matrix_world,lo,hi,axes,tile,reverse)

def mesh(name,verts,faces,mat,bevel=0,axes=None,reverse=False):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    if bevel:
        edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.37]
        bmesh.ops.bevel(bm,geom=edges,offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
    bm.to_mesh(me);bm.free();me.update()
    return finish(bpy.data.objects.new(name,me),mat,axes,reverse)

def box(name,c,sz,mat,bevel=.003):
    return finish(KIT.box(name,[a-b/2 for a,b in zip(c,sz)],[a+b/2 for a,b in zip(c,sz)],'work',bev=bevel,seg=1),mat)

def pin(name,a,b,r,mat,sides=12,tip=None):
    return finish(KIT.cyl(name,a,b,r,sides,mat='work',r1=tip),mat)

def fixing(name,at,axis,r=.012):
    p=V(at);d=V(axis).normalized()
    pin(name+'_seat',p-d*.002,p+d*.002,r*1.35,'steel',12)
    pin(name+'_head',p+d*.002,p+d*.008,r,'alloy',6)

def plate_side(name,outline,y0,y1,mat,side,bevel=.006):
    verts=[(x,y,z) for y in [y0,y1] for x,z in outline]
    n=len(outline)
    faces=[list(range(n)),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,verts,faces,mat,bevel,(0,2),side>0)

def panel_strip(name,rows,depth,mat,axes=None):
    # A thin folded pressing with a back and sealed borders.
    n=len(rows);w=len(rows[0]);shift=V(depth)
    v=[V(p) for row in rows for p in row]
    f=[]
    for i in range(n-1):
        for j in range(w-1):
            k=i*w+j
            f.extend([(k,k+1,k+w+1,k+w),tuple(k2+n*w for k2 in (k,k+w,k+w+1,k+1))])
    edge=list(range(w))+[i*w+w-1 for i in range(1,n)]+list(range(n*w-2,(n-1)*w-1,-1))+[i*w for i in reversed(range(1,n-1))]
    for a,b in zip(edge,edge[1:]+edge[:1]):f.append((a,b,b+n*w,a+n*w))
    return mesh(name,v+[p+shift for p in v],f,mat,.003,axes)

def pipe(name,points,r,mat,sides=12,bend=.042):
    # Radius bends use quadratic corner arcs. Project the previous ring axis onto
    # the new normal plane to avoid flips and twists across bends.
    p=[V(q) for q in points];curve=[p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        d=min(bend,(b-a).length*.4,(c-b).length*.4)
        start=b+(a-b).normalized()*d;end=b+(c-b).normalized()*d
        for k in range(6):
            t=k/5;curve.append(start*(1-t)**2+2*b*t*(1-t)+end*t*t)
    curve.append(p[-1]);verts=[];faces=[];last=None
    for i,pt in enumerate(curve):
        tangent=(curve[min(i+1,len(curve)-1)]-curve[max(0,i-1)]).normalized()
        ex=tangent.orthogonal().normalized() if last is None else (last-tangent*last.dot(tangent)).normalized()
        ey=tangent.cross(ex);last=ex
        verts.extend([pt+r*(ex*math.cos(j*TAU/sides)+ey*math.sin(j*TAU/sides)) for j in range(sides)])
        if i:
            for j in range(sides):
                a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides;faces.append((a,b,b+sides,a+sides))
    faces.extend([tuple(range(sides)),tuple(range(len(verts)-sides,len(verts)))])
    obj=mesh(name,verts,faces,mat)
    for poly in obj.data.polygons:poly.use_smooth=(len(poly.vertices)==4)
    return obj

def fitted_collar(name,a,b,t,length,r,mat):
    v=V(b)-V(a);p=V(a)+v*t;d=v.normalized()*length/2
    return pin(name,p-d,p+d,r,mat,14)

def cab():
    set_parent('operator')
    delete_parts({'rollover_leg','rollover_front_cross','rollover_rear_cross','cage_collar','cage_field_brace','entry_grab','console_skin','console_skin_bolt_washer','console_skin_bolt'})
    profile=[(-.17,1.09),(.01,1.39),(.20,1.56),(.29,1.56),(.29,1.08),(.21,1.015),(-.10,1.015)]
    # The high hoop carries lateral loads. A lower rear hoop protects the seat without roofing the cab.
    foot=(-.45,.78);knee=(-.45,1.015);top=(-.22,2.06)
    hoop=[(foot[0],-.55,foot[1]),(knee[0],-.55,knee[1]),(top[0],-.52,top[1]),(-.22,-.47,2.087),(-.22,.47,2.087),(top[0],.52,top[1]),(knee[0],.55,knee[1]),(foot[0],.55,foot[1])]
    pipe('Front rollover bow',hoop,.032,'steel',16,.077)
    pipe('Seat back hoop',[(.35,-.55,.818),(.35,-.55,1.66),(.30,-.50,1.765),(.30,.50,1.765),(.35,.55,1.66),(.35,.55,.818)],.029,'steel',14,.062)
    for s in (-1,1):
        tag='L' if s<0 else 'R';y=.55*s
        a=(knee[0],y,knee[1]);b=(top[0],.52*s,top[1])
        for t in (.15,.82):fitted_collar('Hoop sleeve '+tag,a,b,t,.062,.039,'alloy')
        pipe('Chassis to seat bolster '+tag,[(-.26,y,.777),(-.18,y,1.045),(.025,y,1.40),(.22,y,1.59),(.348,y,1.59)],.024,'steel')
        pipe('Grab rail '+tag,[(.335,y,1.64),(.272,y,1.68),(.075,y,1.51),(.070,y,1.480),(.081,y,1.444)],.016,'steel')
        plate_side('Pressed cab cheek '+tag,profile,s*.554,s*.58,4 if s<0 else 5,s)
        plate_side('Repaired aft cab pillar '+tag,[(.265,1.025),(.358,1.025),(.374,1.58),(.341,1.66),(.277,1.611)],s*.564,s*.601,6,s)
        for x,z in [(-.098,1.08),(.044,1.37),(.228,1.51),(.212,1.065),(.323,1.59),(.322,1.082)]:
            fixing('Cheek rivet '+tag,(x,s*(.602 if x>.3 else .581),z),(0,s,0),.010)
        box('Pillar hinge '+tag,(.281,s*.601,1.24),(.038,.024,.084),'steel')
        pin('Pillar hinge pin '+tag,(.28,s*.615,1.198),(.28,s*.615,1.282),.008,'alloy')
    pipe('Instrument carrier',[(-.355,.538,1.448),(-.355,.43,1.448),(-.467,.31,1.45),(-.480,.15,1.46)],.021,'steel')
    pipe('Instrument stay',[(-.396,.544,1.263),(-.457,.32,1.417)],.013,'alloy')
    # Two steel rods carry the head pad, kept behind the original back contact.
    for y in (-.235,-.005):
        pin('Head pad support',(.165,y,1.61),(.19,y,1.71),.011,'alloy')
    for s in (-1,1):
        y=-.12+s*.219
        pipe('Seat welt',[(.110,y,1.205),(.101,y,1.26),(.076,y,1.55),(.083,y,1.615)],.008,15)
        pipe('Seat base welt',[(-.294,y,1.16),(-.272,y+s*.012,1.168),(.083,y+s*.009,1.168)],.006,15)
    # Stitched channels are shallow pads fitted to the inclined front of the backrest.
    for i in range(4):
        z=1.263+i*.080
        x=.100-.12*(z-1.4)
        outline=[(x-.013,z-.021),(x+.006,z-.022),(x+.006,z+.030),(x-.008,z+.030),(x-.016,z+.017)]
        plate_side('Upholstery tuck',outline,-.308,.068,15,-1,.007)

def nose():
    set_parent('nose_service')
    delete_parts({'hood_skin','hood_repair_plate','hood_patch_bolt','hood_patch_bolt_washer','sensor_lens','sensor_bolt','light_surround','amber_headlamp','sensor_recess','hood_latch'})
    # Shoulders fold downward as they run toward the leading edge. A separate fascia
    # sits behind the lip, with honest light wells and a segmented pressed lower chin.
    stations=[(-1.688,.501,.553,.984,.948),(-1.515,.495,.597,1.057,.991),(-.84,.471,.604,1.128,1.053),(-.65,.463,.565,1.131,1.077)]
    panel_strip('Bonnet crown',[[(x,-a,z),(x,a,z)] for x,a,b,z,zz in stations],(0,0,-.025),0,(0,1))
    for s in (-1,1):
        tag='L' if s<0 else 'R'
        panel_strip('Folded bonnet shoulder '+tag,[[(x,s*(a-.001),z),(x,s*b,zz)] for x,a,b,z,zz in stations],(0,0,-.024),1)
        outline=[(-1.687,.947),(-1.515,.99),(-1.37,1.00),(-1.415,.901),(-1.51,.804),(-1.632,.812)]
        plate_side('Lamp cheek casting '+tag,outline,s*.536,s*.558,1,s)
        box('Lamp cartridge '+tag,(-1.637,s*.375,.913),(.069,.222,.067),'steel',.012)
        box('Amber lens '+tag,(-1.675,s*.375,.917),(.013,.157,.024),'amber',.004)
        for y in (-.048,0,.048):
            box('Lens moulded rib '+tag,(-1.683,s*.375+y,.917),(.002,.003,.025),'ochre',.0007)
        for x,z in [(-1.63,.872),(-1.496,.925)]: fixing('Cheek screw '+tag,(x,s*.559,z),(0,s,0),.009)
    # Reinforced access lid with clipped corners. Its seam and fasteners follow the bonnet slope.
    def lid_plane(x):return 1.057+(x+1.515)*(.071/.675)
    lid=[(-1.465,-.246),(-1.441,-.274),(-1.026,-.274),(-.984,-.233),(-.984,.205),(-1.009,.233),(-1.432,.233),(-1.465,.199)]
    for name,inset,raise_z,tile in [('Access lid gasket',1.,.0035,'rubber'),('Replaceable bonnet insert',.966,.010,0)]:
        pts=[(-1.225+(x+1.225)*inset,y*inset) for x,y in lid]
        verts=[(x,y,lid_plane(x)+raise_z+offset) for offset in (-.005,0) for x,y in pts]
        n=len(pts);faces=[tuple(range(n)),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        mesh(name,verts,faces,tile,.0015,(0,1))
    for x in (-1.401,-1.036):
        for y in (-.218,.176):
            fixing('Insert stud',(x,y,lid_plane(x)+.009),(-.105,0,1),.009)
    # Two fixed triangular hinge bearings meet the bonnet's pin axis at the
    # inner ends of its moving knuckles; leave running clearance at the joint.
    set_parent('chassis')
    for s in (-1,1):
        plate_side('Bonnet hinge tower',[(-.677,.988),(-.650,1.010),(-.617,.985),(-.464,.770),(-.505,.747),(-.641,.788)],s*.492,s*.511,3,s)
        pin('Hinge bearing',(-.65,s*.504,.99),(-.65,s*.524,.99),.031,'alloy',18)
    set_parent('nose_service')
    set_parent('chassis')
    for side in (-1,1):
        plate_side('Front impact horn',[(-1.649,.657),(-1.56,.662),(-1.402,.606),(-1.39,.538),(-1.49,.521),(-1.642,.590)],side*.266,side*.356,14,side)
    set_parent('nose_service')
    # Back plate is high at the ends so the optical pod has a strong dark frame.
    box('Optics back plate',(-1.606,0,.896),(.052,1.014,.108),3,.012)
    box('Optics rubber gasket',(-1.646,0,.904),(.064,.38,.107),'rubber',.013)
    for y in [-.088,.067]:
        pin('Camera lens bezel',(-1.673,y,.906),(-1.69,y,.906),.044,'alloy',24,tip=.039)
        pin('Camera lens shroud',(-1.691,y,.906),(-1.704,y,.906),.034,'steel',20,tip=.030)
        pin('Smoky optic',(-1.704,y,.906),(-1.708,y,.906),.021,'glass',24)
    panel_strip('Belly lip',[[(-1.662,-.487,.839),(-1.662,.487,.839)],[(-1.615,-.471,.801),(-1.615,.471,.801)]],(.015,0,.006),2)
    for s in (-1,1):
        # A short reveal plus louvers on the upper deck. Slats run across the slope.
        yy=s*.363
        for i in range(4):
            x=-.908+.036*i;z=1.121+(x+.908)*.078
            obj=box('Bonnet cooling louver',(x,yy,z+.007),(.018,.155,.018),14,.003)
        for x in [-1.39,-.715]:
            z=1.057+(x+1.515)*.103 if x<-.84 else 1.13
            fixing('Bonnet quarter turn',(x,s*.446,z+.001),(-.10,0,1),.013)

def treads(key,c,side):
    # Each shoulder cleat has a broad outer heel and a narrower, offset crown.
    # Stations follow the tyre carcass; side faces bed into the rubber.
    verts=[];faces=[]
    def cleat(center,stations,dir):
        start=len(verts)
        for rad,shift,half,offset in stations:
            a=center+offset
            for r,angle in [(rad-.022,a-half),(rad-.022,a+half),(rad,a+half),(rad,a-half)]:
                verts.append(c+V((r*math.sin(angle),dir*shift,r*math.cos(angle))))
        faces.append(tuple(start+j for j in (3,2,1,0)))
        for i in range(len(stations)-1):
            for j in range(4):
                k=start+i*4+j;l=start+i*4+(j+1)%4
                faces.append((k,l,l+4,k+4))
        k=start+(len(stations)-1)*4
        faces.append(tuple(k+j for j in range(4)))
    for i in range(28):
        t=TAU*i/28
        for dir in [-1,1]:
            angle=t+(.066 if dir<0 else 0)
            cleat(angle,[(.427,.043,.073,.055),(.427,.082,.086,.029),(.410,.111,.086,0),(.389,.132,.084,-.005),(.357-(.010 if i%2 else 0),.148,.068,.008)],dir)
        cleat(t,[(.424,-.050,.072,.094),(.430,-.026,.066,.086),(.430,.022,.070,.059),(.425,.050,.058,.028)],1)
    o=mesh(key+'_tread_cartridge',verts,faces,'rubber',.0024)
    # Sweeps identify tyre/tread source meshes by exact corner prefix.
    me=o.data;me.materials.append(atlas)
    uv=me.uv_layers.active.data
    for p in me.polygons:
        radial=p.center-c;radial.y=0
        if p.normal.dot(radial.normalized())<.48:continue
        p.material_index=1
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index].co-c
            a=(math.atan2(v.x,v.z)/TAU)%1
            uv[li].uv=((3+.045+.90*a)/4,(1+.05+.9*(v.y+.15)/.30)/4)

def turned(name,c,side,profile,mat,segments=48):
    # Profile pairs give radius and outward offset. The rotation axis is the wheel axle.
    obj=KIT.lathe(name,profile,n=segments,mat='work')
    xf=V((0,0,1)).rotation_difference(V((0,side,0))).to_matrix().to_4x4()
    obj.data.transform(Matrix.Translation(c)@xf)
    obj=finish(obj,mat)
    return obj

def wheels():
    for key in ('FL','FR','RL','RR'):
        set_parent('wheel_'+key);side=-1 if key[1]=='L' else 1
        c=V((-1.02 if key[0]=='F' else 1.02,.74*side,.43))
        delete_parts({key+'_tread',key+'_hubcap'})
        treads(key,c,side)
        turned(key+'_outer_sidewall_mould',c,side,[(.244,.137),(.253,.151),(.267,.153),(.276,.148),(.300,.145),(.318,.149),(.329,.147),(.333,.142)],'rubber',64)
        for r in [.279,.318]:
            turned(key+'_mould_witness',c,side,[(r-.002,.147),(r-.001,.15),(r+.001,.15),(r+.002,.147)],11,64)
        disk=9 if key=='RL' else 10
        turned(key+'_planetary_housing',c,side,[(.0,.148),(.188,.148),(.194,.154),(.188,.160),(.172,.161),(.159,.169),(.146,.173),(.112,.176),(0,.176)],disk)
        turned(key+'_oil_seal',c,side,[(.119,.173),(.121,.1755),(.124,.1755),(.126,.173)],'steel')
        # Five clamp tabs sit just inside the existing bolted bead ring.
        for i in range(5):
            t=(i+.5)*TAU/5
            lug_at=c+V((.162*math.sin(t),side*.164,.162*math.cos(t)))
            pin(key+'_clamp_boss',lug_at-V((0,side*.005,0)),lug_at+V((0,side*.007,0)),.024,disk,8,tip=.020)
            pin(key+'_clamp_hex',lug_at+V((0,side*.006,0)),lug_at+V((0,side*.013,0)),.012,'steel',6)
        plug=c+V((-.061,side*.175,-.054))
        pin(key+'_oil_fill',plug-V((0,side*.002,0)),plug+V((0,side*.003,0)),.015,'steel',6)
        # Worn balance paint on the cap, arc follows the concentric casting.
        angle=.8 if side<0 else 2.1
        verts=[]
        for i in range(7):
            t=angle+i*.052
            for rad,dy in [(.137,.1748),(.151,.1727)]:
                verts.append(c+V((rad*math.sin(t),side*dy,rad*math.cos(t))))
        faces=[(i,i+1,i+3,i+2) for i in range(0,12,2)]
        arc=mesh(key+'_inspection_paint',verts,faces,'ochre')
        for p in arc.data.polygons:
            if p.normal.y*side<0:p.flip()
        arc.data.update()

def bed():
    set_parent('cargo_bed')
    for o in list(COL.all_objects):
        if o.type=='MESH' and o.name.partition('.')[0]=='bed_side_skin':
            restyle(o,8,(0,2),o.matrix_world.translation.y>0)
    for side in (-1,1):
        s=side;tag='L' if s<0 else 'R'
        # Set back the toolbox from the wheel arch: only the forward bay is enclosed.
        # The near wheel still exposes its tower, wishbones and dampers.
        outline=[(.305,1.055),(.786,1.055),(.738,.975),(.606,.815),(.359,.815),(.305,.863)]
        plate_side('Underslung tool hatch '+tag,outline,s*.628,s*.654,7,s)
        plate_side('Toolbox shadow '+tag,[(.312,1.076),(.796,1.076),(.76,.966),(.62,.790),(.345,.790),(.30,.854)],s*.605,s*.629,3,s)
        for x,z in [(.335,1.018),(.73,1.02),(.373,.852),(.570,.848)]:
            fixing('Tool hatch fastener '+tag,(x,s*.655,z),(0,s,0),.009)
        box('Tool hatch catch '+tag,(.49,s*.663,.846),(.074,.017,.017),'steel')
        for x in [.365,1.335]:
            box('Side rail splice '+tag,(x,s*.722,1.192),(.059,.012,.137),6,.002)
            for z in [1.143,1.238]:
                fixing('Splice rivet '+tag,(x,s*.728,z),(0,s,0),.008)
        for x in [.40,.96,1.55]:
            fitted_collar('Rail socket '+tag,(x-.04,s*.70,1.57),(x+.04,s*.70,1.57),.5,.064,.030,'ochre')
        # Rear stays descend outside the removable cassette. Clevis bolts mark both ends.
        upper=(1.48,s*.600,1.076);lower=(1.61,s*.588,.656)
        pipe('Rear deck stay '+tag,[upper,lower],.031,14,14)
        fitted_collar('Stay sleeve '+tag,upper,lower,.74,.132,.038,10)
        for end in (upper,lower):
            x,y,z=end
            plate_side('Rack clevis '+tag,[(x-.038,z+.029),(x+.039,z+.029),(x+.030,z-.032),(x-.015,z-.043)],s*.601,s*.617,3,s)
            fixing('Rack clevis head '+tag,(x,s*.619,z),(0,s,0),.013)
        # Behind the seats, the cooling return exits the bulkhead and turns under the deck.
        pipe('Coolant return '+tag,[(.305,s*.45,1.47),(.38,s*.51,1.43),(.447,s*.55,1.27),(.542,s*.56,1.14)],.031,'rubber',14)
        for a,b in [((.38,s*.51,1.43),(.447,s*.55,1.27)),((.447,s*.55,1.27),(.542,s*.56,1.14))]:
            fitted_collar('Return clamp '+tag,a,b,.75,.034,.036,'alloy')
    set_parent('tailgate')
    # The latch levers need stiles in the open portion of the gate. Bridge the
    # original skin and upper rail, using the rearward offset of the hinge.
    for sy in (-1,1):
        box('Gate latch stile',(1.706,sy*.52,1.420),(.036,.051,.241),14,.005)
        pin('Gate slide rod',(1.723,sy*.514,1.446),(1.723,sy*.666,1.446),.010,'alloy',10)
        box('Gate rod keeper',(1.707,sy*.662,1.447),(.040,.025,.046),10,.002)
        for z in (1.32,1.503):fixing('Gate stile head',(1.724,sy*.52,z),(1,0,0),.008)
    set_parent('cargo')
    delete_parts({'cargo_webbing'})
    # Flat woven tie-downs follow the case corners. The asymmetric line of each belt
    # continues into its ratchet and the foot at the deck.
    for i,(x,y) in enumerate([(.71,-.32),(1.30,.27)]):
        for dy in [.173 if i==0 else -.175]:
            path=[(x-.272,y+dy-.025,1.147),(x-.275,y+dy,1.49),(x-.266,y+dy,1.59),(x-.248,y+dy,1.620),(x+.244,y+dy+.078,1.620),(x+.265,y+dy+.078,1.59),(x+.275,y+dy+.078,1.151)]
            rows=[[(xx,yy-.021,zz),(xx,yy+.021,zz)] for xx,yy,zz in path]
            strap=panel_strip('Freight webbing',rows,(.001,0,-.002),12)
            box('Belt ratchet bridge',(x-.281,y+dy,1.44),(.022,.061,.080),'steel',.005)
            for d in [-.023,.023]:
                box('Ratchet cheek',(x-.295,y+dy+d,1.44),(.015,.009,.063),'alloy')
            pin('Ratchet drum',(x-.302,y+dy-.03,1.443),(x-.302,y+dy+.03,1.443),.009,'alloy',12)
            box('Strap foot',(x-.27,y+dy-.025,1.153),(.049,.065,.020),'steel')
        # One broad diagonal restraint goes over the visible cage rail, bearing
        # on the round upper edge before descending to the existing tie-down eye.
        sy=-1 if i==0 else 1
        anchor=.47 if i==0 else 1.44
        direction=1 if i==0 else -1
        travel=[(.0,.739,1.172),(.055,.743,1.342),(.14,.742,1.560),(.15,.737,1.586),(.165,.709,1.604),(.176,abs(y)+.288,1.624),(.297,abs(y)-.280,1.624),(.300,abs(y)-.300,1.60),(.308,abs(y)-.318,1.150)]
        path=[(anchor+direction*dx,sy*yy,zz) for dx,yy,zz in travel]
        belt=panel_strip('Diagonal deck lashing', [[(xx-.024,yy,zz),(xx+.024,yy,zz)] for xx,yy,zz in path],(0,-sy*.003,-.001),12)
        # A real open roller buckle, proud of the exposed web.
        bx=anchor+direction*.050;by=sy*.750
        for a in (-.030,.030):
            pipe('Web buckle cheek',[(bx+a-.012*direction,by,1.292),(bx+a+.012*direction,by,1.350)],.006,'alloy',8,.008)
        for zz,dx in [(1.293,-.012),(1.349,.012)]:
            pin('Web buckle roller',(bx-.034+dx*direction,by,zz),(bx+.034+dx*direction,by,zz),.007,'alloy',10)
        # Formed corner shoes wrap both exposed faces and overlap the lid seam.
        for sx in (-1,1):
            for sy in (-1,1):
                cx=x+sx*.247;cy=y+sy*.283
                box('Case corner vertical',(cx-sx*.021,cy,1.374),(.053,.020,.316),14,.005)
                box('Case corner return',(cx,cy-sy*.026,1.374),(.019,.063,.316),14,.004)
                for zz in (1.205,1.535):
                    box('Case shoe flange',(cx-sx*.030,cy+sy*.004,zz),(.091,.030,.056),10,.005)
                    box('Case shoe return',(cx+sx*.003,cy-sy*.030,zz),(.024,.085,.056),10,.004)
                fixing('Case shoe rivet',(cx-sx*.045,cy+sy*.019,1.535),(0,sy,0),.007)
        for sy in (-1,1):
            cy=y+sy*.292
            box('Grip backplate',(x,cy,1.421),(.205,.014,.094),3,.008)
            pipe('Folding carry handle',[(x-.081,cy,1.446),(x-.081,cy+sy*.019,1.400),(x+.081,cy+sy*.019,1.400),(x+.081,cy,1.446)],.009,'alloy',10,.014)
            for offset in (-.179,.179):
                box('Case overcentre hook',(x+offset,cy,1.550),(.041,.031,.083),14,.004)
                box('Case clasp lever',(x+offset,cy+sy*.015,1.530),(.030,.012,.046),10,.003)
        for yy in [y-.281,y+.281]:
            for xx in [x-.155,x+.155]:
                box('Case pressed rib',(xx,yy,1.365),(.028,.012,.27),13)
        for xx in [x-.249,x+.249]:
            box('Case lid seal',(xx,y,1.559),(.013,.552,.012),'rubber')
    for o in list(COL.all_objects):
        if o.type!='MESH':continue
        base=o.name.partition('.')[0]
        if base in ('case_0','case_1'):restyle(o,13)
        if base in ('case_lid','side_sill_-1','side_sill_1','nose_cheek','deck','tailgate_skin'):restyle(o,3)
        if base=='frame_repair':restyle(o,6,(0,2))
        if base in ('impact_bar','pack_guide','side_console','rollover_leg','cage_foot','steering_column','instrument_pod','seat_pedestal','rear_lamp_housing'):restyle(o,14)
        if base in ('Front rollover bow','Seat back hoop','bed_toprail','bed_upright','step_-1','step_1'):restyle(o,14)
        if base=='hood_hinge_leaf':restyle(o,3)
        if base=='tailgate_latch':restyle(o,9)
        if base in ('seat_back','head_rest','seat_cushion'):restyle(o,15)

def cushion(name,sections,material):
    # Horizontal contours through the foam. Flat contact areas blend into rolled edges.
    contours=[]
    for z,cx,cy,length,width in sections:
        hx,hy=length/2,width/2
        r=min(hx,hy)*.74
        contour=[]
        for sx,sy,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
            for j in range(5):
                a=math.radians(start+j*22.5)
                contour.append((cx+sx*(hx-r)+r*math.cos(a),cy+sy*(hy-r)+r*math.sin(a),z))
        contours.append(contour)
    w=len(contours[0]);verts=[v for row in contours for v in row]
    faces=[tuple(reversed(range(w))),tuple(range(len(verts)-w,len(verts)))]
    for i in range(len(contours)-1):
        for j in range(w):
            a=i*w+j;b=i*w+(j+1)%w;faces.append((a,b,b+w,a+w))
    o=mesh(name,verts,faces,material)
    for poly in o.data.polygons:poly.use_smooth=len(poly.vertices)==4
    return o

def upholstery():
    set_parent('operator')
    delete_parts({'seat_back','seat_cushion','head_rest','cushion_stitch','seat_repair_tape'})
    y=-.12
    cushion('Bench cushion',[ (1.087,-.093,y,.375,.425),(1.097,-.103,y,.433,.48),(1.123,-.110,y,.456,.493),(1.155,-.105,y,.443,.489),(1.177,-.096,y,.406,.464),(1.185,-.086,y,.351,.419)],15)
    cushion('High back squab',[(1.173,.176,y,.076,.352),(1.205,.171,y,.115,.441),(1.272,.163,y,.120,.489),(1.453,.15,y,.119,.481),(1.555,.138,y,.119,.452),(1.606,.138,y,.118,.384),(1.643,.144,y,.093,.332),(1.65,.144,y,.072,.296)],15)
    cushion('Seat head pad',[(1.657,.184,y,.086,.241),(1.670,.185,y,.120,.290),(1.690,.186,y,.134,.317),(1.759,.197,y,.131,.317),(1.783,.198,y,.123,.303),(1.799,.198,y,.099,.26)],15)
    for s in (-1,1):
        cy=y+s*.190
        cushion('Ribbed back side roll',[(1.208,.139,cy,.042,.034),(1.227,.119,cy,.065,.051),(1.289,.107,cy,.075,.061),(1.476,.092,cy,.066,.057),(1.552,.089,cy-s*.012,.060,.048),(1.584,.099,cy-s*.023,.032,.028)],15)
    # Protected black cable, hinge and monitor post firmly fastened to the footwell.
    box('Display pedestal foot',(-.46,.19,.776),(.14,.12,.038),3)
    pipe('Adjustable display mast',[(-.466,.19,.786),(-.448,.19,.895),(-.455,.19,1.332),(-.486,.19,1.399)],.024,14,16,.03)
    pin('Display tilt pin',(-.489,.133,1.386),(-.489,.249,1.386),.026,'alloy',16)
    box('Monitor tilt foot',(-.49,.19,1.393),(.054,.081,.064),3,.006)
    for z in [1.427,1.462,1.497,1.532]:
        box('Monitor heatsink',(-.544,.18,z),(.014,.214,.011),14,.003)
    pipe('Instrument loom',[(-.531,.257,1.414),(-.528,.273,1.358),(-.484,.25,1.292),(-.468,.202,1.267),(-.454,.200,.907)],.008,'rubber',8,.025)
    for x in (-.505,-.419):
        fixing('Mast foot bolt',(x,.19,.795),(0,0,1),.009)

def lcd():
    obj=bpy.data.objects['instrument_screen']
    m=bpy.data.materials.new('YM_cab_LCD');m.use_nodes=True
    tree=m.node_tree;bsdf=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    pixel=tree.nodes.new('ShaderNodeTexImage')
    pixel.image=bpy.data.images.load(str(OUT/'textures/yard_mule_display.png'));pixel.image.pack()
    for label in ('Base Color','Emission Color'):tree.links.new(pixel.outputs['Color'],bsdf.inputs[label])
    bsdf.inputs['Emission Strength'].default_value=.60;bsdf.inputs['Roughness'].default_value=.34
    m.diffuse_color=(.05,.087,.072,1)
    me=obj.data
    me.materials.clear();me.materials.append(MAT['steel']);me.materials.append(m)
    points=[obj.matrix_world@v.co for v in me.vertices]
    lo=[min(p[a] for p in points) for a in (1,2)];hi=[max(p[a] for p in points) for a in (1,2)]
    for face in me.polygons:
        if (obj.matrix_world.to_3x3()@face.normal).x<.98:continue
        face.material_index=1
        for li in face.loop_indices:
            p=points[me.loops[li].vertex_index];me.uv_layers.active.data[li].uv=((p.y-lo[0])/(hi[0]-lo[0]),(p.z-lo[1])/(hi[1]-lo[1]))

def clean_asset_scene():
    # R1 was saved with temporary import/export scenes and workshop stands. The source
    # copy needs one authoring scene; keep its lighting and the entire live rig.
    for scene in list(bpy.data.scenes):
        if scene!=SC:bpy.data.scenes.remove(scene)
    for o in list(SC.objects):
        if o.name in ('Cube','Light','Camera') or o.name.startswith('YM_REVIEW_stand_'):
            bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)

def run():
    global atlas
    SC.frame_set(1);bpy.context.view_layer.update()
    assert bpy.data.objects['YM_ROOT']['revision']=='r1'
    clean_asset_scene()
    for o in COL.all_objects:
        if o.type=='MESH':
            for m in o.data.materials:
                MAT.setdefault(m.name.split('.')[0].removeprefix('YM_'),m)
    glass=bpy.data.materials.new('YM_smoked_optics');glass.use_nodes=True
    optics=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    optics.inputs['Base Color'].default_value=(.017,.041,.041,1)
    optics.inputs['Metallic'].default_value=.53;optics.inputs['Roughness'].default_value=.15
    glass.diffuse_color=(.017,.041,.041,1);MAT['glass']=glass
    atlas=atlas_material()
    cab();nose();wheels();bed();upholstery();lcd()
    bpy.context.view_layer.update()
    # Give each new editable part its own useful origin without disturbing the
    # inherited mechanical parent or its motion.
    for o in COL.all_objects:
        if o.type=='MESH' and o.get('finish_revision')==2:
            center=sum((V(corner) for corner in o.bound_box),V())/8
            o.data.transform(Matrix.Translation(-center))
            o.matrix_basis=o.matrix_basis@Matrix.Translation(center)
    bpy.context.view_layer.update()
    root=bpy.data.objects['YM_ROOT'];root['revision']='r2'
    # Store the original top vehicle as a packed Image Editor reference, outside the GLB.
    source=R1.parent/'karaveen_vehicle_concepts_20261128/karaveen-goods-transport-v1.png'
    ref=bpy.data.images.load(str(source));ref.name='Original concept - 01 Yard Mule (top vehicle)';ref.pack();ref.use_fake_user=True
    for o in list(bpy.context.selected_objects):o.select_set(False)
    root.select_set(True);bpy.context.view_layer.objects.active=root
    # Workbench texture mode in the editable file should pick albedo, including the
    # panel atlas, rather than whichever packed utility map was authored last.
    for mat in {m for o in COL.all_objects if o.type=='MESH' for m in o.data.materials}:
        bsdf=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bsdf:continue
        links=bsdf.inputs['Base Color'].links
        if links and links[0].from_node.type=='TEX_IMAGE':
            mat.node_tree.nodes.active=links[0].from_node
    SC.frame_set(1)
    bpy.data.orphans_purge(do_recursive=True)
    print('R2 assembled:',len(COL.all_objects),'source objects')

if __name__=='__main__':run()
