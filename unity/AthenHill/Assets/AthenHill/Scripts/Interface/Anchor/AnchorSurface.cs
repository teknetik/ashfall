using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UIElements;

namespace AthenHill
{
    /// The Anchor's workspace panel (ARCHITECTURE 3.1): a second runtime UI Toolkit panel whose PanelSettings render
    /// into a texture, holding the HUD document's `modal` element while a personal application is open.
    ///
    /// Hosting: <see cref="Host"/> moves `modal` from the HUD document into this panel (under the element named
    /// `anchor-host`) and <see cref="Unhost"/> puts it back at its old place in `shade`. The HUD keeps every other
    /// element. Code that looks up modal content by name from the HUD root must therefore also search the modal itself
    /// while it is hosted (CityHud does; panels constructed with the modal as their root need nothing).
    ///
    /// Cost while stowed: the document's GameObject is inactive, so the panel has no tree and draws nothing; the texture
    /// keeps its last frame for the collapse and is released when the collapse has finished (<see cref="ReleaseTexture"/>).
    public sealed class AnchorSurface : IDisposable
    {
        public const string HostName = "anchor-host";
        public const string HostedClass = "anchor-hosted";
        /// Always on #anchor-host, for the shell's workspace rules.
        public const string WorkspaceClass = "anchor-workspace";
        public const string StylePath = "Interface/AnchorHost";
        /// Above the HUD panel (CityPanel.asset: 0), so the surface wins the pointer where it lies over the HUD.
        public const float SortingOrder = 10;
        /// HUD root classes that change the hosted applications' look and are copied onto #anchor-host. `compact` (HUD
        /// root narrower than 1780 units) is always on there instead, because the workspace is always that narrow.
        static readonly string[] MirroredClasses = { "lattice-large-text", "small-window" };
        const string CompactClass = "compact";

        readonly GameObject documentObject;
        readonly UIDocument document;
        readonly PanelSettings settings;
        readonly StyleSheet hostStyle;
        readonly VisualElement host;
        readonly Func<Vector2, Vector2> screenToTexture;
        VisualElement modal, homeParent;
        int homeIndex = -1;
        RenderTexture texture, idleTarget;
        Vector2 logicalSize;
        // Keyboard focus recovery (see Tick).
        VisualElement lastFocused;
        GameObject workspaceSelectable;
        bool refocusPending;
        int blurFrame = -1;

        public bool Ready => settings != null;
        public bool Hosted { get; private set; }
        public VisualElement Modal => Hosted ? modal : null;
        public VisualElement HostElement => host;
        public RenderTexture Texture => texture;
        public Vector2Int TextureSize => texture ? new Vector2Int(texture.width, texture.height) : Vector2Int.zero;
        /// The logical panel size (units) the last <see cref="EnsureTexture"/> asked for.
        public Vector2 LogicalSize => logicalSize;
        public IPanel Panel => document && document.isActiveAndEnabled ? document.rootVisualElement?.panel : null;
        public VisualElement Root => document && document.isActiveAndEnabled ? document.rootVisualElement : null;

        /// The panel's size in panel units (its root's layout once laid out; the requested logical size before that).
        public Vector2 PanelSize()
        {
            var panel = Panel;
            var size = panel != null ? panel.visualTree.layout.size : Vector2.zero;
            if (size.x > 1 && size.y > 1 && !float.IsNaN(size.x) && !float.IsNaN(size.y)) return size;
            // SHOT-v2 PANEL: 870 x 563 units (the surface's aspect 1.544).
            return logicalSize.x > 1 ? logicalSize : new Vector2(870, 563);
        }

        public AnchorSurface(Transform parent, UIDocument hudDocument, Func<Vector2, Vector2> screenToTexture)
        {
            this.screenToTexture = screenToTexture;
            var source = hudDocument ? hudDocument.panelSettings : null;
            if (source == null) return;
            // A copy of the HUD's settings, so the theme, text settings and atlas settings come along.
            settings = UnityEngine.Object.Instantiate(source);
            settings.name = "Anchor workspace panel";
            settings.sortingOrder = SortingOrder;
            settings.targetTexture = IdleTarget();
            settings.clearColor = false;
            settings.colorClearValue = new Color(0, 0, 0, 0);
            settings.clearDepthStencil = false;
            settings.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            settings.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            settings.match = .5f;
            hostStyle = Resources.Load<StyleSheet>(StylePath);
            if (!hostStyle) Debug.LogWarning("Anchor host styles missing: Resources/" + StylePath + ".uss");

            documentObject = new GameObject("Anchor workspace");
            documentObject.transform.SetParent(parent, false);
            documentObject.SetActive(false);
            document = documentObject.AddComponent<UIDocument>();
            document.panelSettings = settings;

            host = new VisualElement { name = HostName, pickingMode = PickingMode.Ignore };
            host.AddToClassList(WorkspaceClass);
            host.AddToClassList(CompactClass);
            host.style.position = Position.Absolute;
            host.style.left = 0; host.style.top = 0; host.style.right = 0; host.style.bottom = 0;
            host.RegisterCallback<FocusInEvent>(OnFocusIn);
            host.RegisterCallback<FocusOutEvent>(OnFocusOut);
        }

