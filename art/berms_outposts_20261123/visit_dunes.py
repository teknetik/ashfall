"""Walk from the North dunes landmark to the field photographer's camp."""
import asyncio

from desktop_input import focus, key
from visit_views import inspect


async def visit(run, command, walk_to, results):
    await command("timePause", paused=True)
    await command("goto", landmark="berms_north_dunes")
    for hour in (13, 20.5):
        await command("timeSet", hour=hour)
        await command("view", camera="cam_bo_survey_plates")
        await asyncio.sleep(.7)
        await run.capture(f"photo-station-{hour}")
    await command("timeSet", hour=13)
    await command("heal")
    await command("view", camera="follow")
    await command("cameraBoom", boom=0)
    display = focus()

    async def photograph(name):
        await command("photoMode", open=True)
        try:
            await asyncio.sleep(.25)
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

    steps = [
        ("dune approach", -460, 133.0), ("wreck approach", -470, 138.6),
        ("camera", -473.62, 143.06), ("plate case", -472.61, 145.50),
        ("around the plate case", -472.09, 147.05), ("outside the print line", -473.08, 149.72),
        ("camp view", -476.58, 153.25),
        ("prints", -475.94, 150.12), ("west of the prints", -477.07, 149.84),
        ("behind the chest", -478.82, 148.77), ("beside the chest", -478.77, 146.03),
        ("changing chest", -476.63, 146.01),
        ("wreck", -475.55, 140.49), ("landmark", -468.3, 134.0)
    ]
    targets = {
        "camp view": (-475.35, 147.75, 1.30),
        "camera": (-474.6, 144.85, 1.50),
        "prints": (-475.3, 148.55, 1.48),
        "changing chest": (-477.55, 147.15, 1.06),
        "plate case": (-473.4, 146.2, .85),
        "wreck": (-479, 142, 1.55)
    }
    results["duneWalk"] = {}
    for name, x, z in steps:
        pos = await walk_to(x, z)
        results["duneWalk"][name] = pos
        if name in targets:
            tx, tz, height = targets[name]
            await inspect(run, command, name.replace(" ","-"), (tx, pos[1]+height, tz))
            if name in ("camp view", "prints", "changing chest", "camera"):
                await photograph(name.replace(" ","-"))
            if name=="prints":
                await command("timeSet", hour=20.5)
                await inspect(run, command, "prints-dusk", (tx, pos[1]+height, tz))
                await command("timeSet", hour=13)
    assert run.read("snapshot.json")["camera"]["firstPerson"]
    results["passed"] = True
