"""Walk from the North Dunes photographer through both mouths and under the suspended slab."""
import math
from visit_views import inspect,photograph


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13.25)
    await command("goto",landmark="berms_north_dunes")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    def world(x,y):
        a=math.radians(108)
        return -493.5-math.cos(a)*x-math.sin(a)*y,127+math.sin(a)*x-math.cos(a)*y
    def spine(y):
        return 1.24*math.sin(.407*y)+.45*math.sin(.79*y+.45)
    route=[("dune approach",-460,133.0),("wreck approach",-470,138.6),("at the field camera",-473.62,143.06),
           ("past its plate case",-472.61,145.50),("around the case",-472.09,147.05),
           ("behind the print line",-473.08,149.72),("north of the camp",-476.58,153.25),
           ("beyond the crawler",-483.39,151.71),("west of the crawler",-485.92,143.74),
           ("across the dune skirt",-486.02,136.16),("toward the eastern mouth",-481.32,129.57),("the cut across the sand",*world(1.56,-13.8)),
           ("by the first rockfall",*world(-.72,-11.06))]
    for y in [-9.4,-7.0,-4.6,-2.0,0,1.5,2.65,4.4,5.7,7.65,9.15,10.72,13]:
        # Follow the outside of the bend between the stone and the downhill mouth.
        offset=.56 if 5.7<=y<=9.15 else 0
        route.append((f"channel {y}",*world(spine(y)+offset,y)))
    walk=results["walk"]={}
    for name,x,z in route:
        await command("heal")
        pos=walk[name]=await walk_to(x,z)
        targets={"the cut across the sand":("the-cut-beyond-the-photo-camp",0,-1.65,2.46,0),
                 "by the first rockfall":("fallen-sandstone-beds",-4.32,-8.14,.53,1),
                 "channel -7.0":("between-the-cut-banks",spine(2.65),2.65,2.92,0),
                 "channel 0":("wedged-chockstone",spine(2.65),2.65,3.21,0),
                 "channel 2.65":("under-the-wedged-stone",spine(6.15),6.15,1.88,0),
                 "channel 13":("looking-back-from-the-far-mouth",spine(2.65),2.65,2.08,1)}
        if name in targets:
            shot,tx,ty,h,zoom=targets[name];gx,gz=world(tx,ty)
            await inspect(run,command,shot,(gx,pos[1]+h,gz))
            await photograph(run,command,display,shot,zoom)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"]=True
