"""Step `capture` (real RHI only: ue_pass.sh ... --rhi): first-look screenshots of L_Ward from review cameras.

Opens L_Ward, finishes asset/shader compilation (AutomationUtilsBlueprintLibrary.FinishAllAssetCompilation),
forces textures fully resident, then drives a state machine from a Slate post-tick callback (the editor keeps
ticking because EditorPythonScripting.set_keep_python_script_alive(True)). For each camera a SceneCapture2D at the
camera's transform and horizontal FOV renders into a 1920x1080 RGBA8 render target for CAPTURE_WARM_FRAMES frames
(Lumen, exposure and texture streaming settle with bAlwaysPersistRenderingState), then the target is exported to
<run>/capture/<camera>.png. The level is never saved, so the temporary capture actors and the preview sun angle
do not persist. Must be the last step of a run: it finishes the run itself and quits the editor.

Lighting caveat: in the editor world the time subsystem does not exist, so AAshfallDayCycle keeps its constructor
defaults (sun 10 lux). The step only re-aims that sun (CAPTURE_SUN_ROTATOR) so the city is lit from above.
"""
import json
import os
import time

import unreal

from . import look, paths, ue

CAPTURE_CAMERAS = ("cam_gate", "cam_avenue", "cam_hill")
# Look pass (1 Dec 2026): ASHFALL_CAPTURE_CAMS (comma list) and ASHFALL_CAPTURE_HOURS (comma list, e.g. 13,20.5)
# choose the views. With hours set, each capture lights the editor world the way AAshfallDayCycle::ApplyFrame would at
# that hour (the time subsystem does not exist in the editor), scales the circuit lamps like the light circuit and
# writes MPC_Ward; files are <camera>-<HHMM>.png. Without hours the old preview sun is used (first-import captures).
CAPTURE_SIZE = (1920, 1080)
CAPTURE_WARM_FRAMES = 90           # captures per camera before the saved one
CAPTURE_SETTLE_TICKS = 60          # editor ticks after load before the first capture
CAPTURE_TIMEOUT_S = 1800
CAPTURE_SUN_ROTATOR = (-50.0, 35.0, 0.0)   # pitch, yaw, roll for the preview sun (afternoon-like)
# First live attempt (pool 3000, fully loaded textures, three persistent capture states, realtime viewport) ran the
# 12 GB GPU (5.3 GB used by the desktop) out of memory. Keep the GPU budget small and render one rig at a time.
CONSOLE = ("r.Streaming.PoolSize 700", "r.Streaming.LimitPoolSizeToVRAM 1", "r.Shadow.Virtual.MaxPhysicalPages 1024",
           "r.Nanite.Streaming.StreamingPoolSize 256", "sg.TextureQuality 2", "sg.ShadowQuality 2",
           "sg.GlobalIlluminationQuality 2", "sg.ReflectionQuality 2")


def _env_list(name, default):
    v = os.environ.get(name, "").strip()
    return tuple(x.strip() for x in v.split(",") if x.strip()) if v else default


def _lamp_state(world):
    """Circuit lamps with their authored intensity, for the light-circuit emulation."""
    out = []
    for a in ue.all_actors():
        night = a.actor_has_tag("circuit.nightOnly")
        if not (night or a.actor_has_tag("circuit.practical")):
            continue
        for c in a.get_components_by_class(unreal.LightComponent):
            out.append((c, float(c.get_editor_property("intensity")), night))
    return out


