"""Observe the wheel from a fixed camera and walk to the rear crank at the aquifer."""
import asyncio
from PIL import Image, ImageChops, ImageStat

from desktop_input import key
from visit_views import inspect, photograph


async def visit(run, command, walk_to, record, display, results):
    async def tap(name):
        key(display,name,True)
        try: await asyncio.sleep(.08)
        finally: key(display,name,False)
        await asyncio.sleep(.22)

    async def toggle_reduced():
        await tap("Escape")
        for _ in range(40):
            if run.read("snapshot.json")["session"]["focused"]=="reduced-motion":
                await tap("Return")
                await tap("Escape")
                return
            await tap("Tab")
        raise RuntimeError("Reduced motion control missing from pause menu")

    async def measure(label):
        # Interior of the blade disk in the fixed 1920 x 1080 approach camera.
        box=(850,250,1065,416)
        shots=[]
        for i in range(2):
            name=f"{label}-{i}"
            await run.capture(name)
            with Image.open(run.out/(name+".png")) as frame:
                shots.append(frame.crop(box).convert("L"))
            if i==0:await asyncio.sleep(.94)
        diff=ImageChops.difference(*shots)
        return round(ImageStat.Stat(diff).mean[0],3)

    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_derrick")
    await command("dev.weather.set",state="breezy",instant=True)
    await command("view",camera="cam_bo_windpump")
    await asyncio.sleep(3.5)
    results["turning"]=await measure("turning")
    await toggle_reduced()
    assert run.read("snapshot.json")["session"]["reducedMotion"]
    await asyncio.sleep(1.0)
    results["reduced"]=await measure("reduced")
    await toggle_reduced()
    assert not run.read("snapshot.json")["session"]["reducedMotion"]
    await asyncio.sleep(1)
    results["resumed"]=await measure("resumed")
    assert min(results["turning"],results["resumed"])>results["reduced"]+8,results
    clip=record("wheel-from-the-trail.mp4",5)
    await asyncio.sleep(5.5)
    assert clip.wait(timeout=8)==0
    await command("heal")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["walk"]={}
    for name,x,z in [("derrick approach",-290,125),("clear of the rig",-295,121),
                     ("south track",-302,119),("before the wheel",-306,120.5),
                     ("west side",-313.6,122),("behind the wheel",-314.5,126.9)]:
        results["walk"][name]=await walk_to(x,z)
        if name=="before the wheel":
            await inspect(run,command,"front-wheel",(-310,6.7,126))
            await photograph(run,command,display,"front-wheel")
    await inspect(run,command,"working-crank",(-310.4,7.12,126.5))
    await photograph(run,command,display,"working-crank")
    clip=record("crank-from-below.mp4",6)
    await asyncio.sleep(6.6)
    assert clip.wait(timeout=8)==0
    results["passed"]=True
