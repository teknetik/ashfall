using System;
using System.Collections.Generic;
using System.Globalization;
using System.Reflection;
using UnityEngine;

namespace AthenHill
{
    /// Every number of the Anchor rig that will need tuning in the game (24 Nov 2026, ashfall_interface_20261124).
    /// Lens space is the view camera's local space in metres: x right, y up, z forward, measured for a vertical field
    /// of view of 50 degrees. Defaults are in code; an <see cref="AnchorTuningAsset"/> at Resources/Interface/AnchorTuning
    /// overrides them when it exists. Every field can be set by name at runtime (<see cref="TrySet"/>, the dev bridge's
    /// dev.anchor.set) and written out as JSON (<see cref="ToJson"/>, dev.anchor.dump).
    [Serializable]
    public class AnchorTuning
    {
        public const string ResourcePath = "Interface/AnchorTuning";

        [Header("Surface (placed from the light every frame; evidence/match-reference/SHOT-v2.md)")]
        [Tooltip("Unity localEulerAngles (x, y, z) of the surface under the lens; the surface is a quad whose front faces its local -z (R = Ry Rx Rz). SHOT-v2 2.2, the owner's 'small angle': y +9 turns the right edge toward the eye, x +2.5 tips the top back a little like a lectern, z -1.1 levels the panel's middle line.")]
        public Vector3 surfaceEuler = new Vector3(2.5f, 9f, -1.1f);
        [Tooltip("Width and height of the surface in metres (aspect 1.544, concept 3's on-screen proportions; SHOT-v2 3.4). The centre stands about 0.48 m from the eye.")]
        public Vector2 surfaceSize = new Vector2(.3229f, .2091f);
        [Tooltip("Where the light edge sits in the surface's own frame, metres from its virtual bottom-left corner: x along the bottom edge, y up the left edge, z BEHIND the plane (positive). The surface is placed from the light every frame: C = L - R e. z > 0 is the owner's rule 'it projects from the back': the cone meets the back of the surface, which stands nearer the eye than the light. SHOT-v2 3.4: under u 0.129 of the width, 2.61 cm below the virtual lower edge, 2.2 cm behind.")]
        public Vector3 lightInSurface = new Vector3(.0416f, -.0261f, .022f);
        [Tooltip("Place the surface from the device's light edge while the held arm is shown (else from lightFallback). QA turns it off to freeze the surface while it moves the arm.")]
        public bool followLight = true;
        [Tooltip("Lens-space light edge used when the arm is not shown (and by QA to freeze the surface); also sizes the panel texture. SHOT-v2 3.2.")]
        public Vector3 lightFallback = new Vector3(.0177f, -.0712f, .4921f);
        [Tooltip("Degrees the surface turns toward the eye once it has unfolded, pivoting on the light (0 = the open pose is the tuned pose).")]
        public float openEaseDegrees = 0;
        [Tooltip("How quickly the surface follows the view (1/s, exponential). 0 = locked to the lens. Off under Reduced Motion.")]
        public float surfaceLag = 14;
        [Tooltip("Logical width of the workspace panel in UI units; the height follows the surface's aspect. SHOT-v2 PANEL: fixed at 870 (870 x 563 units, about one HUD unit per screen pixel at 1080p), which the shell lays out for. 0 = automatic (one workspace unit drawn as large as one HUD unit).")]
        public float panelWidth = 870;
        [Tooltip("Legacy single chamfer (metres), used only when every value of cornerCuts is negative.")]
        public float cornerCut = .0166f;
        [Tooltip("Chamfers at the top-left, top-right and bottom-right corners (metres; review-2 finding 17, concept 1: a notch at the top-left, about 24 units at the top-right, about 12 at the bottom-right). Negative values fall back to cornerCut.")]
        public Vector3 cornerCuts = new Vector3(.0035f, .009f, .0045f);
        [Tooltip("Diagonal cut at the bottom-left corner, where the fan meets the surface, as fractions of width (along the bottom edge) and height (up the left edge). SHOT-v2 2.3: concept 1's cut, smaller: to u 0.28 along the bottom and 0.06 of the height up the left edge (244 x 34 units on the 870 x 563 panel).")]
        public Vector2 beamCut = new Vector2(.28f, .06f);
        [Tooltip("QA only: a value 0-1 holds the unfold there (for captures of the opening); -1 = off.")]
        public float unfoldHold = -1;

