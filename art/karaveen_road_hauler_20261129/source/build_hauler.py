"""Original Road Hauler 02, live Blender authoring entry point.
Metres, Z up, -X nose, -Y driver left. Own source scene only; no Unity writes.
AnyMachine MIT primitive helper is retained with its license; vehicle design is new.
"""
import bpy, math, json, sys, random
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from anymachine_hs import Build
V=Vector
PI=math.pi
S=Build('RH')
COL=None
PARENT=None
MODULES={}
PARTS=[]
R=random.Random(291126)
AXLES=[('F',-2.65),('M',1.90),('R',3.35)]

def world(o):
    # Construction is static: compute exact parent chain without O(parts²) depsgraph flushes.
    return world(o.parent)@o.matrix_parent_inverse@o.matrix_basis if o.parent else o.matrix_basis.copy()

def attach(o,parent):
    m=world(o);pm=world(parent);o.parent=parent;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=pm.inverted()@m

def empty(name,at=(0,0,0),parent=None,**meta):
    o=bpy.data.objects.new('RH_'+name,None);COL.objects.link(o);o.location=at;o.empty_display_size=.12
    if parent:attach(o,parent)
    for k,v in meta.items():o[k]=v
    return o

def module(name,at=(0,0,0),parent=None,**meta):
    global PARENT
    PARENT=empty(name,at,parent or MODULES.get('root'),component_id=name,**meta)
    MODULES[name]=PARENT
    return PARENT

def adopt(o):
    o.name='RH_'+o.name
    for c in list(o.users_collection):c.objects.unlink(o)
    COL.objects.link(o)
    if PARENT:attach(o,PARENT)
    o['component_id']=PARENT.get('component_id','root') if PARENT else 'root'
    o['part_id']=o.name
    if o.type=='MESH':
        uv=o.data.uv_layers.new(name='UVMap') if not o.data.uv_layers else o.data.uv_layers.active
        lower=any(m and '_lower' in m.name for m in o.data.materials)
        zmin=min(v.co.z for v in o.data.vertices);zmax=max(v.co.z for v in o.data.vertices)
        # Planar face projection at 1m per repeat; material grain has real-world scale.
        for p in o.data.polygons:
            k=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=k]
            for li in p.loop_indices:
                co=o.data.vertices[o.data.loops[li].vertex_index].co
                uv.data[li].uv=(co[axes[0]],(co.z-zmin)/max(.001,zmax-zmin)) if lower and k!=2 else (co[axes[0]],co[axes[1]])
        PARTS.append(o)
    return o

def box(n,c,d,mat='steel',bev=.009):
    o=S.box(n,[c[i]-d[i]/2 for i in range(3)],[c[i]+d[i]/2 for i in range(3)],mat,bev=min(bev,min(d)*.3),seg=2)
    o.data.transform(Matrix.Translation(-V(c)));o.location=c
    return adopt(o)

def cyl(n,a,b,r,mat='steel',seg=20,r1=None):
    return adopt(S.cyl(n,a,b,r,seg,mat=mat,r1=r1,bev=min(.004,r*.07)))

def profile(n,pts,y0,y1,mat='ivory',bev=.008):
    return adopt(S.prism(n,(0,0,0),(1,0,0),(0,0,1),pts,-y1,-y0,mat,bev=bev))

def plate(n,pts,mat='steel'):
    me=bpy.data.meshes.new(n);me.from_pydata(pts,[],[tuple(range(len(pts)))]);me.materials.append(S.mat(mat));me.update()
    o=bpy.data.objects.new(n,me);COL.objects.link(o)
    return adopt(o)

def pipe(n,pts,r=.025,mat='steel',seg=12):
    pts=[V(p) for p in pts];vs=[];fs=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized();ex=t.orthogonal().normalized();ey=t.cross(ex)
        vs.extend(p+r*(ex*math.cos(j*2*PI/seg)+ey*math.sin(j*2*PI/seg)) for j in range(seg))
    for i in range(len(pts)-1):
        for j in range(seg):
            a=i*seg+j;b=i*seg+(j+1)%seg;fs.append((a,b,b+seg,a+seg))
    fs.extend([tuple(reversed(range(seg))),tuple((len(pts)-1)*seg+j for j in range(seg))])
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(S.mat(mat));me.update()
    o=bpy.data.objects.new(n,me);COL.objects.link(o)
    return adopt(o)

def lathe(n,c,axis,prof,mat='steel',seg=40):
    o=S.lathe(n,prof,n=seg,mat=mat)
    o.data.transform(V((0,0,1)).rotation_difference(V(axis)).to_matrix().to_4x4())
    o.data.transform(Matrix.Translation(V(c)))
    return adopt(o)

def bolt(n,p,axis=(0,0,1),r=.018):
    p=V(p);a=V(axis)
    cyl(n+'_washer',p-a*.002,p+a*.003,r*1.45,'alloy',12)
    return cyl(n,p+a*.003,p+a*.016,r,'alloy',6)

def frame(n,pts,r=.022,mat='steel',closed=False):
    return pipe(n,pts+[pts[0]] if closed else pts,r,mat)

def label(n,txt,p,size=.10,rotation=(PI/2,0,0),mat='stencil'):
    curve=bpy.data.curves.new(n,'FONT');curve.body=txt;curve.size=size;curve.extrude=.0005;curve.align_x='CENTER';curve.resolution_u=2
    o=bpy.data.objects.new(n,curve);COL.objects.link(o);o.location=p;o.rotation_euler=rotation;curve.materials.append(S.mat(mat))
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.convert(target='MESH')
    return adopt(bpy.context.object)

