#!/usr/bin/env python3
"""Generate 28 distinct PBR 3D prop assets via fal.ai (flux/dev concept -> Hyper3D Rodin v2.5).

Reads FAL_KEY from <repo>/.env (never prints or logs the key), generates a studio
reference image per asset into unreal/Ashfall/SourceArt/RodinPrimitives/concepts/<id>.png,
submits Rodin v2.5 image-to-3D jobs, polls until complete, downloads GLBs into
unreal/Ashfall/SourceArt/RodinPrimitives/raw/<id>.glb, and validates glTF2 geometry & PBR textures.

Pure HTTP — does not touch local GPU/RAM or unity.lock.
"""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import fcntl
import json
import struct
import sys
import time
from pathlib import Path

from fal_common import FalQuotaError, load_fal_key

import requests


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "RodinPrimitives"
CONCEPT_DIR = OUT_ROOT / "concepts"
RAW_DIR = OUT_ROOT / "raw"
LEDGER_PATH = OUT_ROOT / "fal_ledger.json"

FLUX_URL = "https://fal.run/fal-ai/flux/dev"
RODIN_ENDPOINT = "fal-ai/hyper3d/rodin/v2.5"
QUEUE_BASE = "https://queue.fal.run"

STUDIO_STYLE = (
    "Single standalone 3D game prop asset centered in frame, slightly elevated front three-quarter studio view "
    "clearly showing front face and depth, isolated on a plain solid light-grey studio background, soft even "
    "diffuse studio lighting, no shadows on background, no ground plane, no people, no hands, no text, no letters, "
    "no numbers, no logos. Realistic gritty post-apocalyptic desert-colony sci-fi PBR materials, scratched painted "
    "metal, sun-faded olive and rust tones, dusty seams, bolted industrial construction, AAA game art."
)

FLAT_STUDIO_STYLE = (
    "Single standalone 3D game prop asset lying flat on an invisible surface, elevated three-quarter top-down studio "
    "view clearly showing top surface and thickness, isolated on a plain solid light-grey studio background, soft even "
    "diffuse studio lighting, no shadows on background, no ground plane, no people, no hands, no text, no letters, "
    "no numbers, no logos. Realistic gritty post-apocalyptic desert-colony sci-fi PBR materials, scratched metal, "
    "dusty weathered surfaces, AAA game art."
)

