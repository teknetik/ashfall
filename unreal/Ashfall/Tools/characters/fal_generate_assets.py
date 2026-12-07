"""FAL 3D asset generator for Ashfall modular character wardrobe.

Reads FAL_KEY from <repo>/.env (never prints or logs the key), submits
Tripo3D v2.5 image-to-3d / text-to-3d jobs in parallel, polls until complete,
and downloads GLB meshes + metadata into unreal/Ashfall/SourceArt/Characters/RawFAL/.

Pure HTTP — does not touch local GPU/RAM or unity.lock.
"""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import json
import sys
import time
from pathlib import Path

import requests

_TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
from fal_common import FalQuotaError, load_fal_key  # noqa: E402


REPO_ROOT = Path(__file__).resolve().parents[4]
RAW_OUT_DIR = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters/RawFAL"
CONCEPT_IMG = REPO_ROOT / "concept_art/main_male_human_player_character.jpg"

QUEUE_BASE = "https://queue.fal.run"


def image_to_data_uri(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def run_fal_job(
    job_id: str,
    endpoint: str,
    payload: dict,
    api_key: str,
    out_dir: Path,
    timeout_s: int = 360,
) -> dict:
    glb_path = out_dir / f"{job_id}.glb"
    meta_path = out_dir / f"{job_id}.json"
    if glb_path.exists() and glb_path.stat().st_size > 1024:
        print(f"[skip] {job_id}: already exists ({glb_path.stat().st_size // 1024} KB)")
        return {"id": job_id, "status": "cached", "glb": str(glb_path)}

    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }

    submit_url = f"{QUEUE_BASE}/{endpoint}"
    resp = requests.post(submit_url, headers=headers, json=payload, timeout=60)
    if resp.status_code in (402, 429) or "credit" in resp.text.lower() or "exhausted" in resp.text.lower():
        raise FalQuotaError(f"FAL quota/credit error ({resp.status_code}) on {job_id}: {resp.text[:200]}")
    if resp.status_code >= 400:
        raise RuntimeError(f"FAL submit error ({resp.status_code}) on {job_id}: {resp.text[:300]}")

    submit_data = resp.json()
    status_url = submit_data.get("status_url")
    response_url = submit_data.get("response_url")
    request_id = submit_data.get("request_id", "unknown")
    print(f"[submitted] {job_id} -> {endpoint} (req={request_id})")

    t0 = time.time()
    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"FAL job {job_id} timed out after {timeout_s}s")
        time.sleep(4)
        st = requests.get(status_url, headers=headers, timeout=30)
        if st.status_code in (402, 429):
            raise FalQuotaError(f"FAL quota error ({st.status_code}) polling {job_id}")
        if st.status_code >= 400:
            raise RuntimeError(f"FAL poll error ({st.status_code}) on {job_id}: {st.text[:200]}")
        st_json = st.json()
        state = st_json.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"FAL job {job_id} failed: {st_json}")

    res = requests.get(response_url, headers=headers, timeout=60)
    if res.status_code in (402, 429):
        raise FalQuotaError(f"FAL quota error ({res.status_code}) fetching {job_id}")
    if res.status_code >= 400:
        raise RuntimeError(f"FAL result error ({res.status_code}) on {job_id}: {res.text[:300]}")

    result_data = res.json()

    # Extract GLB URL from Tripo3D or Rodin response shapes
    glb_url = None
    for key in ("pbr_model", "model_mesh", "base_model", "model"):
        entry = result_data.get(key)
        if isinstance(entry, dict) and entry.get("url"):
            glb_url = entry["url"]
            break
    if not glb_url and isinstance(result_data.get("model_mesh"), str):
        glb_url = result_data["model_mesh"]

    if not glb_url:
        raise RuntimeError(f"No GLB URL found in FAL response for {job_id}: keys={list(result_data.keys())}")

    dl = requests.get(glb_url, timeout=120)
    dl.raise_for_status()
    glb_path.write_bytes(dl.content)

    # Save scrubbed metadata (no keys)
    meta = {
        "id": job_id,
        "endpoint": endpoint,
        "request_id": request_id,
        "bytes": len(dl.content),
        "elapsed_s": round(time.time() - t0, 1),
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[done] {job_id}: {len(dl.content) // 1024} KB in {meta['elapsed_s']}s")
    return {"id": job_id, "status": "ok", "glb": str(glb_path), **meta}


def get_jobs(batch: str) -> list[tuple[str, str, dict]]:
    hero_jobs = [
        (
            "fal_hero_armor_chest",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Worn olive green sci-fi tactical segmented chest plate armor with layered curved "
                    "shoulder pauldrons, armored collar, backplate, and small glowing cyan LED indicator strips, "
                    "standalone hollow torso armor piece without any human body or head, symmetrical front-facing, "
                    "realistic scratched matte military olive metal and dark rubber straps, game-ready PBR"
                ),
                "texture": "HD",
                "pbr": True,
                "face_limit": 12000,
                "auto_size": False,
            },
        ),
        (
            "fal_hero_belt_pouches",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Worn olive drab military sci-fi tactical utility belt with rectangular canvas and polymer "
                    "ammo pouches arranged around the waist and a heavy rectangular front buckle, hollow ring "
                    "standalone belt with no human body, realistic weathered PBR fabric and matte metal, symmetrical"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 6000,
                "auto_size": False,
            },
        ),
        (
            "fal_hero_boots",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Pair of rugged olive green armored sci-fi combat boots with segmented shin greaves "
                    "and heavy lugged rubber soles, standing upright parallel side by side facing forward, "
                    "realistic scratched matte olive armor and dark leather, game-ready PBR, symmetrical"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 8000,
                "auto_size": False,
            },
        ),
        (
            "fal_hero_concept_full",
            "tripo3d/tripo/v2.5/image-to-3d",
            {
                "image_url": image_to_data_uri(CONCEPT_IMG),
                "texture": "HD",
                "pbr": True,
                "face_limit": 20000,
                "auto_size": False,
            },
        ),
    ]

    ward_jobs = [
        (
            "fal_ward_guard_vest",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Weathered dark olive and charcoal post-apocalyptic settlement guard armored plate carrier vest "
                    "with shoulder buckles, front magazine pouches, and worn steel chest plate, standalone hollow "
                    "vest with no human body or mannequin, symmetrical front-facing, realistic worn PBR fabric and steel"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 8000,
                "auto_size": False,
            },
        ),
        (
            "fal_ward_pack_field",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Rugged weathered olive-brown canvas and leather survival field backpack with rolled blanket "
                    "on top, metal buckles, side utility pouches, and shoulder straps, standalone game prop, "
                    "realistic dusty worn PBR fabric and leather, symmetrical"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 7000,
                "auto_size": False,
            },
        ),
        (
            "fal_ward_cargo_rig",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Industrial post-apocalyptic courier heavy tubular steel external frame cargo backpack rig "
                    "with strapped rugged supply box, cylindrical canister, and webbing harness, realistic weathered "
                    "painted metal and dusty canvas PBR game prop, symmetrical"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 8000,
                "auto_size": False,
            },
        ),
        (
            "fal_ward_helmet",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Weathered frontier settlement watch patrol helmet with short visor brim, side ear guards, "
                    "and scratched olive-grey painted steel shell, hollow open underside, standalone game prop, "
                    "realistic worn PBR metal and leather straps, symmetrical front-facing"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 5000,
                "auto_size": False,
            },
        ),
        (
            "fal_ward_goggles_cap",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Weathered dusty canvas mechanic utility work cap with brass and leather protective welding "
                    "goggles resting on the front crown above the brim, hollow open underside, standalone game prop, "
                    "realistic worn PBR fabric leather and scratched brass, symmetrical front-facing"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 5000,
                "auto_size": False,
            },
        ),
        (
            "fal_ward_headscarf",
            "tripo3d/tripo/v2.5/text-to-3d",
            {
                "prompt": (
                    "Weathered desert scavenger woven cloth hood and draped scarf cowl wrap with wide open front "
                    "face opening, sun-bleached dusty ochre-tan linen fabric folds, standalone hollow garment "
                    "without head, realistic PBR woven cloth, symmetrical front-facing"
                ),
                "texture": "standard",
                "pbr": True,
                "face_limit": 5000,
                "auto_size": False,
            },
        ),
    ]

    if batch == "hero":
        return hero_jobs
    if batch == "ward":
        return ward_jobs
    return hero_jobs + ward_jobs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", choices=["hero", "ward", "all"], default="hero")
    parser.add_argument("--only", nargs="*", default=None)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    api_key = load_fal_key(REPO_ROOT)
    RAW_OUT_DIR.mkdir(parents=True, exist_ok=True)

    jobs = get_jobs(args.batch)
    if args.only:
        only_set = set(args.only)
        jobs = [j for j in jobs if j[0] in only_set]

    results = []
    quota_err = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(run_fal_job, jid, ep, payload, api_key, RAW_OUT_DIR): jid
            for jid, ep, payload in jobs
        }
        for fut in concurrent.futures.as_completed(futs):
            jid = futs[fut]
            try:
                results.append(fut.result())
            except FalQuotaError as qe:
                print(f"[QUOTA ERROR] {qe}", file=sys.stderr)
                quota_err = str(qe)
            except Exception as exc:
                print(f"[ERROR] {jid}: {exc}", file=sys.stderr)
                results.append({"id": jid, "status": "error", "error": str(exc)})

    print(json.dumps({"batch": args.batch, "results": results, "quota_error": quota_err}, indent=2))
    if quota_err:
        sys.exit(42)
    if any(r.get("status") == "error" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
