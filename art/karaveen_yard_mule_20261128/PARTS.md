# Yard Mule — construction brief, revision 1

Carl authorised a first Blender build on 28 November 2026. This is an isolated asset prototype; the district lead retains scene/build ownership. Repair/modification gameplay is the intended future use, not implemented by this asset pass.

## Reference and dimensions

Use vehicle 01 from `../karaveen_vehicle_concepts_20261128/karaveen-goods-transport-v1.png`; resolve hidden views with `refs/turnaround.png`. The written dimensions and joint axes win where generated views disagree. Preserve its compact open operator station, sloping nose, independent fat wheels, exposed machinery and rear cargo platform.

Metres. Blender Z up, X longitudinal, nose -X, operator's left -Y. Root at ground centre. Initial envelope target 3.4 m long,1.85 m wide,2.05 m high. Final measured envelope including tow eyes is3.588 ×1.836 ×2.116 m; no whole-model stretching was used. Wheelbase2.04 m; tyre outside diameter approximately .84 m. Four wheels at X ±1.02,Y ±.74,Z .43 at rest; kingpin axes at Y ±.69.

## Load path

Cargo deck and battery rails sit on two longitudinal box-section chassis rails with crossmembers. Upper/lower suspension arms attach to reinforced towers at those rails; an upright joins the outer pivots, carrying the hub motor and wheel. Coilover runs from the chassis tower to lower arm. Rollover cage lands on chassis-supported operator floor/outriggers. Body skin carries no suspension or cargo load.

## Modules

| ID | Assembly | Access/removal |
|---|---|---|
| chassis | Rails, crossmembers, skid, towing eyes, floor | Fixed datum; mounting points are retained |
| nose_service | Sloped sensor hood, lights, replaceable skin | Rear transverse hinge, lifts clear of front controller |
| controller | Inverter, fuse block, cooling core, sealed leads | Under hood; connectors precede removal |
| power_cassette | Rectangular removable pack, handle, end contacts | Slides rearward (+X); open guide tray remains |
| wheel_FL/FR/RL/RR | Replaceable tyre and rim | Along local axle; hub remains |
| upright_FL/FR/RL/RR | Hub motor, brake, steering upright | Front rotates about local Z; rear fixed |
| suspension_* | Upper/lower arms, pivots, coilover | All four corners independently coupled to arms, wheel, coil and telescoping damper |
| operator | Seat, controls, pedals, instruments, cage | Separate replaceable cushions, steering and service controls |
| cargo_bed | Deck, retaining rails, tie-downs | Socket-mounted; alternate deck/tank/tool bodies are future variants |
| tailgate | Rear loading rail and hinges | Transverse Y hinge; opens outward/down |
| cargo | Two cases and straps | Independent attachments; removable without damaging vehicle |

Build real panel thickness, visible fasteners and meaningful pivots. Repairs: mismatched front skin, external coolant bypass with fittings/clamps, reinforced cage joint, bolted chassis patch, one replacement rim, stitched seat cushion. No random spikes or nonfunctional greeble blanket.

Engineering departure from the generated sheet: the lateral battery drawer would meet the rear tyre and cage support. The model uses a rear-extracting cassette between the wheels, with longitudinal guides and a front stop. Its handle and contacts follow that removal axis.

## Mechanical review and export

Blender controls: steering, individual wheel rotation and suspension at all four corners, nose opening, tailgate opening and power-pack extraction. Full-vehicle driving physics, component fault simulation, inventory repair and persistence belong to a later Unity pass. Suspension motion is geometrically coupled to wishbones, coils and dampers, rather than only translating a wheel.

Check service opening/extraction sweeps against the relevant fixed structure, steering/tyre clearance and re-imported GLB node/animation/bounds. Record exclusions for designed joints and contact. Source objects stay separate; export may consolidate fixed pieces per module while preserving moving pivots, attachment nodes, material regions and component IDs. Compare actual model renders with the reference; record simplifications honestly.

## Provenance

AnyMachine pinned at `d5e8889eef0b33e0bbe62ddca6f713f94b154b68` in the existing Dawn vendor checkout. `source/anymachine_hs.py` is copied unmodified from `hardsurface/dugout_blender/props_hand/_common/hs.py`; its MIT notice is in `source/ANYMACHINE-LICENSE`. New vehicle geometry, controls and textures are this programme's work. Reference images use built-in imagegen. No fal or Meshy jobs have been purchased by this programme.
