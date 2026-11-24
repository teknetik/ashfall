"""Aim the first-person camera at a detail from the current standing position."""
import asyncio
import math
from desktop_input import key


async def inspect(run, command, name, target):
    await asyncio.sleep(.15)
    eye=run.read("snapshot.json")["camera"]["position"]
    dx,dy,dz=[target[i]-eye[i] for i in range(3)]
    await command("cameraYaw",yaw=math.degrees(math.atan2(dx,dz)))
    await command("cameraPitch",pitch=-math.degrees(math.atan2(dy,math.hypot(dx,dz))))
    await asyncio.sleep(.65)
    await run.capture(name)


async def photograph(run, command, display, name, zoom_steps=0):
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
    finally:
        await command("photoMode", open=False)
