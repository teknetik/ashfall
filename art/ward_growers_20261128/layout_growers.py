"""CPU-only Growers source layout. Outputs remain in this isolated folder."""
import json
import math
import random
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FLOOR = 0.0
HY_ROOT = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/Hydroponics'
SD_ROOT = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/StreetDressing/Props'


def make_layout():
    d = {
        'date': '2026-11-28', 'status': 'SOURCE ONLY — not executed or installed',
        'root_proposal': 'Ward Growers food and water terrace (20261128)',
        'coordinate_contract': 'Unity world metres X east/Y up/Z north, install world-space models at identity.',
        'parcel_xz': [-44,48,24,72], 'walking_floor_y': FLOOR,
        'terrace_outline_xz': [[-44,49.2],[-41.5,49.2],[-41.5,48],[24,48],[24,72],[-44,72]],
        'protected_exclusion': {'name': 'existing north-collapse outer rubble',
                               'bounds_xz': [-44,48,-41.5,49.2],
                               'note': 'Do not blanket-fill, bury, disable or move the protected rubble touching the southwest corner.'},
        'routes': [
            {'name': 'Core north passage and east edge', 'points': [[22,0,26],[22,0,46],[22,0,54],[22,0,70]], 'width':4,
             'status':'conditional existing wall opening and overhead survey; new floors required'},
            {'name':'East-west service street','points':[[-42,0,54],[24,0,54]],'width':4,'status':'new supported circulation'},
            {'name':'Freight connection reservation','points':[[24,0,54],[60,0,54],[80,0,54]],'width':4,
             'status':'reservation only outside Growers; lead owns Freight integration'},
            {'name':'North field cross lane','points':[[-42.5,0,64],[22,0,64]],'width':2.4,'status':'new supported circulation'},
            {'name':'West field aisle','points':[[-37,0,56],[-37,0,70.5]],'width':2.4,'status':'new supported circulation'},
            {'name':'Middle field aisle','points':[[-22.5,0,56],[-22.5,0,70.5]],'width':2.4,'status':'new supported circulation'},
            {'name':'Channel service aisle','points':[[-12,0,56],[-12,0,71]],'width':2,'status':'new supported circulation'},
            {'name':'Nursery west approach','points':[[-37,0,54],[-37,0,51.1]],'width':2,'status':'new supported approach'},
            {'name':'Nursery east approach','points':[[-26,0,54],[-26,0,51.1]],'width':2,'status':'new supported approach'},
            {'name':'Water storage approach','points':[[-8.8,0,54],[-8.8,0,50.95]],'width':1.8,'status':'new supported approach'},
            {'name':'Harvest shelter entrance','points':[[10,0,54],[10,0,59.4]],'width':3,'status':'new supported approach'},
            {'name':'Packing counter work stop','points':[[10,0,59.4],[10,0,60.6]],'width':1.2,'status':'new supported approach'},
            {'name':'Harvest rest approach','points':[[22,0,60],[19.2,0,60]],'width':1.2,'status':'new supported approach'},
        ],
        'primary_wall_opening': {'x':[19.6,24.4],'wall_z':[44,45],'threshold_y':0,
                                 'status':'conditional; scoped render/collider derivatives and actual conduit/head clearance required'},
        'optional_western_link': {'status':'NOT PROPOSED FOR INSTALLATION',
                                 'reason':'Current hydro_barrow/compost/collapse rubble and original greenhouse north-alley route need deliberate review. Preserve them.'},
        'nursery_shades': [
            {'name':'NurseryWest','bounds_xz':[-41,48.8,-33,51.5],'floor_y':0,'roof_y':3.15},
            {'name':'NurseryEast','bounds_xz':[-30,48.8,-22,51.5],'floor_y':0,'roof_y':3.25},
        ],
        'harvest_shelter': {'name':'HarvestPacking','bounds_xz':[4,58,16,62.3], 'floor_y':0,'roof_y':3.8,
                            'front':'south','clear_front_x':[6,14],'minimum_head_y':2.8,
                            'counter':{'bounds_xz':[4.9,61.35,15.1,62.05],'top_y':.9}},
        'water_fixture': {'name':'WaterManifold','bounds_xz':[-17.7,49.0,-6.4,51.0],
                           'display_board':{'bounds_xyz':[[-7.65,.9,49.5],[-6.55,2.2,49.56]]},
                           'note':'Existing nutrient totes and a new original supported manifold/wash fixture; decorative, no new aquifer or interaction.'},
        'beds': [], 'channels': [], 'crop_sections': [],
        'props': [], 'plants': [], 'drifts': [], 'decals': [],
        'material_contract': {
            'structures':['VH_Ashlar','VH_AshlarRough','VH_Mortar','VH_PodiumSlab','VH_Steel','VH_PaintedSteel','WS_Deck','WS_CladTeal','WS_ContainerRust','WS_ClothBone'],
            'growing':['HY_Crop','HY_Soil','HY_PVC','HY_BlackPlastic','HY_ShadeCloth','HY_Hose','HY_Galv'],
            'rule':'Reuse existing full-detail Unity materials/textures, preserve CropAtlas alpha/custom normals. No texture downsampling or shipping-default changes.'},
        'unimplemented':['new supported paths/terrace and exposed-edge treatment','current combined terrain derivatives','north-wall render and collision opening','live head/route/old-loop checks','new crop/vendor/production mechanics'],
        'new_spend':0, 'new_residents':0, 'runtime_changes':[],
    }
    rng = random.Random(281128)
    for row,z in enumerate([58,66]):
        for col,x in enumerate([-42,-35,-28]):
            name=f'RaisedBed_{row}_{col}'
            bed={'name':name,'bounds_xz':[x,z,x+3,z+4], 'floor_y':0,'rim_y':.68,'soil_y':.56}
            d['beds'].append(bed)
            plants=[]
            for iz in range(8):
                for ix in range(6):
                    # Explicit gaps are recently harvested/being replanted, not a missing LOD.
                    if row==0 and col==1 and iz>=5:
                        continue
                    kind=['butter','chard','lollo','basil','cos','mint'][(col+row*2)%6]
                    plants.append({'kind':kind,'p':[x+.3+ix*.46+rng.uniform(-.015,.015),.56,z+.3+iz*.46+rng.uniform(-.015,.015)],
                                   'size':rng.uniform(.32,.40) if kind not in ['chard','basil','mint'] else rng.uniform(.3,.43),
                                   'yaw':rng.uniform(0,math.tau),'seed':rng.randrange(1000000)})
            d['crop_sections'].append({'name':'Crops_'+name,'source':name,'plants':plants})
    for row,z in enumerate([58.2,66.2]):
        for col,x in enumerate([-20,-10]):
            name=f'ChannelFrame_{row}_{col}'
            channel={'name':name,'bounds_xz':[x,z,x+6,z+3.6],'floor_y':0,'channel_top_y':.8,
                     'net_roof_y':3.15 if col==0 else 3.3,'channel_centers_z':[z+.55,z+1.65,z+2.75]}
            d['channels'].append(channel)
            plants=[]
            for rz,zz in enumerate(channel['channel_centers_z']):
                for ix in range(12):
                    plants.append({'kind':'butter' if (row+rz)%2==0 else 'cos',
                                   'p':[x+.4+ix*.47,.81,zz],'size':.19+.07*((ix+rz)%3)/2,
                                   'yaw':rng.uniform(0,math.tau),'seed':rng.randrange(1000000)})
            d['crop_sections'].append({'name':'Crops_'+name,'source':name,'plants':plants})
    d['trellis']={'name':'NorthTrellis','x':[-41.5,-24.5],'z':71.15,'floor_y':0,'top_y':2.65,
                  'posts_x':[-41.5,-38.5,-35.5,-33.0,-24.5],
                  'low_wire_spans_x':[[-41.5,-38.4],[-35.6,-24.5]],
                  'planter_spans_x':[[-41.0,-38.7],[-35.3,-24.9]],
                  'note':'North-edge cultivation support, not a district wall. Low wires/planters leave the west field-aisle gap open.'}
    for side,xs in enumerate([[-40.4,-39.2,-34.8,-33.6,-32.4],[-31.0,-29.6,-28.2,-26.8,-25.4]]):
        plants=[]
        for x in xs:
            plants.append({'kind':'tomato' if side==0 else 'bean','p':[x,.12,71.15],
                           'top_y':2.5,'size':.5,'yaw':0,'seed':rng.randrange(1000000)})
        d['crop_sections'].append({'name':f'Crops_Trellis_{side}','source':'NorthTrellis','plants':plants})

    # Mature paired vines use the same existing atlas/rigid botanical source;
    # keep the reserved field-aisle gap and explicit recently harvested bed.
    for section in d['crop_sections']:
        if not section['name'].startswith('Crops_Trellis_'):continue
        original=list(section['plants']);extra=[]
        for left,right in zip(original,original[1:]):
            if right['p'][0]-left['p'][0] > 1.5:continue
            item=dict(left);item['p']=[(left['p'][0]+right['p'][0])*.5,.12,71.15]
            item['seed']=(left['seed']+right['seed'])%1000000;extra.append(item)
        section['plants'].extend(extra)

    def prop(name,ident,x,z,kit='street',yaw=0,scale=1,y=.015,support=None):
        p={'name':name,'id':ident,'kit':kit,'p':[x,y,z],'yaw':yaw,'scale':scale}
        if support:p['support']=support
        d['props'].append(p)
    for row in [
        ('nursery west table','nursery_table',-37,49.45,'hydro'),
        ('nursery west potting bench','potting_bench',-39.5,49.35,'hydro'),
        ('nursery west hose reel','hose_reel',-40.3,50.3,'hydro'),
        ('nursery east table','nursery_table',-26,49.45,'hydro'),
        ('nursery east spare trays bench','potting_bench',-28.6,49.35,'hydro'),
        ('west nutrient storage','ibc_tote',-15.8,49.3,'hydro'),
        ('east nutrient storage','ibc_tote',-12.6,49.3,'hydro'),
        ('water dosing trolley','dosing_trolley',-17.2,50.0,'hydro',90),
        ('south compost working bays','compost_bays',-2.2,50.0,'hydro'),
        ('south compost spade','spade',.1,49.7,'hydro'),
        ('south saved soil sack','sack_tied_b',1.1,50.0),
        ('south harvest waiting crates','crate_lettuce',5.0,49.3,'hydro'),
        ('south harvest tomato basket','basket_tomato',6.0,50.3,'hydro'),
        ('packing return hand truck','hand_truck',5.2,59.3),
        ('packing floor reserve crate','crate_wood',14.5,59.5),
        ('packing counter lettuce','crate_lettuce',6.3,61.7,'hydro',0,1,.915,'HarvestPacking counter'),
        ('packing counter chard','crate_chard',13.3,61.7,'hydro',0,1,.915,'HarvestPacking counter'),
        ('packing counter herbs','basket_herbs',10.0,61.7,'hydro',0,1,.915,'HarvestPacking counter'),
        ('packing counter jug','nutrient_jug',11.2,61.7,'hydro',0,1,.915,'HarvestPacking counter'),
        ('harvest rest bench','bench_painted',17.8,59.5,'street',90),
        ('rest herbs basil','pot_basil',17.6,57.8,'hydro'),
        ('rest herbs mint','pot_mint',18.0,61.3,'hydro'),
        ('north harvest offwall table','picnic_table',10.0,68.4),
        ('north harvest returned baskets','basket_lidded',7.2,68.5),
        ('north harvest packed produce','crate_cos',13.2,68.5,'hydro'),
        ('north harvest herb planter','planter_short_planted',5.1,67.1),
        ('north rest herbs basil','pot_basil',16.8,68.8,'hydro'),
        ('north rest herbs mint','pot_mint',16.2,70.4,'hydro'),
        ('north returned can','watering_can',2.4,69.8),
        ('nursery planted pot','pot_chard',-23.1,49.5,'hydro'),
    ]:prop(*row)
    # More living planted containers around productive/rest pockets, not in lanes.
    for i,(x,z) in enumerate([(2,58.8),(2,61),(2,67),(5,70.5),(8,70.6),(11,70.6),(14,70.6),(18,66.8)]):
        prop(f'productive herb container {i}','pot_basil' if i%2==0 else 'pot_mint',x,z,'hydro')
    for i,(x,z) in enumerate([(-40.5,50.8),(-29.6,50.7),(-17.3,48.6),(-1.5,49.0),(5,59.5),(15,61.7),(17.7,57.6),(6,68.3)]):
        prop(f'caught work paper {i}','paper_a',x,z,yaw=i*39,scale=.75)
        d['plants'].append({'name':f'damp joint growth {i}','kind':'weed','p':[x,0,z+.2],
                            'scale':.6,'yaw':i*23,'normal':[0,1,0]})
        d['drifts'].append({'name':f'work pocket sand {i}','piece':'Sheet','p':[x,-.008,z], 'scale':.7,'yaw':i*29})
        d['decals'].append({'name':f'localized growing use {i}','mat':'weather','tile':3,'p':[x,.012,z],
                            'normal':[0,-1,0],'size':[1.8,1.3],'fade':.4})
    for name,x,y,z,n,poster in [
        ('water sharing rota',-7.1,1.55,49.567,[0,0,-1],'water'),
        ('packing repairs appeal',3.99,1.6,60.1,[1,0,0],'repair'),
        ('packing produce exchange',16.01,1.6,60.0,[-1,0,0],'karaveen')]:
        path=ROOT/'art/ward_residential_weathering_20261127/posters'/f'{poster}.png'
        w,h=struct.unpack('>II',path.read_bytes()[16:24])
        d['decals'].append({'name':name,'mat':'generated:'+poster,'p':[x,y,z],
                            'normal':n,'size':[.95*w/h,.95],'fade':.86})
    return d


