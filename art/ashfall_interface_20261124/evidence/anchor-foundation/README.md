# Anchor foundation in the game (24 Nov 2026)

The Anchor rig (`../../anchor/README.md`) brought up in a development player, checked with real input and tuned against
concept 1. Player: `unity/AthenHill/Builds/LinuxDevelopment` from build `af6` (17:50, worktree on `bca667dff` plus the
uncommitted programme files). Display :5, 1920 x 1080 and 1280 x 720, OpenGL Core, High preset, clock paused at 13:00 and
20:30. Street views from `basic_general`, yaw 0 (the open square with the Lattice Jack ring); pistol checks at
`rifle_stand` (weapons draw only outside the walls).

## What was run

| Job | Result |
| --- | --- |
| `unity/tools/probe_render_native.py` (render-probe3) | measurement, below |
| `unity/tools/check_anchor_foundation_native.py` (check6) | **76 / 76 passed**, no exceptions in Player.log (`check-report.json`) |
| Edit Mode, filter `AthenHill\.Tests\.(Anchor\|LatticeWristVisual\|Inventory\|PackPanel\|CharacterLoadoutPanel\|LoadoutFix\|HudPanels\|InterfacePresentation\|PlaytestUi\|CharacterFeel\|FPHandsV2\|RifleHands\|LatticeModel\|LatticeNavigation\|HomeJournalHotbar)Tests` | **123 / 123 passed** |

Builds: af1, af2, af4 (killed by the memory watchdog), af5 (a field initializer in `LatticeWristVisuals.DeviceLights`
created a `MaterialPropertyBlock` in the MonoBehaviour constructor and the component failed to load; fixed), af6.
A second copy of the integrator ran by mistake for a few minutes (its af2 and af3 builds); its device install and
device-light code are kept.

## The two rendering claims (ARCHITECTURE section 9)

- **Overlay post-processing: no second grade.** First person at the range, region (420, 260)-(900, 560), unarmed /
  pistol / unarmed / pistol / unarmed: unarmed drift 0.05 levels, armed change 0.10 (stddev change 0.04), with
  `viewModelVisible` true and the overlay camera on in the armed rows. The overlay's flag reads post-processing on and
  TAA while a weapon owns it, but the frame does not change. While the Anchor is shown the rig sets post off and AA none
  (asserted).
- **Anti-aliasing: TAA is not visibly active in play.** Same pose and edge box in play unarmed, play armed, photo mode
  (stack cleared) and play again: 10-90 % rise 1.45 / 1.46 / 1.40 / 1.46 px, staircase 0.40 / 0.40 / 2.18 / 0.39. Play
  and photo mode give the same edge width; no frame shows the softening TAA would add (`probe-aa-crops.png`). The
  probe's own wording for these is "between the two"; read with the crops, play looks the same with or without the
  camera stack. A first attempt in the city measured 0.80 px edges in every variant (hard steps).

## What the check proves (all with real keys and a real XTEST pointer)

Tab in first person opens the workspace in about 0.5 s; the held forearm with the Anchor device, the surface a tilted
quad right of centre (top edge -1 degree, left/right height ratio 0.88, 26 % of the frame), the world left of it
unchanged; overlay camera on with post off and AA none; ui-layout reports workspace elements with `screenCenter`.
Clicks through `screenCenter` from the top-left dock to the top-right Close: Journal and back, medkit tile selected,
Fit/Browse, Schematics/Items, a filter chip, Close. The wheel scrolls the pack list; a drag puts the medkit on hotbar 5;
Right and Down move focus; Tab closes the Inventory as before and reopens it; Esc closes; afterwards the overlay is off,
the modal is back in the HUD document, the cursor locked. F1, J, M and L open on the surface. Third person pushes in and
returns to the same yaw, pitch, boom and position (within 1 mm). A drawn pistol lowers and comes back. Reduced Motion
raises the arm at once and stows at once. At 1280 x 720 a click selects the tile it is over.

**The owner's requirement (the arm never covers the projection)** is asserted at 13:00 and 20:30, at 1920 x 1080 and
1280 x 720, bare arm and with gloves and arm guards worn: three frames with the beam off (arm lowered, arm held, arm
lowered again); a pixel is the arm's only when it differs from both arm-less frames while those agree. Pixels of the arm
inside the surface's outline (the quad less the beam cut): **0 in all seven cases** (`cover-test-1300-armoured.png`,
quad in magenta). The device's own vertices are also projected: none inside, nearest 95-164 px away. The arm mesh's
vertex count is reported but not asserted: `TS_FPArms` holds both arms and the shoulders, and back-facing vertices next
to the eye project into the quad without being drawn.

## Tuned values (written into `AnchorTuning` defaults)

- Surface centre (0.196, **0.076**, 0.586): 2 cm higher than concept 1's panel so the fist clears its lower edge; the
  concept test compares against the concept quad lifted by that much.
- Arm: shoulder (-0.212, -0.283, 0.084), wrist target (0.070, -0.150, 0.42), elbow pole (-0.706, 0.616, 0.349), hand
  straighten 1. Forearm low and nearly flat across the bottom of the view, elbow off the bottom-left.
- Emitter light 0.006 at 0.25 m (0.8 turned the whole forearm cyan). Beam leaves a 3 cm light edge along the device
  (`emitterWidth`), not a point.
- The application bar moved under the title (`AnchorHost.uss`): at the bottom it sat behind the raised hand.

## What I saw, beside concept 1

It reads as a surface in space: tilted, in perspective, the arm and device in front of the world and below it, the
beam a fan of thin rays from the device into the cut corner. By day the backing keeps text readable over bright sand;
at night the panel glows and the street stays visible round it. Text is readable at 1080p and crisp enough enlarged,
slightly soft. The device mark is lit cyan (left inverted, as asked).

## Still short of concept 1

- The content is the old green application UI, laid out for a 1920-wide desktop; concept 1's inventory layout,
  typography and icons are the shell package's work.
- The surface is smaller in frame than concept 1's and its top sits under the compass; the HUD around it is the old one.
- The arm is lower and the fist bigger in frame than in concept 1; the bare forearm reads as skin, not a sleeve.
- The beam is thinner and paler than the concept's bright volumetric cone; no glow on the panel's cut edge where it lands.
- The selected dock button has low contrast. The first 0.18 s of an opening still sends clicks to the HUD by design.
- Not judged: the opening animation in motion, frame time with the Anchor open, a real 4K screen.