def light_for_hour(ctx, world, day_cycle, lamps, hour):
    """Mirror of AAshfallDayCycle::ApplyFrame + UAshfallLightCircuitComponent::Apply for the editor world."""
    profile = json.loads((paths.DATA_DIR / "daynight_ward_dustbowl.json").read_text())
    tuning = {k: float(day_cycle.get_editor_property("".join("_" + c.lower() if c.isupper() else c for c in k).lstrip("_")))
              for k in look.DAY_CYCLE_TUNING}
    L = look.day_cycle_lighting(profile, hour, tuning)
    p, y, r = L["keyRotator"]
    rot = unreal.Rotator(roll=r, pitch=p, yaw=y)
    col = unreal.LinearColor(*L["keyColor"], 1.0)
    sun, moon = day_cycle.get_editor_property("sun"), day_cycle.get_editor_property("moon")
    for comp, lux in ((sun, L["sunLux"]), (moon, L["moonLux"])):
        comp.set_world_rotation(rot, False, False)
        comp.set_light_color(col, True)
        comp.set_intensity(lux)
    sky = day_cycle.get_editor_property("sky_light")
    sky.set_intensity(L["skyLight"])
    ue.try_set(sky, "lower_hemisphere_color", unreal.LinearColor(*L["skyLower"], 1.0), ctx)
    try:
        sky.recapture_sky()
    except Exception:
        pass
    atmo = day_cycle.get_editor_property("sky_atmosphere")
    atmo.set_sky_luminance_factor(unreal.LinearColor(L["skyLuminance"], L["skyLuminance"], L["skyLuminance"], 1.0))
    fog = day_cycle.get_editor_property("height_fog")
    fog.set_fog_inscattering_color(unreal.LinearColor(*L["fogColor"], 1.0))
    strength = 0.04 + (1.0 - 0.04) * L["lampStrength"]
    for comp, full, night in lamps:
        comp.set_intensity(full * strength)
        comp.set_visibility(not (night and L["lampStrength"] < 0.2))
        comp.set_cast_shadows(L["lampStrength"] >= 0.25)
    mpc = ue.load(paths.MPC)
    if mpc is not None:
        lib = ue.first_attr(unreal, "MaterialLibrary", "KismetMaterialLibrary")
        lib.set_scalar_parameter_value(world, mpc, "LampStrength", L["lampStrength"])
        lib.set_scalar_parameter_value(world, mpc, "NightAmount", L["nightAmount"])
        lib.set_scalar_parameter_value(world, mpc, "TimeOfDay01", (hour % 24) / 24.0)
    ctx.info("capture: hour %.2f sun %.2f lux rot %s sky %.2f bias %.2f lamps %.2f" %
             (hour, L["sunLux"], (round(p, 1), round(y, 1)), L["skyLight"], L["exposureBias"], L["lampStrength"]))
    return L


def _post_settings(day_cycle, exposure_bias, ctx):
    """Copy the look volume's overrides plus this hour's exposure bias into the capture's post settings."""
    settings = None
    for a in ue.all_actors():
        if isinstance(a, unreal.PostProcessVolume) and a.actor_has_tag("ashfall.look"):
            settings = a.get_editor_property("settings")
    if settings is None:
        settings = unreal.PostProcessSettings()
    ue.try_set(settings, "override_auto_exposure_bias", True, ctx)
    ue.try_set(settings, "auto_exposure_bias", float(exposure_bias), ctx)
    return settings


