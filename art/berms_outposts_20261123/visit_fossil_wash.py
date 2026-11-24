"""Follow the wash west from the relay and return to the existing Warden road on foot."""
from visit_views import inspect,photograph,photograph_baseline


async def visit(run,command,walk_to,display,results):
    await command("timeSet",hour=11.25)
    await command("timePause",paused=True)
    await command("goto",landmark="berms_relay_knoll")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    route=[("east of the scrap",-310.6,15.7),("north apron",-321,22),
           ("toward the transformer",-328.8,23.1),("below the cooler",-331,21.7),
           ("outside the relay yard",-337.45,23),("western shoulder",-343.5,23.15),
           ("out of the relay shadows",-350.0,21.4),("along the open wash",-356.6,17.7),
           ("the old tree from the knoll",-359.87,14.26),("beside the root spread",-363.79,11.53),
           ("at the broken stump",-364.58,10.17),("between the trees",-367.93,9.91),
           ("front of the bole",-369.12,7.37),("by the ring face",-369.47,7.42),
           ("south side of the bole",-371.46,7.62),("at the radial wedges",-372.66,5.24),
           ("toward the branch hollow",-375.08,4.39),("at the crystal pocket",-376.09,2.37),
           ("the whole drift",-377.67,-.29),("return to the Warden trail",-379.85,-5.62)]
    views={"the old tree from the knoll":("fossil-wood-below-the-relay",-367.48,10.43,.77,1),
           "at the broken stump":("silicified-stump-and-roots",-365.55,11.25,.83,0),
           "front of the bole":("rings-across-the-break",-370.26,8.27,.72,2),
           "by the ring face":("mineralized-end-grain",-370.18,8.20,.65,2),
           "south side of the bole":("parted-trunk",-371.95,9.42,.65,0),
           "at the radial wedges":("radially-split-wood",-373.39,6.52,.35,2),
           "at the crystal pocket":("quartz-in-the-knot",-376.25,3.72,.53,3),
           "the whole drift":("fossils-from-the-western-road",-370.93,8.57,.67,1)}
    walk=results["walk"]={}
    for name,x,z in route:
        await command("heal")
        pos=walk[name]=await walk_to(x,z)
        if name in views:
            shot,tx,tz,h,lens=views[name]
            await inspect(run,command,shot,(tx,pos[1]+h,tz))
            await photograph(run,command,display,shot,lens)
        if name=="the whole drift":
            results["outpostArtComparison"]=await photograph_baseline(run,command,display,"undressed-wash",1)
            await command("timeSet",hour=17.0)
            await inspect(run,command,"late-light-on-the-wash",(-370.93,pos[1]+.67,8.57))
            await photograph(run,command,display,"late-light-on-the-wash",1)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
