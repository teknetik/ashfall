using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 // THESIS: The Warden field fabricator as a worn workbench console.
 // STORY: choose a schematic, see what you have against what it needs, fabricate, then fit it and watch the numbers move.
 // FORM: three columns (schematics | the selected schematic | the pistol's slots and a current vs. preview stats table).
 // Layout lives in CityHUD.uxml/.uss; every name and number here comes from the catalogs.
 // TIMED (3 Oct 2026): Fabricate starts the bench timer for a schematic with a craft time; a progress bar, the time
 // left and Cancel replace the actions until it finishes (focus moves to Cancel). Esc / closing the window cancels.
 // KEYBOARD: the schematic list is one Tab stop. Only the selected schematic can take focus, so Tab never passes
 // through (and never changes) the selection: Tab goes list → enabled actions → slot cards. ↑/↓ in the list (or a
 // click / Enter) is the only way to change the selection, and every action works on the visibly selected schematic.
 public sealed class FabricatorPanel
 {
  readonly GameSession session;
  readonly CraftingSession crafting;
  readonly VisualElement list,inputs,slots,stats;
  readonly Label title,description,reason,pistolTitle;
  readonly Button craft,fit,remove,cancel,overhaul,build,pin;
  readonly VisualElement progress,progressFill;
  readonly Label progressLabel;
  string progressText;float progressShown=-1;
  readonly Dictionary<string,Button> recipeButtons=new Dictionary<string,Button>();
  readonly Dictionary<string,Button> slotButtons=new Dictionary<string,Button>();
  readonly List<(StatLabel label,Label current,Label preview,Label delta)> statRows=new List<(StatLabel,Label,Label,Label)>();
  readonly List<string> order=new List<string>();
  bool built;
  string slotsWeapon;
  public string Selected {get;private set;}
  /// Schematics in list order (the order ↑/↓ walks).
  public IReadOnlyList<string> Order=>order;
  CraftingModel Model=>crafting?crafting.Model:null;
  WeaponLoadout LoadoutFor(CraftRecipe recipe)
  {
   var model=Model;if(model==null)return null;
   var mod=recipe!=null?model.Loadout.Modifier(recipe.outputItemId):null;
   return model.GetLoadout(recipe?.requiresWeaponId)??model.GetLoadout(recipe?.outputWeaponId)??model.GetLoadout(mod?.weaponIds?.FirstOrDefault())??model.Loadout;
  }
  WeaponLoadout SelectedLoadout=>LoadoutFor(Recipe);
  public FabricatorPanel(VisualElement root,GameSession session,CraftingSession crafting)
  {
   this.session=session;this.crafting=crafting;
   list=root.Q("fab-recipe-list");inputs=root.Q("fabricator-ingredients");slots=root.Q("fab-slots");stats=root.Q("fab-stats");
   title=root.Q<Label>("fabricator-recipe");description=root.Q<Label>("fab-description");reason=root.Q<Label>("fab-reason");pistolTitle=root.Q<Label>("fabricator-stat");
   craft=root.Q<Button>("fabricator-craft");fit=root.Q<Button>("fabricator-fit");remove=root.Q<Button>("fabricator-remove");
   pin=new Button(TogglePin){name="fab-pin",text="Pin recipe"};
   title.parent.Insert(title.parent.IndexOf(title)+1,pin);
   pin.AddToClassList("recipe-pin");
   craft.clicked+=Craft;fit.clicked+=Fit;remove.clicked+=Remove;
   // 20 Nov 2026 (Phase 3): the placeholder weapon overhaul sits beside the other bench actions (no UXML change).
   overhaul=new Button(Overhaul){name="fabricator-overhaul",text="Overhaul weapon"};overhaul.AddToClassList(remove.GetClasses().FirstOrDefault(c=>c!="unity-button")??"unity-button");
   remove.parent?.Add(overhaul);
   // 20 Nov 2026 (Steady Hands bench): schematics with a hands-on job are built by hand at the bench the first time
   // (CONTRACT B); the button sits before Fabricate (Auto-assemble once made by hand) and is hidden for the others.
   build=new Button(BuildByHand){name="fabricator-build",text="Build by hand"};build.AddToClassList(craft.GetClasses().FirstOrDefault(c=>c!="unity-button")??"unity-button");
   if(craft.parent!=null){craft.parent.Insert(craft.parent.IndexOf(craft),build);}
   build.style.display=DisplayStyle.None;build.focusable=false;
   progress=root.Q("fab-progress");progressFill=root.Q("fab-progress-fill");progressLabel=root.Q<Label>("fab-progress-label");cancel=root.Q<Button>("fabricator-cancel");
   if(cancel!=null){cancel.clicked+=Cancel;cancel.focusable=false;}
   if(crafting)crafting.CraftFinished+=OnCraftFinished;
   // The bar and the seconds left move between session refreshes; the scheduler only runs while the HUD is shown.
   root.schedule.Execute(()=>UpdateProgress(Time.time)).Every(100);
   list.RegisterCallback<NavigationMoveEvent>(ListNavigate,TrickleDown.TrickleDown);
  }
  void Build()
  {
   var model=Model;if(model==null||built)return;
   built=true;list.Clear();slots.Clear();stats.Clear();recipeButtons.Clear();slotButtons.Clear();statRows.Clear();order.Clear();
   foreach(RecipeGroup group in Enum.GetValues(typeof(RecipeGroup)))
   {
    var recipes=model.Data.recipes.Where(r=>r.group==group).ToList();if(recipes.Count==0)continue;
    var heading=new Label(model.Data.GroupName(group).ToUpperInvariant()){pickingMode=PickingMode.Ignore};heading.AddToClassList("small");heading.AddToClassList("fab-group");list.Add(heading);
    foreach(var r in recipes)
    {
     var id=r.id;
     // Click / Enter chooses the schematic and offers its first available action. Focus alone never selects.
     var b=new Button(()=>Choose(id)){name="fab-recipe-"+id,focusable=false};b.AddToClassList("fab-recipe");
     var name=new Label(r.name){pickingMode=PickingMode.Ignore};name.AddToClassList("fab-recipe-name");b.Add(name);
     var state=new Label{pickingMode=PickingMode.Ignore};state.AddToClassList("fab-recipe-state");b.Add(state);
     list.Add(b);recipeButtons[id]=b;order.Add(id);
    }
   }
   BuildSlots();
   var header=new VisualElement{pickingMode=PickingMode.Ignore};header.AddToClassList("fab-stat-row");header.AddToClassList("fab-stat-header");
   header.Add(Cell("STAT","fab-stat-name"));header.Add(Cell("NOW","fab-stat-cell","fab-stat-now"));header.Add(Cell("WITH MOD","fab-stat-cell","fab-stat-preview"));header.Add(Cell("CHANGE","fab-stat-cell","fab-stat-delta"));
   foreach(var l in header.Children())l.AddToClassList("small");
   stats.Add(header);
   foreach(var stat in model.Data.statLabels??new StatLabel[0])
   {
    if(stat==null||WeaponStats.IndexOf(stat.stat)<0)continue;
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("fab-stat-row");
    var name=Cell(stat.label,"fab-stat-name");
    var current=Cell("","fab-stat-cell","fab-stat-now");var preview=Cell("","fab-stat-cell","fab-stat-preview");var delta=Cell("","fab-stat-cell","fab-stat-delta");
    row.Add(name);row.Add(current);row.Add(preview);row.Add(delta);stats.Add(row);statRows.Add((stat,current,preview,delta));
   }
  }
  void BuildSlots()
  {
   var model=Model;var loadout=SelectedLoadout;
   if(loadout==null||slotsWeapon==loadout.WeaponId)return;
   slotsWeapon=loadout.WeaponId;slots.Clear();slotButtons.Clear();
   foreach(var slot in loadout.Slots)
   {
    var s=slot;
    var b=new Button(()=>SelectSlot(s)){name="fab-slot-"+slot};b.AddToClassList("fab-slot");
    var label=new Label(model.Data.SlotName(slot).ToUpperInvariant()){pickingMode=PickingMode.Ignore};label.AddToClassList("small");label.AddToClassList("fab-slot-label");b.Add(label);
    var mod=new Label{pickingMode=PickingMode.Ignore};mod.AddToClassList("fab-slot-mod");b.Add(mod);
    slots.Add(b);slotButtons[slot]=b;
   }
  }
  static Label Cell(string text,params string[] classes){var l=new Label(text){pickingMode=PickingMode.Ignore};foreach(var c in classes)l.AddToClassList(c);return l;}
  /// Called when the fabricator opens: picks the current field order's part (or the last choice) and focuses it.
  public void Opened()
  {
   Build();if(Model==null)return;
   var orders=session.GetComponent<FieldOrders>();
   var target=orders&&orders.Ready?orders.Progress.RecipeFor(Model,orders.Progress.Current):null;
   string pick=Model.PinnedRecipeId is string pinnedId&&recipeButtons.ContainsKey(pinnedId)?pinnedId:target!=null&&Model.Knows(target.id)?target.id:Selected!=null&&recipeButtons.ContainsKey(Selected)?Selected:order.FirstOrDefault(Model.Knows)??order.FirstOrDefault();
   if(pick!=null){Selected=null;Select(pick);}
   // Ready to act on the current order's part: Enter fabricates (then fits) straight away, as before v2.
   // Otherwise focus the schematic list (↑/↓ browse).
   Focusable focusTarget=craft.enabledSelf?craft:fit.enabledSelf?fit:SelectedButton;
   if(focusTarget!=null)craft.schedule.Execute(focusTarget.Focus);
  }
  Button SelectedButton=>Selected!=null&&recipeButtons.TryGetValue(Selected,out var b)?b:null;
  /// Changes the selected schematic (explicit list navigation, click or Enter, a slot card, or opening the window).
  public void Select(string recipeId)
  {
   if(recipeId==null||Selected==recipeId||built&&!recipeButtons.ContainsKey(recipeId))return;
   Selected=recipeId;Refresh();
  }
  /// ↑/↓ in the list: one schematic per press, stopping at the ends. Returns false when already at that end.
  public bool Move(int delta)
  {
   int i=order.IndexOf(Selected);if(i<0)return false;
   int next=UiNavigation.ListStep(i,order.Count,delta);
   if(next==i)return false;
   Select(order[next]);FocusSelected();return true;
  }
  /// Click / Enter on a schematic: select it, then move to its first available action.
  public void Choose(string recipeId){Select(recipeId);FocusAction();}
  void SelectSlot(string slot)
  {
   var model=Model;if(model==null)return;
   var loadout=SelectedLoadout;var fitted=loadout.Fitted(slot);
   var recipe=fitted!=null?model.Data.recipes.FirstOrDefault(r=>r.outputItemId==fitted):model.Data.recipes.FirstOrDefault(r=>model.Knows(r.id)&&loadout.Accepts(loadout.Modifier(r.outputItemId))&&loadout.Modifier(r.outputItemId)?.slot==slot);
   if(recipe!=null){Select(recipe.id);FocusSelected();}
  }
  void FocusSelected(){var b=SelectedButton;if(b!=null){b.focusable=true;b.Focus();}}
  /// Where an action hands focus: the first enabled action, else the selected schematic.
  public Focusable ActionFocus=>crafting&&crafting.Job!=null&&cancel!=null?cancel:build!=null&&build.enabledSelf&&build.style.display!=DisplayStyle.None?build:craft.enabledSelf?craft:fit.enabledSelf?fit:remove.enabledSelf?remove:SelectedButton;
  void FocusAction(){var f=ActionFocus;if(f==SelectedButton)FocusSelected();else f?.Focus();}
  /// Arrows inside the list: ↑/↓ step the selection, → jumps to the actions, ← stays. Each press is handled once
  /// here and withheld from UI Toolkit's own focus navigation (which previously moved focus a second time).
  void ListNavigate(NavigationMoveEvent e)
  {
   switch(e.direction)
   {
    case NavigationMoveEvent.Direction.Up:Move(-1);break;
    case NavigationMoveEvent.Direction.Down:Move(1);break;
    case NavigationMoveEvent.Direction.Right:FocusAction();break;
    case NavigationMoveEvent.Direction.Left:break;
    default:return; // Tab / Shift+Tab: ordinary focus order (list → actions → slots).
   }
   UiNavigation.Consume(e,list);
  }
  CraftRecipe Recipe=>Model?.Recipe(Selected);
  CraftModifier Mod=>Recipe!=null?Model.Loadout.Modifier(Recipe.outputItemId):null;
  // Action handlers (the buttons' click / Enter). They always act on Selected.
  /// Build by hand: leaves the window for the bench (GameSession.OpenAssembly through CraftingSession.OpenAssembly).
  public void BuildByHand(){var r=Recipe;if(r!=null&&crafting)crafting.OpenAssembly(session.ActiveStation,r.id);}
  public void Craft()
  {
   var r=Recipe;if(r==null)return;
   if(!crafting.Craft(r.id,out _))return;
   if(crafting.Job!=null)AfterAction(cancel);else AfterAction(Mod!=null?fit:craft);
  }
  /// The Cancel button (Esc closes the window, which cancels too).
  public void Cancel(){if(crafting.CancelCraft())AfterAction(craft);}
  /// The bench finished (or stopped) a timed job: show the made part and offer its next action, as an instant craft does.
  void OnCraftFinished(CraftJob job,bool ok,string reason)
  {
   if(session.State!=CityState.Fabricator||Model==null){Refresh();return;}
   if(!ok){if(reason!="cancelled")AfterAction(craft);return;}
   if(job!=null&&recipeButtons.ContainsKey(job.recipeId))Select(job.recipeId);
   AfterAction(Mod!=null?fit:craft);
  }
  /// Progress bar and time left for the running job (hidden when idle). Reduced motion steps the bar in tenths.
  public void UpdateProgress(float now)
  {
   if(progress==null)return;
   var job=crafting?crafting.Job:null;var model=Model;
   bool busy=job!=null&&model!=null;
   var display=busy?DisplayStyle.Flex:DisplayStyle.None;
   if(progress.style.display!=display)progress.style.display=display;
   if(!busy){progressShown=-1;progressText=null;return;}
   float p=job.Progress(now);if(session.reducedMotion)p=Mathf.Floor(p*10)/10f;
   if(!Mathf.Approximately(p,progressShown)){progressShown=p;progressFill.style.width=Length.Percent(p*100);}
   var text=$"Fabricating the {CraftingText.ItemName(model,model.Recipe(job.recipeId)?.outputItemId)} · {CraftingText.Duration(job.Remaining(now))} left";
   if(text!=progressText){progressText=text;progressLabel.text=text;}
  }
  /// Fraction shown on the bar and its label (tests, QA).
  public float ProgressShown=>progressShown;
  public string ProgressText=>progressText;
  /// Bench overhaul of the weapon this schematic belongs to: restores its best condition (placeholder until Phase 6).
  public void Overhaul(){var l=SelectedLoadout;if(l!=null&&crafting.Overhaul(l.WeaponId,out _))AfterAction(null);}
  public void Fit(){var r=Recipe;if(r!=null&&crafting.Fit(SelectedLoadout.WeaponId,r.outputItemId,out _))AfterAction(null);}
  public void Remove(){var m=Mod;if(m!=null&&crafting.Remove(SelectedLoadout.WeaponId,m.slot,out _))AfterAction(fit);}
  /// The element focus moves to after a successful action (the pressed button usually disables itself).
  public Focusable FocusAfterAction {get;private set;}
  void AfterAction(Button preferred)
  {
   Refresh();
   Focusable target=preferred!=null&&preferred.enabledSelf?preferred:SelectedButton;
   if(target is Button b&&b==SelectedButton)b.focusable=true;
   FocusAfterAction=target;
   if(target!=null)craft.schedule.Execute(target.Focus);
  }
  void TogglePin()
  {
   if(Recipe==null)return;
   bool pinned=Model.PinnedRecipeId==Recipe.id;
   if(Model.SetPinnedRecipe(pinned?null:Recipe.id))Refresh();
  }

  public void Refresh()
  {
   var model=Model;
   if(model==null){title.text="The fabricator is still starting up.";return;}
   Build();BuildSlots();
   var loadout=SelectedLoadout;
   var pack=session.Shop;
   var job=crafting?crafting.Job:null;bool busy=job!=null;
   if(cancel!=null){cancel.focusable=busy;cancel.SetEnabled(busy);}
   UpdateProgress(Time.time);
   foreach(var pair in recipeButtons)
   {
    var r=model.Recipe(pair.Key);bool known=model.Knows(r.id);bool ready=known&&model.CanCraft(r.id,session.ActiveStationId,out _);
    bool onBench=model.OnBenchRecipe(r.id);
    var mod=model.Loadout.Modifier(r.outputItemId);bool isFitted=mod!=null&&LoadoutFor(r).Fitted(mod.slot)==r.outputItemId;
    int carried=pack.Quantity(r.outputItemId);
    bool selected=pair.Key==Selected;
    pair.Value.EnableInClassList("locked",!known);pair.Value.EnableInClassList("ready",ready);pair.Value.EnableInClassList("selected",selected);pair.Value.EnableInClassList("fitted",isFitted);
    // Roving tab stop: only the selected schematic is focusable.
    pair.Value.focusable=selected;
    bool working=busy&&job.recipeId==r.id;
    pair.Value.EnableInClassList("working",working);
    pair.Value.Q<Label>(className:"fab-recipe-state").text=model.PinnedRecipeId==r.id?"Pinned":working?"Working":onBench?"On the bench":!known?"Locked":isFitted?"Fitted":ready?(model.NeedsHandMade(r.id)?"By hand":"Ready"):carried>0?$"×{carried}":"";
    float seconds=model.CraftSeconds(r.id);
    pair.Value.tooltip=!known?CraftingText.Reason("recipe_locked",model,r):r.name+(seconds>0?$" · {CraftingText.Duration(seconds)} at the bench":"");
   }
   foreach(var pair in slotButtons)
   {
    var item=loadout.Fitted(pair.Key);
    pair.Value.Q<Label>(className:"fab-slot-mod").text=item!=null?CraftingText.WithQuality(model,item,loadout.Quality(pair.Key)):"Empty";
    pair.Value.EnableInClassList("empty",item==null);
    pair.Value.EnableInClassList("selected",Mod!=null&&Mod.slot==pair.Key);
   }
   pistolTitle.text=loadout.WeaponName.ToUpperInvariant()+(loadout.HasCondition?" · "+CraftingText.Condition(loadout,model).ToUpperInvariant():"");
   if(overhaul!=null)
   {
    bool can=loadout.HasCondition&&model.CanOverhaul(loadout.WeaponId,session.ActiveStationId,out _);
    overhaul.style.display=loadout.HasCondition?DisplayStyle.Flex:DisplayStyle.None;
    overhaul.SetEnabled(can&&!busy);
    overhaul.tooltip=loadout.HasCondition?$"Restores the {loadout.WeaponName}'s condition and best condition. Costs {CraftingText.OverhaulCost(model)}.":"";
   }
   var recipe=Recipe;var selectedMod=Mod;
   var focused=inputs.focusController?.focusedElement as VisualElement;
   string focusedLock=focused!=null&&inputs.Contains(focused)?focused.name:null;
   inputs.Clear();
   pin.focusable=recipe!=null&&model.Knows(recipe.id);
   pin.style.display=pin.focusable?DisplayStyle.Flex:DisplayStyle.None;
   if(recipe==null){title.text="Choose a schematic.";description.text="";reason.text="";craft.SetEnabled(false);fit.SetEnabled(false);remove.SetEnabled(false);ShowBuild(false,false);FillStats(model,null);return;}
   float craftSeconds=model.CraftSeconds(recipe.id);
   var output=model.Item(recipe.outputItemId);
   bool knownRecipe=model.Knows(recipe.id);
   bool pinned=model.PinnedRecipeId==recipe.id;
   pin.text=pinned?"Unpin recipe":model.PinnedRecipeId!=null?"Pin instead":"Pin recipe";
   pin.tooltip=pinned?"Clear this recipe's parts from loot and shops.":"Show this recipe's parts in loot and shops.";
   title.text=recipe.name+(recipe.outputQuantity>1?$" ×{recipe.outputQuantity}":"");
   description.text=(output!=null?output.description:"")+(selectedMod!=null?"\n"+ModSummary(model,selectedMod):"");
   var conditions=new List<string>();
   foreach(var requirement in recipe.requirements??Array.Empty<CharacterRequirement>())
   {
    if(requirement==null)continue;
    string label=session.Character?.Data.Label(requirement.stat)??requirement.stat;
    conditions.Add($"{label}: {session.Character?.Stat(requirement.stat)??0:0.#} / {requirement.minimum:0.#}");
   }
   foreach(var tool in recipe.requiredTools??Array.Empty<string>())conditions.Add(CraftingText.ToolLine(model,tool,session.ActiveStationId));
   foreach(var id in recipe.requiredSchematics??Array.Empty<string>())conditions.Add($"Schematic: {model.Recipe(id)?.name??id} ({(model.Knows(id)?"known":"unknown")})");
   if(craftSeconds>0)conditions.Add($"Bench time: {CraftingText.Duration(craftSeconds)}");
   if(!string.IsNullOrEmpty(recipe.skill)&&(recipe.craftXp>0||recipe.skillUse>0))conditions.Add($"Exercises {session.Character?.Data.Label(recipe.skill)??recipe.skill}"+(recipe.craftXp>0?$" · +{recipe.craftXp} XP":""));
   if(conditions.Count>0)description.text+="\n"+string.Join("\n",conditions);
   var parts=model.PartsFor(recipe);
   for(int i=0;i<parts.Count;i++)
   {
    var part=parts[i];
    var row=new VisualElement();row.AddToClassList("fab-input");row.EnableInClassList("short",part.Needed>0);
    var copy=new VisualElement();copy.AddToClassList("fab-input-copy");row.Add(copy);
    var name=new Label($"{CraftingText.InputName(model,part.Input)} ×{part.Input.quantity}"){pickingMode=PickingMode.Ignore};
    name.AddToClassList("fab-input-name");copy.Add(name);
    var count=new Label(part.Counts){pickingMode=PickingMode.Ignore};count.AddToClassList("fab-input-count");count.AddToClassList(part.Needed>0?"have-short":"have-ok");copy.Add(count);
    if(pinned)
    {
     var controls=new VisualElement();controls.AddToClassList("fab-input-locks");row.Add(controls);
     foreach(var item in model.MatchingItems(part.Input).Where(item=>part.Input.kind=="item"||pack.Quantity(item.id)>0||session.Locks.IsLocked(item.id)))
     {
      string label=part.Input.kind=="item"?"":" "+item.name;
      var button=new Button(()=>session.ToggleLock(item.id)){name=$"fab-lock-{i}-{item.id}"};
      RecipePinView.UpdateLock(button,session,item.id,true,label);
      controls.Add(button);
     }
    }
    inputs.Add(row);
   }
   if(parts.Count==0&&model.OnBenchRecipe(recipe.id))inputs.Add(new Label("All parts are on the bench."));
   if(focusedLock!=null)inputs.schedule.Execute(()=>inputs.Q<Button>(focusedLock)?.Focus());
   // 20 Nov 2026 (Steady Hands bench); 21 Nov (Carl: "no auto assemble for anything ever"): a hands-on schematic is built by
   // hand at the bench every time. Its timer button is not shown; Build by hand (or Back to the bench) is the only way.
   bool hands=model.HasAssembly(recipe.id)&&(crafting==null||crafting.BenchPresent(recipe.id)||model.OnBenchRecipe(recipe.id));
   bool canCraft=model.CanCraftOnTimer(recipe.id,session.ActiveStationId,out var craftReason);
   bool canBuild=hands&&knownRecipe&&(model.OnBenchRecipe(recipe.id)||model.CanBeginAssembly(recipe.id,session.ActiveStationId,out _));
   ShowBuild(hands,canBuild&&!busy);
   if(hands)build.text=model.OnBenchRecipe(recipe.id)?"Back to the bench":"Build by hand";
   var craftDisplay=hands?DisplayStyle.None:DisplayStyle.Flex;if(craft.style.display!=craftDisplay)craft.style.display=craftDisplay;
   craft.SetEnabled(canCraft&&!busy&&!hands);craft.focusable=!hands;craft.text="Fabricate";
   craft.tooltip=hands?CraftingText.Reason("hand_made_first",model,recipe):craftSeconds>0?$"Takes {CraftingText.Duration(craftSeconds)} at the bench. Parts are used only when it is finished; Cancel or Esc stops it.":"";
   bool fitted=selectedMod!=null&&loadout.Fitted(selectedMod.slot)==recipe.outputItemId;
   int carriedOut=pack.Quantity(recipe.outputItemId);
   bool canFit=selectedMod!=null&&model.CanFit(loadout.WeaponId,recipe.outputItemId,out _,session.ActiveStationId);
   fit.SetEnabled(canFit&&!busy);fit.text=selectedMod!=null?$"Fit to {model.Data.SlotName(selectedMod.slot).ToLowerInvariant()}":"Fit to weapon";
   bool canRemove=selectedMod!=null&&loadout.Fitted(selectedMod.slot)!=null&&model.HasWeapon(loadout.WeaponId);
   remove.SetEnabled(canRemove&&!busy);remove.text=selectedMod!=null?$"Remove {model.Data.SlotName(selectedMod.slot).ToLowerInvariant()} mod":"Remove";
   var (why,blocked)=busy?("The bench is working. Stay here: Cancel or Esc stops it, and nothing is used until it is finished.",false):Guidance(model,recipe,selectedMod,knownRecipe,canCraft,craftReason,fitted,canFit,carriedOut);
   reason.text=why;
   reason.EnableInClassList("blocked",blocked);
   reason.EnableInClassList("fitted",fitted);
   FillStats(model,selectedMod!=null&&!fitted?selectedMod:null);
  }
  void ShowBuild(bool show,bool enabled)
  {
   if(build==null)return;
   var display=show?DisplayStyle.Flex:DisplayStyle.None;
   if(build.style.display!=display)build.style.display=display;
   build.SetEnabled(show&&enabled);build.focusable=show&&enabled;
  }
  /// One line of guidance in words, and whether it reports a blocker (red).
  (string text,bool blocked) Guidance(CraftingModel model,CraftRecipe recipe,CraftModifier mod,bool known,bool canCraft,string craftReason,bool fitted,bool canFit,int carried)
  {
   if(!known)return (CraftingText.Reason("recipe_locked",model,recipe),false);
   if(model.OnBenchRecipe(recipe.id))return ("This job is on the bench. Build by hand carries on where you left off.",false);
   if(fitted)
   {
    string another=!canCraft&&craftReason=="missing_ingredients"?CraftingText.Shortfall(model,recipe):"";
    var q=SelectedLoadout.Quality(mod.slot);
    return ($"Fitted to your {SelectedLoadout.WeaponName}"+(model.HasAssembly(recipe.id)?$" ({CraftingText.QualityName(q)})":"")+"."+(another.Length>0?$" Another would need {another}.":""),false);
   }
   if(craftReason=="hand_made_first"&&model.CanCraft(recipe.id,session.ActiveStationId,out _))return (CraftingText.Reason(craftReason,model,recipe),false);
   if(canFit)return (carried>1?$"You carry {carried}; fit one here.":"Ready to fit.",false);
   if(!canCraft)return (CraftingText.Reason(craftReason,model,recipe),true);
   if(mod==null)return ("Components are used by other schematics; they are not fitted.",false);
   return (carried>0?CraftingText.Reason("missing_weapon",model):"Fabricate it, then fit it here.",false);
  }
  /// "Grip mod · replaces Stabilised Pistol Grip: Recoil 31 → 23 · Aim assist 3.5° → 4.5°". Always measured against
  /// the CURRENT loadout; for the fitted mod, what it adds over an empty slot.
  public static string ModSummary(CraftingModel model,CraftModifier mod)
  {
   var loadout=model.GetLoadout(mod.weaponIds?.FirstOrDefault())??model.Loadout;var slot=model.Data.SlotName(mod.slot);
   var current=loadout.Fitted(mod.slot);
   if(current==mod.itemId)return $"{slot} mod · fitted: "+CraftingText.StatChanges(model.Data,loadout.Preview(mod.slot,null),loadout.Stats);
   var changes=CraftingText.StatChanges(model.Data,loadout.Stats,loadout.Preview(mod.slot,mod.itemId));
   return (current!=null?$"{slot} mod · replaces {CraftingText.ItemName(model,current)}: ":$"{slot} mod: ")+(changes.Length>0?changes:"no change");
  }
  void FillStats(CraftingModel model,CraftModifier preview)
  {
   var loadout=SelectedLoadout;var now=loadout.Stats;
   var next=preview!=null?loadout.Preview(preview.slot,preview.itemId,Model!=null&&Model.Item(preview.itemId)!=null?Model.BestCarried(preview.itemId):CraftQuality.Standard):now;
   foreach(var (label,current,previewCell,delta) in statRows)
   {
    int i=WeaponStats.IndexOf(label.stat);
    current.text=CraftingText.FormatStat(label,now[i]);
    previewCell.text=preview!=null?CraftingText.FormatStat(label,next[i]):"—";
    float d=next[i]-now[i];
    delta.text=preview!=null?CraftingText.FormatDelta(label,d):"";
    delta.EnableInClassList("better",preview!=null&&Math.Abs(d)>.0005f&&CraftingText.Improves(label,d));
    delta.EnableInClassList("worse",preview!=null&&Math.Abs(d)>.0005f&&!CraftingText.Improves(label,d));
   }
  }
 }
}
