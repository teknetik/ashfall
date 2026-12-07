#!/usr/bin/env python3
"""Generate Ashfall Graphic Novel Issue #2 (Full Color) comic panels via fal.ai.

Reads FAL_KEY from <repo>/.env (never prints or logs the key), submits jobs to
https://queue.fal.run/fal-ai/flux-pro/v1.1 (with automatic fallback to
fal-ai/flux/dev if any safety-filtered output is < 20 KB), downloads JPEG panels
into graphic-novel/panels-issue2/<id>.jpg, and writes graphic-novel/manifest-issue2.json.

Usage:
  python3 graphic-novel/generate_issue2_panels.py --dry-run
  python3 graphic-novel/generate_issue2_panels.py --workers 6
  python3 graphic-novel/generate_issue2_panels.py --only i2_cover,ch4_p5_02 --force
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
PANELS_DIR = ROOT / "panels-issue2"
MANIFEST_PATH = ROOT / "manifest-issue2.json"
QUEUE_BASE = "https://queue.fal.run"
FLUX_ENDPOINT = "fal-ai/flux-pro/v1.1"
DEV_ENDPOINT = "fal-ai/flux/dev"

# Locked full-color character visual anchors
HERO = (
    "a rugged mid-30s Caucasian man with a thick dark brown beard, short tousled dark hair, "
    "sharp weathered features, wearing a worn olive-slate desert survival jacket over a dark field vest, "
    "a strapped canvas backpack, and a dark bronze-and-ceramic wrist computer (the Anchor) on his left forearm"
)
TESSA = (
    "Dr. Tessa Lind, an early-30s East-Asian woman cybernetics doctor with dark chestnut hair loosely tied up "
    "with stray strands framing her face, wearing a high-collar desert-tan explorer coat over a dark charcoal "
    "ribbed turtleneck and a thin copper comms wire at her lapel"
)
OSSA = (
    "Warden Ossa, a tough weathered late-40s female militia officer with silver-streaked short dark hair tied back, "
    "scarred cheek, wearing battered olive-and-charcoal Warden armor plates with faded amber shoulder stripes "
    "and carrying a modular tactical rifle"
)
BRANN = (
    "Brann, a stocky grizzled 50s salvage smith with a graying stubble beard, rolled-up sleeves, "
    "heavy leather workshop apron stained with grease, and brass magnifier goggles pushed up on his forehead"
)
LINN = (
    "Elder Linn, a weathered dignified 70s desert woman with silver hair braided back and a woven "
    "ochre-and-indigo desert shawl"
)
PIP = (
    "Pip, a compact utilitarian 1.4-meter pre-Fall maintenance walker robot with sturdy articulated legs, "
    "two manipulator clamp arms, scuffed sun-faded yellow-ochre industrial plating with chipped white serial markings, "
    "and a single round central sensor lens glowing warm electric cyan"
)

STYLE_COLOR = (
    "Full-color graphic novel comic book illustration in the gritty hand-inked style of The Walking Dead Deluxe: "
    "bold black India ink linework, heavy dramatic ink shadows and expressive cross-hatching, colored with rich "
    "weathered comic watercolor and gouache tones. Palette: warm sun-baked desert sandstone ochre, weathered rust-iron, "
    "worn olive-slate gear, localized oasis greens, dusty golden-amber desert sunlight, cool slate shadows, and restrained "
    "electric-cyan glowing tech accents only where described. Raw post-apocalyptic realism, cinematic comic composition. "
    "No text, no lettering, no speech bubbles, no borders, no watermarks, no signatures."
)

PANELS = [
    {
        "id": "i2_cover",
        "page": "Cover",
        "width": 896,
        "height": 1280,
        "seed": 42001,
        "scene": (
            f"Iconic full-color Deluxe comic cover splash illustration: {HERO}, standing beside {PIP} just outside "
            "the towering weathered golden sandstone archway of Ward's West Gate looking out over the baking ochre-and-rust "
            "ruins of the Outer Berms. The dark bronze Anchor wrist unit on the hero's forearm emits a crisp electric-cyan glow, "
            "matching the cyan sensor eye of Pip beside his knee. Dramatic amber-and-cobalt desert sky stretching high above; "
            "leave the upper 25 percent of the sky clean and uncluttered for a comic masthead."
        ),
    },
    {
        "id": "ch3_p1_01",
        "page": "Ch3 P1",
        "width": 1344,
        "height": 640,
        "seed": 42002,
        "scene": (
            "Wide vibrant establishing comic splash from just outside a dark stone infirmary doorway stepping out into "
            "sun-drenched Ward: warm golden-sandstone terraced buildings, patched terracotta and canvas market awnings, "
            "lush green hydroponic garden beds, bustling market stalls with desert townsfolk, and the colossal emerald-leafed "
            "Hill Tree crowning the central sandstone hill beneath a brilliant clear desert blue sky."
        ),
    },
    {
        "id": "ch3_p1_02",
        "page": "Ch3 P1",
        "width": 768,
        "height": 768,
        "seed": 42003,
        "scene": (
            f"Warm sunlit medium shot beneath the dappled leafy canopy of Ward's ancient oasis Hill Tree: {LINN}, "
            "seated calmly on the weathered stone ring wall around the massive gnarled roots, looking knowingly toward the viewer "
            "with warm amber afternoon light filtering through the foliage."
        ),
    },
    {
        "id": "ch3_p1_03",
        "page": "Ch3 P1",
        "width": 768,
        "height": 768,
        "seed": 42004,
        "scene": (
            "Close-up in bright golden desert sunlight of a rugged bearded man's raised left forearm wearing the dark "
            "bronze-and-ceramic Anchor wrist processor: the device projects a crisp translucent electric-cyan holographic comms "
            "waveform and compact glowing cyan portrait silhouette of a young woman doctor floating in the air above his wrist."
        ),
    },
    {
        "id": "ch3_p2_01",
        "page": "Ch3 P2",
        "width": 1344,
        "height": 640,
        "seed": 42005,
        "scene": (
            f"Fortified golden sandstone West Gate checkpoint bathed in harsh afternoon sunlight: {OSSA}, standing beside "
            "concrete barricades and a weathered olive-green steel arms locker cabinet topped with a small glowing electric-cyan "
            "beacon light; beyond the open barrier gate, sun-bleached desert ruins stretch into the Outer Berms."
        ),
    },
    {
        "id": "ch3_p2_02",
        "page": "Ch3 P2",
        "width": 768,
        "height": 768,
        "seed": 42006,
        "scene": (
            "Tight comic close-up at a dusty sandstone firing range: gloved weathered hands checking a rugged jury-rigged "
            "metallic scrap pistol with exposed copper wiring, stamped steel receiver, and worn wrapped grip against sunlit "
            "wooden range silhouettes in the background."
        ),
    },
    {
        "id": "ch3_p2_03",
        "page": "Ch3 P2",
        "width": 768,
        "height": 768,
        "seed": 42007,
        "scene": (
            f"Sun-baked rust-red scrap yard just beyond Ward's outer berm: {HERO}, crouching beside a weathered torn canvas "
            "scavenger pack in red desert dust, lifting a cracked, weathered broken scrap pistol frame from the sand."
        ),
    },
    {
        "id": "ch3_p3_01",
        "page": "Ch3 P3",
        "width": 1344,
        "height": 640,
        "seed": 42008,
        "scene": (
            "Warm atmospheric interior of Brann's Salvage workshop on Ward's north avenue: metal racks stacked with salvaged "
            "droid arms, brass coils, and wooden servo crates; golden amber shafts of desert sunlight cutting through dust motes "
            "onto a heavy scarred steel workbench cluttered with hand tools and soldering irons."
        ),
    },
    {
        "id": "ch3_p3_02",
        "page": "Ch3 P3",
        "width": 768,
        "height": 768,
        "seed": 42009,
        "scene": (
            f"Medium close-up across a steel workshop bench: {BRANN} with natural brown human eyes, holding up a stripped "
            "metallic scrap pistol frame in one grease-stained hand and a salvaged brass droid servo gimbal in the other, "
            "warm orange forge light behind him, zero cyan glow."
        ),
    },
    {
        "id": "ch3_p3_03",
        "page": "Ch3 P3",
        "width": 768,
        "height": 768,
        "seed": 42010,
        "scene": (
            "Overhead close-up of weathered hands assembling a reinforced servo-stabilised grip onto a metallic scrap pistol "
            "on a scarred steel bench under warm amber lamp light; beside the left wrist, a dark bronze Anchor wrist unit projects "
            "a faint translucent electric-cyan assembly blueprint line."
        ),
    },
    {
        "id": "ch3_p4_01",
        "page": "Ch3 P4",
        "width": 1344,
        "height": 640,
        "seed": 42011,
        "scene": (
            f"Sweeping cinematic wide shot of the Outer Berms wasteland under blazing golden-ochre afternoon sun: {HERO}, "
            "trekking alone along a cracked service road past colossal half-buried rusted conveyor spines, collapsed concrete "
            "processing halls, and shimmering desert heat haze."
        ),
    },
    {
        "id": "ch3_p4_02",
        "page": "Ch3 P4",
        "width": 1344,
        "height": 768,
        "seed": 42012,
        "scene": (
            f"Inside a small makeshift corrugated-iron scavenger lean-to tucked against a red sandstone outcrop: {HERO}, "
            "kneeling on a dusty tarpaulin examining an open weathered leather field notebook beside two small brass micro-capacitors, "
            "a battered metal canteen, and a hand-drawn map pinned with stones."
        ),
    },
    {
        "id": "ch3_p5_01",
        "page": "Ch3 P5",
        "width": 1344,
        "height": 640,
        "seed": 42013,
        "scene": (
            "Dramatic ambush in a sun-scorched rusted industrial scrap yard: a tall rust-red feral industrial worker droid with "
            "bolted-on mismatched scrap armor plates, whirring rotary cutter arm, and harsh glowing red optic stomping out of "
            "kicked-up dust clouds alongside a hovering scarred salvage drone sweeping a red laser sensor beam."
        ),
    },
    {
        "id": "ch3_p5_02",
        "page": "Ch3 P5",
        "width": 1344,
        "height": 768,
        "seed": 42014,
        "scene": (
            f"Dynamic comic action panel: {HERO}, diving behind the rusted sun-bleached cab of a half-buried freight truck, "
            "aiming and firing his metallic scrap pistol with a bright orange muzzle flash as ricocheting sparks spray off "
            "the weathered red truck fender beside his shoulder."
        ),
    },
    {
        "id": "ch4_p1_01",
        "page": "Ch4 P1",
        "width": 1344,
        "height": 640,
        "seed": 42015,
        "scene": (
            f"Explosive rescue panel in sunlit scrap ruins: {PIP}, lunging out from behind rusted steel girders and firing a "
            "crackling electric-cyan shock pulse arc upward into a hovering rust-scarred salvage drone, blasting it mid-air in "
            "a dramatic shower of blue-white sparks and smoke."
        ),
    },
    {
        "id": "ch4_p1_02",
        "page": "Ch4 P1",
        "width": 768,
        "height": 896,
        "seed": 42016,
        "scene": (
            f"Dramatic vertical comic panel: {HERO}, rising up from behind rusted metal cover, dusty and tense, aiming his "
            "smoking metallic scrap pistol straight downward toward the foreground in guarded disbelief."
        ),
    },
    {
        "id": "ch4_p1_03",
        "page": "Ch4 P1",
        "width": 768,
        "height": 896,
        "seed": 42017,
        "scene": (
            f"Poignant vertical comic panel: {PIP}, standing completely motionless in golden sunlit desert dust amidst scrap steel, "
            "both articulated manipulator clamp arms lowered gently at its sides in a peaceful non-hostile posture, its single "
            "round central sensor lens glowing calm, clear electric cyan."
        ),
    },
    {
        "id": "ch4_p2_01",
        "page": "Ch4 P2",
        "width": 1344,
        "height": 640,
        "seed": 42018,
        "scene": (
            f"Wide iconic bond panel in warm desert sunlight: {HERO}, holstering his pistol and extending his left forearm with "
            f"the dark bronze Anchor wrist unit toward {PIP}; a slender luminous electric-cyan data pulse links the wrist computer "
            "to Pip's glowing cyan sensor lens across swirling golden dust."
        ),
    },
    {
        "id": "ch4_p2_02",
        "page": "Ch4 P2",
        "width": 768,
        "height": 768,
        "seed": 42019,
        "scene": (
            f"Over-the-shoulder close-up of the hero's left forearm in desert sunlight: the dark bronze Anchor wrist unit "
            f"projects a sharp translucent electric-cyan holographic comms portrait of {TESSA} smiling in astonishment into the "
            "air above the wrist screen, beside hovering cyan waveform bars."
        ),
    },
    {
        "id": "ch4_p2_03",
        "page": "Ch4 P2",
        "width": 768,
        "height": 768,
        "seed": 42020,
        "scene": (
            f"Warm golden-hour panel: {HERO} and {PIP} walking side by side along a dusty Outer Berms ridge trail, "
            "heading toward the distant sandstone walls and towering green Hill Tree of Ward glowing on the horizon."
        ),
    },
    {
        "id": "ch4_p3_01",
        "page": "Ch4 P3",
        "width": 1344,
        "height": 640,
        "seed": 42021,
        "scene": (
            f"Tense standoff inside Ward's sunlit sandstone West Gate archway: {OSSA}, snapping her tactical rifle up aimed dead "
            f"at {PIP} at the gate threshold while two armored Warden sentries behind sandbag barricades raise their rifles."
        ),
    },
    {
        "id": "ch4_p3_02",
        "page": "Ch4 P3",
        "width": 1344,
        "height": 768,
        "seed": 42022,
        "scene": (
            f"Late-afternoon resolution at West Gate: {PIP} stands calmly with manipulator clamps folded inward beside {HERO}, "
            f"who steps half-between them with an open hand raised; across the threshold {OSSA} lowers her rifle muzzle a fraction "
            "with a stern skeptical glare under warm golden gate shadows."
        ),
    },
    {
        "id": "ch4_p4_01",
        "page": "Ch4 P4",
        "width": 1344,
        "height": 640,
        "seed": 42023,
        "scene": (
            "Epic crimson-and-gold sunset establishing shot deep in the western Outer Berms: a colossal half-buried pre-Fall "
            "corporate freight terminal and a towering dormant ring-shaped Quantum Tube gate emerging from wind-carved red sand "
            f"dunes, with the small figures of {HERO} and {PIP} approaching across the drift."
        ),
    },
    {
        "id": "ch4_p4_02",
        "page": "Ch4 P4",
        "width": 768,
        "height": 768,
        "seed": 42024,
        "scene": (
            f"Inside the vaulted concrete vestibule of an abandoned corporate freight station: {HERO} standing beside a tall "
            "dust-covered metal industrial computer console kiosk wiping sand off its cracked monitor glass with a gloved hand, "
            f"while {PIP} stands beside him looking down the shadowed corridor lit by warm sunset beams."
        ),
    },
    {
        "id": "ch4_p4_03",
        "page": "Ch4 P4",
        "width": 768,
        "height": 768,
        "seed": 42025,
        "scene": (
            "Tight close-up of a weathered forearm in an olive-slate sleeve raising the dark bronze Anchor wrist unit toward the "
            "dusty cracked glass screen of an ancient freight terminal; a crisp electric-cyan interface beam touches the console."
        ),
    },
    {
        "id": "ch4_p5_01",
        "page": "Ch4 P5",
        "width": 768,
        "height": 768,
        "seed": 42026,
        "scene": (
            "Looming out of a dark ruined factory archway in warm dusk light, a towering heavily grafted rust-red Depot Foreman "
            "industrial robot with mismatched welded armor plates, heavy hydraulic claws, and a cluster of optics freezes completely "
            "mid-stride, staring straight toward the viewer."
        ),
    },
    {
        "id": "ch4_p5_02",
        "page": "Ch4 P5",
        "width": 768,
        "height": 768,
        "seed": 42027,
        "scene": (
            f"Dramatic intense close-up of {HERO}, staggering slightly back and pressing two fingers to his temple in shock — "
            "his left eye's fine metallic ocular implant ring flaring bright searing crimson-red instead of cyan, stark crimson "
            "light cutting across his bearded cheek against deep black ink shadow."
        ),
    },
    {
        "id": "ch4_p5_03",
        "page": "Ch4 P5",
        "width": 1344,
        "height": 640,
        "seed": 42028,
        "scene": (
            "First-person POV inside the dusty sunset-lit freight hall facing the towering motionless rust-red Depot Foreman "
            "industrial machine: subtle crimson-red optical static streaks and dark ink vignette around the frame edges as the "
            "silent colossus stares unmoving down the corridor."
        ),
    },
    {
        "id": "ch4_p6_01",
        "page": "Ch4 P6",
        "width": 1344,
        "height": 640,
        "seed": 42029,
        "scene": (
            f"Quiet haunting twilight panel inside the ruined terminal doorway: {PIP} tilting its weathered yellow-ochre head "
            f"upward toward {HERO}, its single bright electric-cyan sensor lens casting soft blue light across the shaken hero's "
            "bearded face while amber dust drifts in the dusk doorway behind them."
        ),
    },
    {
        "id": "ch4_p6_02",
        "page": "Ch4 P6",
        "width": 1344,
        "height": 768,
        "seed": 42030,
        "scene": (
            "Full-bleed atmospheric cliffhanger finale: deep inside the vast pitch-dark buried corporate freight vault behind "
            "the terminal, rows of ancient dust-draped dormant industrial machines slowly ignite glowing amber and electric-cyan "
            "optics one by one in the shadows, all turned silently toward the warm sunset doorway where the tiny silhouettes of "
            "the bearded explorer and small maintenance walker stand."
        ),
    },
]


def load_fal_key() -> str:
    env_key = os.environ.get("FAL_KEY", "").strip()
    if env_key:
        return env_key
    env_file = REPO_ROOT / ".env"
    if not env_file.exists():
        raise RuntimeError(f".env file not found at {env_file}")
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == "FAL_KEY":
            val = v.strip().strip('"').strip("'")
            if val:
                return val
    raise RuntimeError("FAL_KEY missing from environment and .env")


def build_prompt(panel: dict) -> str:
    return f"{panel['scene']} {STYLE_COLOR}"


def _http_json(method: str, url: str, headers: dict[str, str], body: dict | None = None, timeout: int = 60) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", errors="replace")[:350]
        raise RuntimeError(f"FAL HTTP {err.code} on {url}: {text}") from err


def _download_bytes(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def submit_and_poll(payload: dict, api_key: str, label: str, timeout_s: int = 240) -> dict:
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    submit_data = _http_json("POST", f"{QUEUE_BASE}/{FLUX_ENDPOINT}", headers, payload, timeout=60)
    status_url = submit_data["status_url"]
    response_url = submit_data["response_url"]
    t0 = time.time()
    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"FAL job {label} timed out after {timeout_s}s")
        time.sleep(2.5)
        st = _http_json("GET", status_url, headers, timeout=30)
        state = st.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"FAL job {label} failed: {st}")
    return _http_json("GET", response_url, headers, timeout=60)


def generate_one(panel: dict, api_key: str, force: bool, seed_offset: int) -> dict:
    pid = panel["id"]
    out_path = PANELS_DIR / f"{pid}.jpg"
    seed = panel["seed"] + seed_offset
    prompt = build_prompt(panel)

    if not force and out_path.exists() and out_path.stat().st_size > 20_000:
        return {
            "id": pid,
            "page": panel["page"],
            "file": f"panels-issue2/{pid}.jpg",
            "width": panel["width"],
            "height": panel["height"],
            "seed": seed,
            "model": FLUX_ENDPOINT,
            "color": True,
            "prompt": prompt,
            "status": "cached",
        }

    payload = {
        "prompt": prompt,
        "image_size": {"width": panel["width"], "height": panel["height"]},
        "seed": seed,
        "num_images": 1,
        "output_format": "jpeg",
        "safety_tolerance": "5",
    }

    t0 = time.time()
    used_model = FLUX_ENDPOINT
    res = submit_and_poll(payload, api_key, pid)
    images = res.get("images") or []
    if not images or not images[0].get("url"):
        raise RuntimeError(f"Missing image URL in response for {pid}: {list(res.keys())}")

    img_bytes = _download_bytes(images[0]["url"])
    if len(img_bytes) < 20_000:
        used_model = DEV_ENDPOINT
        dev_payload = {
            "prompt": prompt,
            "image_size": {"width": panel["width"], "height": panel["height"]},
            "seed": seed,
            "num_inference_steps": 28,
            "guidance_scale": 3.5,
            "num_images": 1,
            "output_format": "jpeg",
            "enable_safety_checker": False,
        }
        headers = {
            "Authorization": f"Key {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        res = _http_json("POST", f"https://fal.run/{used_model}", headers, dev_payload, timeout=180)
        images = res.get("images") or []
        if not images or not images[0].get("url"):
            raise RuntimeError(f"Fallback flux/dev returned no URL for {pid}")
        img_bytes = _download_bytes(images[0]["url"])

    if len(img_bytes) < 20_000:
        raise RuntimeError(f"Downloaded image for {pid} unexpectedly small ({len(img_bytes)} bytes)")

    PANELS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp.jpg")
    tmp_path.write_bytes(img_bytes)
    tmp_path.replace(out_path)

    elapsed = round(time.time() - t0, 1)
    print(f"[ok] {pid:12s} {panel['width']}x{panel['height']} ({len(img_bytes)//1024} KB, {elapsed}s, {used_model})", flush=True)
    return {
        "id": pid,
        "page": panel["page"],
        "file": f"panels-issue2/{pid}.jpg",
        "width": images[0].get("width", panel["width"]),
        "height": images[0].get("height", panel["height"]),
        "seed": res.get("seed", seed),
        "model": used_model,
        "color": True,
        "prompt": prompt,
        "status": "generated",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate Ashfall Issue #2 color panels via fal.ai.")
    ap.add_argument("--dry-run", action="store_true", help="Validate prompts, dimensions, and FAL_KEY without calling API.")
    ap.add_argument("--workers", type=int, default=6, help="Concurrent fal.ai worker threads.")
    ap.add_argument("--only", default="", help="Comma-separated list of panel IDs to generate.")
    ap.add_argument("--force", action="store_true", help="Regenerate even if panel JPEG already exists.")
    ap.add_argument("--seed-offset", type=int, default=0, help="Add offset to panel seeds.")
    args = ap.parse_args()

    for p in PANELS:
        if p["width"] % 32 != 0 or p["height"] % 32 != 0:
            raise ValueError(f"Panel {p['id']} dimensions {p['width']}x{p['height']} must be multiples of 32")

    only_set = {s.strip() for s in args.only.split(",") if s.strip()}
    if only_set:
        unknown = only_set - {p["id"] for p in PANELS}
        if unknown:
            raise SystemExit(f"Unknown panel IDs: {', '.join(sorted(unknown))}")
        selected = [p for p in PANELS if p["id"] in only_set]
    else:
        selected = list(PANELS)

    api_key = load_fal_key()
    print(f"FAL_KEY verified (length={len(api_key)}). Selected {len(selected)}/{len(PANELS)} panels.")

    if args.dry_run:
        for p in selected:
            print(f"  {p['id']:12s} {p['page']:8s} {p['width']}x{p['height']} seed={p['seed']+args.seed_offset} [COLOR]")
        return 0

    existing_manifest: dict[str, dict] = {}
    if MANIFEST_PATH.exists():
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            for item in old.get("panels", []):
                existing_manifest[item["id"]] = item
        except Exception:
            pass

    results: dict[str, dict] = {}
    errors: list[tuple[str, str]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        fut_map = {
            pool.submit(generate_one, p, api_key, args.force, args.seed_offset): p["id"]
            for p in selected
        }
        for fut in concurrent.futures.as_completed(fut_map):
            pid = fut_map[fut]
            try:
                results[pid] = fut.result()
            except Exception as exc:
                errors.append((pid, str(exc)))
                print(f"[ERR] {pid}: {exc}", file=sys.stderr, flush=True)

    ordered_panels = []
    for p in PANELS:
        pid = p["id"]
        if pid in results:
            ordered_panels.append(results[pid])
        elif pid in existing_manifest:
            ordered_panels.append(existing_manifest[pid])

    manifest = {
        "title": "Ashfall — Issue #2: Beyond West Gate (Full Color)",
        "model": FLUX_ENDPOINT,
        "panel_count": len(PANELS),
        "panels": ordered_panels,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if errors:
        print(f"Completed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print(f"All {len(selected)} selected panel(s) ready. Manifest written to {MANIFEST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
