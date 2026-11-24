"""Walk from the southern cache to the drying beds and observe one plant through dusk and dawn."""
import asyncio
from PIL import Image, ImageChops, ImageFilter
from visit_views import inspect, photograph


def flower_width(out,shot):
    # Compare the two exposures taken from the same paused photo camera. Ignore isolated dust motes.
    def load(suffix):
        with Image.open(out/(shot+suffix+".png")) as image:
            return image.convert("RGB").resize((480,270),Image.Resampling.BOX)
    delta=ImageChops.difference(load("-photo"),load("-without-subject"))
    r,g,b=delta.split()
    mask=ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda p: 255 if p>=15 else 0)
    mask=mask.filter(ImageFilter.MedianFilter(3)).crop((130,33,350,170))
    # Require a solid, contiguous patch of petal colour. The flower sits near the centre of the crop.
    spans=[];start=None
    for x in range(mask.width+1):
        occupied=x<mask.width and mask.crop((x,0,x+1,mask.height)).histogram()[255]>=3
        if occupied and start is None:start=x
        if not occupied and start is not None:
            if x>mask.width*.30 and start<mask.width*.70:spans.append(x-start)
            start=None
    return max(spans,default=0)


async def visit(run,command,walk_to,display,results):
    await command("timePause",paused=True)
    await command("timeSet",hour=13)
    await command("goto",landmark="nextlevel_southern_cache")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    results["walk"]={}
    route=[("cache perimeter",-245,-134),("wash approach",-252.4,-133.2),
           ("above the mineral pools",-253.70,-132.42),("along the gravel",-256.48,-132.37),
           ("outside the first bed",-258.83,-131.19),("at the young leaves",-259.12,-131.52),
           ("at the split fruit",-260.67,-130.76),("above the drying screens",-262.09,-131.34),
           ("around the flowers",-263.43,-131.66),("edge of the racks",-264.20,-133.04),
           ("up the bend",-265.82,-134.54),("return to the drying rack",-263.47,-133.23)]
    for name,x,z in route:
        await command("heal")
        pos=results["walk"][name]=await walk_to(x,z)
        if name=="above the mineral pools":
            for hour,shot in [(13,"trumpet-closed"),(16.125,"trumpet-unfolding"),(17.25,"trumpet-open"),(19,"trumpet-after-dark"),(6.5,"trumpet-at-dawn"),(13,"trumpet-refolded")]:
                await command("timeSet",hour=hour)
                await asyncio.sleep(.55)
                await inspect(run,command,shot,(-254.60,pos[1]+.91,-131.58))
                silhouette=shot in ("trumpet-open","trumpet-closed")
                await photograph(run,command,display,shot,2,hide_prefix="Corolla" if silhouette else None)
            await command("timeSet",hour=16.25)
        if name=="at the young leaves":
            await inspect(run,command,"wash-seedlings",(-260.02,pos[1]+.18,-132.17))
            await photograph(run,command,display,"wash-seedlings",2)
        if name=="at the split fruit":
            await inspect(run,command,"split-seed-cases",(-261.15,pos[1]+.72,-131.94))
            await photograph(run,command,display,"split-seed-cases",3)
        if name=="above the drying screens":
            await inspect(run,command,"trumpets-and-drying-screens",(-262.06,pos[1]+.66,-133.45))
            await photograph(run,command,display,"trumpets-and-drying-screens")
        if name=="up the bend":
            await command("timeSet",hour=17.0)
            await inspect(run,command,"trumpet-at-the-bend",(-265.12,pos[1]+.91,-136.10))
            await photograph(run,command,display,"trumpet-at-the-bend",2)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    closed=flower_width(run.out,"trumpet-closed")
    opened=flower_width(run.out,"trumpet-open")
    results["corollaWidthAt480px"]={"closed":closed,"open":opened}
    assert closed>=2 and opened>closed*2,(closed,opened)
    results["passed"]=True
