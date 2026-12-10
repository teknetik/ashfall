#!/usr/bin/env python3
"""Generate 3 loyal Ward NPC robot meshes via fal.ai (google/nano-banana-3 concept -> Hyper3D Rodin v2.5).

Reads FAL_KEY from <repo>/.env (never prints or logs the key), generates studio
reference images into unreal/Ashfall/SourceArt/Characters/WardBots/concepts/<id>.png,
submits Rodin v2.5 image-to-3D jobs, polls until complete, downloads raw GLBs into
unreal/Ashfall/SourceArt/Characters/WardBots/raw/<id>.glb, and inspects GLB geometry
& PBR textures.

Pure HTTP — does not touch local GPU/RAM or unity.lock.
"""

from __future__ import annotations

import argparse
import base64
import fcntl
import json
import struct
import sys
import time
from pathlib import Path

from fal_common import FalQuotaError, load_fal_key

import requests


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Characters" / "WardBots"
CONCEPT_DIR = OUT_ROOT / "concepts"
RAW_DIR = OUT_ROOT / "raw"
LEDGER_PATH = OUT_ROOT / "fal_ledger.json"

CONCEPT_URL = "https://fal.run/google/nano-banana-3"
RODIN_ENDPOINT = "fal-ai/hyper3d/rodin/v2.5"
QUEUE_BASE = "https://queue.fal.run"

STUDIO_HEADER = (
    "Single standalone 3D game character asset centered in frame with generous margin on all sides, "
    "full body completely visible from head to feet or wheels, strict front-facing orthographic symmetrical studio view, "
    "isolated on a plain solid light-grey studio background (#D8D8D8), soft even diffuse studio lighting, "
    "no cast shadows, no floor, no ground plane, no pedestal, no text, no letters, no numbers, no watermark. "
    "Realistic gritty post-apocalyptic desert-colony sci-fi PBR materials, weathered painted metal, scratched enamel, "
    "dusty seams, AAA Unreal Engine 5 character art."
)

BIPED_APOSE_STYLE = (
    f"{STUDIO_HEADER} Standing upright in a clean symmetrical A-pose: both arms extended straight out to the sides "
    "at 40 degrees down from horizontal cleanly separated from the torso, relaxed empty hands with fingers slightly "
    "open, no held tools or weapons, legs straight and slightly apart with feet flat and parallel."
)

ROLLER_STYLE = (
    f"{STUDIO_HEADER} Symmetrical upright front-facing neutral stance with all wheels flat at the bottom."
)

