"""Capture the installed native outposts and compare the same walked approaches with the art off/on."""
import asyncio
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'unity/tools'))
from desktop_input import focus, key
from lookbook import Run, launch, start_play, summarize

# Keep the three historical comparison views and six city controls at the same player start.
CAMERAS = {
    "cam_westgate_post": "west_gate", "cam_bx_waystation": "west_gate",
    "cam_bx_west_outpost": "west_gate", "cam_hill": "west_gate", "cam_avenue": "west_gate",
    "cam_gate": "west_gate", "cam_grid": "west_gate", "cam_whompah": "west_gate", "cam_hero": "west_gate",
    "cam_bo_gate_intake": "checkpoint_road", "cam_bo_water_stop": "berms_waystation",
    "cam_bo_fans_service": "berms_west_outpost", "cam_bo_berths": "berms_waystation",
    "cam_bo_receiver": "berms_west_outpost", "cam_bo_carriage": "berms_caravan",
    "cam_bo_scrappers": "berms_scrapper_camp", "cam_bo_dispatch": "nextlevel_post_relay",
    "cam_bo_flume": "nextlevel_southern_cache", "cam_bo_windpump": "berms_derrick",
    "cam_bo_wash": "berms_waystation", "cam_bo_survey_wreck": "berms_north_dunes",
    "cam_bo_tube_coupling": "berms_tube_pylon", "cam_bo_collector": "berms_mesa_roost",
}
RECLAMATION_CAMERAS = {
    "cam_bo_conveyor":"nextlevel_reaper_den", "cam_bo_knoll_cooler":"berms_relay_knoll",
    "cam_bo_ridge_window":"berms_south_ridge", "cam_bo_camp_galley":"nextlevel_ironclad_camp",
}
ROUTES = [("berms_waystation",-79),("berms_west_outpost",-92)]

FANS_ROUTE = [("north verge",-472.4,-12.1),("around the wall",-482.55,-11.55),
              ("past the rubble",-482.57,-15.45),
              ("inner yard",-487.1,-20.8),("yard turn",-487.0,-29.95),
              ("sandbag opening",-492.0,-29.95),("under the arch",-501.17,-30.63),
              ("fork and nose",-498.35,-29.2),("at the jig",-495.93,-28.42)]

