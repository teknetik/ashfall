"""CPU posed-mesh checks and flat shaded texture previews, with no Blender/GPU job."""
import io
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'karaveen_dock_workers_20261128/source'))
from check_runtime_glb import read,acc
sys.path.insert(0,'/home/teknetik/.cache/uv/archive-v0/1adLbU3E_rjQ9cDO/lib/python3.14/site-packages')
from PIL import Image,ImageDraw

def matrix(node):
    if 'matrix' in node:return np.array(node['matrix']).reshape(4,4).T
    x,y,z,w=node.get('rotation',[0,0,0,1]);s=np.array(node.get('scale',[1,1,1]))
    r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    m=np.eye(4);m[:3,:3]=r*s;m[:3,3]=node.get('translation',[0,0,0]);return m

def pose(data,blob,clip,fraction):
    source,buf=read(clip)
    nodes=[dict(n) for n in data['nodes']]
    by_name={n.get('name'):i for i,n in enumerate(nodes)}
    for animation in source['animations']:
        for channel in animation['channels']:
            target=channel['target'];name=source['nodes'][target['node']].get('name')
            if name not in by_name:continue
            sampler=animation['samplers'][channel['sampler']]
            times=np.array(list(acc(source,buf,sampler['input']))).flatten()
            values=np.array(list(acc(source,buf,sampler['output'])))
            time=times[0]+(times[-1]-times[0])*fraction
            upper=min(np.searchsorted(times,time,side='right'),len(times)-1);lower=max(0,upper-1)
            t=0 if times[upper]==times[lower] else (time-times[lower])/(times[upper]-times[lower])
            a,b=values[lower],values[upper]
            if target['path']=='rotation' and np.dot(a,b)<0:b=-b
            value=a*(1-t)+b*t
            if target['path']=='rotation':value/=np.linalg.norm(value)
            nodes[by_name[name]][target['path']]=value.tolist()
    parent={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
    worlds={}
    def world(i):
        if i not in worlds:worlds[i]=(world(parent[i]) if i in parent else np.eye(4))@matrix(nodes[i])
        return worlds[i]
    skin=data['skins'][0]
    binds=np.array(list(acc(data,blob,skin['inverseBindMatrices']))).reshape(-1,4,4).transpose(0,2,1)
    matrices=np.array([world(i) for i in skin['joints']])@binds
    primitive=data['meshes'][0]['primitives'][0];attrs=primitive['attributes']
    positions=np.array(list(acc(data,blob,attrs['POSITION'])));positions=np.c_[positions,np.ones(len(positions))]
    weights=np.array(list(acc(data,blob,attrs['WEIGHTS_0'])))
    joints=np.array(list(acc(data,blob,attrs['JOINTS_0'])),dtype=int)
    vertices=np.einsum('vijk,vk->vij',matrices[joints],positions)
    vertices=np.sum(vertices*weights[:,:,None],axis=1)[:,:3]
    assert np.all(np.isfinite(vertices))
    return vertices,primitive

def review(name):
    folder=HERE/'runtime'/name;data,blob=read(folder/'rigged_fixed.glb')
    reports=[]
    for clip in ('idle','rest','walk'):
        for time in (0,.25,.5,.75,1):
            vertices,primitive=pose(data,blob,folder/'anim_only'/(clip+'.glb'),time)
            size=np.ptp(vertices,axis=0);assert size[1]<2.5 and size[0]<2.5,(name,clip,size)
            reports.append({'clip':clip,'fraction':time,'bounds':size.tolist(),'finite':True})
        vertices,primitive=pose(data,blob,folder/'anim_only'/(clip+'.glb'),.35)
        material=data['materials'][primitive.get('material',0)]
        texture=data['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]
        view=data['bufferViews'][data['images'][texture['source']]['bufferView']]
        tex=np.array(Image.open(io.BytesIO(blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']])).convert('RGB'))
        uv=np.array(list(acc(data,blob,primitive['attributes']['TEXCOORD_0'])))
        faces=np.array(list(acc(data,blob,primitive['indices'])),dtype=int).reshape(-1,3)
        triangles=vertices[faces];miduv=uv[faces].mean(axis=1)%1
        colors=tex[(miduv[:,1]*(tex.shape[0]-1)).astype(int),(miduv[:,0]*(tex.shape[1]-1)).astype(int)]
        normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
        shade=.55+.45*np.abs(normals@np.array([-.2,.3,.93]))
        colors=np.clip(colors*shade[:,None],0,255).astype(int)
        lo=vertices.min(0);hi=vertices.max(0);scale=550/(hi[1]-lo[1]);xy=np.c_[(vertices[:,0]-(lo[0]+hi[0])/2)*scale+256,600-(vertices[:,1]-lo[1])*scale]
        image=Image.new('RGB',(512,640),(105,110,116));draw=ImageDraw.Draw(image)
        for i in np.argsort(triangles[:,:,2].mean(axis=1)):
            draw.polygon([tuple(p) for p in xy[faces[i]]],fill=tuple(colors[i]))
        image.save(HERE/'review'/(name+'_'+clip+'_software.png'))
    (folder/'software-pose-check.json').write_text(json.dumps({'passed':True,'states':reports,'scope':'CPU skin evaluation over three own clips, 15 poses; flat shaded previews'},indent=2))
    print(name,'15 software posed-mesh checks pass',flush=True)

for name in sys.argv[1:]:review(name)
