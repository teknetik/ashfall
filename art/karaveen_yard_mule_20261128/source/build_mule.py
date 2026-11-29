"""Karaveen Yard Mule: original modular vehicle built with AnyMachine's licensed geometry kit.
Run inside the isolated live Blender MCP instance. No scene reset; replaces only our owned collection.
Source retains real separate parts. Export retains meaningful component hierarchy and baked mechanism actions.
Axes: -X forward, -Y driver's left, +Z up, metres. See ../PARTS.md.
"""
import bpy, math, json, sys, random
from pathlib import Path
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
from anymachine_hs import Build
V=Vector
pi=math.pi
R=random.Random(281126)
OWN='Karaveen Yard Mule 20261128'
S=Build('YM')
COL=None
PARENT=None
MODULES={}
PARTS=[]

def empty(name,pos=(0,0,0),parent=None,**meta):
    o=bpy.data.objects.new(name,None);COL.objects.link(o)
    o.location=pos;o.empty_display_size=.09
    if parent:
        bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=parent;o.matrix_world=m
    for k,v in meta.items():o[k]=v
    return o

def module(name,pos=(0,0,0),parent=None,**meta):
    global PARENT
    PARENT=empty('YM_'+name,pos,parent or MODULES.get('root'),component_id=name,**meta)
    MODULES[name]=PARENT
    return PARENT

def adopt(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    COL.objects.link(o)
    if PARENT:
        bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=PARENT;o.matrix_world=m
    o['component_id']=PARENT.get('component_id','chassis') if PARENT else 'chassis'
    o['part_id']=o.name
    PARTS.append(o)
    return o

def box(n,c,d,mat='steel',b=.008):
    o=S.box(n,[c[i]-d[i]/2 for i in range(3)],[c[i]+d[i]/2 for i in range(3)],mat,bev=min(b,min(d)*.35),seg=2)
    o.data.transform(Matrix.Translation(-V(c)));o.location=c
    return adopt(o)
def cyl(n,a,b,r,mat='steel',nseg=16,r1=None):
    return adopt(S.cyl(n,a,b,r,nseg,mat=mat,r1=r1,bev=min(r*.08,.005)))
def prism(n,outline,mat='ivory',y0=-.56,y1=.56):
    # X/Z profile, extrusion in -Y. Reversing thickness endpoints keeps outward orientation.
    return adopt(S.prism(n,(0,0,0),(1,0,0),(0,0,1),outline,-y1,-y0,mat,bev=.008))
def lathe(n,at,axis,profile,mat='steel',segments=32):
    o=S.lathe(n,profile,n=segments,mat=mat,cap_bot=False,cap_top=False)
    rot=V((0,0,1)).rotation_difference(V(axis))
    o.data.transform(rot.to_matrix().to_4x4());o.data.transform(Matrix.Translation(V(at)))
    return adopt(o)
def pipe(n,pts,r=.018,mat='steel',sides=10):
    # Parallel-ish transported ring sweep, explicit mesh for portable glTF geometry.
    pts=[V(p) for p in pts];verts=[];faces=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        ex=t.orthogonal().normalized();ey=t.cross(ex)
        verts += [p+r*(ex*math.cos(2*pi*j/sides)+ey*math.sin(2*pi*j/sides)) for j in range(sides)]
    for i in range(len(pts)-1):
        for j in range(sides):
            k=i*sides+j;l=i*sides+(j+1)%sides
            faces.append((k,l,l+sides,k+sides))
    faces += [tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))]
    me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.materials.append(S.mat(mat));me.update()
    o=bpy.data.objects.new(n,me);bpy.context.scene.collection.objects.link(o)
    return adopt(o)
def bolt(n,p,axis=(0,0,1),r=.014,mat='alloy'):
    p=V(p);a=V(axis)
    cyl(n+'_washer',p-a*.001,p+a*.003,r*1.3,mat,12)
    return cyl(n,p,p+a*.012,r,mat,6)
def band(n,a,b,r=.037):
    return cyl(n,a,b,r,'ochre',12)
def hoop(n,at,axis,Rr,rr=.015):
    profile=[(Rr+rr*math.cos(2*pi*i/8),rr*math.sin(2*pi*i/8)) for i in range(9)]
    return lathe(n,at,axis,profile,'rubber',32)