        [Header("Arm (lens space)")]
        [Tooltip("Where the cloned arms rig's left shoulder (LeftArm bone) is placed. SHOT-v2 3.2: off screen at the lower left, in front of the eye (a framing choice the overlay rig allows), so the nearly straight arm reaches in from the lower left and the upper arm fills the frame's lower-left corner.")]
        public Vector3 shoulder = new Vector3(-.3635f, -.2099f, .3104f);
        [Tooltip("Left wrist (LeftHand bone) when raised: about 0.55 m from the eye, so the device is 0.088 of the frame wide as in concept 3; the forearm 17.8 degrees into depth and rising 11 degrees on screen (SHOT-v2 3.2).")]
        public Vector3 wristTarget = new Vector3(.0685f, -.1227f, .5342f);
        [Tooltip("Left wrist when lowered (out of the frame).")]
        public Vector3 wristLow = new Vector3(-.22f, -.5f, .3f);
        [Tooltip("Direction the left elbow points (lens space).")]
        public Vector3 elbowPole = new Vector3(-.485f, .366f, .794f);
        [Tooltip("Direction the unused right arm is pointed, out of the frame.")]
        public Vector3 rightArmAway = new Vector3(0, -1, -.28f);
        [Tooltip("Curl of each left finger (index, middle, ring, little): degrees about the first joint's +X, which closes these fingers; the middle joint takes 1.25 of it and the last 0.8. A relaxed open hand, the index curled least and the little finger most, in a cascade (SHOT-v2 3.3; review-2 finding 1 restarted from its values on the straightened rest).")]
        // task a3-shot (25 Nov 2026, runs rig-t1, rig-t2: the H8 hand beside concept 3): a gentle cascade bent mostly at
        // the knuckles (fingerJointShares), the fingers reaching right and hanging at the tips.
        public Vector4 fingerCurls = new Vector4(16, 21, 28, 35);
        [Tooltip("Curl of the left thumb (degrees at its first joint; its outer joints take 0.8 and 0.6).")]
        public float thumbCurl = 5;
        [Tooltip("Thumb adduction (degrees, review-2 finding 1, the rig gap SHOT-v2 7 named): the thumb's first bone turns toward the index finger's direction, so the thumb lies forward along the index instead of hanging below the palm. Never past the index's direction.")]
        public float thumbAdduct = 5;
        [Tooltip("Thumb opposition (degrees): the thumb's first bone turns about the index finger's direction toward the palm side (+), so it lies under the index in view, or toward the back of the hand (-).")]
        // task a3-shot: -25 keeps the thumb out on the near side under the fingers, as concept 3 paints it (with +8 and
        // adduction 40 it lay behind the hand).
        public float thumbOppose = -25;
        [Tooltip("Curl the fingers from straightened joints (each lined up with the bone before it) rather than from the clone's rest, which is the pistol rig's support grip when the bind poses do not validate.")]
        public bool fingerRestStraight = true;
        [Tooltip("Share (0-1) of the fingers' spread drawn in toward the middle finger, in the palm's plane. 1 lays them parallel, which on this skin drove the finger meshes into one another (review-2 finding 1): a little spread keeps them reading as separate fingers.")]
        public float fingersTogether = .1f;
        [Tooltip("Hand pitch after the solve (degrees): flexion, the knuckles toward the palm side (+), or extension (-). Anatomical range enforced: -25 to 70 (no hyperextension). SHOT-v2 3.3: 0 to +15, a slight droop at the wrist.")]
        // task a3-shot: -14, the back of the hand rising a little from the wrist as in concept 3; at -20 its top rose 13.6
        // px above the device's light edge (T13 allows 10), at -14 it is 5.6 px (runs rig-t3, rig-t4).
        public float handPitch = -14;
        [Tooltip("Hand yaw after the solve (degrees): radial deviation, toward the thumb (+), or ulnar (-). Range -35 to 20; with handBend the sum stays between -10 and +5 (never more than 5 radial). SHOT-v2 3.3: about 3 ulnar.")]
        public float handYaw = 0;
        [Tooltip("Hand roll after the solve (degrees) about the forearm: the back of the hand toward the thumb side (+). Range -45 to 30. SHOT-v2 3.3 asked for none, but with the back of the wrist facing the eye a relaxed curl then goes away from the eye and reads as a fist seen from the knuckles (25 Nov 2026 frames); -42 turns the back of the hand up, so the fingers are seen curling down in profile, as concept 3 paints them, and keeps the hand's top under the device's light edge (owner: the hand sits lower than the device; at -30 it rose 10.6 px above it).")]
        public float handRoll = -36;
        [Tooltip("Share of the hand's rest rotation pulled straight along the forearm (0-1).")]
        public float handStraighten = 1;
        [Tooltip("Degrees the back of the wrist turns from facing the eye toward lens up (about the forearm), so the device face and its upper rim are seen.")]
        public float dorsalUp = 20;
        [Tooltip("Most the forearm turns about its own axis from the IK's twist (pronation, supination), degrees. A larger turn the pose needs to face the back of the wrist to the eye is taken by the upper arm about its own axis (humeral rotation at the shoulder, off screen), so the elbow never twists like a wrapper. 30 (review-2 finding 7): the rig has no forearm twist bones, so a forearm roll twists the skin at the elbow; at 70 it made a sharp S-shaped crease where the upper arm meets the forearm, at 30 the elbow reads as a soft bump.")]
        public float forearmRollLimit = 30;
        [Tooltip("Degrees the hand turns about the back-of-wrist axis after the straighten, knuckles down on screen (radial deviation in this pose). SHOT-v2 3.3: 0; handPitch and handYaw pose the hand.")]
        public float handBend = 0;
        [Tooltip("How each finger's curl (fingerCurls) is shared out over its three joints: knuckle (MCP), middle (PIP) and last (DIP) joint, as multiples of the curl. (1, 1.25, 0.8) is the earlier fixed split, a curl in the middle joint that read as a fist or a pointing finger; concept 3's relaxed hanging hand bends mostly at the knuckles (task a3-shot, 25 Nov 2026).")]
        public Vector3 fingerJointShares = new Vector3(1, .9f, .5f);
        [Tooltip("The same for the thumb's three joints (thumbCurl).")]
        public Vector3 thumbJointShares = new Vector3(1, .8f, .6f);