        /// A 16 x 16 target the settings point at whenever the workspace is not hosted. A panel whose settings have no
        /// target texture is a screen overlay; one that outlived its document (UI Toolkit disposes empty panels later)
        /// must never draw over the game, and the real texture keeps its last frame for the collapse.
        RenderTexture IdleTarget()
        {
            if (!idleTarget)
            {
                idleTarget = new RenderTexture(16, 16, 0, RenderTextureFormat.ARGB32) { name = "Anchor workspace (idle)" };
                idleTarget.Create();
            }
            return idleTarget;
        }

        /// Makes (or remakes) the render texture at the given size and sets the panel's logical size (units). sRGB
        /// colour, 24-bit depth with stencil (UI Toolkit masks use stencil), mip maps for the glow and minification,
        /// trilinear, anisotropic 8. The settings scale with the screen size from a reference resolution equal to the
        /// logical size, so the texture always holds exactly that many units, whatever its resolution.
        public bool EnsureTexture(Vector2Int size, Vector2 logical)
        {
            if (!Ready || size.x < 16 || size.y < 16) return false;
            int panelWidth = Mathf.Max(64, Mathf.RoundToInt(logical.x)), panelHeight = Mathf.Max(64, Mathf.RoundToInt(logical.y));
            logicalSize = new Vector2(panelWidth, panelHeight);
            if (settings.referenceResolution.x != panelWidth || settings.referenceResolution.y != panelHeight)
                settings.referenceResolution = new Vector2Int(panelWidth, panelHeight);
            if (texture && texture.width == size.x && texture.height == size.y) return false;
            var old = texture;
            var descriptor = new RenderTextureDescriptor(size.x, size.y, RenderTextureFormat.ARGB32, 24)
            {
                sRGB = true, useMipMap = true, autoGenerateMips = true, msaaSamples = 1
            };
            texture = new RenderTexture(descriptor)
            {
                name = "Anchor workspace", filterMode = FilterMode.Trilinear, anisoLevel = 8, wrapMode = TextureWrapMode.Clamp
            };
            texture.Create();
            if (Hosted) settings.targetTexture = texture;
            if (old) { old.Release(); UnityEngine.Object.Destroy(old); }
            return true;
        }

        /// Frees the panel texture once the projection has collapsed (not while hosted: the panel draws into it).
        public void ReleaseTexture()
        {
            if (Hosted || !texture) return;
            if (settings && settings.targetTexture == texture) settings.targetTexture = IdleTarget();
            texture.Release();
            UnityEngine.Object.Destroy(texture);
            texture = null;
        }

        /// Moves the HUD's modal into this panel. hudRoot is the HUD document's root, whose style sheets (and those of
        /// every ancestor of the modal) are copied so the applications keep their look.
        public bool Host(VisualElement hudModal, VisualElement hudRoot)
        {
            if (!Ready || hudModal == null || !texture) return false;
            if (Hosted && modal == hudModal) { MirrorClasses(hudRoot); return true; }
            settings.targetTexture = texture;
            settings.clearColor = true;
            settings.clearDepthStencil = true;
            if (!documentObject.activeSelf) documentObject.SetActive(true);
            var root = document.rootVisualElement;
            if (root == null) { documentObject.SetActive(false); Idle(); return false; }
            // Reapplied on every activation: the panel may be a new one.
            settings.SetScreenToPanelSpaceFunction(screenToTexture);
            root.pickingMode = PickingMode.Ignore;
            root.style.position = Position.Absolute;
            root.style.left = 0; root.style.top = 0; root.style.right = 0; root.style.bottom = 0;
            CopyStyleSheets(hudModal, hudRoot, root);
            if (hostStyle && !root.styleSheets.Contains(hostStyle)) root.styleSheets.Add(hostStyle);
            if (host.parent != root) root.Add(host);
            MirrorClasses(hudRoot);
            modal = hudModal;
            homeParent = modal.parent;
            homeIndex = homeParent != null ? homeParent.IndexOf(modal) : -1;
            host.Add(modal);
            modal.AddToClassList(HostedClass);
            Hosted = true;
            lastFocused = null; workspaceSelectable = null; refocusPending = false;
            return true;
        }