def materials():
    for name in ('ivory','indigo','ochre','steel','alloy','rubber','seat','cargo'):
        m=S.mat(name);nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        base=nt.nodes.new('ShaderNodeTexImage');base.image=bpy.data.images.load(str(ROOT/'export/textures'/f'{name}_base.png'),check_existing=True)
        nt.links.new(base.outputs['Color'],p.inputs['Base Color'])
        orm=nt.nodes.new('ShaderNodeTexImage');orm.image=bpy.data.images.load(str(ROOT/'export/textures'/f'{name}_orm.png'),check_existing=True);orm.image.colorspace_settings.name='Non-Color'
        sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(orm.outputs['Color'],sep.inputs[0])
        nt.links.new(sep.outputs[1],p.inputs['Roughness']);nt.links.new(sep.outputs[2],p.inputs['Metallic'])
        norm=nt.nodes.new('ShaderNodeTexImage');norm.image=bpy.data.images.load(str(ROOT/'export/textures'/f'{name}_normal.png'),check_existing=True);norm.image.colorspace_settings.name='Non-Color'
        nm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(norm.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],p.inputs['Normal'])
        m.diffuse_color=(*{'ivory':(.55,.49,.36),'indigo':(.09,.13,.15),'ochre':(.34,.17,.04),'steel':(.08,.08,.07),'alloy':(.32,.32,.26),'rubber':(.025,.028,.024),'seat':(.07,.055,.035),'cargo':(.14,.16,.09)}[name],1)
    for name,color,strength in [('amber',(.9,.29,.025),2.5),('display',(.09,.45,.39),1.2),('red',(.45,.018,.007),1.2)]:
        m=S.mat(name);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(*color,1);p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=strength;p.inputs['Roughness'].default_value=.3

def make_chassis():
    module('chassis')
    for y in [-.31,.31]:
        box('rail_'+str(y),(0,y,.54),(2.9,.115,.17))
    for x in [-1.28,-.72,0,.54,1.35]:box('crossmember_'+str(x),(x,0,.57),(.10,.80 if x<-.7 else 1.12,.11))
    box('belly_skid',(.13,0,.405),(2.5,.9,.032),'alloy')
    box('operator_floor',(-.16,0,.745),(.88,1.19,.045),'steel')
    for side in [-1,1]:
        y=side*.62
        box('side_sill_'+str(side),(-.05,y,.69),(1.0,.065,.14),'indigo')
        for x in [-.45,.3]:
            prism('sill_gusset',[(x-.08,.63),(x+.08,.63),(x+.08,.86)],'alloy',y-.018,y+.018)
        box('step_'+str(side),(-.22,side*.76,.57),(.5,.25,.045),'alloy')
        for i in range(8):box('step_grip',(-.43+i*.06,side*.76,.596),(.018,.22,.008),'steel',.001)
    for x in [-1.64,1.67]:
        box('impact_bar',(x,0,.61 if x>0 else .65),(.10,1.30,.10 if x>0 else .12),'steel',.025)
        for y in [-.43,.43]:
            # Ring tow eyes have genuine holes, not painted circles.
            lathe('tow_eye',(x+(-.07 if x<0 else .07),y,.59),(0,1,0),[(.035,-.015),(.07,-.015),(.07,.015),(.035,.015),(.035,-.015)],'ochre',20)
    # A visibly bolted field reinforcement on the driver's side.
    box('frame_repair',(.05,-.664,.72),(.42,.024,.17),'ochre',.004)
    for x in [-.10,.19]:
        for z in [.675,.765]:bolt('frame_patch_bolt',(x,-.677,z),(0,-1,0),.013)
    # Rear extraction avoids the wheels/cage that obstruct the generated lateral drawer.
    for y in [-.55,.55]:
        box('pack_runner',(1.02,y,.68),(1.30,.045,.045),'alloy')
        box('pack_guide',(1.02,y,.775),(1.30,.025,.11),'steel')
    box('pack_backstop',(.38,0,.79),(.035,1.08,.20),'steel')
    for y in [-.30,.30]:
        cyl('pack_socket',(.40,y,.80),(.36,y,.80),.035,'alloy',16)

