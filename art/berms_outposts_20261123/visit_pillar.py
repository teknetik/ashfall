"""Follow a mineralized split block from the Northgate tram yard to the wash pillar."""
import asyncio

from visit_views import inspect,photograph,photograph_baseline


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=12.25)
    await command("goto",landmark="berms_first_contact")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["walk"]={}
    route=[("service road",-130.9,33.4),("past the boulder",-131.1,42.4),
           ("toward Northgate",-124.6,51.2),("east of the heap",-122.9,62.4),
           ("yard approach",-127.65,69.2),("north of the rails",-126.8,78.20),
           ("outside the scale house",-131.5,82.5),("past the office",-136.8,84.8),
           ("at the field card",-138.72,82.33),("round the board",-138.74,84.01),
           ("open wash",-143.1,87.1),("across the fan",-146.05,92.80),
           ("first view of the pillar",-151.22,94.17),("at the broken vein",-153.52,95.55),
           ("west of the fragment",-155.42,94.66),("past the second stone",-157.48,96.77),
           ("in front of the shelter",-158.51,99.78),("mouth of the alcove",-160.46,100.25),
           ("under the overhang",-161.69,101.19),("at the gypsum twins",-161.99,101.35),
           ("looking out through the mouth",-161.77,101.45),("out of the alcove",-160.42,100.27),
           ("along the windward face",-157.99,101.25),("weather pits",-157.64,102.21),
           ("open wash again",-156.66,99.91)]
    for name,x,z in route:
        await command("heal")
        results["walk"][name]=await walk_to(x,z)
        if name=="at the field card":
            await inspect(run,command,"northgate-field-card",(-139.50,-.08,82.95))
            await photograph(run,command,display,"northgate-field-card",4)
        if name=="first view of the pillar":
            await inspect(run,command,"pillar-from-the-fan",(-162.80,2.21,103.05))
            await photograph(run,command,display,"pillar-from-the-fan",2)
            results["outpostArtComparison"]=await photograph_baseline(run,command,display,"pillar-baseline",2)
        if name=="at the broken vein":
            await inspect(run,command,"fallen-vein",(-154.44,-.72,96.31))
            await photograph(run,command,display,"fallen-vein",3)
        if name=="in front of the shelter":
            await inspect(run,command,"alcove-entrance",(-162.06,1.18,102.21))
            await photograph(run,command,display,"alcove-entrance")
        if name=="at the gypsum twins":
            await inspect(run,command,"gypsum-in-the-seam",(-162.91,1.06,100.64))
            await photograph(run,command,display,"gypsum-in-the-seam",3)
        if name=="looking out through the mouth":
            await inspect(run,command,"view-back-to-northgate",(-136.5,.75,80.29))
            await photograph(run,command,display,"view-back-to-northgate")
        if name=="weather pits":
            await inspect(run,command,"honeycomb-sandstone",(-158.18,-.56,102.84))
            await photograph(run,command,display,"honeycomb-sandstone",3)
        if name=="open wash again":
            await command("timeSet",hour=16.5)
            await asyncio.sleep(.65)
            await inspect(run,command,"pillar-late-sun",(-162.82,1.84,102.8))
            await photograph(run,command,display,"pillar-late-sun",2)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