ASSET_SPECS: list[tuple[str, str, str]] = [
    # Group 1 — Outer Berms Progression Interactables
    (
        "padlocked_warden_crate",
        STUDIO_STYLE,
        "Rugged rectangular military Warden field supply crate (wider than tall, about 1.1m wide by 0.8m tall): "
        "olive-drab painted steel body with heavy riveted corner bumpers, horizontal reinforcing ribs, recessed side "
        "carry handles, hinged lid clasps, and a prominent heavy steel front latch hasp loop ready for a padlock "
        "(empty hasp, no padlock attached yet), dusty weathered desert wear.",
    ),
    (
        "rusted_padlock",
        STUDIO_STYLE,
        "Heavy industrial rusted cast-iron security padlock standing upright front-facing: thick curved steel "
        "U-shackle, chunky riveted rectangular iron lock body, keyhole plate on front, pitted dark rust and worn "
        "oiled gunmetal patina, rugged post-apocalyptic hardware.",
    ),
    (
        "powered_salvage_locker",
        STUDIO_STYLE,
        "Armored industrial salvage supply chest (wider than tall, about 1.1m wide by 0.8m tall): weathered dark "
        "slate-grey steel locker box with heavy lid latches, and an external dead electrical capacitor junction box "
        "bolted onto the front face with coiled black rubber conduit hoses, empty twin cylindrical capacitor sockets, "
        "and an unlit glass indicator bezel.",
    ),
    (
        "warden_cipher_crate",
        STUDIO_STYLE,
        "Heavy Warden tactical security strongbox crate (wider than tall, about 1.1m wide by 0.8m tall): matte "
        "charcoal-grey and olive-slate armored steel case with beveled protective lid corners, dual compression clamps, "
        "and a recessed armored mechanical-digital cipher keypad lock module with small blank push buttons and rotary "
        "dial on the front face.",
    ),
    (
        "field_data_slate",
        FLAT_STUDIO_STYLE,
        "Compact rugged military desert field data tablet slate lying flat: thick beveled dark polymer and brushed "
        "gunmetal protective bumper frame, dusty scratched dark-glass screen with a subtle hairline crack, side brass "
        "memory crystal port and toggle switch.",
    ),
    (
        "survey_cairn_beacon",
        STUDIO_STYLE,
        "Tall desert survey cairn beacon assembly (about 2.2m tall): stacked weathered desert stones at the base "
        "anchoring a three-legged tubular rusted steel tripod mast, topped by a compact optical survey rangefinder head, "
        "small tilted solar vane, and an amber glass sighting beacon dome at the peak.",
    ),
    (
        "waystation_lattice_relay",
        STUDIO_STYLE,
        "Standing frontier sci-fi Lattice fast-travel relay kiosk monolith (about 1.7m tall): bolted weathered "
        "slate-grey and dark steel pedestal housing, angled armored control console with recessed glowing cyan-tinted "
        "CRT display screen, side cooling louvers, heavy armored power conduit ribs, and a compact directional "
        "transceiver dish stub on top.",
    ),
    # Group 2 — Freight Investigation Quest Props
    (
        "scavenger_field_notebook",
        FLAT_STUDIO_STYLE,
        "Battered open leather-bound scavenger field journal lying flat: worn cracked dark-brown leather cover, "
        "ruffled yellowed paper pages with faint pencil smudge lines (no readable text), and a loose dog-eared "
        "sketch sheet held by a rusted metal binder clip on top.",
    ),
    (
        "cairn_marked_stone_plaque",
        FLAT_STUDIO_STYLE,
        "Weathered flat-cut desert slate and riveted iron survey marker plaque: rough chipped stone slab bound "
        "with rusted iron edge brackets and three pale chalk-like carved tally grooves on its face, dusty desert grit.",
    ),
    (
        "leaning_freight_spar",
        STUDIO_STYLE,
        "Tall industrial salvage yard steel I-beam signal spar standing upright (about 2.5m tall): rusted dark "
        "structural steel I-beam post with bolted square base gusset plate and a chipped weathered red-painted "
        "sheet-metal directional loading vane bolted near the top.",
    ),
    (
        "loading_rail_section",
        FLAT_STUDIO_STYLE,
        "Modular short section of weathered narrow-gauge industrial freight loading track (about 1.5m wide): two "
        "parallel rusted steel I-rails bolted with heavy iron tie-plates and spikes across a thick weathered creosote "
        "timber sleeper beam.",
    ),
    (
        "telemetry_report_receiver",
        FLAT_STUDIO_STYLE,
        "Compact rugged cast-steel desktop freight telemetry recorder box: heavy dark gunmetal metal casing with "
        "chamfered corners, recessed red status indicator bar strip, metal toggle switches, knurled rotary dial, "
        "and a stubby coaxial antenna connector.",
    ),
    (
        "cargo_release_lever_post",
        STUDIO_STYLE,
        "Industrial waist-high mechanical cargo release lever post (about 1.1m tall): bolted dark black-steel square "
        "pedestal stanchion with flanged floor base, cast switchbox housing on top, and a chunky chipped red-painted "
        "steel emergency pull-lever handle sticking out to the side.",
    ),
    (
        "maintenance_relay_pedestal",
        STUDIO_STYLE,
        "Industrial steel freight maintenance control pedestal (about 0.95m tall): sturdy square black-steel column "
        "with floor anchor bolts supporting a sloped waist-high junction box housing with red-painted armored trim "
        "frame, mechanical breaker toggles, and small analog pressure dial.",
    ),
    (
        "acknowledgement_receiver_pedestal",
        STUDIO_STYLE,
        "Industrial communications listening post pedestal (about 0.95m tall): dark steel column with floor flange "
        "supporting a waist-high radio receiver console with weathered bone-ivory painted trim bezel, perforated "
        "speaker grille, tuning knobs, and a short vertical receiver rod antenna.",
    ),
    # Group 3 — Interactive Posts, Boards & Service Stanchions (each distinct!)
    (
        "warden_distress_post",
        STUDIO_STYLE,
        "Warden emergency field radio distress beacon post (about 1.15m tall): heavy bolted steel stanchion post "
        "holding a weathered ochre-yellow armored emergency field callbox with perforated speaker grille, coiled "
        "handset cord, protective cage around an amber beacon dome on top, and a thin whip antenna.",
    ),
    (
        "expedition_notice_board",
        STUDIO_STYLE,
        "Settlement field expedition bulletin board stand (about 1.15m tall): weathered timber and bolted iron upright "
        "post supporting a framed weathered ochre-painted sheet-metal notice board with pinned paper manifest sheets "
        "and a top metal clipboard clamp (no readable text).",
    ),
    (
        "trailhead_waymarker_post",
        STUDIO_STYLE,
        "Desert frontier trailhead directional waymarker post (about 1.15m tall): rough salvaged timber and rusted "
        "angle-iron post anchored in a small stone collar, bearing a riveted faded ochre-painted pointed arrow sign "
        "plate and weathered reflector studs.",
    ),
    (
        "freight_dispatch_lectern",
        STUDIO_STYLE,
        "Karaveen freight yard dispatch tally lectern (about 1.15m tall): sturdy welded black-steel pedestal with "
        "angled sloped faded ochre metal waybill desk surface, brass spring manifest clip, small side lantern hook, "
        "and worn chalk-dusted edges.",
    ),
    (
        "mule_service_stanchion",
        STUDIO_STYLE,
        "Roadside desert vehicle mechanic service stanchion (about 1.15m tall): grease-stained dark iron workshop "
        "pedestal with small mid-height steel tool tray, side coiled rubber air hose hook, and an angled ochre-painted "
        "maintenance spec plate on top.",
    ),
    (
        "mule_upgrade_bay_post",
        STUDIO_STYLE,
        "Vehicle workshop performance tuning bay pedestal (about 1.15m tall): industrial riveted steel frame post "
        "with an angled ochre-painted diagnostic faceplate, recessed analog volt-ampere meter housing, and heavy "
        "braided power coupler socket on the side.",
    ),
    (
        "hauler_recovery_callbox",
        STUDIO_STYLE,
        "Heavy-haul transport bay recovery callbox stanchion (about 1.25m tall): stout rusted steel I-beam post "
        "with heavy gusset plate, riveted ochre-painted bay control box, heavy steel recovery hook bracket on the "
        "side, and a caged amber warning lamp on top.",
    ),
    # Group 4 — Cargo, Pallets, Range & Ward Props
    (
        "karaveen_provision_crate",
        STUDIO_STYLE,
        "Compact carryable Karaveen desert freight provision crate (roughly cube-shaped, 0.5m): weathered faded "
        "olive-green painted wood-and-composite supply case with riveted steel corner edge guards, recessed side carry "
        "grips, and two heavy buckled dark canvas tie-down straps wrapped around it.",
    ),
    (
        "freight_cargo_pallet",
        FLAT_STUDIO_STYLE,
        "Heavy-duty industrial freight cargo pallet skid (roughly 0.68m square, low 0.14m profile): weathered grey "
        "rough-sawn timber deck slats bolted onto three heavy dark steel runner skids with welded corner brackets.",
    ),
    (
        "freight_stock_cradle",
        STUDIO_STYLE,
        "Sturdy waist-low warehouse cargo staging cradle stand (about 0.65m cube): bolted dark steel angle-iron "
        "trestle frame with cross-bracing legs and a heavy perforated steel grating top deck.",
    ),
    (
        "warden_range_proof_post",
        STUDIO_STYLE,
        "Heavy Warden firing-range ballistic proofing stand (about 2.2m tall): thick poured concrete anchor block "
        "footing holding a tall bolted timber and dark steel upright beam with top T-crossbar and a scarred thick "
        "composite wooden-and-steel target backboard mounted at chest height.",
    ),
    (
        "oasis_herb_growing_rack",
        STUDIO_STYLE,
        "Reclaimed timber two-tier desert garden herb growing rack (about 1.5m wide by 1.5m tall): weathered grey "
        "salvaged wood frame with four vertical posts, diagonal side braces, and two wide slatted wooden shelves "
        "holding shallow dusty terracotta and tin planter trays.",
    ),
    (
        "aquifer_standpipe_valve",
        STUDIO_STYLE,
        "Weathered municipal desert water aquifer standpipe (about 0.96m tall): vertical rusted cast-iron utility "
        "pipe rising from a bolted floor flange with two heavy flanged pipe collar rings, pale mineral crust stains, "
        "and a worn red-iron and brass spoked shutoff handwheel valve near the top.",
    ),
]