        [Header("Arm proportions (ARCHITECTURE 3.3: the lead's decision of 25 Nov 2026)")]
        [Tooltip("Uniform scale of the first-person arm clone about the wrist joint (the body seen in third person is not touched). The paint-over's forearm is about as wide as the device; the hero body's measured 1.5 to 1.66 device widths. The device keeps its size and its place on screen: its mount is counter-scaled and the arm is moved under it so its light edge stays where the unscaled pose puts it. Gloves and arm guards are skinned to the clone and follow. 1 = the body's own size.")]
        // task a3-shot (runs rig-t1, rig-t2): at 0.75 the forearm is about 1.2 device widths at mid-forearm (1.63 at 1),
        // the bare forearm runs from the elbow at x ~610 px to the strap as concept 3's bare forearm runs from its cuff,
        // and the hand is about 0.8 of the painted one's height; 0.68 brought the forearm to 1.07 but the hand to 0.7.
        public float armScale = .75f;
        [Tooltip("The device's strap (the part of the device below the module's underside) scaled across the forearm by this, on top of armScale, so it sits flush on the wrist (verify-0 #5: 0.72 seats the hand-side ring flush on the 0.75 arm). The module keeps its size. 1 = as modelled.")]
        public float strapFit = .72f;
        [Tooltip("Metres below the module's underside over which the strap's scale blends in from the module's own (so strap and module do not tear apart).")]
        public float strapBlend = .006f;
        [Tooltip("Turn of the cloned rig's body about the left shoulder (lens-space Euler degrees) before the arm is solved. Scaling the arm about the wrist brings the whole clone nearer the wrist, and below armScale 0.8 its right shoulder came into the bottom of the frame (task a3-shot, run rig-t1): a roll about the view axis (z negative) swings the right side down and out. The left arm's solve does not depend on it.")]
        public Vector3 rigEuler = new Vector3(0, 0, -35);

