"""Unexecuted Works architecture draft using the existing Ward masonry kit.

Only the scene owner may run this after source/terrain fit and job ownership are
resolved. Outputs stay in this isolated art folder; no Assets or Unity edits.
World-space Unity metres. No factories, mechanics, actors, lights or vendors.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'art/ward_masonry_kit'), str(ROOT / 'art/ward_residential_greybox_20261127')]
import ward_masonry as W
from ward_masonry import Part, Frame, fill_wall, finalize_parts, stone_tint, export, tri_count
from clean_geometry import clean


def box(part, lo, hi, material, bevel=.008):
    kind = 'rough' if material == 'VH_AshlarRough' else 'ashlar'
    bid = part.new_block(tint=stone_tint(kind) if material.startswith('VH_Ashlar') else (.5, .5, .5), erode=.002)
    _, faces = part.box(lo, hi, material, bid)
    if bevel:
        part.bevel_edges(list({e for f in faces.values() for e in f.edges}), bevel, 1)


def fbox(part, frame, u0, u1, y0, y1, d0, d1, material, bevel=.006):
    bid = part.new_block(tint=(.5, .5, .5), erode=.001)
    _, faces = frame.box(part, u0, u1, y0, y1, d0, d1, material, bid)
    if bevel:
        part.bevel_edges(list({e for f in faces.values() for e in f.edges}), bevel, 1)


def plate(part, x0, x1, z0, z1, y0, y1, material, thickness=.045):
    # Pitched plate: lower y at z0, higher y at z1, with real edge thickness.
    corners = [(x0,y0,z0), (x1,y0,z0), (x1,y1,z1), (x0,y1,z1),
               (x0,y0+thickness,z0), (x1,y0+thickness,z0),
               (x1,y1+thickness,z1), (x0,y1+thickness,z1)]
    bid = part.new_block(tint=(.5, .5, .5), erode=.001)
    part.hexa(corners, material, bid)


def start(name, lod, floor):
    W.set_state(lod, random.Random('works-20261128-' + name), 'Works' + name)
    W.reset_materials()
    W.WEAR['ground_y'] = floor
    W.TINT[:] = [1.01, .99, .95]
    col = bpy.data.collections.new('WorksDraft_' + name + '_LOD' + str(lod))
    bpy.context.scene.collection.children.link(col)
    return col, Part(name + '_Masonry_LOD' + str(lod)), Part(name + '_Frame_LOD' + str(lod), False), Part(name + '_Salvage_LOD' + str(lod), False)


def finish(name, lod, floor, col, parts):
    finalize_parts(parts)
    objects = [p.build(col, ground_y=floor, macro=.13, splash=.4) for p in parts if p.bm.faces]
    cleanup = {o.name: clean(o) for o in objects}
    # Geometry validation runs only when the owner actually authors the models.
    audit = []
    for o in objects:
        mesh = o.data
        errors = []
        if not mesh.uv_layers:
            errors.append('missing UVs')
        if any(not math.isfinite(c) for v in mesh.vertices for c in v.co):
            errors.append('nonfinite vertex')
        if any(p.material_index >= len(mesh.materials) for p in mesh.polygons):
            errors.append('material slot')
        audit.append({'object': o.name, 'errors': errors})
    if any(row['errors'] for row in audit):
        raise ValueError(audit)
    export(objects, HERE / 'staged-models' / (name + '_LOD' + str(lod) + '.glb'))
    return {'name': name, 'lod': lod, 'triangles': tri_count(objects), 'cleanup': cleanup,
            'geometry_audit': audit,
            'materials': sorted({m.name for o in objects for m in o.data.materials}),
            'status': 'authored source only; Unity material/collider/visual qualification still required'}


def roof(frame, salvage, x0, z0, x1, z1, low, high, lod):
    def y(z):
        return low + (high-low)*(z-z0)/(z1-z0)
    # Three cross beams and purlins expose their physical support inside the bay.
    for z in [z0, (z0+z1)/2, z1]:
        box(frame, (x0-.12,y(z)-.20,z-.06), (x1+.12,y(z)-.07,z+.06), 'VH_Steel')
        for x in [x0+.1, x1-.1]:
            frame.tube([(x, y(z)-1.2, z), (x + (.65 if x<x0+1 else -.65),y(z)-.22,z)], .035, 'VH_Steel', 8)
    for x in [x0+.2, (x0+x1)/2, x1-.2]:
        frame.tube([(x,low-.1,z0), (x,high-.1,z1)], .055, 'VH_Steel', 8)
    count = math.ceil((x1-x0+.36)/1.02)
    for i in range(count):
        a = x0-.18+i*1.02
        b = min(a+1.0, x1+.18)
        spans = [(z0-.18,z1+.18)]
        # A single short missing roof panel has retained purlins and framed edges.
        if i == 3 and z1-z0 < 8:
            spans = [(z0-.18,z0+1.8), (z0+3.3,z1+.18)]
            for z in [z0+1.8,z0+3.3]:
                box(frame, (a,y(z)-.08,z-.025), (b,y(z)+.04,z+.025), 'VH_Steel')
        material = 'WS_ContainerRust' if i%4 == 0 else 'VH_PaintedSteel'
        for za, zb in spans:
            plate(salvage, a,b,za,zb,y(za),y(zb),material)
            for offset in ([.03,.28,.53,.78] if lod == 0 else [.03,.53]):
                xx = a+offset
                if xx+.023 < b:
                    plate(salvage,xx,xx+.023,za,zb,y(za)+.045,y(zb)+.045,'VH_Steel',.035)
    # A visibly mismatched bolted repair over one sheet joint.
    za, zb = z0+.45, z0+1.55
    plate(salvage,x0+.4,min(x0+2.2,x1-.2),za,zb,y(za)+.085,y(zb)+.085,'WS_CladTeal',.025)


def repair_shop(spec, lod):
    name = spec['name'];floor = spec['floor_y']
    col,stone,frame,salvage = start(name,lod,floor)
    x0,z0,x1,z1 = spec['bounds_xz']
    door0,door1 = spec['opening']['x'];head=spec['opening']['head_y']
    faces = [('north',(x0,floor,z1),(1,0,0),(0,0,1),x1-x0),
             ('rear',(x1,floor,z0),(-1,0,0),(0,0,-1),x1-x0),
             ('west',(x0,floor,z0),(0,0,1),(-1,0,0),z1-z0),
             ('east',(x1,floor,z1),(0,0,-1),(1,0,0),z1-z0)]
    box(stone,(x0-.1,floor-.16,z0-.1),(x1+.1,floor,z1+.1),'VH_PodiumSlab')
    for side,origin,u,n,length in faces:
        front = side == 'north'
        holes = [(door0-x0,door1-x0,0,head-floor)] if front else []
        face = Frame(origin,u,n)
        back = Frame(Vector(origin)-Vector(n)*.28,u,tuple(-v for v in n))
        # Real two-sided low masonry with mortar core; the entrance stays open.
        for f in [face,back]:
            fill_wall(stone,f,0,length,[0,.4,.8,1.2],holes,key=side+str(f.n),depth=.065)
        for a,b in W.course_intervals(0,length,holes,0,1.2):
            fbox(stone,face,a,b,0,1.2,-.22,-.06,'VH_Mortar',0)
        for i in range(math.ceil(length/.83)):
            a=i*.83;b=min(length,a+.85)
            for aa,bb in W.course_intervals(a,b,holes,1.2,3.8):
                top=3.8-(.15 if i%4 == 0 else 0)
                fbox(salvage,face,aa,bb,1.18,top,-.16,-.11,'WS_ContainerRust' if i%3 == 0 else 'WS_CladTeal',.003)
                for offset in ([.06,.33,.6] if lod == 0 else [.06]):
                    if aa+offset+.023 < bb:
                        fbox(salvage,face,aa+offset,aa+offset+.023,1.18,top,-.11,-.075,'VH_PaintedSteel',.002)
        for t in [0,length]:
            p=face.P(t,0,-.12)
            box(stone,(p.x-.16,floor-.05,p.z-.16),(p.x+.16,floor+.12,p.z+.16),'VH_AshlarRough')
            roof_y=spec['roof_low_y']+(spec['roof_high_y']-spec['roof_low_y'])*(p.z-z0)/(z1-z0)
            frame.tube([(p.x,floor+.08,p.z),(p.x,roof_y-.07,p.z)],.065,'VH_Steel',8)
        # The belt must respect the doorway just like the stone and cladding.
        for a,b in W.course_intervals(0,length,holes,1.16,1.24):
            fbox(frame,face,a,b,1.16,1.24,-.22,-.06,'VH_Steel')
    for x in [x0+.1,x1-.1]:
        frame.tube([(x,floor,(z0+z1)/2),(x,(spec['roof_low_y']+spec['roof_high_y'])/2-.07,(z0+z1)/2)],.065,'VH_Steel',8)
    # Jamb posts and a high lintel frame the actual 4 m walk-in opening.
    for a,b in [(door0-.09,door0),(door1,door1+.09)]:
        box(frame,(a,floor,z1-.18),(b,spec['roof_high_y']-.2,z1-.07),'VH_Steel')
    box(frame,(door0-.1,head,z1-.22),(door1+.1,head+.14,z1+.10),'VH_Steel')
    roof(frame,salvage,x0,z0,x1,z1,spec['roof_low_y'],spec['roof_high_y'],lod)
    # A bench supported by six legs, with a lower shelf and wall-mounted stock ledge.
    a,b,c,d = spec['rear_bench']['bounds_xz'];top=spec['rear_bench']['top_y']
    for x in [a+.12,(a+c)/2,c-.12]:
        for z in [b+.1,d-.1]:
            box(frame,(x-.04,floor,z-.04),(x+.04,top-.065,z+.04),'VH_Steel')
    box(salvage,(a,top-.065,b),(c,top,d),'WS_Deck')
    box(salvage,(a+.05,floor+.25,b+.05),(c-.05,floor+.30,d-.05),'VH_PaintedSteel')
    shelf_y=floor+1.5
    box(salvage,(a,shelf_y,z0+.08),(c,shelf_y+.055,z0+.52),'WS_Deck')
    for x in [a+.25,(a+c)/2,c-.25]:
        frame.tube([(x,shelf_y-.3,z0+.1),(x,shelf_y,z0+.47)],.025,'VH_Steel',6)
    # Repaired downpipe with a real return at the foot, outside the doorway.
    frame.tube([(x0-.08,spec['roof_low_y']-.1,z0-.08),(x0-.08,floor+.3,z0-.08),(x0-.3,floor+.14,z0-.08)],.042,'VH_Steel',8,clamps=1.3)
    return finish(name,lod,floor,col,[stone,frame,salvage])


def open_shade(spec, lod):
    name=spec['name'];floor=spec['floor_y'];x0,z0,x1,z1=spec['bounds_xz']
    col,stone,frame,salvage=start(name,lod,floor)
    for x in [x0+.1,x1-.1]:
        for z in [z0,(z0+z1)/2,z1]:
            y=spec['roof_low_y']+(spec['roof_high_y']-spec['roof_low_y'])*(z-z0)/(z1-z0)
            box(stone,(x-.18,floor-.1,z-.18),(x+.18,floor+.15,z+.18),'VH_AshlarRough')
            frame.tube([(x,floor+.1,z),(x,y-.1,z)],.075,'WS_Deck',8)
    roof(frame,salvage,x0,z0,x1,z1,spec['roof_low_y'],spec['roof_high_y'],lod)
    # Low open-back bumper rails: the west, north and south faces stay open.
    for z in [z0+.2,(z0+z1)/2]:
        for h in [.45,.9]:
            box(salvage,(x1-.14,floor+h,z),(x1-.07,floor+h+.12,min(z+4.8,z1-.2)),'WS_Deck')
    a,b,c,d=spec['repair_table']['bounds_xz'];top=spec['repair_table']['top_y']
    for x in [a+.1,c-.1]:
        for z in [b+.1,d-.1]:
            box(frame,(x-.04,floor,z-.04),(x+.04,top-.08,z+.04),'VH_Steel')
    box(salvage,(a,top-.08,b),(c,top,d),'WS_Deck')
    frame.tube([(a+.05,floor+.22,b+.05),(c-.05,floor+.22,d-.05)],.03,'VH_Steel',6)
    return finish(name,lod,floor,col,[stone,frame,salvage])


def remnants(spec, lod, floor):
    name=spec['name'];col,stone,frame,salvage=start(name,lod,floor)
    for i,row in enumerate(spec['runs']):
        z0,z1=row['z'];height=row['height_above_floor']
        levels=sorted(set([0]+[k*.35 for k in range(1,int(height/.35)+1)]+[height]))
        face=Frame((row['x'],floor,z0),(0,0,1),(-1,0,0))
        for origin,n in [((row['x'],floor,z0),(-1,0,0)),((row['x']+.24,floor,z0),(1,0,0))]:
            fill_wall(stone,Frame(origin,(0,0,1),n),0,z1-z0,levels,[],mat='VH_AshlarRough',key='remnant'+str(i)+str(n),depth=.075)
        fbox(stone,face,0,z1-z0,0,height,-.17,-.06,'VH_Mortar',0)
        if i == 2:
            frame.tube([(row['x']+.12,floor+height-.1,z0+.3),(row['x']+.11,floor+height+.23,z0+.3),(row['x']+.25,floor+height+.31,z0+.4)],.018,'VH_Steel',6)
    return finish(name,lod,floor,col,[stone,frame,salvage])


def main():
    layout=json.loads((HERE/'layout-draft.json').read_text())
    if any(c.name.startswith('WorksDraft_') for c in bpy.data.collections):
        raise RuntimeError('WorksDraft collections already exist: review them before rerunning; no automatic deletion.')
    (HERE/'staged-models').mkdir(parents=True,exist_ok=True)
    rows=[]
    shop,shade,broken=layout['architecture']
    for lod in [0,1]:
        rows.extend([repair_shop(shop,lod),open_shade(shade,lod),remnants(broken,lod,layout['yard_floor_y'])])
    # Save only this draft's collections/dependencies; do not overwrite the open user's file.
    collections={c for c in bpy.data.collections if c.name.startswith('WorksDraft_')}
    bpy.data.libraries.write(str(HERE/'works-source.blend'),collections)
    (HERE/'authored-source-audit.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('RESULT '+json.dumps(rows),flush=True)


if __name__ == '__main__':
    main()
