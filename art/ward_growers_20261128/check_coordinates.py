"""Coordinate-only architecture control-flow review with intercepted primitives.

No bpy, bmesh, hykit, author-module import, mesh generation or export occurs.
This checks reservations against approximate primitive bounds, not actual meshes.
"""
import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class V(tuple):
    def __new__(cls,values):return tuple.__new__(cls,values)
    x=property(lambda s:s[0]);y=property(lambda s:s[1]);z=property(lambda s:s[2])
    def __add__(self,other):return V(a+b for a,b in zip(self,other))
    def __sub__(self,other):return V(a-b for a,b in zip(self,other))
    def __mul__(self,factor):return V(a*factor for a in self)


class Frame:
    def __init__(self,o,u,n):self.o,self.u,self.n=V(o),V(u),V(n)
    def P(self,u,y,d):return self.o+self.u*u+V([0,y,0])+self.n*d


def main():
    path=HERE/'layout_growers.py';spec=importlib.util.spec_from_file_location('growers_layout_cpu',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    layout=json.loads((HERE/'layout-draft.json').read_text());records=[]
    def rec(name,points,mat):
        records.append({'name':name,'lo':[min(p[k] for p in points) for k in range(3)],
                        'hi':[max(p[k] for p in points) for k in range(3)],'mat':mat})
    class Part:
        def __init__(self,name):self.name=name
        def tube(self,pts,r,mat,*args,**kw):
            for a,b in zip(pts,pts[1:]):rec(self.name,[[p[k]+delta for k in range(3)] for p in [a,b] for delta in [-r,r]],mat)
    def box(p,lo,hi,mat,*args):rec(p.name,[lo,hi],mat)
    def fbox(p,F,a,b,y0,y1,d0,d1,mat,*args):rec(p.name,[F.P(u,y,d) for u in [a,b] for y in [y0,y1] for d in [d0,d1]],mat)
    def plate(p,x0,x1,z0,z1,y0,y1,mat,thickness=.04):rec(p.name,[(x0,y0,z0),(x1,y0+thickness,z0),(x0,y1,z1),(x1,y1+thickness,z1)],mat)
    kit=ast.parse((ROOT/'art/ward_masonry_kit/ward_masonry.py').read_text());pure={}
    exec(compile(ast.Module(body=[n for n in kit.body if isinstance(n,ast.FunctionDef) and n.name=='course_intervals'],type_ignores=[]),'pure-intervals','exec'),pure)
    intervals=pure['course_intervals']
    def fill_wall(p,F,a,b,courses,holes,*args,**kw):
        for y0,y1 in zip(courses,courses[1:]):
            for lo,hi in intervals(a,b,holes,y0,y1):fbox(p,F,lo,hi,y0,y1,-kw.get('depth',.065),.005,kw.get('mat','VH_Ashlar'))
    def start(name,lod):return None,Part(name+' stone'),Part(name+' frame'),Part(name+' repairs')
    env={'math':math,'W':SimpleNamespace(course_intervals=intervals),'Vector':V,'Frame':Frame,
         'box':box,'fbox':fbox,'pitched_plate':plate,'fill_wall':fill_wall,'start':start,
         'finish':lambda *args,**kw:None,'cloth':lambda *args,**kw:None}
    author=HERE/'author_growers.py';tree=ast.parse(author.read_text())
    names=['nursery','raised_bed','channel_frame','packing_shelter','water_manifold','buried_header','irrigation','trellis']
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'coordinate-only-source','exec'),env)
    for key,fn in [('nursery_shades','nursery'),('beds','raised_bed'),('channels','channel_frame')]:
        for row in layout[key]:env[fn](row,0)
    env['packing_shelter'](layout['harvest_shelter'],0);env['water_manifold'](layout['water_fixture'],0)
    env['irrigation'](layout,0);env['trellis'](layout['trellis'],0)
    issues=[]
    for route in layout['routes']:
        if route['name']=='Freight connection reservation':continue
        for record in records:
            if record['hi'][1]<=.03 or record['lo'][1]>=1.8:continue
            bounds=[record['lo'][0],record['lo'][2],record['hi'][0],record['hi'][2]]
            if any(module.segment_hits_box(a,b,bounds,route['width']/2) for a,b in zip(route['points'],route['points'][1:])):
                issues.append({'route':route['name'],'source_primitive':record})
    report={'author_sha256':hashlib.sha256(author.read_bytes()).hexdigest(),'approximate_primitive_count':len(records),
            'reservation_overlaps':issues,
            'scope':'Arithmetic source-function control flow with intercepted box/tube/plate/wall primitives and no author/Blender import. Full horizontal route reservations compared to conservative bounds between feet+.03m and head1.8m. Excludes real meshes, crop/cloth geometry, face normals, shader APIs, future floor/collider support, slope and native motion.'}
    (HERE/'source-coordinate-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    if issues:raise SystemExit(1)


if __name__=='__main__':main()
