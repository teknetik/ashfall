"""Paint exposed edges, runoff and dust into exportable per-panel albedos."""
import bpy
import math
import numpy as np
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
resolution = 768
y,x = np.mgrid[0:resolution,0:resolution].astype(np.float32)/(resolution-1)
rng = np.random.default_rng(21102)
cache = {}

def field(cells):
    grid = rng.uniform(-1,1,(cells+1,cells+1)).astype('f')
    a,b = x*cells,y*cells
    i,j = a.astype(int),b.astype(int)
    i=np.minimum(i,cells-1);j=np.minimum(j,cells-1)
    a=a-i;b=b-j
    a=a*a*(3-2*a);b=b*b*(3-2*b)
    return ((1-b)*((1-a)*grid[j,i]+a*grid[j,i+1])
            + b*((1-a)*grid[j+1,i]+a*grid[j+1,i+1]))

def coating(key, base, variant):
    ref=(key,variant)
    if ref in cache:return cache[ref]
    mat=base.copy();mat.name=f'RH_R3_{key}_{variant}'
    shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    medium=field(19);broad=field(5);grain=field(119)
    fleck=rng.uniform(-1,1,x.shape)
    edge=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y))
    tones={'chalk':(197,179,148),'blue':(75,85,100),'freight':(128,128,101),
           'wheel':(91,82,68),'rubber':(57,54,48),'ochre':(156,119,76)}
    rgb=np.empty((*x.shape,3));rgb[:]=tones[key]
    rgb*= (1+.075*broad+.038*medium+.019*grain+.019*fleck)[:,:,None]
    dust=np.clip((.30-y)*1.15 + .15*medium+.12*broad,0,.46)
    if key in ('wheel','rubber'):
        dust=np.clip(.20+.22*broad+.14*medium+.08*grain,0,.54)
    rgb=rgb*(1-dust[:,:,None])+np.array([151,126,94])*dust[:,:,None]
    if key!='rubber':
        # Substrate at exposed flanges and isolated impact marks on flat fields.
        loss=(.009 + .017*broad+.021*medium+.010*grain+.003*fleck)-edge
        scars=(medium + .42*grain + .28*fleck + .70*broad)-1.54
        mask=np.maximum(loss*180,scars*4)
        for k in range(12):
            cx,cy=rng.uniform(.03,.97,2)
            length=rng.uniform(.035,.24)
            slant=rng.uniform(-.50,.50)
            width=rng.uniform(.0006,.0020)
            line=(np.abs(y-cy-(x-cx)*slant)<width*(1+.6*grain))&(abs(x-cx)<length/2)
            mask=np.maximum(mask,line*(.4+.45*(grain>-.25)))
        mask=np.clip(mask,0,1)
        metal=np.stack([99+medium*16,74+medium*12,51+medium*9],axis=2)
        rgb=rgb*(1-mask[:,:,None])+metal*mask[:,:,None]
        # Thin gravity runs under fixings, interrupted by fine surface texture.
        if key in ('blue','chalk','freight'):
            for k in range(8):
                cx=rng.uniform(.02,.98);cy=rng.uniform(.45,1);length=rng.uniform(.08,.47)
                fade=np.clip(1-(cy-y)/length,0,1)*(y<cy)
                rain=.18*fade*np.exp(-((x-cx-.002*medium)/rng.uniform(.0015,.005))**2)
                rgb*=1-rain[:,:,None]
    # Store generated coating maps as packed byte images.
    srgb=np.clip(rgb/255,0,1)
    arr=np.ones((*x.shape,4),dtype='f')
    arr[:,:,:3]=srgb
    img=bpy.data.images.new(mat.name,resolution,resolution,alpha=False)
    img.pixels.foreach_set(arr.ravel());img.update();img.pack()
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img
    mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
    cache[ref]=mat
    return mat

panels={
    'roof':'chalk','reinforced_visor':'chalk','cab_rear_quarter':'chalk',
    'folded_pillar_skin':'chalk','nose_panel':'chalk','nose_cheek':'chalk',
    'window_surround':'chalk','door_lower':'blue','service_skin':'chalk',
    'cargo_case':'freight','case_lid':'chalk','tailgate_skin':'blue',
    'R3_nose_deflector':'chalk','door_corner_patch':'ochre','R3_brow_cheek':'chalk','R3_roof_infill':'chalk',
    'tank':'chalk','wheel_rim':'wheel','rim_spoke':'wheel','wheel_hub':'wheel',
    'tyre':'rubber','tread_block':'rubber','deck_side':'blue'}
def paint():
    count=0
    for o in sorted(bpy.data.collections['Road Hauler 02'].objects,key=lambda obj:obj.name):
        name=o.name.removeprefix('RH_').split('.')[0]
        key=panels.get(name)
        if o.type!='MESH' or key is None:continue
        if name=='wheel_rim' and not o.get('component_id','').startswith('wheel_'):continue
        if not o.data.materials or len(o.data.materials)!=1:continue
        coords=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])
        lo=coords.min(axis=0);hi=coords.max(axis=0)
        if not len(coords):continue
        # Uniform panel-space scale means each retained edge receives wear.
        unit=(coords-lo)/np.maximum(hi-lo,.001)
        variant=int((hi[1]+lo[1])>=0)
        mat=coating(key,o.data.materials[0],variant)
        if o.data.users>1:o.data=o.data.copy()
        o.data.materials[0]=mat
        uv=o.data.uv_layers.active
        normal_xform=o.matrix_world.to_3x3().inverted().transposed()
        for p in o.data.polygons:
            normal=normal_xform@p.normal
            axis=max(range(3),key=lambda k:abs(normal[k]))
            a,b=[k for k in range(3) if k!=axis]
            for li in p.loop_indices:
                v=unit[o.data.loops[li].vertex_index]
                uv.data[li].uv=(.002+.996*v[a],.002+.996*v[b])
        count+=1
    print('R3_PAINT',count,len(cache),flush=True)