def ledger_update(fn):
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER_PATH, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        raw = f.read()
        rows = json.loads(raw) if raw.strip() else []
        res = fn(rows)
        f.seek(0)
        f.truncate()
        json.dump(rows, f, indent=2)
        return res


def image_to_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def generate_concept(asset_id: str, style: str, desc: str, seed: int, api_key: str) -> Path:
    out = CONCEPT_DIR / f"{asset_id}.png"
    if out.exists() and out.stat().st_size > 10_000:
        print(f"[concept skip] {asset_id}")
        return out

    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": f"{style} Object: {desc}",
        "image_size": {"width": 1024, "height": 1024},
        "num_inference_steps": 28,
        "guidance_scale": 3.5,
        "num_images": 1,
        "output_format": "png",
        "enable_safety_checker": True,
        "seed": seed,
    }
    t0 = time.time()
    resp = requests.post(FLUX_URL, headers=headers, json=payload, timeout=180)
    if resp.status_code in (402, 429) or "credit" in resp.text.lower() or "exhausted" in resp.text.lower():
        raise FalQuotaError(f"FAL quota/credit error ({resp.status_code}) on concept {asset_id}: {resp.text[:200]}")
    if resp.status_code >= 400:
        raise RuntimeError(f"Flux error ({resp.status_code}) on {asset_id}: {resp.text[:300]}")
    data = resp.json()
    imgs = data.get("images") or []
    if not imgs or not imgs[0].get("url"):
        raise RuntimeError(f"Flux missing image URL for {asset_id}: {list(data.keys())}")
    dl = requests.get(imgs[0]["url"], timeout=120)
    dl.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(dl.content)
    print(f"[concept ok] {asset_id}: {len(dl.content) // 1024} KB in {time.time() - t0:.1f}s")
    return out