def make_nose():
    module('controller')
    box('electronics_shelf',(-1.12,0,.78),(.81,.82,.045),'alloy')
    box('inverter',(-.99,.19,.885),(.43,.35,.16),'alloy',.025)
    for i in range(10):box('inverter_fin',(-1.18+i*.04,.19,.984),(.015,.33,.04),'steel',.002)
    box('fuse_box',(-1.24,-.28,.865),(.27,.23,.10),'indigo')
    for i in range(5):box('fuse',(-1.33+i*.045,-.29,.93),(.026,.06,.035),'ochre',.003)
    box('cooler',(-.83,-.11,.87),(.13,.35,.16),'steel')
    for i in range(8):box('cooler_fin',(-.90,-.255+i*.04,.885),(.018,.014,.14),'alloy',.001)
    pipe('coolant_feed',[(-.83,.03,.88),(-.75,.07,.88),(-.72,.3,.84),(-.57,.46,.77),(.23,.48,.75),(.29,.41,.85)],.018,'rubber')
    pipe('power_bus',[(-1.22,-.22,.91),(-1.02,-.20,.91),(-.90,-.36,.86),(-.54,-.42,.77),(.45,-.42,.74)],.013,'ochre')
    # Fixed side cheek skins stay below the service hood.
    for side in [-1,1]:
        yy=side*.40
        prism('nose_cheek', [(-1.63,.75),(-.64,.75),(-.62,.93),(-1.38,.94)],'indigo',yy-.025,yy+.025)
    hood=module('nose_service',(-.65,0,.99),removal_axis='hinge Y',joint_min=0.0,joint_max=1.45)
    prism('hood_skin',[(-1.66,.91),(-1.50,1.045),(-.65,1.13),(-.65,1.09),(-1.48,1.005),(-1.62,.88)],'ivory',-.61,.61)
    # Original asymmetric patch plate on a flat facet.
    patch=box('hood_repair_plate',(-1.02,-.29,1.117),(.47,.29,.013),'ochre',.004)
    patch.rotation_euler.y=-.10
    for x in [-1.20,-.84]:
        for y in [-.39,-.19]:bolt('hood_patch_bolt',(x,y,1.116+(x+1.02)*.10),r=.012)
    for y in [-.59,.59]:
        cyl('hood_hinge_pin',(-.65,y-.06,.99),(-.65,y+.06,.99),.023,'alloy',16)
        box('hood_hinge_leaf',(-.71,y,1.04),(.13,.07,.025),'steel')
    for y in [-.43,.43]:
        box('light_surround',(-1.635,y,.92),(.07,.25,.105),'steel',.025)
        box('amber_headlamp',(-1.675,y,.93),(.018,.18,.033),'amber',.008)
        box('hood_latch',(-1.50,y,1.055),(.11,.038,.025),'steel')
    box('sensor_recess',(-1.675,0,.925),(.065,.31,.13),'steel',.018)
    cyl('sensor_lens',(-1.711,0,.937),(-1.72,0,.937),.036,'display',24)
    for y in [-.105,.105]:cyl('sensor_bolt',(-1.71,y,.937),(-1.72,y,.937),.009,'alloy',8)
    return hood

def make_power():
    module('power_cassette',(.75,0,.80),removal_axis='+X rearwards',removal_distance=1.4)
    box('power_shell',(.75,.01,.80),(.61,1.03,.18),'indigo',.025)
    for x in [.47,1.03]:
        box('pack_edge',(x,.01,.80),(.045,1.05,.185),'alloy')
    for y in [-.40,-.15,.10,.35]:box('pack_rib',(.75,y,.899),(.56,.035,.02),'steel')
    box('pack_front',(1.08,0,.80),(.04,1.03,.19),'ivory')
    pipe('pack_handle',[(1.11,-.22,.78),(1.19,-.22,.78),(1.19,.22,.78),(1.11,.22,.78)],.018,'steel')
    box('pack_latch',(1.115,0,.85),(.018,.10,.05),'ochre')
    for y in [-.30,.30]:cyl('pack_contact',(.445,y,.80),(.41,y,.80),.022,'ochre',12)
    for y in [-.45,.45]:
        for z in [.75,.85]:bolt('pack_face_bolt',(1.11,y,z),(1,0,0),.011)