        /// Puts the modal back where it was in the HUD document and switches this panel off.
        public void Unhost()
        {
            if (!Hosted) return;
            Hosted = false;
            if (modal != null)
            {
                modal.RemoveFromClassList(HostedClass);
                if (homeParent != null) homeParent.Insert(Mathf.Clamp(homeIndex, 0, homeParent.childCount), modal);
                else modal.RemoveFromHierarchy();
            }
            modal = null; homeParent = null; homeIndex = -1;
            lastFocused = null; workspaceSelectable = null; refocusPending = false;
            host.RemoveFromHierarchy();
            if (documentObject && documentObject.activeSelf) documentObject.SetActive(false);
            Idle();
        }

        /// No clears and the idle target: a panel left behind draws nothing anywhere that matters.
        void Idle()
        {
            if (!settings) return;
            settings.clearColor = false;
            settings.clearDepthStencil = false;
            settings.targetTexture = IdleTarget();
        }

        /// Every frame while hosted (AnchorController.LateUpdate): keeps the mirrored layout classes in step with the HUD
        /// root (the window can change size while an application is open) and recovers keyboard focus.
        ///
        /// Focus: keys reach a runtime panel only while the EventSystem has it selected. A click that lands on the HUD
        /// panel (a pickable HUD label, or anywhere before the pointer is accepted) selects the HUD panel instead, and its
        /// PanelEventHandler.OnDeselect blurs this one (com.unity.ugui PanelEventHandler.cs:110-113), leaving arrows,
        /// Enter and Tab with nothing to act on. When this panel loses focus to nothing while the EventSystem has moved
        /// its selection elsewhere, the element that had focus gets it back on the next frame. A blur inside the panel
        /// (code calling Blur, a click on something that takes no focus) leaves the selection here and is left alone.
        public void Tick(VisualElement hudRoot)
        {
            if (!Hosted) return;
            MirrorClasses(hudRoot);
            var panel = Panel;
            var focused = panel?.focusController?.focusedElement as VisualElement;
            var selected = EventSystem.current ? EventSystem.current.currentSelectedGameObject : null;
            // With an element focused in this panel the EventSystem has this panel's object selected (UI Toolkit selects
            // it from the panel's focus callback); remember which object that is.
            if (focused != null && selected) workspaceSelectable = selected;
            if (!refocusPending || Time.frameCount <= blurFrame) return;
            refocusPending = false;
            if (focused != null || !workspaceSelectable || selected == workspaceSelectable) return;
            var target = lastFocused;
            if (target == null || modal == null || !modal.Contains(target) || !target.focusable || !target.canGrabFocus || !CityHud.IsDisplayedIn(target)) return;
            target.Focus();
        }

        void OnFocusIn(FocusInEvent e)
        {
            lastFocused = e.target as VisualElement;
            refocusPending = false;
        }

        void OnFocusOut(FocusOutEvent e)
        {
            if (e.relatedTarget != null) return;
            refocusPending = true;
            blurFrame = Time.frameCount;
        }

        static void CopyStyleSheets(VisualElement hudModal, VisualElement hudRoot, VisualElement into)
        {
            var sheets = new List<StyleSheet>();
            // Up to the HUD document's root, not the panel above it: the panel's theme comes with the cloned settings.
            for (var e = hudModal.parent; e != null; e = e.parent)
            {
                Collect(e, sheets);
                if (e == hudRoot) break;
            }
            if (hudRoot != null) Collect(hudRoot, sheets);
            // Outermost first, as the HUD document applies them.
            for (int i = sheets.Count - 1; i >= 0; i--)
                if (sheets[i] && !into.styleSheets.Contains(sheets[i])) into.styleSheets.Add(sheets[i]);
        }

        static void Collect(VisualElement e, List<StyleSheet> sheets)
        {
            for (int i = e.styleSheets.count - 1; i >= 0; i--)
            {
                var sheet = e.styleSheets[i];
                if (sheet && !sheets.Contains(sheet)) sheets.Add(sheet);
            }
        }

        void MirrorClasses(VisualElement hudRoot)
        {
            if (hudRoot == null) return;
            foreach (var c in MirroredClasses) host.EnableInClassList(c, hudRoot.ClassListContains(c));
        }

        /// The focused element of this panel, or null.
        public VisualElement Focused => Panel?.focusController?.focusedElement as VisualElement;

        public void Dispose()
        {
            Unhost();
            if (settings) { settings.SetScreenToPanelSpaceFunction((Func<Vector2, Vector2>)null); UnityEngine.Object.Destroy(settings); }
            if (documentObject) UnityEngine.Object.Destroy(documentObject);
            if (texture) { texture.Release(); UnityEngine.Object.Destroy(texture); texture = null; }
            if (idleTarget) { idleTarget.Release(); UnityEngine.Object.Destroy(idleTarget); idleTarget = null; }
        }
    }
}