def inspect_glb(glb_path: Path) -> dict:
    b = glb_path.read_bytes()
    if len(b) < 20 or b[:4] != b"glTF":
        raise RuntimeError(f"{glb_path.name} is not a valid GLB file")
    jl = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + jl])
    lo = [1e30, 1e30, 1e30]
    hi = [-1e30, -1e30, -1e30]
    verts = 0
    tris = 0
    for mesh in js.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is not None:
                acc = js["accessors"][pos_idx]
                verts += int(acc.get("count", 0))
                if "min" in acc and "max" in acc:
                    for i in range(3):
                        lo[i] = min(lo[i], float(acc["min"][i]))
                        hi[i] = max(hi[i], float(acc["max"][i]))
            idx_acc = prim.get("indices")
            if idx_acc is not None:
                tris += int(js["accessors"][idx_acc].get("count", 0)) // 3
    if verts <= 0:
        raise RuntimeError(f"{glb_path.name} has 0 vertices")
    images = [
        {"name": img.get("name", ""), "mime": img.get("mimeType", "")}
        for img in js.get("images", [])
    ]
    mats = js.get("materials", [])
    return {
        "vertices": verts,
        "triangles": tris,
        "bounds_m": [round(hi[i] - lo[i], 4) for i in range(3)],
        "image_count": len(images),
        "images": images,
        "material_count": len(mats),
    }


