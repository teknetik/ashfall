# Field Supply props overhaul (23 November 2026)

Carl's playtest note (23 Nov 2026): "Her [Tamsin's, Field Supply] shop items could use an overhaul in Blender, they are
basic geometry." Not yet accepted by Carl; not seen in the native player.

## What changed

The 5 Oct interior (`../field_supply_interior.py`) built the counter, cabinet, pack wall, magazine shelf, pack stand,
distribution board and all stock from plain boxes and cylinders. They are now modelled hero props in `fs_props.py`,
judged at the closest intended view (a customer at the counter, about 1 m away). Anchors, footprints and every record
value are unchanged (`COUNTER`, `CASE`, `CABINET`, `PACKWALL`, `SHELF`, `STAND`, the ten pack hooks, the lamps and
the 18 walk-in colliders), so routes, Tamsin's counter, NPC points and the packs on their hooks do not move.

| Item | Before | Now |
| --- | --- | --- |
| Counter | boxes, teal sheet, flat timber slab | welded 40 mm box-section frame, pressed teal panels with a swaged field and hex bolts, bare steel kick plates, four-board bevelled timber top with a steel angle nosing and screws, folded steel stock shelf on her side |
| Glazed case | four posts, one glass box | angle-iron frame, five inset panes, painted base with a NANO CELL label, felt tray, rubber cradles under each cell, brass lock |
| Nano cells | three stacked cylinders | turned gunmetal end caps (chamfers, knurled grip rings), smoked core behind four guard ribs, thin cyan status ring, brass ring contact and centre pin (LOD1: one six-sided turned profile) |
| Surge packs | box + cylinders | machined base plate, two cells in clamp bands, moulded regulator with fins and a cyan status window, rubber-gripped carry bail, NANO SURGE label |
| Medkits / trauma kits | box with a cross of boxes | moulded lid and tray shells (rounded), rubber gasket seam, raised lid panel with a printed cross (medkit) or TRAUMA plate, two steel draw latches, moulded handle posts and a gripped bar |
| Med/nano cabinet | thin boxes, two glass sheets | painted carcass with overhanging top, face frame with mullion and a MED · NANO stencilled fascia, two glazed doors in bevelled box-section frames, three knuckle hinges each, D-pulls, brass lock, KEEP LOCKED strip, folded shelves with lips, wall brackets; enamel plaque as a turned disc with a rolled rim and screws |
| Pack wall | flat uprights, rails, tube hooks | slotted C-channel uprights on anchored base plates, box-section rails with rubber end caps on bolted cleats, bent-rod hooks with ball tips on screwed plates, gusseted shelf brackets, screwed timber slats; stock as strapped canvas bundles (two with pack-name tags) and wound webbing rolls |
| Magazine shelf | boxes, flat slates | sloped steel cheeks, teal base cabinet with louvred doors and D-pulls, lipped ledges with a charging strip and a cyan dot per slate, rugged slates (moulded bezel, rubber corner bumpers, status LED), FIELD READS lightbox in a bevelled frame on brackets; the covers' UV mapping is the 5 Oct one, unchanged |
| Pack stand | round poles, hooks floating 4 cm off the legs | square timber legs with rubber feet, tie rails with bolts, ridge beam in welded steel caps, a steel hook bar on each face carrying the hooks (fixes the floating hooks) |
| Services | two boxes | distribution board: carcass, hinged ochre door with a pressed panel, three hinges, quarter-turn latch, louvres, cable glands, WARD GRID plate and hazard label; junction box with a screwed lid and gland |

Unchanged: walls, floor, ceiling, linings, conduit runs, lamps, Tamsin, the Meshy packs and everything the
FieldSupplyShopPass `install` step placed. Wear sits on edges and handles only: the fittings and stock parts export the
masonry kit's worn-arris channel, so Athen Hill/Masonry Lit grimes and chips the bevels; the FSP_* materials turn the
kit's pitting, battle damage and runoff off.

## Costs

| | LOD0 | LOD1 |
| --- | --- | --- |
| Field Supply model, 5 Oct | 115,445 | 22,190 |
| Field Supply model, now | 175,031 | 37,600 |
| of which InteriorFittings / InteriorSupplies / InteriorLabels | 22,202 / 51,448 / 44 | 9,626 / 11,720 / 44 |

The rest of the model is the same script re-run (exterior and room shell triangle counts identical; bevel vertex order
can differ between runs). LOD switch as before (`WardShopsPass.Lod0ScreenHeight`, then LOD1 to 1 %). Interior parts are
unshadowed on the interior light layer like the other interior renderers. Textures: one new 1024 × 1024 RGBA label
atlas (`Art/FieldSupply/Props/FSP_Labels.png`, BC7-class compressed, streamed, about 1.3 MB with mips); the FSP_*
materials reuse the hall's VH_Paint, VH_SheetSteel and VH_Linen sets, so no other texture memory. Frame cost not
measured (no player build, no native run in this pass). No Meshy credits.