ROBOT_SPECS: list[tuple[str, str, int, str]] = [
    (
        "ward_bot_roller",
        ROLLER_STYLE,
        41010,
        "Friendly compact wheeled pre-Fall utility astromech droid (R2-D2 proportions, about 1.08m tall): "
        "weathered desert-ivory and faded Ward sage-teal painted cylindrical metal torso with crisp recessed service "
        "panel seams, brass grille vents and copper diagnostic ports, smooth brushed silver-ivory domed head featuring "
        "one bright friendly glowing cyan optical eye lens and a tiny warm amber indicator LED, flanked by two sturdy "
        "symmetrical wheeled stabilizer side legs with chunky black rubber treads and a smaller center front caster wheel.",
    ),
    (
        "ward_bot_steward",
        BIPED_APOSE_STYLE,
        42020,
        "Friendly sleek bipedal civilian steward and courier android (humanoid proportions, about 1.74m tall): "
        "weathered matte ceramic-ivory and faded Ward sage-teal articulated chest and shoulder shell plates over dark "
        "gunmetal carbon-servo joints, smooth rounded helmet head with an expressive glowing cyan horizontal optical visor, "
        "slim canvas-and-leather utility courier waist belt, slender articulated arms, and flat sturdy work boots.",
    ),
    (
        "ward_bot_loader",
        BIPED_APOSE_STYLE,
        43030,
        "Friendly heavy bipedal industrial loader and maintenance robot (stocky broad-shouldered humanoid proportions, "
        "about 1.96m tall): riveted weathered ochre-yellow and dark slate-steel armored torso with a faded Ward teal "
        "identification stripe across the chest, tubular steel roll-cage collar framing a compact armored sensor head with "
        "two friendly glowing cyan binocular optic lenses, hydraulic cylinders along thick steel arms and legs, large "
        "three-fingered mechanical gripper hands, and wide flat rubber-soled industrial boots.",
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


def generate_concept(
    cid: str,
    style: str,
    desc: str,
    seed: int,
    api_key: str,
    force: bool = False,
) -> Path:
    out = CONCEPT_DIR / f"{cid}.png"
    if not force and out.exists() and out.stat().st_size > 10_000:
        print(f"[concept skip] {cid} ({out})")
        return out

    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": f"{style} Subject: {desc}",
        "aspect_ratio": "1:1",
        "resolution": "1K",
        "num_images": 1,
        "output_format": "png",
        "seed": seed,
    }
    t0 = time.time()
    resp = requests.post(CONCEPT_URL, headers=headers, json=payload, timeout=180)
    if resp.status_code in (402, 429) or "credit" in resp.text.lower() or "exhausted" in resp.text.lower():
        raise FalQuotaError(f"FAL quota/credit error ({resp.status_code}) on concept {cid}: {resp.text[:200]}")
    if resp.status_code >= 400:
        raise RuntimeError(f"Nano Banana 3 error ({resp.status_code}) on {cid}: {resp.text[:300]}")
    data = resp.json()
    imgs = data.get("images") or []
    if not imgs or not imgs[0].get("url"):
        raise RuntimeError(f"Nano Banana 3 missing image URL for {cid}: {list(data.keys())}")
    dl = requests.get(imgs[0]["url"], timeout=120)
    dl.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(dl.content)
    print(f"[concept ok] {cid}: {len(dl.content) // 1024} KB in {time.time() - t0:.1f}s (seed={seed})")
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
    textures = js.get("textures", [])
    images = [
        {"idx": i, "name": img.get("name", ""), "mime": img.get("mimeType", ""), "uri": img.get("uri", "")}
        for i, img in enumerate(js.get("images", []))
    ]
    mats = []
    for m in js.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        mats.append({
            "name": m.get("name", ""),
            "baseColorTex": (pbr.get("baseColorTexture") or {}).get("index"),
            "metalRoughTex": (pbr.get("metallicRoughnessTexture") or {}).get("index"),
            "normalTex": (m.get("normalTexture") or {}).get("index"),
            "occlusionTex": (m.get("occlusionTexture") or {}).get("index"),
            "emissiveTex": (m.get("emissiveTexture") or {}).get("index"),
            "metallicFactor": pbr.get("metallicFactor"),
            "roughnessFactor": pbr.get("roughnessFactor"),
        })
    return {
        "vertices": verts,
        "triangles": tris,
        "min": [round(x, 4) for x in lo],
        "max": [round(x, 4) for x in hi],
        "bounds_m": [round(hi[i] - lo[i], 4) for i in range(3)],
        "image_count": len(images),
        "images": images,
        "texture_count": len(textures),
        "materials": mats,
    }


def generate_rodin_model(
    cid: str,
    concept_path: Path,
    seed: int,
    api_key: str,
    force: bool = False,
    timeout_s: int = 600,
) -> dict:
    if not concept_path.exists():
        raise RuntimeError(f"Concept PNG missing for {cid}: {concept_path}")
    glb_path = RAW_DIR / f"{cid}.glb"
    meta_path = RAW_DIR / f"{cid}.json"
    if not force and glb_path.exists() and glb_path.stat().st_size > 10_000:
        info = inspect_glb(glb_path)
        print(f"[rodin skip] {cid}: cached ({glb_path.stat().st_size // 1024} KB, {info['triangles']} tris)")
        return {"id": cid, "status": "cached", "glb": str(glb_path), **info}

    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    job_key = f"ward_bot:{cid}:s{seed}"

    def book_or_resume(rows):
        for r in rows:
            if r["id"] == job_key and r.get("state") not in ("rejected", "failed"):
                if force and r.get("state") == "done":
                    continue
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
        data_uri = image_to_data_uri(concept_path)
        payload_v25 = {
            "image_urls": [data_uri],
            "tier": "Gen-2.5-High",
            "quality_mesh_option": "50K Triangle",
            "material": "PBR",
            "geometry_file_format": "glb",
            "seed": seed % 65536,
        }
        payload_fallback = {
            "input_image_urls": [data_uri],
            "tier": "Gen-2",
            "quality_mesh_option": "50K Triangle",
            "material": "PBR",
            "geometry_file_format": "glb",
            "seed": seed % 65536,
        }
        submit_url = f"{QUEUE_BASE}/{RODIN_ENDPOINT}"
        resp = requests.post(submit_url, headers=headers, json=payload_v25, timeout=120)
        if resp.status_code == 422:
            resp2 = requests.post(submit_url, headers=headers, json=payload_fallback, timeout=120)
            if resp2.status_code < 400:
                resp = resp2
        if resp.status_code in (402, 429) or "credit" in resp.text.lower() or "exhausted" in resp.text.lower():
            update_row(state="rejected", note=f"{resp.status_code}")
            raise FalQuotaError(f"FAL quota/credit error ({resp.status_code}) on {cid}: {resp.text[:200]}")
        if resp.status_code >= 400:
            update_row(
                state="rejected" if resp.status_code in (400, 401, 403, 413, 422) else "uncertain",
                note=f"{resp.status_code} {resp.text[:200]}",
            )
            raise RuntimeError(f"Rodin submit error ({resp.status_code}) on {cid}: {resp.text[:350]}")
        q = resp.json()
        update_row(
            state="submitted",
            request_id=q.get("request_id", ""),
            status_url=q["status_url"],
            response_url=q["response_url"],
        )
        row.update(q)
        print(f"[rodin submitted] {cid} (req={q.get('request_id', '?')})")
    else:
        if "status_url" not in row:
            raise RuntimeError(f"{cid} ledger entry has no status_url (state={row.get('state')}); inspect {LEDGER_PATH}")
        print(f"[rodin resume] {cid} (req={row.get('request_id', '?')})")

    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"Rodin job {cid} timed out after {timeout_s}s")
        time.sleep(5)
        st = requests.get(row["status_url"], headers=headers, timeout=30)
        if st.status_code in (402, 429):
            raise FalQuotaError(f"FAL quota error ({st.status_code}) polling {cid}")
        if st.status_code >= 400:
            continue
        sj = st.json()
        state = sj.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            update_row(state="failed", note=str(sj)[:200])
            raise RuntimeError(f"Rodin job {cid} failed: {sj}")

    res = requests.get(row["response_url"], headers=headers, timeout=90)
    if res.status_code in (402, 429):
        raise FalQuotaError(f"FAL quota error ({res.status_code}) fetching {cid}")
    if res.status_code >= 400:
        update_row(state="failed", note=f"{res.status_code} {res.text[:200]}")
        raise RuntimeError(f"Rodin response error ({res.status_code}) on {cid}: {res.text[:300]}")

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
        raise RuntimeError(f"No GLB URL in Rodin response for {cid}: keys={list(rdata.keys())}")

    dl = requests.get(glb_url, timeout=180)
    dl.raise_for_status()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    glb_path.write_bytes(dl.content)
    info = inspect_glb(glb_path)
    update_row(state="done")

    meta = {
        "id": cid,
        "endpoint": RODIN_ENDPOINT,
        "request_id": row.get("request_id", ""),
        "seed": seed % 65536,
        "bytes": len(dl.content),
        "elapsed_s": round(time.time() - t0, 1),
        **info,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(
        f"[rodin ok] {cid}: {len(dl.content) // 1024} KB, {info['triangles']} tris, "
        f"bounds={info['bounds_m']} in {meta['elapsed_s']}s"
    )
    return {"id": cid, "status": "ok", "glb": str(glb_path), **info}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("concepts", "rodin", "all"), default="all")
    parser.add_argument("--only", nargs="*", default=None, help="Subset of robot IDs")
    parser.add_argument("--force-concepts", action="store_true")
    parser.add_argument("--force-rodin", action="store_true")
    parser.add_argument("--seed-offset", type=int, default=0)
    args = parser.parse_args()

    api_key = load_fal_key(REPO_ROOT)
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    jobs = list(ROBOT_SPECS)
    if args.only:
        only = set(args.only)
        unknown = only - {cid for cid, _, _, _ in jobs}
        if unknown:
            raise SystemExit(f"Unknown robot IDs: {sorted(unknown)}")
        jobs = [j for j in jobs if j[0] in only]

    results = []
    try:
        for cid, style, base_seed, desc in jobs:
            seed = base_seed + args.seed_offset
            concept_path = CONCEPT_DIR / f"{cid}.png"
            if args.phase in ("concepts", "all"):
                concept_path = generate_concept(cid, style, desc, seed, api_key, force=args.force_concepts)
            if args.phase in ("rodin", "all"):
                res = generate_rodin_model(cid, concept_path, seed, api_key, force=args.force_rodin)
                results.append(res)
            else:
                results.append({"id": cid, "status": "concept_ready", "concept": str(concept_path)})
    except FalQuotaError as qe:
        print(f"[QUOTA ERROR] {qe}", file=sys.stderr)
        sys.exit(42)

    print(json.dumps({"phase": args.phase, "results": results}, indent=2))


if __name__ == "__main__":
    main()