def worn_edge(n,a,b,inward,normal,width=.025,count=14):
    """Sparse, physical coating losses at an exposed panel edge, rather than global speckles.
    Substrate patches sit1mm proud so glTF rasterization retains them; no painted highlights.
    """
    a,b,inward,normal=V(a),V(b),V(inward).normalized(),V(normal).normalized()
    edge=b-a;direction=edge.normalized()
    for j in range(count):
        if R.random()<.24:continue
        t=(j+R.uniform(.1,.8))/count;p=a+edge*t+normal*.0015
        length=edge.length/count*R.uniform(.32,.90);w=width*R.uniform(.35,1.45)
        pts=[p-direction*length*.5,p+direction*length*.45,p+direction*length*.39+inward*w*.35,
             p+direction*length*.08+inward*w,p-direction*length*.44+inward*w*.58]
        if (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(normal)<0:pts.reverse()
        plate(n+'_substrate',pts,'rust')
        if j%3==0:
            inner=[p+normal*.0007,p+direction*length*.28+normal*.0007,p+direction*length*.12+inward*w*.27+normal*.0007]
            if (inner[1]-inner[0]).cross(inner[2]-inner[0]).dot(normal)<0:inner.reverse()
            plate(n+'_rubbed_metal',inner,'alloy')

def materials():
    colors={'ivory':(.57,.51,.38),'ivory_lower':(.48,.42,.30),'indigo':(.075,.12,.17),'indigo_lower':(.065,.10,.14),'ochre':(.45,.23,.075),'steel':(.09,.105,.11),'alloy':(.35,.37,.35),'rubber':(.027,.033,.035),'seat':(.10,.082,.061),'cargo':(.30,.31,.245),'canvas':(.35,.245,.13),'bluecloth':(.075,.12,.17),'rust':(.19,.08,.035)}
    for name,color in colors.items():
        m=S.mat(name);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.78
        p.inputs['Metallic'].default_value=.7 if name in ['steel','alloy'] else .10 if name in ['ivory','indigo','ochre'] else 0
        m.diffuse_color=(*color,1)
        for kind in ['base','orm','normal']:
            f=ROOT/'export/textures-r2'/f'{name}_{kind}.png'
            if not f.exists():continue
            node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(f),check_existing=True)
            if kind=='base':m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
            elif kind=='normal':
                node.image.colorspace_settings.name='Non-Color';nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.30
                m.node_tree.links.new(node.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],p.inputs['Normal'])
            else:
                node.image.colorspace_settings.name='Non-Color';sep=m.node_tree.nodes.new('ShaderNodeSeparateColor');m.node_tree.links.new(node.outputs['Color'],sep.inputs[0]);m.node_tree.links.new(sep.outputs[1],p.inputs['Roughness']);m.node_tree.links.new(sep.outputs[2],p.inputs['Metallic'])
    for n,c,strength in [('amber',(1,.34,.025),2),('red',(.65,.025,.008),1),('display',(.04,.45,.4),1),('stencil',(.77,.72,.54),0),('black',(.01,.015,.018),0)]:
        m=S.mat(n);p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.5;m.diffuse_color=(*c,1)
        p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=strength
    m=S.mat('glass');m['surface_role']='glazing';p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(.035,.07,.09,1);p.inputs['Roughness'].default_value=.16;p.inputs['Metallic'].default_value=.0;p.inputs['Alpha'].default_value=.40
    m.diffuse_color=(.035,.07,.09,.40)
    if hasattr(m,'surface_render_method'):
        allowed=[i.identifier for i in m.bl_rna.properties['surface_render_method'].enum_items]
        if 'DITHERED' in allowed:m.surface_render_method='DITHERED'
    m.use_backface_culling=False

def chassis():
    module('chassis')
    for y in [-.64,.64]:
        side=1 if y>0 else -1
        box('longitudinal_web',(1.4625,y,1.01),(5.625,.13,.32),'steel')
        box('narrow_front_web',(-2.915,side*.32,1.01),(2.27,.13,.32),'steel')
        for z in [.85,1.17]:
            box('rail_flange',(1.4625,y,z),(5.625,.20,.035),'steel')
            box('front_flange',(-2.915,side*.32,z),(2.27,.20,.035),'steel')
        pipe('tapered_rail_transition',[(-1.78,side*.32,1.01),(-1.35,y,1.01)],.09,'steel')
    for x in [-3.95,-3.1,-2.1,-1.15,0,.85,1.9,2.6,3.35,4.1]:
        narrow=x< -1.75
        box('crossmember',(x,0,1.09),(.13,.80 if narrow else 1.48,.18),'steel')
        for s in [-1,1]:
            y=s*(.34 if narrow else .66)
            profile('crossmember_gusset',[(x-.15,1.18),(x+.18,1.18),(x+.18,.92)],y-.025,y+.025,'alloy')
    box('belly_skid',(.90,0,.68),(5.30,1.24,.045),'alloy')
    box('front_belly_skid',(-2.75,0,.68),(2.0,.72,.045),'alloy')
    for x in [-4.4,4.45]:
        box('impact_beam',(x,0,1.03),(.15,2.55,.23),'steel',.04)
        for y in [-.87,.87]:
            box('bumper_cap',(x,y,1.16),(.24,.65,.10),'ochre')
            lathe('tow_shackle',(x+(-.13 if x<0 else .13),y,.86),(0,1,0),[(.06,-.025),(.105,-.025),(.105,.025),(.06,.025),(.06,-.025)],'alloy',24)
    for s in [-1,1]:
        # Frame repairs are localized to real plate edges and existing crossmembers.
        box('reinforced_sill',(.35,s*.78,1.15),(1.18,.045,.26),'rust')
        for x in [-.15,.85]:
            for z in [1.06,1.23]:bolt('sill_patch_bolt',(x,s*.81,z),(0,s,0))
        for x in [-3.75,4.25]:
            box('marker_housing',(x,s*1.15,1.25),(.30,.08,.10),'black');box('marker',(x,s*1.197,1.25),(.20,.015,.045),'amber')
    # Lateral cassette extraction in the clear inter-axle bay, below exposed cooling.
    for x in [-.93,.03]:box('power_slide',(x,-.10,1.292),(.075,1.40,.07),'alloy')
    module('power_cassette',(-.45,0,1.46),removal_axis='-Y driver left',removal_distance=1.75)
    box('battery_case',(-.45,0,1.48),(1.12,.92,.28),'indigo',.035)
    for x in [-.96,.06]:box('battery_end',(x,0,1.48),(.045,.97,.30),'ivory')
    for y in [-.32,.32]:
        cyl('battery_contact',(-1.03,y,1.5),(-.96,y,1.5),.045,'ochre')
    frame('cassette_extraction_handle',[(-.68,-.48,1.48),(-.68,-.60,1.48),(-.22,-.60,1.48),(-.22,-.48,1.48)],.025,'alloy')

