import sys;sys.path.insert(0,'tools')
from glb import Glb
import glob,numpy as np
for f in ['rig/hound/v2/rigged_character_glb_rigged_character.glb']+sorted(glob.glob('rig/hound/v2/animations_*.glb'),key=lambda p:int(p.split('_')[1])):
    g=Glb(f);j=g.j
    if 'rigged' in f:
        par={c:i for i,n in enumerate(j['nodes']) for c in n.get('children',[])}
        W={}
        def M(i):
            n=j['nodes'][i]
            if 'matrix' in n:m=np.array(n['matrix']).reshape(4,4).T
            else:
                x,y,z,w=n.get('rotation',[0,0,0,1]);m=np.eye(4)
                m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',[1,1,1]))
                m[:3,3]=n.get('translation',[0,0,0])
            return M(par[i])@m if i in par else m
        for i,n in enumerate(j['nodes']):print(i,n.get('name'),'<',j['nodes'][par[i]].get('name') if i in par else '-',np.round(M(i)[:3,3],3).tolist(),{k:n[k] for k in('scale','mesh','skin') if k in n})
        print(j.get('skins') and len(j['skins'][0]['joints']))
        p=j['meshes'][0]['primitives'][0];print(list(p['attributes']),[ (a['count']) for a in j['accessors'][:8]])
        po=g.acc(p['attributes']['POSITION']);print(po.min(0),po.max(0))
    for a in j.get('animations',[]):
        print(f.split('/')[-1],a.get('name'),len(a['channels']),{c['target']['path'] for c in a['channels']},max(float(g.acc(s['input']).max()) for s in a['samplers']),max(g.j['accessors'][s['input']]['count'] for s in a['samplers']))
