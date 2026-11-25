using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// The Anchor rig (ARCHITECTURE section 3, 24 Nov 2026). When a personal application opens (CityState Inventory,
    /// Journal, Map, Slate or Lattice) CityHud asks it to <see cref="Host"/> the HUD's modal in its workspace panel; the
    /// colonist's left forearm comes up (LatticeWristVisuals reads <see cref="Raise01"/>), the wrist device projects and
    /// the application appears on a tilted surface above the wrist, drawn by the first-person overlay camera with
    /// exact pointer input. When the state leaves the personal applications the projection collapses and the arm lowers.
    /// In third person the camera pushes in to the eye for the duration (<see cref="ComposeCamera"/>, from FollowCamera).
    ///
    /// SetState stays instant (input and cursor change in the same call); the picture catches up on unscaled time
    /// (<see cref="AnchorTimeline"/>). Created at runtime on the GameSession object by CityHud, like LatticeWristVisuals.
    /// Execution order 630: after FollowCamera (0) has placed the lens and LatticeWristVisuals (620) has posed the arm.
    ///
    /// Composition (24 Nov 2026, art/ashfall_interface_20261124/evidence/anchor-composition/SHOT.md; owner: "It projects
    /// from the back not the front"): the surface is placed every frame from the device's light edge on the held arm,
    /// with the light a little BEHIND the surface's plane, so the surface stands between the eye and the light; the cone
    /// is drawn before the surface and meets its back, seen directly only in the gap between the device and the cut edge.
    [DefaultExecutionOrder(630)]
    [DisallowMultipleComponent]
    public sealed class AnchorController : MonoBehaviour
    {
        public static AnchorController Current { get; private set; }

        GameSession session;
        UIDocument hudDocument;
        VisualElement hudModal;
        AnchorSurface surface;
        AnchorProjection projection;
        AnchorTimeline timeline;
        float push;
        PlayerCombat combat;
        FirstPersonViewModel pistol, rifle;
        Camera overlay, view;
        UniversalAdditionalCameraData overlayData;
        bool overlayOwned, savedPostProcessing;
        AntialiasingMode savedAntialiasing;
        LatticeWristVisuals wrist;
        CityTimeOfDay clock;
        bool clockSearched;
        InteriorLighting[] interiors = new InteriorLighting[0];
        float nextInteriorScan, backing = .8f;
        AnchorGeometry.Pose pose;
        bool poseValid, shown;
        Quaternion lagRotation = Quaternion.identity;
        // The light edge this frame (world), whether the surface was placed from the device's light edge, the light
        // edge's axis, the unfold origin (surface UV) and the unfold drawn (Unfold01, or the QA hold).
        Vector3 light, lightAxis, beamOrigin, beamHalf;
        bool lightFollowed, lightOnDevice;
        Vector2 unfoldOrigin = new Vector2(.137f, -.114f);
        float unfoldShown;
        int textureRevision = -1, textureScreenWidth, textureScreenHeight;
        readonly Vector3[] corners = new Vector3[4];
        InputSystemUIInputModule inputModule;
        bool backgroundHeld, savedDeselectOnBackground;

        public AnchorTuning Tuning { get; private set; }
        float wantedSince = -1;
        /// Seconds (unscaled, as the timeline steps) since a personal application wanted the Anchor; -1 while not wanted.
        public float SinceOpen => wantedSince;
        public AnchorPhase Phase => timeline.Phase;
        public float Raise01 => timeline.Raise01;
        public float Unfold01 => timeline.Unfold01;
        public float Switch01 => timeline.Switch01;
        /// Third-person push-in weight, eased (0 = the gameplay pose, 1 = at the eye).
        public float Push01 => AnchorTimeline.Smooth(push);
        public bool PointerAccepted => ModalHosted && poseValid && timeline.PointerAccepted(Tuning);
        public bool ModalHosted => surface != null && surface.Hosted;
        /// The rig can show the workspace: shaders, panel settings and the first-person cameras are all there.
        public bool Available => surface != null && surface.Ready && projection != null && projection.Ready && Resolve() && overlay && view;
        /// Something of the Anchor is on screen this frame (the arm, the surface or its collapse).
        public bool Visible => timeline.Visible && Available && !PhotoMode.Active;
        /// The first-person overlay camera must run (read by FirstPersonViewModel's per-frame overlay switch).
        public bool OverlayWanted => Visible;
        public AnchorSurface Surface => surface;
        public AnchorProjection Projection => projection;
        public AnchorGeometry.Pose SurfacePose => pose;
        public bool SurfaceShown => shown && poseValid;
        public Camera OverlayCamera => overlay;
        public Camera ViewCamera => view;
        public Transform Emitter => wrist ? wrist.Emitter : null;
        /// The device's beam light edge (on its upper rim), null until the held arm exists.
        public Transform BeamEdge => wrist ? wrist.BeamEdge : null;
        /// The light edge this frame (world): the device's beam edge while the held arm is shown, else lightFallback.
        public Vector3 LightWorld => light;
        /// The beam's light edge this frame: its centre and half of it as a world vector along the device.
        public Vector3 BeamOrigin => beamOrigin;
        public Vector3 BeamHalf => beamHalf;
        /// The surface was placed from the device's light edge this frame (followLight and the arm shown).
        public bool LightFollowed => lightFollowed;
        /// The beam leaves the device this frame (the held arm is shown).
        public bool LightOnDevice => lightOnDevice;
        /// Where the unfold starts this frame, in surface UV (the eye's ray through the light on the surface's plane).
        public Vector2 UnfoldOriginUv => unfoldOrigin;
        /// The unfold drawn this frame (Unfold01, or AnchorTuning.unfoldHold while QA holds it).
        public float UnfoldShown => unfoldShown;

        /// FirstPersonViewModel's overlay test: true while the Anchor wants this overlay camera on.
        public static bool OverlayWantedOn(Camera camera) => Current && camera && Current.overlay == camera && Current.OverlayWanted;

        void Awake()
        {
            Tuning = AnchorTuning.Load();
            Current = this;
        }

        void OnEnable() { if (!Current) Current = this; }

        public void Bind(GameSession owner, UIDocument hud, VisualElement modal)
        {
            session = owner;
            hudDocument = hud;
            hudModal = modal;
            if (Tuning == null) Tuning = AnchorTuning.Load();
            if (surface == null && hud) surface = new AnchorSurface(transform, hud, ScreenToTexture);
            if (projection == null) projection = new AnchorProjection(ViewModelLayer());
            Resolve();
        }

        static int ViewModelLayer()
        {
            int layer = LayerMask.NameToLayer("ViewModel");
            return layer >= 0 ? layer : 9;
        }

        bool Resolve()
        {
            if (!session) return false;
            if (!combat && session.player) combat = session.player.GetComponent<PlayerCombat>();
            if (combat)
            {
                if (!pistol) pistol = combat.viewModel;
                if (!rifle) rifle = combat.rifleViewModel;
            }
            if (!overlay) overlay = pistol ? pistol.overlayCamera : rifle ? rifle.overlayCamera : null;
            if (!view) view = pistol && pistol.viewCamera ? pistol.viewCamera : rifle && rifle.viewCamera ? rifle.viewCamera : session.follow ? session.follow.GetComponent<Camera>() : null;
            if (!wrist) wrist = session.GetComponent<LatticeWristVisuals>();
            return true;
        }

        /// CityHud calls this at the top of every Refresh, before its focus work: true moves the HUD's modal into the
        /// workspace panel (a personal application is open), false puts it back. Returns whether it is hosted.
        public bool Host(bool personal)
        {
            if (personal && hudModal != null && !PhotoMode.Active && Available)
            {
                if (!surface.Hosted) { PrepareTexture(true); latency.Hosted(); }
                bool hosted = surface.Host(hudModal, hudDocument ? hudDocument.rootVisualElement : null);
                HoldBackgroundClicks(hosted);
                return hosted;
            }
            surface?.Unhost();
            HoldBackgroundClicks(false);
            return false;
        }

        /// While the modal is hosted the HUD's full-screen shade is hidden, so a click off the projected surface is a
        /// background click. The scene's input module would deselect the workspace panel on it (deselectOnBackgroundClick,
        /// on in AthenHill.unity), which blurs it and leaves arrows, Enter and Tab with no panel. Off while hosted, put
        /// back as it was afterwards. (AnchorSurface also refocuses the workspace when it is deselected another way.)
        void HoldBackgroundClicks(bool hold)
        {
            if (hold == backgroundHeld) return;
            if (hold)
            {
                inputModule = EventSystem.current ? EventSystem.current.currentInputModule as InputSystemUIInputModule : null;
                if (!inputModule) inputModule = FindAnyObjectByType<InputSystemUIInputModule>();
                if (!inputModule) return;
                savedDeselectOnBackground = inputModule.deselectOnBackgroundClick;
                inputModule.deselectOnBackgroundClick = false;
                backgroundHeld = true;
                return;
            }
            if (inputModule) inputModule.deselectOnBackgroundClick = savedDeselectOnBackground;
            inputModule = null;
            backgroundHeld = false;
        }

        /// State edges from CityHud: a switch between two personal applications plays the short switch pulse.
        public void OnStateChanged(CityState from, CityState to)
        {
            if (from != to && GameSession.IsPersonalApp(from) && GameSession.IsPersonalApp(to)) timeline.Switched();
        }

        /// QA (task a3-shot, verify-0 item 8): when the last Tab press reached the game, when the state changed, and when
        /// the arm, the light and the surface were first drawn after it, on the game's own clock (realtime since startup,
        /// and frame numbers). The harness's own delay before the key reaches the game is left out of these numbers.
        public sealed class OpeningLatency
        {
            public int keyFrame = -1, hostedFrame = -1, armFrame = -1, lightFrame = -1, surfaceFrame = -1;
            public double keySeen = -1, keyEvent = -1, hosted = -1, arm = -1, light = -1, surface = -1, keyFrameStart = -1;
            public void Key(double eventAge)
            {
                keyFrame = Time.frameCount;
                keySeen = Time.realtimeSinceStartupAsDouble;
                keyFrameStart = Time.unscaledTimeAsDouble;
                keyEvent = keySeen - Math.Max(0, eventAge);
                armFrame = lightFrame = surfaceFrame = -1;
                arm = light = surface = -1;
                // GameSession may have handled the same press earlier in this frame (the state already changed): keep that.
                if (hostedFrame != Time.frameCount) { hostedFrame = -1; hosted = -1; }
            }
            /// A new hosting (the state became a personal application): what is drawn from here on belongs to it.
            public void Hosted()
            {
                hostedFrame = Time.frameCount; hosted = Time.realtimeSinceStartupAsDouble;
                armFrame = lightFrame = surfaceFrame = -1;
                arm = light = surface = -1;
            }
            /// Called once per drawn frame while the Anchor is shown (LateUpdate, after the pose and the projection).
            public void Drawn(bool armShown, bool lightShown, bool surfaceShown)
            {
                if (hostedFrame < 0) return;
                double now = Time.realtimeSinceStartupAsDouble;
                if (armShown && armFrame < 0) { armFrame = Time.frameCount; arm = now; }
                if (lightShown && lightFrame < 0) { lightFrame = Time.frameCount; light = now; }
                if (surfaceShown && surfaceFrame < 0) { surfaceFrame = Time.frameCount; surface = now; }
            }
            static double? Ms(double from, double to) => from >= 0 && to >= 0 ? Math.Round((to - from) * 1000, 1) : (double?)null;
            static int? Frames(int from, int to) => from >= 0 && to >= 0 ? to - from : (int?)null;
            public object State() => new
            {
                keyFrame, hostedFrame, armFrame, lightFrame, surfaceFrame,
                keyEvent, keySeen, keyFrameStart, hosted, arm, light, surface,
                now = Time.realtimeSinceStartupAsDouble, frame = Time.frameCount,
                // the input event to the frame that saw it, and from the frame that saw it to the state change and to the
                // first frames drawn with the arm, the light and the surface (milliseconds, frames)
                keyEventToSeenMs = Ms(keyEvent, keySeen),
                keyToStateMs = Ms(keyEvent, hosted), keyToStateFrames = Frames(keyFrame, hostedFrame),
                keyToArmMs = Ms(keyEvent, arm), keyToArmFrames = Frames(keyFrame, armFrame),
                keyToLightMs = Ms(keyEvent, light), keyToLightFrames = Frames(keyFrame, lightFrame),
                keyToSurfaceMs = Ms(keyEvent, surface), keyToSurfaceFrames = Frames(keyFrame, surfaceFrame)
            };
        }
        readonly OpeningLatency latency = new OpeningLatency();
        public OpeningLatency Latency => latency;

        void Update()
        {
            if (!session || Tuning == null) return;
            Resolve();
            // QA: the Tab press as the game sees it (the input event's own time, from its age when this frame read it).
            var keyboard = UnityEngine.InputSystem.Keyboard.current;
            if (keyboard != null && keyboard.tabKey.wasPressedThisFrame)
                latency.Key(UnityEngine.InputSystem.LowLevel.InputState.currentTime - keyboard.lastUpdateTime);
            float dt = Time.unscaledDeltaTime;
            bool reduced = session.reducedMotion;
            bool wanted = ModalHosted && !PhotoMode.Active;
            var follow = session.follow;
            bool firstPerson = follow && follow.FirstPerson;
            bool weaponUp = pistol && pistol.Visible || rifle && rifle.Visible;
            // Third person: the camera stays at the eye until the picture has stowed (the first-person arm and the
            // collapsing surface are never drawn over a third-person view of the colonist), then pulls back.
            bool pushAllowed = follow && !firstPerson && !follow.FixedView && !CinematicCamera.BenchActive && !CinematicCamera.ConversationEngaged;
            push = AnchorTimeline.StepPush(push, (wanted || timeline.Visible) && pushAllowed, reduced, dt, Tuning.pushSeconds);
            bool arrived = !pushAllowed || push >= Tuning.pushArmThreshold;
            // A drawn weapon lowers first (its own 0.28 / 0.35 s); in third person the arm waits for the camera to arrive.
            // The projection waits for the arm (anchor-composition, 24 Nov 2026): it grows out of the device, so it cannot
            // start before the device is there (with a drawn weapon up to 0.35 s later than before). Not under Reduced
            // Motion, where the arm is cut up and the projection fades.
            bool armFree = firstPerson ? !weaponUp : arrived;
            bool projectionFree = AnchorTimeline.ProjectionFree(arrived, timeline.RaiseAfter(wanted, armFree, dt, Tuning), reduced, Tuning.projectAfterRaise);
            // QA (review-2 finding 11): seconds since the Anchor was wanted, on the clock the timeline runs on, so a
            // snapshot's raise and unfold can be checked against ARCHITECTURE 3.4 whatever the input latency.
            wantedSince = wanted ? Mathf.Max(0, wantedSince) + dt : -1;
            timeline.Step(wanted, armFree, projectionFree, reduced, dt, Tuning);
            CinematicCamera.AnchorEngaged = timeline.Visible || push > 0;
        }

        bool hudHiddenByQa;
        StyleFloat savedHudOpacity;

        /// QA (qaHideHud): the HUD document's root at opacity 0 while the Anchor is shown, put back afterwards.
        void QaHud()
        {
            bool hide = Tuning.qaHideHud && Visible && hudDocument;
            if (hide == hudHiddenByQa || !hudDocument) return;
            var root = hudDocument.rootVisualElement;
            if (root == null) return;
            if (hide) { savedHudOpacity = root.style.opacity; root.style.opacity = 0; }
            else root.style.opacity = savedHudOpacity;
            hudHiddenByQa = hide;
        }

        void LateUpdate()
        {
            if (!session || Tuning == null) return;
            QaHud();
            // Keyboard focus and the HUD root's layout classes follow the hosted modal from the first frame.
            if (ModalHosted) surface.Tick(hudDocument ? hudDocument.rootVisualElement : null);
            if (!Visible)
            {
                if (shown) Stow();
                return;
            }
            if (!shown)
            {
                shown = true;
                poseValid = false;
                projection.Show(true);
            }
            OwnOverlay();
            if (ModalHosted && (Tuning.Revision != textureRevision || Screen.width != textureScreenWidth || Screen.height != textureScreenHeight)) PrepareTexture(false);
            var lens = view.transform;
            float dt = Time.unscaledDeltaTime;
            // Only the rotation lags the view, pivoting on the light; the position never lags, so arm sway, the armour fit
            // and turns cannot pull the corner off the device (anchor-composition/SHOT.md 3).
            if (!poseValid || timeline.reduced || Tuning.surfaceLag <= 0) lagRotation = lens.rotation;
            else lagRotation = Quaternion.Slerp(lagRotation, lens.rotation, 1 - Mathf.Exp(-Tuning.surfaceLag * dt));
            unfoldShown = Tuning.unfoldHold >= 0 ? Mathf.Clamp01(Tuning.unfoldHold) : timeline.Unfold01;
            // The light edge: the device's beam edge on the held arm (posed at 620, before this), else the fallback.
            var edge = BeamEdge;
            lightOnDevice = edge && wrist.ArmShown;
            lightFollowed = lightOnDevice && Tuning.followLight;
            var deviceLight = lightOnDevice ? edge.position : Vector3.zero;
            light = lightFollowed ? deviceLight : lens.TransformPoint(Tuning.lightFallback);
            // The light edge runs along the device (its +Z, toward the fingers).
            lightAxis = lightOnDevice ? edge.forward : lens.right;
            pose = TargetPose(lens, lagRotation, light, unfoldShown);
            poseValid = true;
            if (!AnchorGeometry.UnfoldOrigin(lens.position, light, pose, Tuning.surfaceSize, out unfoldOrigin)) unfoldOrigin = new Vector2(.137f, -.114f);
            UpdateBacking();
            // The light edge's length: the device's cyan bar when the wrist measured one, else emitterWidth.
            float edgeLength = lightOnDevice && wrist.BeamEdgeLength > 0 ? wrist.BeamEdgeLength : Mathf.Max(0, Tuning.emitterWidth);
            beamOrigin = lightOnDevice ? deviceLight : light;
            beamHalf = lightAxis.normalized * (edgeLength * .5f);
            projection.Apply(pose, Tuning, timeline, unfoldShown, surface.Texture, backing, beamOrigin, beamHalf, lightOnDevice,
                unfoldOrigin, lens, Time.unscaledTime, ambient);
            latency.Drawn(wrist && wrist.ArmShown && wrist.Held > 0, projection.BeamWeight > 1e-3f && projection.BeamLevel > 0,
                projection.SurfaceReveal > 0);
        }

        /// The surface's pose for a light edge: rotation = the (lagged) lens rotation times surfaceEuler, eased toward the
        /// eye by openEaseDegrees once unfolded; then placed so the light sits at lightInSurface in the surface's frame.
        AnchorGeometry.Pose TargetPose(Transform lens, Quaternion lensRotation, Vector3 lightPoint, float unfold)
        {
            var rotation = lensRotation * Quaternion.Euler(Tuning.surfaceEuler);
            if (Tuning.openEaseDegrees > 0 && unfold > 0)
            {
                // After the unfold the surface turns a few degrees toward the eye for reading, pivoting on the light.
                var p = AnchorGeometry.FromLight(lightPoint, rotation, Tuning.surfaceSize, Tuning.lightInSurface);
                var toward = p.position - lens.position;
                if (toward.sqrMagnitude > 1e-6f)
                    rotation = Quaternion.RotateTowards(rotation, Quaternion.LookRotation(toward, lens.up), Tuning.openEaseDegrees * unfold);
            }
            return AnchorGeometry.FromLight(lightPoint, rotation, Tuning.surfaceSize, Tuning.lightInSurface);
        }

        /// Sizes the panel texture from the surface's projected size on screen times the supersample.
        void PrepareTexture(bool force)
        {
            if (surface == null || !view) return;
            var lens = view.transform;
            var target = TargetPose(lens, lens.rotation, lens.TransformPoint(Tuning.lightFallback), 1);
            AnchorGeometry.Corners(target, Tuning.surfaceSize, corners);
            var s = new Vector2[4];
            bool inFront = true;
            for (int i = 0; i < 4; i++)
            {
                var p = view.WorldToScreenPoint(corners[i]);
                inFront &= p.z > 0;
                s[i] = p;
            }
            var extent = inFront ? AnchorGeometry.ProjectedExtent(s[0], s[1], s[2], s[3]) : new Vector2(Screen.width * .5f, Screen.height * .5f);
            var size = AnchorGeometry.TextureSize(extent.x, extent.y, Tuning.Aspect, Tuning.SupersampleFor(Screen.height), Tuning.maxTextureSize, Tuning.minTextureWidth);
            // One workspace unit is drawn about as large as one HUD unit (one pixel at 1080p), so text authored in HUD
            // pixels keeps its size on the surface (about 870 units wide with the concept pose at 50 degrees).
            float logicalWidth = AnchorGeometry.LogicalWidth(Mathf.Max(extent.x, extent.y * Tuning.Aspect), HudScale(), Tuning.panelWidth);
            var current = surface.TextureSize;
            // Small changes are not worth a new texture (and a frame without content).
            bool changed = current.x <= 0 || Mathf.Abs(size.x - current.x) > current.x * .08f || Tuning.Revision != textureRevision
                || Mathf.Abs(logicalWidth - surface.LogicalSize.x) > 8;
            if (force || changed) surface.EnsureTexture(size, new Vector2(logicalWidth, logicalWidth / Tuning.Aspect));
            textureRevision = Tuning.Revision;
            textureScreenWidth = Screen.width;
            textureScreenHeight = Screen.height;
        }

        /// Window pixels per HUD panel unit (1 at 1920 x 1080: CityPanel scales with the screen size from 1920 x 1080).
        float HudScale()
        {
            var root = hudDocument ? hudDocument.rootVisualElement : null;
            float width = root != null && root.panel != null ? root.panel.visualTree.layout.width : float.NaN;
            if (!float.IsNaN(width) && width > 1) return Screen.width / width;
            return Mathf.Max(.1f, Screen.height / 1080f);
        }

        void UpdateBacking()
        {
            if (!clockSearched) { clockSearched = true; clock = FindAnyObjectByType<CityTimeOfDay>(); }
            if (Time.unscaledTime >= nextInteriorScan)
            {
                nextInteriorScan = Time.unscaledTime + 4;
                interiors = FindObjectsByType<InteriorLighting>(FindObjectsSortMode.None);
            }
            float sun = clock ? Mathf.Clamp01(clock.SunVisibility) : 1, inside = 0;
            foreach (var room in interiors) if (room) inside = Mathf.Max(inside, Mathf.Clamp01(room.PlayerInside));
            ambient = sun * (1 - inside);
            backing = Mathf.Lerp(Tuning.backingNight, Tuning.backingDay, ambient);
        }

        float ambient = 1;
        /// 1 in full daylight, 0 at night and indoors (the sun's visibility from the day and night clock, less the
        /// interior flag): the backing's opacity, the beam's daylight scale and the arm's tint follow it.
        public float Ambient01 => ambient;
        /// The clock's hour (QA: the frames' time of day is asserted from it), or -1 without a clock.
        public float Hour
        {
            get
            {
                if (!clockSearched) { clockSearched = true; clock = FindAnyObjectByType<CityTimeOfDay>(); }
                return clock ? clock.Hour : -1;
            }
        }

        /// While the Anchor is shown it owns the overlay camera's flags (GameSettings writes the player's flags onto every
        /// camera, so they are re-asserted each frame); field of view copied from the main camera. Put back when the
        /// Anchor stows.
        ///
        /// armGrade 0 or 1: the overlay camera draws the arm and the workspace after the main camera's grade, with no
        /// post-processing and no anti-aliasing of its own, so text keeps its exact colours (the arm is ungraded; 1 tints
        /// it per time of day instead). armGrade 2 (review-2 finding 2: the arm was lit unlike the scene, warm orange at
        /// night): the main camera's post-processing moves to the overlay camera, so the world and the arm go through the
        /// grade once, together, at the overlay's end (URP applies a camera's post-processing to the whole stack's colour
        /// at that camera); the workspace, beam, glow, frame and backdrop move to panelLayer and are drawn by a second
        /// overlay camera after it, with no post-processing, so they keep their exact colours and the arm's depth (it
        /// does not clear depth). The overlay may then also anti-alias (overlayAntialiasing, SMAA), which reaches the
        /// world and the arm but not the workspace. When the player has post-processing off there is no grade to share,
        /// and the Anchor draws as in 0.
        void OwnOverlay()
        {
            if (!overlay) return;
            // The same copy FirstPersonViewModel makes while a weapon is drawn.
            if (view) overlay.fieldOfView = view.fieldOfView;
            if (!overlay.enabled) overlay.enabled = true;
            // A first-person weapon still lowering (or already drawing back in while the projection collapses) keeps the
            // overlay's own flags, so the weapon never changes grade mid-motion; the Anchor takes them once no weapon is
            // drawn on this camera. The cost: for the rest of a lowering (up to about 0.27 s of the rifle's 0.35 s) the
            // opening surface is drawn with the weapon's flags.
            if (FirstPersonViewModel.WeaponOverlayWanted(overlay)) { ReleaseOverlayFlags(); return; }
            if (!overlayData) overlayData = overlay.GetUniversalAdditionalCameraData();
            if (!overlayData) return;
            if (!viewData && view) viewData = view.GetUniversalAdditionalCameraData();
            if (!overlayOwned)
            {
                savedPostProcessing = overlayData.renderPostProcessing;
                savedAntialiasing = overlayData.antialiasing;
                savedBasePost = viewData && viewData.renderPostProcessing;
                overlayOwned = true;
            }
            bool graded = Tuning.armGrade == 2 && Tuning.qaArmFlat.a <= 0 && savedBasePost && viewData && EnsurePanelCamera();
            var aa = graded && Tuning.overlayAntialiasing == 2 ? AntialiasingMode.SubpixelMorphologicalAntiAliasing
                : graded && Tuning.overlayAntialiasing == 1 ? AntialiasingMode.FastApproximateAntialiasing : AntialiasingMode.None;
            if (overlayData.renderPostProcessing != graded) overlayData.renderPostProcessing = graded;
            if (overlayData.antialiasing != aa) overlayData.antialiasing = aa;
            if (viewData && viewData.renderPostProcessing != (savedBasePost && !graded)) viewData.renderPostProcessing = savedBasePost && !graded;
            PanelPass(graded);
        }

        void ReleaseOverlayFlags()
        {
            if (overlayOwned && overlayData)
            {
                overlayData.renderPostProcessing = savedPostProcessing;
                overlayData.antialiasing = savedAntialiasing;
            }
            if (overlayOwned && viewData) viewData.renderPostProcessing = savedBasePost;
            overlayOwned = false;
            PanelPass(false);
        }

        /// Whether the Anchor holds the overlay camera's post-processing and anti-aliasing flags this frame (QA).
        public bool OverlayFlagsOwned => overlayOwned;
        /// The arm goes through the scene's grade this frame (armGrade 2 in effect).
        public bool GradedPass => panelPassOn;
        public Camera PanelCamera => panelCamera;

        UniversalAdditionalCameraData viewData;
        bool savedBasePost, panelPassOn;
        Camera panelCamera;

        /// The second overlay camera for armGrade 2: a child of the first-person overlay camera with its lens, after it in
        /// the main camera's stack, drawing only panelLayer, no post-processing, no anti-aliasing, keeping the depth the
        /// arm wrote. Made once, on first use. False when there is no stack to put it in.
        bool EnsurePanelCamera()
        {
            if (panelCamera)
            {
                if (panelKeepsDepth == false) return false;
                // Something rebuilt the stack (photo mode and the bench put theirs back): put it after the overlay again.
                if (viewData && viewData.cameraStack != null && !viewData.cameraStack.Contains(panelCamera)) InsertPanelCamera();
                return viewData && viewData.cameraStack != null && viewData.cameraStack.Contains(panelCamera);
            }
            if (!overlay || !viewData || viewData.renderType != CameraRenderType.Base || viewData.cameraStack == null || !viewData.cameraStack.Contains(overlay))
                return false;
            var go = new GameObject("Anchor workspace camera");
            go.transform.SetParent(overlay.transform, false);
            panelCamera = go.AddComponent<Camera>();
            panelCamera.CopyFrom(overlay);
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            panelCamera.enabled = false;
            var data = panelCamera.GetUniversalAdditionalCameraData();
            data.renderType = CameraRenderType.Overlay;
            // URP 17 exposes Clear Depth read-only (it is the Inspector's serialized field m_ClearDepth): the workspace
            // camera must keep the depth the arm wrote, so the arm still hides the beam. Without it the graded pass is
            // not used (EnsurePanelCamera fails and the Anchor draws as armGrade 0).
            var clearDepthField = typeof(UniversalAdditionalCameraData).GetField("m_ClearDepth", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            clearDepthField?.SetValue(data, false);
            data.renderShadows = false;
            data.renderPostProcessing = false;
            data.antialiasing = AntialiasingMode.None;
            data.volumeLayerMask = 0;
            data.requiresColorOption = CameraOverrideOption.Off;
            data.requiresDepthOption = CameraOverrideOption.Off;
            InsertPanelCamera();
            panelKeepsDepth = !data.clearDepth;
            if (!panelKeepsDepth) { Debug.LogWarning("Anchor: the workspace camera could not keep the arm's depth; the arm stays ungraded."); return false; }
            return viewData.cameraStack.Contains(panelCamera);
        }

        bool panelKeepsDepth;

        void InsertPanelCamera()
        {
            var stack = viewData.cameraStack;
            stack.Remove(panelCamera);
            int at = stack.IndexOf(overlay);
            if (at < 0) return;
            stack.Insert(at + 1, panelCamera);
        }

        /// Switches the workspace pass for armGrade 2 on or off: the projection's layer, the second camera, and the main
        /// camera's mask (it must not draw panelLayer; re-asserted, since CityHud restores its saved mask after menus).
        void PanelPass(bool on)
        {
            int panelLayer = Mathf.Clamp(Tuning != null ? Tuning.panelLayer : 30, 0, 31);
            if (on && view && (view.cullingMask & (1 << panelLayer)) != 0) view.cullingMask &= ~(1 << panelLayer);
            if (on && panelCamera)
            {
                panelCamera.cullingMask = 1 << panelLayer;
                panelCamera.fieldOfView = overlay.fieldOfView;
                panelCamera.nearClipPlane = overlay.nearClipPlane;
                panelCamera.farClipPlane = overlay.farClipPlane;
            }
            projection?.SetLayer(on ? panelLayer : ViewModelLayer());
            if (panelCamera && panelCamera.enabled != on) panelCamera.enabled = on;
            panelPassOn = on;
        }

        void Stow()
        {
            shown = false;
            poseValid = false;
            projection?.Show(false);
            ReleaseOverlayFlags();
            if (overlay) overlay.enabled = FirstPersonViewModel.WeaponOverlayWanted(overlay);
            // The collapse is over: the panel texture (8 MB at 1080p, about 30 MB at 4K) is not kept for the session.
            // The next opening makes it again before the modal is hosted.
            if (surface != null && !surface.Hosted) surface.ReleaseTexture();
        }

        /// Third person: FollowCamera hands its composed pose here after the conversation compose. While a personal
        /// application is open the lens moves to the first-person eye and back; yaw, pitch and boom are not touched.
        /// Returns the push weight (0 when nothing changed).
        public static float ComposeCamera(Vector3 eye, ref Vector3 position)
        {
            var anchor = Current;
            if (!anchor || anchor.push <= 0) return 0;
            float w = anchor.Push01;
            position = Vector3.Lerp(position, eye, w);
            return w;
        }

        /// UI Toolkit's screen-to-panel function for the workspace panel: a ray from the overlay camera through the
        /// pointer, intersected with the surface. In: window pixels, top-left origin. Out: render-texture pixels,
        /// top-left origin (the panel divides by its own scale); NaN when the pointer is not accepted or the surface's
        /// plane is not in front. A point off the surface but on its plane is returned as is: the panel treats it as
        /// outside, and a captured drag keeps a usable position.
        Vector2 ScreenToTexture(Vector2 screen)
        {
            var none = new Vector2(float.NaN, float.NaN);
            if (!PointerAccepted || !TryUv(screen, out var uv)) return none;
            var size = surface.TextureSize;
            return size.x > 0 ? AnchorGeometry.UvToTexture(uv, size) : none;
        }

        bool TryUv(Vector2 screen, out Vector2 uv)
        {
            uv = default;
            var camera = overlay ? overlay : view;
            if (!camera || !poseValid) return false;
            var ray = camera.ScreenPointToRay(new Vector3(screen.x, Screen.height - screen.y, 0));
            return AnchorGeometry.RayToUv(ray, pose, Tuning.surfaceSize, out uv);
        }

        /// The workspace panel's point under a screen position (window pixels, top-left origin), when it is on the
        /// surface and the pointer is accepted.
        public bool TryScreenToPanel(Vector2 screen, out Vector2 panelPoint)
        {
            panelPoint = default;
            if (!PointerAccepted || !TryUv(screen, out var uv) || !AnchorGeometry.OnSurface(uv)) return false;
            panelPoint = AnchorGeometry.UvToPanel(uv, surface.PanelSize());
            return true;
        }

        /// The element of the workspace panel under a screen position, or null.
        public VisualElement PickAt(Vector2 screen)
        {
            var panel = surface?.Panel;
            return panel != null && TryScreenToPanel(screen, out var p) ? panel.Pick(p) : null;
        }

        /// Projects a rectangle of the workspace panel (panel units) to the screen: the bounding box of the projected
        /// quad and the exact projection of its centre, in window pixels with a top-left origin.
        public bool ProjectPanelRect(Rect panelRect, out Rect screenBox, out Vector2 screenCenter)
        {
            screenBox = default; screenCenter = default;
            var camera = overlay ? overlay : view;
            if (!camera || !poseValid || surface == null) return false;
            var size = surface.PanelSize();
            Vector2 min = new Vector2(float.MaxValue, float.MaxValue), max = new Vector2(float.MinValue, float.MinValue);
            for (int i = 0; i < 4; i++)
            {
                var corner = new Vector2(i == 1 || i == 2 ? panelRect.xMax : panelRect.xMin, i >= 2 ? panelRect.yMax : panelRect.yMin);
                if (!ProjectPanelPoint(camera, corner, size, out var s)) return false;
                min = Vector2.Min(min, s); max = Vector2.Max(max, s);
            }
            if (!ProjectPanelPoint(camera, panelRect.center, size, out screenCenter)) return false;
            screenBox = Rect.MinMaxRect(min.x, min.y, max.x, max.y);
            return true;
        }

        bool ProjectPanelPoint(Camera camera, Vector2 panelPoint, Vector2 panelSize, out Vector2 screen)
        {
            var world = pose.Point(AnchorGeometry.UvToLocal(AnchorGeometry.PanelToUv(panelPoint, panelSize), Tuning.surfaceSize));
            var p = camera.WorldToScreenPoint(world);
            screen = AnchorGeometry.FlipY(p, Screen.height);
            return p.z > 0;
        }

        /// Surface corners (top-left, top-right, bottom-right, bottom-left) and the emitter in viewport coordinates.
        public bool ViewportCorners(Vector3[] into)
        {
            var camera = overlay ? overlay : view;
            if (!camera || !poseValid) return false;
            AnchorGeometry.Corners(pose, Tuning.surfaceSize, corners);
            for (int i = 0; i < 4 && i < into.Length; i++) into[i] = camera.WorldToViewportPoint(corners[i]);
            return true;
        }

        readonly Vector3[] outline = new Vector3[5];

        /// The surface's outline (the quad less the beam cut) in viewport coordinates: top-left, top-right, bottom-right,
        /// the cut's lower end, its upper end. The cut ends are projected from 3D (a screen-space lerp would not be).
        public bool ViewportOutline(Vector3[] into)
        {
            var camera = overlay ? overlay : view;
            if (!camera || !poseValid || Tuning == null) return false;
            AnchorGeometry.Outline(pose, Tuning.surfaceSize, Tuning.beamCut, outline);
            for (int i = 0; i < 5 && i < into.Length; i++) into[i] = camera.WorldToViewportPoint(outline[i]);
            return true;
        }

        public bool OverlayFlags(out bool enabled, out bool postProcessing, out string antialiasing, out float fieldOfView)
        {
            enabled = overlay && overlay.enabled;
            var data = overlay ? overlay.GetUniversalAdditionalCameraData() : null;
            postProcessing = data && data.renderPostProcessing;
            antialiasing = data ? data.antialiasing.ToString() : null;
            fieldOfView = overlay ? overlay.fieldOfView : 0;
            return overlay;
        }

        /// QA: the grade's cameras this frame. mode: armGrade; graded: armGrade 2 in effect; basePost: the main camera's
        /// post-processing; panel: the second overlay camera (enabled, post-processing, anti-aliasing, mask, its place in
        /// the stack right after the overlay); layer: the projection's layer.
        public object GradeState()
        {
            if (!viewData && view) viewData = view.GetUniversalAdditionalCameraData();
            var panelData = panelCamera ? panelCamera.GetUniversalAdditionalCameraData() : null;
            var stack = viewData ? viewData.cameraStack : null;
            int overlayAt = stack != null && overlay ? stack.IndexOf(overlay) : -1;
            int panelAt = stack != null && panelCamera ? stack.IndexOf(panelCamera) : -1;
            return new
            {
                mode = Tuning != null ? Tuning.armGrade : -1,
                graded = panelPassOn,
                basePost = viewData && viewData.renderPostProcessing,
                basePostSaved = savedBasePost,
                baseMasksPanelLayer = view && Tuning != null && (view.cullingMask & (1 << Mathf.Clamp(Tuning.panelLayer, 0, 31))) == 0,
                panel = panelCamera ? new
                {
                    enabled = panelCamera.enabled,
                    postProcessing = panelData && panelData.renderPostProcessing,
                    antialiasing = panelData ? panelData.antialiasing.ToString() : null,
                    clearDepth = panelData && panelData.clearDepth,
                    cullingMask = panelCamera.cullingMask,
                    afterOverlay = overlayAt >= 0 && panelAt == overlayAt + 1
                } : null,
                layer = projection != null ? projection.Layer : -1,
                ambient,
                hour = Hour,
                qaArmFlat = Tuning != null && Tuning.qaArmFlat.a > 0
            };
        }

        void OnDisable()
        {
            if (shown) Stow();
            CinematicCamera.AnchorEngaged = false;
        }

        void OnDestroy()
        {
            HoldBackgroundClicks(false);
            if (panelCamera)
            {
                if (viewData && viewData.cameraStack != null) viewData.cameraStack.Remove(panelCamera);
                Destroy(panelCamera.gameObject);
            }
            surface?.Dispose();
            projection?.Dispose();
            surface = null;
            projection = null;
            if (Current == this) Current = null;
        }
    }
}