def running_gear():
    global PARENT
    for axle,x in AXLES:
        module('axle_'+axle,(x,0,.68),travel_m=.18)
        cyl('differential_housing',(x,-.43,.68),(x,.43,.68),.10,'steel',24)
        cyl('differential',(x-.18,0,.68),(x+.18,0,.68),.22,'alloy',24)
        for s,side in [(-1,'L'),(1,'R')]:
            key=axle+side
            # Each corner has independent suspension, retained as a meaningful module.
            module('suspension_'+key,(x,s*.84,.68),travel_m=.18)
            cyl('half_shaft',(x,s*.36,.68),(x,s*1.02,.68),.06,'steel',20)
            cyl('hub_carrier',(x,s*.78,.68),(x,s*1.08,.68),.15,'alloy')
            for dx in [-.25,.25]:
                for level,z in [('lower',.68),('upper',.96)]:
                    pipe(level+'_radius_link',[(x+dx,s*.55,z),(x+dx*.4,s*.76,z),(x,s*.93,z)],.032,'steel')
                    cyl('link_bush',(x+dx,s*.50,z),(x+dx,s*.61,z),.055,'rubber')
                # Fixed hangers carry the parallel arm pivots from the chassis rail.
                PARENT=MODULES['axle_'+axle]
                box('suspension_hanger',(x+dx,s*.55,.90),(.10,.13,.55),'steel')
                PARENT=MODULES['suspension_'+key]
            cyl('upright_spindle',(x,s*.93,.64),(x,s*.93,1.02),.065,'alloy')
            # Damper is a telescoping two-part mechanism, not scaled solid geometry.
            module('damper_body_'+key,(x,s*.77,1.29))
            cyl('damper_outer',(x,s*.77,1.29),(x,s*.91,.99),.063,'ochre')
            module('damper_rod_'+key,(x,s*.98,.72))
            cyl('damper_chrome',(x,s*.98,.72),(x,s*.83,1.16),.028,'alloy')
            # Coils are swept wire, nested around damper.
            pts=[]
            for j in range(97):
                t=j/96;a=t*PI*14;pts.append((x+.105*math.cos(a),s*(.98-.21*t)+.105*math.sin(a),.76+.50*t))
            module('coil_'+key,(x,s*.98,.76));pipe('spring_wire',pts,.013,'steel',8)
            module('steer_'+key,(x,s*1.08,.68),steerable=axle=='F')
            module('wheel_'+key,(x,s*1.08,.68),parent=MODULES['steer_'+key],spin_axis='Y',radius=.67)
            lathe('tyre',(x,s*1.08,.68),(0,1,0),[(.435,-.23),(.51,-.23),(.594,-.18),(.615,-.11),(.615,.11),(.594,.18),(.51,.23),(.435,.23),(.435,-.23)],'rubber',56)
            # Broad chevron blocks, with staggered shoulder blocks and real tread gaps.
            for i in range(26):
                a=2*PI*i/26
                for row in [-1,0,1]:
                    aa=a+(row%2)*PI/26
                    o=box('tread_block',(x+.640*math.sin(aa),s*1.08+row*.14,.68+.640*math.cos(aa)),(.115,.14,.075),'rubber',.012)
                    o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion((0,1,0),aa)@Quaternion((0,0,1),(.36 if row<0 else -.36 if row>0 else 0))
            lathe('wheel_rim',(x,s*1.08,.68),(0,s,0),[(.35,.17),(.42,.19),(.435,.22),(.46,.22),(.46,.17),(.35,.12),(.35,.17)],'alloy',40)
            for j in range(10):
                a=2*PI*j/10
                spoke=box('rim_spoke',(x+.31*math.sin(a),s*1.275,.68+.31*math.cos(a)),(.070,.060,.29),'alloy',.012)
                spoke.rotation_euler.y=a
            cyl('wheel_hub',(x,s*1.30,.68),(x,s*1.36,.68),.21,'indigo',24)
            for j in range(10):
                a=2*PI*j/10;bolt('wheel_nut',(x+.28*math.sin(a),s*1.295,.68+.28*math.cos(a)),(0,s,0),.025)
            for j in range(6):
                a=2*PI*j/6;box('hub_lug',(x+.18*math.sin(a),s*1.365,.68+.18*math.cos(a)),(.065,.025,.055),'ochre')
    module('driveline')
    cyl('prop_shaft',(-1.0,0,.78),(3.35,0,.78),.065,'steel',20)
    for x in [-.8,1.9,3.35]:cyl('shaft_coupler',(x-.09,0,.78),(x+.09,0,.78),.10,'alloy',16)
    # Fixed wheel arches stand beyond steering/bump envelopes, not tight tyre shells.
    for axle,x in AXLES:
        module('front_fenders' if axle=='F' else 'rear_fenders_'+axle)
        for s in [-1,1]:
            if axle=='F':
                pts=[(x-.88,1.04),(x-.71,1.53),(x-.43,1.66),(x+.48,1.66),(x+.83,1.42),(x+.91,1.05)]
            else:pts=[(x-.76,1.32),(x-.55,1.55),(x+.55,1.55),(x+.76,1.32)]
            # Open-bottom folded metal arch, hollow in cross section.
            for (a,z),(b,w) in zip(pts,pts[1:]):
                o=box('arch_skin',((a+b)/2,s*1.08,(z+w)/2),(math.hypot(b-a,w-z),.60,.045),'indigo');o.rotation_euler.y=-math.atan2(w-z,b-a)
            if axle=='R':box('mudflap',(x+.79,s*1.09,.95),(.035,.52,.70),'rubber')

