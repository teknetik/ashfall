using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 /// Field pack after the user's Ark reference (30 Sep 2026): pack grid with tabs, filters and search | colonist loadout
 /// and stats | colonist view. Built from the real UXML and catalogs; the colonist view isolates the player per pass.
 public class PackPanelTests
 {
  const BindingFlags Any=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
  static CityCatalog City()=>AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
  static CraftingCatalog Data()=>AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
  static VisualElement Hud()=>AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
  static HashSet<string> Icons()=>new HashSet<string>(City().items.Where(i=>!string.IsNullOrEmpty(i.icon)).Select(i=>i.icon).Concat(new[]{"pack-icon","pistol-icon"}));
  static void Set(object target,string property,object value)=>target.GetType().GetProperty(property,Any).SetValue(target,value);
  sealed class Rig:System.IDisposable
  {
   public GameObject go;public GameSession session;public CraftingSession crafting;public PlayerCombat combat;public ShopModel pack;public CraftingModel model;
   public Rig(bool pistol=true)
   {
    go=new GameObject("pack rig");go.SetActive(false);
    session=go.AddComponent<GameSession>();session.catalog=City();crafting=go.AddComponent<CraftingSession>();crafting.data=Data();
    var player=new GameObject("combat");player.transform.SetParent(go.transform);combat=player.AddComponent<PlayerCombat>();combat.hasPistol=pistol;crafting.combat=combat;
    pack=new ShopModel(City().items);model=new CraftingModel(Data(),City().items,pack,()=>combat.hasPistol);
    Set(session,"Shop",pack);Set(session,"State",CityState.Inventory);
    Set(crafting,"Model",model);Set(crafting,"Session",session);combat.BindLoadout(model.Loadout);
   }
   public void Grant(string id,int n){Assert.That(pack.Grant(id,n,0,out var message),message);}
   public void Dispose(){Object.DestroyImmediate(go);Time.timeScale=1;}
  }
  static List<string> Tiles(VisualElement root)=>root.Query<Button>(className:"inventory-tile").ToList().Select(b=>b.name).ToList();

  [Test] public void CategoriesAndSearchOnlyUseCatalogTagsAndNames()
  {
   var items=City().items;var shop=new ShopModel(items);
   foreach(var id in new[]{"scrap_alloy","grip_stabilised_pistol","alloy_plate","water_flask"})shop.Grant(id,1,0,out _);
   string[] Ids(string category,string search)=>InventoryView.Items(items,shop,InventoryView.FindCategory(category),search).Select(x=>x.id).ToArray();
   Assert.That(Ids("mods",""),Is.EqualTo(new[]{"grip_stabilised_pistol"}));
   Assert.That(Ids("refined",null),Is.EqualTo(new[]{"alloy_plate"}));
   Assert.That(Ids("supplies",""),Does.Contain("water_flask").And.Not.Contain("scrap_alloy"));
   Assert.That(Ids("all","ALLOY"),Is.EqualTo(new[]{"scrap_alloy","alloy_plate"}),"search ignores case and keeps catalog order");
   Assert.That(Ids("salvage","  alloy "),Is.EqualTo(new[]{"scrap_alloy"}),"search trims");
   Assert.That(InventoryView.FindCategory("nonsense").id,Is.EqualTo("all"));
   foreach(var c in InventoryView.Categories.Where(c=>c.tag!=null))Assert.That(items.Any(i=>i.HasTag(c.tag)),c.tag+" is a real catalog tag");
  }

  [Test] public void ModsFilterIncludesWeaponArmourAndImplantAugmentations()
  {
   var items=new[]{new ItemSpec{id="weapon",name="Weapon mod",tags=new[]{"weapon_mod"}},new ItemSpec{id="implant",name="Implant augmentation",tags=new[]{"augmentation"}},new ItemSpec{id="armour",name="Armour mod",tags=new[]{"armour_mod"}},new ItemSpec{id="plate",name="Raw plate",tags=new[]{"refined"}}};
   var pack=new ShopModel(items);foreach(var item in items)Assert.That(pack.Grant(item.id,1,0,out _),Is.True);
   Assert.That(InventoryView.Items(items,pack,InventoryView.FindCategory("mods"),null).Select(i=>i.id),Is.EqualTo(new[]{"weapon","implant","armour"}));
  }

  [Test] public void PackInspectorIsImmediatelyRightOfTheGridAndIndependentOfPreview()
  {
   var root=Hud();
   var content=root.Q("inventory-content");
   Assert.That(content.Children().Select(c=>c.name),Is.EqualTo(new[]{"pack-col","inventory-details","you-col","preview-col"}));
   foreach(var name in new[]{"pack-tab-items","pack-tab-schematics","details-close"})Assert.That(root.Q<Button>(name),Is.Not.Null,name);
   Assert.That(root.Q<TextField>("pack-search"),Is.Not.Null);
   foreach(var name in new[]{"pack-filters","inventory-grid","inventory-overview","loadout-left","loadout-right","colonist-facts","you-stats","preview-view","you-progress-fill"})Assert.That(root.Q(name),Is.Not.Null,name);
   Assert.That(root.Q("pack-col").Contains(root.Q("inventory-scroll")));
   var uss=System.IO.File.ReadAllText("Assets/AthenHill/Resources/Interface/Anchor.uss");
   Assert.That(uss,Does.Contain("#modal.anchor-app"));
   Assert.That(AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/AthenHill/UI/Art/preview-grid.png"),Is.Not.Null);
  }

  [Test] public void PackShowsTheHotbarStripUnderTheGrid()
  {
   using var rig=new Rig();
   rig.Grant("medkit",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   var strip=root.Q("pack-hotbar");
   Assert.That(strip,Is.Not.Null,"the HOTBAR strip is built");
   // Match pass (24 Nov 2026, CONTENT-v2 2.2 option A): the strip stands under the colonist, two rows of five, so the
   // backpack keeps concept 1's three full rows of cells under its header.
   Assert.That(root.Q("pack-figure").Contains(strip),"under the colonist");Assert.That(root.Q("pack-col").Contains(strip),Is.False);
   var rows=strip.Query(className:"pack-hotbar-row").ToList();
   Assert.That(rows.Count,Is.EqualTo(2));Assert.That(rows.All(r=>r.childCount==5),"two rows of five");
   Assert.That(Enumerable.Range(1,10).All(i=>root.Q<Button>("packbar-slot"+i)!=null),"ten cells");
   Assert.That(root.Q<Button>("packbar-slot3").ClassListContains("empty-slot"),Is.False,"the default medkit sits on 3");
   Assert.That(root.Q<Button>("packbar-slot5").ClassListContains("empty-slot"),"5 starts empty");
  }

  // Anchor inventory (24 Nov 2026): the grid opens as item pictures (the concepts), six a row, with the plain count; empty
  // cells are drawn only up to the pack's real capacity (none here: the rig has no character, so no capacity is known);
  // the list view (ledger) is one toggle away and keeps the selection.
  [Test] public void GridFiltersSearchesAndDrawsCellsOnlyUpToCapacity()
  {
   using var rig=new Rig();
   foreach(var (id,n) in new[]{("scrap_alloy",4),("droid_servo_damaged",2),("grip_stabilised_pistol",1),("alloy_plate",3),("lattice_shard",1)})rig.Grant(id,n);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());
   panel.Opened();
   var carried=InventoryView.Items(City().items,rig.pack).Select(i=>"inv-"+i.id).ToList();
   Assert.That(Tiles(root),Is.EqualTo(carried),"one cell per carried item, catalog order");
   Assert.That(panel.Columns(),Is.EqualTo(AnchorInventoryLayout.GridColumns),"item pictures, six a row, before the first layout");
   Assert.That(root.Query(className:"pack-cell").ToList(),Is.Empty,"no known capacity: no empty cells");
   Assert.That(root.Query<Button>(className:"pack-chip").ToList().Count,Is.EqualTo(InventoryView.Categories.Length));
   var shard=root.Q<Button>("inv-lattice_shard");
   Assert.That(shard.ClassListContains("tile-rare"));Assert.That(shard.Q<Label>(className:"inventory-tile-qty").text,Is.EqualTo("1"),"tiles show the plain count");
   Assert.That(shard.Q<Label>(className:"inventory-tile-name").text,Is.EqualTo("Quantum Lattice Shard"));
   Assert.That(shard.Q(className:"pack-tile-frame"),Is.Not.Null,"every cell has its cut-corner frame");
   string selected=panel.SelectedKey;
   panel.ToggleItemFormat();
   Assert.That(panel.SelectedKey,Is.EqualTo(selected),"switching the layout keeps the selected item");
   Assert.That(Tiles(root),Is.EqualTo(carried));
   Assert.That(panel.Columns(),Is.EqualTo(1),"the list view has one column");
   Assert.That(root.Q<Button>("inv-lattice_shard").Q<Label>(className:"pack-ledger-quantity").text,Is.EqualTo("×1"));
   panel.ToggleItemFormat();
   panel.SetFilter("mods");
   Assert.That(Tiles(root),Is.EqualTo(new[]{"inv-grip_stabilised_pistol"}));
   Assert.That(root.Q<Label>("pack-filter-name").text,Is.EqualTo("MODS"));
   Assert.That(root.Q<Button>("pack-filter-mods").ClassListContains("active-chip"));
   panel.SetFilter("all");panel.SetSearch("alloy");
   Assert.That(Tiles(root),Is.EqualTo(new[]{"inv-scrap_alloy","inv-alloy_plate"}));
   Assert.That(root.Q<Label>("pack-summary").text,Does.StartWith("2 of "));
   panel.SetSearch("no such thing");
   Assert.That(Tiles(root),Is.Empty);
   Assert.That(root.Q("inventory-empty").style.display.value,Is.EqualTo(DisplayStyle.Flex));
   Assert.That(root.Q<Label>("inventory-empty-title").text,Is.EqualTo("Nothing here matches."));
   // The message stands above the grid (an empty pack with a known capacity still draws its free cells under it), and
   // the filters have a row of their own under search, order and list (one row clipped them).
   var scrollContent=root.Q<ScrollView>("inventory-scroll").contentContainer;
   Assert.That(scrollContent.IndexOf(root.Q("inventory-empty")),Is.LessThan(scrollContent.IndexOf(root.Q("inventory-grid"))));
   Assert.That(root.Q(className:"pack-tools").Contains(root.Q("pack-filters")),Is.False);
   Assert.That(root.Q("pack-col").Contains(root.Q("pack-filters")),"the filters stay in the pack column (its keyboard handler)");
   panel.SetSearch("");
   Assert.That(Tiles(root),Is.EqualTo(carried));
   // The selected-item strip shows catalog facts only.
   Assert.That(panel.SelectedKey,Is.EqualTo(carried[0]));
   Assert.That(root.Q<Label>("inventory-overview-name").text,Is.EqualTo(City().items.First(i=>"inv-"+i.id==carried[0]).name));
   Assert.That(root.Q<Label>("inventory-overview-quantity").text,Does.Not.Contain("WEIGHT"));
  }

  [Test] public void SchematicsTabListsKnownRecipesWithTheirParts()
  {
   using var rig=new Rig();
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());
   panel.Opened();
   panel.SetTab(PackPanel.Tab.Schematics);
   Assert.That(Tiles(root),Is.EqualTo(new[]{"sch-recipe_field_rifle","sch-recipe_rifle_precision_barrel"}));
   Assert.That(rig.model.Unlock("recipe_alloy_plate"));Assert.That(rig.model.Unlock("recipe_grip_stabilised_pistol"));
   panel.Refresh();
   Assert.That(Tiles(root),Is.EqualTo(new[]{"sch-recipe_alloy_plate","sch-recipe_grip_stabilised_pistol","sch-recipe_field_rifle","sch-recipe_rifle_precision_barrel"}));
   Assert.That(root.Q<Button>("sch-recipe_alloy_plate").ClassListContains("short"),"no parts carried");
   Assert.That(root.Q<Label>("inventory-overview-description").text,Does.StartWith("Parts: ").And.Contain("workbench at Salvage"));
   Assert.That(root.Query<Button>(className:"pack-chip").ToList().Select(b=>b.text),Is.EqualTo(new[]{"ALL","COMPONENTS","MARK I","MARK II","WEAPONS","WEAPON MODS","ARMOUR","PACKS","ARMOUR MODS"}));
   panel.SetFilter("MarkI");
   Assert.That(Tiles(root),Is.EqualTo(new[]{"sch-recipe_grip_stabilised_pistol"}));
   panel.SetTab(PackPanel.Tab.Items);
   Assert.That(root.Query<Button>(className:"pack-chip").ToList().Count,Is.EqualTo(InventoryView.Categories.Length));
  }

  [Test] public void LoadoutShowsTheSidearmFittedModsAndPistolStats()
  {
   using var rig=new Rig();
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());
   panel.Opened();
   var slots=new[]{"sidearm"}.Concat(rig.model.Loadout.Slots).ToList();
   foreach(var slot in slots)Assert.That(root.Q("pack-slot-"+slot),Is.Not.Null,slot);
   Assert.That(root.Q("loadout-left").childCount+root.Q("loadout-right").childCount,Is.EqualTo(slots.Count));
   Assert.That(root.Q("pack-slot-sidearm").ClassListContains("empty"),Is.False,"the pistol is carried");
   Assert.That(root.Q("pack-slot-grip").ClassListContains("empty"));
   var statCells=root.Q("you-pistol-stats").Children().ToList();
   Assert.That(statCells.Count,Is.EqualTo(Data().statLabels.Length));
   var recoil=root.Q("you-stat-recoil");
   Assert.That(recoil.Q<Label>(className:"you-stat-delta").text,Is.EqualTo("base"));
   rig.Grant("grip_stabilised_pistol",1);
   Assert.That(rig.model.TryFit("grip_stabilised_pistol",out var reason),reason);
   panel.Refresh();
   Assert.That(root.Q("pack-slot-grip").ClassListContains("empty"),Is.False);
   var label=Data().statLabels.First(s=>s.stat=="recoil");
   Assert.That(recoil.Q<Label>(className:"you-stat-value").text,Is.EqualTo(CraftingText.FormatStat(label,rig.model.Loadout.Stats.recoil)));
   Assert.That(recoil.Q<Label>(className:"you-stat-delta").ClassListContains("better"),"less recoil is better");
   Assert.That(root.Q<Label>("colonist-mods").text,Is.EqualTo($"1 / {rig.model.Loadout.Slots.Count}"));
   Assert.That(root.Q<Label>("you-progress-label").text,Is.EqualTo("CITY VISIT"));
  }

  [Test] public void WithoutAPistolTheLoadoutSaysSo()
  {
   using var rig=new Rig(false);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());
   panel.Opened();
   Assert.That(root.Q("pack-slot-sidearm").ClassListContains("empty"));
   Assert.That(root.Q("you-pistol-stats").style.display.value,Is.EqualTo(DisplayStyle.None));
   Assert.That(root.Q<Label>(className:"you-stat-note").style.display.value,Is.EqualTo(DisplayStyle.Flex));
  }

  [Test] public void DetailsPreserveTheLiveGridWithoutAnIdlePreview()
  {
   using var rig=new Rig();rig.Grant("lattice_shard",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());
   panel.Opened();
   Assert.That(root.Q("preview-col").style.display.value,Is.EqualTo(DisplayStyle.None));
   Assert.That(root.Q("preview-fallback").style.display.value,Is.EqualTo(DisplayStyle.Flex),"no preview rig: the insignia stands in");
   rig.session.OpenItemDetails("lattice_shard");panel.Refresh();
   Assert.That(root.Q("inventory-details").style.display.value,Is.EqualTo(DisplayStyle.Flex));
   Assert.That(root.Q("preview-col").style.display.value,Is.EqualTo(DisplayStyle.None));
   Assert.That(root.Q("inventory-grid").enabledInHierarchy,Is.True);
   Assert.That(root.Q<Label>("details-title").ClassListContains("rarity-rare"));
   Assert.That(root.Q<Label>("details-prices").text,Is.EqualTo("Rare part · neither Mira nor Brann will trade it"));
   rig.session.CloseItemDetails();panel.Refresh();
   Assert.That(root.Q("inventory-details").style.display.value,Is.EqualTo(DisplayStyle.Flex));
   Assert.That(root.Q<Label>("details-title").text,Is.EqualTo(rig.pack.Spec(panel.SelectedKey.Substring(4)).name));
   Assert.That(root.Q("preview-col").style.display.value,Is.EqualTo(DisplayStyle.None));
  }

  [Test] public void SelectingAnotherGridItemImmediatelyUpdatesTheAdjacentInspector()
  {
   using var rig=new Rig();rig.Grant("scrap_alloy",2);rig.Grant("lattice_shard",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   typeof(PackPanel).GetMethod("Select",Any).Invoke(panel,new object[]{"inv-lattice_shard"});
   Assert.That(root.Q<Label>("details-title").text,Is.EqualTo("Quantum Lattice Shard"));
   // weight and stack are rows of the facts table since 23 Nov (second round); without a character they stay in the quantity text
   var factLabels=root.Q("inventory-details-facts")?.Query<Label>().ToList().Select(l=>l.text).ToList()??new System.Collections.Generic.List<string>();
   Assert.That(root.Q<Label>("details-quantity").text+" "+string.Join(" ",factLabels),Does.Contain("Weight").And.Contain("Stack"));
   Assert.That(root.Q("inventory-grid").enabledInHierarchy,Is.True);
   typeof(PackPanel).GetMethod("Select",Any).Invoke(panel,new object[]{"inv-scrap_alloy"});
   Assert.That(root.Q<Label>("details-title").text,Is.EqualTo(rig.pack.Spec("scrap_alloy").name));
   Assert.That(rig.session.DetailItemId,Is.Null,"selection does not create another modal scope");
  }

  [TestCase(KeyCode.Return)]
  [TestCase(KeyCode.KeypadEnter)]
  public void EnterInspectsWithoutLatchingAnInvisibleDetailsModal(KeyCode key)
  {
   using var rig=new Rig();rig.Grant("lattice_shard",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   using var ev=KeyDownEvent.GetPooled(new Event{type=EventType.KeyDown,keyCode=key});
   typeof(PackPanel).GetMethod("OnTileKey",Any).Invoke(panel,new object[]{ev,"inv-lattice_shard"});
   Assert.That(panel.SelectedKey,Is.EqualTo("inv-lattice_shard"));
   Assert.That(root.Q<Label>("details-title").text,Is.EqualTo("Quantum Lattice Shard"));
   Assert.That(rig.session.DetailItemId,Is.Null,"Esc can close the inventory immediately after keyboard inspection");
   Assert.That(root.Q("inventory-grid").enabledInHierarchy,Is.True);
  }

  [Test] public void WeaponDisplayClonesOnlyMeshesAndRendersOnlyDuringItsOwnPass()
  {
   var rig=new GameObject("weapon preview test");
   try
   {
    var actor=new GameObject("actor");actor.transform.SetParent(rig.transform);var motor=actor.AddComponent<PlayerMotor>();
    var source=GameObject.CreatePrimitive(PrimitiveType.Cube);source.name="source weapon";source.transform.SetParent(rig.transform);source.transform.localScale=new Vector3(2,.4f,.6f);
    var flashCard=GameObject.CreatePrimitive(PrimitiveType.Quad);flashCard.name="flash card";flashCard.transform.SetParent(source.transform,false);
    var flash=source.AddComponent<MuzzleFlash>();flash.card=flashCard.GetComponent<Renderer>();flash.card.enabled=false;
    var sourceRenderer=source.GetComponent<Renderer>();var cameraGo=new GameObject("camera");cameraGo.transform.SetParent(rig.transform);
    var preview=rig.AddComponent<CharacterPreview>();preview.player=motor;preview.previewCamera=cameraGo.AddComponent<Camera>();preview.resolution=new Vector2Int(64,96);
    var keyGo=new GameObject("studio key");keyGo.transform.SetParent(cameraGo.transform,false);keyGo.transform.localPosition=new Vector3(-2,1,2);
    var key=keyGo.AddComponent<Light>();key.intensity=12;key.range=11;key.enabled=false;preview.studioLights=new[]{key};
    var originalPosition=key.transform.localPosition;var originalRotation=key.transform.localRotation;
    Assert.That(preview.SetWeapon(source,null),Is.True);preview.SetActive(true);
    var copy=(GameObject)typeof(CharacterPreview).GetField("weaponRoot",Any).GetValue(preview);
    Assert.That(copy.GetComponentsInChildren<Collider>(),Is.Empty);Assert.That(copy.GetComponentsInChildren<MonoBehaviour>(),Is.Empty);
    Assert.That(copy.GetComponentsInChildren<Renderer>().Length,Is.EqualTo(1),"muzzle flash card is excluded from the static weapon display");
    var display=copy.GetComponentInChildren<Renderer>();
    Assert.That(display.bounds.size.x/display.bounds.size.y,Is.EqualTo(5).Within(.03f),"source proportions survive normalization");Assert.That(display.enabled,Is.False);Assert.That(sourceRenderer.enabled,Is.True);
    typeof(CharacterPreview).GetMethod("Begin",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),preview.previewCamera});
    Assert.That(display.enabled,Is.True);Assert.That(sourceRenderer.enabled,Is.True);Assert.That(source.layer,Is.EqualTo(0));
    typeof(CharacterPreview).GetMethod("End",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),preview.previewCamera});
    Assert.That(display.enabled,Is.False);preview.ShowCharacter();Assert.That(preview.ShowingWeapon,Is.False);Assert.That(source,Is.Not.Null);
    Assert.That(key.transform.localPosition,Is.EqualTo(originalPosition));Assert.That(key.transform.localRotation,Is.EqualTo(originalRotation));
    Assert.That(key.intensity,Is.EqualTo(12));Assert.That(key.range,Is.EqualTo(11));Assert.That(key.enabled,Is.False);
   }
   finally{var made=rig.GetComponent<CharacterPreview>();if(made)made.ReleaseViews();Object.DestroyImmediate(rig);}
  }

  [Test] public void ColonistViewIsolatesThePlayerOnlyForItsOwnPass()
  {
   var go=new GameObject("preview rig");RenderTexture texture=null;
   try
   {
    var player=new GameObject("player");player.transform.SetParent(go.transform);var motor=player.AddComponent<PlayerMotor>();
    var body=GameObject.CreatePrimitive(PrimitiveType.Capsule);body.transform.SetParent(player.transform);var bodyRenderer=body.GetComponent<Renderer>();
    var arms=GameObject.CreatePrimitive(PrimitiveType.Cube);arms.transform.SetParent(player.transform);arms.layer=9;
    var proxy=GameObject.CreatePrimitive(PrimitiveType.Cylinder);proxy.transform.SetParent(player.transform);proxy.GetComponent<Renderer>().shadowCastingMode=ShadowCastingMode.ShadowsOnly;
    var sparks=new GameObject("sparks");sparks.transform.SetParent(player.transform);sparks.AddComponent<ParticleSystem>();
    var sun=new GameObject("sun").AddComponent<Light>();sun.transform.SetParent(go.transform);sun.type=LightType.Directional;
    var lamp=new GameObject("lamp").AddComponent<Light>();lamp.transform.SetParent(go.transform);lamp.type=LightType.Point;lamp.range=4;lamp.transform.position=new Vector3(2,2,0);
    var farLamp=new GameObject("far lamp").AddComponent<Light>();farLamp.transform.SetParent(go.transform);farLamp.type=LightType.Point;farLamp.range=4;farLamp.transform.position=new Vector3(40,2,0);
    var camGo=new GameObject("preview camera");camGo.transform.SetParent(go.transform);var cam=camGo.AddComponent<Camera>();
    var key=new GameObject("key").AddComponent<Light>();key.transform.SetParent(camGo.transform);key.enabled=false;
    var preview=go.AddComponent<CharacterPreview>();
    preview.player=motor;preview.previewCamera=cam;preview.studioLights=new[]{key};preview.muteLights=new[]{sun};preview.resolution=new Vector2Int(64,96);
    preview.SetActive(true);
    bodyRenderer.shadowCastingMode=ShadowCastingMode.ShadowsOnly; // first person hides the colonist after the view opened
    Assert.That(cam.enabled);Assert.That(cam.cullingMask,Is.EqualTo(1<<preview.previewLayer));Assert.That(preview.Texture,Is.Not.Null);
    Assert.That(Vector3.Distance(cam.transform.position,player.transform.position),Is.GreaterThan(preview.distance-.01f));
    var begin=typeof(CharacterPreview).GetMethod("Begin",Any);var end=typeof(CharacterPreview).GetMethod("End",Any);
    var other=new GameObject("world camera");other.transform.SetParent(go.transform);var world=other.AddComponent<Camera>();
    begin.Invoke(preview,new object[]{default(ScriptableRenderContext),world});
    Assert.That(body.layer,Is.EqualTo(0),"other cameras never see the swap");Assert.That(sun.enabled);Assert.That(key.enabled,Is.False);
    begin.Invoke(preview,new object[]{default(ScriptableRenderContext),cam});
    Assert.That(body.layer,Is.EqualTo(preview.previewLayer));Assert.That(arms.layer,Is.EqualTo(9),"first-person arms stay out");
    Assert.That(bodyRenderer.shadowCastingMode,Is.EqualTo(ShadowCastingMode.On),"a first-person-hidden colonist shows whole");
    Assert.That(sun.enabled,Is.False);Assert.That(key.enabled);
    Assert.That(proxy.layer,Is.EqualTo(0),"shadow-only proxies stay out");Assert.That(sparks.layer,Is.EqualTo(0),"effects stay out");
    Assert.That(lamp.enabled,Is.False,"a lamp reaching the colonist is muted for the pass");Assert.That(farLamp.enabled,"distant lamps are untouched");
    end.Invoke(preview,new object[]{default(ScriptableRenderContext),cam});
    Assert.That(body.layer,Is.EqualTo(0));Assert.That(bodyRenderer.shadowCastingMode,Is.EqualTo(ShadowCastingMode.ShadowsOnly));
    Assert.That(sun.enabled);Assert.That(key.enabled,Is.False);Assert.That(lamp.enabled);
    preview.Drag(100);Assert.That(preview.Yaw,Is.EqualTo(100*preview.dragDegreesPerPixel).Within(.001f));
    preview.Drag(1000);Assert.That(preview.Yaw,Is.InRange(-180f,180f));
    preview.SetActive(false);Assert.That(cam.enabled,Is.False);
    texture=preview.Texture;
   }
   finally{Object.DestroyImmediate(go);if(texture){texture.Release();Object.DestroyImmediate(texture);}}
  }

  // ---------------------------------------------------------------- Anchor inventory (24 Nov 2026)
  [Test] public void PagesOfTheAnchorBarSwitchThePackViews()
  {
   using var rig=new Rig();rig.Grant("scrap_alloy",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   Assert.That(root.Q("inventory-panel").userData,Is.SameAs(panel),"the shell finds the pack on its panel");
   Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Items));
   Assert.That(root.Q("inventory-panel").ClassListContains("pack-items-page"));
   panel.ShowPage(PackPanel.Page.Schematics);
   Assert.That(panel.ActiveTab,Is.EqualTo(PackPanel.Tab.Schematics));Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Schematics));
   Assert.That(Tiles(root).All(n=>n.StartsWith("sch-")),"Craft lists the known schematics");
   panel.ShowPage(PackPanel.Page.Equipment);
   Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Equipment));
   Assert.That(root.Q("inventory-panel").ClassListContains("pack-fit-view"));
   Assert.That(root.Q("inventory-details").style.display.value,Is.EqualTo(DisplayStyle.None),"the fit pages have no item pane");
   Assert.That(root.Q("pack-figure").style.display.value,Is.EqualTo(DisplayStyle.None),"the worn-kit figure belongs to the Items page");
   panel.ShowPage(PackPanel.Page.Implants);Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Implants));
   panel.ShowPage(PackPanel.Page.Stats);Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Stats));
   panel.ShowPage(PackPanel.Page.Items);
   Assert.That(panel.CurrentPage,Is.EqualTo(PackPanel.Page.Items));Assert.That(panel.ActiveTab,Is.EqualTo(PackPanel.Tab.Items));
   Assert.That(root.Q("pack-figure").style.display.value,Is.EqualTo(DisplayStyle.Flex));
   // The rig's pack starts every kind at its catalog startingQuantity (ShopModel), so three kinds besides the granted
   // alloy are carried (review-2 code review, fault 1): compare with the carried list, as the grid test does.
   Assert.That(Tiles(root),Is.EqualTo(InventoryView.Items(City().items,rig.pack).Select(i=>"inv-"+i.id)),"the Items page lists what is carried again");
   Assert.That(Tiles(root),Does.Contain("inv-scrap_alloy"));
  }

  /// Review-2 (finding 4): the character pages' narrow pack column filters with one button that cycles the chips; the
  /// chips keep their names and texts for tools, and each draws its word or, under Larger Text, its glyph.
  [Test] public void TheFilterButtonCyclesTheChips()
  {
   using var rig=new Rig();rig.Grant("scrap_alloy",1);rig.Grant("medkit",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   var button=root.Q<Button>("pack-cycle-filter");
   Assert.That(button,Is.Not.Null,"the filter button is built in the tools row");
   Assert.That(button.text,Is.EqualTo("ALL"));
   panel.CycleFilter();Assert.That(panel.Filter,Is.EqualTo("supplies"));Assert.That(button.text,Is.EqualTo("SUPPLIES"));
   Assert.That(root.Q<Button>("pack-filter-supplies").ClassListContains("active-chip"),"the chip row follows the button");
   for(int i=0;i<InventoryView.Categories.Length-1;i++)panel.CycleFilter();
   Assert.That(panel.Filter,Is.EqualTo("all"),"it wraps round");
   var chip=root.Q<Button>("pack-filter-salvage");
   Assert.That(chip.text,Is.EqualTo("SALVAGE"),"the chip keeps its text for tools");
   Assert.That(chip.Q<Label>(className:"pack-chip-word").text,Is.EqualTo("SALVAGE"));Assert.That(chip.Q<AshfallIcon>(className:"pack-chip-icon"),Is.Not.Null);
  }

  [Test] public void SortCyclesCatalogNameWeightAndCount()
  {
   using var rig=new Rig();
   foreach(var (id,n) in new[]{("scrap_alloy",4),("alloy_plate",3),("lattice_shard",1)})rig.Grant(id,n);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   var catalog=InventoryView.Items(City().items,rig.pack).ToList();
   Assert.That(panel.Sort,Is.EqualTo(ItemSort.Catalog));
   Assert.That(Tiles(root),Is.EqualTo(catalog.Select(i=>"inv-"+i.id)),"catalog order stays the default");
   panel.CycleSort();Assert.That(panel.Sort,Is.EqualTo(ItemSort.Name));
   Assert.That(Tiles(root),Is.EqualTo(catalog.OrderBy(i=>i.name,System.StringComparer.OrdinalIgnoreCase).Select(i=>"inv-"+i.id)));
   Assert.That(root.Q<Button>("pack-sort").text,Is.EqualTo("NAME"));
   panel.CycleSort();panel.CycleSort();Assert.That(panel.Sort,Is.EqualTo(ItemSort.Count));
   Assert.That(Tiles(root).First(),Is.EqualTo("inv-scrap_alloy"),"most carried first");
   panel.CycleSort();Assert.That(panel.Sort,Is.EqualTo(ItemSort.Catalog));
  }

  [Test] public void InspectorShowsOnlyRealDataForAConsumableAndAWeapon()
  {
   using var rig=new Rig();rig.Grant("medkit",2);rig.Grant("scrap_pistol",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   typeof(PackPanel).GetMethod("Select",Any).Invoke(panel,new object[]{"inv-medkit"});
   Assert.That(root.Q<Label>("details-kind").text,Is.EqualTo("Consumable"));
   Assert.That(root.Q<Label>("details-tag").text,Does.StartWith("IN PACK"));
   var numbers=root.Q("details-numbers").Query<Label>().ToList().Select(l=>l.text).ToList();
   Assert.That(numbers,Does.Contain("HEALS"),"a medkit says what it heals");
   Assert.That(numbers,Does.Contain(City().Consumable("medkit").restoreHealth.ToString("0")));
   Assert.That(root.Q<Button>("details-action-lock").text,Is.EqualTo("Lock"));
   Assert.That(root.Q("details-sockets").style.display.value,Is.EqualTo(DisplayStyle.None),"a medkit has no sockets");
   typeof(PackPanel).GetMethod("Select",Any).Invoke(panel,new object[]{"inv-scrap_pistol"});
   numbers=root.Q("details-numbers").Query<Label>().ToList().Select(l=>l.text).ToList();
   // Concept 1's five statistic rows (match pass, 24 Nov 2026), then recoil and condition as bars.
   Assert.That(numbers,Does.Contain("DMG").And.Contain("RPM").And.Contain("RNG").And.Contain("ACC").And.Contain("WT"));
   Assert.That(numbers,Does.Contain($"{rig.pack.Spec("scrap_pistol").weightKg:0.0#} kg"),"the weight is the catalog's");
   var bars=root.Q("details-bars").Query<Label>().ToList().Select(l=>l.text).ToList();
   Assert.That(bars,Does.Contain("RECOIL").And.Contain("CONDITION"));
   Assert.That(bars.Any(b=>b.Contains("STABILITY")||b.Contains("HANDLING")||b.Contains("MAG")),Is.False,"nothing the data does not hold");
   Assert.That(root.Q<Label>("details-sockets-title").text,Is.EqualTo($"MOD SLOTS (0/{rig.model.Loadout.Slots.Count})"));
   Assert.That(root.Q("details-mods").childCount,Is.EqualTo(rig.model.Loadout.Slots.Count),"one box per real mod slot");
   Assert.That(root.Q("details-view").style.display.value,Is.EqualTo(DisplayStyle.None),"no preview rig: the illustration stands in");
   Assert.That(root.Q(className:"details-icon-frame").style.display.value,Is.EqualTo(DisplayStyle.Flex));
  }

  [Test] public void LockedAndHotbarCellsCarryTheirMarks()
  {
   using var rig=new Rig();rig.Grant("medkit",1);rig.Grant("scrap_alloy",1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   Assert.That(root.Q<Button>("inv-medkit").Q<Label>(className:"pack-tile-hotkey").text,Is.EqualTo("3"),"the default medkit sits on hotbar 3");
   Assert.That(root.Q<Button>("inv-scrap_alloy").Q<Label>(className:"pack-tile-hotkey").style.display.value,Is.EqualTo(DisplayStyle.None));
   // Every item cell carries the padlock icon; Anchor.uss shows it only under .locked, so the class is the mark.
   var alloy=root.Q<Button>("inv-scrap_alloy");
   Assert.That(alloy.Q(className:"pack-tile-lock"),Is.Not.Null,"the padlock icon is built into the cell");
   Assert.That(alloy.ClassListContains("locked"),Is.False,"no mark before locking");
   Assert.That(alloy.tooltip,Does.Contain("right-click or L to lock"));
   panel.ToggleLock("scrap_alloy");
   alloy=root.Q<Button>("inv-scrap_alloy");
   Assert.That(alloy.ClassListContains("locked"),"the mark shows once locked");
   Assert.That(alloy.tooltip,Does.Contain("locked (right-click or L to unlock)"),"the lock is said in words too");
   Assert.That(root.Q<Button>("inv-medkit").ClassListContains("locked"),Is.False,"only the locked kind is marked");
   panel.ToggleLock("scrap_alloy");
   Assert.That(root.Q<Button>("inv-scrap_alloy").ClassListContains("locked"),Is.False,"unlocking removes the mark");
   var uss=System.IO.File.ReadAllText("Assets/AthenHill/Resources/Interface/Anchor.uss");
   Assert.That(uss,Does.Contain(".inventory-tile.locked > .pack-tile-lock"),"the sheet shows the padlock only on locked cells");
  }

  /// Review, 24 Nov 2026: the pane rebuilt its buttons only when its view changed, and two items whose views read the
  /// same (two salvage stacks) kept the first one's Lock. The pane now carries the item and runs actions at click time.
  [Test] public void InspectorActionsActOnTheItemNowSelected()
  {
   using var rig=new Rig();
   var pair=City().items.Where(i=>i!=null&&i.HasTag("salvage")&&City().Consumable(i.id)==null)
    .GroupBy(i=>(i.rarity,i.maxStack,InventoryView.KindOf(i))).Select(g=>g.Take(2).ToList()).FirstOrDefault(g=>g.Count==2);
   Assert.That(pair,Is.Not.Null,"two salvage items whose panes read the same");
   string a=pair[0].id,b=pair[1].id;
   rig.Grant(a,1);rig.Grant(b,1);
   var root=Hud();var panel=new PackPanel(root,rig.session,rig.crafting,null,Icons());panel.Opened();
   var inspector=(AnchorInspector)typeof(PackPanel).GetField("inspector",Any).GetValue(panel);
   var select=typeof(PackPanel).GetMethod("Select",Any);
   select.Invoke(panel,new object[]{"inv-"+a});
   select.Invoke(panel,new object[]{"inv-"+b});
   Assert.That(inspector.Run("lock"),"the Lock action runs");
   Assert.That(rig.session.Locks.IsLocked(b),"the item on show is locked");
   Assert.That(rig.session.Locks.IsLocked(a),Is.False,"not the item shown before it");
   Assert.That(root.Q<Button>("details-action-lock").text,Is.EqualTo("Unlock"),"the label follows the item");
   select.Invoke(panel,new object[]{"inv-"+a});
   Assert.That(root.Q<Button>("details-action-lock").text,Is.EqualTo("Lock"));
   var hints=panel.Hints(root.Q<Button>("details-action-lock"));
   Assert.That(hints[0].label,Is.EqualTo("Lock"));Assert.That(hints[0].keys,Is.EqualTo(new[]{"Enter"}),"a focused action says what Enter does");
  }

  [Test] public void ItemViewIsASecondCameraThatRendersOnlyItsOwnCopy()
  {
   var rig=new GameObject("item view test");CharacterPreview preview=null;
   try
   {
    var actor=new GameObject("actor");actor.transform.SetParent(rig.transform);var motor=actor.AddComponent<PlayerMotor>();
    var body=GameObject.CreatePrimitive(PrimitiveType.Capsule);body.transform.SetParent(actor.transform);
    var source=GameObject.CreatePrimitive(PrimitiveType.Cube);source.name="source weapon";source.transform.SetParent(rig.transform);source.transform.localScale=new Vector3(2,.4f,.6f);
    var muzzle=new GameObject("muzzle");muzzle.transform.SetParent(source.transform,false);muzzle.transform.localPosition=new Vector3(.5f,0,0);
    var cameraGo=new GameObject("camera");cameraGo.transform.SetParent(rig.transform);
    preview=rig.AddComponent<CharacterPreview>();preview.player=motor;preview.previewCamera=cameraGo.AddComponent<Camera>();preview.resolution=new Vector2Int(64,96);preview.itemResolution=new Vector2Int(96,48);
    // Both views at once, as on the Items page: the colonist camera is running while the item camera is.
    preview.SetActive(true);Assert.That(preview.Active,"the colonist camera runs");
    Assert.That(preview.SetItem(source,null,muzzle.transform),Is.True);preview.SetItemActive(true);
    Assert.That(preview.ItemActive);Assert.That(preview.ItemTexture,Is.Not.Null);
    var copy=(GameObject)typeof(CharacterPreview).GetField("itemRoot",Any).GetValue(preview);
    Assert.That(copy.GetComponentsInChildren<Collider>(),Is.Empty);
    var display=copy.GetComponentInChildren<Renderer>();Assert.That(display.enabled,Is.False,"off outside its own pass");
    var itemCamera=(Camera)typeof(CharacterPreview).GetField("itemCamera",Any).GetValue(preview);
    Assert.That(itemCamera,Is.Not.SameAs(preview.previewCamera));Assert.That(itemCamera.cullingMask,Is.EqualTo(1<<preview.previewLayer));
    typeof(CharacterPreview).GetMethod("Begin",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),preview.previewCamera});
    Assert.That(body.layer,Is.EqualTo(preview.previewLayer),"the colonist camera's own pass did run");
    Assert.That(display.enabled,Is.False,"the colonist camera's pass does not draw the item copy");
    typeof(CharacterPreview).GetMethod("End",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),preview.previewCamera});
    Assert.That(body.layer,Is.EqualTo(0));
    typeof(CharacterPreview).GetMethod("Begin",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),itemCamera});
    Assert.That(display.enabled,Is.True);
    typeof(CharacterPreview).GetMethod("End",Any).Invoke(preview,new object[]{default(ScriptableRenderContext),itemCamera});
    Assert.That(display.enabled,Is.False);
    preview.ItemTurn(200);Assert.That(preview.ItemYaw,Is.InRange(-180f,180f));
    preview.ItemTilt(90);Assert.That(preview.ItemPitch,Is.EqualTo(45));
    preview.ClearItem();Assert.That(preview.ItemActive,Is.False);Assert.That(preview.ShowingItem,Is.False);Assert.That(source,Is.Not.Null);
    // OnDestroy does not run in Edit Mode: ReleaseViews frees the item camera (a root object) and both textures.
    var itemCameraObject=itemCamera.gameObject;var itemTexture=preview.ItemTexture;
    preview.ReleaseViews();
    Assert.That(itemCameraObject==null,"the item camera's object is destroyed");Assert.That(itemTexture==null,"the item texture is destroyed");
    Assert.That(preview.Texture,Is.Null);Assert.That(preview.ItemTexture,Is.Null);
   }
   finally{if(preview)preview.ReleaseViews();Object.DestroyImmediate(rig);}
  }
 }

 /// The Anchor's application bar as data (LatticeShell / AnchorApps, 24 Nov 2026).
 public class AnchorShellTests
 {
  [Test] public void BarHasTheNineApplicationsInOrderWithTheirStatesAndPages()
  {
   Assert.That(AnchorApps.Bar,Is.EqualTo(new[]{AnchorApp.Inventory,AnchorApp.Equipment,AnchorApp.Implants,AnchorApp.Stats,AnchorApp.Craft,AnchorApp.Map,AnchorApp.Journal,AnchorApp.Diagnostics,AnchorApp.Assistant}));
   Assert.That(AnchorApps.Bar.Take(5).All(a=>AnchorApps.StateOf(a)==CityState.Inventory),"five pages of the one Inventory state");
   Assert.That(AnchorApps.StateOf(AnchorApp.Map),Is.EqualTo(CityState.Map));
   Assert.That(AnchorApps.StateOf(AnchorApp.Journal),Is.EqualTo(CityState.Journal));
   Assert.That(AnchorApps.StateOf(AnchorApp.Diagnostics),Is.EqualTo(CityState.Lattice));
   Assert.That(AnchorApps.StateOf(AnchorApp.Assistant),Is.EqualTo(CityState.Slate));
   foreach(var app in AnchorApps.Bar)
   {
    Assert.That(GameSession.IsPersonalApp(AnchorApps.StateOf(app)),app.ToString());
    Assert.That(AnchorApps.FromState(AnchorApps.StateOf(app),AnchorApps.PageOf(app)),Is.EqualTo(app),"round trip "+app);
    Assert.That(AnchorApps.TryParse(AnchorApps.ElementName(app),out var parsed)&&parsed==app,app.ToString());
   }
   Assert.That(AnchorApps.PageOf(AnchorApp.Craft),Is.EqualTo(PackPanel.Page.Schematics));
  }

  [Test] public void ElementNamesKeepTheOnesToolsUseAndAddFourInTheSamePattern()
  {
   Assert.That(AnchorApps.Bar.Select(AnchorApps.ElementName),Is.EqualTo(new[]{"lattice-app-inventory","lattice-app-equipment","lattice-app-implants","lattice-app-stats","lattice-app-craft","lattice-app-map","lattice-app-journal","lattice-app-lattice","lattice-app-slate"}));
   Assert.That(AnchorApps.Label(AnchorApp.Diagnostics),Is.EqualTo("Diagnostics"),"the home application's player-facing name");
   Assert.That(AnchorApps.Key(AnchorApp.Inventory),Is.EqualTo("Tab"));Assert.That(AnchorApps.Key(AnchorApp.Diagnostics),Is.EqualTo("F1"));
   Assert.That(AnchorApps.Key(AnchorApp.Equipment),Is.Null,"the pack pages other than Inventory have no key of their own");
   Assert.That(AnchorApps.CloseKey(CityState.Inventory),Is.EqualTo("Tab"));Assert.That(AnchorApps.CloseKey(CityState.Slate),Is.EqualTo("L"));
  }

  [Test] public void CtrlArrowsWalkTheBarInOrderAndWrap()
  {
   Assert.That(AnchorApps.Step(AnchorApp.Inventory,1),Is.EqualTo(AnchorApp.Equipment));
   Assert.That(AnchorApps.Step(AnchorApp.Craft,1),Is.EqualTo(AnchorApp.Map));
   Assert.That(AnchorApps.Step(AnchorApp.Assistant,1),Is.EqualTo(AnchorApp.Inventory));
   Assert.That(AnchorApps.Step(AnchorApp.Inventory,-1),Is.EqualTo(AnchorApp.Assistant));
   var at=AnchorApp.Map;for(int i=0;i<AnchorApps.Bar.Length;i++)at=AnchorApps.Step(at,1);
   Assert.That(at,Is.EqualTo(AnchorApp.Map),"nine steps come round");
   // Without a live shell (Edit Mode) the static Adjacent walks the same bar from the state's own entry.
   Assert.That(LatticeShell.Adjacent(CityState.Map,1),Is.EqualTo(CityState.Journal));
   Assert.That(LatticeShell.Adjacent(CityState.Map,-1),Is.EqualTo(CityState.Inventory),"left of Map is Craft, a page of Inventory");
   Assert.That(LatticeShell.Adjacent(CityState.Slate,1),Is.EqualTo(CityState.Inventory));
  }

  /// Review, 24 Nov 2026: Ctrl+arrows did not skip greyed-out entries, so without the crafting data the walk turned
  /// back into Inventory at Craft and never reached Map, Journal, Diagnostics or Assistant.
  [Test] public void CtrlArrowsSkipEntriesThatCannotOpen()
  {
   bool NoCraft(AnchorApp a)=>a!=AnchorApp.Craft;
   Assert.That(AnchorApps.Step(AnchorApp.Stats,1,NoCraft),Is.EqualTo(AnchorApp.Map));
   Assert.That(AnchorApps.Step(AnchorApp.Map,-1,NoCraft),Is.EqualTo(AnchorApp.Stats));
   bool NoCharacter(AnchorApp a)=>a!=AnchorApp.Equipment&&a!=AnchorApp.Implants&&a!=AnchorApp.Stats;
   Assert.That(AnchorApps.Step(AnchorApp.Inventory,1,NoCharacter),Is.EqualTo(AnchorApp.Craft));
   Assert.That(AnchorApps.Step(AnchorApp.Craft,-1,NoCharacter),Is.EqualTo(AnchorApp.Inventory));
   var visited=new HashSet<AnchorApp>();var at=AnchorApp.Inventory;
   for(int i=0;i<AnchorApps.Bar.Length;i++){at=AnchorApps.Step(at,1,NoCraft);visited.Add(at);}
   Assert.That(visited,Is.SupersetOf(new[]{AnchorApp.Map,AnchorApp.Journal,AnchorApp.Diagnostics,AnchorApp.Assistant}));
   Assert.That(visited.Contains(AnchorApp.Craft),Is.False);
   Assert.That(AnchorApps.Step(AnchorApp.Map,1,_=>false),Is.EqualTo(AnchorApp.Map),"nothing usable: stays put");
   Assert.That(AnchorApps.Step(AnchorApp.Map,1,null),Is.EqualTo(AnchorApp.Journal),"no filter: the plain walk");
  }

  /// The footer keeps the leading hints that fit whole and drops the rest (review: the leading caps were cut).
  [Test] public void FooterHintsThatDoNotFitAreDroppedWholeFromTheEnd()
  {
   var widths=new List<float>{100,80,120,60};
   Assert.That(AnchorInventoryLayout.FitCount(widths,400,0),Is.EqualTo(4));
   Assert.That(AnchorInventoryLayout.FitCount(widths,300,0),Is.EqualTo(3),"exact fit");
   Assert.That(AnchorInventoryLayout.FitCount(widths,299,0),Is.EqualTo(2),"the third would cross the edge");
   Assert.That(AnchorInventoryLayout.FitCount(widths,99,0),Is.EqualTo(0));
   Assert.That(AnchorInventoryLayout.FitCount(widths,310,10),Is.EqualTo(2),"gaps count");
   Assert.That(AnchorInventoryLayout.FitCount(null,300,0),Is.EqualTo(0));
   bool[] kept=null;
   int n=AnchorInventoryLayout.FitByClass(new float[]{90,80,70},new[]{4,2,0},170,10,ref kept);
   Assert.That(n,Is.EqualTo(2),"Nav drops before ScreenKey and Close (RULES 1.3)");
   Assert.That(kept,Is.EqualTo(new[]{false,true,true}));
  }

  [Test] public void FooterLinesBecomeKeyHints()
  {
   var hints=AnchorApps.ParseHints("↑↓ · Mission     T · Track     J / Esc · Close");
   Assert.That(hints.Count,Is.EqualTo(3));
   Assert.That(hints[0].keys,Is.EqualTo(new[]{"↑","↓"}));Assert.That(hints[0].label,Is.EqualTo("Mission"));
   Assert.That(hints[2].keys,Is.EqualTo(new[]{"J","Esc"}));Assert.That(AnchorApps.IsCloseHint(hints[2]));
   var slate=AnchorApps.ParseHints("Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close");
   Assert.That(slate[1].keys,Is.EqualTo(new[]{"Alt","←","→"}));Assert.That(slate[1].label,Is.EqualTo("Back / forward"));
   Assert.That(AnchorApps.ParseHints("Ctrl + arrows · Switch app")[0].keys,Is.EqualTo(new[]{"Ctrl","←","→"}));
   Assert.That(AnchorApps.ParseHints("Select to inspect")[0].keys,Is.Empty);
   Assert.That(AnchorApps.ParseHints(null),Is.Empty);
  }

  /// The Anchor sheet loads, and every rule in it either hangs under the modal while it is an Anchor application or
  /// styles elements only the Anchor shell and inventory make, so the counters, pause and settings windows that share
  /// the modal are untouched.
  [Test] public void AnchorSheetLoadsAndStylesOnlyTheAnchor()
  {
   Assert.That(Resources.Load<StyleSheet>(LatticeShell.StylePath),Is.Not.Null,"Resources/Interface/Anchor.uss imports as a style sheet");
   string uss=System.IO.File.ReadAllText("Assets/AthenHill/Resources/Interface/Anchor.uss");
   uss=System.Text.RegularExpressions.Regex.Replace(uss,@"/\*.*?\*/","",System.Text.RegularExpressions.RegexOptions.Singleline);
   var own=new[]{"#modal.anchor-app","#anchor-host > #modal.anchor-hosted.anchor-app","#anchor-host.lattice-large-text > #modal.anchor-hosted.anchor-app","#shade > #modal.anchor-app",".anchor-",".pack-tile-frame",".pack-worn-slot",".inventory-tile:",".inventory-tile.",".pack-cell >",".details-action"};
   // The Larger Text rules hang the same scoped selectors under the root class that carries the setting.
   var largerText=new[]{".lattice-large-text ",".af-larger-text "};
   foreach(System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(uss,@"([^{}]+)\{"))
    foreach(var selector in m.Groups[1].Value.Split(','))
    {
     string s=selector.Trim();
     foreach(var prefix in largerText)if(s.StartsWith(prefix,System.StringComparison.Ordinal))s=s.Substring(prefix.Length);
     Assert.That(own.Any(o=>s.StartsWith(o,System.StringComparison.Ordinal)),"scoped: "+selector.Trim());
     // Review, 24 Nov 2026: a descendant .modal-heading rule also caught the item pane's heading (it is one too) and
     // squeezed it into the close box. Only the modal's own heading, its direct child, is the close box.
     Assert.That(System.Text.RegularExpressions.Regex.IsMatch(s,@"#modal\.anchor-app\s+\.modal-heading"),Is.False,"descendant .modal-heading: "+s);
    }
   Assert.That(uss,Does.Contain("#modal.anchor-app > .modal-heading"));
   Assert.That(uss,Does.Not.Match(@"font-size:\s*1[0-4]px"),"type comes from the kit's steps, so Larger Text scales it");
  }
 }

 /// The Anchor inventory's layout arithmetic (AnchorInventoryLayout) and its tag-derived words (InventoryView).
 public class AnchorInventoryLayoutTests
 {
  /// Review-2 (25 Nov 2026, findings 13 and 14): concept 1's leaders run along one axis from the box, then at 45 degrees
  /// into the part; a part further across than along gets a short stub, the 45-degree run, then a straight finish.
  [Test] public void LeadersRunAlongTheirAxisThenAt45Degrees()
  {
   var p=new Vector2[4];
   int n=AnchorInventoryLayout.Route(new Vector2(0,0),new Vector2(100,30),false,10,p);
   Assert.That(n,Is.EqualTo(3));Assert.That(p[1],Is.EqualTo(new Vector2(70,0)),"horizontal from a worn box, then 45 degrees");
   n=AnchorInventoryLayout.Route(new Vector2(0,0),new Vector2(-20,-90),true,6,p);
   Assert.That(n,Is.EqualTo(3));Assert.That(p[1],Is.EqualTo(new Vector2(0,-70)),"vertical from a mod box, then 45 degrees");
   n=AnchorInventoryLayout.Route(new Vector2(0,0),new Vector2(30,100),false,10,p);
   Assert.That(n,Is.EqualTo(4),"stub, 45 degrees, then straight down");
   Assert.That(p[1],Is.EqualTo(new Vector2(10,0)));Assert.That(p[2],Is.EqualTo(new Vector2(30,20)));Assert.That(p[3],Is.EqualTo(new Vector2(30,100)));
   for(int i=1;i<n;i++){var d=p[i]-p[i-1];Assert.That(Mathf.Abs(d.x)<.001f||Mathf.Abs(d.y)<.001f||Mathf.Abs(Mathf.Abs(d.x)-Mathf.Abs(d.y))<.001f,"each run is orthogonal or 45 degrees");}
   n=AnchorInventoryLayout.Route(new Vector2(5,5),new Vector2(5,5),false,10,p);Assert.That(n,Is.EqualTo(1),"no line for a point");
   var clamped=AnchorInventoryLayout.ClampInto(new Vector2(1.2f,.5f),new Rect(.1f,.2f,.8f,.6f),.02f);
   Assert.That(clamped.x,Is.EqualTo(.88f).Within(1e-4f));Assert.That(clamped.y,Is.EqualTo(.5f).Within(1e-4f),"a leader's end stays on the model");
  }
  [Test] public void ListsShowWholeRowsOnly()
  {
   Assert.That(AnchorInventoryLayout.WholeRows(100,19,0),Is.EqualTo(95));
   Assert.That(AnchorInventoryLayout.WholeRows(37.9f,19,0),Is.EqualTo(19));
   Assert.That(AnchorInventoryLayout.WholeRows(10,19,0),Is.EqualTo(0));
   Assert.That(AnchorInventoryLayout.WholeRows(100,19,8),Is.EqualTo(76));
  }
  /// Task workspace item 1 (25 Nov 2026): a scroll view's foot moves up to the end of the last row that ends whole; a
  /// programmatic scroll moves on to the end of a row it cut at the top.
  [Test] public void ScrollFootEndsOnAWholeRow()
  {
   var rows=new List<Vector2>{new Vector2(0,20),new Vector2(20,40),new Vector2(40,60),new Vector2(60,80),new Vector2(5,15)};
   Assert.That(AnchorScrollFit.CutAt(rows,70,0),Is.EqualTo(60),"the row 60-80 is cut at 70: the foot moves to 60");
   Assert.That(AnchorScrollFit.CutAt(rows,60,0),Is.EqualTo(60),"already on a boundary");
   // a box spanning two rows moves the foot above both
   rows.Add(new Vector2(30,55));
   Assert.That(AnchorScrollFit.CutAt(rows,50,0),Is.EqualTo(20),"40-60 cut at 50, then 30-55 cut at 40: up to 20 (20-40 straddles 30)");
   Assert.That(AnchorScrollFit.CutAt(rows,50,25),Is.EqualTo(25),"never above the floor");
   Assert.That(AnchorScrollFit.CutDown(new List<Vector2>{new Vector2(0,20),new Vector2(20,40)},12),Is.EqualTo(20),"a top cut moves on to the row's end");
   Assert.That(AnchorScrollFit.CutDown(new List<Vector2>{new Vector2(0,20),new Vector2(20,40)},20),Is.EqualTo(20));
  }
  /// Task workspace item 2: a worn-kit leader ends at the body's outline on its box's side (concept 1), as near the part's
  /// height as a run along the row and then 45 degrees allows, never inside the body.
  [Test] public void LeadersEndAtTheBodysEdge()
  {
   // a body 40 wide centred at x 100 from y 0 to 200, arms out to 30 either side between y 40 and 60
   System.Func<float,(bool,float,float)> span=y=>y<0||y>200?(false,0f,0f):y>=40&&y<=60?(true,70f,130f):(true,80f,120f);
   Assert.That(AnchorInventoryLayout.EdgeEnd(new Vector2(20,100),new Vector2(100,100),false,span,8,3,out var e),Is.True);
   Assert.That(e.x,Is.EqualTo(77).Within(.01f),"the left box's leader stops 3 units off the left edge");Assert.That(e.y,Is.EqualTo(100).Within(.01f));
   Assert.That(AnchorInventoryLayout.EdgeEnd(new Vector2(180,100),new Vector2(100,100),true,span,8,3,out e),Is.True);
   Assert.That(e.x,Is.EqualTo(123).Within(.01f),"the right box's from the right edge");
   // a part far above the box (verify-2 #3): the end stays at the body part's true height on the outline, never clamped away to a lower limb
   Assert.That(AnchorInventoryLayout.EdgeEnd(new Vector2(20,180),new Vector2(100,20),false,span,8,3,out e),Is.True);
   Assert.That(e.x,Is.LessThanOrEqualTo(span(e.y).Item2-2.9f),"outside the outline at its height");
   Assert.That(e.y,Is.EqualTo(20).Within(.01f),"ends at the body part's true height (verify-2 #3)");
   // nothing of the body: no end
   Assert.That(AnchorInventoryLayout.EdgeEnd(new Vector2(20,300),new Vector2(100,400),false,_=>(false,0f,0f),8,3,out _),Is.False);
  }

  [Test] public void CellsAreDrawnOnlyUpToTheRealCapacity()
  {
   Assert.That(AnchorInventoryLayout.CellCount(5,40,false),Is.EqualTo(40),"five items and 35 free slots");
   Assert.That(AnchorInventoryLayout.CellCount(5,40,true),Is.EqualTo(5),"a filtered grid shows only what matches");
   Assert.That(AnchorInventoryLayout.CellCount(5,0,false),Is.EqualTo(5),"no known capacity: no free cells");
   Assert.That(AnchorInventoryLayout.CellCount(44,40,false),Is.EqualTo(44),"an overfull pack shows every item");
   Assert.That(AnchorInventoryLayout.CellCount(0,24,false),Is.EqualTo(24));
  }

  [TestCase(300f,540f,5,6)]
  [TestCase(260f,380f,5,6)]
  [TestCase(420f,700f,5,6)]
  [TestCase(300f,540f,1,0)]
  public void WornBoxesStayInsideTheStageInTwoColumnsWithoutOverlap(float width,float height,int left,int right)
  {
   const float box=AnchorInventoryLayout.BoxSize;
   var rects=AnchorInventoryLayout.FigureBoxes(new Vector2(width,height),box,left,right);
   Assert.That(rects.Length,Is.EqualTo(left+right));
   var stage=new Rect(0,0,width,height);
   for(int i=0;i<rects.Length;i++)
   {
    Assert.That(stage.Contains(rects[i].min)&&rects[i].xMax<=width+.01f&&rects[i].yMax<=height+.01f,$"box {i} inside {rects[i]}");
    Assert.That(rects[i].x,Is.EqualTo(i<left?0:width-box).Within(.01f),"column");
    for(int j=i+1;j<rects.Length;j++)Assert.That(rects[i].Overlaps(rects[j]),Is.False,$"boxes {i} and {j}");
   }
   var area=AnchorInventoryLayout.FigureArea(new Vector2(width,height),box,AnchorInventoryLayout.FigureGap);
   Assert.That(area.xMin,Is.GreaterThanOrEqualTo(box));Assert.That(area.xMax,Is.LessThanOrEqualTo(width-box));
  }

  /// Match pass (24 Nov 2026): the worn-kit boxes are sized from the stage so six stand in a column with a gap between
  /// each (they touched at a 62-unit pitch), and the bar shows icons only when a label could not be whole.
  [TestCase(300f,420f,6)]
  [TestCase(260f,330f,6)]
  [TestCase(360f,600f,6)]
  [TestCase(300f,420f,5)]
  public void WornBoxesKeepAGapBetweenThemAtAnyStageSize(float width,float height,int column)
  {
   float box=AnchorInventoryLayout.BoxFor(new Vector2(width,height),column);
   Assert.That(box,Is.InRange(AnchorInventoryLayout.MinBoxSize,AnchorInventoryLayout.BoxSize));
   var rects=AnchorInventoryLayout.FigureBoxes(new Vector2(width,height),box,column,column);
   for(int i=1;i<column;i++)Assert.That(rects[i].yMin-rects[i-1].yMax,Is.GreaterThanOrEqualTo(AnchorInventoryLayout.MinBoxGap-.01f),$"gap above box {i}");
   Assert.That(rects[column-1].yMax,Is.LessThanOrEqualTo(height+.01f));
  }
  [Test] public void TheBarKeepsLabelsWholeOrShowsIcons()
  {
   // DIAGNOSTICS at the caption step is about 73 units; nine entries across 870 units with 8 units of chrome each.
   Assert.That(AnchorInventoryLayout.BarNeedsIcons(73,870,9,8),Is.False,"every label fits whole");
   Assert.That(AnchorInventoryLayout.BarNeedsIcons(92,870,9,8),Is.True,"Larger Text: icons for the inactive entries");
   Assert.That(AnchorInventoryLayout.BarNeedsIcons(92,1200,9,8),Is.False);
  }

  [Test] public void PicturesFitTheirBoxCentredAtTheirAspect()
  {
   var tall=AnchorInventoryLayout.FitRect(new Rect(10,20,300,300),640f/1040f);
   Assert.That(tall.height,Is.EqualTo(300).Within(.01f));Assert.That(tall.width/tall.height,Is.EqualTo(640f/1040f).Within(.001f));
   Assert.That(tall.center.x,Is.EqualTo(160).Within(.01f));
   var wide=AnchorInventoryLayout.FitRect(new Rect(0,0,300,300),2f);
   Assert.That(wide.width,Is.EqualTo(300).Within(.01f));Assert.That(wide.center.y,Is.EqualTo(150).Within(.01f));
   Assert.That(AnchorInventoryLayout.LeaderStart(new Rect(0,10,60,60),false),Is.EqualTo(new Vector2(60,40)));
   Assert.That(AnchorInventoryLayout.LeaderStart(new Rect(240,10,60,60),true),Is.EqualTo(new Vector2(240,40)));
  }

  [Test] public void SortIsStableAndCatalogOrderIsTheDefault()
  {
   var items=new[]{new ItemSpec{id="b",name="Bolt",weightKg=1},new ItemSpec{id="a",name="anvil",weightKg=5},new ItemSpec{id="c",name="Cable",weightKg=1}};
   var counts=new System.Collections.Generic.Dictionary<string,int>{{"a",1},{"b",3},{"c",3}};
   string[] Ids(ItemSort s)=>InventoryView.Sorted(items,s,id=>counts[id]).Select(i=>i.id).ToArray();
   Assert.That(Ids(ItemSort.Catalog),Is.EqualTo(new[]{"b","a","c"}));
   Assert.That(Ids(ItemSort.Name),Is.EqualTo(new[]{"a","b","c"}),"names ignore case");
   Assert.That(Ids(ItemSort.Weight),Is.EqualTo(new[]{"a","b","c"}),"heaviest first, ties in catalog order");
   Assert.That(Ids(ItemSort.Count),Is.EqualTo(new[]{"b","c","a"}),"most carried first, ties in catalog order");
   Assert.That(InventoryView.NextSort(ItemSort.Count),Is.EqualTo(ItemSort.Catalog));
  }

  [Test] public void KindsComeFromCatalogTagsOnly()
  {
   Assert.That(InventoryView.KindOf(new ItemSpec{tags=new[]{"weapon","weapon:primary"}}),Is.EqualTo("Primary weapon"));
   Assert.That(InventoryView.KindOf(new ItemSpec{tags=new[]{"consumable","medical"}}),Is.EqualTo("Consumable"));
   Assert.That(InventoryView.KindOf(new ItemSpec{tags=new[]{"salvage","tier:1"}}),Is.EqualTo("Salvage"));
   Assert.That(InventoryView.KindOf(new ItemSpec{tags=new string[0]}),Is.EqualTo("Item"));
   foreach(var item in AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset").items)
   {
    Assert.That(InventoryView.KindOf(item),Is.Not.Empty,item.id);
    Assert.That(AshfallVectorLibrary.Icon(InventoryView.KindIcon(item)),Is.Not.Null,item.id+" kind glyph exists in icons.json");
   }
  }
 }
}
