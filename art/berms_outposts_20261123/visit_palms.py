"""Approach the wash culvert on foot and follow the exposed bank to the fan palms."""
import asyncio
from visit_views import inspect, photograph


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_waystation")
    await command("heal")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["washWalk"]={}
    stops=[("south of the trail",-250,49),("east approach",-266,46),
           ("before the crossing",-276.7,46.2),("south bank",-280.0,37.1),
           ("around the culvert",-287.4,37.0),("palms from the bank",-290.35,41.9),
           ("where the fruit fell",-294.09,46.30),("under the crowns",-295.36,46.53),
           ("young fans",-292.62,47.15)]
    for name,x,z in stops:
        pos=await walk_to(x,z)
        results["washWalk"][name]=pos
        if name=="before the crossing":
            await inspect(run,command,"crossing-and-palms",(-290.3,1.52,45.6))
            await photograph(run,command,display,"crossing-and-palms",2)
        if name=="palms from the bank":
            await inspect(run,command,"old-fan-palms",(-296.15,1.64,48.1))
            await photograph(run,command,display,"old-fan-palms",2)
            await command("timeSet",hour=17.5)
            await asyncio.sleep(1)
            await photograph(run,command,display,"palms-low-sun",2)
            await command("timeSet",hour=13)
        if name=="where the fruit fell":
            await inspect(run,command,"windfall",(-294.61,-1.075,47.04))
            await photograph(run,command,display,"windfall",4)
        if name=="under the crowns":
            await inspect(run,command,"below-the-crowns",(-295.48,2.65,48.24))
            await photograph(run,command,display,"below-the-crowns")
        if name=="young fans":
            await inspect(run,command,"young-fans",(-292.85,-.64,48.50))
            await photograph(run,command,display,"young-fans",3)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