def catalogue():
    street={}
    for name in ['ph-props.json','meshy-props.json','authored-props.json']:
        street.update(json.loads((SD_ROOT/name).read_text()))
    hydro=json.loads((HY_ROOT/'hy-manifest.json').read_text())['props']
    # Existing composite prefabs contain the real street container and hydro fill.
    for kind,container,prefix in [('crate','crate_yellow','fill_crate_'),('basket','basket_flat','fill_basket_'),('pot','pot_clay','fill_pot_')]:
        for ident,row in list(hydro.items()):
            if not ident.startswith(prefix):continue
            base=street[container]['size'];fill=row['size']
            hydro[kind+'_'+ident[len(prefix):]]={'size':[max(base[0],fill[0]),base[1]+fill[1],max(base[2],fill[2])],
                                               'footprint':[-max(base[0],fill[0])/2,max(base[0],fill[0])/2,-max(base[2],fill[2])/2,max(base[2],fill[2])/2],
                                               'source_composite':f'HY_{kind}_{ident[len(prefix):]}.prefab'}
    return {'street':street,'hydro':hydro}


def transformed_footprint(prop,row):
    footprint=row.get('footprint')
    if footprint is None:
        sx,_,sz=row['size'];footprint=[-sx/2,sx/2,-sz/2,sz/2]
    a,b,c,d=footprint;angle=math.radians(prop['yaw']);cs,sn=math.cos(angle),math.sin(angle)
    corners=[(prop['p'][0]+prop['scale']*(x*cs+z*sn),prop['p'][2]+prop['scale']*(-x*sn+z*cs)) for x in [a,b] for z in [c,d]]
    return [min(x for x,z in corners),min(z for x,z in corners),max(x for x,z in corners),max(z for x,z in corners)]


