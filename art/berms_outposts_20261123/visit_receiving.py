"""Native walk through the Tube receiving shed and back to the existing conduit salvage."""
import asyncio

from visit_views import inspect


async def visit(run, command, walk_to, results):
    await command('timePause', paused=True)
    await command('goto', landmark='berms_tube_pylon')
    for hour in (13, 20.5):
        await command('timeSet', hour=hour)
        await command('view', camera='cam_bo_tube_receiving')
        await asyncio.sleep(.85)
        await run.capture(f'receiving-shed-{hour}')
    await command('timeSet', hour=13)
    await command('heal')
    await command('view', camera='follow')
    await command('cameraBoom', boom=0)
    route = [
        ('east verge', -411, -106.5), ('below the wreck', -416.9, -111.8),
        ('south of the broken coupling', -430.5, -112.45), ('east of the shed', -433.85, -111.72),
        ('shed approach', -435.4, -109.1), ('threshold', -436.54, -110.7),
        ('under the vault', -437.15, -112.8), ('membranes', -437.62, -113.43),
        ('barrow', -437.20, -114.24), ('far opening', -438.24, -117.15),
        ('return through the shed', -437.21, -112.85), ('roller bed', -436.63, -110.12),
        ('between capsule and coupling', -435.12, -106.9), ('north of the capsule', -434.81, -102.7),
        ('towards the conduit', -433.35, -99.4), ('old salvage', -432.44, -96.03)
    ]
    targets = {
        'under the vault': (-437.97, -116.40, 2.06),
        'membranes': (-438.91, -114.24, .64),
        'barrow': (-436.20, -114.76, .87),
        'roller bed': (-438.22, -110.87, .81),
        'old salvage': (-431.7, -94.67, .47)
    }
    results['receivingWalk'] = {}
    for name,x,z in route:
        pos = await walk_to(x,z)
        results['receivingWalk'][name] = pos
        if name in ('south of the broken coupling','far opening','towards the conduit'):
            await command('heal')
        if name in targets:
            tx,tz,h = targets[name]
            await inspect(run,command,name.replace(' ','-'),(tx,pos[1]+h,tz))
    snap=run.read('snapshot.json')
    results['salvagePrompt']=snap['interaction']['prompt']
    assert 'conduit' in results['salvagePrompt'].lower(), results['salvagePrompt']
    assert snap['camera']['firstPerson']
    results['passed']=True