        [Header("Device mount (forearm bone; model +Y to the back of the forearm, +Z toward the fingers)")]
        [Tooltip("Old prop only (Resources/Lattice/WristProcessor): share of the forearm from elbow to wrist.")]
        public float deviceWristFraction = .79f;
        [Tooltip("Extra offset in the device's own frame (metres), on top of the mount.")]
        public Vector3 deviceOffset = Vector3.zero;
        [Tooltip("Extra rotation in the device's own frame (degrees), on top of the mount.")]
        public Vector3 deviceEuler = Vector3.zero;
        public float deviceScale = 1;
        [Tooltip("Emitter position in device model space, used only when the device has no child named Emitter (kept live).")]
        public Vector3 emitterOffset = new Vector3(0, .035f, .035f);
        [Tooltip("The beam's light edge in the device frame (across, up, along), used when the device has no child named BeamEdge and beamEdgeFromBar is off or finds no cyan bar. The across sign is chosen at runtime: the side that is higher in the view.")]
        public Vector3 beamEdge = new Vector3(.0292f, .0205f, 0);
        [Tooltip("Take the light edge from the device's cyan light bar (the AnchorGlowCyan sub-mesh): its outer edge across, its top plus beamEdgeLift, its middle along; and emitterWidth from its length. The light leaves the device's upper rim with the lit bar just under it (concept 1's slot on the top edge).")]
        public bool beamEdgeFromBar = true;
        [Tooltip("Height of the light edge above the cyan bar's top (metres): 3.2 mm puts it on the bezel's top rim (20.5 mm above the module's underside on the 24 Nov device), so the bezel lip does not hide where the light leaves.")]
        public float beamEdgeLift = .0032f;
        [Tooltip("The Anchor device (Resources/Anchor/AnchorDevice): its local position under LeftForeArm, from art/ashfall_interface_20261124/device/attach.json (attach.LeftForeArm.unity, after glTFast's X mirror). The bone's world scale (0.9585 on the 1.80 m body) scales it with the arm.")]
        public Vector3 deviceMountPosition = new Vector3(.036166f, .227614f, .020645f);
        [Tooltip("The Anchor device's local rotation under LeftForeArm as Unity Euler angles (attach.json: quaternion -0.332972, -0.64871, -0.567383, 0.382598).")]
        public Vector3 deviceMountEuler = new Vector3(277.726f, 241.865f, 359.082f);
        [Tooltip("The device's cross-section (strap, cuff and module) scaled about the forearm axis while gloves are worn, so the wrap clears the glove's cuff.")]
        public float deviceFitHands = 1.04f;
        [Tooltip("The device's cross-section scaled about the forearm axis while arm guards are worn, so the cuff sits over the guard.")]
        public float deviceFitArms = 1.18f;
        [Tooltip("Depth of the forearm's axis under the device origin (the module's underside), metres: the centre of the fit scaling.")]
        public float deviceAxisDepth = .04f;
        [Tooltip("With gloves or arm guards the fit lifts the device's light edge (about 1 cm with arm guards); the held arm drops by that much, so the light edge and the workspace placed from it stay where the bare arm puts them.")]
        public bool fitHoldsLight = true;
        [Tooltip("Peak channel of the cyan bars, the mark and the projector lens while projecting (the overlay camera draws them without tonemapping, so about 1 is full brightness).")]
        public float deviceGlowOn = 1;
        [Tooltip("The same while the Anchor is not projecting.")]
        public float deviceGlowIdle = .1f;
        [Tooltip("Peak channel of the amber lamps while the Anchor is idle.")]
        public float deviceLampIdle = .9f;
        [Tooltip("The amber lamps while projecting.")]
        public float deviceLampProjecting = .1f;