def make_operator():
    global PARENT
    module('operator')
    box('seat_pedestal',(.04,-.12,.89),(.37,.42,.24),'steel')
    for y in [-.28,.08]:box('seat_slide',(-.10,y,1.035),(.53,.035,.035),'alloy')
    box('seat_pan',(-.09,-.12,1.075),(.48,.53,.075),'steel',.03)
    box('seat_cushion',(-.10,-.12,1.135),(.45,.49,.10),'seat',.045)
    back=box('seat_back',(.16,-.12,1.40),(.12,.49,.49),'seat',.05);back.rotation_euler.y=-.12
    box('head_rest',(.19,-.12,1.73),(.13,.32,.15),'seat',.045)
    for yy in [-.33,.09]:
        for z in [1.21,1.35,1.49,1.63]:box('cushion_stitch',(.087,yy,z),(.006,.035,.004),'ochre',.001)
    box('seat_repair_tape',(-.11,-.12,1.188),(.36,.065,.006),'indigo',.001)
    # Rollover hoop and tie braces land on supported floor rails.
    for side in [-1,1]:
        yy=side*.55
        pipe('rollover_leg',[(-.45,yy,.78),(-.45,yy,1.02),(-.48,yy,1.91),(-.42,yy,2.055),(-.33,yy,2.085),(.22,yy,2.085),(.34,yy,1.99),(.35,yy,.83)],.032,'steel',12)
        for x,z in [(-.45,1.11),(-.48,1.90),(.35,1.25)]:
            cyl('cage_collar',(x,yy,z-.04),(x,yy,z+.04),.039,'alloy',12)
        box('cage_foot',(.35,yy,.815),(.16,.12,.035),'alloy')
        for x in [.30,.40]:bolt('cage_mount',(x,yy,.84),r=.012)
        pipe('entry_grab',[(.30,yy,1.47),(.08,yy,1.47),(-.06,yy,1.35)],.022,'steel')
    pipe('rollover_front_cross',[(-.33,-.55,2.085),(-.33,.55,2.085)],.032,'steel',12)
    pipe('rollover_rear_cross',[(.22,-.55,2.085),(.22,.55,2.085)],.032,'steel',12)
    pipe('cage_field_brace',[(.35,.55,1.50),(.35,.41,1.69),(.35,.55,1.89)],.022,'ochre')
    # Offset dashboard leaves a real footwell and entry opening.
    cyl('steering_column',(-.46,-.15,.93),(-.30,-.15,1.38),.027,'steel',16)
    module('steering_input',(-.40,-.15,1.38),rotation_axis='normalised (.34,0,.94)',rotation_range_degrees=480)
    wheel=hoop('steering_wheel',(-.40,-.15,1.38),(.34,0,.94),.17,.016)
    for a in [0,2*pi/3,4*pi/3]:
        c=V((-.40,-.15,1.38));u=V((0,1,0));v=V((-.94,0,.34))
        cyl('steering_spoke',c,c+.15*(u*math.cos(a)+v*math.sin(a)),.010,'alloy',8)
    MODULES['steering_input'].location.x+=.10
    PARENT=MODULES['operator']
    dash=box('instrument_pod',(-.50,.17,1.49),(.08,.34,.23),'steel',.025)
    box('instrument_screen',(-.448,.17,1.51),(.012,.23,.105),'display',.008)
    for y in [.065,.14,.215]:cyl('dash_button',(-.448,y,1.425),(-.432,y,1.425),.013,'ochre',12)
    for y in [-.30,-.13]:
        pedal=box('pedal',(-.61,y,.82),(.14,.10,.025),'alloy');pedal.rotation_euler.y=-.40
    box('side_console',(.03,.37,1.20),(.35,.17,.20),'indigo',.025)
    cyl('drive_lever',(-.03,.37,1.29),(-.10,.37,1.48),.012,'alloy',12)
    cyl('lever_grip',(-.12,.37,1.45),(-.12,.37,1.51),.022,'rubber',12)
    # Replaced side panel, deliberately asymmetric.
    prism('console_skin',[(-.13,1.05),(.33,1.05),(.32,1.52),(.18,1.60),(-.11,1.30)],'ivory',.47,.50)
    for x,z in [(-.07,1.13),(.24,1.13),(.25,1.47)]:bolt('console_skin_bolt',(x,.515,z),(0,1,0),.012)
    pipe('external_cooling_bypass',[(.24,.55,1.21),(.35,.64,1.17),(.41,.65,.96),(.51,.63,.89),(.73,.63,.90)],.024,'rubber')
    for x,z in [(.35,1.17),(.51,.89)]:
        cyl('bypass_coupler',(x-.025,.64,z),(x+.025,.64,z),.033,'alloy',12)