def segment_hits_box(a,b,bounds,radius):
    low=[bounds[0]-radius,bounds[1]-radius];high=[bounds[2]+radius,bounds[3]+radius]
    t0,t1=0.,1.
    for axis,k in enumerate([0,2]):
        delta=b[k]-a[k]
        if abs(delta)<1e-9:
            if a[k]<low[axis] or a[k]>high[axis]:return False
            continue
        lo,hi=sorted(((low[axis]-a[k])/delta,(high[axis]-a[k])/delta));t0=max(t0,lo);t1=min(t1,hi)
        if t0>=t1-1e-6:return False
    return True


def audit(layout):
    cat=catalogue();issues=[]
    for p in layout['props']:
        row=cat[p['kit']].get(p['id'])
        if not row:
            issues.append('missing prop '+p['id']);continue
        prefix='HY_' if p['kit']=='hydro' else 'SD_'
        folder='Hydroponics' if p['kit']=='hydro' else 'StreetDressing'
        prefab=ROOT/'unity/AthenHill/Assets/AthenHill/Prefabs'/folder/(prefix+p['id']+'.prefab')
        if not prefab.exists():issues.append('missing prefab '+str(prefab))
        p['footprint_world_xz']=bounds=transformed_footprint(p,row)
        if p.get('support') or p['id']=='paper_a':continue
        for route in layout['routes']:
            if route['name']=='Freight connection reservation':continue
            if any(segment_hits_box(a,b,bounds,route['width']/2) for a,b in zip(route['points'],route['points'][1:])):
                issues.append(f"prop approach overlap: {p['name']} / {route['name']}")
    for group in ['props','plants','drifts','decals','crop_sections']:
        names=[p['name'] for p in layout[group]]
        if len(names)!=len(set(names)):issues.append('duplicate names in '+group)
    for section in layout['crop_sections']:
        for plant in section['plants']:
            x,_,z=plant['p'];radius=.42 if plant['kind'] in ['tomato','bean'] else plant['size']*.55
            bounds=[x-radius,z-radius,x+radius,z+radius]
            for route in layout['routes']:
                if route['name']=='Freight connection reservation':continue
                if any(segment_hits_box(a,b,bounds,route['width']/2) for a,b in zip(route['points'],route['points'][1:])):
                    issues.append('crop approach overlap: '+section['name']+' / '+route['name'])
                    break
    return {'status':'source-layout check only','issues':issues,
            'prop_count':len(layout['props']),'crop_sections':len(layout['crop_sections']),
            'crop_plant_count':sum(len(s['plants']) for s in layout['crop_sections']),
            'scope':'Existing prefab/manifest IDs, non-centered footprints, crop foliage buffers and conservative horizontal route reservations. No author execution, final mesh bounds, terrain/physics/headroom/performance certification.'}


def main():
    layout=make_layout();review=audit(layout)
    (HERE/'layout-draft.json').write_text(json.dumps(layout,indent=2)+'\n')
    (HERE/'source-layout-audit.json').write_text(json.dumps(review,indent=2)+'\n')
    print(json.dumps(review))
    if review['issues']:raise SystemExit(1)


if __name__=='__main__':main()
