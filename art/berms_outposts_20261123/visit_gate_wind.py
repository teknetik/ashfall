"""Observe the checkpoint's sleeve in three winds and approach it from the inspection bay."""
import asyncio
from desktop_input import key
from visit_views import inspect,photograph


async def visit(run,command,walk_to,record,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_relay_knoll")
    await command("view",camera="cam_bo_knoll_test_house")
    await asyncio.sleep(1.5)
    await run.capture("reframed-house")
    await command("goto",landmark="checkpoint_road")
    await command("view",camera="cam_bo_gate_wind")
    for wind in ("calm","breezy","gusting"):
        await command("dev.weather.set",state=wind,instant=True)
        await asyncio.sleep(3.1)
        await run.capture("wind-"+wind)
    clip=record("gate-sleeve-in-a-gust.mp4",6)
    await asyncio.sleep(6.45)
    assert clip.wait(timeout=8)==0

    async def tap(name):
        key(display,name,True)
        try:await asyncio.sleep(.09)
        finally:key(display,name,False)
        await asyncio.sleep(.24)

    async def reduced(on):
        await tap("Escape")
        for _ in range(40):
            if run.read("snapshot.json")["session"]["focused"]=="reduced-motion":
                await tap("Return")
                await tap("Escape")
                assert run.read("snapshot.json")["session"]["reducedMotion"]==on
                return
            await tap("Tab")
        raise RuntimeError("Could not focus Reduced Motion")

    for tag in ("gust","held","resumed"):
        if tag=="held":await reduced(True)
        if tag=="resumed":await reduced(False)
        for i in range(3):
            await run.capture(f"{tag}-{i}")
            await asyncio.sleep(.34)
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    for name,x,z in [("west of the post",-79.4,-5.8),("outside the boulder",-80.5,-8.6),
                     ("rack approach",-80.2,-12.7),("beside the winch",-79.47,-15.32),
                     ("outside the wind mast",-81.36,-19.7)]:
        await command("heal")
        pos=await walk_to(x,z)
        results["walk"][name]=pos
        if name=="beside the winch":
            await inspect(run,command,"mast-winch",(-78.35,pos[1]+1.33,-16.15))
            await photograph(run,command,display,"mast-winch",2)
        if name=="outside the wind mast":
            await inspect(run,command,"intake-wind-sleeve",(-77.0,pos[1]+5.65,-15.79))
            await photograph(run,command,display,"intake-wind-sleeve",4)
            await command("dev.weather.set",state="calm",instant=True)
            await asyncio.sleep(3.5)
            await photograph(run,command,display,"limp-sleeve",4)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
