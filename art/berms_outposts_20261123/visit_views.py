"""Aim the first-person camera at a detail from the current standing position."""
import asyncio
import math


async def inspect(run, command, name, target):
    await asyncio.sleep(.15)
    eye=run.read("snapshot.json")["camera"]["position"]
    dx,dy,dz=[target[i]-eye[i] for i in range(3)]
    await command("cameraYaw",yaw=math.degrees(math.atan2(dx,dz)))
    await command("cameraPitch",pitch=-math.degrees(math.atan2(dy,math.hypot(dx,dz))))
    await asyncio.sleep(.65)
    await run.capture(name)
