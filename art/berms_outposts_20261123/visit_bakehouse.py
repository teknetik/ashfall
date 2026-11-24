"""Walk from the Fans camp approach around its walls, from the oven to the galley board."""
import asyncio

from visit_views import inspect,photograph,photograph_baseline


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="nextlevel_ironclad_camp")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("heal")
    results["walk"]={}
    route=[("west verge",-510.4,-102.9),("outside the camp",-509.6,-112.7),
           ("southwest of the wall",-504.4,-122.4),("southern turn",-498.8,-126.0),
           ("first view of the bakehouse",-491.7,-126.7),("before the peel rack",-487.24,-124.74),
           ("in front of the oven",-485.49,-125.28),("next to the landing",-485.23,-124.71),
           ("south side of the mill",-482.73,-125.70),("beside the flour bowl",-482.65,-125.01),
           ("between the two counters",-480.07,-123.36),("by the chopping block",-478.82,-121.94),
           ("east end of the serving hatch",-476.07,-122.01),("galley from the east",-474.36,-125.07)]
    for name,x,z in route:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
        if name=="first view of the bakehouse":
            await inspect(run,command,"bakehouse-approach",(-484.1,5.96,-122.22))
            await photograph(run,command,display,"bakehouse-approach",2)
        if name=="before the peel rack":
            await inspect(run,command,"loading-peel",(-487.42,5.66,-122.72))
            await photograph(run,command,display,"loading-peel",2)
        if name=="in front of the oven":
            await inspect(run,command,"domed-bread-oven",(-485.70,5.89,-123.03))
            await photograph(run,command,display,"domed-bread-oven")
        if name=="next to the landing":
            await inspect(run,command,"into-the-bake-chamber",(-485.53,5.99,-123.74))
            await photograph(run,command,display,"into-the-bake-chamber",2)
        if name=="south side of the mill":
            await inspect(run,command,"mill-and-meal-bowl",(-482.74,5.82,-124.15))
            await photograph(run,command,display,"mill-and-meal-bowl",2)
        if name=="beside the flour bowl":
            await inspect(run,command,"quern-and-spindle",(-482.75,6.02,-124.00))
            await photograph(run,command,display,"quern-and-spindle",3)
        if name=="by the chopping block":
            await inspect(run,command,"seed-loaf-on-the-board",(-479.10,6.00,-120.71))
            await photograph(run,command,display,"seed-loaf-on-the-board",7)
        if name=="galley from the east":
            await inspect(run,command,"galley-serving-side",(-482.33,6.07,-121.77))
            await photograph(run,command,display,"galley-serving-side",2)
            results["outpostArtComparison"]=await photograph_baseline(run,command,display,"galley-serving-side-baseline",2)
            await command("timeSet",hour=16.5)
            await asyncio.sleep(.65)
            await photograph(run,command,display,"galley-in-late-sun",2)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
