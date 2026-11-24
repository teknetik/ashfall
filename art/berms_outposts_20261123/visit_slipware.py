"""Reach the rear of the Karaveen carriage, inspect the cargo, then open the old spilled crates."""
import asyncio
from desktop_input import key
from visit_views import inspect,photograph


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13.75)
    await command("goto",landmark="berms_caravan")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["walk"]={}
    route=[("east verge",-190.3,70.5),("beside the wreck",-189.9,76.7),
           ("north of the tyre",-194.2,81.8),("behind the repair yard",-199.3,83.2),
           ("toward the weighing frame",-202.1,86.83),("north side of the wagon",-204.0,90.1),
           ("around the carriage",-208.3,91.25),("first sight of the fly",-212.0,92.55),
           ("above the trestle",-214.25,92.08),("the end of the trestle",-215.8,92.39),
           ("outside the fly",-217.87,91.96),("at the nested bowls",-216.62,90.88),
           ("at the two water jars",-217.44,89.35),("back step",-218.40,90.12),
           ("around the unpacked cargo",-219.07,89.07),("the broken jar",-219.14,87.86),
           ("left of the shards",-218.81,86.70),("at the woven hamper",-217.05,86.35),
           ("between the trestle and wagon",-215.02,87.58),("toward the old crates",-215.30,83.86),
           ("beside the wagon crib",-215.55,80.6),("clear of the basket",-215.07,78.4),
           ("at the original cargo",-214.63,76.08)]
    views={
        "first sight of the fly":("carriage-and-unpacking-fly",-215.52,89.62,1.44,1),
        "outside the fly":("packed-ware-on-the-trestle",-215.96,89.55,1.48,1),
        "at the nested bowls":("nested-slip-bowls",-215.63,90.27,1.24,1),
        "at the two water jars":("painted-water-jars",-216.34,88.88,1.49,0),
        "around the unpacked cargo":("breakage-and-pannier",-217.50,87.55,.30,2),
        "the broken jar":("matching-painted-sherds",-218.08,87.54,.22,0),
        "at the woven hamper":("rush-pannier-and-pads",-216.93,87.50,.37,2)}
    for name,x,z in route:
        await command("heal")
        pos=results["walk"][name]=await walk_to(x,z)
        if name in views:
            shot,tx,tz,height,zoom=views[name]
            await inspect(run,command,shot,(tx,pos[1]+height,tz))
            await photograph(run,command,display,shot,zoom)
        if name=="back step":
            await command("timeSet",hour=16.3)
            await inspect(run,command,"cargo-in-afternoon-light",(-215.78,pos[1]+1.39,89.66))
            await photograph(run,command,display,"cargo-in-afternoon-light",1)
            await command("timeSet",hour=13.75)
    await inspect(run,command,"original-caravan-crates",(-212.88,-.62,75.18))
    prompt=run.read("snapshot.json")["interaction"]["prompt"]
    assert "spilled crates" in prompt.lower(),prompt
    key(display,"e",True)
    try:await asyncio.sleep(.12)
    finally:key(display,"e",False)
    for _ in range(55):
        await asyncio.sleep(.15)
        if run.read("snapshot.json")["session"]["state"]=="Loot":break
    assert run.read("snapshot.json")["session"]["state"]=="Loot"
    await run.capture("existing-caravan-cargo-open")
    caches=run.read("crafting.json")["caches"]
    assert any(c["stacks"]>0 for c in caches)
    results["existingCargo"]={"prompt":prompt,"caches":[(c["source"],c["stacks"]) for c in caches if c["stacks"]>0]}
    results["passed"]=True
