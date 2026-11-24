"""Enter the waystation, follow the folio's hint to South Ridge and find the split leaf."""
import asyncio
from desktop_input import focus
from visit_views import inspect, photograph


async def visit(run, command, walk_to, results):
    display=focus()
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="berms_waystation")
    await command("heal")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["officeWalk"]={}
    steps=[("trail",-251.2,55.7),("front ramp",-260.2,62.7),("threshold",-259.42,64.90),
           ("inside",-258.60,66.25),("cabinet",-256.84,65.32),("folio",-255.91,65.24),
           ("specimen",-256.21,64.33),("clear of the display",-256.86,65.35),
           ("chart",-257.50,66.13),("back door",-254.40,66.99),("outside",-253.44,68.66)]
    for name,x,z in steps:
        pos=await walk_to(x,z)
        results["officeWalk"][name]=pos
        if name=="cabinet":
            await inspect(run,command,"field-cabinet",(-255.15,pos[1]+1.07,64.36))
            await photograph(run,command,display,"field-cabinet")
        if name=="folio":
            target=(-255.06,pos[1]+1.24,64.76)
            for hour,tag in [(13,"day"),(20.5,"dusk")]:
                await command("timeSet",hour=hour)
                await inspect(run,command,"open-folio-"+tag,target)
                await photograph(run,command,display,"open-folio-"+tag)
            await command("timeSet",hour=13)
        if name=="specimen":
            await inspect(run,command,"sample-tray",(-255.43,pos[1]+1.14,63.89))
            await photograph(run,command,display,"sample-tray")
        if name=="chart":
            await command("cameraYaw",yaw=18)
            await command("cameraPitch",pitch=2)
            await asyncio.sleep(.6)
            await run.capture("existing-route-chart")
    # Start from the destination landmark to check that the field instruction matches the walk on site.
    await command("goto",landmark="berms_south_ridge")
    await command("heal")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["ridgeWalk"]={}
    for name,x,z in [("approach",-338.6,-177.8),("before the window",-341,-185.2),
                     ("entrance",-344.72,-191.33),("through the arch",-345.06,-196.17),
                     ("pale shale",-346.63,-198.92),("frond bed",-347.68,-201.78),
                     ("west of the bed",-349.60,-204.35),("split fan",-352.78,-205.83)]:
        pos=await walk_to(x,z)
        results["ridgeWalk"][name]=pos
        if name=="pale shale":await command("heal")
    await inspect(run,command,"fan-on-site",(-351.9,pos[1]+.49,-208.1))
    await photograph(run,command,display,"fan-on-site")
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