def generate_rodin_model(asset_id: str, concept_path: Path, seed: int, api_key: str, timeout_s: int = 600) -> dict:
    glb_path = RAW_DIR / f"{asset_id}.glb"
    meta_path = RAW_DIR / f"{asset_id}.json"
    if glb_path.exists() and glb_path.stat().st_size > 10_000:
        info = inspect_glb(glb_path)
        print(f"[rodin skip] {asset_id}: cached ({glb_path.stat().st_size // 1024} KB, {info['triangles']} tris)")
        return {"id": asset_id, "status": "cached", "glb": str(glb_path), **info}

    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    job_key = f"rodin_prim:{asset_id}:s{seed}"

    def book_or_resume(rows):
        for r in rows:
            if r["id"] == job_key and r.get("state") not in ("rejected", "failed"):
                return dict(r), False
        rows.append({"id": job_key, "endpoint": RODIN_ENDPOINT, "state": "booked", "time": time.strftime("%FT%T")})
        return dict(rows[-1]), True

    def update_row(**kw):
        def _upd(rows):
            for r in reversed(rows):
                if r["id"] == job_key:
                    r.update(kw)
                    return r
            return None
        ledger_update(_upd)

    row, is_new = ledger_update(book_or_resume)
    t0 = time.time()

    if is_new:
        payload = {
            "input_image_urls": [image_to_data_uri(concept_path)],
            "tier": "Gen-2",
            "quality_mesh_option": "50K Triangle",
            "material": "PBR",
            "geometry_file_format": "glb",
            "seed": seed % 65536,
        }
        # First try fal-ai/hyper3d/rodin/v2.5 with image_urls / Gen-2.5-High (matching gen.py)
        payload_v25 = {
            "image_urls": [image_to_data_uri(concept_path)],
            "tier": "Gen-2.5-High",
            "quality_mesh_option": "50K Triangle",
            "material": "PBR",
            "geometry_file_format": "glb",
            "seed": seed % 65536,
        }
        submit_url = f"{QUEUE_BASE}/{RODIN_ENDPOINT}"
        resp = requests.post(submit_url, headers=headers, json=payload_v25, timeout=120)
        if resp.status_code == 422:
            # Fallback if schema changed to input_image_urls / Gen-2
            resp2 = requests.post(submit_url, headers=headers, json=payload, timeout=120)
            if resp2.status_code < 400:
                resp = resp2
        if resp.status_code in (402, 429) or "credit" in resp.text.lower() or "exhausted" in resp.text.lower():
            update_row(state="rejected", note=f"{resp.status_code}")
            raise FalQuotaError(f"FAL quota/credit error ({resp.status_code}) on {asset_id}: {resp.text[:200]}")
        if resp.status_code >= 400:
            update_row(state="rejected" if resp.status_code in (400, 401, 403, 413, 422) else "uncertain",
                       note=f"{resp.status_code} {resp.text[:200]}")
            raise RuntimeError(f"Rodin submit error ({resp.status_code}) on {asset_id}: {resp.text[:350]}")
        q = resp.json()
        update_row(
            state="submitted",
            request_id=q.get("request_id", ""),
            status_url=q["status_url"],
            response_url=q["response_url"],
        )
        row.update(q)
        print(f"[rodin submitted] {asset_id} (req={q.get('request_id', '?')})")
    else:
        if "status_url" not in row:
            raise RuntimeError(f"{asset_id} ledger entry has no status_url (state={row.get('state')}); inspect {LEDGER_PATH}")
        print(f"[rodin resume] {asset_id} (req={row.get('request_id', '?')})")

    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"Rodin job {asset_id} timed out after {timeout_s}s")
        time.sleep(5)
        st = requests.get(row["status_url"], headers=headers, timeout=30)
        if st.status_code in (402, 429):
            raise FalQuotaError(f"FAL quota error ({st.status_code}) polling {asset_id}")
        if st.status_code >= 400:
            continue
        sj = st.json()
        state = sj.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            update_row(state="failed", note=str(sj)[:200])
            raise RuntimeError(f"Rodin job {asset_id} failed: {sj}")

    res = requests.get(row["response_url"], headers=headers, timeout=90)
    if res.status_code in (402, 429):
        raise FalQuotaError(f"FAL quota error ({res.status_code}) fetching {asset_id}")
    if res.status_code >= 400:
        update_row(state="failed", note=f"{res.status_code} {res.text[:200]}")
        raise RuntimeError(f"Rodin response error ({res.status_code}) on {asset_id}: {res.text[:300]}")

    rdata = res.json()
    glb_url = None
    for key in ("model_mesh", "pbr_model", "base_model", "model"):
        val = rdata.get(key)
        if isinstance(val, dict) and val.get("url"):
            glb_url = val["url"]
            break
    if not glb_url and isinstance(rdata.get("model_meshes"), list):
        for entry in rdata["model_meshes"]:
            if isinstance(entry, dict) and entry.get("url") and str(entry.get("url")).endswith(".glb"):
                glb_url = entry["url"]
                break
    if not glb_url:
        raise RuntimeError(f"No GLB URL in Rodin response for {asset_id}: keys={list(rdata.keys())}")

    dl = requests.get(glb_url, timeout=180)
    dl.raise_for_status()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    glb_path.write_bytes(dl.content)
    info = inspect_glb(glb_path)
    update_row(state="done")

    meta = {
        "id": asset_id,
        "endpoint": RODIN_ENDPOINT,
        "request_id": row.get("request_id", ""),
        "seed": seed % 65536,
        "bytes": len(dl.content),
        "elapsed_s": round(time.time() - t0, 1),
        **info,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[rodin ok] {asset_id}: {len(dl.content) // 1024} KB, {info['triangles']} tris, bounds={info['bounds_m']} in {meta['elapsed_s']}s")
    return {"id": asset_id, "status": "ok", "glb": str(glb_path), **info}


def process_one(idx: int, asset_id: str, style: str, desc: str, api_key: str) -> dict:
    seed = 26120 + idx
    concept_path = generate_concept(asset_id, style, desc, seed, api_key)
    return generate_rodin_model(asset_id, concept_path, seed, api_key)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", default=None, help="Subset of asset IDs to generate")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    api_key = load_fal_key(REPO_ROOT)
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    jobs = [(i, aid, st, desc) for i, (aid, st, desc) in enumerate(ASSET_SPECS)]
    if args.only:
        only = set(args.only)
        unknown = only - {aid for _, aid, _, _ in jobs}
        if unknown:
            raise SystemExit(f"Unknown asset IDs: {sorted(unknown)}")
        jobs = [j for j in jobs if j[1] in only]

    results = []
    quota_err = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(process_one, idx, aid, st, desc, api_key): aid for idx, aid, st, desc in jobs}
        for fut in concurrent.futures.as_completed(futs):
            aid = futs[fut]
            try:
                results.append(fut.result())
            except FalQuotaError as qe:
                print(f"[QUOTA ERROR] {qe}", file=sys.stderr)
                quota_err = str(qe)
            except Exception as exc:
                print(f"[ERROR] {aid}: {exc}", file=sys.stderr)
                results.append({"id": aid, "status": "error", "error": str(exc)})

    print(json.dumps({"count": len(results), "results": sorted(results, key=lambda r: r["id"]), "quota_error": quota_err}, indent=2))
    if quota_err:
        sys.exit(42)
    if any(r.get("status") == "error" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
