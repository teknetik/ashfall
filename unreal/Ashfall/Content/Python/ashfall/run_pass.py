"""Single entry for importer runs (same step convention as the Unity Editor passes).

  run_pass.py --steps calibrate,textures,meshes,materials,data,characters,place,verify --tag TAG
              [--run-dir DIR] [--scene FILE] [--only-slice] [--limit N] [--batch-size N] [--force]
              [--allow-missing] [--keep-going]

Inside the editor it is started by Tools/run_ashfall_pass.py through -ExecutePythonScript. Writes result.json,
errors.json, importer.log and one report per step into the run directory, and raises SystemExit(1) when any step
logged an error (the 5.9 EditorPythonExecuter turns that into process exit code 1).
"""
import argparse
import sys

from . import paths, runctx

STEP_ORDER = ("calibrate", "textures", "meshes", "materials", "inspect", "data", "characters", "place", "people", "ward-robots", "benches", "combat-assets", "combat", "interact", "vehicles", "replacements", "primitive-replacements", "restore-originals", "lattice-setup", "garage-setup", "north-wall-close", "atmosphere", "look", "interiors", "infirmary-setup",
              "ui", "item-icons", "slot-icons", "rig-audit", "rig", "wardrobe", "metahuman-probe", "metahuman-pilot", "metahuman-rig", "metahuman-motion-matching", "metahuman-cast", "metahuman-cloth", "nav", "niagara", "ui-icons", "audio", "audio-volumes", "combat-music", "narrative-voices", "narrative-portraits", "sky-lumen", "hero-look", "perf-cull", "world-optimize", "wall-fortify", "env-fidelity", "terrain-dress", "living-city", "chaos-and-prune", "ui-diegetic", "sequencer-setup", "world-streaming", "polish-look", "polish-buildings", "polish-audio", "verify", "capture")