def cab():
    global PARENT
    module('cab_tilt',(-4.03,0,1.46),joint_axis='Y',joint_limit_rad=-.85)
    cabroot=PARENT
    # Front wheel boxes are structural cab parts and tilt with it; rear mudguards stay fixed.
    attach(MODULES['front_fenders'],cabroot)
    # Open floor around the wheel boxes, with full-width front and rear foot strips.
    box('cab_floor',(-2.65,0,1.54),(2.82,1.40,.10),'steel')
    box('cab_front_floor',(-3.83,0,1.54),(.46,2.35,.10),'steel')
    box('cab_rear_floor',(-1.49,0,1.54),(.48,2.35,.10),'steel')
    box('roof',(-2.23,0,3.40),(2.15,2.49,.10),'ivory',.035)
    profile('reinforced_visor',[(-3.42,3.30),(-3.32,3.44),(-3.19,3.48),(-3.13,3.38)],-1.28,1.28,'ivory',.012)
    for yy in [-1.20,-.61,.61,1.20]:bolt('visor_fastener',(-3.34,yy,3.405),(-.7,0,.7),.015)
    box('cab_rear',(-1.18,0,2.49),(.09,2.42,1.82),'indigo')
    for s in [-1,1]:
        y=s*1.22
        # Rear quarter panel; door aperture remains real.
        profile('cab_rear_quarter',[(-1.64,1.62),(-1.15,1.62),(-1.15,3.37),(-1.64,3.37)],y-.035,y+.035,'ivory')
        frame('A_pillar',[(-4.16,y,1.72),(-3.78,y,2.28),(-3.14,y,3.35),(-1.22,y,3.35)],.065,'ivory')
        profile('folded_pillar_skin',[(-4.24,1.76),(-4.08,1.80),(-3.09,3.31),(-3.26,3.37)],y-.055,y+.055,'ivory',.006)
        frame('lower_sill',[(-4.16,y,1.72),(-3.28,y,1.57),(-1.20,y,1.57)],.07,'ivory')
        frame('B_pillar',[(-1.65,y,1.62),(-1.65,y,3.35)],.05,'steel')
        # Angled nose cheeks match the sloped glazing silhouette.
        profile('nose_cheek',[(-4.28,1.33),(-3.72,1.43),(-3.30,1.82),(-3.72,2.25),(-4.13,1.78)],y-.065,y+.065,'ivory_lower')
        for x,z in [(-4.10,1.52),(-3.83,1.83),(-3.55,1.64)]:bolt('cheek_fastener',(x,s*1.292,z),(0,s,0))
        # Doors hinge at the front, swing away from the cab; glazing is distinct.
        door=module('door_'+('L' if s<0 else 'R'),(-3.26,y,1.62),parent=cabroot,joint_axis='Z',joint_limit_rad=s*1.18)
        profile('door_skin',[(-3.21,1.65),(-1.72,1.65),(-1.72,3.27),(-2.96,3.27),(-3.21,2.75)],y-.034,y+.034,'indigo')
        # Real hole in the upper skin via separate lower panel and window ring.
        skin=PARTS.pop();bpy.data.objects.remove(skin,do_unlink=True)
        profile('door_lower',[(-3.21,1.65),(-1.72,1.65),(-1.72,2.38),(-3.21,2.38)],y-.034,y+.034,'indigo_lower')
        outer=[(-3.21,2.37),(-1.72,2.37),(-1.72,3.27),(-2.96,3.27)]
        inner=[(-3.09,2.48),(-1.84,2.48),(-1.84,3.15),(-2.89,3.15)]
        for i in range(4):profile('window_surround',[outer[i],outer[(i+1)%4],inner[(i+1)%4],inner[i]],y-.04,y+.04,'ivory',.003)
        profile('door_window',inner,y-.005,y+.005,'glass',0)
        box('door_card',(-2.40,y-s*.057,2.00),(1.25,.035,.53),'seat')
        frame('inside_pull',[(-2.3,y-s*.09,2.20),(-2.1,y-s*.16,2.2),(-1.95,y-s*.09,2.20)],.02,'steel')
        box('door_handle',(-1.94,y+s*.07,2.30),(.26,.07,.055),'alloy')
        for z in [1.88,2.53]:cyl('door_hinge',(-3.25,y, z-.06),(-3.25,y,z+.06),.032,'alloy',16)
        # Deliberately mismatched repair patch and a readable vehicle number.
        profile('door_corner_patch',[(-3.12,1.73),(-2.63,1.73),(-2.67,2.01),(-3.12,2.11)],y+s*.040-.008,y+s*.040+.008,'ochre',.003)
        for x,z in [(-3.05,1.80),(-2.72,1.80),(-3.04,2.01)]:bolt('patch_rivet',(x,y+s*.055,z),(0,s,0),.012)
        worn_edge('door_bottom_wear',(-3.18,y+s*.035,1.67),(-1.75,y+s*.035,1.67),(0,0,1),(0,s,0),.035,19)
        worn_edge('door_latch_wear',(-1.74,y+s*.035,1.73),(-1.74,y+s*.035,2.33),(-1,0,0),(0,s,0),.023,11)
        label('door_id','02',(-2.38,y+s*.043,2.12),.27,(PI/2 if s<0 else PI/2,0,0 if s<0 else PI),'stencil')
        # Mirror mounts live on the fixed A-pillar so opening doors cannot strike them.
        PARENT=cabroot
        worn_edge('cheek_road_chips',(-4.26,s*1.286,1.36),(-3.73,s*1.286,1.45),(0,0,1),(0,s,0),.028,10)
        frame('boarding_grab',[(-1.66,s*1.22,1.84),(-1.66,s*1.33,1.90),(-1.66,s*1.33,2.82),(-1.66,s*1.22,2.88)],.025,'alloy')
        cyl('boarding_grip',(-1.66,s*1.33,2.22),(-1.66,s*1.33,2.56),.032,'rubber',20)
        empty('SOCKET_boarding_grab_'+('L' if s<0 else 'R'),(-1.66,s*1.33,2.40),cabroot,socket_id='boarding_grab')
        frame('mirror_arm',[(-3.25,y,2.95),(-3.52,s*1.47,2.94),(-3.60,s*1.53,2.62)],.025,'steel')
        box('mirror_case',(-3.60,s*1.53,2.58),(.12,.11,.36),'black',.035)
        box('mirror_face',(-3.535,s*1.53,2.58),(.008,.085,.30),'alloy',.015)
    PARENT=cabroot
    # Divided sloping windshield: actual glass surfaces, seals and cabin behind.
    for y0,y1 in [(-1.16,-.04),(.04,1.16)]:
        pts=[(-4.08,y0,1.95),(-4.08,y1,1.95),(-3.16,y1,3.29),(-3.16,y0,3.29)]
        plate('windshield',list(reversed(pts)),'glass');frame('windscreen_seal',pts,.030,'rubber',True)
        frame('wiper',[(-4.10,(y0+y1)/2,1.98),(-3.87,(y0+y1)/2-.15,2.32),(-3.76,(y0+y1)/2+.19,2.47)],.012,'steel')
    frame('windscreen_divider',[(-4.12,0,1.91),(-3.14,0,3.34)],.038,'ivory')
    profile('nose_panel',[(-4.32,1.34),(-4.12,1.97),(-3.68,1.87),(-3.57,1.45)],-1.17,1.17,'ivory_lower')
    box('nose_grille',(-4.30,0,1.49),(.09,.86,.27),'black')
    for y in [-.29,0,.29]:cyl('forward_lens',(-4.356,y,1.49),(-4.377,y,1.49),.065,'alloy',24)
    for s in [-1,1]:
        box('headlamp_housing',(-4.31,s*.87,1.56),(.10,.49,.17),'steel',.025)
        box('headlamp',(-4.367,s*.87,1.58),(.012,.39,.052),'amber',.008)
    # Visible dash, seat and physical driving controls; contact fit happens in Unity.
    box('dashboard',(-3.37,0,2.16),(.40,2.10,.27),'black',.035)
    for y in [-.72,-.30,.15]:box('instrument',(-3.142,y,2.22),(.017,.25,.12),'display')
    for j in range(6):cyl('dash_switch',(-3.15,-.08+j*.09,2.07),(-3.10,-.08+j*.09,2.07),.018,'ochre',12)
    for y in [-.58,.58]:
        box('seat_pedestal',(-2.05,y,1.76),(.46,.46,.34),'steel')
        for yy in [y-.20,y+.20]:box('seat_slide',(-2.10,yy,1.93),(.68,.045,.035),'alloy')
        box('seat_pan',(-2.11,y,1.99),(.63,.57,.12),'seat',.05)
        back=box('seat_back',(-1.77,y,2.33),(.16,.58,.63),'seat',.06);back.rotation_euler.y=-.13
        box('head_rest',(-1.69,y,2.78),(.15,.37,.22),'seat',.04)
        for z in [2.12,2.24,2.36,2.48]:box('seat_seam',(-1.87,y,z),(.009,.45,.009),'ochre',.001)
        frame('seat_belt',[(-1.72,y-.23,2.67),(-2.15,y+.22,2.04),(-1.98,y+.29,1.99)],.026,'rubber')
    cyl('steering_column',(-3.08,-.58,2.07),(-2.65,-.58,2.41),.036,'steel')
    module('steering_wheel',(-2.65,-.58,2.41),parent=cabroot)
    lathe('wheel_rim',(-2.65,-.58,2.41),(.78,0,.62),[(.206,-.018),(.236,-.018),(.246,0),(.236,.018),(.206,.018),(.206,-.018)],'rubber',40)
    for y in [-.17,.17]:pipe('wheel_spoke',[(-2.65,y-.58,2.41),(-2.65,-.58,2.41)],.025,'alloy')
    cyl('wheel_boss',(-2.68,-.58,2.39),(-2.61,-.58,2.44),.065,'black')
    for n,y in [('brake',-.70),('throttle',-.44)]:
        module(n,(-2.95,y,1.57),parent=cabroot)
        pipe('pedal_arm',[(-2.95,y,1.57),(-2.85,y,1.69)],.018,'steel');box('pedal_face',(-2.85,y,1.70),(.19,.12,.035),'rubber')
    for n,at in [('driver_hips',(-2.18,-.58,2.15)),('left_boot',(-2.85,-.70,1.72)),('right_boot',(-2.85,-.44,1.72))]:
        parent=MODULES['brake'] if n=='left_boot' else MODULES['throttle'] if n=='right_boot' else cabroot
        empty('SOCKET_'+n,at,parent,socket_id=n,status='provisional; actual hero wrist/sole calibration pending')
    for n,y in [('left_hand',-.78),('right_hand',-.38)]:
        empty('SOCKET_'+n,(-2.65,y,2.41),MODULES['steering_wheel'],socket_id=n,status='provisional hand frame')
    module('cab_mounts')
    for s in [-1,1]:
        cyl('tilt_hinge',(-4.03,s*.60,1.46),(-4.03,s*.87,1.46),.075,'alloy')
        box('rear_cab_latch',(-1.23,s*.74,1.39),(.25,.20,.18),'ochre')
        for i,(z,x) in enumerate([(.45,-1.24),(.80,-1.30),(1.15,-1.38),(1.48,-1.46)]):
            box('cab_step',(x,s*1.24,z),(.58,.32,.055),'alloy')
            for j in range(7):box('step_grip',(x-.24+j*.08,s*1.24,z+.031),(.025,.29,.012),'steel',.001)
            empty('SOCKET_step_'+('L' if s<0 else 'R')+'_'+str(i),(x,s*1.24,z+.04),MODULES['cab_mounts'],socket_id='physical_step_top')
        frame('step_support',[(-1.10,s*.72,.97),(-1.10,s*1.23,.76),(-1.75,s*1.23,.76),(-1.75,s*.72,1.45)],.035,'steel')
        # Rear-edge stringers carry the new bottom tread back into the upper chassis brackets.
        # Each centreline passes under every tread's rear edge; no free-floating lowest step.
        for y in [1.12,1.34]:
            frame('boarding_stringer',[(-.96,s*y,.417),(-1.02,s*y,.767),(-1.10,s*y,1.117),(-1.18,s*y,1.447)],.028,'steel')
        for y in [1.12,1.34]:
            frame('boarding_chassis_brace',[(-1.18,s*y,1.447),(-1.12,s*.75,1.19),(-.93,s*.66,1.13)],.032,'steel')
        empty('SOCKET_exit_'+('L' if s<0 else 'R'),(-1.85,s*1.95,.0),MODULES['root'],socket_id='safe_exit_candidate',status='native ground/capsule survey pending')

