"""fal photographic repaint on fixed head views; two bounded attempts and the existing alignment gate."""
import concurrent.futures,json,subprocess,sys,urllib.request
from pathlib import Path
from PIL import Image
import fal_run as F
H=Path(__file__).resolve().parent
WHO={'grower':'a fictional woman about 42, dark-brown skin, brown eyes and short coiled black hair',
     'mender':'a fictional man about 51, warm olive skin, brown eyes, short grey hair and a neatly trimmed grey beard',
     'child_a':'a fictional boy about eight, dark-brown skin, normally sized brown eyes and short coiled black hair; natural child skin, no adult wrinkles or makeup',
     'child_b':'a fictional girl about ten, warm olive skin, normally sized dark-brown eyes and short brown hair; natural child skin, no adult wrinkles or makeup'}
ALIGN=H.parents[1]/'art/npc_rebuild_20261122/face/align.py'

def run(name):
    d=H/'production/face'/name;d.mkdir(parents=True,exist_ok=True)
    panel=Image.open(H/f'concept/{name}/panel_front.png').convert('RGB');w,h=panel.size;side=int(h*(.235 if name.startswith('child') else .20))
    panel.crop(((w-side)//2,int(h*.01),(w+side)//2,int(h*.01)+side)).resize((1024,1024)).save(d/'ref.png')
    records={}
    for view in ['front','left45','right45']:
        im=Image.open(d/f'view_{view}.png').convert('RGBA');bg=Image.new('RGBA',im.size,(128,128,128,255));bg.alpha_composite(im);bg.convert('RGB').save(d/f'in_{view}.png')
        prompt=(f'Image 1 is an unlit base-colour render of the head of {WHO[name]}. Repaint only its surface as a photographic skin and hair texture. '
                'Keep it pixel aligned: identical camera, framing, head angle, silhouette, position and size of every feature and flat grey background. '
                'Do not turn, reshape, zoom, move or crop the head. Keep the exact view. Natural clear eyes, realistic lids and lips, individual hair strands and eyebrows; remove smeared or milky texture artefacts. '
                'This is diffuse albedo under shadowless flat lighting: no highlights, directional shadows, rim light, depth of field or lettering. ')
        refs=[F.uri(d/f'in_{view}.png')]
        if view=='front':prompt+='Image 2 supplies the same fictional person’s facial identity and skin colouring only; keep Image 1’s geometry and camera.';refs.append(F.uri(d/'ref.png'))
        else:prompt+='The head MUST remain at exactly the supplied three-quarter angle, looking where the head points, without facing the camera.'
        (d/f'prompt_{view}.txt').write_text(prompt)
        for attempt in range(2):
            out=d/f'candidate_{view}_{attempt}.png'
            if not out.exists():
                result=F.job(f'production:face:{name}:{view}:{attempt}','fal-ai/nano-banana-pro/edit',dict(prompt=prompt,image_urls=refs,aspect_ratio='1:1',resolution='2K',output_format='png',num_images=1),.15)
                (d/f'result_{view}_{attempt}.json').write_text(json.dumps(result,indent=1));urllib.request.urlretrieve(result['images'][0]['url'],out)
            p=subprocess.run([sys.executable,str(ALIGN),str(d/f'view_{view}.png'),str(out)],capture_output=True,text=True)
            records[view]={'attempt':attempt,'aligned':p.returncode==0,'measurement':p.stdout.strip()};print(name,view,records[view],flush=True)
            if p.returncode==0:
                (d/f'out_{view}.png').write_bytes(out.read_bytes());break
        (d/'alignment.json').write_text(json.dumps(records,indent=1))
    print('FACE_REPAINT_READY',name,flush=True)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,sys.argv[1:] or list(WHO)))