def run(ctx, opts, finish):
    global CAPTURE_CAMERAS
    CAPTURE_CAMERAS = _env_list("ASHFALL_CAPTURE_CAMS", CAPTURE_CAMERAS)
    hours = [float(h) for h in _env_list("ASHFALL_CAPTURE_HOURS", ())]
    out_dir = ctx.run_dir / "capture"
    out_dir.mkdir(parents=True, exist_ok=True)
    world = ue.open_or_create_level(paths.MAP_WARD)
    try:
        ue.levels().editor_set_viewport_realtime(False)   # the offscreen level viewport would render too
    except Exception as e:
        ctx.warn("capture: could not turn the viewport realtime off: %s" % e)
    for c in CONSOLE:
        unreal.SystemLibrary.execute_console_command(world, c)
    cams = {}
    for a in ue.all_actors():
        if isinstance(a, unreal.CameraActor):
            label = str(a.get_actor_label())
            if label in CAPTURE_CAMERAS:
                cams[label] = a
    missing = [c for c in CAPTURE_CAMERAS if c not in cams]
    if missing:
        ctx.error("capture: cameras missing in L_Ward: %s" % missing)
    day_cycle = next((a for a in ue.all_actors() if a.get_class().get_name() == "AshfallDayCycle"), None)
    lamps = _lamp_state(world)
    if not hours:
        sun = day_cycle.get_editor_property("sun") if day_cycle else None   # preview sun only; the level is not saved
        if sun is not None:
            p, y, r = CAPTURE_SUN_ROTATOR
            sun.set_world_rotation(unreal.Rotator(roll=r, pitch=p, yaw=y), False, False)
            ctx.info("capture: preview sun set to pitch %s yaw %s" % (p, y))
    t0 = time.time()
    try:
        unreal.AutomationUtilsBlueprintLibrary.finish_all_asset_compilation()
    except Exception as e:
        ctx.warn("capture: finish_all_asset_compilation: %s" % e)
    ctx.info("capture: asset compilation finished in %.0f s" % (time.time() - t0))

    rigs = []
    for h in (hours or [None]):
        for n in CAPTURE_CAMERAS:
            if n in cams:
                name = n if h is None else "%s-%02d%02d" % (n, int(h), round((h % 1) * 60))
                rigs.append({"name": name, "cam": cams[n], "frames": 0, "comp": None, "hour": h})
    state_hour = {"hour": "unset", "bias": 0.0}

    def make_rig(rig):
        cam = rig["cam"]
        if rig["hour"] is not None and state_hour["hour"] != rig["hour"] and day_cycle is not None:
            L = light_for_hour(ctx, world, day_cycle, lamps, rig["hour"])
            state_hour.update(hour=rig["hour"], bias=L["exposureBias"])
        rt = unreal.RenderingLibrary.create_render_target2d(
            world, CAPTURE_SIZE[0], CAPTURE_SIZE[1], ue.enum_value("TextureRenderTargetFormat", "RTF_RGBA8"),
            unreal.LinearColor(0, 0, 0, 1), False, False)
        cap = ue.actors().spawn_actor_from_class(unreal.SceneCapture2D, cam.get_actor_location(), cam.get_actor_rotation(),
                                                 True)
        comp = cap.get_editor_property("capture_component2d")
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_source", ue.enum_value("SceneCaptureSource", "SCS_FINAL_COLOR_LDR"))
        comp.set_editor_property("capture_every_frame", False)
        comp.set_editor_property("capture_on_movement", False)
        comp.set_editor_property("always_persist_rendering_state", True)
        comp.set_editor_property("fov_angle", ue.component(cam, unreal.CameraComponent).get_editor_property("field_of_view"))
        if rig["hour"] is not None:
            comp.set_editor_property("post_process_settings", _post_settings(day_cycle, state_hour["bias"], ctx))
            comp.set_editor_property("post_process_blend_weight", 1.0)
        rig.update(comp=comp, rt=rt, actor=cap)
    state = {"tick": 0, "i": 0, "handle": None, "files": [], "done": False}

    def stop(ok):
        if state["done"]:
            return
        state["done"] = True
        unreal.unregister_slate_post_tick_callback(state["handle"])
        ctx.write_json("capture-report.json", {"files": state["files"], "missing": missing,
                                               "seconds": round(time.time() - t0, 1)})
        finish({"files": state["files"], "missing": missing, "ok": ok})
        ue.first_attr(unreal, "EditorPythonScriptingLibrary", "EditorPythonScripting").set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

    def tick(_dt):
        try:
            state["tick"] += 1
            if time.time() - t0 > CAPTURE_TIMEOUT_S:
                ctx.error("capture: timed out after %d s" % CAPTURE_TIMEOUT_S)
                return stop(False)
            if state["tick"] < CAPTURE_SETTLE_TICKS:
                return
            if state["i"] >= len(rigs):
                return stop(not missing)
            rig = rigs[state["i"]]
            if rig["comp"] is None:
                make_rig(rig)
            rig["comp"].capture_scene()
            if rig["frames"] in (0, 2, 30):
                # The first renders submit the shader jobs for what the view sees; wait for them (and any other
                # asset compilation) so the saved frame never shows default materials (look pass, 1 Dec 2026).
                t = time.time()
                try:
                    unreal.AutomationLibrary.finish_loading_before_screenshot()
                except Exception as e:
                    ctx.warn("capture: finish_loading_before_screenshot: %s" % e)
                if time.time() - t > 1:
                    ctx.info("capture: %s waited %.0f s for shaders/assets" % (rig["name"], time.time() - t))
            rig["frames"] += 1
            if rig["frames"] >= CAPTURE_WARM_FRAMES:
                unreal.RenderingLibrary.export_render_target(world, rig["rt"], str(out_dir), rig["name"] + ".png")
                f = out_dir / (rig["name"] + ".png")
                if f.exists():
                    state["files"].append(str(f))
                    ctx.info("capture: wrote %s (%d bytes)" % (f, f.stat().st_size))
                else:
                    ctx.error("capture: export did not produce %s" % f)
                ue.actors().destroy_actor(rig["actor"])   # frees its persistent view state before the next rig
                rig["comp"] = rig["rt"] = None
                ue.gc()
                state["i"] += 1
        except Exception as e:
            ctx.error("capture: tick failed", e)
            stop(False)

    ue.first_attr(unreal, "EditorPythonScriptingLibrary", "EditorPythonScripting").set_keep_python_script_alive(True)
    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    return {"deferred": True}
