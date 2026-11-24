"""Native first-person visit to parcel seventeen at the Post relay."""
import asyncio
from visit_views import inspect


async def visit(run, command, walk_to, results):
    await command("timePause",paused=True)
    await command("goto",landmark="nextlevel_post_relay")
    for hour in (13,20.5):
        await command("timeSet",hour=hour)
        await command("view",camera="cam_bo_post_returns")
        await asyncio.sleep(.75)
        await run.capture(f"returns-counter-{hour}")

    await command("timeSet",hour=13)
    await command("heal")
    await command("view",camera="follow")
    await command("cameraBoom",boom=0)
    await command("cameraPitch",pitch=3)
    results["postWalk"]={}

    for name,x,z in [("relay approach",-418.9,28.8),("before the mast",-429.3,32.5),
                     ("counter approach",-432.6,33.1),("letter", -434.647,35.389),
                     ("parcel", -434.004,35.962),("bag", -432.701,36.72)]:
        results["postWalk"][name]=await walk_to(x,z)
        if name=="counter approach":
            await command("heal")
        if name=="letter":
            await inspect(run, command, "nell-letter-day",(-435.075,5.837,35.918))
            await command("timeSet",hour=20.5)
            await inspect(run, command, "nell-letter-dusk",(-435.075,5.837,35.918))
            await command("timeSet",hour=13)
        if name=="parcel":
            await inspect(run, command, "blue-cup",(-434.52,5.742,36.68))
        if name=="bag":
            await inspect(run, command, "dispatch-pannier",(-433.41,5.45,37.58))
    # Approach the original courier cache from the northern side of the old notice board.
    await command("heal")
    for name,x,z in [("back to the mast",-432.7,32.4),("around the notice board",-430.47,28.65),
                     ("courier cache",-430.0,26.56)]:
        results["postWalk"][name]=await walk_to(x,z)
    await inspect(run, command, "old-courier-cache",(-430.25,5.04,25.05))
    snap=run.read("snapshot.json")
    prompt=snap["interaction"]["prompt"]
    results["cachePrompt"]=prompt
    assert prompt and ("courier" in prompt.lower() or "cache" in prompt.lower()),prompt
    assert snap["camera"]["firstPerson"]
    results["passed"]=True
