"""Recorded-survey and AST-only Growers preflight; no bpy/helper execution."""
import ast
import builtins
import hashlib
import inspect
import json
import math
import struct
import symtable
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AUTHOR=HERE/'author_growers.py'
LIVE=ROOT/'unity/evidence/karaveen/20261128/survey.json'


def signature(node,method=False):
    a=node.args;names=[n.arg for n in a.posonlyargs+a.args];required=len(names)-len(a.defaults)
    p=[inspect.Parameter(n,inspect.Parameter.POSITIONAL_OR_KEYWORD,default=inspect.Parameter.empty if i<required else None)
       for i,n in enumerate(names) if not(method and i==0)]
    if a.vararg:p.append(inspect.Parameter(a.vararg.arg,inspect.Parameter.VAR_POSITIONAL))
    p.extend(inspect.Parameter(n.arg,inspect.Parameter.KEYWORD_ONLY,default=inspect.Parameter.empty if d is None else None)
             for n,d in zip(a.kwonlyargs,a.kw_defaults))
    if a.kwarg:p.append(inspect.Parameter(a.kwarg.arg,inspect.Parameter.VAR_KEYWORD))
    return inspect.Signature(p)


def api_review():
    text=AUTHOR.read_text();tree=ast.parse(text)
    modules={alias:ast.parse((ROOT/path).read_text()) for alias,path in {
        'W':'art/ward_masonry_kit/ward_masonry.py','HY':'art/hydroponics_20261001/hykit.py'}.items()}
    funcs={k:{n.name:n for n in t.body if isinstance(n,ast.FunctionDef)} for k,t in modules.items()}
    classes={k:{n.name:{m.name:m for m in n.body if isinstance(m,ast.FunctionDef)} for n in t.body if isinstance(n,ast.ClassDef)} for k,t in modules.items()}
    local={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    imports={a.asname or a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom)) for a in n.names}
    table=symtable.symtable(text,str(AUTHOR),'exec');known=set(table.get_identifiers());unresolved=set()
    def check(t):
        for child in t.get_children():
            unresolved.update(s.get_name() for s in child.get_symbols() if s.is_referenced() and s.is_global()
                              and s.get_name() not in known and s.get_name() not in vars(builtins))
            check(child)
    check(table);issues=[];checked=set()
    for n in tree.body:
        if isinstance(n,ast.ImportFrom) and n.module=='ward_masonry':
            for a in n.names:
                if a.name not in funcs['W'] and a.name not in classes['W']:issues.append('Missing Ward import '+a.name)
    for scope,function in local.items():
        for call in ast.walk(function):
            if not isinstance(call,ast.Call):continue
            target=None;method=False;label=None
            if isinstance(call.func,ast.Name):
                name=call.func.id
                if name in local:target,label=local[name],name
                elif name in funcs['W'] and name in imports:target,label=funcs['W'][name],'W.'+name
                elif name in classes['W']:target,method,label=classes['W'][name]['__init__'],True,name
            elif isinstance(call.func,ast.Attribute):
                name=call.func.attr;owner=call.func.value
                if isinstance(owner,ast.Name) and owner.id in modules:
                    alias=owner.id
                    if name in funcs[alias]:target,label=funcs[alias][name],alias+'.'+name
                    elif name in classes[alias]:target,method,label=classes[alias][name]['__init__'],True,alias+'.'+name
                elif name=='P':target,method,label=classes['W']['Frame']['P'],True,'Frame.P'
                elif name in ['new_block','hexa','box','bevel_edges','tube','build']:
                    cls='Frame' if name=='box' and scope=='fbox' else 'Part'
                    target,method,label=classes['W'][cls][name],True,cls+'.'+name
            if target is None:continue
            checked.add(label)
            try:signature(target,method).bind(*[None for _ in call.args],**{k.arg:None for k in call.keywords})
            except (TypeError,ValueError) as error:issues.append(f'line{call.lineno} {label}: {error}')
    atlas=json.loads((ROOT/'art/hydroponics_20261001/textures/crop_atlas.json').read_text())
    for cell in ['butter_a','cos_a','oak_red','chard_red','basil_leaf','mint_leaf','tomato_leaf_a','bean_leaf_a']:
        if cell not in atlas:issues.append('Missing crop atlas cell '+cell)
    materials={}
    for name in ['HY_Crop','HY_ShadeCloth','HY_Soil','HY_PVC','HY_BlackPlastic','HY_Galv','HY_Hose']:
        path=ROOT/'unity/AthenHill/Assets/AthenHill/Art/Hydroponics/Materials'/f'{name}.mat'
        materials[name]=path.exists()
        if not path.exists():issues.append('Missing canonical Unity material '+name)
    textures=[]
    for filename in ['HY_CropAtlas.png','HY_CropAtlas_Normal.png','HY_ShadeCloth.png']:
        path=ROOT/'art/hydroponics_20261001/textures'/filename;raw=path.read_bytes()
        textures.append({'path':str(path.relative_to(ROOT)),'pixels':list(struct.unpack('>II',raw[16:24])),
                         'sha256':hashlib.sha256(raw).hexdigest(),'operation':'read-only source reference'})
    return {'unresolved_globals':sorted(unresolved),'call_binding_issues':issues,'signatures_checked':sorted(checked),
            'canonical_materials_present':materials,'textures':textures,
            'runtime_api_limit':'Bpy/RNA shader sockets, color profile enum, crop custom normals/export and actual bmesh geometry remain owner-execution checks. No author or legacy author module imported.'}


