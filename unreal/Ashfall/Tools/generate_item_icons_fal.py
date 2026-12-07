"""Generate cohesive, AAA-quality inventory item icons via fal.ai and normalize for Ashfall UI.

Reads <repo>/unreal/Ashfall/Content/Ashfall/Data/Json/city_catalog.json (139 items)
plus the HUD `rifle-slot-icon` (140 total), generates 1024x1024 studio product renders via
`fal-ai/flux-pro/v1.1`, removes backgrounds cleanly via `fal-ai/birefnet/v2` (with fallback
to `fal-ai/bria/background/remove`), and normalizes each icon to a crisp, centered,
dark-UI-readable 256x256 RGBA PNG in unreal/Ashfall/SourceArt/UI/Items/Final/.

Reads FAL_KEY from <repo>/.env (never prints or logs the key).
Run via:
  uv run --offline --with pillow --with numpy python unreal/Ashfall/Tools/generate_item_icons_fal.py --pilot
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import sys
import time
from pathlib import Path

from fal_common import FalQuotaError, download_bytes as _download_bytes, http_json as _http_json, load_fal_key

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


REPO_ROOT = Path(__file__).resolve().parents[3]
CATALOG_PATH = REPO_ROOT / "unreal/Ashfall/Content/Ashfall/Data/Json/city_catalog.json"
OUT_ROOT = REPO_ROOT / "unreal/Ashfall/SourceArt/UI/Items"
RAW_DIR = OUT_ROOT / "RawFAL"
CUTOUT_DIR = OUT_ROOT / "CutoutFAL"
FINAL_DIR = OUT_ROOT / "Final"
MANIFEST_PATH = OUT_ROOT / "manifest.json"

QUEUE_BASE = "https://queue.fal.run"
FLUX_ENDPOINT = "fal-ai/flux-pro/v1.1"
BIREFNET_ENDPOINT = "fal-ai/birefnet/v2"
BRIA_ENDPOINT = "fal-ai/bria/background/remove"

PILOT_IDS = [
    "field_backpack",
    "field_toolkit",
    "field_vest",
    "targeting_implant_mk1",
    "water_flask",
    "medkit",
    "nano_cell",
    "scrap_pistol",
]

# Bespoke visual subject cues so every single one of the 140 items has an unmistakable
# silhouette and never looks like another item in the inventory grid.
ITEM_VISUALS: dict[str, str] = {
    "water_flask": "dented brushed stainless-steel and matte slate-blue tactical canteen water flask with knurled brass screw cap and short canvas loop strap, upright 3/4 view",
    "medkit": "compact rugged crimson-red hard-shell survival first-aid medkit box with bold crisp white cross emblem, metal latches, and carrying handle, 3/4 isometric view",
    "scrap_coil": "tangled circular bundle of oxidized heavy copper wire induction coil with dark charred insulation tape, 3/4 top-down angled view",
    "droid_servo_damaged": "salvaged cylindrical industrial robot joint servo motor with scorched steel casing, exposed copper stator windings, and cracked brass mounting flange",
    "scavenger_pistol_broken": "broken rusted frontier scrap energy pistol with cracked gunmetal receiver frame, exposed copper coil wiring, and taped walnut-brown grip, angled 35 degrees diagonally",
    "field_supply_crate": "sealed olive-drab molded polymer medical supply crate with stencil cross marking, heavy brass clasps, and reinforced corner ribs, 3/4 isometric view",
    "ration_water_can": "pair of cylindrical stamped olive-tin ration water cans bound together by a canvas strap, metallic pull-tabs on top, 3/4 view",
    "dock_manifest": "rugged industrial handheld cargo manifest data slate with chamfered dark steel bezel and faint amber-cyan tabular readout screen, 3/4 view",
    "karaveen_letter": "weathered cream parchment folded envelope letter sealed with a stamped crimson caravan wax seal and twine, 3/4 angled view",
    "scavenger_notes": "sand-scoured leather-bound pocket field notebook held shut by an elastic strap with a brass mechanical pencil tucked in the spine, 3/4 view",
    "freight_pump_seals": "neat stacked set of heavy black vulcanized rubber and brass O-ring industrial pump gaskets tied together with twine",
    "pip_contact_brush": "compact graphite electrical contact shoe block with copper spring-clip bracket and braided flexible copper wire tail",
    "pip_knee_spindle": "short precision-machined hardened steel mechanical axle spindle with two vivid bright cyan-blue painted identification rings around its shaft",
    "scrap_alloy": "stack of jagged salvaged brushed titanium-steel structural scrap metal plates and cut girder offcuts with scratched edges",
    "nanite_residue": "sealed thick glass lab vial half-filled with shimmering suspended silvery-cyan metallic nanite dust, brushed steel screw cap",
    "copper_filament": "small neat wooden-and-steel spool wound tightly with bright gleaming bare copper conductor wire",
    "micro_capacitor": "compact cylindrical high-voltage electronic micro-capacitor with ceramic body, copper end bands, and twin silver terminal prongs",
    "strap_webbing": "neatly coiled roll of heavy woven olive-tan canvas and nylon tactical webbing strap with matte steel friction buckle",
    "padded_liner": "thick diamond-quilted olive-grey ballistic shock-absorbing fabric vest liner panel with reinforced stitched seam binding",
    "rivet_stock": "open round stamped tin container brimming with bright steel rivets, hex nuts, and flat washers",
    "grip_stabilised_pistol": "ergonomic matte charcoal polymer and textured rubber tactical pistol grip attachment with brass mounting screws and recoil pad",
    "optic_lens_cracked": "brass-and-gunmetal circular targeting camera optic lens assembly with glowing cyan anti-reflective glass and a hairline crack at the rim",
    "actuator_intact": "precision heavy-duty hydraulic-electric robot joint actuator piston with polished chrome rod, dark grey anodized housing, and glowing cyan sensor ring",
    "lattice_shard": "faceted translucent crystalline quantum lattice shard glowing brightly from within in electric cyan-blue mounted in a raw dark alloy bracket",
    "reaper_blade": "vicious curved serrated scrap-steel mechanical claw blade with hydraulic knuckle hinge and worn hazard paint stripe, angled 35 degrees diagonally",
    "sentinel_optic": "armored brass-ringed military sentinel drone optical sensor turret eye with glowing warm amber-gold central glass lens",
    "foreman_control_core": "heavy octagonal industrial command processor core module with brushed gunmetal casing, gold contact pins, and glowing cyan status ring",
    "rifle_receiver": "stripped standalone machined matte gunmetal rifle upper receiver frame body without barrel and without buttstock, bolted ejection port and Picatinny rail top, 3/4 isometric studio view",
    "alloy_plate": "clean rectangular beveled aerospace grey refined steel armor plate with countersunk corner rivet holes and subtle machined sheen",
    "mule_stator_core": "heavy slotted dark-iron circular electric motor stator ring core with machined internal teeth and mounting lugs",
    "wound_coil": "neatly hand-wound toroidal copper electromagnetic induction coil mounted on a dark ceramic bobbin with twin lead wires",
    "charge_cell_core": "twin micro-capacitors and copper coil potted inside translucent cyan-tinted nanite resin block with heavy brass battery terminals",
    "barrel_bored_alloy": "precision-machined fluted gunmetal alloy rifle barrel with threaded muzzle brake and brass gas collar, angled 35 degrees diagonally",
    "cell_salvaged_capacitor": "oversized ruggedized cylindrical energy magazine cell with dark steel ribs, copper cooling fins, and bright glowing cyan charge bar",
    "grip_gyro_braced": "advanced ergonomic tactical pistol grip with integrated miniature brass gyroscope stabilizer ring and glowing cyan status LED",
    "barrel_lattice_focused": "high-tech precision rifle barrel fitted with glowing cyan crystalline lattice focusing collar and vented dark titanium shroud, angled 35 degrees",
    "cell_overclocked": "dual-chamber high-output energy cell battery pack bridged by a glowing electric-cyan lattice shard and copper busbars",
    "scrap_pistol": "rugged frontier post-apocalyptic semi-auto scrap energy pistol with weathered gunmetal slide, brass coil vents, glowing cyan power cell window, and worn leather grip, angled 35 degrees",
    "field_rifle": "tactical modular sci-fi frontier carbine rifle with olive-grey polymer stock, long fluted barrel, compact optic sight, and glowing cyan energy mag, angled 35 degrees",
    "rifle-slot-icon": "clean horizontal side-profile tactical sci-fi frontier carbine rifle with olive-grey stock, fluted barrel, and cyan power cell, angled slightly diagonally for HUD weapon slot",
    "field_vest": "rugged tan canvas and olive tactical chest plate carrier vest with a bolted salvaged steel front chest plate and shoulder buckles, standalone hollow torso armor",
    "warden_plate_carrier": "heavy olive-drab and charcoal Warden military tactical plate carrier armor vest with modular MOLLE pouches, ceramic chest plate, and cyan ID strip, standalone hollow vest",
    "field_boots": "pair of rugged weathered olive-brown leather and riveted steel toe-cap tactical combat boots with heavy lugged soles, standing side-by-side at 3/4 angle",
    "targeting_implant_mk1": "sleek compact cybernetic neural targeting brain implant chip with brushed titanium housing, gold micro-pins, and subtle glowing cyan optical trace",
    "optic_suite_mk1": "military cybernetic ocular visor monocle optical sensor suite with matte black frame, brass micro-adjuster, and glowing cyan HUD lens",
    "targeting_implant_mk2": "advanced dual-layer cybernetic neural targeting processor implant with gold-plated circuit bus, dark ceramic armor shell, and bright cyan holographic emitter",
    "myofibre_implant": "braided synthetic carbon-nanotube artificial muscle myofibre bundle implant with titanium tendon clamps at both ends and subtle cyan bio-filament glow",
    "field_backpack": "rugged olive-tan weathered canvas tactical survival backpack with twin front cargo pockets, brass buckles, and external compression straps, 3/4 view",
    "rifle_precision_barrel": "extra-long heavy match-grade fluted gunmetal sniper rifle barrel with cylindrical suppressor-style compensator, angled 35 degrees diagonally",
    "field_toolkit": "open rolled dark tan waxed-canvas mechanic toolkit wrap displaying steel wrenches, vernier calipers, screwdrivers, and brass pressure gauge, 3/4 view",
    "aug_cognition": "miniature white-and-gunmetal ceramic neural cognition relay microchip module with gold edge contacts and glowing cyan core line",
    "aug_sighting": "tiny precision optical targeting co-processor cube with multi-coated cyan glass prism window and micro-connector pins",
    "aug_reflex": "sleek beveled matte-black low-latency neural reflex buffer chip with copper heatspreader fins and bright cyan indicator stripe",
    "aug_capacitor": "miniature sealed cylindrical reserve nanocell battery capsule with titanium caps and glowing cyan charge ring",
    "aug_recovery": "compact ribbed metallic metabolic recovery regulator cylinder with emerald-cyan bio-filter window and brass micro-valve",
    "aug_loadbearing": "heavy-duty titanium and brass cybernetic mechanical joint coupler bracket with hydraulic shock collar",
    "armour_extra_plate": "hexagonal-cut dark charcoal ballistic ceramic-faced chest armor trauma plate with beveled edges and subtle stencil line",
    "armour_impact_liner": "layered tan-and-black honeycomb impact-absorbing gel foam armor insert pad with beveled trim",
    "armour_thermal_liner": "folded metallic silver-gold reflective aluminized thermal foil armor liner sheet with quilted stitch grid",
    "armour_leg_motor": "pair of compact powered exoskeleton leg-rail electric drive motors with dark steel housings and orange-copper wiring leads",
    "armour_ankle_stabiliser": "spring-damped steel-and-brass mechanical ankle stabilizer strut brace with twin helical coil springs",
    "armour_grip_damper": "padded black-and-tan vibration-damping tactical palm insert pad with rubberized hexagonal grip texture",
    "field_helmet": "weathered open-face frontier patrol steel combat helmet beaten from olive-grey painted armor plate with riveted brow rim and leather chin strap, 3/4 view",
    "field_armguards": "pair of curved salvaged steel forearm bracer arm guards with weathered hazard stripe and twin leather buckle straps",
    "field_gloves": "pair of rugged tan-and-black fingerless leather tactical work gloves with reinforced padded knuckles and velcro wrist straps",
    "field_leggings": "pair of rugged tactical armored shin guards and riveted steel knee-cap plates with faded amber hazard stripes and canvas straps",
    "cardiac_implant": "biomedical cybernetic cardiac regulator pump module with titanium housing, dual braided fluid ports, and pulsing cyan LED strip",
    "stride_implant": "cybernetic lower-limb locomotion interface module with articulated titanium sensor strip and glowing cyan calibration dots",
    "dermal_implant": "flexible hexagonal woven metallic titanium subdermal protective armor mesh sheet curled slightly at the corner",
    "canvas_rucksack": "tall heavy Karaveen khaki-canvas survival rucksack with sewn-in frame, leather drawstring flap, and twin side pockets, 3/4 view",
    "frame_pack": "expedition external-frame pack with welded aluminum-steel tube frame, olive canvas bag, and thick padded hip belt, 3/4 view",
    "porter_carrier": "heavy industrial dark-steel and yellow-accented alloy load-carrier backpack frame with quick-release harness and cargo straps, 3/4 view",
    "courier_cargo_rig": "sleek high-tech nanoweave courier cargo pack over a matte charcoal articulated servo spine with glowing cyan load-balancer indicators, 3/4 view",
    "pack_side_pouches": "matching pair of olive-tan stitched cordura MOLLE side utility pouches with buckled top flaps",
    "pack_hip_belt": "wide thickly quilted olive-grey tactical load-bearing hip belt with heavy steel quick-release center buckle and mounting bolts",
    "pack_nanoweave_pouch": "sleek dark slate-grey pleated nanoweave smart-fabric expansion pouch with subtle cyan honeycomb weave seam",
    "pack_servo_lifter": "pair of compact salvaged mechanical shoulder-harness servo lift actuators linked by braided steel cables",
    "trauma_kit": "advanced rugged charcoal-and-red trauma medical case slightly open showing a haemostatic foam canister, nanite suture gun, and pressure bandage",
    "nano_cell": "compact rugged cylindrical brass-and-steel tier-one nanite energy canister with ribbed grip and bright glowing electric-cyan liquid-light core window",
    "nano_surge_pack": "twin cylindrical glowing cyan nanite energy cartridges strapped together in a copper-and-steel regulator shunt frame",
    "mag_packcraft_12": "weathered glossy printed magazine titled gear stitching guide with technical backpack diagram on cover, 3/4 angled view",
    "mag_karaveen_freight_3": "worn canvas-spined caravan outfitter field manual journal with stitched cargo harness blueprint illustration on cover, 3/4 view",
    "mag_nanoweave_monthly": "sleek futuristic engineering tech periodical booklet with cyan smart-fabric honeycomb mesh cover art, 3/4 angled view",
    "mag_ward_armourer": "rugged olive-covered tactical armourer's digest manual showing ceramic plate carrier diagram on cover, 3/4 angled view",
    "salvaged_chest_plate": "curved salvaged matte gunmetal steel ballistic torso plate with subtle scratch marks and bolted mounting tabs",
    "chest_rig_harness": "heavy olive-tan canvas tactical chest rig shoulder harness with brass D-rings and stitched load straps",
    "ceramic_ballistic_plate": "modern multi-curve matte black SAPI ceramic ballistic armor plate with reinforced edge tape and impact grid",
    "nanoweave_backing": "thick layered slate-blue aramid-and-nanoweave spall liner pad with woven metallic carbon sheen",
    "rig_harness_frame": "precision-machined titanium quick-release plate-carrier shoulder yoke clasp frame with glowing cyan locking latch",
    "tread_strut": "compact heavy-duty steel coil-over spring shock-absorbing heel strut assembly for combat boots",
    "reinforced_sole": "heavy lugged black rubber and riveted steel armored combat boot replacement sole plate, angled 3/4 view",
    "armoured_shell_casing": "thick contoured olive-grey salvaged machine armor housing dome shell with bolted seam flange",
    "optic_visor_lens": "curved polarized dark amber-cyan anti-glare ballistic helmet visor lens shield with mounting clips",
    "berms_relay_key": "sleek encrypted titanium cryptographic hardware relay key fob with brushed gold contacts and glowing cyan Lattice emblem",
    "med_dressing": "compact vacuum-sealed sterile white-and-olive field gauze bandage packet with medical red cross strip",
    "med_biogel": "rugged medical clear-glass ampoule syringe cartridge filled with luminous turquoise-cyan antiseptic biogel and steel cap",
    "med_nanosuture": "precision stainless-steel medical nano-suture injector cartridge with glowing bright cyan laser-tip chamber",
    "field_bandage": "neat rolled tan-and-white elastic pressure cloth bandage wrap fastened with brass clips",
    "propellant_tin": "small rectangular stamped olive-green vintage metal powder tin with brass screw lid and subtle hazard diamond",
    "hardened_slug_core": "cluster of gleaming machined tungsten-steel armor-piercing penetrator dart rods stacked neatly",
    "capacitor_filament": "neat small coil bundle of bright silver-and-copper high-discharge electrical wire leads with ceramic insulator beads",
    "ammo_rifle_standard": "neat row of five brass-cased copper-jacketed rifle ballistic cartridges standing upright, 3/4 view",
    "ammo_rifle_ap": "five sleek matte-black steel-cased armor-piercing rifle rounds with gleaming tungsten-silver pointed tips",
    "ammo_rifle_emp": "five futuristic brass-and-slate rifle shock cartridges with glowing cyan-blue capacitor rings around the necks",
    "nano_dormant_matrix": "square translucent silicon-and-alloy quantum fabrication wafer microchip glowing softly with dormant cyan lattice grid",
    "nano_resonator_shard": "sharp elongated glowing violet-cyan crystalline pylon resonator splinter encased in a tiny brass stabilizer cage",
    "nano_targeting_core": "solid physical octagonal gunmetal processor core cube with brass cooling fins and recessed glowing cyan glass lens in the center, no wireframe lines, no bounding box, 3/4 isometric view",
    "webbing_belt": "rugged olive-tan stitched heavy tactical webbing utility belt with matte steel buckle, holster loop, and side pouch loops, 3/4 circular view",
    "belt_holster": "molded dark olive-brown leather-and-polymer drop-loop pistol belt holster with retention snap strap, 3/4 view",
    "belt_med_pouch": "compact tan canvas belt-mounted medical pouch with small red cross tab and snap-flap closure, 3/4 view",
    "belt_cell_pouch": "snug cylindrical olive cordura belt pouch sized for an energy cell with velcro top strap and brass grommet",
    "rifle_sling": "olive-drab two-point nylon tactical rifle sling strap coiled neatly with matte steel QD swivels at each end",
    "molle_ifak_pouch": "square olive-drab Warden MOLLE individual first-aid pouch with crimson pull-tab tear-away handle and PALS webbing straps",
    "molle_mag_pouch": "double side-by-side olive tactical MOLLE magazine pouch with elastic retention bungee cords",
    "molle_utility_pouch": "medium rectangular olive-tan general-purpose MOLLE zippered utility pouch with front webbing loops",
    "pack_rifle_scabbard": "long rigid olive cordura and polymer backpack-mounted tactical rifle scabbard sleeve with compression buckles, angled 35 degrees",
    "warden_patrol_pack": "sleek medium olive-charcoal Warden military cordura patrol backpack with light external frame and twin compression straps, 3/4 view",
    "warden_assault_ruck": "large heavy-duty dark olive Warden long-range tactical assault rucksack covered in MOLLE webbing, top lid pocket, and rolled pad, 3/4 view",
    "raw_servo_cluster": "heat-warped blackened fused lump of three scorched industrial robot servos and melted copper coils",
    "raw_slag_billet": "rough heavy dark-iron cast metal alloy billet ingot encrusted with crusty orange-brown furnace fire slag",
    "raw_cable_bundle": "thick twisted bundle of heat-darkened bare heavy-gauge copper trunk power cable with charred stripped ends",
    "raw_nanite_crust": "jagged dark mineral rock chunk crusted with glowing turquoise-cyan crystalline nanite bloom veins",
    "raw_refractory_tile": "thick beveled off-white-and-tan scorched industrial ceramic furnace lining refractory brick tile",
    "raw_fab_core": "heavy sealed octagonal titanium nanofabrication core canister with dust-caked latches and faint cyan seam glow",
    "torr_holed_plate": "thick dark steel armor plate scarred with one clean round bullet entry hole punched right through the center",
    "clay_water_jug": "traditional rounded terracotta clay caravan water jug with cork-and-wood stopper wrapped in damp woven hemp cord netting",
    "date_well_dates": "small rustic tied linen cloth pouch open at the top revealing glossy rich dark-brown dried dates",
    "karaveen_flatbread": "two warm golden-brown blistered round caravan flatbreads folded in crisp waxed butcher paper",
    "trail_ration": "compact rectangular pressed brick of golden grain, dried fruit, and seeds wrapped in folded waxed cloth and tied with twine",
    "lattice_neural_link": "weathered brass-and-bakelite Karaveen baseline neural link collar-chip interface with short braided wire leads and faint cyan LED",
    "lattice_ocular_display": "salvaged asymmetric matte-steel ocular heads-up display eyepiece attachment with small glowing cyan prism glass",
    "lattice_wrist_processor": "rugged salvaged wrist-mounted Lattice computer processor unit with dark steel strap lugs and tiny glowing cyan readout bar",
    "lattice_buffer": "sleek dark-alloy neural memory buffer expansion cartridge with twin gold edge connectors and glowing cyan bar",
    "lattice_accelerator": "finned copper-and-slate processor accelerator module with miniature optical fiber loop glowing bright cyan",
    "lattice_regulator": "precision cylindrical nano-charge power regulator module with ceramic insulator rings and glowing cyan flow ring",
    "lattice_amplifier": "compact directional Lattice signal amplifier module with short stubby brass whip antenna and glowing cyan indicator",
    "cartography_chip_mk1": "rugged slate-blue electronic cartography data chip card with etched contour lines and glowing cyan corner notch",
    "tactical_sensor_chip_mk2": "military matte-black tactical sensor Mk II program chip with gold micro-pins and glowing cyan radar ring icon",
    "field_scan_chip": "compact olive-and-steel field scan ping program chip module with glowing cyan pulse emitter dome",
    "nano_repair_chip": "silver-and-gunmetal nano repair program chip cartridge with glowing turquoise-cyan micro-grid core",
}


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
            raise TimeoutError(f"FAL job {job_label} ({endpoint}) timed out after {timeout_s}s")
        time.sleep(2.5)
        st_json = _http_json("GET", status_url, headers, timeout=30)
        state = st_json.get("status", "")
        if state == "COMPLETED":
            break
        if state in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"FAL job {job_label} ({endpoint}) failed: {st_json}")
    return _http_json("GET", response_url, headers, timeout=60)


def build_prompt(item: dict) -> str:
    iid = item["id"]
    name = item["name"]
    desc = item.get("description", "")
    rarity = item.get("rarity", "Common")
    visual = ITEM_VISUALS.get(iid) or f"{name}: {desc}"

    if rarity == "Rare":
        rarity_cue = "rare high-grade hardware with crisp glowing electric cyan-blue lattice or nanite core accents and precision machined trim"
    elif rarity == "Uncommon":
        rarity_cue = "uncommon Warden or Karaveen field-issued gear with clean stenciled markings, brass fittings, or subtle cyan indicator accents"
    else:
        rarity_cue = "rugged frontier survival hardware with weathered scratched metal, worn canvas or leather, and subtle metallic edge highlights"

    return (
        f"AAA sci-fi post-apocalyptic survival game inventory icon of a single standalone {visual}. "
        f"{rarity_cue}. "
        "Centered 3/4 isometric studio product photography shot, entire object cleanly framed inside the square with generous margin on all four sides, "
        "crisp 3-point studio lighting with a warm key light and a bright cool cyan-white rim light tracing the outer silhouette edges so dark surfaces read clearly. "
        "Isolated on a completely flat, solid uniform medium-grey studio background (#808080) with zero gradient, zero vignette, zero floor plane, zero cast shadow, "
        "no hands, no human body, no mannequin, no pedestal, no text, no watermark, no UI frames."
    )


def alpha_coverage_fraction(img: Image.Image) -> float:
    rgba = np.asarray(img.convert("RGBA"))
    alpha = rgba[:, :, 3]
    return float(np.mean(alpha > 20))


def normalize_icon(cutout_path: Path, final_path: Path, size: int = 256, margin: int = 16) -> dict:
    img = Image.open(cutout_path).convert("RGBA")
    arr = np.asarray(img, dtype=np.float32)

    # 1. Remove faint background alpha haze
    a = arr[:, :, 3]
    arr[a < 12.0, 3] = 0.0
    a = arr[:, :, 3]

    # 2. Defringe semi-transparent boundary pixels against #808080 studio grey
    edge_mask = (a >= 12.0) & (a < 220.0)
    if np.any(edge_mask):
        alpha_f = a[edge_mask] / 255.0
        rgb_e = arr[:, :, :3][edge_mask]
        # Recover foreground color: fg = (obs - (1 - alpha)*128) / alpha, blended softly
        recovered = (rgb_e - (1.0 - alpha_f)[:, None] * 128.0) / np.maximum(alpha_f[:, None], 0.25)
        recovered = np.clip(recovered, 0.0, 255.0)
        blend = 0.65
        arr[:, :, :3][edge_mask] = rgb_e * (1.0 - blend) + recovered * blend

    # 3. Tight bounding box crop on alpha > 20
    ys, xs = np.where(arr[:, :, 3] > 20.0)
    if len(xs) == 0 or len(ys) == 0:
        raise RuntimeError(f"Cutout {cutout_path.name} has empty alpha mask")
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1

    cropped = Image.fromarray(np.clip(arr[y0:y1, x0:x1], 0, 255).astype(np.uint8), mode="RGBA")
    cw, ch = cropped.size
    target_box = size - 2 * margin
    scale = min(target_box / max(1, cw), target_box / max(1, ch))
    nw = max(1, round(cw * scale))
    nh = max(1, round(ch * scale))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas.paste(resized, (ox, oy), resized)

    # 4. Dark-UI readability check: lift very dark silhouettes gently so they pop on #081820
    out_arr = np.asarray(canvas, dtype=np.float32)
    oa = out_arr[:, :, 3]
    fg = oa > 32.0
    mean_lum = 128.0
    lifted = False
    if np.any(fg):
        rgb = out_arr[:, :, :3]
        lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        w = oa[fg]
        mean_lum = float(np.sum(lum[fg] * w) / np.sum(w))
        if mean_lum < 62.0:
            lifted = True
            norm_rgb = np.clip(rgb / 255.0, 0.0, 1.0)
            gamma_rgb = np.power(norm_rgb, 0.84)
            # Subtle S-contrast around midpoint 0.35
            contrasted = np.clip((gamma_rgb - 0.35) * 1.10 + 0.38, 0.0, 1.0)
            out_arr[:, :, :3] = contrasted * 255.0

    final_img = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGBA")

    # 5. Subtle unsharp mask on RGB only (keep alpha edge clean)
    r, g, b, al = final_img.split()
    rgb_img = Image.merge("RGB", (r, g, b)).filter(ImageFilter.UnsharpMask(radius=0.8, percent=45, threshold=3))
    r2, g2, b2 = rgb_img.split()
    final_img = Image.merge("RGBA", (r2, g2, b2, al))

    final_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(final_path, format="PNG")
    return {
        "bbox": [x0, y0, x1, y1],
        "final_size": [nw, nh],
        "mean_lum": round(mean_lum, 1),
        "lum_lifted": lifted,
    }


def process_one(entry: dict, api_key: str, force: bool, reprocess_only: bool) -> dict:
    iid = entry["id"]
    icon_cls = entry["icon"]
    asset_name = "T_" + icon_cls.replace("-", "_")
    raw_path = RAW_DIR / f"{asset_name}.png"
    cutout_path = CUTOUT_DIR / f"{asset_name}.png"
    final_path = FINAL_DIR / f"{asset_name}.png"

    t0 = time.time()
    if reprocess_only:
        if not cutout_path.exists():
            raise RuntimeError(f"Missing cutout for --reprocess-only: {cutout_path}")
        norm_meta = normalize_icon(cutout_path, final_path)
        return {"id": iid, "icon": icon_cls, "asset": asset_name, "status": "reprocessed", **norm_meta}

    if not force and final_path.exists() and final_path.stat().st_size > 1024 and cutout_path.exists() and raw_path.exists():
        return {"id": iid, "icon": icon_cls, "asset": asset_name, "status": "cached"}

    prompt = build_prompt(entry)

    # Stage 1: Generate 1024x1024 image (reuse cached RawFAL unless --force)
    gen_url = None
    if force or not raw_path.exists() or raw_path.stat().st_size <= 1024:
        flux_payload = {
            "prompt": prompt,
            "image_size": "square_hd",
            "output_format": "png",
            "safety_tolerance": "5",
        }
        res = submit_and_poll(FLUX_ENDPOINT, flux_payload, api_key, f"{iid}:flux")
        images = res.get("images") or []
        if not images or not images[0].get("url"):
            raise RuntimeError(f"Flux returned no image URL for {iid}: {res.keys()}")
        gen_url = images[0]["url"]
        raw_bytes = _download_bytes(gen_url)
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw_bytes)
        print(f"[flux] {iid} -> {asset_name} ({len(raw_bytes) // 1024} KB)")

    # Stage 2: Background removal via birefnet/v2 (fallback to bria/background/remove)
    if force or not cutout_path.exists() or cutout_path.stat().st_size <= 1024:
        if gen_url is None:
            import base64
            b64 = base64.b64encode(raw_path.read_bytes()).decode("ascii")
            img_input = f"data:image/png;base64,{b64}"
        else:
            img_input = gen_url

        bg_method = "birefnet/v2"
        need_fallback = False
        try:
            rm_res = submit_and_poll(
                BIREFNET_ENDPOINT,
                {
                    "image_url": img_input,
                    "model": "General Use (Heavy)",
                    "operating_resolution": "1024x1024",
                    "output_format": "png",
                },
                api_key,
                f"{iid}:birefnet",
            )
            rm_url = (rm_res.get("image") or {}).get("url")
            if not rm_url:
                need_fallback = True
            else:
                cutout_bytes = _download_bytes(rm_url)
                cutout_path.parent.mkdir(parents=True, exist_ok=True)
                cutout_path.write_bytes(cutout_bytes)
                cov = alpha_coverage_fraction(Image.open(cutout_path))
                if cov < 0.04 or cov > 0.92:
                    print(f"[warn] {iid}: birefnet alpha coverage {cov:.2%}, retrying bria")
                    need_fallback = True
        except FalQuotaError:
            raise
        except Exception as exc:
            print(f"[warn] {iid}: birefnet failed ({exc}), retrying bria")
            need_fallback = True

        if need_fallback:
            bg_method = "bria/background/remove"
            rm_res = submit_and_poll(
                BRIA_ENDPOINT,
                {"image_url": img_input},
                api_key,
                f"{iid}:bria",
            )
            rm_url = (rm_res.get("image") or {}).get("url")
            if not rm_url:
                raise RuntimeError(f"Bria returned no image URL for {iid}")
            cutout_bytes = _download_bytes(rm_url)
            cutout_path.parent.mkdir(parents=True, exist_ok=True)
            cutout_path.write_bytes(cutout_bytes)
            cov = alpha_coverage_fraction(Image.open(cutout_path))
            if cov < 0.02 or cov > 0.95:
                raise RuntimeError(f"Both bg removers produced suspect coverage ({cov:.2%}) for {iid}")
    else:
        bg_method = "cached"

    # Stage 3: Normalize to 256x256 dark-UI-ready RGBA PNG
    norm_meta = normalize_icon(cutout_path, final_path)
    elapsed = round(time.time() - t0, 1)
    print(f"[done] {iid} -> {asset_name}.png ({bg_method}, lum={norm_meta['mean_lum']}, {elapsed}s)")
    return {
        "id": iid,
        "icon": icon_cls,
        "asset": asset_name,
        "status": "ok",
        "bg_method": bg_method,
        "elapsed_s": elapsed,
        **norm_meta,
    }


def render_contact_sheets(entries: list[dict], out_prefix: Path, cols: int = 5, rows: int = 6) -> list[Path]:
    """Composite Final/*.png onto dark #091922 Ashfall inventory cells for visual inspection."""
    existing = [e for e in entries if (FINAL_DIR / f"T_{e['icon'].replace('-', '_')}.png").exists()]
    if not existing:
        raise RuntimeError(f"No final PNGs found in {FINAL_DIR}")

    per_sheet = cols * rows
    cell_w, cell_h = 164, 152
    pad = 12
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = rows * cell_h + (rows + 1) * pad

    font = ImageFont.load_default()
    sheets = []
    out_prefix.parent.mkdir(parents=True, exist_ok=True)

    num_sheets = math.ceil(len(existing) / per_sheet)
    for s_idx in range(num_sheets):
        chunk = existing[s_idx * per_sheet : (s_idx + 1) * per_sheet]
        sheet = Image.new("RGBA", (sheet_w, sheet_h), (6, 16, 22, 255))
        draw = ImageDraw.Draw(sheet)

        for idx, entry in enumerate(chunk):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (cell_w + pad)
            y0 = pad + r * (cell_h + pad)
            # Ashfall cell background #091922 and cyan border #1c5f70
            draw.rectangle([x0, y0, x0 + cell_w, y0 + 116], fill=(9, 25, 34, 255), outline=(28, 95, 112, 255), width=2)

            asset_name = "T_" + entry["icon"].replace("-", "_")
            icon_img = Image.open(FINAL_DIR / f"{asset_name}.png").convert("RGBA")
            thumb = icon_img.resize((104, 104), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x0 + (cell_w - 104) // 2, y0 + 6), thumb)

            label = entry["id"]
            if len(label) > 22:
                label = label[:20] + ".."
            draw.text((x0 + 4, y0 + 121), label, fill=(210, 235, 242, 255), font=font)
            sub = entry.get("rarity", "")
            col = (242, 180, 68, 255) if sub == "Rare" else ((125, 235, 190, 255) if sub == "Uncommon" else (140, 170, 180, 255))
            draw.text((x0 + 4, y0 + 135), f"{sub} | {asset_name[2:20]}", fill=col, font=font)

        if num_sheets == 1 and out_prefix.suffix.lower() == ".png":
            out_path = out_prefix
        else:
            stem = out_prefix.stem if out_prefix.suffix.lower() == ".png" else out_prefix.name
            out_path = out_prefix.parent / f"{stem}_{s_idx + 1:02d}.png"
        sheet.convert("RGB").save(out_path, format="PNG")
        sheets.append(out_path)
        print(f"[sheet] wrote {out_path} ({len(chunk)} icons)")
    return sheets


def load_entries() -> list[dict]:
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    entries = list(cat["items"])
    # Append the 140th icon: rifle-slot-icon used by HUD hotbar / weapon indicator
    entries.append(
        {
            "id": "rifle_slot",
            "name": "Field Rifle (HUD Slot)",
            "description": "Side/diagonal HUD weapon slot silhouette of the Warden Field Rifle.",
            "rarity": "Uncommon",
            "icon": "rifle-slot-icon",
        }
    )
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Ashfall item icons via fal.ai.")
    parser.add_argument("--pilot", action="store_true", help="Generate only the 8-icon pilot batch.")
    parser.add_argument("--only", nargs="*", default=None, help="Filter to specific item IDs or icon classes.")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent fal.ai workers.")
    parser.add_argument("--force", action="store_true", help="Regenerate even if cached PNGs exist.")
    parser.add_argument("--reprocess-only", action="store_true", help="Re-run local normalization on CutoutFAL/*.png.")
    parser.add_argument("--contact-sheet", type=Path, default=None, help="Render contact sheet(s) to this path prefix and exit if --sheet-only.")
    parser.add_argument("--sheet-only", action="store_true", help="Only build contact sheet(s) from Final/*.png without generating.")
    args = parser.parse_args()

    entries = load_entries()
    if args.pilot:
        pilot_set = set(PILOT_IDS)
        entries = [e for e in entries if e["id"] in pilot_set]
    elif args.only:
        only_set = set(args.only)
        entries = [e for e in entries if e["id"] in only_set or e["icon"] in only_set]

    if not entries:
        print("No matching items found.", file=sys.stderr)
        sys.exit(2)

    if args.sheet_only:
        target = args.contact_sheet or (OUT_ROOT / "contact_sheet")
        render_contact_sheets(entries, target)
        return

    api_key = "" if args.reprocess_only else load_fal_key(REPO_ROOT)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CUTOUT_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    quota_err = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(process_one, e, api_key, args.force, args.reprocess_only): e["id"]
            for e in entries
        }
        for fut in concurrent.futures.as_completed(futs):
            iid = futs[fut]
            try:
                results.append(fut.result())
            except FalQuotaError as qe:
                print(f"[QUOTA ERROR] {qe}", file=sys.stderr)
                quota_err = str(qe)
            except Exception as exc:
                print(f"[ERROR] {iid}: {exc}", file=sys.stderr)
                results.append({"id": iid, "status": "error", "error": str(exc)})

    results.sort(key=lambda r: r.get("id", ""))
    MANIFEST_PATH.write_text(
        json.dumps(
            {
                "count": len(results),
                "ok": sum(1 for r in results if r.get("status") != "error"),
                "errors": [r for r in results if r.get("status") == "error"],
                "results": results,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    if args.contact_sheet:
        render_contact_sheets(entries, args.contact_sheet)

    if quota_err:
        sys.exit(42)
    if any(r.get("status") == "error" for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
