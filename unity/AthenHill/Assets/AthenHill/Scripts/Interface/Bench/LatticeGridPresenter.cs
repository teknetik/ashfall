using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// Presentation presenter for the Lattice Jack sector overlay (CityState.Grid, boards j1-j4).
 /// Restyles #grid-panel on the Ashfall design kit with flanking ArcSegments, LineMeter, RULES 2.2
 /// focus (2.5px cyan-bright bar replacing waypoint + Bracket + bg-raised), mint linked state,
 /// and RULES 3 unavailable sector lock + amber reason.
 public sealed class LatticeGridPresenter
 {
  readonly VisualElement root, modal, gridPanel, tunnel, nodesContainer;
  readonly Label statusLabel, selectionLabel;
  readonly ProgressBar legacyProgress;
  readonly GameSession session;

  ArcSegments arcLeft, arcRight;
  VisualElement statusRow, selectionRow;
  AshfallIcon statusIcon, selectionIcon;
  LineMeter progressMeter;

  readonly List<NodeRow> rows = new List<NodeRow>();
  readonly List<Button> extraButtons = new List<Button>();
  bool built, rowsRevealed;

  sealed class NodeRow
  {
   public Button Button;
   public CutFrame Frame;
   public BenchUiKit.FocusChrome Focus;
   public AshfallIcon Waypoint;
   public Label NameLabel;
   public Label DescLabel;
   public VisualElement LinkedMarks;
   public VisualElement ReasonRow;
   public AshfallIcon ReasonIcon;
   public Label ReasonLabel;
   public string DestId;
   public bool Linked;
   public bool Unavailable;
  }

  public LatticeGridPresenter(VisualElement root, VisualElement modal, GameSession session)
  {
   this.root = root;
   this.modal = modal;
   this.session = session;
   gridPanel = root?.Q("grid-panel");
   if (gridPanel == null) return;
   statusLabel = gridPanel.Q<Label>("grid-status");
   tunnel = gridPanel.Q("tunnel");
   legacyProgress = gridPanel.Q<ProgressBar>("grid-progress");
   nodesContainer = gridPanel.Q("grid-nodes");
   selectionLabel = gridPanel.Q<Label>("grid-selection");
  }

  void EnsureBuilt()
  {
   if (built || gridPanel == null || modal == null) return;
   built = true;

   // Flanking ArcSegments 12px outside the panel (SPEC 3.4: rings 2, weights 1 2, ring-gap 12, 14 blocks, halo=true).
   arcLeft = new ArcSegments
   {
    name = "grid-arc-left",
    Side = ArcSide.Left,
    Rings = 2,
    RingWeights = "1 2",
    RingGap = 12f,
    Blocks = 14,
    BlockGap = 4f,
    Value = 0f,
    Tone = "cyan-dim",
    BlockTone = "cyan",
    EmptyTone = "cyan-faint",
    Halo = true,
    pickingMode = PickingMode.Ignore
   };
   arcLeft.AddToClassList("grid-arc");
   arcLeft.AddToClassList("grid-arc--left");

   arcRight = new ArcSegments
   {
    name = "grid-arc-right",
    Side = ArcSide.Right,
    Rings = 2,
    RingWeights = "1 2",
    RingGap = 12f,
    Blocks = 14,
    BlockGap = 4f,
    Value = 0f,
    Tone = "cyan-dim",
    BlockTone = "cyan",
    EmptyTone = "cyan-faint",
    Halo = true,
    pickingMode = PickingMode.Ignore
   };
   arcRight.AddToClassList("grid-arc");
   arcRight.AddToClassList("grid-arc--right");

   modal.Add(arcLeft);
   modal.Add(arcRight);

   // Status row: link 20 + grid-status.
   if (statusLabel != null && statusLabel.parent == gridPanel)
   {
    statusRow = new VisualElement { name = "grid-status-row", pickingMode = PickingMode.Ignore };
    statusRow.AddToClassList("grid-status-row");
    statusIcon = new AshfallIcon("link") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    statusIcon.AddToClassList("grid-status-icon");
    int idx = gridPanel.IndexOf(statusLabel);
    gridPanel.Insert(idx, statusRow);
    statusRow.Add(statusIcon);
    statusRow.Add(statusLabel);
   }

   // Progress LineMeter replacing legacy ProgressBar visually (legacy stays in tree for compatibility).
   if (legacyProgress != null && legacyProgress.parent == gridPanel)
   {
    progressMeter = new LineMeter
    {
     name = "grid-progress-meter",
     Value = 0f,
     Thickness = 4f,
     Tick = true,
     Animate = false,
     Tone = "cyan",
     TrackTone = "cyan-faint",
     TickTone = "cyan-bright",
     Low = 0f,
     Critical = 0f,
     pickingMode = PickingMode.Ignore
    };
    progressMeter.AddToClassList("grid-progress-meter");
    int idx = gridPanel.IndexOf(legacyProgress);
    gridPanel.Insert(idx, progressMeter);
   }

   // Selection line row: info/check 16 + grid-selection.
   if (selectionLabel != null && selectionLabel.parent == gridPanel)
   {
    selectionRow = new VisualElement { name = "grid-selection-row", pickingMode = PickingMode.Ignore };
    selectionRow.AddToClassList("grid-selection-row");
    selectionIcon = new AshfallIcon("info") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    selectionIcon.AddToClassList("grid-selection-icon");
    int idx = gridPanel.IndexOf(selectionLabel);
    gridPanel.Insert(idx, selectionRow);
    selectionRow.Add(selectionIcon);
    selectionRow.Add(selectionLabel);
   }

   // Bind existing node0..2 buttons.
   for (int i = 0; i < 3; i++)
   {
    var btn = nodesContainer?.Q<Button>("node" + i);
    if (btn != null) rows.Add(BuildNodeRow(btn, i));
   }
  }

  NodeRow BuildNodeRow(Button btn, int index)
  {
   // Defensively clear any stale child labels (e.g. legacy node{i}-name/desc) so only one styled row exists.
   btn.Clear();
   btn.text = "";
   btn.AddToClassList("grid-node-row");
   var row = new NodeRow { Button = btn };

   row.Frame = new CutFrame
   {
    Cuts = "8 0 8 0",
    LineWeight = AshfallTokens.Line.Hairline,
    Tone = "cyan-dim",
    Fill = "bg-cell",
    pickingMode = PickingMode.Ignore
   };
   row.Frame.AddToClassList("grid-node-frame");
   btn.Add(row.Frame);

   var body = new VisualElement { pickingMode = PickingMode.Ignore };
   body.AddToClassList("grid-node-body");
   btn.Add(body);

   var markSlot = new VisualElement { pickingMode = PickingMode.Ignore };
   markSlot.AddToClassList("grid-node-mark");
   body.Add(markSlot);

   row.Waypoint = new AshfallIcon("waypoint") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   row.Waypoint.AddToClassList("grid-node-waypoint");
   markSlot.Add(row.Waypoint);

   var copy = new VisualElement { pickingMode = PickingMode.Ignore };
   copy.AddToClassList("grid-node-copy");
   body.Add(copy);

   row.NameLabel = new Label { name = $"node{index}-name", pickingMode = PickingMode.Ignore };
   row.NameLabel.AddToClassList("af-title");
   row.NameLabel.AddToClassList("grid-node-name");
   copy.Add(row.NameLabel);

   row.DescLabel = new Label { name = $"node{index}-desc", pickingMode = PickingMode.Ignore };
   row.DescLabel.AddToClassList("af-body");
   row.DescLabel.AddToClassList("af-wrap");
   row.DescLabel.AddToClassList("grid-node-desc");
   copy.Add(row.DescLabel);

   row.LinkedMarks = new VisualElement { pickingMode = PickingMode.Ignore };
   row.LinkedMarks.AddToClassList("grid-node-linked");
   row.LinkedMarks.style.display = DisplayStyle.None;
   var linkIco = new AshfallIcon("link") { Tone = "mint", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   linkIco.AddToClassList("grid-linked-icon");
   var checkIco = new AshfallIcon("check") { Tone = "mint", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   checkIco.AddToClassList("grid-linked-icon");
   row.LinkedMarks.Add(linkIco);
   row.LinkedMarks.Add(checkIco);
   body.Add(row.LinkedMarks);

   // RULES 2.2: 2.5 x 20 cyan-bright bar in place of waypoint (x 18 inside mark slot), Bracket 8/1/cyan inset -3.
   row.Focus = new BenchUiKit.FocusChrome(btn, false, 18f, 8f, -3f, _ => UpdateNodeAppearance(row));

   // RULES 3: Unavailable reason directly under the row (hidden unless unavailable).
   row.ReasonRow = new VisualElement { name = $"node{index}-reason", pickingMode = PickingMode.Ignore };
   row.ReasonRow.AddToClassList("bench-reason-row");
   row.ReasonRow.AddToClassList("grid-node-reason");
   row.ReasonRow.style.display = DisplayStyle.None;
   row.ReasonIcon = new AshfallIcon("lock") { Tone = "amber-text", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   row.ReasonIcon.AddToClassList("bench-reason-icon");
   row.ReasonLabel = new Label { pickingMode = PickingMode.Ignore };
   row.ReasonLabel.AddToClassList("bench-reason-text");
   row.ReasonLabel.AddToClassList("af-tone-amber-text");
   row.ReasonRow.Add(row.ReasonIcon);
   row.ReasonRow.Add(row.ReasonLabel);

   if (nodesContainer != null)
   {
    int idx = nodesContainer.IndexOf(btn);
    nodesContainer.Insert(idx + 1, row.ReasonRow);
   }

   return row;
  }

  public void OnOpened()
  {
   rowsRevealed = false;
  }

  public void Sync(bool active)
  {
   if (gridPanel == null) return;
   if (active) EnsureBuilt();
   if (!built) return;

   if (arcLeft != null) arcLeft.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (arcRight != null) arcRight.style.display = active ? DisplayStyle.Flex : DisplayStyle.None;
   if (!active) return;

   float p = Mathf.Clamp01(session.GridProgress);
   if (progressMeter != null) progressMeter.Value = p;
   if (arcLeft != null) arcLeft.Value = p;
   if (arcRight != null) arcRight.Value = p;

   bool ready = p >= 1f;
   bool hasLink = !string.IsNullOrEmpty(session.selectedDestination);
   if (selectionIcon != null)
   {
    selectionIcon.Icon = hasLink ? "check" : "info";
    selectionIcon.Tone = hasLink ? "mint" : "cyan";
   }
   if (selectionLabel != null)
   {
    selectionLabel.EnableInClassList("grid-selection--linked", hasLink);
   }

   SyncDestinations(ready);

   if (ready && !rowsRevealed && nodesContainer != null && nodesContainer.panel != null)
   {
    rowsRevealed = true;
    PlayRowReveal();
   }
  }

  void SyncDestinations(bool ready)
  {
   var targets = session.GridDestinations;
   bool combatBlocked = !LatticeTerminalLogic.CanUseTerminal(LatticeTerminalLogic.AnyDroidEngaged(), out var combatReason);

   // Ensure extra fast-travel buttons exist if unlocked Berms relays are present (targets.Count > 3).
   while (rows.Count < targets.Count)
   {
    int index = rows.Count;
    var btn = new Button(() => session.SelectDestination(index)) { name = "node" + index };
    nodesContainer?.Add(btn);
    extraButtons.Add(btn);
    rows.Add(BuildNodeRow(btn, index));
   }

   for (int i = 0; i < rows.Count; i++)
   {
    var row = rows[i];
    if (i >= targets.Count)
    {
     row.Button.style.display = DisplayStyle.None;
     row.ReasonRow.style.display = DisplayStyle.None;
     continue;
    }

    var target = targets[i];
    row.DestId = target.id;
    row.Button.style.display = DisplayStyle.Flex;
    // Empty button text so two-level child labels carry the visual (SPEC 3.2).
    if (!string.IsNullOrEmpty(row.Button.text)) row.Button.text = "";

    string upperName = (target.name ?? "").ToUpperInvariant();
    if (row.NameLabel.text != upperName) row.NameLabel.text = upperName;
    if (row.DescLabel.text != (target.description ?? "")) row.DescLabel.text = target.description ?? "";

    bool unavailable = false;
    string unavailableReason = null;
    if (target.isFastTravel)
    {
     if (combatBlocked) { unavailable = true; unavailableReason = combatReason; }
     else if (!session.IsTerminalUnlocked(target.terminalId)) { unavailable = true; unavailableReason = "That Outer Berms relay is offline."; }
    }

    row.Unavailable = unavailable;
    row.Linked = !unavailable && string.Equals(session.selectedDestination, target.id, StringComparison.Ordinal);

    row.Button.SetEnabled(ready && !unavailable);
    row.Button.focusable = ready && !unavailable;
    row.ReasonRow.style.display = ready && unavailable && !string.IsNullOrEmpty(unavailableReason) ? DisplayStyle.Flex : DisplayStyle.None;
    if (unavailableReason != null && row.ReasonLabel.text != unavailableReason) row.ReasonLabel.text = unavailableReason;

    UpdateNodeAppearance(row);
   }
  }

  void UpdateNodeAppearance(NodeRow row)
  {
   bool focused = row.Focus.Focused && !row.Unavailable;
   row.Button.EnableInClassList("grid-node--linked", row.Linked);
   row.Button.EnableInClassList("grid-node--unavailable", row.Unavailable);

   if (row.Unavailable)
   {
    // RULES 3: 0.45 opacity, lock icon replacing waypoint, no focus bar/brackets.
    row.Waypoint.Icon = "lock";
    row.Waypoint.Tone = "white-dim";
    row.Waypoint.style.display = DisplayStyle.Flex;
    row.LinkedMarks.style.display = DisplayStyle.None;
    row.Frame.Tone = "cyan-dim";
    row.Frame.Fill = "bg-cell";
    row.Frame.LineWeight = AshfallTokens.Line.Hairline;
    return;
   }

   // RULES 2.2: Focus bar takes waypoint's place when focused.
   row.Waypoint.Icon = "waypoint";
   row.Waypoint.Tone = row.Linked ? "mint" : "cyan";
   row.Waypoint.style.display = focused ? DisplayStyle.None : DisplayStyle.Flex;

   row.LinkedMarks.style.display = row.Linked ? DisplayStyle.Flex : DisplayStyle.None;

   if (row.Linked)
   {
    row.Frame.Tone = "mint";
    row.Frame.LineWeight = AshfallTokens.Line.Emphasis;
    row.Frame.Fill = "bg-raised";
   }
   else if (focused)
   {
    row.Frame.Tone = "cyan";
    row.Frame.LineWeight = AshfallTokens.Line.Hairline;
    row.Frame.Fill = "bg-raised";
   }
   else
   {
    row.Frame.Tone = "cyan-dim";
    row.Frame.LineWeight = AshfallTokens.Line.Hairline;
    row.Frame.Fill = "bg-cell";
   }
  }

  void PlayRowReveal()
  {
   if (AshfallMotion.ReducedMotion) return;
   for (int i = 0; i < rows.Count; i++)
   {
    var r = rows[i];
    if (r.Button.style.display == DisplayStyle.None) continue;
    int delayMs = i * 40;
    r.Button.style.opacity = 0f;
    r.Button.schedule.Execute(() =>
    {
     AshfallMotion.Tween(r.Button, AshfallTokens.Motion.NoticeIn,
      t => r.Button.style.opacity = t,
      () => r.Button.style.opacity = StyleKeyword.Null);
    }).StartingIn(delayMs);
   }
  }

  public void Tick()
  {
   if (!built || session == null) return;
   float p = Mathf.Clamp01(session.GridProgress);
   if (progressMeter != null) progressMeter.Value = p;
   if (arcLeft != null) arcLeft.Value = p;
   if (arcRight != null) arcRight.Value = p;
  }
 }
}
