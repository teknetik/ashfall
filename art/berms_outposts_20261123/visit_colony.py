"""Follow the circling bird in to the arch, examine the colony and continue to the fossil bed."""
import asyncio

from visit_views import inspect, photograph


async def visit(run, command, walk_to, record, display, results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_south_ridge")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    for name,x,z in [("ridge approach",-338.6,-177.8),("watch the flight",-340.85,-184.35),
                     ("near the flight path",-341.25,-189.30),
                     ("approach the opening",-344.72,-191.33),("beneath the eave",-343.63,-194.28),
                     ("at the broken shell",-343.01,-192.66),("back to the window",-344.72,-191.33),
                     ("through the arch",-345.06,-196.17),("beyond the arch",-346.63,-198.92),
                     ("frond bed",-347.68,-201.78),("return beneath the arch",-345.06,-196.17)]:
        pos=await walk_to(x,z)
        results["walk"][name]=pos
        if name=="watch the flight":
            await inspect(run,command,"sky-above-the-arch",(-346.8,8.45,-193.0))
            clip=record("ridge-bird-in-flight.mp4",11)
            await asyncio.sleep(11.6)
            assert clip.wait(timeout=6)==0
        if name=="near the flight path":
            await inspect(run,command,"near-flight",(-341.75,9.0,-192.4))
            clip=record("flight-near-the-arch.mp4",12)
            await asyncio.sleep(12.6)
            assert clip.wait(timeout=6)==0
        if name=="approach the opening":
            await inspect(run,command,"nesting-eave",(-344.18,5.25,-195.53))
            await photograph(run,command,display,"nesting-eave",3)
        if name=="beneath the eave":
            await inspect(run,command,"nest-entrance",(-343.48,5.045,-195.48))
            await photograph(run,command,display,"nest-entrance",8)
            clip=record("nest-entrance.mp4",6)
            await asyncio.sleep(6.6)
            assert clip.wait(timeout=6)==0
            await command("timeSet",hour=17)
            await asyncio.sleep(1)
            await photograph(run,command,display,"nest-at-five",8)
            await command("timeSet",hour=13)
        if name=="at the broken shell":
            await inspect(run,command,"fallen-shell",(-343.12,pos[1]+.145,-193.66))
            await photograph(run,command,display,"fallen-shell",7)
        if name=="beyond the arch":await command("heal")
        if name=="frond bed":
            await inspect(run,command,"fronds-beyond-the-nests",(-346.95,pos[1]+.79,-204.15))
            await photograph(run,command,display,"fronds-beyond-the-nests")
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