def machinery():
    global PARENT
    module('power_core')
    box('engine_block',(-.64,0,2.02),(.92,1.05,.72),'steel',.06)
    box('engine_head',(-.65,0,2.47),(.94,.93,.17),'alloy',.03)
    for x in [-.94,-.69,-.44]:
        box('cylinder_cover',(x,0,2.60),(.18,.82,.13),'indigo')
        for s in [-1,1]:
            pipe('header_branch',[(x,s*.35,2.53),(x,s*.72,2.36),(x,s*.81,2.04)],.045,'rust')
    for s in [-1,1]:
        pipe('coolant_loop',[(-1.07,s*.64,2.65),(-.96,s*.95,2.62),(-.86,s*.99,1.96),(-.45,s*1.03,1.90),(.22,s*1.03,1.94),(.27,s*.74,2.23)],.07,'alloy')
        for x in [-.63,-.17]:
            cyl('hose_union',(x-.045,s*1.03,1.92),(x+.045,s*1.03,1.92),.083,'ochre')
        box('radiator',(-.25,s*.73,2.38),(.58,.14,.76),'black')
        for j in range(15):box('radiator_fin',(-.51+j*.038,s*.817,2.38),(.014,.028,.68),'alloy',.001)
        cyl('filter_can',(-.90,s*.90,2.56),(-.90,s*.90,3.10),.13,'steel',28)
        for z in [2.59,3.05]:cyl('filter_band',(-.90,s*.90,z-.025),(-.90,s*.90,z+.025),.145,'alloy')
        frame('service_cage',[(-1.04,s*1.13,1.74),(-1.04,s*1.13,3.22),(.31,s*1.13,3.22),(.31,s*1.13,1.74)],.04,'steel')
        module('service_panel_'+('L' if s<0 else 'R'),(.26,s*1.17,2.63),joint_axis='X',removal_axis='outwards')
        # Ragged lower edge leaves cooling interfaces visible; pivots above the engine.
        profile('service_skin',[(-1.05,2.73),(-.73,2.70),(-.54,2.59),(-.24,2.58),(.21,2.76),(.21,3.18),(-1.05,3.18)],s*1.17-.025,s*1.17+.025,'ivory')
        box('patch_panel',(-.20,s*1.205,2.99),(.39,.016,.27),'indigo')
        for x in [-.94,-.1,.15]:bolt('service_fastener',(x,s*1.215,3.10),(0,s,0),.015)
        label('isolation_label','ISOLATE / 02',(-.76,s*1.212,2.80),.065,(PI/2,0,0 if s<0 else PI),'black')
        PARENT=MODULES['power_core']
    for x in [-.98,-.71,-.44]:cyl('engine_mount',(x,-.60,1.65),(x,-.60,1.84),.07,'rubber')

