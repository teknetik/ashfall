"""Read-only account views used to find out how a music generation is billed (no paid calls).

python3 art/music_mix_20261124/tools/eleven_usage.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleven_music import api  # noqa: E402

sub = json.loads(api('/v1/user/subscription')[0])
print('subscription:', json.dumps(sub, indent=1)[:3000])
now = int(time.time() * 1000)
for q in ('breakdown_type=product_type', 'breakdown_type=model', 'breakdown_type=none'):
    try:
        data = json.loads(api(f'/v1/usage/character-stats?start_unix={now - 3 * 86400000}&end_unix={now}&aggregation_interval=hour&{q}')[0])
        print(q, json.dumps(data)[:3000])
    except Exception as exc:
        print(q, 'error', exc)