        [Header("Arm grade (review-2 finding 2: the arm must be lit like the scene)")]
        [Tooltip("How the held arm, its armour copies and the device are matched to the scene. 0: as drawn. 1: a per-time-of-day tint (armTintDay / armTintNight on the base colour). 2: the scene's own post-processing: while the Anchor is shown the main camera's post-processing moves to the first-person overlay camera, so the world and the arm go through it once together, and the workspace, beam and frame are drawn after it by a second overlay camera (panelLayer). Measured 25 Nov 2026: the PC renderer (Settings/PC_Renderer.asset) has no PostProcessData, so URP runs no post-processing on any camera in the player and 2 changes nothing (frames with 0 and 2 were identical); the arm's mismatch was its lighting, not a missing grade. Default 1.")]
        public int armGrade = 1;
        [Tooltip("Multiplier on the base colour of the held arm, its armour copies and the device in full daylight (RGB may exceed 1). Applied in armGrade 1 and 2. Tuned on game frames against concept 3 (forearm about 0.55 of the ground's brightness by day): the arm, seen from behind against the high sun, is mostly in its own shade.")]
        public Color armTintDay = new Color(1.45f, 1.22f, 1.05f);
        [Tooltip("The same at night and indoors: darker than by day and cooler, so the arm is not a warm orange shape on the blue night square.")]
        public Color armTintNight = new Color(.66f, .64f, .7f);
        [Tooltip("armGrade 2: anti-aliasing on the overlay camera that draws the arm through the grade (0 none, 2 SMAA; FXAA runs only on a stack's last camera, so 1 does nothing). It does not touch the workspace, which the second overlay camera draws. Like the grade, it needs post-processing on the renderer, which the PC renderer does not have.")]
        public int overlayAntialiasing = 2;
        [Tooltip("armGrade 2: the layer the workspace, beam, frame and backdrop are drawn on (only the second overlay camera sees it; the main camera's mask drops it while shown). Unnamed in TagManager and used by nothing else.")]
        public int panelLayer = 30;
        [Tooltip("QA only (review-2 finding 9): alpha > 0 draws the held arm, its armour copies and the device in this flat, unlit colour (and the arm ungraded), so a capture's arm mask is exact at any hour and with a dark glove. Alpha 0 = off.")]
        public Color qaArmFlat = new Color(1, 0, 1, 0);
        [Tooltip("QA only: hide the HUD document (root opacity 0) while the Anchor is shown, so a capture's arm mask also covers the arm behind the hotbar and the meters (review-2 finding 4: the hand behind hotbar slot 0).")]
        public bool qaHideHud;
        [Tooltip("QA only (task a3-shot): add the held forearm's cross-sections (lattice.wrist.sections: the skin baked and measured at ten stations) to every snapshot. Off by default: it bakes the arms mesh, which lengthens the frames a snapshot is taken in.")]
        public bool qaSections;

        [Header("Timing (seconds, unscaled; ARCHITECTURE 3.4)")]
        public float raiseSeconds = .22f;
        public float unfoldDelay = .08f;
        public float unfoldSeconds = .26f;
        public float pointerSeconds = .18f;
        public float switchSeconds = .12f;
        public float retractSeconds = .18f;
        public float collapseSeconds = .12f;
        public float reducedFadeSeconds = .08f;
        [Tooltip("Third person: seconds for the camera to push in to the eye (and back).")]
        public float pushSeconds = .25f;
        [Tooltip("Third person: the arm starts to rise once the push-in has gone this far (linear 0-1; 0.85 puts the lens within about 0.6 m of the eye at the longest boom, where the body is already hidden).")]
        public float pushArmThreshold = .85f;
        [Tooltip("The projection may start once the arm is raised this far (eased 0-1). 0.01 (review-2 finding 11): ARCHITECTURE 3.4's timing, the unfold starting unfoldDelay (0.08 s) after the raise begins (about 0.09 s) and done by about 0.35 s, the cone growing out of the rising device; 0.85 (the composition pass) held it back to about 0.45 s. Above 0 so that, with a drawn weapon, the workspace still waits until the weapon has lowered and the arm has started up (0 let it unfold, without a beam, before the arm was there). Not under Reduced Motion.")]
        public float projectAfterRaise = .01f;