async def main():
    out=Path(os.environ["ATHEN_OUT"])
    out.mkdir(parents=True,exist_ok=False)
    player=launch(out,Path(os.environ["ATHEN_EXE"]))
    run=Run(out)
    results={"walks":[],"profiles":{}}
    async def cmd(action,**kwargs):
        await run.command(dict(action=action,**kwargs))
    def record_walk(filename,seconds):
        return subprocess.Popen(["ffmpeg","-nostdin","-loglevel","error","-y","-f","x11grab","-framerate","24",
            "-video_size","1920x1080","-i",os.environ["DISPLAY"],"-t",str(seconds),"-vf","scale=960:540",
            "-c:v","libx264","-threads","2","-preset","ultrafast","-crf","24","-pix_fmt","yuv420p",
            str(out/filename)])
    async def start_walk(landmark,yaw):
        await cmd("goto",landmark=landmark)
        await cmd("view",camera="follow")
        await cmd("cameraYaw",yaw=yaw)
        await cmd("cameraPitch",pitch=12)
        await asyncio.sleep(.75)
    async def walk_to(x,z):
        deadline=time.monotonic()+18
        while time.monotonic()<deadline:
            pos=run.read("snapshot.json")["player"]["position"]
            dx,dz=x-pos[0],z-pos[2]
            dist=math.hypot(dx,dz)
            if dist<.25: return pos
            await cmd("cameraYaw",yaw=math.degrees(math.atan2(dx,dz)))
            await asyncio.sleep(.07)
            key(display,"w",True)
            try: await asyncio.sleep(min(.88,max(.04,(dist-.10)/3.4)))
            finally: key(display,"w",False)
            await asyncio.sleep(.12)
        raise RuntimeError(f"Could not walk to {(x,z)} from {pos}")
    try:
        await start_play(run,player)
        results["environment"]=run.read("environment.json")
        await cmd("settingsSnapshot")
        results["settings"]=run.read("settings.json")
        if os.environ.get("ATHEN_NORTH_CUT_ONLY")=="1":
            from visit_north_cut import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_FOSSIL_WASH_ONLY")=="1":
            from visit_fossil_wash import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_SAIL_LOFT_ONLY")=="1":
            from visit_sail_loft import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results,FANS_ROUTE)
            return
        if os.environ.get("ATHEN_SLIPWARE_ONLY")=="1":
            from visit_slipware import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_TRUMPETS_ONLY")=="1":
            from visit_trumpets import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_PILLAR_ONLY")=="1":
            from visit_pillar import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_BAKEHOUSE_ONLY")=="1":
            from visit_bakehouse import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_WEIGH_ONLY")=="1":
            from visit_weigh import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_GATE_WIND_ONLY")=="1":
            from visit_gate_wind import visit
            display=focus()
            await visit(run,cmd,walk_to,record_walk,display,results)
            return
        if os.environ.get("ATHEN_DUST_ONLY")=="1":
            from visit_dust_line import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_PALMS_ONLY")=="1":
            from visit_palms import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_KNOLL_ONLY")=="1":
            from visit_knoll import visit
            display=focus()
            await visit(run,cmd,walk_to,display,results)
            return
        if os.environ.get("ATHEN_COLONY_ONLY")=="1":
            from visit_colony import visit
            display=focus()
            await visit(run,cmd,walk_to,record_walk,display,results)
            return
        if os.environ.get("ATHEN_WINDPUMP_ONLY")=="1":
            from visit_windpump import visit
            display=focus()
            await visit(run,cmd,walk_to,record_walk,display,results)
            return
        if os.environ.get("ATHEN_FOLIO_ONLY")=="1":
            from visit_folio import visit
            display=focus()
            await visit(run,cmd,walk_to,results)
            return
        if os.environ.get("ATHEN_SHORE_ONLY")=="1":
            from visit_shore import visit
            display=focus()
            await visit(run,cmd,walk_to,results)
            return
        if os.environ.get("ATHEN_RECEIVING_ONLY")=="1":
            from visit_receiving import visit
            display=focus()
            await visit(run,cmd,walk_to,results)
            return
        if os.environ.get("ATHEN_DUNES_VISIT_ONLY")=="1":
            from visit_dunes import visit
            display=focus()
            await visit(run,cmd,walk_to,results)
            return
        if os.environ.get("ATHEN_POST_VISIT_ONLY")=="1":
            from visit_post import visit
            display=focus()
            await visit(run,cmd,walk_to,results)
            return
        if os.environ.get("ATHEN_FANS_SALVAGE_ONLY")=="1":
            await cmd("timeSet",hour=13)
            await cmd("timePause",paused=True)
            await cmd("heal")
            await start_walk("berms_west_outpost",-90)
            await cmd("cameraBoom",boom=0)
            display=focus()
            results["salvageWalk"]={}
            for name,x,z in FANS_ROUTE:
                results["salvageWalk"][name]=await walk_to(x,z)
                if name in ("inner yard","under the arch"):
                    await cmd("heal")
            for name,x,z in [("back through the opening",-492,-29.95),("back in the yard",-487,-29.95),
                             ("beside the crates",-484,-26.15)]:
                pos=await walk_to(x,z)
                results["salvageWalk"][name]=pos
            await cmd("heal")
            await cmd("cameraYaw",yaw=math.degrees(math.atan2(-482.2-pos[0],-26-pos[2])))
            await cmd("cameraPitch",pitch=15)
            await asyncio.sleep(.6)
            before=run.read("snapshot.json")
            prompt=before["interaction"]["prompt"]
            assert "search the warden arms crates" in prompt.lower(),prompt
            await run.capture("crate-ready")
            key(display,"e",True)
            try: await asyncio.sleep(.10)
            finally: key(display,"e",False)
            for _ in range(40):
                await asyncio.sleep(.15)
                if run.read("snapshot.json")["session"]["state"]=="Loot": break
            assert run.read("snapshot.json")["session"]["state"]=="Loot"
            loot=run.read("crafting.json")
            cache=next(c for c in loot["caches"] if c["source"]=="Warden arms crates")
            assert cache["stacks"]>0
            await run.capture("crate-contents")
            key(display,"t",True)
            try: await asyncio.sleep(.10)
            finally: key(display,"t",False)
            await asyncio.sleep(.6)
            after=run.read("snapshot.json")
            gained={item:count-before["session"]["quantities"].get(item,0)
                    for item,count in after["session"]["quantities"].items()
                    if count>before["session"]["quantities"].get(item,0)}
            assert gained,(loot["lastLoot"],after["session"]["notice"])
            results["armsCrates"]={"before":prompt,"stacksFound":cache["stacks"],"received":gained}
            await run.capture("crate-searched")
            results["passed"]=True
            return
        cameras=dict(CAMERAS)
        if os.environ.get("ATHEN_SLIPWARE")=="1":
            cameras["cam_bo_karaveen_ware"]="berms_caravan"
        if os.environ.get("ATHEN_TRUMPETS")=="1":
            cameras["cam_bo_south_wash_flowers"]="nextlevel_southern_cache"
        if os.environ.get("ATHEN_PILLAR")=="1":
            cameras["cam_bo_pillar_alcove"]="berms_first_contact"
        if os.environ.get("ATHEN_BAKEHOUSE")=="1":
            cameras["cam_bo_camp_bakehouse"]="nextlevel_ironclad_camp"
        if os.environ.get("ATHEN_WEIGH_HOUSE")=="1":
            cameras["cam_bo_weigh_house"]="berms_first_contact"
        if os.environ.get("ATHEN_GATE_WIND")=="1":
            cameras["cam_bo_gate_wind"]="checkpoint_road"
        if os.environ.get("ATHEN_WASH_PALMS")=="1":
            cameras["cam_bo_wash_palms"]="berms_waystation"
        if os.environ.get("ATHEN_TEST_HOUSE")=="1":
            cameras.update({"cam_bo_knoll_test_house":"berms_relay_knoll","cam_bo_knoll_bench":"berms_relay_knoll"})
        if os.environ.get("ATHEN_DUST_LINE")=="1":
            cameras["cam_bo_dust_line"]="nextlevel_reaper_den"
        if os.environ.get("ATHEN_RIDGE_COLONY")=="1":
            cameras["cam_bo_ridge_colony"]="berms_south_ridge"
        if os.environ.get("ATHEN_DRAW_POINT")=="1":
            cameras["cam_bo_aquifer_draw"]="berms_derrick"
        if os.environ.get("ATHEN_WAYSTATION_FOLIO")=="1":
            cameras["cam_bo_waystation_folio"]="berms_waystation"
        if os.environ.get("ATHEN_SOUTH_SHORE")=="1":
            cameras["cam_bo_ridge_shore"]="berms_south_ridge"
        if os.environ.get("ATHEN_TUBE_RECEIVING")=="1":
            cameras["cam_bo_tube_receiving"]="berms_tube_pylon"
        if os.environ.get("ATHEN_DUNE_PHOTOS")=="1":
            cameras["cam_bo_survey_plates"]="berms_north_dunes"
        if os.environ.get("ATHEN_SURVEY_OFFICE")=="1":
            cameras.update(RECLAMATION_CAMERAS)
            cameras.update({"cam_bo_survey_office":"berms_waystation",
                            "cam_bo_chart_wall":"berms_waystation", "cam_bo_core_archive":"berms_derrick",
                            "cam_bo_northgate_tram":"berms_first_contact", "cam_bo_wash_screen":"berms_scrapyard"})
        if os.environ.get("ATHEN_WASH_CROSSING")=="1":
            cameras["cam_bo_wash_crossing"]="berms_waystation"
            cameras["cam_bo_wheelwright"]="berms_caravan"
            cameras["cam_bo_sorting_shade"]="berms_scrapper_camp"
        if os.environ.get("ATHEN_MESA_TERRACE")=="1":
            cameras["cam_bo_terrace"]="berms_mesa_roost"
        if os.environ.get("ATHEN_SALT_WORKS")=="1":
            cameras["cam_bo_mineral_pools"]="nextlevel_southern_cache"
        if os.environ.get("ATHEN_FANS_SAILER")=="1":
            cameras["cam_bo_sailer"]="berms_west_outpost"
        if os.environ.get("ATHEN_POST_RETURNS")=="1":
            cameras["cam_bo_post_returns"]="nextlevel_post_relay"
        results["reviewCameras"]=list(cameras)
        for hour in [13,20.5]:
            await cmd("timeSet",hour=hour)
            await cmd("timePause",paused=True)
            previous=None
            for camera,landmark in cameras.items():
                if previous!=landmark:
                    await cmd("heal")
                    await cmd("goto",landmark=landmark)
                    previous=landmark
                await cmd("view",camera=camera)
                await asyncio.sleep(1.2)
                await run.capture(f"{camera}-{hour}")
                if camera=="cam_westgate_post":
                    await cmd("profileStart")
                    await asyncio.sleep(5)
                    await cmd("profileStop")
                    results["profiles"][f"{camera}-h{float(hour)}"]=summarize(run.read("profile.json"))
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
        video=record_walk("waystation-approach.mp4",5.0)
        key(display,"w",True)
        try: await asyncio.sleep(3.9)
        finally: key(display,"w",False)
        await asyncio.to_thread(video.wait,15)
        assert video.returncode==0
        if os.environ.get("ATHEN_SURVEY_OFFICE")=="1":
            await cmd("goto",landmark="berms_waystation")
            await cmd("view",camera="follow")
            await cmd("cameraBoom",boom=0)
            await cmd("cameraPitch",pitch=2)
            # Approach from the southeast trail, walk in through the front door, then out the rear.
            results["officeWalk"]={}
            for name,x,z in [("trail",-251.2,55.7),("front ramp",-260.2,62.7),
                             ("threshold",-259.42,64.90),("inside",-258.60,66.25),
                             ("reading position",-257.50,66.13),("back door",-254.40,66.99),
                             ("outside",-253.44,68.66)]:
                results["officeWalk"][name]=await walk_to(x,z)
                if name=="reading position":
                    await cmd("cameraYaw",yaw=18)
                    await asyncio.sleep(.6)
                    await run.capture("chart-first-person")
        if os.environ.get("ATHEN_WASH_CROSSING")=="1":
            await cmd("goto",landmark="berms_waystation")
            await cmd("view",camera="follow")
            await cmd("cameraBoom",boom=0)
            await cmd("cameraPitch",pitch=0)
            results["trailStandardWalk"]={}
            # Approach the two faces through opposite shoulders of the waystation route.
            for name,x,z in [("south",-253.85,53.2),("around the post",-250.8,55.7),
                             ("north",-252.15,58.8)]:
                pos=await walk_to(x,z)
                results["trailStandardWalk"][name]=pos
                if name!="around the post":
                    await cmd("cameraYaw",yaw=math.degrees(math.atan2(-253-pos[0],56-pos[2])))
                    await asyncio.sleep(.6)
                    await run.capture("trail-standard-"+name)
        if os.environ.get("ATHEN_MESA_TERRACE")=="1":
            await cmd("goto",landmark="berms_mesa_roost")
            await cmd("heal")
            await cmd("view",camera="follow")
            await cmd("cameraBoom",boom=0)
            await cmd("cameraPitch",pitch=1)
            route=[("apron",-348.0,92.4),("ramp toe",-348.40,95.03),
                   ("middle of ramp",-351.20,95.03),("deck entry",-354.52,95.03),
                   ("sighting table",-356.30,95.27)]
            results["mesaWalk"]={}
            for name,x,z in route:
                results["mesaWalk"][name]=await walk_to(x,z)
                if name=="ramp toe":
                    ascent=record_walk("mesa-ascent.mp4",7.0)
            assert results["mesaWalk"]["sighting table"][1]-results["mesaWalk"]["ramp toe"][1]>1.25
            await cmd("cameraYaw",yaw=-40)
            await cmd("cameraPitch",pitch=35)
            await asyncio.sleep(.6)
            await run.capture("mesa-compass")
            await cmd("cameraYaw",yaw=105)
            await cmd("cameraPitch",pitch=1)
            await asyncio.sleep(.6)
            await run.capture("mesa-outlook")
            await asyncio.to_thread(ascent.wait,12)
            assert ascent.returncode==0
            await cmd("heal")
            for name,x,z in reversed(route[:-1]):
                results["mesaWalk"]["return "+name]=await walk_to(x,z)
        if os.environ.get("ATHEN_SALT_WORKS")=="1":
            await cmd("heal")
            await cmd("goto",landmark="nextlevel_southern_cache")
            await cmd("view",camera="follow")
            await cmd("cameraBoom",boom=0)
            await cmd("cameraPitch",pitch=4)
            results["saltWalk"]={}
            for name,x,z in [("cache perimeter",-245,-134),("wash approach",-252.4,-133.2),
                             ("crust rim",-256.6,-134.0),("dry pool",-257.05,-135.37),
                             ("drying bed",-259.37,-136.14)]:
                pos=await walk_to(x,z)
                results["saltWalk"][name]=pos
                if name=="wash approach":
                    await cmd("heal")
                if name in ("dry pool","drying bed"):
                    tx,tz,pitch=(-257.46,-137.18,39) if name=="dry pool" else (-260.8,-134.5,16)
                    await cmd("cameraYaw",yaw=math.degrees(math.atan2(tx-pos[0],tz-pos[2])))
                    await cmd("cameraPitch",pitch=pitch)
                    await asyncio.sleep(.6)
                    await run.capture("salt-"+name.replace(" ","-"))
        if os.environ.get("ATHEN_FANS_SAILER")=="1":
            await cmd("heal")
            await cmd("goto",landmark="berms_west_outpost")
            await cmd("view",camera="follow")
            await cmd("cameraBoom",boom=0)
            await cmd("cameraPitch",pitch=2)
            results["sailerWalk"]={}
            # Follow the north end of the existing wall, then pass through the yard's sandbag opening.
            for name,x,z in FANS_ROUTE:
                pos=await walk_to(x,z)
                results["sailerWalk"][name]=pos
                if name in ("inner yard","sandbag opening"):
                    await cmd("heal")
                if name=="sandbag opening":
                    arrival=record_walk("west-fans-arrival.mp4",8.0)
                views={"under the arch":(-501.25,-28.82,12,"sailer-cockpit"),
                       "fork and nose":(-499.71,-28.49,30,"sailer-fork"),
                       "at the jig":(-497.01,-27.01,20,"sailer-runner")}
                if name in views:
                    tx,tz,pitch,file=views[name]
                    await cmd("cameraYaw",yaw=math.degrees(math.atan2(tx-pos[0],tz-pos[2])))
                    await cmd("cameraPitch",pitch=pitch)
                    await asyncio.sleep(.6)
                    await run.capture(file)
            await asyncio.to_thread(arrival.wait,15)
            assert arrival.returncode==0
        if os.environ.get("ATHEN_INSPECTION_LIGHT")=="1":
            await cmd("goto",landmark="berms_west_outpost")
            await cmd("view",camera="cam_bo_sailer")
            for hour in (13,20.5):
                await cmd("timeSet",hour=hour)
                for on in (False,True):
                    await cmd("setActive",prefix="West Fans beam lamp",active=on)
                    assert run.read("set-active.json")["changed"]==1
                    await asyncio.sleep(.8)
                    await run.capture(f"inspection-{'on' if on else 'off'}-{hour}")
        if os.environ.get("ATHEN_STATIONARY_AB")=="1":
            results["stationaryComparisons"]=[]
            for hour in [13,20.5]:
                await cmd("timeSet",hour=hour)
                await cmd("timePause",paused=True)
                for camera,landmark in [("cam_westgate_post","checkpoint_road"),
                                        ("cam_bx_waystation","berms_waystation"),
                                        ("cam_bx_west_outpost","berms_west_outpost")]:
                    await cmd("goto",landmark=landmark)
                    await cmd("view",camera=camera)
                    for enabled in [False,True,False,True]:
                        await cmd("setActive",prefix="Outpost extensions",active=enabled)
                        assert run.read("set-active.json")["changed"]==1
                        await asyncio.sleep(.9)
                        await cmd("profileStart")
                        await asyncio.sleep(3.25)
                        await cmd("profileStop")
                        results["stationaryComparisons"].append(dict(camera=camera,hour=hour,
                            enabled=enabled,**summarize(run.read("profile.json"))))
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
