"""Follow the belt to its transfer hopper, pass behind the hood and look into the dust skip."""
import asyncio
from desktop_input import key
from visit_views import inspect,photograph


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="nextlevel_reaper_den")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    stops=[("east of the den",-225.6,139),("past the dismantling yard",-228.7,151.6),
           ("below the belt",-235.5,155.2),("north side of the belt",-239.5,160.1),
           ("conveyor and cyclone",-245.85,164.0),("behind the hopper",-251.1,162.4),
           ("under the duct",-253.42,160.60),("west side of the frame",-258.30,159.18),
           ("open exhaust end",-259.8,155.12),("front of the skip",-256.04,153.99),
           ("skip handle",-256.02,154.63),("return along the south aisle",-253.4,153.52)]
    for name,x,z in stops:
        await command("heal")
        pos=await walk_to(x,z)
        results["walk"][name]=pos
        if name=="conveyor and cyclone":
            await inspect(run,command,"conveyor-and-cyclone",(-251.25,3.36,157.75))
            await photograph(run,command,display,"conveyor-and-cyclone")
        if name=="behind the hopper":
            await inspect(run,command,"transfer-hood",(-252.10,4.69,158.60))
            await photograph(run,command,display,"transfer-hood")
        if name=="open exhaust end":
            await inspect(run,command,"broken-exhaust",(-257.10,6.81,156.03))
            await photograph(run,command,display,"broken-exhaust",3)
        if name=="front of the skip":
            await inspect(run,command,"separator-and-skip",(-256.0,2.60,156))
            await photograph(run,command,display,"separator-and-skip")
        if name=="skip handle":
            await inspect(run,command,"collected-fines",(-256.0,1.29,155.82))
            await photograph(run,command,display,"collected-fines",4)
    for name,x,z in [("past the head of the line",-253.7,148.0),("clear of the scrap piles",-251.2,143.5),
                     ("around the cradle",-248.7,144.8),("yard aisle",-244.8,143.3),
                     ("original cargo strongbox",-243.30,139.26)]:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
        if name=="past the head of the line":
            await inspect(run,command,"dust-plant-from-yard",(-254.0,3.50,156.7))
            await photograph(run,command,display,"dust-plant-from-yard")
        if name=="clear of the scrap piles":
            await inspect(run,command,"whole-dust-line",(-251.4,3.36,156.8))
            await photograph(run,command,display,"whole-dust-line",2)
            await command("timeSet",hour=16.5)
            await asyncio.sleep(.8)
            await photograph(run,command,display,"dust-line-late",2)
            await command("timeSet",hour=13)
    await inspect(run,command,"strongbox-prompt",(-242.44,.80,138.27))
    prompt=run.read("snapshot.json")["interaction"]["prompt"]
    assert "strongbox" in prompt.lower(),prompt
    key(display,"e",True)
    try:await asyncio.sleep(.12)
    finally:key(display,"e",False)
    for _ in range(45):
        if run.read("snapshot.json")["session"]["state"]=="Loot":break
        await asyncio.sleep(.15)
    assert run.read("snapshot.json")["session"]["state"]=="Loot"
    await run.capture("existing-strongbox-open")
    caches=run.read("crafting.json")["caches"]
    opened=next(c for c in caches if "strongbox" in c["source"].lower() and c["stacks"]>0)
    results["existingLoot"]={"prompt":prompt,"source":opened["source"],"stacks":opened["stacks"]}
    key(display,"Escape",True)
    try:await asyncio.sleep(.1)
    finally:key(display,"Escape",False)
    await asyncio.sleep(.3)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