def cargo():
    global PARENT
    module('cargo_deck')
    box('deck', (2.30,0,1.65),(4.10,2.48,.10),'steel')
    for y in [-1.20,1.20]:box('deck_edge',(2.30,y,1.73),(4.15,.10,.17),'indigo')
    for x in [.40,1.12,1.90,2.65,3.35,4.25]:
        box('deck_bearer',(x,0,1.55),(.14,2.45,.10),'steel')
        for y in [-.72,.72]:
            profile('deck_gusset',[(x-.14,1.58),(x+.14,1.58),(x+.14,1.23)],y-.025,y+.025,'rust')
    for j in range(26):box('deck_rib',(.35+j*.155,0,1.714),(.025,2.25,.012),'alloy',.001)
    for s in [-1,1]:
        y=s*1.25
        for x in [.40,1.35,2.40,3.35,4.26]:
            frame('rail_upright',[(x,y,1.72),(x,y,2.13)],.025,'steel')
            box('rail_socket',(x,y,1.80),(.10,.10,.18),'alloy')
        frame('cargo_rail',[(.4,y,2.13),(4.26,y,2.13)],.03,'alloy')
        for x in [.75,1.85,2.9,3.9]:
            lathe('tie_ring',(x,y,1.88),(0,1,0),[(.034,-.012),(.053,-.012),(.053,.012),(.034,.012),(.034,-.012)],'ochre',16)
        # Walk-up ladder supported from the deck crossmember, clear of front/tandem tyres.
        for dx in [-.26,.26]:frame('ladder_stile',[(.78+dx,s*1.40,.47),(.78+dx,s*1.40,1.73),(.78+dx,s*1.27,2.15)],.025,'alloy')
        for z in [.55,.85,1.15,1.45,1.75]:cyl('ladder_rung',(.52,s*1.40,z),(1.04,s*1.40,z),.025,'ochre')
        for x in [.48,1.15,2.3,3.4,4.15]:
            box('deck_marker',(x,s*1.31,1.66),(.14,.016,.045),'amber')
    # Two tied case groups leave actual deck space at their interfaces.
    for i,(x,y,w,l,h) in enumerate([(1.13,-.55,.95,1.25,.91),(1.13,.55,.95,1.25,.91),(2.25,-.52,.9,.95,.70),(2.25,.52,.9,.95,.70)]):
        module('case_'+str(i),(x,y,1.72),removal_axis='+Z',removal_distance=1.2)
        box('cargo_case',(x,y,1.72+h/2),(l,w,h),'cargo',.055)
        box('case_lid',(x,y,1.72+h),(l+.035,w+.035,.095),'ivory',.025)
        for yy in [y-w*.39,y+w*.39]:
            for z in [1.79,1.72+h-.13]:box('case_reinforcement',(x,yy,z),(l+.045,.045,.07),'alloy')
        for xx in [x-l*.38,x+l*.38]:
            for sy in [-1,1]:
                box('case_corner',(xx,y+sy*w/2,1.72+h*.5),(.085,.045,h-.10),'alloy')
                box('case_latch',(xx,y+sy*(w/2+.03),1.72+h-.08),(.10,.04,.16),'steel')
        frame('case_handle',[(x-.15,y-w/2-.04,2.02),(x-.15,y-w/2-.10,2.10),(x+.15,y-w/2-.10,2.10),(x+.15,y-w/2-.04,2.02)],.018,'steel')
        label('case_id','K / %02d'%(i+1),(x,y-w/2-.025,1.85),.085,(PI/2,0,0),'stencil')
    module('tied_load')
    for x,top in [(1.0,3.11),(1.60,3.11),(2.40,2.53)]:
        # Wide straps follow the loaded outline and return to chassis tie rings.
        pts=[(x,-1.23,1.86),(x,-1.04,2.20),(x,-1.00,top-.18),(x,-.94,top),(x,.94,top),(x,1.00,top-.18),(x,1.04,2.20),(x,1.23,1.86)]
        for a,b in zip(pts,pts[1:]):
            a,b=V(a),V(b);d=b-a
            o=box('load_strap',(a+b)/2,(.085,.018,d.length),'ochre',.002);o.rotation_mode='QUATERNION';o.rotation_quaternion=V((0,0,1)).rotation_difference(d.normalized())
        box('ratchet',(x,-1.09,2.25),(.12,.07,.21),'steel')
        frame('ratchet_lever',[(x-.04,-1.14,2.21),(x-.04,-1.20,2.37),(x+.04,-1.20,2.37)],.013,'alloy')
    # Rolled tarps have end spirals and irregular folded outer silhouettes.
    for x,mat in [(1.0,'canvas'),(1.60,'bluecloth')]:
        tarp=cyl('rolled_tarp',(x,-.96,2.89),(x,.96,2.89),.20,mat,40)
        for v in tarp.data.vertices:
            dx=v.co.x-x;dz=v.co.z-2.89;a=math.atan2(dz,dx)
            factor=1+.025*math.sin(v.co.y*13+a*3)+.018*math.sin(v.co.y*27-a*7)
            v.co.x=x+dx*factor;v.co.z=2.89+dz*factor
        for s in [-1,1]:
            pts=[]
            for j in range(129):
                a=j/128*PI*7;r=.025+.17*j/128;pts.append((x+r*math.cos(a),s*.969,2.89+r*math.sin(a)))
            pipe('tarp_spiral',pts,.009,mat,6)
        for y in [-.67,.67]:lathe('tarp_tie',(x,y,2.89),(0,1,0),[(.202,-.025),(.216,-.025),(.216,.025),(.202,.025),(.202,-.025)],'ochre',32)
    # A folded tail of cloth actually drapes from the aft roll onto the shorter cases.
    verts=[];faces=[];nu,nv=12,24
    for layer in [0,1]:
        for i in range(nu+1):
            x=1.77+.83*i/nu
            base=2.49+.49*math.exp(-((x-1.77)/.25)**2)
            for j in range(nv+1):
                y=-.95+1.90*j/nv
                fold=.014*math.sin(y*27+x*13)+.007*math.sin(y*51-x*7)
                verts.append((x,y,base+fold+layer*.003))
    count=(nu+1)*(nv+1)
    for i in range(nu):
        for j in range(nv):
            k=i*(nv+1)+j;face=(k,k+1,k+nv+2,k+nv+1)
            faces.append(tuple(reversed(face)));faces.append(tuple(v+count for v in face))
    me=bpy.data.meshes.new('folded_tarp_tail');me.from_pydata(verts,[],faces);me.materials.append(S.mat('bluecloth'));me.update()
    o=bpy.data.objects.new('folded_tarp_tail',me);COL.objects.link(o);adopt(o)
    # Modular aft tank skid: four keyed sockets and real retention straps.
    module('tank_pallet',(3.57,0,1.72),removal_axis='+Z',removal_distance=1.7)
    for y in [-.75,.75]:box('tank_skid',(3.57,y,1.82),(1.45,.13,.20),'steel')
    for x in [3.0,4.12]:box('tank_crossbearer',(x,0,1.82),(.13,1.80,.20),'alloy')
    # Capsule section with actual rounded shoulder, longitudinal X.
    lathe('tank',(3.57,0,2.48),(1,0,0),[(0,-.71),(.40,-.71),(.56,-.62),(.63,-.48),(.63,.48),(.56,.62),(.40,.71),(0,.71)],'ivory',48)
    for x in [3.12,4.02]:
        lathe('tank_band',(x,0,2.48),(1,0,0),[(.636,-.045),(.657,-.045),(.657,.045),(.636,.045),(.636,-.045)],'indigo',48)
        for y in [-.60,.60]:box('tank_band_foot',(x,y,1.92),(.14,.18,.16),'alloy')
    cyl('tank_filler',(3.63,0,3.03),(3.63,0,3.23),.13,'steel',28)
    cyl('filler_lid',(3.63,0,3.23),(3.63,0,3.28),.17,'alloy',28)
    frame('filler_guard',[(3.35,-.27,3.09),(3.35,-.27,3.34),(3.94,-.27,3.34),(3.94,-.27,3.09)],.022,'steel')
    pipe('tank_drain',[(3.90,-.51,2.20),(3.90,-.72,2.20),(3.90,-.85,2.25)],.038,'alloy')
    cyl('tank_valve',(3.90,-.85,2.25),(3.90,-.93,2.25),.085,'ochre',16)
    for x in [3.0,4.12]:
        for y in [-.75,.75]:bolt('tank_lock',(x,y,1.94),r=.024)
    module('deck_sockets')
    for x in [3.0,4.12]:
        for y in [-.75,.75]:box('keyed_tank_socket',(x,y,1.73),(.19,.19,.10),'ochre')
    module('tailgate',(4.35,0,1.75),joint_axis='Y',joint_limit_rad=1.50)
    box('tailgate_skin',(4.35,0,1.99),(.07,2.36,.47),'indigo_lower')
    for y in [-1.10,0,1.10]:box('tailgate_rib',(4.40,y,1.99),(.055,.07,.46),'alloy')
    label('rear_id','KARAVEEN / 02',(4.395,0,2.01),.13,(PI/2,0,PI/2),'stencil')
    module('rear_lights')
    for y in [-1.04,1.04]:
        box('tail_lamp_housing',(4.49,y,1.25),(.10,.36,.16),'black');box('tail_lamp',(4.548,y,1.27),(.015,.24,.067),'red')

