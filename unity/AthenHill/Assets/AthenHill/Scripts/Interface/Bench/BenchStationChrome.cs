using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Shared station modal chrome for the recipe window (CityState.Fabricator) and Lattice Jack (CityState.Grid).
 /// Scopes all visual changes strictly to `.bench-modal` (`.fab-modal` / `.grid-modal`) so other modal states
 /// (Dialogue, Shop, Stash, Loot, Rest, Paused, Settings, Anchor apps) are untouched.
 public sealed class BenchStationChrome
 {
  readonly VisualElement root, shade, modal, heading, footer;
  readonly Label titleLabel, subtitleLabel, noticeLabel, footerRight;
  readonly Button closeButton;
  readonly GameSession session;

  CutFrame outerFrame, innerFrame;
  AshfallIcon headerIcon;
  VisualElement closeHint, footerHints, noticeRow;
  AshfallIcon noticeIcon;
  BenchUiKit.FocusChrome closeFocus;
  LatticeGridPresenter gridPresenter;

  CityState lastState = CityState.Boot;
  bool subscribed, built;
  AshfallTween unfoldTween;

  public BenchStationChrome(VisualElement root, GameSession session)
  {
   this.root = root;
   this.session = session;
   if (root == null || session == null) return;
   shade = root.Q("shade");
   modal = root.Q("modal");
   if (modal == null) return;
   heading = modal.Q(className: "modal-heading");
   titleLabel = modal.Q<Label>("modal-title");
   subtitleLabel = modal.Q<Label>("modal-subtitle");
   closeButton = modal.Q<Button>("close");
   noticeLabel = modal.Q<Label>("modal-notice");
   footer = modal.Q(className: "modal-footer");
   footerRight = modal.Q<Label>("modal-footer-right");

   gridPresenter = new LatticeGridPresenter(root, modal, session);

   // Register after CityHud.Start finishes wiring session.Changed so Sync runs right after CityHud.Refresh.
   root.schedule.Execute(() =>
   {
    if (!subscribed && session)
    {
     subscribed = true;
     session.Changed += Sync;
    }
    Sync();
   });
   // Smoothly update Grid progress / arcs during the 1.25s connection sequence without touching CityHud.cs.
   root.schedule.Execute(Tick).Every(16);
  }

  void EnsureBuilt()
  {
   if (built || modal == null) return;
   built = true;

   // Double CutFrame station shell (SPEC 1.4 & 3.4): outer cyan 2px + marks + notch, inner 4px inset edge light.
   outerFrame = new CutFrame
   {
    name = "bench-frame-outer",
    Cuts = "28 12 28 12",
    LineWeight = AshfallTokens.Line.Emphasis,
    Tone = "cyan",
    Fill = "bg-panel-deep",
    Marks = true,
    MarkLength = 18f,
    MarkTone = "cyan-bright",
    Notch = 520f,
    NotchDepth = 8f,
    pickingMode = PickingMode.Ignore
   };
   outerFrame.AddToClassList("bench-frame-outer");

   innerFrame = new CutFrame
   {
    name = "bench-frame-inner",
    Cuts = "25 9 25 9",
    LineWeight = AshfallTokens.Line.Hairline,
    Tone = "cyan-dim/0.7",
    Fill = "bg-raised",
    Notch = 518f,
    NotchDepth = 8f,
    pickingMode = PickingMode.Ignore
   };
   innerFrame.AddToClassList("bench-frame-inner");

   modal.Insert(0, innerFrame);
   modal.Insert(0, outerFrame);

   if (heading != null)
   {
    headerIcon = new AshfallIcon("bench")
    {
     name = "bench-header-icon",
     Tone = "cyan",
     LineWeight = AshfallTokens.Line.Regular,
     pickingMode = PickingMode.Ignore
    };
    headerIcon.AddToClassList("bench-header-icon");
    heading.Insert(0, headerIcon);
   }

   if (closeButton != null)
   {
    closeHint = BenchUiKit.MakeHint("Close", false, "Esc");
    closeHint.name = "bench-close-hint";
    closeHint.AddToClassList("bench-close-hint");
    closeButton.Add(closeHint);
    closeFocus = new BenchUiKit.FocusChrome(closeButton, isHint: true);
   }

   if (noticeLabel != null && noticeLabel.parent != null)
   {
    noticeRow = new VisualElement { name = "bench-notice-row", pickingMode = PickingMode.Ignore };
    noticeRow.AddToClassList("bench-notice-row");
    noticeIcon = new AshfallIcon("info")
    {
     name = "bench-notice-icon",
     Tone = "cyan",
     LineWeight = AshfallTokens.Line.Regular,
     pickingMode = PickingMode.Ignore
    };
    noticeIcon.AddToClassList("bench-notice-icon");
    noticeRow.Add(noticeIcon);
    // Insert right before noticeLabel; USS positions it beside noticeLabel only in .bench-modal.
    int idx = noticeLabel.parent.IndexOf(noticeLabel);
    noticeLabel.parent.Insert(idx, noticeRow);
   }

   if (footer != null)
   {
    footerHints = new VisualElement { name = "bench-footer-hints", pickingMode = PickingMode.Ignore };
    footerHints.AddToClassList("bench-footer-hints");
    footer.Add(footerHints);
   }
  }

  public void Sync()
  {
   if (root == null || modal == null || session == null) return;
   var state = session.State;
   bool isFab = state == CityState.Fabricator;
   bool isGrid = state == CityState.Grid;
   bool active = isFab || isGrid;

   if (active) EnsureBuilt();

   modal.EnableInClassList("bench-modal", active);
   modal.EnableInClassList("fab-modal", isFab);
   modal.EnableInClassList("grid-modal", isGrid);
   shade?.EnableInClassList("bench-shade", active);

   if (!built) { lastState = state; return; }

   if (outerFrame != null) outerFrame.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (innerFrame != null) innerFrame.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (headerIcon != null) headerIcon.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (closeHint != null) closeHint.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (footerHints != null) footerHints.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;

   bool noticeVisible = active && noticeLabel != null && noticeLabel.style.display != DisplayStyle.None && !string.IsNullOrEmpty(noticeLabel.text);
   if (noticeRow != null) noticeRow.style.display = noticeVisible ? DisplayStyle.Flex : DisplayStyle.None;

   if (active)
   {
    float notch = isGrid ? 420f : 520f;
    if (outerFrame != null) outerFrame.Notch = notch;
    if (innerFrame != null) innerFrame.Notch = notch - 2f;

    if (headerIcon != null)
    {
     if (isGrid) headerIcon.Icon = "terminal";
     else
     {
      var st = session.ActiveStation;
      bool armour = st != null && (string.Equals(st.stationId, "station_armour_bench", StringComparison.Ordinal) ||
       (st.title != null && st.title.IndexOf("Armour", StringComparison.OrdinalIgnoreCase) >= 0));
      headerIcon.Icon = armour ? "armour" : "bench";
     }
    }

    if (titleLabel != null)
    {
     // Upper-case station heading on screen per SPEC 1.4 & 3.4 while keeping CityHud.cs untouched.
     string upper = (titleLabel.text ?? "").ToUpperInvariant();
     if (titleLabel.text != upper) titleLabel.text = upper;
    }

    RebuildFooterHints(isFab);
   }

   gridPresenter?.Sync(isGrid);

   if (active && lastState != state)
   {
    PlayOpenUnfold();
    if (isGrid) gridPresenter?.OnOpened();
   }
   else if (!active && (lastState == CityState.Fabricator || lastState == CityState.Grid))
   {
    unfoldTween?.Stop();
    if (modal != null) { modal.style.opacity = StyleKeyword.Null; modal.style.scale = StyleKeyword.Null; }
   }

   lastState = state;
  }

  bool footerWasFab, footerBuilt;
  void RebuildFooterHints(bool isFab)
  {
   if (footerHints == null || (footerBuilt && footerWasFab == isFab)) return;
   footerBuilt = true;
   footerWasFab = isFab;
   footerHints.Clear();
   if (isFab)
   {
    footerHints.Add(BenchUiKit.MakeHint("Schematic", false, "↑", "↓"));
    footerHints.Add(BenchUiKit.MakeHint("Actions", false, "→"));
    footerHints.Add(BenchUiKit.MakeHint("Next", false, "Tab"));
    footerHints.Add(BenchUiKit.MakeHint("Confirm", false, "Enter"));
   }
   else
   {
    footerHints.Add(BenchUiKit.MakeHint("Select", false, "Tab"));
    footerHints.Add(BenchUiKit.MakeHint("Confirm", false, "Enter"));
   }
  }

  void PlayOpenUnfold()
  {
   if (modal == null || modal.panel == null) return;
   unfoldTween ??= new AshfallTween(
    modal,
    t => modal.style.opacity = t,
    () => { modal.style.opacity = StyleKeyword.Null; modal.style.scale = StyleKeyword.Null; },
    t => { float s = Mathf.Lerp(0.985f, 1f, t); modal.style.scale = new Scale(new Vector3(s, s, 1f)); });
   unfoldTween.Play(AshfallTokens.Motion.PanelUnfold);
  }

  void Tick()
  {
   if (session == null || root?.panel == null) return;
   if (session.State == CityState.Grid) gridPresenter?.Tick();
  }
 }
}
