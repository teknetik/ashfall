#!/usr/bin/env python3
"""Generate and master ElevenLabs narrative voice lines in priority tiers.

Reads ELEVENLABS_API_KEY from <repo>/.env (never prints or logs the key).
Outputs -20 LUFS mono 44.1 kHz WAVs under unreal/Ashfall/SourceArt/Audio/NarrativeVoices/<Subfolder>/<name>.wav
and updates docs/plans/narrative-voices-status.md (spoiler-free ledger).

Usage:
  python3 unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py --dry-run
  python3 unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py --generate [--tier 1..4]
  python3 unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py --bind-json
"""
import argparse
import datetime
import json
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
ENV_PATH = REPO / ".env"
UE_JSON = REPO / "unreal/Ashfall/Content/Ashfall/Data/Json"
PORT_DATA = REPO / "port/data"
OUT_ROOT = REPO / "unreal/Ashfall/SourceArt/Audio/NarrativeVoices"
RAW_ROOT = OUT_ROOT / "_raw_mp3"
VOICE_MAP_PATH = OUT_ROOT / "voice_map.json"
STATUS_MD = REPO / "docs/plans/narrative-voices-status.md"

KNOWN_VOICES = {
    "npc_ossa": "lKqU0Pi4tWfYA871XVtN",
    "npc_brann": "N2lVS1w4EtoT3dr4eOWO",
    "npc_linn": "7NsaqHdLuKNFvEfjpUno",
    "npc_mira": "aj0fZfXTBc7E3By4X8L2",
    "npc_tamsin": "XEoBW4iDmiawQP72xnAF",
    "npc_pell": "BuptxElFd80GDtsmyQIU",
    "npc_nadje": "3HCsOhirtjbPmdcSOPBt",
    "pip": "TX3LPaxmHKxFdv7VOQHJ",
    "npc_torr": "49TtX0KZLnuzDrAizTkN",
    "npc_vex": "IKne3meq5aSn9XLyUdCD",
    "npc_rell": "iP95p4xoKVk53GoZ742B",
    "npc_oren": "pqHfZKP75CvOlQylNhV4",
    "npc_freight_daro": "cjVigY5qzO86Huf0OWal",
    "dr_lee": "EXAVITQu4vr4xnSDxMaL",
    "npc_dr_lee": "EXAVITQu4vr4xnSDxMaL",
    "npc_kess": "XEoBW4iDmiawQP72xnAF",
    "lattice_system": "SAz9YHcvj6GT2YYXdXww",
}

RETAKES: set[tuple[str, str]] = set()

