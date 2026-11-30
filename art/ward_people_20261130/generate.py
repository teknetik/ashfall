"""Generate one reference, original 4K model and animated human rig per Ward adult."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'karaveen_dock_workers_20261128/source'))
import fal_client as fal

fal.LEDGER = HERE / 'fal_ledger.json'
fal.CAP = 17.50
PEOPLE = json.loads((HERE / 'people.json').read_text())
COMMON = (
    "One original photorealistic adult human game character for Ward, a surviving, working oasis city "
    "on the desert planet Tir. Photographic studio wardrobe reference, sharply resolved natural face, "
    "skin pores and believable fabric weights, visibly worn and mended work clothes. "
    "Single full-length straight-on FRONT view of the whole person alone in a symmetrical neutral A-pose, "
    "arms straight and angled 30 degrees away from sides, palms angled forwards, separated fingers, feet "
    "shoulder width apart, face looking straight ahead. Show crown to boot soles including both hands "
    "with a small margin on all sides, subject fills frame vertically. Matte neutral light gray backdrop, "
    "even diffuse illumination. No additional views, labels, logos, other objects, floor line or cast shadow. "
    "Empty hands, nothing hanging from the body, cloth close to the limbs, practical sci-fi design. "
)
UNIFORM = (
    "Ward city watch visual uniform: dusty indigo textile, charcoal trousers, salvaged matte slate "
    "armour pieces, a broad pale ochre armband on the left upper arm with two parallel dark-blue bars, "
    "one small ochre square tab on the left chest. Face uncovered, grounded municipal guard on foot. "
    "No weapons, modern police lettering, painted camouflage, fantasy decoration or glowing trim. "
)

def record(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')

def fetch(url, path):
    if path.exists():
        return
    partial = path.with_suffix(path.suffix + '.part')
    with urllib.request.urlopen(url, timeout=240) as src, partial.open('wb') as out:
        shutil.copyfileobj(src, out)
    os.replace(partial, path)

def run(person, stage):
    dest = HERE / person['id']
    dest.mkdir(exist_ok=True)
    if stage == 'reference':
        prompt = COMMON + (UNIFORM if person['group'] == 'guard' else '') + person['look']
        body = dict(prompt=prompt, aspect_ratio='2:3', resolution='2K', num_images=1, output_format='png')
        endpoint, price = 'fal-ai/nano-banana-pro', .15
    elif stage == 'model':
        body = dict(image_urls=[fal.uri(dest/'reference.png')], tier='Gen-2.5-High',
                    quality_mesh_option='150K Triangle', material='PBR', TAPose=True,
                    geometry_file_format='glb', addons={'high_pack':True},
                    texture_delight=True, preview_render=True)
        endpoint, price = 'fal-ai/hyper3d/rodin/v2.5', 1.20
    else:
        src = json.loads((dest/'model-result.json').read_text())['model_mesh']['url']
        body = dict(model_url=src, bone_template='human', skinning_method='core',
                    animation_presets=['human_000090','human_000093','human_000089'],
                    in_place=True, geometry_file_format='glb')
        endpoint, price = 'hyper3d/rigging', .40
    options = dict(body)
    if stage == 'model':
        options['image_urls'] = ['reference.png']
    record(dest/f'{stage}-options.json', options)
    output = dest/f'{stage}-result.json'
    if not output.exists():
        record(output, fal.job(f"{stage}:{person['id']}:v1", endpoint, body, price))
    result = json.loads(output.read_text())
    if stage == 'reference':
        fetch(result['images'][0]['url'], dest/'reference.png')
    elif stage == 'model':
        fetch(result['model_mesh']['url'], dest/'original.glb')
        for asset in result.get('textures',[]):
            fetch(asset['url'], dest/Path(asset['file_name']).name)
    else:
        fetch(result['rigged_character_glb']['url'], dest/'rigged.glb')
        for clip in result['animations']:
            fetch(clip['animation_glb']['url'], dest/(clip['action_id']+'.glb'))
    print(person['id'], stage, 'ready', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=('reference','model','rig'))
    parser.add_argument('person', choices=[p['id'] for p in PEOPLE])
    args = parser.parse_args()
    run(next(p for p in PEOPLE if p['id']==args.person), args.stage)