def make_bed():
    global PARENT
    module('cargo_bed',mount_type='four chassis sockets')
    box('deck',(.99,0,1.10),(1.31,1.41,.06),'indigo',.018)
    for i in range(10):box('deck_slats',(.405+i*.13,0,1.135),(.105,1.31,.012),'alloy',.003)
    for side in [-1,1]:
        yy=side*.70
        box('bed_side_skin',(.98,yy,1.215),(1.35,.035,.17),'ivory',.008)
        for x in [.36,.98,1.60]:
            pipe('bed_upright',[(x,yy,1.12),(x,yy,1.57)],.025,'steel')
            bolt('rail_clamp',(x,yy+side*.03,1.28),(0,side,0),.014)
        pipe('bed_toprail',[(.36,yy,1.57),(1.60,yy,1.57)],.026,'steel',12)
        pipe('bed_midrail',[(.36,yy,1.41),(1.60,yy,1.41)],.018,'alloy')
        for x in [.47,1.44]:
            hoop('tie_down',(x,yy+side*.03,1.16),(0,1,0),.036,.008)
    for y in [-.5,.5]:
        box('deck_outrigger',(.98,y,.99),(1.19,.06,.16),'steel')
    module('tailgate',(1.665,0,1.16),joint_axis='Y',joint_max=1.5)
    box('tailgate_skin',(1.665,0,1.26),(.035,1.38,.18),'indigo')
    pipe('tailgate_frame',[(1.665,-.68,1.16),(1.665,-.68,1.54),(1.665,.68,1.54),(1.665,.68,1.16)],.025,'steel')
    for y in [-.52,.52]:
        cyl('tailgate_pin',(1.665,y-.06,1.16),(1.665,y+.06,1.16),.023,'alloy',16)
        box('tailgate_latch',(1.69,y,1.44),(.035,.09,.075),'ochre')
    PARENT=MODULES['cargo_bed']
    for y in [-.46,.46]:
        box('rear_lamp_housing',(1.71,y,1.05),(.05,.21,.09),'steel')
        box('rear_lamp',(1.74,y,1.05),(.015,.14,.028),'red',.007)
    # Closed gate clears the side skins; hinge/latch brackets span this intentional 40mm offset.
    MODULES['tailgate'].location.x+=.04
    module('cargo')
    for i,(x,y) in enumerate([(.71,-.32),(1.30,.27)]):
        box('case_'+str(i),(x,y,1.37),(.49,.56,.42),'cargo',.035)
        box('case_lid',(x,y,1.59),(.51,.58,.055),'indigo',.018)
        for xx in [x-.20,x+.20]:
            for yy in [y-.24,y+.24]:box('case_corner',(xx,yy,1.38),(.065,.065,.39),'alloy',.008)
        for yy in [y-.18,y+.18]:box('case_latch',(x-.254,yy,1.52),(.025,.07,.10),'alloy')
        pipe('case_handle',[(x-.27,y-.11,1.40),(x-.30,y-.11,1.40),(x-.30,y+.11,1.40),(x-.27,y+.11,1.40)],.012,'rubber')
        # Thin restraint webbing follows the load, anchored at the deck.
        for yy in [y-.16,y+.16]:
            pipe('cargo_webbing',[(x-.29,yy,1.14),(x-.29,yy,1.64),(x+.29,yy,1.64),(x+.29,yy,1.14)],.012,'ochre',4)

def spring(n,a,b,r=.050,wire=.008,turns=7):
    a,b=V(a),V(b);axis=(b-a).normalized();ex=axis.orthogonal().normalized();ey=axis.cross(ex)
    pts=[]
    for i in range(85):
        t=i/84;th=2*pi*turns*t
        pts.append(a+(b-a)*t+r*(ex*math.cos(th)+ey*math.sin(th)))
    return pipe(n,pts,wire,'ochre',6)