def live_review(layout):
    record=next(x for x in json.loads(LIVE.read_text()) if x['name']=='growers')
    routes=[]
    for route in layout['routes']:
        if route['name']=='Freight connection reservation':continue
        blockers={}
        for a,b in zip(route['points'],route['points'][1:]):
            steps=max(1,math.ceil(math.hypot(b[0]-a[0],b[2]-a[2])/.15))
            for i in range(steps+1):
                t=i/steps;x,y,z=[a[k]+t*(b[k]-a[k]) for k in range(3)]
                for c in record['colliders']:
                    cx,cy,cz=c['center'];sx,sy,sz=c['size']
                    if x+.3>cx-sx/2 and x-.3<cx+sx/2 and z+.3>cz-sz/2 and z-.3<cz+sz/2 and y+.03<cy+sy/2 and y+1.8>cy-sy/2:
                        blockers.setdefault(c['path'],[round(x,3),round(y,3),round(z,3)])
        routes.append({'name':route['name'],'existing_recorded_body_aabb_intersections':blockers})
    rows=[s for s in record['samples'] if -44<=s['x']<=24 and 48<=s['z']<=72]
    terrain=[s['terrainY'] for s in rows if s['terrainY'] is not None]
    return {'survey':str(LIVE.relative_to(ROOT)),'survey_file_sha256':hashlib.sha256(LIVE.read_bytes()).hexdigest(),
            'recorded_rect_xz':record['rect'],'exact_parcel_recorded_samples':len(rows),
            'parcel_basin_terrain_y_min_max':[min(terrain),max(terrain)],
            'parcel_sample_points_with_physics_hit':sum(bool(s['physics']) for s in rows),
            'routes':routes,
            'protected_corner':'Outer rubble box reaches X-42.3/Z48.2. Keep the notch to X-41.5/Z49.2 and do not claim samples prove this corner empty.',
            'scope':'Recorded collider AABBs and sparse 3m terrain samples only; body approximation r.3/h1.8, excludes future floors, unsampled/interior/overhead mesh and actual capsule input.'}


def main():
    layout=json.loads((HERE/'layout-draft.json').read_text())
    report={'status':'AST/recorded-source preflight only; no Blender/Unity execution',
            'author_sha256':hashlib.sha256(AUTHOR.read_bytes()).hexdigest(),
            'source_api':api_review(),'recorded_live_survey':live_review(layout)}
    (HERE/'source-review-data.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    if report['source_api']['unresolved_globals'] or report['source_api']['call_binding_issues']:raise SystemExit(1)


if __name__=='__main__':main()