def localized_wear():
    """Portable tiny paint losses at real exposed edges; grouped by moving assembly.
    This is geometric surface detail, not a claim of a unique baked material pass.
    """
    global PARENT
    groups={}
    accepted=('RH_door_lower','RH_roof','RH_nose_cheek','RH_service_skin','RH_nose_panel','RH_tailgate_skin','RH_cargo_case','RH_door_corner_patch')
    for o in list(PARTS):
        if not o.name.startswith(accepted):continue
        xf=world(o)
        for p in o.data.polygons:
            if p.area<.05:continue
            normal=(xf.to_3x3()@p.normal).normalized()
            points=[xf@o.data.vertices[i].co for i in p.vertices]
            center=sum(points,V())/len(points)
            for a,b in zip(points,points[1:]+points[:1]):
                edge=b-a;length=edge.length
                if length<.14:continue
                tangent=edge.normalized();inward=(center-(a+b)/2);inward-=tangent*inward.dot(tangent)
                if inward.length<1e-6:continue
                inward.normalize()
                for j in range(max(1,int(length*9))):
                    t=R.uniform(.03,.97);c=a+edge*t+normal*.0013
                    width=R.uniform(.003,.014);half=R.uniform(.008,.045)
                    v=[c-tangent*half,c-tangent*half*.6+inward*width*.8,c+tangent*half*.65+inward*width,c+tangent*half,c+tangent*half*.2+inward*width*.15]
                    verts,faces,matids=groups.setdefault(o.parent,([],[],[]));start=len(verts);verts.extend(v);faces.append(tuple(start+i for i in range(5)));matids.append(0 if R.random()<.75 else 1)
    for parent,(verts,faces,matids) in groups.items():
        PARENT=parent;me=bpy.data.meshes.new('localized_edge_chips');me.from_pydata(verts,[],faces);me.materials.append(S.mat('alloy'));me.materials.append(S.mat('rust'));me.update()
        for p,mi in zip(me.polygons,matids):p.material_index=mi
        o=bpy.data.objects.new('localized_edge_chips',me);COL.objects.link(o);adopt(o)

