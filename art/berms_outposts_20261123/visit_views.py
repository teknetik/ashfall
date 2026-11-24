"""Aim the first-person camera at a detail from the current standing position."""
import asyncio
import math
from desktop_input import key
from lookbook import summarize


async def inspect(run, command, name, target):
    await asyncio.sleep(.15)
    eye=run.read("snapshot.json")["camera"]["position"]
    dx,dy,dz=[target[i]-eye[i] for i in range(3)]
    await command("cameraYaw",yaw=math.degrees(math.atan2(dx,dz)))
    await command("cameraPitch",pitch=-math.degrees(math.atan2(dy,math.hypot(dx,dz))))
    await asyncio.sleep(.65)
    await run.capture(name)


async def photograph(run, command, display, name, zoom_steps=0, hide_prefix=None):
    await command("photoMode", open=True)
    try:
        await asyncio.sleep(.25)
        if zoom_steps:
            key(display,"Shift_L",True)
            try:
                for _ in range(zoom_steps):
                    key(display,"Left",True)
                    await asyncio.sleep(.08)
                    key(display,"Left",False)
                    await asyncio.sleep(.08)
            finally:
                key(display,"Left",False)
                key(display,"Shift_L",False)
        key(display, "h", True)
        try:
            await asyncio.sleep(.12)
        finally:
            key(display, "h", False)
        for _ in range(18):
            await asyncio.sleep(.1)
            photo = run.read("snapshot.json")["showcase"]["photo"]
            if photo["active"] and not photo["hudVisible"] and not photo["panelShown"]:
                break
        else:
            raise RuntimeError("The photo controls remained visible")
        await run.capture(name+"-photo")
        if hide_prefix:
            await command("setActive",prefix=hide_prefix,active=False)
            try:
                assert run.read("set-active.json")["changed"]>0,hide_prefix
                await asyncio.sleep(.45)
                await run.capture(name+"-without-subject")
            finally:
                await command("setActive",prefix=hide_prefix,active=True)
    finally:
        await command("photoMode", open=False)


async def photograph_baseline(run,command,display,name,zoom_steps=0):
    """Hold the player's eye position and lens while hiding the outpost art for comparison."""
    async def sample():
        await command("profileStart")
        await asyncio.sleep(3.0)
        await command("profileStop")
        return summarize(run.read("profile.json"))
    enabled=await sample()
    await command("setActive",prefix="Outpost extensions",active=False)
    try:
        assert run.read("set-active.json")["changed"]==1
        await asyncio.sleep(.4)
        disabled=await sample()
        await photograph(run,command,display,name,zoom_steps)
    finally:
        await command("setActive",prefix="Outpost extensions",active=True)
        assert run.read("set-active.json")["changed"]==1
        await asyncio.sleep(.4)
    return {"enabled":enabled,"disabled":disabled}
