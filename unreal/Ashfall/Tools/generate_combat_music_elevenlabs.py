"""Generate & master 5 fast, dramatic short combat tracks via ElevenLabs Music API.

Reads ELEVENLABS_API_KEY from <repo>/.env (never prints or logs the key).
Checks remaining account credits before generating and enforces a hard spending
guard (6,000 credits task cap, 5,000 credits account floor).

Generates raw MP3s into unreal/Ashfall/SourceArt/Audio/CombatMusic/Raw/,
then masters each track with ffmpeg + numpy to:
  * Instant energetic combat entry (trims silence to 0.05s pre-roll + 0.15s fade-in)
  * 1.5s raised-cosine fade-out
  * -13.5 LUFS integrated loudness (+/- 0.25 LU), <= -1.0 dBTP true peak
  * 48 kHz 16-bit PCM stereo WAV in unreal/Ashfall/SourceArt/Audio/CombatMusic/Final/

Run:
  uv run --offline --with numpy python unreal/Ashfall/Tools/generate_combat_music_elevenlabs.py
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_PATH = REPO_ROOT / ".env"
OUT_ROOT = REPO_ROOT / "unreal/Ashfall/SourceArt/Audio/CombatMusic"
RAW_DIR = OUT_ROOT / "Raw"
FINAL_DIR = OUT_ROOT / "Final"
LEDGER_PATH = OUT_ROOT / "ledger.json"
REPORT_PATH = OUT_ROOT / "master_report.json"

TASK_CAP = 6000
ACCOUNT_FLOOR = 5000
PLAN_RATE_PER_S = 18.0  # ~900 credits/min + 20% headroom

RATE = 48000
TARGET_LUFS = -13.5
TP_CEILING = -1.0
LIMIT_DBFS = -1.6

TRACKS: list[dict] = [
    {
        "id": "Combat_Iron_Pulse",
        "music_length_ms": 50000,
        "bpm": 136,
        "key": "D minor",
        "prompt": (
            "Fast dramatic sci-fi post-apocalyptic combat music, 136 BPM, key of D minor. "
            "Driving industrial percussion, sharp metallic scrap strikes, gritty distorted bass synth ostinato, "
            "and urgent staccato low cellos building relentless tension. "
            "Starts immediately at full kinetic energy on beat one with punchy drums and bass, zero slow ambient intro, "
            "tight cohesive arrangement over 50 seconds with a crisp final downbeat ending. "
            "Instrumental only, no vocals, no choir, no humming, no speech."
        ),
    },
    {
        "id": "Combat_Berms_Skirmish",
        "music_length_ms": 45000,
        "bpm": 144,
        "key": "F# minor",
        "prompt": (
            "High-tempo desert cyberpunk skirmish battle music, 144 BPM, key of F# minor. "
            "Fast tribal desert frame drums and crisp darbuka percussion fused with aggressive modular synth arpeggios, "
            "rhythmic overdriven plucked oud ostinato, and punchy low brass stabs. "
            "Starts immediately in full adrenaline motion from the very first bar, zero slow intro, "
            "exciting rhythmic variation across 45 seconds ending with a clean percussive hit. "
            "Instrumental only, no vocals, no choir, no humming, no speech."
        ),
    },
    {
        "id": "Combat_Scrap_Reaper",
        "music_length_ms": 50000,
        "bpm": 128,
        "key": "C minor",
        "prompt": (
            "Menacing heavy boss-fight industrial combat music against rogue machines, 128 BPM, key of C minor. "
            "Pounding war taiko drums and rhythmic iron anvil clangs, dark aggressive low brass swells, "
            "gritty mechanical glitch-synth pulse, and urgent cinematic strings. "
            "Hits hard at full intensity from the first beat with zero slow build-up or silence, "
            "dramatic shifting phrases over 50 seconds. "
            "Instrumental only, no vocals, no choir, no humming, no speech."
        ),
    },
    {
        "id": "Combat_Lattice_Surge",
        "music_length_ms": 45000,
        "bpm": 150,
        "key": "E minor",
        "prompt": (
            "Fast high-tech electronic firefight combat track, 150 BPM, key of E minor. "
            "Tight breakbeat-inspired sci-fi electronic drums, driving distorted analog synth bassline, "
            "glitchy metallic hi-hats, and frantic staccato string ostinato. "
            "Drops straight into the fast beat on bar one, zero ambient intro, sharp energetic shifts across 45 seconds. "
            "Instrumental only, no vocals, no choir, no humming, no speech."
        ),
    },
    {
        "id": "Combat_Dust_Ambush",
        "music_length_ms": 50000,
        "bpm": 138,
        "key": "A minor",
        "prompt": (
            "Urgent cinematic frontier wasteland ambush battle music, 138 BPM, key of A minor. "
            "Thunderous tom-heavy war percussion, gritty overdriven baritone guitar and low cello riff, "
            "syncopated brass stabs, and sharp metallic industrial hits. "
            "Immediate punchy entrance right from the start, zero slow intro, dynamic combat energy throughout 50 seconds. "
            "Instrumental only, no vocals, no choir, no humming, no speech."
        ),
    },
]


def load_elevenlabs_key() -> str:
    if not ENV_PATH.exists():
        raise RuntimeError(f"Missing {ENV_PATH}")
    text = ENV_PATH.read_text(encoding="utf-8")
    for name, value in re.findall(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$", text, re.M):
        if "ELEVEN" in name.upper():
            val = value.strip().strip("\"'")
            if val:
                return val
    raise RuntimeError("ELEVENLABS_API_KEY not found in .env")


def api(path: str, api_key: str, body: dict | None = None, timeout: int = 300) -> tuple[bytes, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        "https://api.elevenlabs.io" + path,
        data=data,
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), {h: v for h, v in r.headers.items()}
    except urllib.error.HTTPError as exc:
        msg = exc.read().decode(errors="replace")[:800].replace(api_key, "[REDACTED]")
        raise RuntimeError(f"HTTP {exc.code} on {path}: {msg}") from None


def get_credits(api_key: str) -> dict:
    raw, _ = api("/v1/user/subscription", api_key, timeout=30)
    s = json.loads(raw)
    return {
        "tier": s.get("tier"),
        "status": s.get("status"),
        "character_count": s.get("character_count"),
        "character_limit": s.get("character_limit"),
        "remaining": s.get("character_limit", 0) - s.get("character_count", 0),
    }


def get_music_usage(api_key: str) -> float:
    now_ms = int(time.time() * 1000)
    raw, _ = api(
        f"/v1/usage/character-stats?start_unix={now_ms - 2 * 86400000}&end_unix={now_ms}"
        "&aggregation_interval=hour&breakdown_type=product_type",
        api_key,
        timeout=30,
    )
    data = json.loads(raw)
    return float(sum(data.get("usage", {}).get("Music", [])))


def load_ledger() -> dict:
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    return {"task_cap": TASK_CAP, "account_floor": ACCOUNT_FLOOR, "entries": []}


def total_spent(led: dict) -> float:
    return sum(float(e.get("cost") or 0) for e in led.get("entries", []))


def generate_track(track: dict, api_key: str, force: bool) -> Path:
    tid = track["id"]
    mp3_path = RAW_DIR / f"{tid}.mp3"
    meta_path = RAW_DIR / f"{tid}.json"
    if not force and mp3_path.exists() and mp3_path.stat().st_size > 10000:
        print(f"[skip] {tid}: raw MP3 cached ({mp3_path.stat().st_size // 1024} KB)")
        return mp3_path

    led = load_ledger()
    before = get_credits(api_key)
    music_before = get_music_usage(api_key)
    spent_so_far = total_spent(led)
    length_s = track["music_length_ms"] / 1000.0
    estimate = length_s * PLAN_RATE_PER_S
    remaining_conservative = before["remaining"] - spent_so_far

    if spent_so_far + estimate > TASK_CAP:
        raise SystemExit(f"Refused {tid}: spent {spent_so_far:.0f} + est {estimate:.0f} > cap {TASK_CAP}")
    if remaining_conservative - estimate < ACCOUNT_FLOOR:
        raise SystemExit(f"Refused {tid}: remaining {remaining_conservative:.0f} - est {estimate:.0f} < floor {ACCOUNT_FLOOR}")

    body = {
        "prompt": track["prompt"],
        "music_length_ms": track["music_length_ms"],
        "force_instrumental": True,
        "model_id": "music_v2_5",
    }
    print(f"[elevenlabs] generating {tid} ({length_s:.0f}s, est ~{estimate:.0f} credits)...", flush=True)
    utc_now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    data, headers = api("/v1/music?output_format=mp3_48000_192", api_key, body=body, timeout=600)
    if len(data) < 1000 or "json" in headers.get("Content-Type", ""):
        raise RuntimeError(f"ElevenLabs did not return audio for {tid}")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    tmp = mp3_path.with_suffix(".tmp.mp3")
    tmp.write_bytes(data)
    subprocess.run(["ffprobe", "-v", "error", str(tmp)], check=True)
    tmp.replace(mp3_path)

    resp_meta = {
        k: v
        for k, v in headers.items()
        if k.lower() in ("song-id", "request-id", "history-item-id", "character-cost", "x-character-count", "content-type")
    }
    meta_path.write_text(
        json.dumps(
            {
                "id": tid,
                "provider": "ElevenLabs",
                "endpoint": "/v1/music",
                "generated_utc": utc_now,
                "request": body,
                "response_headers": resp_meta,
                "sha256": hashlib.sha256(mp3_path.read_bytes()).hexdigest(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    music_after = music_before
    for _ in range(15):
        music_after = get_music_usage(api_key)
        if music_after > music_before:
            break
        time.sleep(2)
    cost = round(music_after - music_before) if music_after > music_before else round(estimate)
    led["entries"].append(
        {
            "id": tid,
            "utc": utc_now,
            "length_s": length_s,
            "estimate": round(estimate),
            "cost": cost,
            "remaining_before": before["remaining"],
        }
    )
    LEDGER_PATH.write_text(json.dumps(led, indent=2) + "\n", encoding="utf-8")
    print(f"[done] {tid}: {mp3_path.stat().st_size // 1024} KB (cost={cost})", flush=True)
    return mp3_path


def decode_f32(path: Path) -> np.ndarray:
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-"]
    )
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).astype(np.float64)


def measure_loudness(path: Path) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-filter_complex", "ebur128=peak=true+sample", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    summary = res.stderr[res.stderr.rfind("Summary:") :]

    def grab(pat: str) -> float:
        m = re.search(pat, summary, re.S)
        if not m:
            raise RuntimeError(f"Could not parse ebur128 {pat} from:\n{summary}")
        return float(m.group(1))

    dur_res = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    )
    return {
        "duration_s": round(float(dur_res.strip()), 2),
        "integrated_lufs": grab(r"I:\s*(-?[\d.]+) LUFS"),
        "lra_lu": grab(r"LRA:\s*(-?[\d.]+) LU"),
        "true_peak_dbtp": grab(r"True peak:\s*Peak:\s*(-?[\d.]+)"),
        "sample_peak_dbfs": grab(r"Sample peak:\s*Peak:\s*(-?[\d.]+)"),
    }


def master_track(mp3_path: Path, wav_path: Path) -> dict:
    s = decode_f32(mp3_path)
    s -= s.mean(axis=0)

    # Tight leading trim (> -45 dBFS) with 0.05s pre-roll for immediate combat punch
    blk = RATE // 20
    nb = len(s) // blk
    rms = np.sqrt((s[: nb * blk] ** 2).mean(axis=1).reshape(nb, blk).mean(axis=1))
    db = 20.0 * np.log10(np.maximum(rms, 1e-9))

    loud_head = np.flatnonzero(db > -45.0)
    loud_tail = np.flatnonzero(db > -58.0)
    if len(loud_head) == 0 or len(loud_tail) == 0:
        raise RuntimeError(f"Track {mp3_path.name} appears silent")

    start = max(0, int(loud_head[0] * blk - 0.05 * RATE))
    end = min(len(s), int((loud_tail[-1] + 1) * blk + 0.4 * RATE))
    s = s[start:end].copy()

    # Raised-cosine fade-in (0.15s) and fade-out (1.5s)
    fade_in_n = min(len(s) // 4, int(0.15 * RATE))
    fade_out_n = min(len(s) // 3, int(1.5 * RATE))
    if fade_in_n > 0:
        ramp_in = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_in_n)))[:, None]
        s[:fade_in_n] *= ramp_in
    if fade_out_n > 0:
        ramp_out = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_out_n)))[:, None]
        s[-fade_out_n:] *= ramp_out[::-1]

    prep_wav = wav_path.with_suffix(".prep.wav")
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    pcm_in = np.clip(s * 32767.0, -32768.0, 32767.0).astype("<i2").tobytes()
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-", str(prep_wav)],
        input=pcm_in,
        check=True,
    )

    # Iteratively adjust gain + alimiter to hit TARGET_LUFS (-13.5 LUFS) and <= -1.0 dBTP
    gain_db = 0.0
    stats = {}
    for _ in range(5):
        fc = (
            f"volume={gain_db:.3f}dB,"
            f"alimiter=limit={LIMIT_DBFS}dB:attack=5:release=50:level=disabled:latency=true"
        )
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(prep_wav), "-af", fc, "-c:a", "pcm_s16le", "-ar", str(RATE), "-ac", "2", str(wav_path)],
            check=True,
        )
        stats = measure_loudness(wav_path)
        diff = TARGET_LUFS - stats["integrated_lufs"]
        if abs(diff) <= 0.25 and stats["true_peak_dbtp"] <= TP_CEILING:
            break
        gain_db += diff

    prep_wav.unlink(missing_ok=True)
    subprocess.run(["ffprobe", "-v", "error", str(wav_path)], check=True)
    print(
        f"[master] {wav_path.name}: {stats['duration_s']}s, {stats['integrated_lufs']} LUFS, "
        f"{stats['true_peak_dbtp']} dBTP",
        flush=True,
    )
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate & master ElevenLabs combat music tracks.")
    parser.add_argument("--only", nargs="*", default=None, help="Filter to specific track IDs.")
    parser.add_argument("--master-only", action="store_true", help="Skip generation and master existing Raw MP3s.")
    parser.add_argument("--force", action="store_true", help="Regenerate raw MP3s even if cached.")
    args = parser.parse_args()

    tracks = TRACKS
    if args.only:
        only_set = set(args.only)
        tracks = [t for t in TRACKS if t["id"] in only_set]

    api_key = "" if args.master_only else load_elevenlabs_key()
    report = {}
    for t in tracks:
        tid = t["id"]
        mp3_path = RAW_DIR / f"{tid}.mp3"
        if not args.master_only:
            mp3_path = generate_track(t, api_key, args.force)
        wav_path = FINAL_DIR / f"{tid}.wav"
        stats = master_track(mp3_path, wav_path)
        report[tid] = {
            "bpm": t["bpm"],
            "key": t["key"],
            "wav": str(wav_path.relative_to(REPO_ROOT)),
            **stats,
        }

    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[report] wrote {REPORT_PATH}")


if __name__ == "__main__":
    main()