        [Header("Texture")]
        [Tooltip("Texture pixels per projected screen pixel.")]
        public float supersample = 1.5f;
        [Tooltip("The supersample used in windows under 1000 pixels tall (review-2 finding 15: at 1280 x 720 the 1.5 texture was about one texel per panel unit and the smallest digits blurred).")]
        public float supersampleSmall = 2.25f;
        public int maxTextureSize = 4096;
        public int minTextureWidth = 512;
        [Tooltip("Flip the panel texture vertically when sampling (in case the platform renders it upside down).")]
        public bool flipTextureV;
        [Tooltip("The panel texture holds premultiplied colour (UI Toolkit drawing onto a transparent clear).")]
        public bool contentPremultiplied = true;

        [Header("Look")]
        [Tooltip("Concept 1's blue-slate plate (#102832, blue above green; verify-2 #11).")]
        public Color backingColor = new Color32(0x10, 0x28, 0x32, 0xFF);
        [Tooltip("Backing opacity in full daylight.")]
        public float backingDay = .84f;
        [Tooltip("Backing opacity at night and indoors (verify-2 #11 / verify-3 #13: prevents street lamps bleeding through header text).")]
        public float backingNight = .78f;
        public Color edgeColor = new Color32(0x27, 0xC6, 0xCB, 0xFF);
        public Color edgeCore = new Color32(0xE3, 0xFF, 0xFF, 0xFF);
        [Tooltip("Width of the inner edge light (metres): about 6 panel units as concept 1 draws it (review-2 finding 16; it was 0.0083 m, about 22 units, which washed the rim, header and footer milky green).")]
        public float edgeWidth = .0025f;
        public float edgeIntensity = 1.1f;
        [Tooltip("Gain of the inner edge light inside the outline (was a fixed 0.35).")]
        public float edgeInner = .2f;
        public float glowStrength = .35f;
        [Tooltip("Mip level of the panel texture used for the soft glow.")]
        public float glowMip = 3.5f;
        [Tooltip("Strength of the very faint slow shimmer (0 = none; off under Reduced Motion).")]
        public float shimmer = .025f;
        public float contentGain = 1;

        [Header("Depth layers")]
        public float backdropDepth = .0083f;
        public float backdropScale = 1.03f;
        public float backdropGridStep = .0277f;
        public float backdropIntensity = .35f;
        public Color gridColor = new Color32(0x4A, 0x83, 0x92, 0xFF);
        [Tooltip("How far the frame layer stands in front of the surface (metres). 0 (review-2 finding 13): the corner marks sit on the outline; at 5.5 mm they drifted 2-3 px off it and the edge read doubled.")]
        public float frameDepth = 0;
        public float frameIntensity = 1;
        [Tooltip("Length of the frame layer's corner marks along each edge (metres): short brackets, as concept 1 draws them.")]
        public float frameCornerLength = .022f;
        [Tooltip("Thickness of the corner marks (metres; about 2.5 px at the surface's distance), so they read as brackets distinct from the hairline outline.")]
        public float frameMarkWidth = .0011f;
        [Tooltip("How far inside the outline the corner marks run (metres).")]
        public float frameMarkInset = .0026f;