def parse(argv):
    ap = argparse.ArgumentParser(prog="run_pass")
    ap.add_argument("--steps", required=True, help="comma list of: " + ",".join(STEP_ORDER))
    ap.add_argument("--tag", default="adhoc")
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--scene", default=str(paths.SCENE_JSON))
    ap.add_argument("--only-slice", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-size", type=int, default=0)
    ap.add_argument("--force", action="store_true", help="re-import assets even when newer than their source")
    ap.add_argument("--allow-missing", action="store_true", help="verify: missing assets are warnings")
    ap.add_argument("--keep-going", action="store_true", help="run later steps after a failing step")
    opts = ap.parse_args(argv)
    steps = [s.strip() for s in opts.steps.split(",") if s.strip()]
    bad = [s for s in steps if s not in STEP_ORDER]
    if bad:
        ap.error("unknown steps: %s" % bad)
    if "capture" in steps and steps[-1] != "capture":
        ap.error("capture must be the last step (it finishes the run from a tick callback)")
    opts.step_list = steps
    return opts


def _module(step):
    import importlib
    name = {"calibrate": "calibrate", "textures": "import_textures", "meshes": "import_meshes",
            "materials": "build_materials", "data": "import_data", "characters": "import_characters",
            "place": "place_scene", "people": "place_people", "ward-robots": "ward_robots_setup", "benches": "bench_place", "combat-assets": "import_combat_assets", "combat": "place_combat", "interact": "place_interact", "vehicles": "import_vehicles", "replacements": "replacements", "primitive-replacements": "primitive_replacements", "restore-originals": "restore_originals", "lattice-setup": "lattice_setup", "garage-setup": "garage_setup", "north-wall-close": "north_wall_close", "atmosphere": "atmosphere", "look": "look_apply", "interiors": "look_interiors", "infirmary-setup": "infirmary_setup", "verify": "verify", "inspect": "inspect_assets", "ui": "ui_assets", "item-icons": "import_item_icons", "slot-icons": "import_slot_icons", "rig-audit": "rig_audit", "rig": "rig_pipeline", "wardrobe": "wardrobe_setup", "metahuman-probe": "metahuman_probe", "metahuman-pilot": "metahuman_pilot", "metahuman-rig": "metahuman_rig", "metahuman-motion-matching": "metahuman_motion_matching", "metahuman-cast": "metahuman_cast", "metahuman-cloth": "metahuman_cloth", "nav": "nav_setup", "niagara": "niagara_setup", "ui-icons": "import_ui_icons", "audio": "audio_setup", "audio-volumes": "audio_volumes", "combat-music": "import_combat_music", "narrative-voices": "import_narrative_voices", "narrative-portraits": "import_narrative_portraits", "sky-lumen": "sky_lumen", "hero-look": "hero_look", "perf-cull": "perf_cull", "world-optimize": "world_optimize", "wall-fortify": "wall_fortify", "env-fidelity": "env_fidelity", "terrain-dress": "terrain_dress", "living-city": "living_city", "chaos-and-prune": "chaos_and_prune", "ui-diegetic": "ui_diegetic", "sequencer-setup": "sequencer_setup", "world-streaming": "world_streaming", "polish-look": "polish_look", "polish-buildings": "polish_buildings", "polish-audio": "polish_audio", "capture": "capture"}[step]
    return importlib.import_module("ashfall." + name)


def main(argv=None):
    opts = parse(sys.argv[1:] if argv is None else argv)
    ctx = runctx.RunContext(opts.run_dir, opts.tag)
    ctx.info("run_pass steps=%s tag=%s scene=%s only_slice=%s limit=%s force=%s"
             % (opts.step_list, opts.tag, opts.scene, opts.only_slice, opts.limit, opts.force))
    summary = {"steps": {}, "argv": sys.argv[1:] if argv is None else list(argv)}
    scene = None
    for step in opts.step_list:
        ctx.step = step
        before = len(ctx.errors)
        try:
            needs_scene = step in ("textures", "meshes", "materials", "inspect", "place", "look", "interiors", "verify", "replacements", "vehicles") or \
                (step == "data" and paths.Path(opts.scene).exists())
            if scene is None and needs_scene:
                from . import scene as S
                scene, warnings = S.load_valid(opts.scene)
                empty = [w for w in warnings if "has no file" in w]
                if empty:
                    ctx.info("scene.json: %d meshes have no GLB (exporter: empty in the source); renderers using them "
                             "are skipped" % len(empty))
                rest = [w for w in warnings if "has no file" not in w]
                for w in rest[:200]:
                    ctx.warn("scene.json: %s" % w)
                if len(rest) > 200:
                    ctx.warn("scene.json: %d more warnings" % (len(rest) - 200))
            if step == "capture":
                if ctx.errors and not opts.keep_going:
                    raise RuntimeError("earlier steps failed; capture not started")
                deferred_before = before

                def finish(result, _before=deferred_before):
                    summary["steps"]["capture"] = {"result": result, "errors": len(ctx.errors) - _before}
                    ctx.step = None
                    summary["ok"] = not ctx.errors
                    ctx.close(summary)

                _module(step).run(ctx, opts, finish)
                ctx.info("capture running from the tick callback; the run finishes there")
                return 0
            result = _module(step).run(ctx, opts, scene=scene) if step != "calibrate" else _module(step).run(ctx, opts)
            summary["steps"][step] = {"result": result, "errors": len(ctx.errors) - before}
        except Exception as e:
            ctx.error("step %s aborted" % step, e)
            summary["steps"][step] = {"aborted": str(e), "errors": len(ctx.errors) - before}
        ctx.info("step %s finished with %d errors" % (step, len(ctx.errors) - before))
        if len(ctx.errors) > before and not opts.keep_going:
            ctx.info("stopping after failing step %s" % step)
            break
    ctx.step = None
    ok = not ctx.errors
    summary["ok"] = ok
    ctx.close(summary)
    if not ok:
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    main()