def suspension_points(x,side,travel=0):
    # Equal-length parallel wishbones, transverse pivots; exactly coupled arc motion.
    L=.31;theta=math.asin(travel/L)
    ys=side*(.38+L*math.cos(theta))
    return {'lower':V((x,ys,.38+travel)),'upper':V((x,ys,.66+travel)),
            'top':V((x,.40*side,.94)),'foot':V((x,.62*side,.43+travel)),
            'hub':V((x,side*(.74-L+L*math.cos(theta)),.43+travel))}

SUSP={}
def make_running_gear():
    for x,front in [(-1.02,True),(1.02,False)]:
        for side,letter in [(-1,'L'),(1,'R')]:
            key=('F' if front else 'R')+letter;p=suspension_points(x,side)
            module('suspension_'+key)
            arms=[]
            for z,target,label in [(.38,p['lower'],'lower'),(.66,p['upper'],'upper')]:
                for dx in [-.17,.17]:
                    a=V((x+dx,side*.38,z))
                    arms.append((cyl(key+'_'+label+'_arm',a,target,.025,'alloy',12),a,target))
                    cyl(key+'_pivot_bush',a-V((.04,0,0)),a+V((.04,0,0)),.041,'rubber',12)
                cyl(key+'_'+label+'_ball',target-V((0,0,.03)),target+V((0,0,.03)),.042,'steel',16)
            cyl(key+'_tower',(x,side*.38,.65),(x,side*.38,.99),.050,'steel',12)
            shock_body=cyl(key+'_shock_body',p['top'],p['top']+(p['foot']-p['top'])*.58,.038,'steel',16)
            shock_rod=cyl(key+'_shock_rod',p['foot'],p['foot']+(p['top']-p['foot'])*.65,.015,'alloy',12)
            cyl(key+'_shock_foot_mount',p['foot']-V((0,0,.06)),p['foot']+V((0,0,.02)),.030,'alloy',12)
            coil=spring(key+'_coil',p['foot'],p['top'])
            SUSP[key]={'arms':arms,'shock_body':shock_body,'shock_rod':shock_rod,'coil':coil,'x':x,'side':side}
            upright=module('upright_'+key,(x,side*.69,.43),steering_axis='Z through both wishbone ball joints' if front else 'fixed',hub_motor=True)
            cyl(key+'_upright',p['lower'],p['upper'],.042,'steel',16)
            c=p['hub']
            cyl(key+'_axle',c+V((0,-side*.11,0)),c+V((0,side*.07,0)),.054,'alloy',16)
            cyl(key+'_hub_motor',c+V((0,-side*.13,0)),c+V((0,side*.03,0)),.175,'steel',32)
            cyl(key+'_brake',c+V((0,-side*.10,0)),c+V((0,-side*.08,0)),.19,'alloy',32)
            for a in range(8):
                th=2*pi*a/8
                bolt(key+'_hub_bolt',c+V((.12*math.cos(th),side*.035,.12*math.sin(th))),(0,side,0),.012)
            # Cable loop has both ends fitted; enough slack for steering.
            pipe(key+'_motor_lead',[tuple(c+V((0,-side*.1,.12))),tuple(c+V((-.17,-side*.14,.19))),tuple(c+V((-.20,-side*.22,.25)))],.012,'ochre')
            module('wheel_'+key,p['hub'],parent=upright,removal_axis='local Y outward',wheel_radius=.42)
            # Rounded, recessed tyre section lathed about Y, centred exactly on the hub.
            profile=[(.23,-.14),(.32,-.15),(.39,-.12),(.414,-.07),(.414,.07),(.39,.12),(.32,.15),(.23,.14),(.23,-.14)]
            lathe(key+'_tyre',c,(0,1,0),profile,'rubber',48)
            for a in range(32):
                th=2*pi*a/32
                for row in [-1,0,1]:
                    t=th+(row%2)*.04
                    pos=c+V((.416*math.sin(t),row*.085,.416*math.cos(t)))
                    lug=box(key+'_tread',pos,(.078,.078,.026),'rubber',.005)
                    lug.rotation_euler.y=t;lug.rotation_euler.z=(.23 if row%2 else -.23)
            rim_mat='ochre' if key=='RL' else 'indigo'
            lathe(key+'_rim',c,(0,1,0),[(.0,-.13),(.20,-.13),(.235,-.10),(.242,.10),(.225,.142),(.18,.15),(0,.15)],rim_mat,32)
            for ss in [-1,1]:
                lathe(key+'_beadlock',c+V((0,ss*.152,0)),(0,1,0),[(.205,-.008),(.242,-.008),(.242,.008),(.205,.008),(.205,-.008)],'alloy',40)
                for a in range(12):
                    th=2*pi*a/12
                    bolt(key+'_rim_bolt',c+V((.222*math.cos(th),ss*.162,.222*math.sin(th))),(0,ss,0),.010)
            cyl(key+'_hubcap',c+V((0,side*.15,0)),c+V((0,side*.178,0)),.085,'alloy',24)

