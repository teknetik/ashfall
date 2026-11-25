"""Confirm the ElevenLabs key appears in no file in this folder (prints file names only, never the key)."""
from pathlib import Path

import generate

key = generate.key()
here = Path(__file__).resolve().parent
hits = [str(p.relative_to(here)) for p in here.rglob('*') if p.is_file() and key.encode() in p.read_bytes()]
print('files containing the key:', hits or 'none')
