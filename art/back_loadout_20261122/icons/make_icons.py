#!/usr/bin/env python3
"""Back loadout item icons (22 Nov 2026): OpenAI gpt-image-2 in the Ward inventory icon style
(art/field_supply_20261005/icons/prompts.json), each from its concept panel so the icon matches the model, then fitted
to the 192 x 192 UI canvas in UI/Art/<icon>.png (meta copied from scrap.png.meta with a fresh guid).

  make_icons.py [icon ...]     default: every icon without a PNG yet
"""
import base64, json, subprocess, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2] / 'unity/AthenHill/Assets/AthenHill/UI/Art'
ENV = Path.home() / 'code/ao2/.env'
KEY = next(l.split('=', 1)[1].strip().strip('"\'') for l in ENV.read_text().splitlines() if l.startswith('OPENAI_API_KEY='))
STYLE = ("Ward inventory item illustration: painterly realistic game icon, one object, three-quarter view, soft studio "
         "key light from the upper left, worn materials with sand-tan dust and grime at edges, restrained cyan/amber "
         "accents, isolated on a perfectly flat pure white (#ffffff) background with no gradient and no floor, no text, no logos, no lettering, square 1024x1024. Exactly one "
         "complete centred item filling about 75 percent of the square, readable silhouette at 56-128 pixels, no shadow "
         "outside the object, no border.")
# icon id -> (concept panel or None, item description)
ICONS = {
    'webbing-belt': ('webbing_belt', 'The sand-coloured tactical battle belt from the reference, buckled in a loop, with its empty holster and pouch loops.'),
    'belt-holster': ('belt_holster', 'The empty dark olive moulded pistol holster from the reference, with its retention strap.'),
    'belt-med-pouch': ('belt_med_pouch', 'The small olive belt medkit pouch from the reference with its plain green stripe and velcro flap.'),
    'belt-cell-pouch': ('belt_cell_pouch', 'The upright cylindrical belt pouch from the reference holding a nano cell with a faint cyan glowing top.'),
    'rifle-sling': (None, 'A two-point padded rifle sling in olive webbing, loosely coiled, with dull steel swivel clips and a sliding adjuster buckle.'),
    'ifak-pouch': ('molle_ifak_pouch', 'The coyote-tan rip-away first aid pouch from the reference, with its plain green stripe and pull handles.'),
    'mag-pouch': ('molle_mag_pouch', 'The olive double magazine pouch from the reference, two nano cells with faint cyan ends standing in it.'),
    'utility-pouch': ('molle_utility_pouch', 'The boxy olive utility pouch from the reference, buckled flap and slip pocket.'),
    'rifle-scabbard': ('pack_rifle_scabbard', 'The long tapered dark-grey rigid rifle scabbard from the reference, shown diagonally across the square.'),
    'patrol-pack': ('warden_patrol_pack', 'The coyote-tan Warden patrol pack from the reference, MOLLE webbing grid on its face, hip belt.'),
    'assault-ruck': ('warden_assault_ruck', 'The large olive and dark-grey Warden assault ruck from the reference, external alloy frame, full MOLLE, small cyan buckle light.'),
}


# icons whose outline encloses backdrop (the belt's loop): near-white is cleared everywhere, not only from the corners
ENCLOSED = {'webbing-belt'}


def request(icon):
    panel, text = ICONS[icon]
    prompt = STYLE + ' Item: ' + text
    if panel:
        b = uuid.uuid4().hex; parts = []
        for k, v in (('model', 'gpt-image-2'), ('prompt', prompt), ('size', '1024x1024'), ('quality', 'high'), ('n', '1')):
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        p = HERE.parent / f'concept/{panel}/panel_front.png'
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="{p.name}"\r\nContent-Type: image/png\r\n\r\n'.encode() + p.read_bytes() + b'\r\n')
        parts.append(f'--{b}--\r\n'.encode())
        return urllib.request.Request('https://api.openai.com/v1/images/edits', b''.join(parts),
                                      {'Authorization': 'Bearer ' + KEY, 'Content-Type': f'multipart/form-data; boundary={b}'}), prompt, panel
    body = json.dumps(dict(model='gpt-image-2', prompt=prompt, size='1024x1024', quality='high', n=1)).encode()
    return urllib.request.Request('https://api.openai.com/v1/images/generations', body,
                                  {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}), prompt, None


def make(icon):
    out = HERE / f'{icon}.png'
    if not out.exists():
        req, prompt, panel = request(icon)
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f'{icon}: OpenAI {e.code} {e.read().decode("utf8", "replace")[:300]}')
        out.write_bytes(base64.b64decode(d['data'][0]['b64_json']))
        rec = HERE / 'prompts.json'; r = json.loads(rec.read_text()) if rec.exists() else {}
        r[icon] = dict(model='gpt-image-2', reference=panel, prompt=prompt, usage=d.get('usage'), created=time.strftime('%FT%T'))
        rec.write_text(json.dumps(r, indent=1))
    fitted = HERE / f'{icon}.192.png'
    # gpt-image-2 has no transparent output: the flat white backdrop is flood-filled out from the four corners
    cut = HERE / f'{icon}.cut.png'
    subprocess.run(['magick', str(out), '-alpha', 'set', '-fuzz', '7%', '-fill', 'none',
                    '-draw', 'color 0,0 floodfill', '-draw', 'color 1023,0 floodfill', '-draw', 'color 0,1023 floodfill',
                    '-draw', 'color 1023,1023 floodfill', *(['-transparent', 'white'] if icon in ENCLOSED else []),
                    '-channel', 'A', '-morphology', 'Erode', 'Disk:1', '+channel', str(cut)], check=True)
    subprocess.run(['magick', str(cut), '-trim', '+repage', '-filter', 'Lanczos', '-resize', '176x176', '-background', 'none',
                    '-gravity', 'center', '-extent', '192x192', '-strip', f'PNG32:{fitted}'], check=True)
    (ART / f'{icon}.png').write_bytes(fitted.read_bytes())
    meta = ART / f'{icon}.png.meta'
    if not meta.exists():
        t = (ART / 'scrap.png.meta').read_text().split('\n')
        meta.write_text('\n'.join(f'guid: {uuid.uuid4().hex}' if l.startswith('guid: ') else l for l in t))
    print('icon', icon)


if __name__ == '__main__':
    for i in sys.argv[1:] or [k for k in ICONS if not (HERE / f'{k}.png').exists()]:
        make(i)