# Intro & Cutscene lines (must stay aligned with AshfallCinematicSubsystem.cpp)
CINEMATIC_LINES = [
    ("Intro", "intro_01_telemetry", "lattice_system", "Approach vector unstable. Hull integrity failing across atmospheric entry..."),
    ("Intro", "intro_02_lee_waking_bed", "dr_lee", "Easy... stay still for a moment, you're safe. You're in the Ward Nano-Infirmary. Kah-rah-veen haulers pulled you out of the western crash wreckage—you took a hard impact, but your vitals are stable. You're going to be okay."),
    ("Intro", "intro_03_lee_crash_ok", "dr_lee", "Ordinary trauma care wasn't going to save your optic nerve after that crash. I took a chance and wired a salvaged pre-Fall Neural Lattice into your cortex, with an Anchor processor bridged to your wrist."),
    ("Intro", "intro_04_lattice_boot", "lattice_system", "Optical interface detected. Neural link stabilised. Lattice online."),
    ("Intro", "intro_05_lee_stand_up", "dr_lee", "Good—carrier lock is clean. Take it slow and try standing up beside the bed when you're ready. Let's make sure your balance and visual link hold upright."),
    ("Intro", "intro_06_lee_implants_lattice", "dr_lee", "That's it—steady on your feet. The ocular and neural implants feed directly into the Lattice HUD in your sight, while your wrist Anchor runs modules and storage. What stunned me is that salvaged unit rejected every test rig for two years, yet synced to your pulse on the first beat."),
    ("Intro", "intro_07_lee_bot_ping", "dr_lee", "Wait—did you see that trace?! The moment you stood up and your Anchor went full carrier, something beyond the western berms answered it. A derelict maintenance unit just sent back a live handshake... It's never done that for anyone before."),
    ("Intro", "intro_08_lee_capacity", "dr_lee", "Keep an eye on your Anchor's Lattice Capacity. Every scan suite, nano program, or companion link shares that finite budget. Press Tab anytime to balance what you carry."),
    ("Intro", "intro_09_lee_scan", "dr_lee", "The Lattice assistant isn't magic—it only knows what you discover. Scan old machines, read field slates, and talk to Ward's elders to build your Archive."),
    ("Intro", "intro_10_lee_partnership_exit", "dr_lee", "I've left a private comms frequency open on your Anchor—press K anytime out in the desert to reach me, especially if you find that bot. Head out the door whenever you're ready; Linn is waiting beneath the Hill Tree."),
    ("Cutscenes", "cine_gate_ossa_hail", "npc_ossa", "Hey—you! Survivor, over here! Hold up a second before you wander past the wire."),
    ("Cutscenes", "cine_gate_ossa", "npc_ossa", "West Gate. Beyond those barriers, Ward's claim ends and the old industrial belt takes over. Watch the service road, watch your heat, and don't mistake a working machine for a friendly one."),
    ("Cutscenes", "cine_identity_conflict", "lattice_system", "Identity conflict. Remote node detected. Legacy network response. Authentication attempt failed."),
    ("Cutscenes", "cine_id_lee_check", "dr_lee", "Hey—hold still a second! Your optical telemetry just spiked crimson across my Infirmary monitor! Are you hurt? Radio me on K as soon as the corridor is clear—we need to read what that terminal just saw."),
    ("Cutscenes", "cine_pip_gate_ossa", "npc_ossa", "Hold right there. That maintenance walker has a live drive and a Ward repair stamp. Give me one good reason not to put a bolt through its knee before it crosses my gate."),
    ("Cutscenes", "cine_pip_gate_pip", "pip", "Lattice link verified. My chassis obeys the colonist's signal, Warden. I kept them breathing on the western trail."),
    ("Cutscenes", "cine_pip_gate_ossa_end", "npc_ossa", "Then keep its signal tight and its clamps holstered inside the walls. If it turns, it's on your tally."),
]


