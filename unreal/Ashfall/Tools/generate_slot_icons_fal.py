"""Generate crisp minimalist HUD slot placeholder icons via fal.ai for Ashfall equipment slots.

Generates the 11 empty equipment slot placeholder silhouettes used in AshfallAnchorInventoryApp:
  head, chest, sling, legs, primary, back-pack, arms, hands, waist, feet, secondary

Uses fal-ai/flux-pro/v1.1 to generate flat pure-white stencil silhouettes with crisp
negative-space interior detail cutouts on a pure black background, then converts each into
a clean, anti-aliased pure-white RGB + coverage-alpha 256x256 RGBA PNG in
unreal/Ashfall/SourceArt/UI/SlotIcons/Final/ so Slate tints them cleanly to Ashfall Cyan.

Reads FAL_KEY from <repo>/.env (never prints or logs the key).
Run via:
  uv run --offline --with pillow --with numpy python unreal/Ashfall/Tools/generate_slot_icons_fal.py --contact-sheet <path>
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path

from fal_common import FalQuotaError, download_bytes as _download_bytes, http_json as _http_json, load_fal_key

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = REPO_ROOT / "unreal/Ashfall/SourceArt/UI/SlotIcons"
RAW_DIR = OUT_ROOT / "RawFAL"
FINAL_DIR = OUT_ROOT / "Final"
MANIFEST_PATH = OUT_ROOT / "manifest.json"

QUEUE_BASE = "https://queue.fal.run"
FLUX_ENDPOINT = "fal-ai/flux-pro/v1.1"

SLOT_SPECS: list[tuple[str, str]] = [
    (
        "head",
        "side-profile tactical sci-fi combat helmet facing right with sleek dome shell, angular ear guard cutout, and clean horizontal visor opening",
    ),
    (
        "chest",
        "front-view tactical armored plate-carrier chest vest, bold solid filled silhouette with only 2-3 simple clean negative-space lines for the chest plate and shoulder buckles",
    ),
    (
        "sling",
        "single diagonal tactical rifle sling bandolier strap running from top-left to bottom-right (one single strap only, NOT crossed, NOT X-shaped) with a bold center buckle and clip ends",
    ),
    (
        "legs",
        "front-view pair of tactical armored combat trousers, bold solid filled silhouette with clean negative-space cutouts for the waistband, center leg gap, and knee pads",
    ),
    (
        "primary",
        "diagonal-angled tactical sci-fi carbine rifle facing upper-right, bold solid filled weapon silhouette with clean stock, magazine, scope, and barrel profile",
    ),
    (
        "back-pack",
        "front-view structured tactical survival backpack with top carry loop, top lid flap seam, dual vertical buckle straps, and front pocket cutout",
    ),
    (
        "arms",
        "symmetric pair of bold armored tactical forearm bracer guards side by side, solid filled silhouette with two clean horizontal strap cutouts per bracer",
    ),
    (
        "hands",
        "upright bold tactical combat glove silhouette, solid filled hand and fingers with two clean horizontal cutouts for the knuckle guard and wrist cuff strap",
    ),
    (
        "waist",
        "single horizontal tactical utility belt centered across the frame (one belt only, not stacked) with a bold rectangular center buckle cutout and two compact side pouches",
    ),
    (
        "feet",
        "side-profile rugged tactical combat boot facing right, solid white boot silhouette on pure black background with clean lugged sole cutout and ankle strap line",
    ),
    (
        "secondary",
        "side-profile tactical sci-fi semi-auto pistol facing right, bold solid filled gun silhouette with clean trigger guard hole and 2 crisp slide detail cutouts",
    ),
]


def submit_and_poll(endpoint: str, payload: dict, api_key: str, job_label: str, timeout_s: int = 240) -> dict:
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    submit_data = _http_json("POST", f"{QUEUE_BASE}/{endpoint}", headers, payload, timeout=60)
    status_url = submit_data["status_url"]
    response_url = submit_data["response_url"]
    t0 = time.time()
    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"FAL job {job_label} timed out after {timeout_s}s")
        time.sleep(2.5)
        st_json = _http_json("GET", status_url, headers, timeout=30)
        state = st_json.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"FAL job {job_label} failed: {st_json}")
    return _http_json("GET", response_url, headers, timeout=60)


def build_prompt(subject_desc: str) -> str:
    return (
        f"Bold minimalist AAA sci-fi game HUD icon stencil of a {subject_desc}. "
        "Thick solid filled pure white (#FFFFFF) shape (solid white fill, NOT thin line art, NOT wireframe outline) "
        "with only a few bold, clean black negative-space cutout seams so it reads crisply even at 32x32 pixels. "
        "Centered with generous pure black (#000000) margin on all four sides. "
        "Strict pure black #000000 background. Zero outer box, zero border, zero square frame, zero circle, zero gradients, zero 3D shading, zero text."
    )


def normalize_stencil(raw_path: Path, final_path: Path, size: int = 256, padding: int = 24) -> dict:
    img = Image.open(raw_path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32)
    # Luminance from raw white-on-black stencil
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Check border ring (<= 4px); if mostly bright (> 50%), image was generated black-on-white -> invert cleanly
    h, w = lum.shape
    border = np.concatenate([lum[:4, :].ravel(), lum[-4:, :].ravel(), lum[:, :4].ravel(), lum[:, -4:].ravel()])
    border_bright_frac = float(np.mean(border > 128.0))
    if border_bright_frac > 0.5:
        lum = 255.0 - lum
        border = np.concatenate([lum[:4, :].ravel(), lum[-4:, :].ravel(), lum[:, :4].ravel(), lum[:, -4:].ravel()])
        border_bright_frac = float(np.mean(border > 40.0))

    # Crisp smoothstep anti-aliased alpha: black < 28 -> 0, white >= 210 -> 255
    t = np.clip((lum - 28.0) / (210.0 - 28.0), 0.0, 1.0)
    alpha_f = t * t * (3.0 - 2.0 * t)
    alpha = np.clip(np.round(alpha_f * 255.0), 0.0, 255.0).astype(np.uint8)

    ys, xs = np.where(alpha > 24)
    if len(xs) == 0 or len(ys) == 0:
        raise RuntimeError(f"{raw_path.name} produced empty white silhouette")

    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1

    # Pure white RGB (255, 255, 255) + smooth alpha mask so Slate Tint colors cleanly
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = 255
    rgba[:, :, 2] = 255
    rgba[:, :, 3] = alpha

    cropped = Image.fromarray(rgba[y0:y1, x0:x1], mode="RGBA")
    cw, ch = cropped.size
    target_box = size - 2 * padding
    scale = min(target_box / max(1, cw), target_box / max(1, ch))
    nw = max(1, round(cw * scale))
    nh = max(1, round(ch * scale))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    # Keep RGB strictly pure white (255, 255, 255) after resize, only use resized alpha
    res_arr = np.asarray(resized, dtype=np.uint8).copy()
    res_arr[:, :, :3] = 255
    resized = Image.fromarray(res_arr, mode="RGBA")

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas.paste(resized, (ox, oy), resized)

    final_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(final_path, format="PNG")

    cov = float(np.mean(np.asarray(canvas)[:, :, 3] > 24))
    return {
        "bbox": [x0, y0, x1, y1],
        "final_size": [nw, nh],
        "coverage": round(cov, 3),
        "border_bright_frac": round(border_bright_frac, 4),
    }


def process_one(name: str, subject_desc: str, api_key: str, force: bool, reprocess_only: bool) -> dict:
    asset_name = "T_Slot_" + name.replace("-", "_")
    raw_path = RAW_DIR / f"{asset_name}.png"
    final_path = FINAL_DIR / f"{asset_name}.png"

    if reprocess_only:
        if not raw_path.exists():
            raise RuntimeError(f"Missing raw image: {raw_path}")
        meta = normalize_stencil(raw_path, final_path)
        return {"name": name, "asset": asset_name, "status": "reprocessed", **meta}

    if not force and final_path.exists() and final_path.stat().st_size > 512 and raw_path.exists():
        return {"name": name, "asset": asset_name, "status": "cached"}

    t0 = time.time()
    if force or not raw_path.exists() or raw_path.stat().st_size <= 1024:
        payload = {
            "prompt": build_prompt(subject_desc),
            "image_size": "square_hd",
            "output_format": "png",
            "safety_tolerance": "5",
        }
        res = submit_and_poll(FLUX_ENDPOINT, payload, api_key, f"slot:{name}")
        images = res.get("images") or []
        if not images or not images[0].get("url"):
            raise RuntimeError(f"Flux returned no image URL for slot {name}")
        raw_bytes = _download_bytes(images[0]["url"])
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw_bytes)

    meta = normalize_stencil(raw_path, final_path)
    elapsed = round(time.time() - t0, 1)
    warn = " [WARN border frame]" if meta["border_bright_frac"] > 0.02 else ""
    print(f"[done] {name} -> {asset_name}.png (cov={meta['coverage']:.1%}, {elapsed}s){warn}")
    return {"name": name, "asset": asset_name, "status": "ok", "elapsed_s": elapsed, **meta}


def render_contact_sheet(specs: list[tuple[str, str]], out_path: Path) -> None:
    """Render each slot icon tinted to Ashfall Cyan on #091922 at both 96px and actual 32px game scale."""
    cols = 4
    rows = (len(specs) + cols - 1) // cols
    card_w, card_h = 220, 156
    pad = 14
    w = cols * card_w + (cols + 1) * pad
    h = rows * card_h + (rows + 1) * pad
    sheet = Image.new("RGBA", (w, h), (6, 16, 22, 255))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    tint = np.array([72.0, 181.0, 204.0], dtype=np.float32)  # Ashfall Cyan placeholder tint

    for idx, (name, _) in enumerate(specs):
        asset_name = "T_Slot_" + name.replace("-", "_")
        fpath = FINAL_DIR / f"{asset_name}.png"
        if not fpath.exists():
            continue
        r, c = idx // cols, idx % cols
        x0 = pad + c * (card_w + pad)
        y0 = pad + r * (card_h + pad)
        draw.rectangle([x0, y0, x0 + card_w, y0 + card_h - 26], fill=(9, 25, 34, 255), outline=(28, 95, 112, 255), width=2)

        src = np.asarray(Image.open(fpath).convert("RGBA"), dtype=np.float32)
        tinted = np.zeros_like(src)
        tinted[:, :, :3] = tint[None, None, :]
        tinted[:, :, 3] = src[:, :, 3] * 0.65
        icon_img = Image.fromarray(np.clip(tinted, 0, 255).astype(np.uint8), mode="RGBA")

        # Large preview (96x96) on left
        lg = icon_img.resize((96, 96), Image.Resampling.LANCZOS)
        sheet.paste(lg, (x0 + 16, y0 + 16), lg)

        # Actual in-game slot box preview (48x48 box, 32x32 icon) on right
        sx, sy = x0 + 140, y0 + 40
        draw.rectangle([sx, sy, sx + 48, sy + 48], fill=(8, 22, 30, 255), outline=(42, 120, 140, 255), width=1)
        sm = icon_img.resize((32, 32), Image.Resampling.LANCZOS)
        sheet.paste(sm, (sx + 8, sy + 8), sm)

        draw.text((x0 + 6, y0 + card_h - 20), f"{name}  ({asset_name})", fill=(205, 232, 240, 255), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")
    print(f"[sheet] wrote {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Ashfall equipment slot placeholder icons via fal.ai.")
    parser.add_argument("--only", nargs="*", default=None, help="Filter to specific slot glyph names.")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--reprocess-only", action="store_true")
    parser.add_argument("--contact-sheet", type=Path, default=None)
    args = parser.parse_args()

    specs = SLOT_SPECS
    if args.only:
        only_set = set(args.only)
        specs = [s for s in SLOT_SPECS if s[0] in only_set]
    if not specs:
        print("No matching slots.", file=sys.stderr)
        sys.exit(2)

    api_key = "" if args.reprocess_only else load_fal_key(REPO_ROOT)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    quota_err = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(process_one, name, desc, api_key, args.force, args.reprocess_only): name
            for name, desc in specs
        }
        for fut in concurrent.futures.as_completed(futs):
            name = futs[fut]
            try:
                results.append(fut.result())
            except FalQuotaError as qe:
                print(f"[QUOTA ERROR] {qe}", file=sys.stderr)
                quota_err = str(qe)
            except Exception as exc:
                print(f"[ERROR] {name}: {exc}", file=sys.stderr)
                results.append({"name": name, "status": "error", "error": str(exc)})

    results.sort(key=lambda r: r.get("name", ""))
    MANIFEST_PATH.write_text(json.dumps({"count": len(results), "results": results}, indent=2) + "\n", encoding="utf-8")

    if args.contact_sheet:
        render_contact_sheet(SLOT_SPECS, args.contact_sheet)

    if quota_err:
        sys.exit(42)
    if any(r.get("status") == "error" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
