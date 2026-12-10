#!/usr/bin/env python3
"""Generate and master audio barks for the 3 loyal Ward robot types.

- ward_bot_roller (5 WAVs): synthesized playful multi-tone R2-D2-style chirps/whistles/trills + servo clicks.
- ward_bot_steward (5 WAVs) & ward_bot_loader (5 WAVs): generated via ElevenLabs eleven_v3 (stability=0.5)
  with inline [expressive] tags injected ONLY into the TTS API request payload, then mastered via ffmpeg
  to -20 LUFS mono 44.1 kHz WAVs under unreal/Ashfall/SourceArt/Audio/NarrativeVoices/NpcBarks/.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path

import numpy as np


REPO = Path(__file__).resolve().parents[3]
ENV_PATH = REPO / ".env"
UE_JSON = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
OUT_DIR = REPO / "unreal/Ashfall/SourceArt/Audio/NarrativeVoices/NpcBarks"
RAW_DIR = REPO / "unreal/Ashfall/SourceArt/Audio/NarrativeVoices/_raw_mp3/NpcBarks"

# Distinct ElevenLabs voices from existing repo map (crisp articulate Steward vs deep steady Loader)
VOICE_IDS = {
    "ward_bot_steward": "SAz9YHcvj6GT2YYXdXww",  # clear articulate civic voice
    "ward_bot_loader": "pqHfZKP75CvOlQylNhV4",   # deep steady industrial voice
}

EXPRESSIVE_TAGS = {
    "ward_bot_steward-pass_airgap": "[polite, warm]",
    "ward_bot_steward-pass_market": "[cheerful, clear]",
    "ward_bot_steward-pass_service": "[courteous, steady]",
    "ward_bot_steward-weapon": "[calm, firm]",
    "ward_bot_steward-bump": "[polite, apologetic]",
    "ward_bot_loader-pass_shielded": "[steady, gruff]",
    "ward_bot_loader-pass_crane": "[practical, firm]",
    "ward_bot_loader-pass_seals": "[steady, reassuring]",
    "ward_bot_loader-weapon": "[gruff, cautious]",
    "ward_bot_loader-bump": "[surprised, steady]",
}


def load_eleven_key() -> str:
    if not ENV_PATH.exists():
        raise RuntimeError(f"Missing {ENV_PATH}")
    for name, value in re.findall(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$", ENV_PATH.read_text(encoding="utf-8"), re.M):
        if "ELEVEN" in name.upper():
            val = value.strip().strip("\"'")
            if val:
                return val
    raise RuntimeError("ELEVENLABS_API_KEY not found in .env")


def api_tts(voice_id: str, text: str, api_key: str) -> bytes:
    body = json.dumps({
        "text": text,
        "model_id": "eleven_v3",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.78},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=body,
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.read()
    except urllib.error.HTTPError as exc:
        msg = exc.read().decode(errors="replace")[:400].replace(api_key, "[REDACTED]")
        raise RuntimeError(f"ElevenLabs HTTP {exc.code}: {msg}") from None


def master_wav(src: Path, dst: Path, extra_filter: str = "") -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    af = f"{extra_filter},loudnorm=I=-20:TP=-1.5:LRA=7" if extra_filter else "loudnorm=I=-20:TP=-1.5:LRA=7"
    tmp = dst.with_suffix(".tmp.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(src),
            "-af", af, "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(tmp),
        ],
        check=True,
    )
    tmp.replace(dst)


def synth_roller_clip(stem: str, dst: Path) -> None:
    """Synthesize expressive R2-D2-style multi-tone chirps, whistles, and mechanical clicks."""
    sr = 44100
    patterns = {
        "ward_bot_roller-pass_cistern": [
            (720, 980, 0.11, "up"), (1140, 1140, 0.06, "flat"), (920, 1460, 0.15, "trill"), (820, 640, 0.10, "down")
        ],
        "ward_bot_roller-pass_clear": [
            (880, 1320, 0.10, "up"), (1520, 1760, 0.12, "trill"), (1320, 1980, 0.14, "up"), (1640, 1640, 0.07, "flat")
        ],
        "ward_bot_roller-pass_airgap": [
            (660, 1020, 0.09, "up"), (1240, 980, 0.08, "down"), (1120, 1580, 0.14, "trill"), (1420, 1840, 0.11, "up")
        ],
        "ward_bot_roller-weapon": [
            (1180, 740, 0.13, "down"), (940, 620, 0.13, "down"), (780, 920, 0.08, "trill"), (680, 510, 0.14, "down")
        ],
        "ward_bot_roller-bump": [
            (1620, 980, 0.08, "down"), (1340, 1920, 0.09, "up"), (1480, 1120, 0.09, "trill"), (980, 1260, 0.08, "up")
        ],
    }
    notes = patterns[stem]
    chunks = [np.zeros(int(sr * 0.03), dtype=np.float32)]
    rng = np.random.default_rng(abs(hash(stem)) % (2**31))

    for f0, f1, dur, mode in notes:
        n = int(sr * dur)
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        u = t / dur
        freq = f0 + (f1 - f0) * (u ** 0.85)
        if mode == "trill":
            freq = freq + 95.0 * np.sin(2.0 * np.pi * 24.0 * t)
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        tone = 0.65 * np.sin(phase) + 0.22 * np.sin(2.0 * phase + 0.3) + 0.08 * np.sin(3.0 * phase)
        # Soft attack/release envelope
        env = np.minimum(1.0, t / 0.012) * np.minimum(1.0, (dur - t) / 0.018)
        # Tiny mechanical relay click at note start
        click_n = min(n, int(sr * 0.006))
        click = np.zeros(n, dtype=np.float32)
        click[:click_n] = rng.normal(0.0, 0.25, click_n) * np.linspace(1.0, 0.0, click_n)
        chunks.append(tone * env + click)
        chunks.append(np.zeros(int(sr * 0.035), dtype=np.float32))

    sig = np.concatenate(chunks)
    sig = np.clip(sig / max(1e-4, float(np.max(np.abs(sig)))) * 0.8, -1.0, 1.0)
    raw_wav = RAW_DIR / f"{stem}_raw.wav"
    raw_wav.parent.mkdir(parents=True, exist_ok=True)
    pcm = (sig * 32767.0).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    master_wav(raw_wav, dst)
    print(f"[ok] synth {dst.name} ({len(sig)/sr:.2f}s)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Roller synthesized chimes/chirps
    roller_doc = json.loads((UE_JSON / "barks_ward_bot_roller.json").read_text(encoding="utf-8"))
    for line in roller_doc["lines"]:
        stem = f"ward_bot_roller-{line['id']}"
        dst = OUT_DIR / f"{stem}.wav"
        if not dst.exists() or args.force:
            synth_roller_clip(stem, dst)

    # 2) Steward & Loader via ElevenLabs eleven_v3 (stability=0.5)
    api_key = load_eleven_key()
    for bot_id, extra_af in (
        ("ward_bot_steward", "highpass=f=240,lowpass=f=3600"),
        ("ward_bot_loader", "highpass=f=170,lowpass=f=3100"),
    ):
        doc = json.loads((UE_JSON / f"barks_{bot_id}.json").read_text(encoding="utf-8"))
        vid = VOICE_IDS[bot_id]
        for line in doc["lines"]:
            stem = f"{bot_id}-{line['id']}"
            dst = OUT_DIR / f"{stem}.wav"
            if dst.exists() and not args.force:
                print(f"[skip] {dst.name}")
                continue
            tag = EXPRESSIVE_TAGS.get(stem, "[calm]")
            spoken = f"{tag} {line['text']}"
            mp3_bytes = api_tts(vid, spoken, api_key)
            raw_mp3 = RAW_DIR / f"{stem}.mp3"
            raw_mp3.write_bytes(mp3_bytes)
            master_wav(raw_mp3, dst, extra_filter=extra_af)
            print(f"[ok] eleven_v3 {dst.name}")


if __name__ == "__main__":
    main()
