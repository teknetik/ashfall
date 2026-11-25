"""Dump the account billing fields that could show pay-as-you-go usage (no key printed)."""
import json
import time

import generate as g

data, _ = g.call('/v1/user/subscription')
s = json.loads(data)
for k in ('next_invoice', 'open_invoices'):
    s.pop(k, None)
print('subscription:', json.dumps(s, indent=1)[:3000])
now = int(time.time() * 1000)
for path in [f'/v1/usage/character-stats?start_unix={now - 86400000}&end_unix={now}&breakdown_type=product_type',
             f'/v1/usage/character-stats?start_unix={now - 86400000}&end_unix={now}&aggregation_interval=hour']:
    try:
        d, _ = g.call(path)
        print(path.split('?')[0], json.dumps(json.loads(d))[:1500])
    except RuntimeError as e:
        print(path.split('?')[0], 'ERR', str(e)[:300])
