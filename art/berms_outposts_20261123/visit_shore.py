"""Walk beneath the South Ridge arch and inspect the four exposed bedding planes."""
import asyncio

from desktop_input import focus
from visit_views import inspect, photograph


async def visit(run, command, walk_to, results):
    await command("timePause",paused=True)
    await command("goto",landmark="berms_south_ridge")
    for hour in (13,20.5):
        await command("timeSet",hour=hour)
        await command("view",camera="cam_bo_ridge_shore")
        await asyncio.sleep(.85)
        await run.capture(f"shore-overview-{hour}")
    await command("timeSet",hour=13)
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    display=focus()
    steps=[
        ("ridge approach",-338.6,-177.8),("arch approach",-341.0,-185.2),
        ("wind window",-344.72,-191.33),("through the arch",-345.06,-196.17),
        ("beyond the arch",-346.63,-198.92),("carbon frond",-347.68,-201.78),
        ("around the shale",-349.6,-204.35),("fan leaf",-352.78,-205.83),
        ("behind the frond bed",-348.86,-207.34),("burrow cast",-344.01,-206.56),
        ("ripple hollow",-343.23,-204.34),("east of the ripples",-338.64,-204.62),
        ("around the ledge",-338.66,-200.10),("low northern edge",-341.35,-199.42),
        ("ripple toe",-341.85,-200.73),("ripple crest",-342.1,-201.79),
        ("off the ripples",-342.0,-199.91),("return under the arch",-345.06,-196.17),
        ("back at the entrance",-344.72,-191.33)
    ]
    views={
        "wind window":(-346.0,-195.0,2.15),
        "carbon frond":(-346.95,-204.15,.79),
        "fan leaf":(-351.90,-208.10,.49),
        "burrow cast":(-342.75,-207.90,.42),
        "ripple hollow":(-341.78,-201.91,.30)
    }
    results["shoreWalk"]={}
    for name,x,z in steps:
        pos=await walk_to(x,z)
        results["shoreWalk"][name]=pos
        if name in ("beyond the arch","behind the frond bed","off the ripples"):
            await command("heal")
        if name in views:
            tx,tz,h=views[name]
            stem=name.replace(" ","-")
            await inspect(run,command,stem,(tx,pos[1]+h,tz))
            await photograph(run,command,display,stem)
            if name=="carbon frond":
                await command("timeSet",hour=20.5)
                await inspect(run,command,"carbon-frond-dusk",(tx,pos[1]+h,tz))
                await command("timeSet",hour=13)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
