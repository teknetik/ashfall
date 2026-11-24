"""Walk from the West Fans sailer to the loft and inspect the repair in place."""
import asyncio
import math
from desktop_input import key
from visit_views import inspect,photograph


async def visit(run,command,walk_to,display,results,approach):
    await command("goto",landmark="berms_west_outpost")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("timeSet",hour=14.5)
    await command("timePause",paused=True)
    walk=results["walk"]={}
    for name,x,z in approach:
        await command("heal")
        walk[name]=await walk_to(x,z)
    def deck(x,y):
        a=math.radians(9)
        return -503.8+math.cos(a)*x-math.sin(a)*y,-12.6+math.sin(a)*x+math.cos(a)*y
    route=[("north of the jig",-495.82,-25.3),("past the barrier",-495.85,-21.1),
           ("the loft across the yard",-499.85,-18.98),("ramp toe",*deck(0,-4.38)),
           ("ramp landing",*deck(0,-2.04)),("on the loft floor",*deck(-.27,-1.40)),
           ("at the needle",*deck(-1.68,-.58)),("beside the casting",*deck(-2.30,-.36)),
           ("clear of the table",*deck(-1.73,-.98)),("to the open aisle",*deck(-.19,-.75)),
           ("beside the stock",*deck(.0,.94)),("back from the stock",*deck(.0,.14)),
           ("beside the floor mould",*deck(-.13,-.74)),("to the sill",*deck(0,-2.07)),
           ("off the floor",*deck(0,-4.45)),("clear of the ramp",-506.18,-18.78),
           ("the sail on its halyard",-508.00,-21.95),("at the torn seam",-509.59,-19.45)]
    views={"the loft across the yard":("loft-and-hoisted-sail",-505.86,-13.18,1.57,0),
           "on the loft floor":("entering-the-sail-loft",*deck(-1.30,.62),1.09,0),
           "at the needle":("sailmakers-treadle",*deck(-1.43,.62),1.01,1),
           "beside the casting":("sewing-a-reinforcing-gore",*deck(-1.74,.59),.98,2),
           "beside the stock":("canvas-bolts",*deck(-1.24,1.79),.91,0),
           "beside the floor mould":("sail-plan-and-batten-ducks",*deck(1.43,.19),.03,0),
           "the sail on its halyard":("complete-sail-on-the-hoist",-509.91,-17.5,2.57,0),
           "at the torn seam":("inside-the-torn-panel",-510.11,-17.53,2.31,1)}
    for name,x,z in route:
        await command("heal")
        pos=walk[name]=await walk_to(x,z)
        if name in views:
            shot,tx,tz,h,lens=views[name]
            await inspect(run,command,shot,(tx,pos[1]+h,tz))
            await photograph(run,command,display,shot,lens)
        if name=="beside the casting":
            await command("timeSet",hour=20.5)
            await photograph(run,command,display,"task-lamp-after-sunset",1)
            await command("timeSet",hour=14.5)
    for name,x,z in [("clear of the hoist",-508,-21.95),("past the ramp",-501.6,-19.38),
                     ("back past the barrier",-495.85,-21.1),("beside the jig",-495.82,-25.3),
                     ("outside the repair arch",-495.93,-28.42),("back through the opening",-492,-29.95),
                     ("back in the yard",-487,-29.95),("at the original crates",-484,-26.15)]:
        await command("heal")
        pos=walk[name]=await walk_to(x,z)
    await command("cameraYaw",yaw=math.degrees(math.atan2(-482.2-pos[0],-26-pos[2])))
    await command("cameraPitch",pitch=15)
    await asyncio.sleep(.6)
    prompt=run.read("snapshot.json")["interaction"]["prompt"]
    assert "search the warden arms crates" in prompt.lower(),prompt
    key(display,"e",True)
    try:await asyncio.sleep(.12)
    finally:key(display,"e",False)
    for _ in range(45):
        await asyncio.sleep(.15)
        if run.read("snapshot.json")["session"]["state"]=="Loot":break
    assert run.read("snapshot.json")["session"]["state"]=="Loot"
    cache=next(c for c in run.read("crafting.json")["caches"] if c["source"]=="Warden arms crates")
    assert cache["stacks"]>0
    await run.capture("west-fans-original-cargo")
    results.update(passed=True,existingCargo={"prompt":prompt,"stacks":cache["stacks"]})
