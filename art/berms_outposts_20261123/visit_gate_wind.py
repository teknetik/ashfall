"""Observe the checkpoint's sleeve in three winds and approach it from the inspection bay."""
import asyncio
from itertools import combinations
from statistics import median
from PIL import Image,ImageChops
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
    # Isolate the sleeve from HUD elements, the pole and nearby trees in the fixed 1080p view.
    results["changedPixelsPercent"]={}
    for tag in ("gust","held","resumed"):
        frames=[]
        for i in range(3):
            with Image.open(run.out/f"{tag}-{i}.png") as frame:
                frames.append(frame.convert("RGB").crop((930,455,1100,700)))
        differences=[]
        for a,b in combinations(frames,2):
            red,green,blue=ImageChops.difference(a,b).split()
            diff=ImageChops.lighter(ImageChops.lighter(red,green),blue)
            differences.append(round(100*sum(diff.histogram()[27:])/(diff.width*diff.height),3))
        results["changedPixelsPercent"][tag]=differences
    delta=results["changedPixelsPercent"]
    assert min(median(delta["gust"]),median(delta["resumed"]))>median(delta["held"])+.75,delta
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    for name,x,z in [("west of the post",-79.4,-5.8),("outside the boulder",-80.5,-8.6),
                     ("rack approach",-80.2,-12.7),("around the foot",-80.06,-17.56),
                     ("beside the winch",-77.73,-17.56),("outside the wind mast",-76.62,-22.7)]:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
        if name=="beside the winch":
            await inspect(run,command,"mast-winch",(-78.29,.38,-16.32))
            await photograph(run,command,display,"mast-winch",2)
        if name=="outside the wind mast":
            await inspect(run,command,"intake-wind-sleeve",(-77.0,4.74,-15.75))
            await photograph(run,command,display,"intake-wind-sleeve",4)
            await command("dev.weather.set",state="calm",instant=True)
            await asyncio.sleep(3.5)
            await inspect(run,command,"calm-from-the-road",(-77.39,4.06,-15.84))
            await photograph(run,command,display,"limp-sleeve",3)
            await command("timeSet",hour=16.25)
            await command("dev.weather.set",state="gusting",instant=True)
            await asyncio.sleep(3)
            await inspect(run,command,"sleeve-in-late-sun",(-77.03,4.72,-15.75))
            await photograph(run,command,display,"sleeve-in-late-sun",4)
    await command("timeSet",hour=13)
    for name,x,z in [("back around the west foot",-80.2,-17.75),("around the filter rack",-80.0,-10.60),
                     ("daylit side of the intake",-75.40,-9.5)]:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
    await inspect(run,command,"sleeve-from-the-intake",(-77.0,4.70,-15.71))
    await photograph(run,command,display,"sleeve-from-the-intake",4)
    await command("dev.weather.set",state="calm",instant=True)
    await asyncio.sleep(3)
    await inspect(run,command,"calm-from-the-intake",(-77.32,4.14,-15.83))
    await photograph(run,command,display,"calm-from-the-intake",4)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