def finish():
    bpy.context.view_layer.update()
    for o in PARTS:
        if o.type=='MESH':
            # Flat mechanical facets with smooth round surfaces where intended.
            if any(k in o.name for k in ['tyre','tank','pipe','damper','spring','rolled_tarp']):
                for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    pts=[o.matrix_world@V(c) for o in PARTS for c in o.bound_box]
    mn=[min(v[i] for v in pts) for i in range(3)];mx=[max(v[i] for v in pts) for i in range(3)]
    for o in PARTS:o.data.calc_loop_triangles()
    tyres=[]
    for axle,x in AXLES:
        for side,s in [('L',-1),('R',1)]:
            key=axle+side;hub=V((x,s*1.08,.68));pivot=MODULES['wheel_'+key]
            points=[o.matrix_world@v.co-hub for o in PARTS if o.parent==pivot for v in o.data.vertices]
            radius=max(math.hypot(v.x,v.z) for v in points)
            tyres.append({'key':key,'radius':radius,'hub':list(hub),'radius_definition':'maximum radial surface including tread lugs; WheelCollider circular-contact approximation'})
            pivot['radius']=radius
    manifest={'asset':'Road Hauler 02','revision':'r2','units':'metres','axes':{'forward':'-X','up':'+Z','driver_left':'-Y'},'axles':[{'id':n,'x':x,'radius':max(t['radius'] for t in tyres if t['key'][0]==n),'track':2.16,'steerable':n=='F'} for n,x in AXLES], 'tyres':tyres,'source_meshes':len(PARTS),'source_triangles':sum(len(o.data.loop_triangles) for o in PARTS),'source_bounds':{'min':mn,'max':mx,'size':[b-a for a,b in zip(mn,mx)]},'modules':{k:{'object':o.name,'origin':list(o.matrix_world.translation),'metadata':dict(o.items())} for k,o in MODULES.items()},'status':'authored source; mechanical/export/native checks pending','provenance':'Original authoring from Carl reference; AnyMachine primitive helper MIT (source/ANYMACHINE-LICENSE). No paid generation.'}
    (ROOT/'export/parts.json').write_text(json.dumps(manifest,indent=2))
    bpy.context.scene.render.fps=30;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=181
    bpy.ops.object.select_all(action='DESELECT');MODULES['root'].select_set(True);bpy.context.view_layer.objects.active=MODULES['root']
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
    print('RH_SOURCE',json.dumps({k:manifest[k] for k in ['source_meshes','source_triangles','source_bounds']}),flush=True)

def main():
    global COL,PARENT
    if bpy.data.collections.get('Road Hauler 02'):
        raise RuntimeError('Owned asset exists: reopen clean factory scene before rebuilding; preserve revisions deliberately')
    scene=bpy.data.scenes.new('RH_SOURCE');bpy.context.window.scene=scene
    COL=bpy.data.collections.new('Road Hauler 02');scene.collection.children.link(COL)
    root=module('root');root.name='RH_ROOT';root['asset_id']='karaveen_road_hauler_02';root['reference']='middle row / original Carl image';root['units']='metres'
    materials();chassis();running_gear();cab();machinery();cargo();localized_wear();finish()

if __name__=='__main__':main()