## Files

- `fs_props.py`: the props (called by `../field_supply_interior.py`; `FS_PROPS=legacy` authors the 5 Oct fittings).
- `labels/make_labels.sh` → `labels/labels.png`, `labels/labels.json` (ImageMagick, Noto Sans from the hall district).
- `author_field_supply.py`: re-authors Field Supply alone into the Unity Models folder (source blend:
  `fieldsupply-source.blend` here, so the hall district's `shops-source.blend` is not overwritten).
  Run: `~/.local/state/ward-programme/blender.sh art/field_supply_20261005/props_20261123/author_field_supply.py`
- `check_props.py`: no-Blender check that every prop vertex lies inside a walk-in collider (+4 cm) or on the 5 Oct
  board / junction box footprints (they never had colliders). Result: OK, 0 vertices outside, both LODs.
- `review_props.py`, `review.sh GLB_DIR OUTDIR [views=..]`: Cycles review renders with the project's own texture sets
  at the Unity tiling, Unity colours (sRGB → linear), vertex tint and occlusion, edge grime from the arris channel,
  a white (0.8) and mid-grey (0.18) card in every view (values in `cards.json`: white 0.60–0.77, grey 0.31–0.54 on
  display, nothing clipped; in packwall_close the cards fall in a pack's shadow and in kit_macro outside the frame). Blender frames read the same way round as the game (the kit's U() reflection and Unity's
  left-handed frame cancel; checked against the 5 Oct magazine covers, whose orientation was verified in Unity).
  `noglass` views hide the glazing so the stock behind it can be judged (the preview glass is hazier than WS_ClearGlass).
- `before/`, `after/`: matched views at eye height (1.62 m above the floor): bay_in, counter, counter_close,
  case_close, cabinet, cabinet_close, cabinet_stock, shelf_close, packwall_close, stand_close, services_close, kit_macro.
- `previous/`: the 5 Oct `FieldSupply_LOD0/1.glb`, `field_supply.json` and the prefab text, with `sha256.txt`.
- Unity: `Editor/FieldSupplyPropsPass20261123.cs` (`materials`, `install`, `verify`, `rollback`), materials and atlas in
  `Art/FieldSupply/Props/`; `FieldSupplyShopPass.Models()` now also maps the FSP_* materials.

## Install and verify (23 Nov 2026, -nographics, `~/.local/state/ward-programme/playtest-fixes-b/pass.sh`)

`FieldSupplyPropsPass20261123 install,verify`: re-imports the two models and patches `Prefabs/WardShops/FieldSupply.prefab`
through `FieldSupplyShopPass.Models()` only (never its tamsin, packs or install steps: Tamsin's idle was changed the
same day by another pass). `Models()` keeps "later pass substitutions" by slot position, which on the first run put the
old FS_* stock materials back on 4 interior renderers; `install` now re-maps the interior renderers straight from the
model's slots and `verify` checks them. Result: verify ok (`unity/evidence/field-supply/20261123-props/verify.json`):
both new parts in LOD0 and LOD1 with interior settings, no missing or unmapped materials, record hooks/anchors/colliders
identical to the 5 Oct record, and FieldSupplyShopPass.Verify (walk paths porch → counter, shelf, pack wall, stand west;
Tamsin's talk ranges; screens on the atlas; 8+ packs on the hooks) ok. The scene file was not modified by these runs.
Unity's side effects put back afterwards (Resources/PerformanceTestRun*, SENTIS_ANALYTICS_ENABLED).

## Rollback

`FieldSupplyPropsPass20261123 --steps rollback` copies `previous/` back into the Models folder and re-runs the model
step and the interior re-map (the two new parts disappear with the re-import; the FSP_* materials stay, unused). Not
exercised. To author the 5 Oct fittings from source instead: `FS_PROPS=legacy` with `author_field_supply.py`.

## Open

- Not seen in the game: the materials' look under the room's lamps, the label atlas's alpha clip at distance, the
  Masonry Lit edge wear on the new bevels, and the LOD0 → LOD1 switch looking in from the street.
- The interior reflection probe was baked against the 5 Oct fittings (`FieldSupplyShopPass bake`, graphics); re-bake
  when a graphics job is allowed.
- Frame cost: +60k LOD0 / +15k LOD1 triangles in the shop, unshadowed; measure in the next batch A/B
  (`cam_nf_field_supply`, `cam_fs_*`).
- Her under-counter shelf stock sits under the worktop and is barely visible to a customer; the canvas bundles read as
  firm cases more than soft cloth.