def load_key() -> str:
    if not ENV_PATH.exists():
        raise RuntimeError(f"Missing {ENV_PATH}")
    for name, value in re.findall(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$", ENV_PATH.read_text(encoding="utf-8"), re.M):
        if "ELEVEN" in name.upper():
            val = value.strip().strip("\"'")
            if val:
                return val
    raise RuntimeError("ELEVENLABS_API_KEY not found in .env")


def api(path: str, api_key: str, body: dict | None = None, timeout: int = 120) -> tuple[bytes, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        "https://api.elevenlabs.io" + path,
        data=data,
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), dict(r.headers.items())
    except urllib.error.HTTPError as exc:
        msg = exc.read().decode(errors="replace")[:600].replace(api_key, "[REDACTED]")
        raise RuntimeError(f"HTTP {exc.code} on {path}: {msg}") from None


def get_credits(api_key: str) -> dict:
    raw, _ = api("/v1/user/subscription", api_key, timeout=30)
    s = json.loads(raw)
    limit = int(s.get("character_limit", 0))
    used = int(s.get("character_count", 0))
    return {"tier": s.get("tier"), "status": s.get("status"), "used": used, "limit": limit, "remaining": max(0, limit - used)}


def resolve_voice_map(api_key: str | None) -> dict[str, str]:
    vmap = dict(KNOWN_VOICES)
    if VOICE_MAP_PATH.exists():
        saved = json.loads(VOICE_MAP_PATH.read_text(encoding="utf-8"))
        vmap.update(saved)
    missing_roles = [r for r in ("npc_torr", "npc_vex", "npc_rell", "npc_oren", "npc_freight_daro", "dr_lee", "npc_dr_lee", "lattice_system") if r not in vmap]
    if not missing_roles or not api_key:
        return vmap

    raw, _ = api("/v1/voices", api_key, timeout=30)
    voices = json.loads(raw).get("voices", [])
    used_ids = set(vmap.values())

    def pick(prefer_gender: str | None, prefer_names: tuple[str, ...]) -> str:
        for nm in prefer_names:
            for v in voices:
                if nm.lower() in (v.get("name") or "").lower() and v["voice_id"] not in used_ids:
                    used_ids.add(v["voice_id"])
                    return v["voice_id"]
        for v in voices:
            g = (v.get("labels") or {}).get("gender", "").lower()
            if (prefer_gender is None or g == prefer_gender) and v["voice_id"] not in used_ids:
                used_ids.add(v["voice_id"])
                return v["voice_id"]
        return voices[0]["voice_id"] if voices else KNOWN_VOICES["npc_brann"]

    defaults = {
        "npc_torr": ("male", ("George", "Brian", "Bill", "Daniel")),
        "npc_vex": ("male", ("Charlie", "Liam", "Adam", "Josh")),
        "npc_rell": ("male", ("Harry", "Chris", "Ethan", "Sam")),
        "npc_oren": ("male", ("Bill", "George", "Clyde", "Arnold")),
        "npc_freight_daro": ("male", ("Liam", "Antoni", "Charlie", "Daniel")),
        "dr_solen": ("male", ("Daniel", "Brian", "George", "Thomas")),
        "dr_lee": ("female", ("Sarah", "Bella", "Matilda", "Jessica")),
        "lattice_system": ("female", ("Aria", "Alice", "Dorothy", "Elli")),
    }
    for role in missing_roles:
        gender, names = defaults[role]
        vmap[role] = pick(gender, names)

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    VOICE_MAP_PATH.write_text(json.dumps(vmap, indent=2) + "\n", encoding="utf-8")
    return vmap


def sanitize_pronunciation(speaker_id: str, text: str) -> str:
    if speaker_id in ("npc_linn", "npc_nadje", "dr_lee", "npc_dr_lee", "npc_tamsin", "npc_vex"):
        text = re.sub(r"\bKaraveen\b", "Kah-rah-veen", text)
    return text


def apply_expressive_tags(speaker_id: str, stem: str, text: str) -> str:
    """Prepend ElevenLabs v3 inline `[expressive]` performance tags for TTS only (never written to subtitle JSON)."""
    s = text.lstrip()
    if s.startswith("["):
        return text
    sl = stem.lower()
    tl = s.lower()
    if speaker_id == "lattice_system":
        tag = "[measured]"
    elif speaker_id in ("dr_lee", "npc_dr_lee"):
        if any(k in sl for k in ("bot_ping", "id_lee_check", "entry_conflict", "entry_pip_ping")) or "!" in s:
            tag = "[urgent]"
        elif "waking_bed" in sl:
            tag = "[gentle, reassuring]"
        else:
            tag = "[warm, calm]"
    elif speaker_id == "pip":
        tag = "[earnest, steady]"
    elif speaker_id == "npc_ossa":
        if "hail" in sl:
            tag = "[calling out, firm]"
        elif any(k in sl for k in ("gate", "pip_gate", "range", "long_arm")):
            tag = "[firm, serious]"
        else:
            tag = "[weary, firm]"
    elif speaker_id == "npc_kess":
        if any(k in sl for k in ("starter_bought", "ack_operational", "operational_followup")):
            tag = "[brisk, approving]"
        elif "weapon" in sl:
            tag = "[sharp, gruff]"
        else:
            tag = "[practical, wry]"
    elif any(k in sl or k in tl for k in ("rescue", "danger", "alert", "medrun", "spores", "breach", "hurt", "watch out")):
        tag = "[tense]"
    elif any(k in sl or k in tl for k in ("safe", "relief", "thank", "garden", "soup", "letter_give")):
        tag = "[relieved, warm]"
    elif speaker_id in ("npc_nadje", "npc_mira", "npc_tamsin"):
        tag = "[weary, warm]"
    elif speaker_id in ("npc_linn", "npc_pell"):
        tag = "[calm]"
    elif speaker_id in ("npc_brann", "npc_torr", "npc_oren", "npc_freight_daro"):
        tag = "[gruff, measured]"
    elif speaker_id in ("npc_vex", "npc_rell"):
        tag = "[cautious]"
    else:
        tag = "[calm]"
    return f"{tag} {s}"


def collect_jobs(regen_existing: bool = False, only_stems: set[str] | None = None) -> list[dict]:
    jobs = []

    # Tier 1: Cinematics + missing/updated orders + retakes + updated core NPC lines
    for sub, stem, spk, txt in CINEMATIC_LINES:
        if only_stems and stem not in only_stems:
            continue
        jobs.append({"tier": 1, "sub": sub, "stem": stem, "speaker": spk, "text": txt, "force_regen": bool(only_stems), "bind": None})

    orders = json.loads((UE_JSON / "ward_field_orders.json").read_text(encoding="utf-8"))
    for lst_name in ("orders", "errands"):
        for idx, o in enumerate(orders.get(lst_name, [])):
            oid = o["id"]
            for field, suffix in (("startLine", "start"), ("completeLine", "complete")):
                vfield = "startVoice" if field == "startLine" else "completeVoice"
                txt = (o.get(field) or "").strip()
                if not txt:
                    continue
                stem = f"{oid}-{suffix}"
                has_src_wav = (OUT_ROOT / "OrderVoices" / f"{stem}.wav").exists()
                in_only = bool(only_stems and stem in only_stems)
                if in_only or (not only_stems and (o.get(vfield) is None or (regen_existing and has_src_wav))):
                    jobs.append({
                        "tier": 1,
                        "sub": "OrderVoices",
                        "stem": stem,
                        "speaker": "npc_ossa" if "ossa" in (o.get("speaker") or "").lower() else ("npc_pell" if o.get("speaker") == "Pell" else ("npc_mira" if o.get("speaker") == "Mira" else "npc_linn")),
                        "text": txt,
                        "force_regen": in_only,
                        "bind": ("ward_field_orders.json", lst_name, idx, vfield, f"Assets/AthenHill/Audio/ElevenLabs/OrderVoices/{stem}.wav"),
                    })

    # Tier 1/2/3: NPC dialogue nodes with voice=None or retakes or Dr. Lee comms/clinic lines
    tier2_npcs = {"npc_linn", "npc_torr", "npc_ossa", "npc_brann", "npc_tamsin", "npc_oren", "npc_freight_daro", "npc_dr_lee", "npc_kess"}
    for p in sorted(UE_JSON.glob("npc_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        nid = d["id"]
        for n_idx, n in enumerate(d["nodes"]):
            stem = f"{nid}-{n['id']}"
            is_retake = ("NpcVoices", stem) in RETAKES
            has_src_wav = (OUT_ROOT / "NpcVoices" / f"{stem}.wav").exists()
            in_only = bool(only_stems and stem in only_stems)
            if in_only or (not only_stems and (n.get("voice") is None or is_retake or nid == "npc_dr_lee" or (regen_existing and has_src_wav))):
                tier = 1 if (is_retake or nid == "npc_dr_lee" or stem in ("npc_brann-steady_strip", "npc_linn-greeting", "npc_torr-greeting", "npc_ossa-locker", "npc_ossa-range", "npc_ossa-long_arm", "npc_brann-report_ready", "npc_rell-greeting", "npc_rell-safe")) else (2 if nid in tier2_npcs else 3)
                jobs.append({
                    "tier": tier,
                    "sub": "NpcVoices",
                    "stem": stem,
                    "speaker": nid,
                    "text": n["text"],
                    "force_regen": is_retake or in_only,
                    "bind": (p.name, "nodes", n_idx, "voice", f"Assets/AthenHill/Audio/ElevenLabs/NpcVoices/{stem}.wav"),
                })

    # Tier 3: Pip lore lines
    pip = json.loads((UE_JSON / "Pip/lines.json").read_text(encoding="utf-8"))
    for l in pip["lines"]:
        if l["id"].startswith("lore_") and (not only_stems or l["id"] in only_stems):
            jobs.append({"tier": 3, "sub": "PipLore", "stem": l["id"], "speaker": "pip", "text": l["text"], "force_regen": bool(only_stems), "bind": None})

    # Tier 4: New barks with voice=None
    for p in sorted(UE_JSON.glob("barks_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        spk = d["speakerId"]
        # Normalize walker_* / resident_* speaker id to voice role
        v_spk = "npc_nadje" if "nadje" in spk else ("npc_oren" if "oren" in spk else ("npc_pell" if "pell" in spk else ("npc_freight_daro" if "daro" in spk else ("npc_tamsin" if "anso" in spk else ("npc_brann" if "sel" in spk else spk)))))
        for b_idx, b in enumerate(d["lines"]):
            stem = f"{spk}-{b['id']}"
            has_src_wav = (OUT_ROOT / "NpcBarks" / f"{stem}.wav").exists()
            in_only = bool(only_stems and stem in only_stems)
            if in_only or (not only_stems and (b.get("voice") is None or (regen_existing and has_src_wav))):
                jobs.append({
                    "tier": 4,
                    "sub": "NpcBarks",
                    "stem": stem,
                    "speaker": v_spk,
                    "text": b["text"],
                    "force_regen": in_only,
                    "bind": (p.name, "lines", b_idx, "voice", f"Assets/AthenHill/Audio/ElevenLabs/NpcBarks/{stem}.wav"),
                })

    jobs.sort(key=lambda j: (j["tier"], j["sub"], j["stem"]))
    return jobs


def wav_path_for(job: dict) -> Path:
    return OUT_ROOT / job["sub"] / f"{job['stem']}.wav"


def master_to_wav(mp3_path: Path, wav_path: Path):
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = wav_path.with_suffix(".tmp.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(mp3_path),
            "-af", "loudnorm=I=-20:TP=-1.5:LRA=7",
            "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(tmp),
        ],
        check=True,
    )
    tmp.replace(wav_path)


def bind_json(jobs: list[dict]) -> int:
    # Group bindings by filename
    by_file: dict[str, list[dict]] = {}
    for j in jobs:
        if j["bind"] and wav_path_for(j).exists():
            fname = j["bind"][0]
            by_file.setdefault(fname, []).append(j)

    bound = 0
    for fname, file_jobs in by_file.items():
        data = json.loads((UE_JSON / fname).read_text(encoding="utf-8"))
        changed = False
        for j in file_jobs:
            _, container, idx, field, asset_str = j["bind"]
            if data[container][idx].get(field) != asset_str:
                data[container][idx][field] = asset_str
                changed = True
            bound += 1
        if changed:
            text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
            (UE_JSON / fname).write_text(text, encoding="utf-8")
            (PORT_DATA / fname).write_text(text, encoding="utf-8")
    return bound


def write_status_ledger(jobs: list[dict], credits: dict | None, stopped_reason: str | None):
    by_tier = {}
    for j in jobs:
        t = j["tier"]
        info = by_tier.setdefault(t, {"total": 0, "done": 0, "pending_chars": 0})
        info["total"] += 1
        if wav_path_for(j).exists():
            info["done"] += 1
        else:
            info["pending_chars"] += len(j["text"])

    lines = [
        "# Narrative Voices Status Ledger (Spoiler-Free)",
        "",
        f"Updated: {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
    ]
    if credits:
        lines += [
            f"- **ElevenLabs Tier / Status:** `{credits['tier']}` (`{credits['status']}`)",
            f"- **Credits Remaining:** `{credits['remaining']:,}` / `{credits['limit']:,}` characters",
            "",
        ]
    if stopped_reason:
        lines += [f"> [!IMPORTANT]", f"> Generation paused: `{stopped_reason}`. Top up ElevenLabs credits and run the resume command below to finish remaining lines.", ""]

    lines += [
        "| Tier | Scope | Voiced | Total | Pending Chars (~Flash Credits x0.5) |",
        "|---|---|---|---|---|",
    ]
    names = {
        1: "Intro, Cutscenes, Order Voices, Key Retakes & Updated Core Lines",
        2: "Major Story & Choice Dialogue (Linn, Torr, Ossa, Brann, Tamsin, Oren, Daro)",
        3: "Extended Cast (Vex, Rell, Mira, Pell, Nadje) & Pip Lore Observations",
        4: "City-Wide Reactive Milestone Barks",
    }
    total_done = sum(v["done"] for v in by_tier.values())
    total_all = sum(v["total"] for v in by_tier.values())
    total_pending_chars = sum(v["pending_chars"] for v in by_tier.values())
    for t in sorted(by_tier):
        v = by_tier[t]
        est_flash = int(round(v["pending_chars"] * 0.5))
        lines.append(f"| Tier {t} | {names[t]} | {v['done']} | {v['total']} | {v['pending_chars']:,} (~{est_flash:,} cr) |")
    lines += [
        f"| **Total** | | **{total_done}** | **{total_all}** | **{total_pending_chars:,}** (~**{int(round(total_pending_chars * 0.5)):,}** cr) |",
        "",
        "## Resume & Import Commands",
        "",
        "```bash",
        "python3 unreal/Ashfall/Tools/generate_narrative_voices_elevenlabs.py --generate",
        "~/.local/state/ward-programme/unreal-slice/ue_pass.sh narrative-voices narrative_v_resume",
        "```",
        "",
    ]
    STATUS_MD.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--bind-json", action="store_true")
    ap.add_argument("--force", action="store_true", help="Regenerate all ElevenLabs WAVs even if already on disk")
    ap.add_argument("--tier", type=int, default=0, help="Only run up to this tier (1..4)")
    ap.add_argument("--only", default="", help="Comma-separated list of stems to force-regenerate")
    ap.add_argument("--model", default="eleven_v3")
    args = ap.parse_args()

    only_stems = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None
    jobs = collect_jobs(regen_existing=args.force, only_stems=only_stems)
    if args.tier:
        jobs_to_run = [j for j in jobs if j["tier"] <= args.tier]
    else:
        jobs_to_run = jobs

    api_key = None
    credits = None
    try:
        api_key = load_key()
        credits = get_credits(api_key)
    except Exception as exc:
        print(f"[warn] ElevenLabs check skipped/failed: {exc}")

    vmap = resolve_voice_map(api_key if (args.generate or args.dry_run) else None)

    if args.dry_run or (not args.generate and not args.bind_json):
        write_status_ledger(jobs, credits, None)
        print(f"Total jobs: {len(jobs)}; credits: {credits}")
        for t in (1, 2, 3, 4):
            tj = [j for j in jobs if j["tier"] == t]
            pending = [j for j in tj if not wav_path_for(j).exists() or args.force or j.get("force_regen")]
            chars = sum(len(j["text"]) for j in pending)
            print(f"  Tier {t}: {len(tj)} total, {len(pending)} pending ({chars} chars, model={args.model})")
        return

    stopped_reason = None
    if args.generate:
        if not api_key:
            raise SystemExit("ELEVENLABS_API_KEY missing in .env")
        for j in jobs_to_run:
            wav = wav_path_for(j)
            if wav.exists() and not args.force and not j.get("force_regen"):
                continue
            vid = vmap.get(j["speaker"], KNOWN_VOICES["npc_brann"])
            spoken = sanitize_pronunciation(j["speaker"], j["text"])
            if "v3" in args.model:
                spoken = apply_expressive_tags(j["speaker"], j["stem"], spoken)
                stability = 0.5
            else:
                stability = 0.55
            raw_mp3 = RAW_ROOT / j["sub"] / f"{j['stem']}.mp3"
            raw_mp3.parent.mkdir(parents=True, exist_ok=True)
            try:
                audio_bytes, _ = api(
                    f"/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
                    api_key,
                    body={"text": spoken, "model_id": args.model, "voice_settings": {"stability": stability, "similarity_boost": 0.78}},
                    timeout=90,
                )
                raw_mp3.write_bytes(audio_bytes)
                master_to_wav(raw_mp3, wav)
                print(f"[ok] T{j['tier']} {j['sub']}/{j['stem']}.wav ({len(j['text'])} ch)", flush=True)
            except Exception as exc:
                err_s = str(exc)
                print(f"[pause] Stopped at T{j['tier']} {j['sub']}/{j['stem']}: {err_s}", flush=True)
                stopped_reason = err_s.splitlines()[0][:180]
                break

        try:
            credits = get_credits(api_key)
        except Exception:
            pass

    bound = bind_json(jobs)
    write_status_ledger(jobs, credits, stopped_reason)
    print(f"Bound {bound} voice paths into JSON; status written to {STATUS_MD}")


if __name__ == "__main__":
    main()
