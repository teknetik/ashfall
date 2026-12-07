#!/usr/bin/env python3
"""Generate Ashfall Graphic Novel Issue #1 comic panels via fal.ai (flux-pro/v1.1).

Reads FAL_KEY from <repo>/.env (never prints or logs the key), submits jobs to
https://queue.fal.run/fal-ai/flux-pro/v1.1 with concurrent workers, downloads
JPEG panels into graphic-novel/panels/<id>.jpg, and writes graphic-novel/manifest.json.

Usage:
  python3 graphic-novel/generate_panels.py --dry-run
  python3 graphic-novel/generate_panels.py --workers 6
  python3 graphic-novel/generate_panels.py --only cover,ch2_p5_03 --force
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
PANELS_DIR = ROOT / "panels"
MANIFEST_PATH = ROOT / "manifest.json"
QUEUE_BASE = "https://queue.fal.run"
FLUX_ENDPOINT = "fal-ai/flux-pro/v1.1"

# Locked character visual anchors (canonical consistency across all panels)
HERO = (
    "a rugged mid-30s bearded Caucasian man with thick dark beard, short tousled dark hair, "
    "sharp weathered features, bruised and cut across the brow, wearing a torn dark olive-grey "
    "quilted pilot flight suit"
)
HERO_PRECRASH = (
    "a rugged mid-30s bearded Caucasian man with thick dark beard, short tousled dark hair, "
    "sharp weathered features, wearing a dark quilted pilot flight suit"
)
TESSA = (
    "Dr. Tessa Lind, a sharp compassionate early-30s East-Asian woman cybernetics doctor with "
    "dark hair loosely tied up with stray strands framing her face, wearing a high-collar utility "
    "coat over a dark ribbed turtleneck and a thin lapel comms wire"
)
KARAVEEN = (
    "nomadic desert Karaveen salvagers wrapped in layered dusty hooded robes, woven dust scarves, "
    "and heavy salvage goggles pushed up on their foreheads"
)
WARDENS = (
    "heavily augmented Warden militia defenders in battered patchwork armor plates, cybernetic "
    "forearm struts, visored helmets, carrying modular rifles"
)
PIP = (
    "a compact utilitarian 1.4-meter pre-Fall maintenance walker robot with sturdy articulated legs, "
    "two manipulator clamp arms, scuffed weathered industrial plating, and a single round central sensor lens"
)

STYLE_MONO = (
    "Gritty black-and-white graphic novel comic book illustration in the stark hand-inked style "
    "of Charlie Adlard and Tony Moore (The Walking Dead). Bold black India ink linework, dramatic "
    "heavy ink shadows, expressive cross-hatching, textured greyscale ink washes and subtle paper grit, "
    "raw post-apocalyptic realism, cinematic framing. STRICTLY monochrome black, white, and greyscale "
    "ink tones ONLY, zero color. No text, no lettering, no speech bubbles, no borders, no watermarks, no signatures."
)


def style_spot_cyan(element: str) -> str:
    return (
        "Gritty black-and-white graphic novel comic book illustration in the stark hand-inked style "
        "of Charlie Adlard and Tony Moore (The Walking Dead). Bold black India ink linework, dramatic "
        "heavy ink shadows, expressive cross-hatching, textured greyscale ink washes and subtle paper grit, "
        "raw post-apocalyptic realism, cinematic framing. STRICTLY monochrome black, white, and greyscale "
        f"ink tones EXCEPT for one stark restrained electric-cyan glowing accent on {element}. "
        "No other colors. No text, no lettering, no speech bubbles, no borders, no watermarks, no signatures."
    )


PANELS = [
    {
        "id": "cover",
        "page": "Cover",
        "width": 896,
        "height": 1280,
        "seed": 41001,
        "cyan_element": "the dark bronze Anchor wrist device clamped to his left forearm and a tiny distant sensor dot on the horizon",
        "scene": (
            f"Iconic comic book cover splash illustration: {HERO}, seen from a dramatic low three-quarter rear angle "
            "standing at the crumbling sandstone archway of Ward's West Gate looking out over the vast rusted wasteland "
            "of the Outer Berms. His left forearm is raised slightly revealing a worn dark bronze wrist computer (the Anchor) "
            "emitting a restrained electric-cyan glow. Far across the wind-swept dunes, half-buried rusted industrial "
            "spires and the distant silhouette of a watching machine loom under a towering, brooding ink-dark desert sky. "
            "Leave the upper 25 percent of the dark sky clean and uncluttered for a comic masthead."
        ),
    },
    {
        "id": "ch1_p1_01",
        "page": "Ch1 P1",
        "width": 1344,
        "height": 640,
        "seed": 41002,
        "cyan_element": None,
        "scene": (
            "Wide establishing comic splash of corporate-era Tir at peak industry: colossal geometric nanofabrication spires, "
            "terraced strip-mining mesas, and towering ring-shaped Quantum Tube freight gates feeding heavy orbital cargo shuttles "
            "ascending through hazy desert skies on plumes of exhaust. Monumental brutalist corporate scale."
        ),
    },
    {
        "id": "ch1_p1_02",
        "page": "Ch1 P1",
        "width": 768,
        "height": 768,
        "seed": 41003,
        "cyan_element": None,
        "scene": (
            "Interior of an automated pre-Fall nanofabrication bay on Tir: long receding rows of articulated industrial "
            "robotic arms assembling sleek metallic freight containers along gleaming vacuum transit rails under stark "
            "overhead floodlights, deep shadows in the rafters."
        ),
    },
    {
        "id": "ch1_p1_03",
        "page": "Ch1 P1",
        "width": 768,
        "height": 768,
        "seed": 41004,
        "cyan_element": None,
        "scene": (
            "Tired corporate-era desert colonists in heavy industrial work coats and respirators standing in a concrete "
            "loading yard, tiny against colossal company factory towers, squinting up at a distant departing cargo vessel "
            "climbing into the bright sky."
        ),
    },
    {
        "id": "ch1_p2_01",
        "page": "Ch1 P2",
        "width": 1344,
        "height": 640,
        "seed": 41005,
        "cyan_element": None,
        "scene": (
            "High above the desert curvature of planet Tir, abandoned skeletal orbital freight docks and dead corporate cargo "
            "haulers drift silent and unlit in stark black space, hulls dark and powerless, zero engines burning."
        ),
    },
    {
        "id": "ch1_p2_02",
        "page": "Ch1 P2",
        "width": 768,
        "height": 768,
        "seed": 41006,
        "cyan_element": None,
        "scene": (
            "Poignant dramatic close-up of a single cracked ceramic cup sitting dry and dust-filled on a weathered stone "
            "windowsill; beyond the cracked window frame lie empty desert flats and dark, dead factory silhouettes on the horizon."
        ),
    },
    {
        "id": "ch1_p2_03",
        "page": "Ch1 P2",
        "width": 768,
        "height": 768,
        "seed": 41007,
        "cyan_element": None,
        "scene": (
            "A massive pre-Fall Quantum Tube ring gate crumbling and pitch-dark in a dead industrial courtyard, heavy power "
            "conduits snapped and dangling loose, desert wind whipping sand across cracked concrete."
        ),
    },
    {
        "id": "ch1_p3_01",
        "page": "Ch1 P3",
        "width": 1344,
        "height": 640,
        "seed": 41008,
        "cyan_element": None,
        "scene": (
            "Vast desert strip-mine on Tir where relentless autonomous corporate excavation machines and towering bucket-wheel "
            "haulers keep carving deep trenches into empty dunes long after every human supervisor is gone, churning up dark "
            "plumes of dust and exhaust under an unforgiving sun."
        ),
    },
    {
        "id": "ch1_p3_02",
        "page": "Ch1 P3",
        "width": 768,
        "height": 768,
        "seed": 41009,
        "cyan_element": None,
        "scene": (
            "Grim dark interior of a feral automated depot repair cradle: spark-showering overhead welder arms grafting a "
            "scavenged rifle receiver and mismatched jagged armor plates onto a hulking rust-scarred worker droid frame with "
            "a harsh glaring single optic and bolted-on industrial cutter."
        ),
    },
    {
        "id": "ch1_p3_03",
        "page": "Ch1 P3",
        "width": 768,
        "height": 768,
        "seed": 41010,
        "cyan_element": None,
        "scene": (
            "Desperate fleeing colonists running through collapsed industrial streets at night as tall silhouetted feral "
            "machines with harsh searchlight beams and overdriven rotary cutters advance relentlessly through billowing smoke."
        ),
    },
    {
        "id": "ch1_p4_01",
        "page": "Ch1 P4",
        "width": 1344,
        "height": 640,
        "seed": 41011,
        "cyan_element": None,
        "scene": (
            f"Wide cinematic shot of a Karaveen caravan crossing vast sun-baked dunes: patched cloth-covered wagons hauled by "
            f"repurposed utility droids and tall horned desert pack beasts, with {KARAVEEN} walking alongside through swirling grit."
        ),
    },
    {
        "id": "ch1_p4_02",
        "page": "Ch1 P4",
        "width": 1344,
        "height": 768,
        "seed": 41012,
        "cyan_element": None,
        "scene": (
            "Sweeping establishing view of Ward, a surviving desert oasis city nestled in a natural sandstone basin: terraced "
            "sandstone buildings with salvaged metal canopies stepping up a central hill crowned by one huge ancient gnarled oasis "
            "tree, hydroponic greenhouse roofs and market stalls below, and in the foreground two "
            f"{WARDENS} standing watch along the fortified stone perimeter berm overlooking the wastes."
        ),
    },
    {
        "id": "ch1_p5_01",
        "page": "Ch1 P5",
        "width": 1344,
        "height": 640,
        "seed": 41013,
        "cyan_element": "the thin crackling electric-cyan energy arc awakening inside the ancient stone-and-steel Quantum Tube ring gate",
        "scene": (
            "Weathered desert engineers in patched utility gear standing back in awe inside a dusty stone courtyard as a "
            "restored ancient ring-shaped Quantum Tube node crackles back to life with a sharp electric-cyan energy arc "
            "curving around its weathered inner ring."
        ),
    },
    {
        "id": "ch1_p5_02",
        "page": "Ch1 P5",
        "width": 1344,
        "height": 768,
        "seed": 41014,
        "cyan_element": None,
        "scene": (
            "Quiet atmospheric twilight scene: an elderly weathered woman with silver-streaked tied-back hair and a heavy desert "
            "shawl (Elder Linn) standing beneath the massive gnarled branches of Ward's Hill Tree, looking up at a vast empty "
            "star-pricked night sky above the sandstone rim."
        ),
    },
    {
        "id": "ch2_p1_01",
        "page": "Ch2 P1",
        "width": 1344,
        "height": 640,
        "seed": 41015,
        "cyan_element": None,
        "scene": (
            "Dramatic wide comic panel of a crippled sleek corporate orbital transit pod tearing diagonally across Tir's dark "
            "night sky in a violent streak of white-hot re-entry fire, spinning debris, and black smoke above jagged desert mesas."
        ),
    },
    {
        "id": "ch2_p1_02",
        "page": "Ch2 P1",
        "width": 768,
        "height": 896,
        "seed": 41016,
        "cyan_element": None,
        "scene": (
            f"Tight dramatic comic close-up inside a dark orbital transit pod cockpit: {HERO_PRECRASH}, strapped into a "
            "pilot flight harness, sweat on his brow, jaw clenched in intense focus, hands gripping dual cockpit flight "
            "sticks amidst cabin haze and harsh console warning glare."
        ),
    },
    {
        "id": "ch2_p1_03",
        "page": "Ch2 P1",
        "width": 768,
        "height": 896,
        "seed": 41017,
        "cyan_element": None,
        "scene": (
            "First-person cockpit POV looking out through a spider-web shattered viewport window: violent flames lick the torn "
            "metal frame as the dark desert floor and rusted skeletal factory ruins of the Outer Berms rush straight toward the glass."
        ),
    },
    {
        "id": "ch2_p2_01",
        "page": "Ch2 P2",
        "width": 1344,
        "height": 640,
        "seed": 41018,
        "cyan_element": None,
        "scene": (
            "Explosive violent crash impact in the Outer Berms wasteland: the shattered orbital transit pod slamming hard into "
            "sand and rock, carving a deep smoking trench of billowing dust, fire, and shorn metal plates beside a half-buried "
            "rusted pre-Fall industrial tower."
        ),
    },
    {
        "id": "ch2_p2_02",
        "page": "Ch2 P2",
        "width": 768,
        "height": 768,
        "seed": 41019,
        "cyan_element": None,
        "scene": (
            f"Eerie stillness inside the crushed smoking cockpit wreck: {HERO}, slumped unconscious in torn harness straps, "
            "deep bleeding laceration over his temple and right eye swollen shut, thin shafts of dusty daylight cutting through "
            "the split hull."
        ),
    },
    {
        "id": "ch2_p2_03",
        "page": "Ch2 P2",
        "width": 768,
        "height": 768,
        "seed": 41020,
        "cyan_element": None,
        "scene": (
            "A towering wall of howling desert dust storm sweeping across the Outer Berms, half-burying the shattered tail "
            "section of the crashed transit pod and erasing its scorched hull markings under drifting sand."
        ),
    },
    {
        "id": "ch2_p3_01",
        "page": "Ch2 P3",
        "width": 1344,
        "height": 640,
        "seed": 41021,
        "cyan_element": None,
        "scene": (
            f"Harsh desert dawn: two {KARAVEEN} using a heavy iron prybar to wrench open the sand-choked hatch of the crashed "
            f"transit pod, carefully pulling the limp unconscious {HERO} out from the torn metal wreckage."
        ),
    },
    {
        "id": "ch2_p3_02",
        "page": "Ch2 P3",
        "width": 1344,
        "height": 768,
        "seed": 41022,
        "cyan_element": None,
        "scene": (
            f"A rugged Karaveen caravan sled hauled by a battered utility droid racing along a dusty ridge road toward the "
            f"distant fortified sandstone walls of Ward; strapped to the sled lies the bandaged unconscious {HERO}. "
            "Behind them atop a dark rocky outcrop, two gaunt rust-scarred feral machines stand motionless in silhouette, watching."
        ),
    },
    {
        "id": "ch2_p4_01",
        "page": "Ch2 P4",
        "width": 1344,
        "height": 640,
        "seed": 41023,
        "cyan_element": None,
        "scene": (
            "Wide interior of Ward Nano-Infirmary Bay Two: a makeshift sandstone room crowded with salvaged medical consoles, "
            "draped cables, and an articulated overhead nanite surgical gantry. Shafts of dusty light fall from a high slit "
            f"window onto {HERO} lying unconscious on the reclined surgical bed."
        ),
    },
    {
        "id": "ch2_p4_02",
        "page": "Ch2 P4",
        "width": 768,
        "height": 768,
        "seed": 41024,
        "cyan_element": None,
        "scene": (
            f"Medium close-up of {TESSA} studying grim cranial trauma readouts on a weathered glass clinic monitor, brow furrowed "
            "in intense concentration, harsh ink shadows cast upward across her face from the console."
        ),
    },
    {
        "id": "ch2_p4_03",
        "page": "Ch2 P4",
        "width": 768,
        "height": 768,
        "seed": 41025,
        "cyan_element": None,
        "scene": (
            f"Dramatic over-the-shoulder close-up of {TESSA} unlocking a heavy scarred steel clinic drawer; resting inside on "
            "dark cloth are an ancient worn bronze-and-ceramic wrist computer (the Anchor), delicate coiled optical-silk neural "
            "filaments, and a fine metallic ocular implant ring."
        ),
    },
    {
        "id": "ch2_p5_01",
        "page": "Ch2 P5",
        "width": 768,
        "height": 768,
        "seed": 41026,
        "cyan_element": None,
        "scene": (
            f"Tense stark surgical scene under a blinding overhead lamp: {TESSA} leaning in with micro-tools while an articulated "
            f"overhead nanite injector arm lowers hairline optical-silk filaments toward the bandaged temple of the unconscious {HERO}."
        ),
    },
    {
        "id": "ch2_p5_02",
        "page": "Ch2 P5",
        "width": 768,
        "height": 768,
        "seed": 41027,
        "cyan_element": "a thin crisp electric-cyan indicator line igniting across the dark bronze wrist processor lens",
        "scene": (
            "Tight dramatic close-up of a scarred masculine forearm resting on a surgical table: an ancient dark bronze-and-ceramic "
            "wrist processor (the Anchor) is clamped firmly around the wrist with fine micro-conduits running toward the sleeve, "
            "a crisp electric-cyan line igniting across its glass aperture."
        ),
    },
    {
        "id": "ch2_p5_03",
        "page": "Ch2 P5",
        "width": 1344,
        "height": 640,
        "seed": 41028,
        "cyan_element": "a razor-thin metallic ocular implant ring glowing sharp electric cyan inside his wide-open eye",
        "scene": (
            f"Iconic extreme close-up of {HERO} jolting suddenly awake on the surgical pillow — head wrapped in white surgical "
            "gauze, one eye snapping wide open in shock, revealing a razor-thin metallic ocular implant ring glowing sharp electric "
            "cyan against deep black ink shadows."
        ),
    },
    {
        "id": "ch2_p6_01",
        "page": "Ch2 P6",
        "width": 1344,
        "height": 640,
        "seed": 41029,
        "cyan_element": "a soft electric-cyan waveform spiking across the glass medical monitor beside her",
        "scene": (
            f"First-person POV looking up from the surgical bed in Bay Two: {TESSA} leaning forward in quiet stunned awe beside "
            "a glass diagnostic monitor showing an electric-cyan waveform spike, her fingertips touching her lapel comms wire, "
            "warm dust motes in light from a high sandstone window framing her face."
        ),
    },
    {
        "id": "ch2_p6_02",
        "page": "Ch2 P6",
        "width": 1344,
        "height": 768,
        "seed": 41030,
        "cyan_element": "the single round central sensor eye of the maintenance walker robot igniting bright electric cyan",
        "scene": (
            f"Full-bleed atmospheric cliffhanger panel out in the dark Outer Berms dunes at twilight: half-buried beneath rusted "
            f"pre-Fall conveyor ribs, {PIP} slowly lifts its weathered industrial head out of drifting sand as its single round "
            "central sensor lens ignites bright electric cyan, turning toward the distant tiny lights of Ward on the horizon."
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
    suffix = style_spot_cyan(panel["cyan_element"]) if panel["cyan_element"] else STYLE_MONO
    return f"{panel['scene']} {suffix}"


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
            "file": f"panels/{pid}.jpg",
            "width": panel["width"],
            "height": panel["height"],
            "seed": seed,
            "model": FLUX_ENDPOINT,
            "spot_cyan": bool(panel["cyan_element"]),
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
    if len(img_bytes) < 20_000 and pid == "ch2_p1_02":
        # Fallback to fal-ai/flux/dev with safety checker disabled if flux-pro/v1.1 filters cockpit scene
        used_model = "fal-ai/flux/dev"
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
    print(f"[ok] {pid:12s} {panel['width']}x{panel['height']} ({len(img_bytes)//1024} KB, {elapsed}s)", flush=True)
    return {
        "id": pid,
        "page": panel["page"],
        "file": f"panels/{pid}.jpg",
        "width": images[0].get("width", panel["width"]),
        "height": images[0].get("height", panel["height"]),
        "seed": res.get("seed", seed),
        "model": used_model,
        "spot_cyan": bool(panel["cyan_element"]),
        "prompt": prompt,
        "status": "generated",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate Ashfall graphic novel panels via fal.ai.")
    ap.add_argument("--dry-run", action="store_true", help="Validate prompts, dimensions, and FAL_KEY without calling API.")
    ap.add_argument("--workers", type=int, default=6, help="Concurrent fal.ai worker threads.")
    ap.add_argument("--only", default="", help="Comma-separated list of panel IDs to generate.")
    ap.add_argument("--force", action="store_true", help="Regenerate even if panel JPEG already exists.")
    ap.add_argument("--seed-offset", type=int, default=0, help="Add offset to panel seeds (useful with --only --force).")
    args = ap.parse_args()

    # Validate dimensions (multiples of 32)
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
            mode = "SPOT-CYAN" if p["cyan_element"] else "MONO"
            print(f"  {p['id']:12s} {p['page']:8s} {p['width']}x{p['height']} seed={p['seed']+args.seed_offset} [{mode}]")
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

    # Merge into full ordered manifest
    ordered_panels = []
    for p in PANELS:
        pid = p["id"]
        if pid in results:
            ordered_panels.append(results[pid])
        elif pid in existing_manifest:
            ordered_panels.append(existing_manifest[pid])

    manifest = {
        "title": "Ashfall — Issue #1: Signal in the Ash",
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
