"""Capture the installed native outposts and compare the same walked approaches with the art off/on."""
import asyncio
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'unity/tools'))
from desktop_input import focus, key
from lookbook import Run, launch, start_play, summarize

CAMERAS = ["cam_westgate_post","cam_bx_waystation","cam_bx_west_outpost","cam_bo_gate_intake",
           "cam_bo_water_stop","cam_bo_fans_service","cam_bo_berths","cam_bo_receiver",
           "cam_bo_carriage","cam_bo_scrappers","cam_bo_dispatch","cam_bo_flume"]
ROUTES = [("berms_waystation",-79),("berms_west_outpost",-92)]

async def main():
    out=Path(os.environ["ATHEN_OUT"])
    out.mkdir(parents=True,exist_ok=False)
    player=launch(out,Path(os.environ["ATHEN_EXE"]))
    run=Run(out)
    results={"walks":[]}
    async def cmd(action,**kwargs):
        await run.command(dict(action=action,**kwargs))
    async def start_walk(landmark,yaw):
        await cmd("goto",landmark=landmark)
        await cmd("view",camera="follow")
        await cmd("cameraYaw",yaw=yaw)
        await cmd("cameraPitch",pitch=12)
        await asyncio.sleep(.75)
    try:
        await start_play(run,player)
        results["environment"]=run.read("environment.json")
        await cmd("settingsSnapshot")
        results["settings"]=run.read("settings.json")
        for hour in [13,20.5]:
            await cmd("timeSet",hour=hour)
            await cmd("timePause",paused=True)
            for camera in CAMERAS:
                await cmd("view",camera=camera)
                await asyncio.sleep(1.2)
                await run.capture(f"{camera}-{hour}")
        await cmd("timeSet",hour=13)
        display=focus()
        for iteration,on in enumerate([False,True,False,True]):
            await cmd("setActive",prefix="Outpost extensions",active=on)
            assert run.read("set-active.json")["changed"] == 1
            for landmark,yaw in ROUTES:
                await start_walk(landmark,yaw)
                pos=run.read("snapshot.json")["player"]["position"]
                await cmd("profileStart")
                key(display,"w",True)
                try: await asyncio.sleep(3.6)
                finally: key(display,"w",False)
                await cmd("profileStop")
                await asyncio.sleep(.3)
                end=run.read("snapshot.json")["player"]["position"]
                distance=math.hypot(end[0]-pos[0],end[2]-pos[2])
                summary=summarize(run.read("profile.json"))
                results["walks"].append(dict(iteration=iteration,enabled=on,landmark=landmark,
                                             distance=distance,**summary))
                assert distance>3,(landmark,pos,end)
        await start_walk(*ROUTES[0])
        # Capture movement separately from the timing measurements.
        video=subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-y","-f","x11grab","-framerate","24",
            "-video_size","1920x1080","-i",os.environ["DISPLAY"],"-t","5.0","-vf","scale=960:540",
            "-c:v","libx264","-threads","2","-preset","ultrafast","-crf","24","-pix_fmt","yuv420p",
            str(out/"waystation-approach.mp4")])
        key(display,"w",True)
        try: await asyncio.sleep(3.9)
        finally: key(display,"w",False)
        await asyncio.to_thread(video.wait,15)
        assert video.returncode==0
        await cmd("memorySnapshot")
        results["memory"]=run.read("memory.json")
        results["passed"]=True
    finally:
        (out/"review.json").write_text(json.dumps(results,indent=2))
        try: await cmd("quit")
        except (RuntimeError,TimeoutError): pass
        try: player.wait(timeout=8)
        except subprocess.TimeoutExpired: os.killpg(player.pid,signal.SIGTERM)

if __name__=="__main__": asyncio.run(main())
