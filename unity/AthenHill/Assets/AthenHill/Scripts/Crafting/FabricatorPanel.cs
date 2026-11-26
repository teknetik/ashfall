using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 // THESIS: The Warden field fabricator as a station workbench console (boards r1-r11, RULES 1-4).
 // STORY: choose a schematic, see what you have against what it needs, fabricate or build by hand, then fit it and watch the numbers move.
 // FORM: three scrolling columns (schematics | the selected schematic | weapon condition, actions, slots and stats).
 // TIMED (3 Oct 2026): Fabricate starts the bench timer for a schematic with a craft time; progress bar, time left and Cancel appear below
 // the held actions (focus moves to Cancel). Esc / closing the window cancels.
 // KEYBOARD: the schematic list is one Tab stop. Only the selected schematic can take focus, so Tab never passes through (and never changes)
 // the selection: Tab goes list -> Pin -> lock buttons -> actions -> weapon actions -> slot cards -> Close.
 public sealed class FabricatorPanel
 {
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly VisualElement root, list, inputs, slots, stats;
  readonly ScrollView listScroll, detailScroll, pistolScroll;
  readonly Label title, description, reason, pistolTitle;
  readonly Button craft, fit, remove, cancel, overhaul, build, pin;
  readonly VisualElement progress, progressFill;
  readonly Label progressLabel;
  readonly LineMeter progressMeter;

  // Kit presentation elements (boards r1-r11)
  readonly BenchStationChrome stationChrome;
  readonly Label kickerLabel, titleDisplay, descBody, descMod, descConds;
  readonly VisualElement lockedTag, heroArtFrame, heroArtIcon, heroArtLock;
  readonly VisualElement magazineBox, magazineCover;
  readonly Label magazineTitle, magazineRecipes;
  readonly VisualElement reasonRow;
  readonly AshfallIcon reasonIcon;
  readonly Label weaponNameLabel, conditionLabel;
  readonly LineMeter conditionMeter;
  readonly VisualElement conditionTags;

  readonly BenchUiKit.StationButton pinVisual, buildVisual, craftVisual, fitVisual, removeVisual, overhaulVisual, cancelVisual;

  string progressText;
  float progressShown = -1;
  string lastHeroIconClass, lastMagIconClass;

  sealed class RecipeRowVisual
  {
   public Button Button;
   public CutFrame Frame;
   public BenchUiKit.FocusChrome Focus;
   public Label NameLabel;
   public AshfallIcon StateIcon;
   public Label StateLabel;
   public bool Selected;
  }

  sealed class SlotCardVisual
  {
   public Button Button;
   public CutFrame Frame;
   public BenchUiKit.FocusChrome Focus;
   public VisualElement ArtImage;
   public AshfallIcon FallbackIcon;
   public Label SlotLabel;
   public Label ModLabel;
   public string LastIconClass;
   public bool Selected;
  }

  readonly Dictionary<string, Button> recipeButtons = new Dictionary<string, Button>();
  readonly Dictionary<string, RecipeRowVisual> recipeRows = new Dictionary<string, RecipeRowVisual>();
  readonly Dictionary<string, Button> slotButtons = new Dictionary<string, Button>();
  readonly Dictionary<string, SlotCardVisual> slotCards = new Dictionary<string, SlotCardVisual>();
  readonly List<(StatLabel label, Label current, Label preview, Label delta, AshfallIcon deltaIcon)> statRows =
   new List<(StatLabel, Label, Label, Label, AshfallIcon)>();
  readonly List<string> order = new List<string>();
  bool built;
  string slotsWeapon;

  public string Selected { get; private set; }
  /// Schematics in list order (the order ↑/↓ walks).
  public IReadOnlyList<string> Order => order;
  CraftingModel Model => crafting ? crafting.Model : null;

  WeaponLoadout LoadoutFor(CraftRecipe recipe)
  {
   var model = Model; if (model == null) return null;
   var mod = recipe != null ? model.Loadout.Modifier(recipe.outputItemId) : null;
   return model.GetLoadout(recipe?.requiresWeaponId) ?? model.GetLoadout(recipe?.outputWeaponId) ?? model.GetLoadout(mod?.weaponIds?.FirstOrDefault()) ?? model.Loadout;
  }
  WeaponLoadout SelectedLoadout => LoadoutFor(Recipe);

  public FabricatorPanel(VisualElement root, GameSession session, CraftingSession crafting)
  {
   this.root = root; this.session = session; this.crafting = crafting;
   list = root.Q("fab-recipe-list"); inputs = root.Q("fabricator-ingredients"); slots = root.Q("fab-slots"); stats = root.Q("fab-stats");
   title = root.Q<Label>("fabricator-recipe"); description = root.Q<Label>("fab-description"); reason = root.Q<Label>("fab-reason"); pistolTitle = root.Q<Label>("fabricator-stat");
   craft = root.Q<Button>("fabricator-craft"); fit = root.Q<Button>("fabricator-fit"); remove = root.Q<Button>("fabricator-remove");
   progress = root.Q("fab-progress"); progressFill = root.Q("fab-progress-fill"); progressLabel = root.Q<Label>("fab-progress-label"); cancel = root.Q<Button>("fabricator-cancel");

   // Shared station modal chrome (Fabricator + Grid), scoped to .bench-modal.
   stationChrome = new BenchStationChrome(root, session);

   // ---- Column 1: Schematics ScrollView inside CutFrame ----
   var recipesCol = root.Q("fab-recipes");
   if (recipesCol != null && list != null)
   {
    var listFrame = new CutFrame
    {
     name = "fab-list-frame",
     Cuts = "6",
     LineWeight = AshfallTokens.Line.Hairline,
     Tone = "cyan-faint",
     Fill = "bg-cell",
     pickingMode = PickingMode.Ignore
    };
    listFrame.AddToClassList("fab-list-frame");
    listScroll = new ScrollView { name = "fab-list-scroll" };
    BenchUiKit.StyleScrollView(listScroll);
    listScroll.AddToClassList("fab-list-scroll");
    int idx = recipesCol.IndexOf(list);
    if (idx >= 0) recipesCol.Insert(idx, listFrame); else recipesCol.Add(listFrame);
    listFrame.Add(listScroll);
    listScroll.Add(list);
    UiNavigation.KeepFocusVisible(listScroll);
   }

   // ---- Column 2: Detail ScrollView with kicker, title+pin row, hero art + description, magazine block, inputs, actions, progress, reason ----
   var detailCol = root.Q("fab-detail");
   var actionsRow = detailCol?.Q(className: "fab-actions");

   pin = new Button(TogglePin) { name = "fab-pin", text = "Pin recipe" };
   pin.AddToClassList("recipe-pin");

   // Build-by-hand button before Fabricate (SPEC 1.2 / CONTRACT B).
   build = new Button(BuildByHand) { name = "fabricator-build", text = "Build by hand" };
   build.AddToClassList(craft.GetClasses().FirstOrDefault(c => c != "unity-button") ?? "unity-button");
   if (craft.parent != null) craft.parent.Insert(craft.parent.IndexOf(craft), build);
   build.style.display = DisplayStyle.None; build.focusable = false;

   // Overhaul button alongside Remove (both moved into fab-pistol before fab-slots; preserves exact tab order!).
   overhaul = new Button(Overhaul) { name = "fabricator-overhaul", text = "Overhaul weapon" };
   overhaul.AddToClassList(remove.GetClasses().FirstOrDefault(c => c != "unity-button") ?? "unity-button");

   craft.clicked += Craft; fit.clicked += Fit; remove.clicked += Remove;
   if (cancel != null) { cancel.clicked += Cancel; cancel.focusable = false; }

   // Detail header: kicker + title row (hidden fabricator-recipe + uppercase display + Locked chip + Pin button).
   kickerLabel = new Label { name = "fab-kicker", pickingMode = PickingMode.Ignore };
   kickerLabel.AddToClassList("af-caption"); kickerLabel.AddToClassList("af-tone-grey"); kickerLabel.AddToClassList("fab-kicker");

   var titleRow = new VisualElement { name = "fab-title-row", pickingMode = PickingMode.Ignore };
   titleRow.AddToClassList("fab-title-row");
   titleDisplay = new Label { name = "fab-title-display", pickingMode = PickingMode.Ignore };
   titleDisplay.AddToClassList("af-heading"); titleDisplay.AddToClassList("af-glow-white"); titleDisplay.AddToClassList("af-wrap"); titleDisplay.AddToClassList("fab-title-display");

   lockedTag = new VisualElement { name = "fab-locked-tag", pickingMode = PickingMode.Ignore };
   lockedTag.AddToClassList("fab-locked-tag");
   var lockedTagIcon = new AshfallIcon("lock") { Tone = "grey", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   lockedTagIcon.AddToClassList("fab-locked-tag-icon");
   var lockedTagLabel = new Label("Locked") { pickingMode = PickingMode.Ignore };
   lockedTagLabel.AddToClassList("af-caption"); lockedTagLabel.AddToClassList("af-tone-grey");
   lockedTag.Add(lockedTagIcon); lockedTag.Add(lockedTagLabel);
   lockedTag.style.display = DisplayStyle.None;

   // Hero block: item picture (132 x 112 CutFrame) beside description (body white-dim, mod summary cyan, conditions grey).
   var heroRow = new VisualElement { name = "fab-hero", pickingMode = PickingMode.Ignore };
   heroRow.AddToClassList("fab-hero");

   heroArtFrame = new CutFrame
   {
    name = "fab-art",
    Cuts = "6",
    LineWeight = AshfallTokens.Line.Hairline,
    Tone = "cyan-dim",
    Fill = "bg-cell",
    pickingMode = PickingMode.Ignore
   };
   heroArtFrame.AddToClassList("fab-art");
   heroArtIcon = new VisualElement { name = "fab-art-image", pickingMode = PickingMode.Ignore };
   heroArtIcon.AddToClassList("fab-art-image");
   heroArtFrame.Add(heroArtIcon);
   heroArtLock = new AshfallIcon("lock") { name = "fab-art-lock", Tone = "grey", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   heroArtLock.AddToClassList("fab-art-lock");
   heroArtLock.style.display = DisplayStyle.None;
   heroArtFrame.Add(heroArtLock);

   var descStack = new VisualElement { name = "fab-desc-stack", pickingMode = PickingMode.Ignore };
   descStack.AddToClassList("fab-desc-stack");
   descBody = new Label { name = "fab-desc-body", pickingMode = PickingMode.Ignore };
   descBody.AddToClassList("af-body"); descBody.AddToClassList("af-wrap"); descBody.AddToClassList("af-tone-white-dim"); descBody.AddToClassList("fab-desc-body");
   descMod = new Label { name = "fab-desc-mod", pickingMode = PickingMode.Ignore };
   descMod.AddToClassList("af-body"); descMod.AddToClassList("af-wrap"); descMod.AddToClassList("af-tone-cyan"); descMod.AddToClassList("fab-desc-mod");
   descConds = new Label { name = "fab-desc-conds", pickingMode = PickingMode.Ignore };
   descConds.AddToClassList("af-body"); descConds.AddToClassList("af-wrap"); descConds.AddToClassList("af-tone-grey"); descConds.AddToClassList("fab-desc-conds");
   descStack.Add(descBody); descStack.Add(descMod); descStack.Add(descConds);
   heroRow.Add(heroArtFrame); heroRow.Add(descStack);

   // Magazine block (VERIFY-1 default #8, board r4).
   magazineBox = new VisualElement { name = "fab-magazine", pickingMode = PickingMode.Ignore };
   magazineBox.AddToClassList("fab-magazine");
   magazineBox.style.display = DisplayStyle.None;
   magazineCover = new VisualElement { name = "fab-magazine-cover", pickingMode = PickingMode.Ignore };
   magazineCover.AddToClassList("fab-magazine-cover");
   var magCopy = new VisualElement { pickingMode = PickingMode.Ignore };
   magCopy.AddToClassList("fab-magazine-copy");
   magazineTitle = new Label { name = "fab-magazine-title", pickingMode = PickingMode.Ignore };
   magazineTitle.AddToClassList("af-caption"); magazineTitle.AddToClassList("af-tone-grey");
   magazineRecipes = new Label { name = "fab-magazine-recipes", pickingMode = PickingMode.Ignore };
   magazineRecipes.AddToClassList("af-body"); magazineRecipes.AddToClassList("af-wrap"); magazineRecipes.AddToClassList("af-tone-white-dim");
   magCopy.Add(magazineTitle); magCopy.Add(magazineRecipes);
   magazineBox.Add(magazineCover); magazineBox.Add(magCopy);

   // Progress block upgrade: clock icon + LineMeter alongside hidden legacy track/fill.
   if (progress != null)
   {
    var progressHead = new VisualElement { name = "fab-progress-head", pickingMode = PickingMode.Ignore };
    progressHead.AddToClassList("fab-progress-head");
    var clockIcon = new AshfallIcon("clock") { Tone = "cyan-bright", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    clockIcon.AddToClassList("fab-progress-icon");
    if (progressLabel != null)
    {
     progressLabel.AddToClassList("af-body");
     progressLabel.AddToClassList("af-wrap");
     progressHead.Add(clockIcon);
     progressHead.Add(progressLabel);
    }
    progress.Insert(0, progressHead);

    var progressRow = progress.Q(className: "fab-progress-row");
    progressMeter = new LineMeter
    {
     name = "fab-progress-meter",
     Value = 0f,
     Thickness = 4f,
     Tick = true,
     Animate = false,
     Tone = "cyan-bright",
     TrackTone = "cyan-faint",
     TickTone = "cyan-bright",
     Low = 0f,
     Critical = 0f,
     pickingMode = PickingMode.Ignore
    };
    progressMeter.AddToClassList("fab-progress-meter");
    if (progressRow != null) progressRow.Insert(0, progressMeter);
   }

   // Reason row (RULES 3: icon 16 + 6 gap + 16px Text-500 wrapping reason label).
   reasonRow = new VisualElement { name = "fab-reason-row", pickingMode = PickingMode.Ignore };
   reasonRow.AddToClassList("bench-reason-row");
   reasonRow.AddToClassList("fab-reason-row");
   reasonIcon = new AshfallIcon("info") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
   reasonIcon.AddToClassList("bench-reason-icon");
   reasonRow.Add(reasonIcon);

   // Assemble detail ScrollView while preserving exact child order and element names.
   if (detailCol != null)
   {
    detailScroll = new ScrollView { name = "fab-detail-scroll" };
    BenchUiKit.StyleScrollView(detailScroll);
    detailScroll.AddToClassList("fab-detail-scroll");
    var existing = detailCol.Children().ToList();
    detailCol.Add(detailScroll);

    detailScroll.Add(kickerLabel);
    if (title != null)
    {
     title.style.display = DisplayStyle.None; // exact title-case text kept for tests; titleDisplay renders uppercase.
     titleRow.Add(title);
    }
    titleRow.Add(titleDisplay);
    titleRow.Add(lockedTag);
    titleRow.Add(pin);
    detailScroll.Add(titleRow);

    if (description != null)
    {
     description.style.display = DisplayStyle.None; // full text kept for TimedCraftingTests; heroRow shows styled split.
     detailScroll.Add(description);
    }
    detailScroll.Add(heroRow);
    detailScroll.Add(magazineBox);

    foreach (var child in existing)
    {
     if (child == title || child == description || child == reason) continue;
     detailScroll.Add(child);
    }
    if (reason != null)
    {
     reason.AddToClassList("bench-reason-text");
     reasonRow.Add(reason);
     detailScroll.Add(reasonRow);
    }
    UiNavigation.KeepFocusVisible(detailScroll);
   }
   else if (title != null && title.parent != null)
   {
    title.parent.Insert(title.parent.IndexOf(title) + 1, pin);
   }

   // ---- Column 3: Weapon ScrollView with split condition header, Remove + Overhaul row, slots, stats ----
   var pistolCol = root.Q("fab-pistol");
   weaponNameLabel = new Label { name = "fab-weapon-name", pickingMode = PickingMode.Ignore };
   weaponNameLabel.AddToClassList("af-label"); weaponNameLabel.AddToClassList("af-tone-white"); weaponNameLabel.AddToClassList("fab-weapon-name");

   var condRow = new VisualElement { name = "fab-condition-row", pickingMode = PickingMode.Ignore };
   condRow.AddToClassList("fab-condition-row");
   conditionLabel = new Label { name = "fab-condition", pickingMode = PickingMode.Ignore };
   conditionLabel.AddToClassList("af-caption"); conditionLabel.AddToClassList("fab-condition");
   conditionMeter = new LineMeter
   {
    name = "fab-condition-meter",
    Value = 1f,
    Thickness = 4f,
    Tick = false,
    Animate = false,
    Tone = "mint",
    TrackTone = "cyan-faint",
    Low = 0.5f,
    Critical = 0f,
    LowTone = "amber",
    pickingMode = PickingMode.Ignore
   };
   conditionMeter.AddToClassList("fab-condition-meter");
   condRow.Add(conditionLabel); condRow.Add(conditionMeter);

   conditionTags = new VisualElement { name = "fab-condition-tags", pickingMode = PickingMode.Ignore };
   conditionTags.AddToClassList("fab-condition-tags");

   var weaponActions = new VisualElement { name = "fab-weapon-actions", pickingMode = PickingMode.Ignore };
   weaponActions.AddToClassList("fab-weapon-actions");
   // Move fabricator-remove and fabricator-overhaul into fab-pistol right before fab-slots (SPEC 1.2; tab order unchanged!).
   if (remove != null) weaponActions.Add(remove);
   weaponActions.Add(overhaul);

   if (pistolCol != null)
   {
    pistolScroll = new ScrollView { name = "fab-pistol-scroll" };
    BenchUiKit.StyleScrollView(pistolScroll);
    pistolScroll.AddToClassList("fab-pistol-scroll");
    var existing = pistolCol.Children().ToList();
    pistolCol.Add(pistolScroll);

    if (pistolTitle != null)
    {
     pistolTitle.style.display = DisplayStyle.None; // exact uppercase string kept for WeaponConditionTests:226!
     pistolScroll.Add(pistolTitle);
    }
    pistolScroll.Add(weaponNameLabel);
    pistolScroll.Add(condRow);
    pistolScroll.Add(conditionTags);
    pistolScroll.Add(weaponActions);

    foreach (var child in existing)
    {
     if (child == pistolTitle) continue;
     pistolScroll.Add(child);
    }
    UiNavigation.KeepFocusVisible(pistolScroll);
   }
   else if (remove?.parent != null)
   {
    remove.parent.Add(overhaul);
   }

   // ---- Style action buttons with CutFrame + RULES 2.2 focus + RULES 3 disabled ----
   pinVisual = new BenchUiKit.StationButton(pin, "4", 5f, 16f);
   buildVisual = new BenchUiKit.StationButton(build, "6 0 6 0", 6f, 20f);
   craftVisual = new BenchUiKit.StationButton(craft, "6 0 6 0", 6f, 20f);
   fitVisual = new BenchUiKit.StationButton(fit, "6 0 6 0", 6f, 16f);
   removeVisual = new BenchUiKit.StationButton(remove, "6 0 6 0", 6f, 16f);
   overhaulVisual = new BenchUiKit.StationButton(overhaul, "6 0 6 0", 6f, 16f);
   if (cancel != null) cancelVisual = new BenchUiKit.StationButton(cancel, "6 0 6 0", 6f, 16f);

   if (crafting) crafting.CraftFinished += OnCraftFinished;
   root.schedule.Execute(() => UpdateProgress(Time.time)).Every(100);
   list.RegisterCallback<NavigationMoveEvent>(ListNavigate, TrickleDown.TrickleDown);
  }

  void Build()
  {
   var model = Model; if (model == null || built) return;
   built = true; list.Clear(); slots.Clear(); stats.Clear(); recipeButtons.Clear(); recipeRows.Clear(); slotButtons.Clear(); slotCards.Clear(); statRows.Clear(); order.Clear();

   foreach (RecipeGroup group in Enum.GetValues(typeof(RecipeGroup)))
   {
    var recipes = model.Data.recipes.Where(r => r.group == group).ToList(); if (recipes.Count == 0) continue;
    var groupRow = new VisualElement { pickingMode = PickingMode.Ignore };
    groupRow.AddToClassList("fab-group-row");
    var heading = new Label(model.Data.GroupName(group).ToUpperInvariant()) { pickingMode = PickingMode.Ignore };
    heading.AddToClassList("small"); heading.AddToClassList("fab-group"); heading.AddToClassList("af-caption"); heading.AddToClassList("af-tone-cyan");
    var rule = new VisualElement { pickingMode = PickingMode.Ignore };
    rule.AddToClassList("fab-group-rule");
    groupRow.Add(heading); groupRow.Add(rule);
    list.Add(groupRow);

    foreach (var r in recipes)
    {
     var id = r.id;
     var b = new Button(() => Choose(id)) { name = "fab-recipe-" + id, focusable = false };
     b.AddToClassList("fab-recipe");

     var frame = new CutFrame { Cuts = "4", LineWeight = 0f, Tone = "cyan", Fill = "#00000000", pickingMode = PickingMode.Ignore };
     frame.AddToClassList("fab-recipe-frame");
     b.Add(frame);

     var name = new Label(r.name) { pickingMode = PickingMode.Ignore };
     name.AddToClassList("fab-recipe-name"); name.AddToClassList("af-body");
     b.Add(name);

     var badge = new VisualElement { pickingMode = PickingMode.Ignore };
     badge.AddToClassList("fab-recipe-badge");
     var stateIcon = new AshfallIcon("lock") { Tone = "grey", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
     stateIcon.AddToClassList("fab-recipe-state-icon");
     var state = new Label { pickingMode = PickingMode.Ignore };
     state.AddToClassList("fab-recipe-state"); state.AddToClassList("af-caption");
     badge.Add(stateIcon); badge.Add(state);
     b.Add(badge);

     var rowVisual = new RecipeRowVisual
     {
      Button = b,
      Frame = frame,
      NameLabel = name,
      StateIcon = stateIcon,
      StateLabel = state
     };
     rowVisual.Focus = new BenchUiKit.FocusChrome(b, false, 4f, 8f, -3f, _ => ApplyRecipeRowFrame(rowVisual));

     list.Add(b);
     recipeButtons[id] = b;
     recipeRows[id] = rowVisual;
     order.Add(id);
    }
   }

   BuildSlots();

   var header = new VisualElement { pickingMode = PickingMode.Ignore };
   header.AddToClassList("fab-stat-row"); header.AddToClassList("fab-stat-header");
   header.Add(Cell("STAT", "fab-stat-name", "af-caption", "af-tone-grey"));
   header.Add(Cell("NOW", "fab-stat-cell", "fab-stat-now", "af-caption", "af-tone-grey"));
   header.Add(Cell("WITH MOD", "fab-stat-cell", "fab-stat-preview", "af-caption", "af-tone-grey"));
   header.Add(Cell("CHANGE", "fab-stat-cell", "fab-stat-delta", "af-caption", "af-tone-grey"));
   foreach (var l in header.Children()) l.AddToClassList("small");
   stats.Add(header);

   foreach (var stat in model.Data.statLabels ?? new StatLabel[0])
   {
    if (stat == null || WeaponStats.IndexOf(stat.stat) < 0) continue;
    var row = new VisualElement { pickingMode = PickingMode.Ignore }; row.AddToClassList("fab-stat-row");
    var name = Cell(stat.label, "fab-stat-name", "af-body", "af-tone-white-dim");
    var current = Cell("", "fab-stat-cell", "fab-stat-now", "af-data", "af-tone-white");
    var preview = Cell("", "fab-stat-cell", "fab-stat-preview", "af-data", "af-tone-cyan");

    var deltaBox = new VisualElement { pickingMode = PickingMode.Ignore };
    deltaBox.AddToClassList("fab-stat-delta-box");
    var delta = Cell("", "fab-stat-cell", "fab-stat-delta", "af-data");
    var deltaIcon = new AshfallIcon("check") { Tone = "mint", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    deltaIcon.AddToClassList("fab-stat-delta-icon");
    deltaIcon.style.display = DisplayStyle.None;
    deltaBox.Add(delta); deltaBox.Add(deltaIcon);

    row.Add(name); row.Add(current); row.Add(preview); row.Add(deltaBox);
    stats.Add(row);
    statRows.Add((stat, current, preview, delta, deltaIcon));
   }
  }

  void ApplyRecipeRowFrame(RecipeRowVisual row)
  {
   bool focused = row.Focus != null && row.Focus.Focused;
   if (row.Selected)
   {
    row.Frame.LineWeight = AshfallTokens.Line.Regular;
    row.Frame.Tone = "cyan";
    row.Frame.Fill = "bg-raised";
   }
   else if (focused)
   {
    row.Frame.LineWeight = 0f;
    row.Frame.Fill = "bg-raised";
   }
   else
   {
    row.Frame.LineWeight = 0f;
    row.Frame.Fill = "#00000000";
   }
  }

  void BuildSlots()
  {
   var model = Model; var loadout = SelectedLoadout;
   if (loadout == null || slotsWeapon == loadout.WeaponId) return;
   slotsWeapon = loadout.WeaponId; slots.Clear(); slotButtons.Clear(); slotCards.Clear();

   foreach (var slot in loadout.Slots)
   {
    var s = slot;
    var b = new Button(() => SelectSlot(s)) { name = "fab-slot-" + slot };
    b.AddToClassList("fab-slot");

    var frame = new CutFrame
    {
     Cuts = "6 0 6 0",
     LineWeight = AshfallTokens.Line.Hairline,
     Tone = "cyan-dim",
     Fill = "bg-cell",
     pickingMode = PickingMode.Ignore
    };
    frame.AddToClassList("fab-slot-frame");
    b.Add(frame);

    var artBox = new VisualElement { name = "fab-slot-art", pickingMode = PickingMode.Ignore };
    artBox.AddToClassList("fab-slot-art");
    var artImage = new VisualElement { pickingMode = PickingMode.Ignore };
    artImage.AddToClassList("fab-slot-art-img");
    var fallbackIcon = new AshfallIcon(BenchUiKit.SlotIconFor(slot)) { Tone = "cyan-dim", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
    fallbackIcon.AddToClassList("fab-slot-fallback-icon");
    artBox.Add(artImage); artBox.Add(fallbackIcon);
    b.Add(artBox);

    var copy = new VisualElement { pickingMode = PickingMode.Ignore };
    copy.AddToClassList("fab-slot-copy");
    var label = new Label(model.Data.SlotName(slot).ToUpperInvariant()) { pickingMode = PickingMode.Ignore };
    label.AddToClassList("small"); label.AddToClassList("fab-slot-label"); label.AddToClassList("af-caption"); label.AddToClassList("af-tone-cyan");
    var mod = new Label { pickingMode = PickingMode.Ignore };
    mod.AddToClassList("fab-slot-mod"); mod.AddToClassList("af-body");
    copy.Add(label); copy.Add(mod);
    b.Add(copy);

    var card = new SlotCardVisual
    {
     Button = b,
     Frame = frame,
     ArtImage = artImage,
     FallbackIcon = fallbackIcon,
     SlotLabel = label,
     ModLabel = mod
    };
    card.Focus = new BenchUiKit.FocusChrome(b, false, 4f, 8f, -3f, _ => ApplySlotCardFrame(card));

    slots.Add(b);
    slotButtons[slot] = b;
    slotCards[slot] = card;
   }
  }

  void ApplySlotCardFrame(SlotCardVisual card)
  {
   bool focused = card.Focus != null && card.Focus.Focused;
   if (card.Selected)
   {
    card.Frame.LineWeight = AshfallTokens.Line.Regular;
    card.Frame.Tone = "cyan";
    card.Frame.Fill = "bg-raised";
   }
   else if (focused)
   {
    card.Frame.LineWeight = AshfallTokens.Line.Hairline;
    card.Frame.Tone = "cyan";
    card.Frame.Fill = "bg-raised";
   }
   else
   {
    card.Frame.LineWeight = AshfallTokens.Line.Hairline;
    card.Frame.Tone = "cyan-dim";
    card.Frame.Fill = "bg-cell";
   }
  }

  static Label Cell(string text, params string[] classes)
  {
   var l = new Label(text) { pickingMode = PickingMode.Ignore };
   foreach (var c in classes) l.AddToClassList(c);
   return l;
  }

  /// Called when the fabricator opens: picks the current field order's part (or the last choice) and focuses it.
  public void Opened()
  {
   Build(); if (Model == null) return;
   var orders = session.GetComponent<FieldOrders>();
   var target = orders && orders.Ready ? orders.Progress.RecipeFor(Model, orders.Progress.Current) : null;
   string pick = Model.PinnedRecipeId is string pinnedId && recipeButtons.ContainsKey(pinnedId) ? pinnedId
    : target != null && Model.Knows(target.id) ? target.id
    : Selected != null && recipeButtons.ContainsKey(Selected) ? Selected
    : order.FirstOrDefault(Model.Knows) ?? order.FirstOrDefault();
   if (pick != null) { Selected = null; Select(pick); }
   stationChrome?.Sync();
   if (listScroll != null) listScroll.scrollOffset = Vector2.zero;
   if (detailScroll != null) detailScroll.scrollOffset = Vector2.zero;
   if (pistolScroll != null) pistolScroll.scrollOffset = Vector2.zero;

   Focusable focusTarget = build != null && build.enabledSelf && build.style.display != DisplayStyle.None ? build
    : craft.enabledSelf ? craft
    : fit.enabledSelf ? fit
    : SelectedButton;
   if (focusTarget != null) craft.schedule.Execute(focusTarget.Focus);
  }

  Button SelectedButton => Selected != null && recipeButtons.TryGetValue(Selected, out var b) ? b : null;

  /// Changes the selected schematic (explicit list navigation, click or Enter, a slot card, or opening the window).
  public void Select(string recipeId)
  {
   if (recipeId == null || Selected == recipeId || built && !recipeButtons.ContainsKey(recipeId)) return;
   Selected = recipeId;
   if (detailScroll != null) detailScroll.scrollOffset = Vector2.zero;
   Refresh();
  }

  /// ↑/↓ in the list: one schematic per press, stopping at the ends. Returns false when already at that end.
  public bool Move(int delta)
  {
   int i = order.IndexOf(Selected); if (i < 0) return false;
   int next = UiNavigation.ListStep(i, order.Count, delta);
   if (next == i) return false;
   Select(order[next]); FocusSelected(); return true;
  }

  /// Click / Enter on a schematic: select it, then move to its first available action.
  public void Choose(string recipeId) { Select(recipeId); FocusAction(); }

  void SelectSlot(string slot)
  {
   var model = Model; if (model == null) return;
   var loadout = SelectedLoadout; var fitted = loadout.Fitted(slot);
   var recipe = fitted != null
    ? model.Data.recipes.FirstOrDefault(r => r.outputItemId == fitted)
    : model.Data.recipes.FirstOrDefault(r => model.Knows(r.id) && loadout.Accepts(loadout.Modifier(r.outputItemId)) && loadout.Modifier(r.outputItemId)?.slot == slot);
   if (recipe != null) { Select(recipe.id); FocusSelected(); }
  }

  void FocusSelected() { var b = SelectedButton; if (b != null) { b.focusable = true; b.Focus(); } }

  /// Where an action hands focus: the first enabled action, else the selected schematic.
  public Focusable ActionFocus => crafting && crafting.Job != null && cancel != null ? cancel
   : build != null && build.enabledSelf && build.style.display != DisplayStyle.None ? build
   : craft.enabledSelf ? craft
   : fit.enabledSelf ? fit
   : remove.enabledSelf ? remove
   : SelectedButton;

  void FocusAction() { var f = ActionFocus; if (f == SelectedButton) FocusSelected(); else f?.Focus(); }

  void ListNavigate(NavigationMoveEvent e)
  {
   switch (e.direction)
   {
    case NavigationMoveEvent.Direction.Up: Move(-1); break;
    case NavigationMoveEvent.Direction.Down: Move(1); break;
    case NavigationMoveEvent.Direction.Right: FocusAction(); break;
    case NavigationMoveEvent.Direction.Left: break;
    default: return;
   }
   UiNavigation.Consume(e, list);
  }

  CraftRecipe Recipe => Model?.Recipe(Selected);
  CraftModifier Mod => Recipe != null ? Model.Loadout.Modifier(Recipe.outputItemId) : null;

  public void BuildByHand() { var r = Recipe; if (r != null && crafting) crafting.OpenAssembly(session.ActiveStation, r.id); }

  public void Craft()
  {
   var r = Recipe; if (r == null) return;
   if (!crafting.Craft(r.id, out _)) return;
   if (crafting.Job != null) AfterAction(cancel); else AfterAction(Mod != null ? fit : craft);
  }

  public void Cancel() { if (crafting.CancelCraft()) AfterAction(craft); }

  void OnCraftFinished(CraftJob job, bool ok, string reason)
  {
   if (session.State != CityState.Fabricator || Model == null) { Refresh(); return; }
   if (!ok) { if (reason != "cancelled") AfterAction(craft); return; }
   if (job != null && recipeButtons.ContainsKey(job.recipeId)) Select(job.recipeId);
   AfterAction(Mod != null ? fit : craft);
  }

  public void UpdateProgress(float now)
  {
   if (progress == null) return;
   var job = crafting ? crafting.Job : null; var model = Model;
   bool busy = job != null && model != null;
   var display = busy ? DisplayStyle.Flex : DisplayStyle.None;
   if (progress.style.display != display) progress.style.display = display;
   if (!busy) { progressShown = -1; progressText = null; return; }
   float p = job.Progress(now); if (session.reducedMotion) p = Mathf.Floor(p * 10) / 10f;
   if (!Mathf.Approximately(p, progressShown))
   {
    progressShown = p;
    progressFill.style.width = Length.Percent(p * 100);
    if (progressMeter != null) progressMeter.Value = p;
   }
   var text = $"Fabricating the {CraftingText.ItemName(model, model.Recipe(job.recipeId)?.outputItemId)} · {CraftingText.Duration(job.Remaining(now))} left";
   if (text != progressText) { progressText = text; progressLabel.text = text; }
  }

  public float ProgressShown => progressShown;
  public string ProgressText => progressText;

  public void Overhaul() { var l = SelectedLoadout; if (l != null && crafting.Overhaul(l.WeaponId, out _)) AfterAction(null); }
  public void Fit() { var r = Recipe; if (r != null && crafting.Fit(SelectedLoadout.WeaponId, r.outputItemId, out _)) AfterAction(null); }
  public void Remove() { var m = Mod; if (m != null && crafting.Remove(SelectedLoadout.WeaponId, m.slot, out _)) AfterAction(fit); }

  public Focusable FocusAfterAction { get; private set; }
  void AfterAction(Button preferred)
  {
   Refresh();
   Focusable target = preferred != null && preferred.enabledSelf ? preferred : SelectedButton;
   if (target is Button b && b == SelectedButton) b.focusable = true;
   FocusAfterAction = target;
   if (target != null) craft.schedule.Execute(target.Focus);
  }

  void TogglePin()
  {
   if (Recipe == null) return;
   bool pinned = Model.PinnedRecipeId == Recipe.id;
   if (Model.SetPinnedRecipe(pinned ? null : Recipe.id)) Refresh();
  }

  public void Refresh()
  {
   var model = Model;
   if (model == null) { title.text = "The fabricator is still starting up."; titleDisplay.text = title.text.ToUpperInvariant(); return; }
   Build(); BuildSlots();
   var loadout = SelectedLoadout;
   var pack = session.Shop;
   var job = crafting ? crafting.Job : null; bool busy = job != null;
   if (cancel != null)
   {
    cancel.focusable = busy; cancel.SetEnabled(busy);
    cancelVisual?.Sync("Cancel", null, busy, primary: false, active: false, amber: true);
   }
   UpdateProgress(Time.time);

   foreach (var pair in recipeButtons)
   {
    var r = model.Recipe(pair.Key);
    bool known = model.Knows(r.id);
    bool ready = known && model.CanCraft(r.id, session.ActiveStationId, out _);
    bool onBench = model.OnBenchRecipe(r.id);
    var mod = model.Loadout.Modifier(r.outputItemId);
    bool isFitted = mod != null && LoadoutFor(r).Fitted(mod.slot) == r.outputItemId;
    int carried = pack.Quantity(r.outputItemId);
    bool selected = pair.Key == Selected;
    bool working = busy && job.recipeId == r.id;
    bool isPinned = model.PinnedRecipeId == r.id;

    pair.Value.EnableInClassList("locked", !known);
    pair.Value.EnableInClassList("ready", ready);
    pair.Value.EnableInClassList("selected", selected);
    pair.Value.EnableInClassList("fitted", isFitted);
    pair.Value.EnableInClassList("working", working);
    pair.Value.focusable = selected;

    string tagText = isPinned ? "Pinned" : working ? "Working" : onBench ? "On the bench" : !known ? "Locked" : isFitted ? "Fitted" : ready ? (model.NeedsHandMade(r.id) ? "By hand" : "Ready") : carried > 0 ? $"×{carried}" : "";
    if (recipeRows.TryGetValue(pair.Key, out var rv))
    {
     rv.Selected = selected;
     rv.StateLabel.text = tagText;
     SyncRecipeTagIcon(rv, isPinned, working, onBench, known, isFitted, ready, model.NeedsHandMade(r.id), carried);
     ApplyRecipeRowFrame(rv);
    }
    else
    {
     pair.Value.Q<Label>(className: "fab-recipe-state").text = tagText;
    }

    float seconds = model.CraftSeconds(r.id);
    pair.Value.tooltip = !known ? CraftingText.Reason("recipe_locked", model, r) : r.name + (seconds > 0 ? $" · {CraftingText.Duration(seconds)} at the bench" : "");
   }

   foreach (var pair in slotButtons)
   {
    var item = loadout.Fitted(pair.Key);
    bool slotSel = Mod != null && Mod.slot == pair.Key;
    pair.Value.EnableInClassList("empty", item == null);
    pair.Value.EnableInClassList("selected", slotSel);

    if (slotCards.TryGetValue(pair.Key, out var card))
    {
     card.Selected = slotSel;
     card.ModLabel.text = item != null ? CraftingText.WithQuality(model, item, loadout.Quality(pair.Key)) : "Empty";
     card.ModLabel.EnableInClassList("af-tone-grey", item == null);
     card.ModLabel.EnableInClassList("af-tone-white", item != null);

     string iconClass = item != null ? model.Item(item)?.icon : null;
     if (!string.IsNullOrEmpty(card.LastIconClass)) card.ArtImage.RemoveFromClassList(card.LastIconClass);
     card.LastIconClass = iconClass;
     if (!string.IsNullOrEmpty(iconClass))
     {
      card.ArtImage.AddToClassList(iconClass);
      card.ArtImage.style.display = DisplayStyle.Flex;
      card.FallbackIcon.style.display = DisplayStyle.None;
     }
     else
     {
      card.ArtImage.style.display = DisplayStyle.None;
      card.FallbackIcon.style.display = DisplayStyle.Flex;
     }
     ApplySlotCardFrame(card);
    }
    else
    {
     pair.Value.Q<Label>(className: "fab-slot-mod").text = item != null ? CraftingText.WithQuality(model, item, loadout.Quality(pair.Key)) : "Empty";
    }
   }

   // Weapon header: keep fabricator-stat intact (hidden) for WeaponConditionTests; populate split weapon header.
   string condRaw = loadout.HasCondition ? CraftingText.Condition(loadout, model) : "";
   pistolTitle.text = loadout.WeaponName.ToUpperInvariant() + (loadout.HasCondition ? " · " + condRaw.ToUpperInvariant() : "");
   weaponNameLabel.text = loadout.WeaponName.ToUpperInvariant();
   SyncWeaponCondition(loadout, condRaw);

   if (overhaul != null)
   {
    bool can = loadout.HasCondition && model.CanOverhaul(loadout.WeaponId, session.ActiveStationId, out _);
    overhaul.style.display = loadout.HasCondition ? DisplayStyle.Flex : DisplayStyle.None;
    overhaul.SetEnabled(can && !busy);
    overhaul.tooltip = loadout.HasCondition ? $"Restores the {loadout.WeaponName}'s condition and best condition. Costs {CraftingText.OverhaulCost(model)}." : "";
    overhaulVisual?.Sync(overhaul.text, null, can && !busy);
   }

   var recipe = Recipe; var selectedMod = Mod;
   var focused = inputs.focusController?.focusedElement as VisualElement;
   string focusedLock = focused != null && inputs.Contains(focused) ? focused.name : null;
   inputs.Clear();
   pin.focusable = recipe != null && model.Knows(recipe.id);
   pin.style.display = pin.focusable ? DisplayStyle.Flex : DisplayStyle.None;

   if (recipe == null)
   {
    title.text = "Choose a schematic."; titleDisplay.text = title.text.ToUpperInvariant();
    kickerLabel.text = ""; description.text = ""; descBody.text = ""; descMod.text = ""; descConds.text = "";
    reason.text = ""; reasonRow.style.display = DisplayStyle.None;
    lockedTag.style.display = DisplayStyle.None; magazineBox.style.display = DisplayStyle.None;
    craft.SetEnabled(false); fit.SetEnabled(false); remove.SetEnabled(false); ShowBuild(false, false);
    craftVisual?.Sync("Fabricate", "craft", false, primary: true);
    fitVisual?.Sync("Fit to weapon", null, false);
    removeVisual?.Sync("Remove", null, false);
    FillStats(model, null);
    return;
   }

   float craftSeconds = model.CraftSeconds(recipe.id);
   var output = model.Item(recipe.outputItemId);
   bool knownRecipe = model.Knows(recipe.id);
   bool pinned = model.PinnedRecipeId == recipe.id;

   kickerLabel.text = model.Data.GroupName(recipe.group).ToUpperInvariant();
   pin.text = pinned ? "Unpin recipe" : model.PinnedRecipeId != null ? "Pin instead" : "Pin recipe";
   pin.tooltip = pinned ? "Clear this recipe's parts from loot and shops." : "Show this recipe's parts in loot and shops.";
   pinVisual?.Sync(pin.text, "pin", pin.focusable, primary: false, active: pinned);

   title.text = recipe.name + (recipe.outputQuantity > 1 ? $" ×{recipe.outputQuantity}" : "");
   titleDisplay.text = title.text.ToUpperInvariant();
   lockedTag.style.display = knownRecipe ? DisplayStyle.None : DisplayStyle.Flex;

   // Hero picture (132 x 112 CutFrame; dimmed + lock overlay when sealed).
   SyncHeroArt(output?.icon, knownRecipe);

   // Description, mod summary, condition lines (keep full string in hidden fab-description for tests; style split in hero).
   string bodyText = output != null ? output.description : "";
   string modText = selectedMod != null ? ModSummary(model, selectedMod) : "";
   var conditions = new List<string>();
   foreach (var requirement in recipe.requirements ?? Array.Empty<CharacterRequirement>())
   {
    if (requirement == null) continue;
    string label = session.Character?.Data.Label(requirement.stat) ?? requirement.stat;
    conditions.Add($"{label}: {session.Character?.Stat(requirement.stat) ?? 0:0.#} / {requirement.minimum:0.#}");
   }
   foreach (var tool in recipe.requiredTools ?? Array.Empty<string>()) conditions.Add(CraftingText.ToolLine(model, tool, session.ActiveStationId));
   foreach (var id in recipe.requiredSchematics ?? Array.Empty<string>()) conditions.Add($"Schematic: {model.Recipe(id)?.name ?? id} ({(model.Knows(id) ? "known" : "unknown")})");
   if (craftSeconds > 0) conditions.Add($"Bench time: {CraftingText.Duration(craftSeconds)}");
   if (!string.IsNullOrEmpty(recipe.skill) && (recipe.craftXp > 0 || recipe.skillUse > 0))
    conditions.Add($"Exercises {session.Character?.Data.Label(recipe.skill) ?? recipe.skill}" + (recipe.craftXp > 0 ? $" · +{recipe.craftXp} XP" : ""));

   description.text = bodyText + (modText.Length > 0 ? "\n" + modText : "") + (conditions.Count > 0 ? "\n" + string.Join("\n", conditions) : "");
   descBody.text = bodyText; descBody.style.display = bodyText.Length > 0 ? DisplayStyle.Flex : DisplayStyle.None;
   descMod.text = modText; descMod.style.display = modText.Length > 0 ? DisplayStyle.Flex : DisplayStyle.None;
   descConds.text = string.Join("\n", conditions); descConds.style.display = conditions.Count > 0 ? DisplayStyle.Flex : DisplayStyle.None;

   // Magazine block for sealed magazine schematics (board r4).
   SyncMagazineBlock(model, recipe, knownRecipe);

   // Input rows (SPEC 1.4: picture cell 56x44, name, locker home icon + counts, SegmentMeter if qty <= 4, status icon, inline or named lock buttons).
   var parts = model.PartsFor(recipe);
   for (int i = 0; i < parts.Count; i++)
   {
    var part = parts[i];
    var row = new VisualElement(); row.AddToClassList("fab-input"); row.EnableInClassList("short", part.Needed > 0);
    var mainLine = new VisualElement { pickingMode = PickingMode.Ignore }; mainLine.AddToClassList("fab-input-main");
    row.Add(mainLine);

    // Item picture cell (56 x 44 CutFrame)
    var artCell = new CutFrame { name = "fab-input-art", Cuts = "4", LineWeight = AshfallTokens.Line.Hairline, Tone = part.Needed > 0 ? "amber-dim" : "cyan-faint", Fill = "bg-cell", pickingMode = PickingMode.Ignore };
    artCell.AddToClassList("fab-input-art");
    var artImg = new VisualElement { pickingMode = PickingMode.Ignore }; artImg.AddToClassList("fab-input-art-img");
    string partIcon = ResolveInputIcon(model, part.Input);
    if (!string.IsNullOrEmpty(partIcon)) artImg.AddToClassList(partIcon);
    artCell.Add(artImg);
    mainLine.Add(artCell);

    var copy = new VisualElement { pickingMode = PickingMode.Ignore }; copy.AddToClassList("fab-input-copy");
    var name = new Label($"{CraftingText.InputName(model, part.Input)} ×{part.Input.quantity}") { pickingMode = PickingMode.Ignore };
    name.AddToClassList("fab-input-name"); name.AddToClassList("af-body");
    copy.Add(name);

    var countRow = new VisualElement { pickingMode = PickingMode.Ignore }; countRow.AddToClassList("fab-input-count-row");
    if (part.Locker > 0)
    {
     var homeIcon = new AshfallIcon("home") { Tone = "cyan", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
     homeIcon.AddToClassList("fab-input-locker-icon");
     countRow.Add(homeIcon);
    }
    var count = new Label(part.Counts) { pickingMode = PickingMode.Ignore };
    count.AddToClassList("fab-input-count"); count.AddToClassList("af-caption");
    count.AddToClassList(part.Needed > 0 ? "have-short" : "have-ok");
    countRow.Add(count);
    copy.Add(countRow);
    mainLine.Add(copy);

    // Status right cluster: segments (only qty <= 4) + check/warning icon
    var statusCluster = new VisualElement { pickingMode = PickingMode.Ignore }; statusCluster.AddToClassList("fab-input-status");
    if (part.Input.quantity <= 4)
    {
     int have = Math.Max(0, part.Input.quantity - part.Needed);
     var segs = new SegmentMeter
     {
      name = "fab-input-segments",
      Segments = part.Input.quantity,
      Gap = 2f,
      Value = part.Input.quantity > 0 ? (float)have / part.Input.quantity : 1f,
      Low = part.Needed > 0 ? 1f : 0f,
      Critical = 0f,
      Tone = "mint",
      LowTone = "amber",
      TrackTone = "cyan-faint",
      Animate = false,
      Pulse = false,
      pickingMode = PickingMode.Ignore
     };
     segs.AddToClassList("fab-input-segments");
     segs.style.width = part.Input.quantity * 12f + Math.Max(0, part.Input.quantity - 1) * 2f;
     statusCluster.Add(segs);
    }
    var statusIcon = new AshfallIcon(part.Needed > 0 ? "warning" : "check")
    {
     Tone = part.Needed > 0 ? "amber" : "mint",
     LineWeight = AshfallTokens.Line.Regular,
     pickingMode = PickingMode.Ignore
    };
    statusIcon.AddToClassList("fab-input-status-icon");
    statusCluster.Add(statusIcon);
    mainLine.Add(statusCluster);

    if (pinned)
    {
     bool isTag = part.Input.kind != "item";
     var controls = new VisualElement(); controls.AddToClassList("fab-input-locks");
     if (isTag) controls.AddToClassList("fab-input-locks--named");
     foreach (var item in model.MatchingItems(part.Input).Where(item => part.Input.kind == "item" || pack.Quantity(item.id) > 0 || session.Locks.IsLocked(item.id)))
     {
      string label = isTag ? " " + item.name : "";
      var button = new Button(() => session.ToggleLock(item.id)) { name = $"fab-lock-{i}-{item.id}" };
      button.AddToClassList("fab-lock-btn");
      RecipePinView.UpdateLock(button, session, item.id, true, label);
      bool itemLocked = session.Locks.IsLocked(item.id);
      var lockVis = new BenchUiKit.StationButton(button, "4", 5f, 14f);
      lockVis.Sync(button.text, itemLocked ? "unlock" : "lock", true, primary: false, active: false, amber: itemLocked);
      controls.Add(button);
     }
     if (controls.childCount > 0)
     {
      if (isTag) row.Add(controls);
      else mainLine.Add(controls);
     }
    }
    inputs.Add(row);
   }

   if (parts.Count == 0 && model.OnBenchRecipe(recipe.id))
   {
    var onBenchNote = new Label("All parts are on the bench.") { pickingMode = PickingMode.Ignore };
    onBenchNote.AddToClassList("af-body"); onBenchNote.AddToClassList("af-tone-cyan"); onBenchNote.AddToClassList("fab-on-bench-note");
    inputs.Add(onBenchNote);
   }
   if (focusedLock != null) inputs.schedule.Execute(() => inputs.Q<Button>(focusedLock)?.Focus());

   // Actions: Build by hand / Back to the bench, Fabricate, Fit, Remove.
   bool hands = model.HasAssembly(recipe.id) && (crafting == null || crafting.BenchPresent(recipe.id) || model.OnBenchRecipe(recipe.id));
   bool canCraft = model.CanCraftOnTimer(recipe.id, session.ActiveStationId, out var craftReason);
   bool canBuild = hands && knownRecipe && (model.OnBenchRecipe(recipe.id) || model.CanBeginAssembly(recipe.id, session.ActiveStationId, out _));
   ShowBuild(hands, canBuild && !busy);
   if (hands)
   {
    build.text = model.OnBenchRecipe(recipe.id) ? "Back to the bench" : "Build by hand";
    buildVisual?.Sync(build.text, "bench", canBuild && !busy, primary: true);
   }

   var craftDisplay = hands ? DisplayStyle.None : DisplayStyle.Flex;
   if (craft.style.display != craftDisplay) craft.style.display = craftDisplay;
   craft.SetEnabled(canCraft && !busy && !hands); craft.focusable = !hands; craft.text = "Fabricate";
   craft.tooltip = hands ? CraftingText.Reason("hand_made_first", model, recipe) : craftSeconds > 0 ? $"Takes {CraftingText.Duration(craftSeconds)} at the bench. Parts are used only when it is finished; Cancel or Esc stops it." : "";
   craftVisual?.Sync(craft.text, "craft", canCraft && !busy && !hands, primary: true);

   bool fitted = selectedMod != null && loadout.Fitted(selectedMod.slot) == recipe.outputItemId;
   int carriedOut = pack.Quantity(recipe.outputItemId);
   bool canFit = selectedMod != null && model.CanFit(loadout.WeaponId, recipe.outputItemId, out _, session.ActiveStationId);
   fit.SetEnabled(canFit && !busy);
   fit.text = selectedMod != null ? $"Fit to {model.Data.SlotName(selectedMod.slot).ToLowerInvariant()}" : "Fit to weapon";
   fitVisual?.Sync(fit.text, null, canFit && !busy);

   bool canRemove = selectedMod != null && loadout.Fitted(selectedMod.slot) != null && model.HasWeapon(loadout.WeaponId);
   remove.SetEnabled(canRemove && !busy);
   remove.text = selectedMod != null ? $"Remove {model.Data.SlotName(selectedMod.slot).ToLowerInvariant()} mod" : "Remove";
   removeVisual?.Sync(remove.text, null, canRemove && !busy);

   // Reason line (RULES 3: refused warning+amber, unknown lock+amber, fitted check+mint, guidance info+cyan).
   var (why, blocked) = busy
    ? ("The bench is working. Stay here: Cancel or Esc stops it, and nothing is used until it is finished.", false)
    : Guidance(model, recipe, selectedMod, knownRecipe, canCraft, craftReason, fitted, canFit, carriedOut);
   reason.text = why;
   reason.EnableInClassList("blocked", blocked);
   reason.EnableInClassList("fitted", fitted);
   reason.EnableInClassList("unknown", !knownRecipe);
   SyncReasonIcon(why, blocked, fitted, !knownRecipe);

   FillStats(model, selectedMod != null && !fitted ? selectedMod : null);
   stationChrome?.Sync();
  }

  void SyncRecipeTagIcon(RecipeRowVisual rv, bool isPinned, bool working, bool onBench, bool known, bool isFitted, bool ready, bool byHand, int carried)
  {
   string ico = null;
   string tone = "grey";
   if (isPinned) { ico = "pin"; tone = "cyan-bright"; }
   else if (working) { ico = "clock"; tone = "cyan-bright"; }
   else if (onBench) { ico = "bench"; tone = "amber-text"; }
   else if (!known) { ico = "lock"; tone = "grey"; }
   else if (isFitted) { ico = "check"; tone = "mint"; }
   else if (ready) { ico = byHand ? "bench" : "craft"; tone = byHand ? "cyan" : "mint"; }
   else if (carried > 0) { ico = "back-pack"; tone = "white-dim"; }

   if (ico == null) { rv.StateIcon.style.display = DisplayStyle.None; return; }
   rv.StateIcon.Icon = ico;
   rv.StateIcon.Tone = tone;
   rv.StateIcon.style.display = DisplayStyle.Flex;
   rv.StateLabel.EnableInClassList("fab-tag--cyan", tone == "cyan" || tone == "cyan-bright");
   rv.StateLabel.EnableInClassList("fab-tag--mint", tone == "mint");
   rv.StateLabel.EnableInClassList("fab-tag--amber", tone == "amber-text");
   rv.StateLabel.EnableInClassList("fab-tag--grey", tone == "grey");
  }

  void SyncHeroArt(string iconClass, bool known)
  {
   if (!string.IsNullOrEmpty(lastHeroIconClass)) heroArtIcon.RemoveFromClassList(lastHeroIconClass);
   lastHeroIconClass = iconClass;
   if (!string.IsNullOrEmpty(iconClass)) heroArtIcon.AddToClassList(iconClass);
   heroArtIcon.EnableInClassList("af-dim", !known);
   heroArtLock.style.display = known ? DisplayStyle.None : DisplayStyle.Flex;
  }

  void SyncMagazineBlock(CraftingModel model, CraftRecipe recipe, bool known)
  {
   if (known || recipe.unlocks == null) { magazineBox.style.display = DisplayStyle.None; return; }
   var unlock = recipe.unlocks.FirstOrDefault(u => u != null && u.type == "magazine" && !string.IsNullOrEmpty(u.id));
   if (unlock == null) { magazineBox.style.display = DisplayStyle.None; return; }
   var magItem = model.Item(unlock.id);
   if (!string.IsNullOrEmpty(lastMagIconClass)) magazineCover.RemoveFromClassList(lastMagIconClass);
   lastMagIconClass = magItem?.icon;
   if (!string.IsNullOrEmpty(lastMagIconClass)) magazineCover.AddToClassList(lastMagIconClass);
   magazineTitle.text = (magItem?.name ?? unlock.id).ToUpperInvariant();
   magazineRecipes.text = string.Join(" · ", model.MagazineRecipes(unlock.id).Select(r => r.name));
   magazineBox.style.display = DisplayStyle.Flex;
  }

  void SyncWeaponCondition(WeaponLoadout loadout, string condRaw)
  {
   conditionTags.Clear();
   if (!loadout.HasCondition)
   {
    conditionLabel.text = "";
    conditionMeter.style.display = DisplayStyle.None;
    conditionTags.style.display = DisplayStyle.None;
    return;
   }
   string[] segments = condRaw.Split(new[] { " · " }, StringSplitOptions.RemoveEmptyEntries);
   conditionLabel.text = segments.Length > 0 ? segments[0].ToUpperInvariant() : condRaw.ToUpperInvariant();
   float frac = loadout.Base.durability > 0 ? Mathf.Clamp01(loadout.Durability / loadout.Base.durability) : 1f;
   conditionMeter.style.display = DisplayStyle.Flex;
   conditionMeter.Value = frac;
   bool low = frac < 0.5f;
   conditionLabel.EnableInClassList("af-tone-amber-text", low);
   conditionLabel.EnableInClassList("af-tone-white-dim", !low);

   if (segments.Length > 1)
   {
    conditionTags.style.display = DisplayStyle.Flex;
    for (int i = 1; i < segments.Length; i++)
    {
     var tag = new VisualElement { pickingMode = PickingMode.Ignore }; tag.AddToClassList("fab-cond-tag");
     var ico = new AshfallIcon("warning") { Tone = "amber", LineWeight = AshfallTokens.Line.Regular, pickingMode = PickingMode.Ignore };
     ico.AddToClassList("fab-cond-tag-icon");
     var txt = new Label(segments[i].ToUpperInvariant()) { pickingMode = PickingMode.Ignore };
     txt.AddToClassList("af-caption"); txt.AddToClassList("af-tone-amber-text");
     tag.Add(ico); tag.Add(txt);
     conditionTags.Add(tag);
    }
   }
   else
   {
    conditionTags.style.display = DisplayStyle.None;
   }
  }

  void SyncReasonIcon(string why, bool blocked, bool fitted, bool unknown)
  {
   bool show = !string.IsNullOrEmpty(why);
   reasonRow.style.display = show ? DisplayStyle.Flex : DisplayStyle.None;
   if (!show) return;
   if (unknown) { reasonIcon.Icon = "lock"; reasonIcon.Tone = "amber-text"; }
   else if (blocked) { reasonIcon.Icon = "warning"; reasonIcon.Tone = "amber-text"; }
   else if (fitted) { reasonIcon.Icon = "check"; reasonIcon.Tone = "mint"; }
   else { reasonIcon.Icon = "info"; reasonIcon.Tone = "cyan"; }
  }

  static string ResolveInputIcon(CraftingModel model, CraftIngredient input)
  {
   if (input == null) return null;
   if (input.kind == "item") return model.Item(input.id)?.icon;
   return model.MatchingItems(input).FirstOrDefault(x => !string.IsNullOrEmpty(x?.icon))?.icon;
  }

  void ShowBuild(bool show, bool enabled)
  {
   if (build == null) return;
   var display = show ? DisplayStyle.Flex : DisplayStyle.None;
   if (build.style.display != display) build.style.display = display;
   build.SetEnabled(show && enabled); build.focusable = show && enabled;
  }

  (string text, bool blocked) Guidance(CraftingModel model, CraftRecipe recipe, CraftModifier mod, bool known, bool canCraft, string craftReason, bool fitted, bool canFit, int carried)
  {
   if (!known) return (CraftingText.Reason("recipe_locked", model, recipe), false);
   if (model.OnBenchRecipe(recipe.id)) return ("This job is on the bench. Build by hand carries on where you left off.", false);
   if (fitted)
   {
    string another = !canCraft && craftReason == "missing_ingredients" ? CraftingText.Shortfall(model, recipe) : "";
    var q = SelectedLoadout.Quality(mod.slot);
    return ($"Fitted to your {SelectedLoadout.WeaponName}" + (model.HasAssembly(recipe.id) ? $" ({CraftingText.QualityName(q)})" : "") + "." + (another.Length > 0 ? $" Another would need {another}." : ""), false);
   }
   if (craftReason == "hand_made_first" && model.CanCraft(recipe.id, session.ActiveStationId, out _)) return (CraftingText.Reason(craftReason, model, recipe), false);
   if (canFit) return (carried > 1 ? $"You carry {carried}; fit one here." : "Ready to fit.", false);
   if (!canCraft) return (CraftingText.Reason(craftReason, model, recipe), true);
   if (mod == null) return ("Components are used by other schematics; they are not fitted.", false);
   return (carried > 0 ? CraftingText.Reason("missing_weapon", model) : "Fabricate it, then fit it here.", false);
  }

  public static string ModSummary(CraftingModel model, CraftModifier mod)
  {
   var loadout = model.GetLoadout(mod.weaponIds?.FirstOrDefault()) ?? model.Loadout; var slot = model.Data.SlotName(mod.slot);
   var current = loadout.Fitted(mod.slot);
   if (current == mod.itemId) return $"{slot} mod · fitted: " + CraftingText.StatChanges(model.Data, loadout.Preview(mod.slot, null), loadout.Stats);
   var changes = CraftingText.StatChanges(model.Data, loadout.Stats, loadout.Preview(mod.slot, mod.itemId));
   return (current != null ? $"{slot} mod · replaces {CraftingText.ItemName(model, current)}: " : $"{slot} mod: ") + (changes.Length > 0 ? changes : "no change");
  }

  void FillStats(CraftingModel model, CraftModifier preview)
  {
   var loadout = SelectedLoadout; var now = loadout.Stats;
   var next = preview != null ? loadout.Preview(preview.slot, preview.itemId, Model != null && Model.Item(preview.itemId) != null ? Model.BestCarried(preview.itemId) : CraftQuality.Standard) : now;
   foreach (var (label, current, previewCell, delta, deltaIcon) in statRows)
   {
    int i = WeaponStats.IndexOf(label.stat);
    current.text = CraftingText.FormatStat(label, now[i]);
    previewCell.text = preview != null ? CraftingText.FormatStat(label, next[i]) : "—";
    float d = next[i] - now[i];
    delta.text = preview != null ? CraftingText.FormatDelta(label, d) : "";
    bool changed = preview != null && Math.Abs(d) > .0005f;
    bool better = changed && CraftingText.Improves(label, d);
    bool worse = changed && !CraftingText.Improves(label, d);
    delta.EnableInClassList("better", better);
    delta.EnableInClassList("worse", worse);
    if (better) { deltaIcon.Icon = "check"; deltaIcon.Tone = "mint"; deltaIcon.style.display = DisplayStyle.Flex; }
    else if (worse) { deltaIcon.Icon = "warning"; deltaIcon.Tone = "amber"; deltaIcon.style.display = DisplayStyle.Flex; }
    else { deltaIcon.style.display = DisplayStyle.None; }
   }
  }
 }
}
