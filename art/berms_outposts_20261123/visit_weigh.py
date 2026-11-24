"""Walk the rails, visit the scale house and read the ticket for the stranded wagon."""
import asyncio
from desktop_input import key
from visit_views import inspect,photograph,photograph_baseline


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_first_contact")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    route=[("service road",-130.9,33.4),("past the boulder",-131.1,42.4),
           ("toward Northgate",-124.6,51.2),("east of the heap",-122.9,62.4),
           ("yard approach",-127.65,69.2),("trackside",-131.6,71.7),
           ("between the running rails",-132.8,76.08),("over the live deck",-135.05,75.11),
           ("beside the hatch",-134.35,78.1),("by the ticket",-134.4,78.30),
           ("around the office",-131.95,79.42),("ramp toe",-132.72,81.8),
           ("inside the office",-134.92,80.89),("at the scale",-135.79,79.98),
           ("back through the door",-133.51,81.46),("clear of the ramp",-132.61,81.95),
           ("north of the office",-133.42,83.36),("behind the office",-137.22,83.62),
           ("west of the office",-139.56,80.50),("check weights",-138.95,78.04)]
    for name,x,z in route:
        await command("heal")
        pos=await walk_to(x,z)
        results["walk"][name]=pos
        if name=="yard approach":
            await inspect(run,command,"northgate-yard",(-137.8,.53,76.75))
            await photograph(run,command,display,"northgate-yard",2)
            results["outpostArtComparison"]=await photograph_baseline(run,command,display,"northgate-yard-baseline",2)
            await command("timeSet",hour=8.25)
            await asyncio.sleep(.65)
            await photograph(run,command,display,"northgate-yard-morning",2)
            await command("timeSet",hour=13)
        if name=="trackside":
            await inspect(run,command,"scales-and-wagon",(-136.41,.54,77.35))
            await photograph(run,command,display,"scales-and-wagon")
        if name=="between the running rails":
            await inspect(run,command,"rail-deck",(-136.30,-.99,74.6))
            await photograph(run,command,display,"rail-deck")
        if name=="beside the hatch":
            await inspect(run,command,"ticket-window",(-135.49,.42,78.92))
            await photograph(run,command,display,"ticket-window")
        if name=="by the ticket":
            await inspect(run,command,"wagon-twelve-ticket",(-134.75,.31,79.26))
            await photograph(run,command,display,"wagon-twelve-ticket",7)
            await command("timeSet",hour=20.5)
            await asyncio.sleep(.65)
            await photograph(run,command,display,"ticket-under-lamp",7)
            await command("timeSet",hour=13)
        if name=="ramp toe":
            await inspect(run,command,"scale-house-entry",(-136.046,.84,80.371))
            await photograph(run,command,display,"scale-house-entry")
        if name=="at the scale":
            await inspect(run,command,"weigh-beam",(-136.54,.48,80.69))
            await photograph(run,command,display,"weigh-beam",2)
        if name=="check weights":
            await inspect(run,command,"check-weights",(-138.41,-.67,78.9))
            await photograph(run,command,display,"check-weights",4)
    await command("timeSet",hour=16.25)
    await asyncio.sleep(.75)
    await inspect(run,command,"wagon-from-weights",(-140.0,.07,73.0))
    await photograph(run,command,display,"wagon-from-weights",2)
    for name,x,z in [("back past the weights",-139.56,80.50),("behind the shuttered bay",-137.22,83.62),
                     ("around the roof lantern",-133.42,83.36),("outside the ramp",-131.5,82.5),
                     ("east of the rails",-126.8,78.2),("return to the original yard",-124.8,70.25),
                     ("along the east aisle",-125.1,65.32),("at the old scrap heap",-128.60,65.26)]:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
    await inspect(run,command,"scrap-heap-prompt",(-129.95,-.64,65.26))
    prompt=run.read("snapshot.json")["interaction"]["prompt"]
    assert "scrap heap" in prompt.lower(),prompt
    key(display,"e",True)
    try:await asyncio.sleep(.12)
    finally:key(display,"e",False)
    for _ in range(55):
        await asyncio.sleep(.15)
        if run.read("snapshot.json")["session"]["state"]=="Loot":break
    assert run.read("snapshot.json")["session"]["state"]=="Loot"
    await run.capture("existing-heap-open")
    caches=run.read("crafting.json")["caches"]
    cache=next(c for c in caches if "heap" in c["source"].lower() and c["stacks"]>0)
    results["existingLoot"]={"prompt":prompt,"source":cache["source"],"stacks":cache["stacks"]}
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
