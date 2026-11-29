"""Inspect GLB for external dependencies and verify the painted materials."""
from pathlib import Path
import json
import struct

revision=Path(__file__).resolve().parents[1]
path=revision/'export/road-hauler-r3.glb'
with path.open('rb') as file:
    magic,ver,size=struct.unpack('<4sII',file.read(12))
    length,kind=struct.unpack('<I4s',file.read(8))
    doc=json.loads(file.read(length))
    binary_size,binary_tag=struct.unpack('<I4s',file.read(8))
    assert file.tell()+binary_size==size==path.stat().st_size
assert magic==b'glTF' and ver==2 and kind==b'JSON' and binary_tag==b'BIN\0'
assert not any('uri' in b for b in doc['buffers'])
assert all('bufferView' in i and 'uri' not in i for i in doc['images'])
new=[m for m in doc['materials'] if m['name'].startswith('RH_R3_')]
assert len(new)==12 and all('baseColorTexture' in m['pbrMetallicRoughness'] for m in new)
report={'fileBytes':size,'embeddedImages':len(doc['images']),'paintVariants':len(new),
        'externalDependencies':0,'animations':[a.get('name') for a in doc['animations']]}
(revision/'review/portability.json').write_text(json.dumps(report,indent=2))
