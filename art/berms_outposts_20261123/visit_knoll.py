"""Walk from the original relay approach through the test house and both doors."""
import asyncio
from visit_views import inspect, photograph


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_relay_knoll")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    stops=[("east of the scrap",-310.6,15.7),("north apron",-321,22),
           ("approach from the relay",-328.8,23.1),("south of the cooler",-331,21.7),
           ("clear of the transformer",-337.45,23),("front ramp",-337.25,26.15),
           ("past the sliding door",-337.25,29.23),("bench aisle",-337.39,32.48),
           ("chart shelf",-336.40,33.04),("cable frame",-337.64,31.70),
           ("side passage",-335.05,33.28),("out the side door",-331.80,33.28),
           ("return across the threshold",-335.29,33.28)]
    for name,x,z in stops:
        await command("heal")
        pos=await walk_to(x,z)
        results["walk"][name]=pos
        if name=="approach from the relay":
            await inspect(run,command,"knoll-approach",(-336.3,2.73,30.3))
            await photograph(run,command,display,"knoll-approach",2)
        if name=="clear of the transformer":
            await inspect(run,command,"sliding-door",(-336.94,2.52,28.48))
            await photograph(run,command,display,"sliding-door")
            await command("timeSet",hour=8.25)
            await asyncio.sleep(1)
            await photograph(run,command,display,"door-in-morning")
            await command("timeSet",hour=13)
        if name=="bench aisle":
            await inspect(run,command,"line-test-bench",(-337.00,2.27,34.27))
            await photograph(run,command,display,"line-test-bench")
            await inspect(run,command,"bridge-meters",(-337.44,2.21,34.10))
            await photograph(run,command,display,"bridge-meters",5)
        if name=="chart shelf":
            await inspect(run,command,"clock-chart",(-336.32,2.85,34.30))
            await photograph(run,command,display,"clock-chart",5)
            await command("timeSet",hour=20.5)
            await asyncio.sleep(1)
            await photograph(run,command,display,"chart-at-dusk",5)
            await command("timeSet",hour=13)
        if name=="cable frame":
            await inspect(run,command,"north-loop",(-339.01,2.10,31.7))
            await photograph(run,command,display,"north-loop",2)
        if name=="out the side door":
            await inspect(run,command,"side-of-the-house",(-336.60,2.74,32.24))
            await photograph(run,command,display,"side-of-the-house")
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