        [Header("Beam (drawn before the surface: the cone lies behind it)")]
        [Tooltip("Where the fan meets the surface: from u = x to u = y (fractions of the width from the left edge), on the drawn lower outline (the cut, then the bottom edge). SHOT-v2 3.5: u 0.03 to 0.28, the cut from end to end. x >= y: the whole cut.")]
        public Vector2 beamFoot = new Vector2(.03f, .28f);
        [Tooltip("How far the beam's footprint reaches up the back of the surface from the near edge (metres); only seen through the backing.")]
        public float beamReach = .0415f;
        [Tooltip("Strength of the fan. 0.5 on game frames (24 Nov 2026, shot-tune8 f2): translucent by day, the square seen through it as in concept 3; at 1 its lower half clipped to a white block by day.")]
        public float beamIntensity = .5f;
        [Tooltip("Number of broad soft streaks across the fan (not hard rays).")]
        public int beamRays = 7;
        [Tooltip("Share of the fan's width over which each side fades out (0-0.5): soft edges instead of a hard wedge, while filling concept 3's left-leaning cone wedge (verify-0 #2).")]
        public float beamSoftness = .18f;
        [Tooltip("Strength of the broad streaks (0 = an even veil of light).")]
        public float beamStreaks = .55f;
        [Tooltip("The fan's additive colour. Little red (review-2 finding 5): a red half summed with the warm sand toward white; with less red the light stays cyan over sand.")]
        public Color beamColor = new Color32(0x2C, 0xC8, 0xE6, 0xFF);
        public Color beamFill = new Color32(0x12, 0x9C, 0xC4, 0xFF);
        [Tooltip("The fan's strength in full daylight as a share of beamIntensity (at night and indoors it is the whole of it), as the backing follows the ambient light: by day the fan read as white fog.")]
        public float beamDay = 1.3f;
        [Tooltip("How fast the fan fades from the light edge toward the surface (the body's falloff, e-folds over the fan's length).")]
        public float beamFade = 1.8f;
        [Tooltip("The fade in full daylight (lerped by the ambient light; negative = beamFade). By day the fan lost its colour within 15 px of the light (task a3-shot): concept 3's stays cyan all the way to the workspace's lower edge.")]
        public float beamFadeDay = .5f;
        [Tooltip("In full daylight (lerped by the ambient light, 0 at night and indoors) the fan also veils what lies behind it by this share of its own strength, so over bright sand it reads as cyan light instead of adding to the sand's warmth toward white. The beam stays behind the surface: the surface is still drawn over it.")]
        public float beamVeil = .4f;
        [Tooltip("Strength of the hot spot at the light edge (was a fixed 1.6, which clipped green and blue to a white block by day).")]
        public float beamSource = .45f;
        [Tooltip("Strength of the faint grid in the fan that continues the backdrop's (ARCHITECTURE 3.1).")]
        public float beamGrid = .6f;
        [Tooltip("Size of the glow at the light edge (metres); it stays inside the gap between the device and the cut edge.")]
        public float emitterGlowSize = .027f;
        [Tooltip("Length of the light edge along the device (metres); replaced by the cyan bar's length when beamEdgeFromBar finds one. 0 = a point.")]
        public float emitterWidth = .0366f;
        [Tooltip("Share of the unfold (0-1) over which the cone grows out of the light to the back of the surface; the surface reveal starts once the cone has gone 60 % of the way.")]
        public float beamLead = .35f;
        [Tooltip("Width (metres) of the landing light along the cut edge on the surface's front, inside the band the layout keeps empty.")]
        public float cutGlowWidth = .0041f;
        [Tooltip("Strength of that landing light (kept below the light at the device, which must read as the source).")]
        public float cutGlow = .3f;

        [Header("Light at the emitter")]
        public Color lightColor = new Color32(0x34, 0xCB, 0xE3, 0xFF);
        [Tooltip("The emitter sits a few centimetres off the arm, so a little goes a long way: 0.15 already turned the whole sleeve cyan on game frames (24 Nov 2026). Concept 1 has only a faint cyan touch on the cuff; at 0.006 nothing showed at all (review-2 finding 12).")]
        public float lightIntensity = .028f;
        [Tooltip("The emitter light's share of lightIntensity in full daylight (verify-0 #7: 0.18 avoids daytime cyan stain on shaded forearm skin while keeping clear night wrist light).")]
        public float lightDay = .18f;
        public float lightRange = .25f;
        [Tooltip("Rendering layer bit the light uses; the arm and device get it, nothing else does (bits 1-6 are free).")]
        public int lightRenderingLayer = 5;

        /// Incremented by every change through <see cref="TrySet"/>, so the rig rebuilds what depends on it.
        [NonSerialized] public int Revision;