def uv_and_normals():
    for o in PARTS:
        me=o.data;uv=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            normal=p.normal;axis=max(range(3),key=lambda i:abs(normal[i]));inds=[i for i in range(3) if i!=axis]
            for li in p.loop_indices:
                co=me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv=(co[inds[0]]*.75+R.random()*.00001,co[inds[1]]*.75)
            # Smooth true round surfaces; do not round the plate silhouettes in shading.
            p.use_smooth=any(t in o.name for t in ['tyre','rim','hub_motor','coil','lead','rollover','pipe','_rod','_axle'])
        me.update()

def main():
    global COL,PARENT
    old=bpy.data.collections.get(OWN)
    if old:
        for o in list(old.all_objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(old)
    COL=bpy.data.collections.new(OWN);bpy.context.scene.collection.children.link(COL)
    root=empty('YM_ROOT',component_id='root',asset='Karaveen Yard Mule',revision='r1',authoring_axes='-X forward, Z up',units='metres')
    MODULES['root']=root
    materials();make_chassis();make_nose();make_power();make_operator();make_bed();make_running_gear();uv_and_normals()
    for name,pos in [('cargo_mount_FL',(.39,-.55,1.02)),('cargo_mount_FR',(.39,.55,1.02)),('cargo_mount_RL',(1.50,-.55,1.02)),('cargo_mount_RR',(1.50,.55,1.02)),('tow_rear',(1.73,0,.61)),('battery_seat',(.75,0,.80)),('driver_hips',(-.08,-.12,1.20))]:
        empty('YM_SOCKET_'+name,pos,root,socket_id=name)
    bpy.context.view_layer.update()
    # Keep unrelated/default objects out of isolated review, without deleting them.
    for o in bpy.context.scene.objects:
        if o.name not in COL.all_objects:o.hide_render=True
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    scene.frame_start=1;scene.frame_end=121;scene.render.fps=30
    root['steering']=.5;root['hood_open']=0.;root['battery_out']=0.;root['tailgate_open']=0.
    stats={'revision':'r1','objects':len(PARTS),'components':list(MODULES),'triangles':sum(len(o.data.loop_triangles) for o in PARTS),'note':'Source separate parts; calculate loop triangles before final export.'}
    for o in PARTS:o.data.calc_loop_triangles()
    stats['triangles']=sum(len(o.data.loop_triangles) for o in PARTS)
    coords=[o.matrix_world@V(c) for o in PARTS for c in o.bound_box]
    stats['bounds']={'min':[min(v[i] for v in coords) for i in range(3)],'max':[max(v[i] for v in coords) for i in range(3)]}
    (ROOT/'review/build-stats.json').write_text(json.dumps(stats,indent=2))
    (ROOT/'export/parts.json').write_text(json.dumps({'asset':'yard_mule','axes':'-X forward, -Y left, Z up','components':[{ 'id':k,'node':v.name,'origin':list(v.matrix_world.translation),'properties':dict(v.items())} for k,v in MODULES.items()],'parts':[{'id':o.name,'component':o['component_id']} for o in PARTS]},indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'yard-mule-r1.blend'))
    print('YARD_MULE_BUILT',json.dumps(stats))

if __name__=='__main__':main()
