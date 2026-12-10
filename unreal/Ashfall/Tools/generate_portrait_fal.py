#!/usr/bin/env python3
"""Generate Dr. Lee's holographic comms portrait via fal.ai (google/nano-banana-3).

Reads FAL_KEY from the repository .env file or environment, generates a high-craft
character portrait into unreal/Ashfall/SourceArt/UI/Portraits/T_Portrait_DrLee.png,
and scales cleanly to 512x512 UI texture resolution via ffmpeg.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "unreal" / "Ashfall" / "SourceArt" / "UI" / "Portraits"
DEFAULT_OUT = OUT_DIR / "T_Portrait_DrLee.png"

DEFAULT_PROMPT = (
    "Cinematic character portrait of a slim, attractive Asian-American woman scientist and cybernetics doctor "
    "in her late twenties looking slightly toward camera, expressive dark brown eyes with a warm intelligent smile, "
    "sleek straight dark black hair framing her face neatly, wearing a crisp tailored white sci-fi lab coat "
    "with subtle slate-grey seams over a dark charcoal technical turtleneck and a slim cyan comms earpiece, "
    "soft clinical overhead light balanced with cool cyan holographic reflection across her cheekbone, "
    "85mm f1.8 shallow depth of field, upper-torso framing, deep dark teal-slate background, "
    "natural skin texture, photorealistic sci-fi RPG character portrait, clean minimalist frame"
)


def load_env(path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path.exists():
        return vals
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def resolve_fal_key() -> str:
    env = load_env(ROOT / ".env")
    key = os.environ.get("FAL_KEY") or env.get("FAL_KEY", "")
    if not key:
        raise RuntimeError("FAL_KEY missing from environment and .env")
    return key


def generate_portrait(
    prompt: str,
    out_path: Path,
    model: str = "google/nano-banana-3",
    seed: int = 42071,
    size: int = 1024,
) -> dict:
    key = resolve_fal_key()
    url = f"https://fal.run/{model}"
    if "nano-banana" in model:
        res_tier = "4K" if size >= 4096 else ("2K" if size >= 2048 else "1K")
        payload = {
            "prompt": prompt,
            "aspect_ratio": "1:1",
            "resolution": res_tier,
            "num_images": 1,
            "output_format": "png",
            "seed": seed,
        }
    else:
        payload = {
            "prompt": prompt,
            "image_size": {"width": size, "height": size},
            "num_inference_steps": 28,
            "guidance_scale": 3.5,
            "num_images": 1,
            "output_format": "png",
            "enable_safety_checker": True,
            "seed": seed,
        }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Key {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    images = data.get("images") or []
    if not images or not images[0].get("url"):
        raise RuntimeError(f"fal.ai response missing image url: {data}")
    img_url = images[0]["url"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out_path.with_suffix(".raw.png")
    with urllib.request.urlopen(urllib.request.Request(img_url), timeout=120) as img_resp:
        raw_path.write_bytes(img_resp.read())

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run(
            [
                ffmpeg, "-y", "-v", "error",
                "-i", str(raw_path),
                "-vf", "scale=512:512:flags=lanczos",
                str(out_path),
            ],
            check=True,
        )
        raw_path.unlink(missing_ok=True)
    else:
        raw_path.replace(out_path)
    return {"path": str(out_path), "seed": data.get("seed", seed), "model": model, "width": images[0].get("width"), "height": images[0].get("height")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--model", default="google/nano-banana-3")
    ap.add_argument("--seed", type=int, default=42071)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    out_path = Path(args.out)
    if out_path.exists() and not args.force:
        print(f"Portrait already exists at {out_path} (use --force to regenerate).")
        return 0

    res = generate_portrait(args.prompt, out_path, model=args.model, seed=args.seed)
    print(f"Generated portrait via {res['model']} (seed={res['seed']}): {res['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
