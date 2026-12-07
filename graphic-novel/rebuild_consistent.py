#!/usr/bin/env python3
"""Consistent Multi-Reference Graphic Novel Pipeline for Ashfall (Issues #1 & #2).

Replaces unreferenced text-to-image panels with a Production Bible + Multi-Reference
pipeline using:
  - fal-ai/nano-banana-pro        (Master B&W style anchor)
  - fal-ai/nano-banana-pro/edit   (Color style + 7 character/location model sheets)
  - fal-ai/nano-banana-2/edit     (All 60 panels conditioned on style + character/location
                                   bible sheets + within-scene prev_ref continuity)

Reads FAL_KEY from <repo>/.env (never prints or logs the key).

Usage:
  python3 graphic-novel/rebuild_consistent.py --stage bible
  python3 graphic-novel/rebuild_consistent.py --stage smoke
  python3 graphic-novel/rebuild_consistent.py --stage issue1 --workers 5
  python3 graphic-novel/rebuild_consistent.py --stage issue2 --workers 5
  python3 graphic-novel/rebuild_consistent.py --stage all --workers 5
  python3 graphic-novel/rebuild_consistent.py --stage issue2 --only ch4_p1_01 --force
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import json
import sys
import threading
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
BIBLE_DIR = ROOT / "bible"
BIBLE_JSON = BIBLE_DIR / "bible.json"
PANELS_I1_DIR = ROOT / "panels"
PANELS_I2_DIR = ROOT / "panels-issue2"
MANIFEST_I1 = ROOT / "manifest.json"
MANIFEST_I2 = ROOT / "manifest-issue2.json"

QUEUE_BASE = "https://queue.fal.run"
EP_PRO = "fal-ai/nano-banana-pro"
EP_PRO_EDIT = "fal-ai/nano-banana-pro/edit"
EP_NB2_EDIT = "fal-ai/nano-banana-2/edit"

PIPELINE_TAG = "nano-banana-v1"

SEED_HERO_IMG = REPO_ROOT / "concept_art/main_male_human_player_character.jpg"
SEED_TESSA_IMG = REPO_ROOT / "unreal/Ashfall/SourceArt/UI/Portraits/T_Portrait_TessaLind.png"

NO_TEXT_TAIL = (
    "Single full-bleed comic panel, no multi-panel grids, no comic borders, "
    "no speech bubbles, no text, no captions, no watermarks."
)

STYLE_BW_RULE = (
    "Render strictly in the exact 2D hand-inked black-and-white graphic novel comic style of Image 1 "
    "(Charlie Adlard / The Walking Dead style: thick hand-drawn black India-ink brush outlines, stark spotted "
    "black shadows, expressive pen cross-hatching, flat mid-grey ink wash shading on textured comic paper; "
    "ZERO photorealism, ZERO 3D CGI, ZERO color). Use Image 1 ONLY for its 2D ink linework and shading style — "
    "draw the described scene fresh without copying Image 1's arch or steel gantry."
)


def style_spot_cyan_rule(element: str) -> str:
    return (
        "Render strictly in the exact 2D hand-inked black-and-white graphic novel comic style of Image 1 "
        "(thick hand-drawn black India-ink brush outlines, stark spotted black shadows, pen cross-hatching, "
        "flat mid-grey ink wash; ZERO photorealism, ZERO 3D CGI). Strictly monochrome black, white, and grey "
        f"ink EXCEPT one crisp electric-cyan glow on {element}. No other colors. Use Image 1 ONLY for its 2D ink "
        "linework and shading style — draw the described scene fresh without copying Image 1's arch or steel gantry."
    )


STYLE_COLOR_RULE = (
    "Render strictly in the exact 2D hand-inked full-color graphic novel comic style of Image 1 "
    "(The Walking Dead Deluxe style: thick hand-drawn black India-ink brush outlines, heavy spotted black "
    "shadows, expressive pen cross-hatching, flat-plus-wash muted desert comic gouache colors; "
    "ZERO photorealism, ZERO 3D CGI, ZERO glossy airbrushing). Use Image 1 ONLY for its 2D ink linework and "
    "gouache palette — draw the described scene fresh without copying Image 1's arch or steel gantry."
)

# ==============================================================================
# 9 MASTER PRODUCTION BIBLE SHEETS
# ==============================================================================
BIBLE_SPECS = [
    {
        "id": "style_bw",
        "endpoint": EP_PRO,
        "aspect_ratio": "16:9",
        "refs": [],
        "prompt": (
            "Master graphic novel art style sheet: a gritty 2D hand-inked black-and-white comic book illustration "
            "in the exact style of Charlie Adlard (The Walking Dead). Thick expressive black India-ink brush outlines, "
            "stark spotted black shadows, raw pen cross-hatching, flat mid-grey ink wash shading on subtle textured "
            "comic paper. Strictly 2D hand-drawn comic illustration — ZERO photorealism, ZERO 3D CGI, ZERO airbrushed "
            "gradients, ZERO color. Depicts a weathered desert sandstone archway and half-buried rusted industrial "
            "gantry in stark dramatic light as a pure art style reference. No text, no panels, no borders."
        ),
    },
    {
        "id": "style_color",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "16:9",
        "refs": ["style_bw"],
        "prompt": (
            "Transform Image 1 into The Walking Dead Deluxe full-color graphic novel style while keeping the EXACT SAME "
            "thick hand-drawn black India-ink brush outlines, spotted black shadows, and pen cross-hatching from Image 1. "
            "Color strictly with gritty flat-plus-wash desert comic gouache: warm sun-baked sandstone ochre, weathered "
            "rust-iron, worn olive-slate, dusty teal-blue sky, localized oasis green, and a tiny restrained electric-cyan "
            "tech indicator dot. Strictly 2D hand-inked comic book art — ZERO photorealism, ZERO 3D CGI. No text, no borders."
        ),
    },
    {
        "id": "char_hero",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color", "__LOCAL_HERO__"],
        "prompt": (
            "Character model sheet (front view, 3/4 view, and face close-up side-by-side on a plain flat off-white "
            "background, no text labels) translating the bearded man from Image 2 into the EXACT 2D hand-inked comic book "
            "linework and gouache wash style of Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, "
            "zero photorealism): a rugged mid-30s Caucasian man with a thick dark brown beard, short tousled dark hair, "
            "sharp weathered brow, wearing a worn olive-slate desert survival jacket over a dark field vest, strapped "
            "canvas backpack, and a dark bronze-and-ceramic wrist computer (the Anchor) with a subtle cyan glass strip "
            "on his left forearm."
        ),
    },
    {
        "id": "char_tessa",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color", "__LOCAL_TESSA__"],
        "prompt": (
            "Character model sheet (front view, 3/4 view, and face close-up side-by-side on a plain flat off-white "
            "background, no text labels) translating the woman from Image 2 into the EXACT 2D hand-inked comic book "
            "linework and gouache wash style of Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, "
            "zero photorealism): Dr. Tessa Lind, early-30s East-Asian woman cybernetics doctor with dark chestnut hair "
            "loosely tied up with stray strands framing her face, warm intelligent hazel-amber eyes, wearing a high-collar "
            "desert-tan explorer coat over a dark charcoal ribbed turtleneck and a thin copper comms wire at her lapel."
        ),
    },
    {
        "id": "char_pip",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color"],
        "prompt": (
            "Robot character model sheet (front view, 3/4 view, and side view side-by-side on a plain flat off-white "
            "background, no text labels) drawn in the EXACT 2D hand-inked comic book linework and gouache wash style of "
            "Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, zero photorealism): Pip, a compact "
            "1.4-meter strictly BIPEDAL pre-Fall maintenance walker robot with a rounded boxy sun-faded yellow-ochre torso "
            "with scuffed white industrial stripes, ONE large round central glowing electric-cyan camera lens eye on its "
            "front face, TWO sturdy articulated dark-steel mechanical legs (strictly two legs, never four), and TWO compact "
            "utility clamp arms tucked at its sides."
        ),
    },
    {
        "id": "char_ossa",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color"],
        "prompt": (
            "Character model sheet (front view, 3/4 view, and face close-up side-by-side on a plain flat off-white "
            "background, no text labels) drawn in the EXACT 2D hand-inked comic book linework and gouache wash style of "
            "Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, zero photorealism): Warden Ossa, "
            "a tough weathered late-40s female militia officer with silver-streaked dark hair tied in a practical short "
            "ponytail, faint scar on her cheek, wearing battered olive-and-charcoal plated Warden armor with faded amber "
            "shoulder stripes, carrying a modular tactical rifle."
        ),
    },
    {
        "id": "char_brann",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color"],
        "prompt": (
            "Character model sheet (front view, 3/4 view, and face close-up side-by-side on a plain flat off-white "
            "background, no text labels) drawn in the EXACT 2D hand-inked comic book linework and gouache wash style of "
            "Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, zero photorealism): Brann, a stocky "
            "grizzled 50s salvage smith with a thick graying stubble beard, natural brown human eyes (no glowing eyes), "
            "rolled-up shirt sleeves, heavy grease-stained leather workshop apron, and brass magnifier goggles pushed up "
            "on his forehead."
        ),
    },
    {
        "id": "char_linn",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "3:2",
        "refs": ["style_color"],
        "prompt": (
            "Character model sheet (front view, 3/4 view, and face close-up side-by-side on a plain flat off-white "
            "background, no text labels) drawn in the EXACT 2D hand-inked comic book linework and gouache wash style of "
            "Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, zero photorealism): Elder Linn, "
            "a dignified weathered 70s desert woman with silver hair braided back, warm resolute eyes, wearing a woven "
            "ochre-and-indigo desert shawl over simple layered sandstone-colored linen."
        ),
    },
    {
        "id": "loc_ward",
        "endpoint": EP_PRO_EDIT,
        "aspect_ratio": "16:9",
        "refs": ["style_color"],
        "prompt": (
            "Environment architecture model sheet drawn in the EXACT 2D hand-inked comic book linework and gouache wash "
            "style of Image 1 (bold black India-ink brush outlines, cross-hatching, zero CGI, zero photorealism): "
            "Ward oasis city nestled in a golden sandstone natural basin, terraced sandstone buildings with salvaged metal "
            "canopies, green hydroponic beds, one colossal ancient emerald-leafed Hill Tree crowning the central hill, "
            "fortified sandstone West Gate archway with sandbags, and rusted Outer Berms industrial ruins beyond the walls. "
            "No text labels."
        ),
    },
]

# ==============================================================================
# ISSUE #1 — 30 MONOCHROME PANELS (with spot-cyan on 6 tech beats)
# ==============================================================================
ISSUE1_PANELS = [
    {
        "id": "cover",
        "page": "Cover",
        "aspect_ratio": "2:3",
        "style": "spot_cyan",
        "cyan_element": "the small glass screen of the Anchor wrist computer on his left forearm and a tiny distant red-cyan sensor dot on the horizon",
        "bible_refs": ["char_hero", "loc_ward"],
        "prev_ref": None,
        "scene": "i1_cover",
        "prompt_body": (
            "Iconic comic cover splash: the rugged bearded man from Image 2 seen from a dramatic low three-quarter rear "
            "angle standing inside the crumbling sandstone West Gate archway of Ward (Image 3) looking out over the rusted "
            "Outer Berms desert ruins. His left forearm shows the bronze Anchor wrist device glowing faintly electric cyan. "
            "Leave the upper 25 percent of the dramatic brooding ink sky clean and uncluttered for a comic masthead."
        ),
    },
    {
        "id": "ch1_p1_01",
        "page": "Ch1 P1",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": None,
        "scene": "i1_corp",
        "prompt_body": (
            "Wide establishing splash of corporate-era Tir at peak industry: colossal brutalist nanofabrication spires, "
            "terraced strip-mining mesas, and towering ring-shaped Quantum Tube freight gates feeding orbital cargo shuttles "
            "climbing through hazy desert skies."
        ),
    },
    {
        "id": "ch1_p1_02",
        "page": "Ch1 P1",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch1_p1_01",
        "scene": "i1_corp",
        "prompt_body": (
            "Interior of a pre-Fall corporate nanofabrication hall matching the industrial architecture of Image 2: "
            "rows of articulated robotic assembly arms moving sleek metallic freight canisters along vacuum rails under "
            "stark overhead floodlights."
        ),
    },
    {
        "id": "ch1_p1_03",
        "page": "Ch1 P1",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch1_p1_01",
        "scene": "i1_corp",
        "prompt_body": (
            "Tired corporate-era desert workers in heavy industrial coats standing in a concrete loading yard beneath "
            "colossal factory towers from Image 2, squinting up at a distant departing cargo vessel ascending into the sky."
        ),
    },
    {
        "id": "ch1_p2_01",
        "page": "Ch1 P2",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": None,
        "scene": "i1_silence",
        "prompt_body": (
            "High above the desert curvature of planet Tir, abandoned skeletal orbital freight docks and dead corporate "
            "cargo haulers drift silent and unlit in stark black space, zero engines burning."
        ),
    },
    {
        "id": "ch1_p2_02",
        "page": "Ch1 P2",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": ["loc_ward"],
        "prev_ref": None,
        "scene": "i1_silence_cup",
        "prompt_body": (
            "Poignant close-up of a single cracked empty ceramic cup sitting dry and dust-filled on a weathered stone "
            "windowsill; through the cracked window frame, empty desert flats and dark dead factory silhouettes lie on the "
            "horizon under harsh light."
        ),
    },
    {
        "id": "ch1_p2_03",
        "page": "Ch1 P2",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": None,
        "scene": "i1_silence_tube",
        "prompt_body": (
            "A massive pre-Fall Quantum Tube ring gate standing pitch-dark and crumbling in a dead industrial courtyard, "
            "snapped power conduits dangling loose, desert wind whipping sand across cracked concrete."
        ),
    },
    {
        "id": "ch1_p3_01",
        "page": "Ch1 P3",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": None,
        "scene": "i1_fall",
        "prompt_body": (
            "Vast desert strip-mine on Tir where relentless autonomous corporate excavation machines and towering haulers "
            "keep carving deep trenches into empty dunes long after every human supervisor is gone, churning dark plumes "
            "of dust."
        ),
    },
    {
        "id": "ch1_p3_02",
        "page": "Ch1 P3",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch1_p3_01",
        "scene": "i1_fall",
        "prompt_body": (
            "Grim dark interior of a feral automated depot repair cradle: spark-showering welder arms grafting a scavenged "
            "rifle receiver and jagged armor plates onto a hulking rust-scarred industrial worker droid frame with a harsh "
            "single optic and rotary cutter."
        ),
    },
    {
        "id": "ch1_p3_03",
        "page": "Ch1 P3",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch1_p3_02",
        "scene": "i1_fall",
        "prompt_body": (
            "Desperate fleeing colonists running through collapsed industrial streets at night as tall silhouetted feral "
            "machines like the grafted droid in Image 2 advance through billowing smoke with harsh searchlight beams."
        ),
    },
    {
        "id": "ch1_p4_01",
        "page": "Ch1 P4",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": ["loc_ward"],
        "prev_ref": None,
        "scene": "i1_ward",
        "prompt_body": (
            "Wide cinematic shot of a nomadic Karaveen caravan crossing vast desert dunes: patched cloth-covered wagons "
            "hauled by repurposed utility droids and tall horned desert pack beasts, robed salvagers in dust scarves and "
            "goggles walking alongside."
        ),
    },
    {
        "id": "ch1_p4_02",
        "page": "Ch1 P4",
        "aspect_ratio": "16:9",
        "style": "bw",
        "bible_refs": ["loc_ward", "char_ossa"],
        "prev_ref": "ch1_p4_01",
        "scene": "i1_ward",
        "prompt_body": (
            "Sweeping establishing view of Ward from Image 2: terraced sandstone city in a desert depression crowned by the "
            "huge ancient Hill Tree, hydroponics and market stalls below; in the foreground along the stone perimeter berm, "
            "two armored Warden militia defenders matching the armor style of Image 3 stand watch overlooking the wastes."
        ),
    },
    {
        "id": "ch1_p5_01",
        "page": "Ch1 P5",
        "aspect_ratio": "21:9",
        "style": "spot_cyan",
        "cyan_element": "a thin crackling electric-cyan energy arc awakening inside the ancient stone-and-steel Quantum Tube ring gate",
        "bible_refs": ["loc_ward"],
        "prev_ref": None,
        "scene": "i1_rebuild",
        "prompt_body": (
            "Weathered desert engineers in patched utility gear standing back in awe inside a dusty stone courtyard as a "
            "restored ancient ring-shaped Quantum Tube node crackles back to life with a sharp electric-cyan energy arc "
            "curving around its inner ring."
        ),
    },
    {
        "id": "ch1_p5_02",
        "page": "Ch1 P5",
        "aspect_ratio": "16:9",
        "style": "bw",
        "bible_refs": ["char_linn", "loc_ward"],
        "prev_ref": "ch1_p4_02",
        "scene": "i1_ward",
        "prompt_body": (
            "Quiet atmospheric twilight scene: the elderly woman Elder Linn from Image 2 standing beneath the massive gnarled "
            "branches of Ward's Hill Tree (Image 3), looking up at a vast empty star-pricked night sky above the sandstone rim."
        ),
    },
    {
        "id": "ch2_p1_01",
        "page": "Ch2 P1",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": None,
        "scene": "i1_crash",
        "prompt_body": (
            "Dramatic wide comic panel of a crippled sleek corporate orbital transit pod tearing diagonally across Tir's dark "
            "night sky in a violent streak of re-entry fire, spinning hull debris, and black smoke above jagged desert mesas."
        ),
    },
    {
        "id": "ch2_p1_02",
        "page": "Ch2 P1",
        "aspect_ratio": "4:5",
        "style": "bw",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch2_p1_01",
        "scene": "i1_crash",
        "prompt_body": (
            "Tight dramatic comic close-up inside the dark plunging cockpit of the pod from Image 3: the rugged bearded man "
            "from Image 2 strapped tightly into a pilot harness, sweat on his brow, jaw clenched in fierce determination, "
            "gripping dual cockpit flight sticks amidst cabin smoke and harsh console glare."
        ),
    },
    {
        "id": "ch2_p1_03",
        "page": "Ch2 P1",
        "aspect_ratio": "4:5",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch2_p1_02",
        "scene": "i1_crash",
        "prompt_body": (
            "First-person cockpit POV looking out past the flight controls of Image 2 through a spider-web shattered viewport "
            "window: flames lick the frame as the dark desert floor and rusted ruins of the Outer Berms rush straight toward "
            "the glass."
        ),
    },
    {
        "id": "ch2_p2_01",
        "page": "Ch2 P2",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch2_p1_01",
        "scene": "i1_wreck",
        "prompt_body": (
            "Explosive violent crash impact in the Outer Berms wasteland: the shattered orbital transit pod from Image 2 "
            "slamming hard into sand and rock, carving a deep smoking trench of billowing dust and shorn metal beside a "
            "half-buried rusted industrial tower."
        ),
    },
    {
        "id": "ch2_p2_02",
        "page": "Ch2 P2",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch2_p2_01",
        "scene": "i1_wreck",
        "prompt_body": (
            "Eerie stillness inside the crushed smoking cockpit wreck: the bearded man from Image 2 slumped unconscious in "
            "torn harness straps, a dark smudge across his brow and right eye closed, thin shafts of dusty daylight cutting "
            "through the split hull."
        ),
    },
    {
        "id": "ch2_p2_03",
        "page": "Ch2 P2",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": [],
        "prev_ref": "ch2_p2_01",
        "scene": "i1_wreck",
        "prompt_body": (
            "A towering wall of howling desert dust storm sweeping across the Outer Berms, half-burying the shattered tail "
            "section of the crashed transit pod from Image 2 under drifting sand."
        ),
    },
    {
        "id": "ch2_p3_01",
        "page": "Ch2 P3",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch2_p2_03",
        "scene": "i1_rescue",
        "prompt_body": (
            "Harsh desert dawn: two nomadic Karaveen haulers wrapped in dusty hooded robes, scarves, and salvage goggles using "
            "an iron prybar to wrench open the sand-buried pod hatch from Image 3, pulling the limp unconscious bearded man "
            "from Image 2 out of the torn metal."
        ),
    },
    {
        "id": "ch2_p3_02",
        "page": "Ch2 P3",
        "aspect_ratio": "16:9",
        "style": "bw",
        "bible_refs": ["char_hero", "loc_ward"],
        "prev_ref": "ch2_p3_01",
        "scene": "i1_rescue",
        "prompt_body": (
            "A rugged Karaveen caravan sled hauled by a battered utility droid racing along a dusty ridge road toward the "
            "distant fortified sandstone walls of Ward (Image 3); strapped to the sled lies the unconscious bearded man from "
            "Image 2 with a head bandage. Behind them atop a dark rocky outcrop, two gaunt feral machines stand motionless, watching."
        ),
    },
    {
        "id": "ch2_p4_01",
        "page": "Ch2 P4",
        "aspect_ratio": "21:9",
        "style": "bw",
        "bible_refs": ["char_hero", "char_tessa"],
        "prev_ref": None,
        "scene": "i1_baytwo",
        "prompt_body": (
            "Wide interior of Ward Nano-Infirmary Bay Two: a makeshift sandstone clinic crowded with salvaged medical consoles, "
            "draped cables, and an articulated overhead nanite surgical gantry. Dust beams from a high slit window fall onto "
            "the unconscious bearded man from Image 2 lying on the surgical bed while Dr. Tessa Lind from Image 3 stands beside him."
        ),
    },
    {
        "id": "ch2_p4_02",
        "page": "Ch2 P4",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": ["char_tessa"],
        "prev_ref": "ch2_p4_01",
        "scene": "i1_baytwo",
        "prompt_body": (
            "Medium close-up inside Bay Two (Image 3): Dr. Tessa Lind from Image 2 (bare eyes with NO eyeglasses, stray "
            "dark hair strands, turtleneck and high-collar coat) studying grim cranial scan waveforms on a weathered glass "
            "medical monitor, brow furrowed in intense concentration, harsh ink shadows cast upward across her face."
        ),
    },
    {
        "id": "ch2_p4_03",
        "page": "Ch2 P4",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": ["char_tessa"],
        "prev_ref": "ch2_p4_02",
        "scene": "i1_baytwo",
        "prompt_body": (
            "Dramatic over-the-shoulder close-up of Dr. Tessa Lind (Image 2) inside Bay Two (Image 3) unlocking a scarred "
            "steel clinic drawer; resting inside on dark cloth are a worn wrist computer (the Anchor), delicate coiled "
            "optical-silk neural filaments, and a fine metallic ocular implant ring."
        ),
    },
    {
        "id": "ch2_p5_01",
        "page": "Ch2 P5",
        "aspect_ratio": "1:1",
        "style": "bw",
        "bible_refs": ["char_tessa", "char_hero"],
        "prev_ref": "ch2_p4_01",
        "scene": "i1_baytwo",
        "prompt_body": (
            "Tense stark surgical scene in Bay Two (Image 4) under a bright overhead lamp: Dr. Tessa Lind (Image 2) leaning in "
            "with micro-tools while an articulated overhead nanite injector arm lowers hairline optical-silk filaments toward "
            "the bandaged temple of the unconscious bearded man (Image 3)."
        ),
    },
    {
        "id": "ch2_p5_02",
        "page": "Ch2 P5",
        "aspect_ratio": "1:1",
        "style": "spot_cyan",
        "cyan_element": "a thin crisp electric-cyan indicator line igniting across the dark bronze wrist processor lens",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch2_p5_01",
        "scene": "i1_baytwo",
        "prompt_body": (
            "Tight dramatic close-up of the rugged man's scarred left forearm resting on the surgical table (Image 3): "
            "the dark bronze-and-ceramic Anchor wrist computer from Image 2 is clamped firmly around his wrist with fine "
            "micro-conduits running into his sleeve, a crisp electric-cyan line igniting across its glass lens."
        ),
    },
    {
        "id": "ch2_p5_03",
        "page": "Ch2 P5",
        "aspect_ratio": "21:9",
        "style": "spot_cyan",
        "cyan_element": "a razor-thin metallic ocular implant ring glowing sharp electric cyan inside his wide-open left eye",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch2_p5_01",
        "scene": "i1_baytwo",
        "prompt_body": (
            "Iconic extreme close-up of the bearded man from Image 2 jolting suddenly awake on the surgical pillow (Image 3) — "
            "head wrapped in surgical gauze, eyes snapping wide open in shock, revealing a razor-thin metallic ocular implant "
            "ring glowing sharp electric cyan in his left eye against deep black ink shadows."
        ),
    },
    {
        "id": "ch2_p6_01",
        "page": "Ch2 P6",
        "aspect_ratio": "21:9",
        "style": "spot_cyan",
        "cyan_element": "a soft electric-cyan waveform spiking across the glass medical monitor beside her",
        "bible_refs": ["char_tessa"],
        "prev_ref": "ch2_p4_02",
        "scene": "i1_baytwo",
        "prompt_body": (
            "First-person POV looking up from the surgical bed in Bay Two (Image 3): Dr. Tessa Lind from Image 2 leaning "
            "forward in stunned awe beside a glass diagnostic monitor showing an electric-cyan waveform spike, her fingertips "
            "touching her collar comms wire, light from the high sandstone slit window framing her face."
        ),
    },
    {
        "id": "ch2_p6_02",
        "page": "Ch2 P6",
        "aspect_ratio": "16:9",
        "style": "spot_cyan",
        "cyan_element": "the single round central sensor eye of the bipedal robot igniting bright electric cyan",
        "bible_refs": ["char_pip", "loc_ward"],
        "prev_ref": None,
        "scene": "i1_pip_wake",
        "prompt_body": (
            "Full-bleed atmospheric cliffhanger panel out in the dark Outer Berms dunes at twilight: half-buried beneath "
            "rusted pre-Fall conveyor ribs, the compact bipedal yellow-ochre maintenance robot Pip from Image 2 (strictly "
            "two legs, boxy torso, two tucked clamp arms) slowly rises out of drifting sand as its single round central "
            "sensor eye ignites bright electric cyan, turning toward the distant tiny lights of Ward (Image 3) on the horizon."
        ),
    },
]

# ==============================================================================
# ISSUE #2 — 30 FULL-COLOR DELUXE PANELS
# ==============================================================================
ISSUE2_PANELS = [
    {
        "id": "i2_cover",
        "page": "Cover",
        "aspect_ratio": "2:3",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip", "loc_ward"],
        "prev_ref": None,
        "scene": "i2_cover",
        "prompt_body": (
            "Iconic full-color Deluxe comic cover splash, full-bleed edge-to-edge artwork filling the entire canvas with zero "
            "white borders or blank header bands: the bearded man from Image 2 standing beside the compact bipedal yellow-ochre "
            "robot Pip from Image 3 just outside the weathered golden sandstone West Gate archway of Ward (Image 4), looking "
            "out over the ochre-and-rust Outer Berms ruins. The bronze Anchor wrist device on his left forearm glows electric "
            "cyan alongside Pip's single round cyan eye. Deep sweeping cobalt-and-amber desert storm clouds fill the upper sky "
            "all the way to the top edge."
        ),
    },
    {
        "id": "ch3_p1_01",
        "page": "Ch3 P1",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["loc_ward"],
        "prev_ref": None,
        "scene": "i2_ward_sun",
        "prompt_body": (
            "Wide vibrant establishing comic splash from just outside a shadowed stone doorway stepping out into sun-drenched "
            "Ward from Image 2: warm golden-sandstone terraced buildings, patched terracotta awnings, lush green hydroponic "
            "beds, bustling market stalls, and the towering emerald-leafed Hill Tree crowning the crest against a bright desert sky."
        ),
    },
    {
        "id": "ch3_p1_02",
        "page": "Ch3 P1",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_linn", "loc_ward"],
        "prev_ref": "ch3_p1_01",
        "scene": "i2_ward_sun",
        "prompt_body": (
            "Warm sunlit medium shot beneath the dappled leafy canopy of Ward's ancient Hill Tree (Image 3, matching the "
            "palette of Image 4): Elder Linn from Image 2 seated calmly on the stone ring wall around the gnarled roots, "
            "looking knowingly toward the viewer."
        ),
    },
    {
        "id": "ch3_p1_03",
        "page": "Ch3 P1",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero", "char_tessa"],
        "prev_ref": "ch3_p1_01",
        "scene": "i2_ward_sun",
        "prompt_body": (
            "Close-up in bright golden Ward sunlight (Image 4) of the raised left forearm of the bearded man from Image 2 "
            "wearing the dark bronze Anchor wrist unit: the device projects a crisp translucent electric-cyan holographic "
            "comms waveform and compact glowing cyan portrait of Dr. Tessa Lind from Image 3 above his wrist."
        ),
    },
    {
        "id": "ch3_p2_01",
        "page": "Ch3 P2",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_ossa", "loc_ward"],
        "prev_ref": None,
        "scene": "i2_westgate_early",
        "prompt_body": (
            "Fortified golden sandstone West Gate checkpoint of Ward (Image 3) bathed in harsh afternoon sunlight: Warden "
            "Ossa from Image 2 standing beside sandbag barricades and a weathered olive-green steel arms locker cabinet topped "
            "with a small glowing electric-cyan beacon light; desert ruins stretch beyond the open gate."
        ),
    },
    {
        "id": "ch3_p2_02",
        "page": "Ch3 P2",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch3_p2_01",
        "scene": "i2_westgate_early",
        "prompt_body": (
            "Tight comic close-up at the dusty sandstone firing range beside West Gate (Image 3): gloved hands of the man "
            "from Image 2 inspecting a rugged jury-rigged metallic scrap pistol with exposed copper wiring and worn wrapped grip."
        ),
    },
    {
        "id": "ch3_p2_03",
        "page": "Ch3 P2",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch3_p2_01",
        "scene": "i2_westgate_early",
        "prompt_body": (
            "Sun-baked rust-red scrap yard just beyond Ward's outer berm (Image 3): the bearded man from Image 2 crouching "
            "beside a weathered torn canvas scavenger pack in red dust, lifting a cracked damaged scrap pistol frame from the sand."
        ),
    },
    {
        "id": "ch3_p3_01",
        "page": "Ch3 P3",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_brann"],
        "prev_ref": None,
        "scene": "i2_brann_shop",
        "prompt_body": (
            "Warm atmospheric interior of Brann's Salvage workshop on Ward's north avenue: metal racks stacked with salvaged "
            "droid arms, brass coils, and servo crates; golden amber shafts of sunlight hitting a scarred steel workbench with "
            "Brann from Image 2 standing behind it."
        ),
    },
    {
        "id": "ch3_p3_02",
        "page": "Ch3 P3",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_brann"],
        "prev_ref": "ch3_p3_01",
        "scene": "i2_brann_shop",
        "prompt_body": (
            "Medium close-up across the steel workshop bench from Image 3: grizzled salvage smith Brann from Image 2 "
            "(with natural brown human eyes, no glowing eyes) holding up a stripped metallic scrap pistol frame in one hand "
            "and a salvaged brass droid servo gimbal in the other."
        ),
    },
    {
        "id": "ch3_p3_03",
        "page": "Ch3 P3",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch3_p3_01",
        "scene": "i2_brann_shop",
        "prompt_body": (
            "Overhead close-up of weathered hands working on the steel bench from Image 3: fitting a reinforced servo-stabilised "
            "grip onto the metallic scrap pistol under warm lamp light; beside the left wrist, the bronze Anchor wrist unit "
            "from Image 2 projects a faint translucent electric-cyan schematic line."
        ),
    },
    {
        "id": "ch3_p4_01",
        "page": "Ch3 P4",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_hero", "loc_ward"],
        "prev_ref": None,
        "scene": "i2_berms_trail",
        "prompt_body": (
            "Sweeping cinematic wide shot of the Outer Berms wasteland (Image 3) under blazing afternoon sun: the bearded man "
            "from Image 2 trekking alone along a cracked service road past colossal half-buried rusted conveyor spines and "
            "collapsed concrete processing halls."
        ),
    },
    {
        "id": "ch3_p4_02",
        "page": "Ch3 P4",
        "aspect_ratio": "16:9",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch3_p4_01",
        "scene": "i2_berms_trail",
        "prompt_body": (
            "Inside a small makeshift corrugated-iron scavenger lean-to tucked against a red sandstone outcrop in the desert "
            "from Image 3: the bearded man from Image 2 kneeling on a dusty tarp examining an open weathered leather field "
            "notebook beside two small brass micro-capacitors, a dusty canteen, and a sketched freight map."
        ),
    },
    {
        "id": "ch3_p5_01",
        "page": "Ch3 P5",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": [],
        "prev_ref": "ch3_p4_01",
        "scene": "i2_scrap_ambush",
        "prompt_body": (
            "Dramatic ambush in the sun-scorched rusted scrap yard from Image 2: a tall rust-red feral industrial worker droid "
            "with bolted-on mismatched armor plates, whirring rotary cutter arm, and glaring red optic stomping out of dust "
            "clouds alongside a hovering scarred salvage drone sweeping a red sensor beam."
        ),
    },
    {
        "id": "ch3_p5_02",
        "page": "Ch3 P5",
        "aspect_ratio": "16:9",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch3_p5_01",
        "scene": "i2_scrap_ambush",
        "prompt_body": (
            "Dynamic comic action panel in the same scrap yard (Image 3): the bearded man from Image 2 diving behind the "
            "rusted cab of a half-buried freight truck, firing his metallic scrap pistol with a sharp muzzle flash as sparks "
            "ricochet off the red truck fender."
        ),
    },
    {
        "id": "ch4_p1_01",
        "page": "Ch4 P1",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_pip"],
        "prev_ref": "ch3_p5_01",
        "scene": "i2_pip_rescue",
        "prompt_body": (
            "Explosive rescue panel in the sunlit scrap ruins of Image 3: the compact bipedal yellow-ochre robot Pip from "
            "Image 2 (strictly two legs, boxy torso, single glowing cyan eye) lunging out from behind rusted girders and firing "
            "a crackling electric-cyan shock pulse arc upward into the hovering salvage drone, blasting it in blue-white sparks."
        ),
    },
    {
        "id": "ch4_p1_02",
        "page": "Ch4 P1",
        "aspect_ratio": "4:5",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch4_p1_01",
        "scene": "i2_pip_rescue",
        "prompt_body": (
            "Dramatic vertical panel in the same sunlit scrap yard (Image 3): the rugged bearded man from Image 2 rising from "
            "behind rusted truck cover, dusty and tense, aiming his smoking metallic scrap pistol straight downward toward "
            "the foreground in guarded disbelief."
        ),
    },
    {
        "id": "ch4_p1_03",
        "page": "Ch4 P1",
        "aspect_ratio": "4:5",
        "style": "color",
        "bible_refs": ["char_pip"],
        "prev_ref": "ch4_p1_01",
        "scene": "i2_pip_rescue",
        "prompt_body": (
            "Poignant vertical panel in the same sunlit scrap yard (Image 3): the compact bipedal yellow-ochre robot Pip from "
            "Image 2 standing completely motionless in golden dust, both utility clamp arms lowered gently at its sides in a "
            "peaceful non-hostile posture, its single round central lens glowing calm clear electric cyan."
        ),
    },
    {
        "id": "ch4_p2_01",
        "page": "Ch4 P2",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip"],
        "prev_ref": "ch4_p1_01",
        "scene": "i2_pip_rescue",
        "prompt_body": (
            "Wide iconic bond panel in the sunlit scrap yard (Image 4): the bearded man from Image 2 holstering his pistol "
            "and extending his left forearm with the dark bronze Anchor wrist unit toward the bipedal yellow-ochre robot Pip "
            "from Image 3; a slender luminous electric-cyan data pulse links his wrist processor to Pip's round cyan eye."
        ),
    },
    {
        "id": "ch4_p2_02",
        "page": "Ch4 P2",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero", "char_tessa"],
        "prev_ref": "ch4_p2_01",
        "scene": "i2_pip_rescue",
        "prompt_body": (
            "Over-the-shoulder close-up of the bearded man's (Image 2) raised left forearm in golden desert dust (Image 4): "
            "the dark bronze Anchor wrist unit projects a crisp glowing electric-cyan holographic comms window hovering above "
            "his wrist showing Dr. Tessa Lind from Image 3 smiling in wide-eyed astonishment beside shimmering waveform bars."
        ),
    },
    {
        "id": "ch4_p2_03",
        "page": "Ch4 P2",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip", "loc_ward"],
        "prev_ref": None,
        "scene": "i2_walk_back",
        "prompt_body": (
            "Warm golden-hour panel: the bearded man from Image 2 and the bipedal yellow-ochre robot Pip from Image 3 walking "
            "side by side along a sandy Outer Berms ridge trail, heading toward the distant sandstone walls and towering green "
            "Hill Tree of Ward (Image 4) on the horizon."
        ),
    },
    {
        "id": "ch4_p3_01",
        "page": "Ch4 P3",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_ossa", "char_pip", "loc_ward"],
        "prev_ref": None,
        "scene": "i2_gate_standoff",
        "prompt_body": (
            "Tense standoff inside the sunlit sandstone West Gate archway of Ward (Image 4): Warden Ossa from Image 2 snapping "
            "her tactical rifle up aimed dead at the bipedal yellow-ochre robot Pip from Image 3 standing at the gate threshold, "
            "while two armored Warden sentries behind sandbag barricades raise their rifles."
        ),
    },
    {
        "id": "ch4_p3_02",
        "page": "Ch4 P3",
        "aspect_ratio": "16:9",
        "style": "color",
        "bible_refs": ["char_hero", "char_ossa", "char_pip"],
        "prev_ref": "ch4_p3_01",
        "scene": "i2_gate_standoff",
        "prompt_body": (
            "Late-afternoon resolution at the same sandstone West Gate (Image 5): Pip from Image 4 stands calmly with clamps "
            "tucked neatly at its sides beside the bearded man from Image 2, who steps half-between them with an open hand "
            "raised; across the threshold Warden Ossa from Image 3 lowers her rifle muzzle slightly with a stern skeptical glare."
        ),
    },
    {
        "id": "ch4_p4_01",
        "page": "Ch4 P4",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip"],
        "prev_ref": None,
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Epic crimson-and-gold sunset establishing shot deep in the western Outer Berms: a colossal half-buried pre-Fall "
            "corporate concrete freight terminal and a towering dormant ring-shaped Quantum Tube gate emerging from wind-carved "
            "red sand dunes, with the bearded man from Image 2 and bipedal robot Pip from Image 3 approaching across the drift."
        ),
    },
    {
        "id": "ch4_p4_02",
        "page": "Ch4 P4",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip"],
        "prev_ref": "ch4_p4_01",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Inside the vaulted concrete vestibule of the corporate freight station (Image 4): the bearded man from Image 2 "
            "standing beside a tall dust-covered metal industrial computer console kiosk wiping sand off its cracked monitor "
            "glass, while bipedal yellow-ochre robot Pip from Image 3 stands behind him peering down a shadowed corridor."
        ),
    },
    {
        "id": "ch4_p4_03",
        "page": "Ch4 P4",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch4_p4_02",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Tight close-up of the bearded man's (Image 2) weathered left forearm raising the dark bronze Anchor wrist unit "
            "toward the dusty cracked glass screen of the industrial console from Image 3; a crisp electric-cyan interface "
            "beam touches the screen."
        ),
    },
    {
        "id": "ch4_p5_01",
        "page": "Ch4 P5",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": [],
        "prev_ref": "ch4_p4_02",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Looming out of the dark vaulted archway of the freight hall in Image 2, a towering heavily grafted rust-red "
            "Depot Foreman industrial robot with mismatched welded armor plates, heavy hydraulic claws, and a cluster of optics "
            "freezes completely mid-stride, staring straight toward the viewer."
        ),
    },
    {
        "id": "ch4_p5_02",
        "page": "Ch4 P5",
        "aspect_ratio": "1:1",
        "style": "color",
        "bible_refs": ["char_hero"],
        "prev_ref": "ch4_p5_01",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Dramatic intense close-up inside the dusk freight hall (Image 3) of the bearded man from Image 2 staggering back "
            "and pressing two fingers to his temple in shock — his left eye's fine metallic ocular implant ring flaring bright "
            "searing crimson-red instead of cyan, harsh crimson glare cutting across his bearded cheek."
        ),
    },
    {
        "id": "ch4_p5_03",
        "page": "Ch4 P5",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": [],
        "prev_ref": "ch4_p5_01",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "First-person POV inside the dusty sunset-lit freight hall (Image 2) facing the towering motionless rust-red Depot "
            "Foreman machine: subtle crimson-red optical static streaks and dark ink vignette around the frame edges as the "
            "silent colossus stares unmoving down the corridor."
        ),
    },
    {
        "id": "ch4_p6_01",
        "page": "Ch4 P6",
        "aspect_ratio": "21:9",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip"],
        "prev_ref": "ch4_p4_02",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Quiet haunting twilight panel inside the ruined terminal doorway (Image 4): the bipedal yellow-ochre robot Pip "
            "from Image 3 tilting its head upward toward the shaken bearded man from Image 2, its single bright electric-cyan "
            "sensor lens casting soft blue light across his bearded face while amber dusk light glows behind them."
        ),
    },
    {
        "id": "ch4_p6_02",
        "page": "Ch4 P6",
        "aspect_ratio": "16:9",
        "style": "color",
        "bible_refs": ["char_hero", "char_pip"],
        "prev_ref": "ch4_p6_01",
        "scene": "i2_freight_hall",
        "prompt_body": (
            "Full-bleed atmospheric cliffhanger finale: deep inside the vast pitch-dark buried corporate freight vault behind "
            "the terminal (Image 4), rows of ancient dust-draped dormant industrial machines slowly ignite glowing amber and "
            "electric-cyan optics one by one in the shadows, all turned silently toward the warm sunset doorway where the tiny "
            "silhouettes of the bearded explorer (Image 2) and bipedal robot Pip (Image 3) stand."
        ),
    },
]


def load_fal_key() -> str:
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
    raise RuntimeError("FAL_KEY not found in .env")


def file_to_data_uri(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def submit_and_poll(endpoint: str, payload: dict, api_key: str, label: str, timeout_s: int = 240) -> dict:
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(f"{QUEUE_BASE}/{endpoint}", headers=headers, json=payload, timeout=60)
    if resp.status_code >= 400:
        raise RuntimeError(f"FAL submit {resp.status_code} ({endpoint}, {label}): {resp.text[:350]}")
    sub = resp.json()
    status_url = sub["status_url"]
    response_url = sub["response_url"]
    t0 = time.time()
    while True:
        if time.time() - t0 > timeout_s:
            raise TimeoutError(f"FAL job {label} ({endpoint}) timed out after {timeout_s}s")
        time.sleep(2.0)
        st = requests.get(status_url, headers=headers, timeout=30)
        if st.status_code >= 400:
            raise RuntimeError(f"FAL poll {st.status_code} ({label}): {st.text[:250]}")
        sj = st.json()
        state = sj.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"FAL job {label} failed: {sj}")
    res = requests.get(response_url, headers=headers, timeout=60)
    if res.status_code >= 400:
        raise RuntimeError(f"FAL result {res.status_code} ({label}): {res.text[:350]}")
    return res.json()


def download_jpeg(url: str, out_path: Path, label: str) -> int:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    data = r.content
    if len(data) < 20_000 or data[:2] != b"\xff\xd8":
        raise RuntimeError(f"Downloaded asset for {label} invalid/small ({len(data)} bytes)")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp.jpg")
    tmp.write_bytes(data)
    tmp.replace(out_path)
    return len(data)


def load_bible() -> dict[str, dict]:
    if not BIBLE_JSON.exists():
        return {}
    try:
        return json.loads(BIBLE_JSON.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_bible(data: dict[str, dict]) -> None:
    BIBLE_DIR.mkdir(parents=True, exist_ok=True)
    BIBLE_JSON.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def run_bible_stage(api_key: str, force: bool, only_set: set[str], workers: int) -> dict[str, dict]:
    bible = load_bible()
    lock = threading.Lock()

    def build_one(spec: dict) -> dict:
        bid = spec["id"]
        out_path = BIBLE_DIR / f"{bid}.jpg"
        if not force and bid in bible and bible[bid].get("fal_url") and out_path.exists() and out_path.stat().st_size > 20_000:
            print(f"[bible cached] {bid}", flush=True)
            return bible[bid]

        refs: list[str] = []
        for r in spec["refs"]:
            if r == "__LOCAL_HERO__":
                refs.append(file_to_data_uri(SEED_HERO_IMG))
            elif r == "__LOCAL_TESSA__":
                refs.append(file_to_data_uri(SEED_TESSA_IMG))
            else:
                refs.append(bible[r]["fal_url"])

        payload: dict = {
            "prompt": spec["prompt"],
            "aspect_ratio": spec["aspect_ratio"],
            "resolution": "1K",
            "num_images": 1,
            "output_format": "jpeg",
        }
        if refs:
            payload["image_urls"] = refs

        t0 = time.time()
        res = submit_and_poll(spec["endpoint"], payload, api_key, f"bible:{bid}")
        images = res.get("images") or []
        if not images or not images[0].get("url"):
            raise RuntimeError(f"Missing image url for bible:{bid}: {list(res.keys())}")
        fal_url = images[0]["url"]
        nbytes = download_jpeg(fal_url, out_path, f"bible:{bid}")
        entry = {
            "id": bid,
            "file": f"bible/{bid}.jpg",
            "endpoint": spec["endpoint"],
            "aspect_ratio": spec["aspect_ratio"],
            "width": images[0].get("width"),
            "height": images[0].get("height"),
            "fal_url": fal_url,
            "prompt": spec["prompt"],
        }
        with lock:
            bible[bid] = entry
            save_bible(bible)
        print(f"[bible ok] {bid:12s} {entry['width']}x{entry['height']} ({nbytes//1024} KB, {time.time()-t0:.1f}s)", flush=True)
        return entry

    # Dependency tiers: 1) style_bw, 2) style_color, 3) all 7 remaining bible sheets
    tiers = [
        [BIBLE_SPECS[0]],
        [BIBLE_SPECS[1]],
        BIBLE_SPECS[2:],
    ]
    for tier in tiers:
        targets = [s for s in tier if (not only_set or s["id"] in only_set)]
        if not targets:
            continue
        if len(targets) == 1:
            build_one(targets[0])
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(targets))) as pool:
                futs = [pool.submit(build_one, s) for s in targets]
                for f in concurrent.futures.as_completed(futs):
                    f.result()
    return bible


def load_manifest_map(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {p["id"]: p for p in data.get("panels", [])}
    except Exception:
        return {}


def save_manifest(path: Path, title: str, specs: list[dict], items: dict[str, dict]) -> None:
    ordered = [items[s["id"]] for s in specs if s["id"] in items]
    payload = {
        "title": title,
        "pipeline": PIPELINE_TAG,
        "model": EP_NB2_EDIT,
        "panel_count": len(specs),
        "panels": ordered,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_panel_prompt(spec: dict, has_prev_ref: bool, total_refs: int) -> str:
    if spec["style"] == "bw":
        style_rule = STYLE_BW_RULE
    elif spec["style"] == "spot_cyan":
        style_rule = style_spot_cyan_rule(spec["cyan_element"])
    else:
        style_rule = STYLE_COLOR_RULE

    continuity = (
        f" Match the exact lighting, architectural setting, and ink line weight of Image {total_refs}."
        if has_prev_ref
        else ""
    )
    return f"{spec['prompt_body']}{continuity} {style_rule} {NO_TEXT_TAIL}"


def run_panel_batch(
    issue_num: int,
    specs: list[dict],
    out_dir: Path,
    manifest_path: Path,
    title: str,
    bible: dict[str, dict],
    api_key: str,
    force: bool,
    only_set: set[str],
    workers: int,
) -> None:
    style_key = "style_bw" if issue_num == 1 else "style_color"
    if style_key not in bible:
        raise RuntimeError("Production Bible missing — run `--stage bible` first.")

    items = load_manifest_map(manifest_path)
    lock = threading.Lock()
    subdir = out_dir.name

    selected = [s for s in specs if (not only_set or s["id"] in only_set)]
    if not selected:
        return

    # Group selected panels by scene so prev_ref dependencies run sequentially per scene
    # while independent scenes run concurrently.
    scenes: dict[str, list[dict]] = {}
    for s in selected:
        scenes.setdefault(s["scene"], []).append(s)

    def process_panel(spec: dict) -> dict:
        pid = spec["id"]
        out_path = out_dir / f"{pid}.jpg"
        with lock:
            existing = items.get(pid)
        if (
            not force
            and existing
            and existing.get("pipeline") == PIPELINE_TAG
            and existing.get("fal_url")
            and out_path.exists()
            and out_path.stat().st_size > 20_000
        ):
            print(f"[cached] {pid}", flush=True)
            return existing

        image_urls = [bible[style_key]["fal_url"]]
        for bkey in spec["bible_refs"]:
            image_urls.append(bible[bkey]["fal_url"])

        has_prev = False
        prev_id = spec.get("prev_ref")
        if prev_id:
            with lock:
                prev_entry = items.get(prev_id)
            if prev_entry and prev_entry.get("pipeline") == PIPELINE_TAG and prev_entry.get("fal_url"):
                image_urls.append(prev_entry["fal_url"])
                has_prev = True

        prompt = build_panel_prompt(spec, has_prev, len(image_urls))
        payload = {
            "prompt": prompt,
            "image_urls": image_urls,
            "aspect_ratio": spec["aspect_ratio"],
            "resolution": "1K",
            "num_images": 1,
            "output_format": "jpeg",
        }

        t0 = time.time()
        res = submit_and_poll(EP_NB2_EDIT, payload, api_key, f"i{issue_num}:{pid}")
        images = res.get("images") or []
        if not images or not images[0].get("url"):
            raise RuntimeError(f"Missing image URL for {pid}: {list(res.keys())}")
        fal_url = images[0]["url"]
        nbytes = download_jpeg(fal_url, out_path, pid)
        entry = {
            "id": pid,
            "page": spec["page"],
            "file": f"{subdir}/{pid}.jpg",
            "aspect_ratio": spec["aspect_ratio"],
            "width": images[0].get("width"),
            "height": images[0].get("height"),
            "pipeline": PIPELINE_TAG,
            "model": EP_NB2_EDIT,
            "refs_count": len(image_urls),
            "prev_ref": prev_id if has_prev else None,
            "fal_url": fal_url,
            "prompt": prompt,
            "status": "generated",
        }
        with lock:
            items[pid] = entry
            save_manifest(manifest_path, title, specs, items)
        print(
            f"[ok] I{issue_num} {pid:11s} {entry['width']}x{entry['height']} "
            f"refs={len(image_urls)} ({nbytes//1024} KB, {time.time()-t0:.1f}s)",
            flush=True,
        )
        return entry

    def run_scene(scene_panels: list[dict]) -> None:
        for sp in scene_panels:
            process_panel(sp)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = [pool.submit(run_scene, grp) for grp in scenes.values()]
        for f in concurrent.futures.as_completed(futs):
            f.result()


def main() -> int:
    ap = argparse.ArgumentParser(description="Consistent multi-reference comic rebuild via fal.ai.")
    ap.add_argument("--stage", required=True, choices=("bible", "smoke", "issue1", "issue2", "all"))
    ap.add_argument("--workers", type=int, default=5, help="Concurrent scene workers.")
    ap.add_argument("--only", default="", help="Comma-separated IDs within the selected stage.")
    ap.add_argument("--force", action="store_true", help="Regenerate even if already built by nano-banana-v1.")
    args = ap.parse_args()

    api_key = load_fal_key()
    only_set = {s.strip() for s in args.only.split(",") if s.strip()}

    if args.stage == "bible":
        run_bible_stage(api_key, args.force, only_set, args.workers)
        print(f"Bible stage complete: {BIBLE_JSON}")
        return 0

    bible = load_bible()
    if len(bible) < len(BIBLE_SPECS):
        raise SystemExit(f"Bible incomplete ({len(bible)}/{len(BIBLE_SPECS)}). Run --stage bible first.")

    if args.stage == "smoke":
        smoke_i1 = {"ch2_p5_01", "ch2_p6_02"}
        smoke_i2 = {"ch4_p2_01", "ch4_p3_01"}
        run_panel_batch(
            1, ISSUE1_PANELS, PANELS_I1_DIR, MANIFEST_I1,
            "Ashfall — Issue #1: Signal in the Ash",
            bible, api_key, args.force, smoke_i1, workers=2,
        )
        run_panel_batch(
            2, ISSUE2_PANELS, PANELS_I2_DIR, MANIFEST_I2,
            "Ashfall — Issue #2: Beyond West Gate (Full Color)",
            bible, api_key, args.force, smoke_i2, workers=2,
        )
        print("Smoke stage complete (4 panels).")
        return 0

    if args.stage in ("issue1", "all"):
        run_panel_batch(
            1, ISSUE1_PANELS, PANELS_I1_DIR, MANIFEST_I1,
            "Ashfall — Issue #1: Signal in the Ash",
            bible, api_key, args.force, only_set if args.stage == "issue1" else set(), workers=args.workers,
        )

    if args.stage in ("issue2", "all"):
        run_panel_batch(
            2, ISSUE2_PANELS, PANELS_I2_DIR, MANIFEST_I2,
            "Ashfall — Issue #2: Beyond West Gate (Full Color)",
            bible, api_key, args.force, only_set if args.stage == "issue2" else set(), workers=args.workers,
        )

    print(f"Stage '{args.stage}' complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