        public float Aspect => surfaceSize.y > 1e-4f ? surfaceSize.x / surfaceSize.y : 1;

        /// The chamfers (top-left, top-right, bottom-right) in metres: cornerCuts, or the legacy cornerCut when every
        /// value of cornerCuts is negative; never negative.
        public Vector3 Chamfers => cornerCuts.x < 0 && cornerCuts.y < 0 && cornerCuts.z < 0
            ? Vector3.one * Mathf.Max(0, cornerCut)
            : new Vector3(Mathf.Max(0, cornerCuts.x), Mathf.Max(0, cornerCuts.y), Mathf.Max(0, cornerCuts.z));

        /// Texture pixels per projected pixel for a window this many pixels tall: supersampleSmall below 1000 px.
        public float SupersampleFor(int screenHeight) =>
            Mathf.Max(1, screenHeight > 0 && screenHeight < 1000 ? Mathf.Max(supersample, supersampleSmall) : supersample);

        /// The defaults, overridden by Resources/Interface/AnchorTuning when that asset exists.
        public static AnchorTuning Load()
        {
            var asset = Resources.Load<AnchorTuningAsset>(ResourcePath);
            if (asset != null && asset.tuning != null) return asset.tuning.Clone();
            return new AnchorTuning();
        }

        public AnchorTuning Clone()
        {
            var copy = (AnchorTuning)MemberwiseClone();
            copy.Revision = 0;
            return copy;
        }

        public string ToJson() => JsonUtility.ToJson(this, true);

        /// Field names, for QA listings.
        public static IEnumerable<string> Keys()
        {
            foreach (var f in typeof(AnchorTuning).GetFields(BindingFlags.Public | BindingFlags.Instance))
                if (!f.IsNotSerialized) yield return f.Name;
        }

        /// Sets the public field <paramref name="key"/> from numbers: one for a float, int or bool (0 or 1), two for a
        /// Vector2, three for a Vector3, three or four for a Color (sRGB 0-1 values as authored, alpha 1 when omitted).
        public bool TrySet(string key, float[] values, out string error)
        {
            error = null;
            var field = string.IsNullOrEmpty(key) ? null : typeof(AnchorTuning).GetField(key, BindingFlags.Public | BindingFlags.Instance);
            if (field == null || field.IsNotSerialized) { error = "Unknown Anchor tuning key '" + key + "'."; return false; }
            if (values == null || values.Length == 0) { error = "No value given for " + key + "."; return false; }
            foreach (var v in values)
                if (float.IsNaN(v) || float.IsInfinity(v)) { error = "Values must be finite numbers."; return false; }
            var type = field.FieldType;
            object value;
            if (type == typeof(float)) { if (values.Length != 1) return Count(key, 1, out error); value = values[0]; }
            else if (type == typeof(int)) { if (values.Length != 1) return Count(key, 1, out error); value = Mathf.RoundToInt(values[0]); }
            else if (type == typeof(bool)) { if (values.Length != 1) return Count(key, 1, out error); value = values[0] != 0; }
            else if (type == typeof(Vector2)) { if (values.Length != 2) return Count(key, 2, out error); value = new Vector2(values[0], values[1]); }
            else if (type == typeof(Vector3)) { if (values.Length != 3) return Count(key, 3, out error); value = new Vector3(values[0], values[1], values[2]); }
            else if (type == typeof(Vector4)) { if (values.Length != 4) return Count(key, 4, out error); value = new Vector4(values[0], values[1], values[2], values[3]); }
            else if (type == typeof(Color))
            {
                if (values.Length != 3 && values.Length != 4) return Count(key, 3, out error);
                value = new Color(values[0], values[1], values[2], values.Length == 4 ? values[3] : 1);
            }
            else { error = key + " has an unsupported type."; return false; }
            field.SetValue(this, value);
            Revision++;
            return true;
        }

        static bool Count(string key, int n, out string error)
        {
            error = key + " takes " + n.ToString(CultureInfo.InvariantCulture) + (n == 1 ? " number." : " numbers.");
            return false;
        }
    }
}
