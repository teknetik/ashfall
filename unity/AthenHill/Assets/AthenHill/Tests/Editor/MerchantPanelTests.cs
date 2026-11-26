using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill.Tests
{
 public class MerchantPanelTests
 {
  [Test] public void CounterStockRespectsVendorPolicyAndRarePartRules()
  {
   var supplies=new ItemSpec{id="water",name="Water",buyPrice=4,sellPrice=2};
   var gear=new ItemSpec{id="plate",name="Plate",buyPrice=30,sellPrice=8,tags=new[]{"armour"}};
   var part=new ItemSpec{id="wire",name="Wire",partsPrice=8,sellPrice=2,sellOnly=true};
   var rare=new ItemSpec{id="core",name="Core",partsPrice=60,sellPrice=5,sellOnly=true,rarity=ItemRarity.Rare};
   var reward=new ItemSpec{id="reward",name="Reward",buyPrice=0,excludeFromTrade=true};
   var general=new ShopProfile();var salvage=new ShopProfile{supplies=false,parts=true,salvage=true};
   Assert.That(MerchantStock.CanBuy(supplies,general));Assert.That(MerchantStock.CanBuy(gear,general));
   Assert.That(MerchantStock.CanBuy(gear,salvage),Is.False);Assert.That(MerchantStock.CanBuy(part,salvage));
   Assert.That(MerchantStock.CanBuy(rare,general),Is.False);Assert.That(MerchantStock.CanBuy(reward,general),Is.False);
   Assert.That(MerchantStock.CanSell(gear,salvage),Is.False);Assert.That(MerchantStock.CanSell(rare,salvage));
   Assert.That(MerchantStock.Price(part,general,false),Is.EqualTo(8));Assert.That(MerchantStock.Price(part,general,true),Is.EqualTo(2));
  }
  [Test] public void InventoryAndSearchDriveSellListWithoutFabricatingStock()
  {
   var catalog=ScriptableObject.CreateInstance<CityCatalog>();catalog.items=new[]{new ItemSpec{id="plate",name="Armour Plate",description="A bolted liner",buyPrice=20,sellPrice=5,tags=new[]{"armour"}},new ItemSpec{id="water",name="Water",buyPrice=4,sellPrice=2}};
   try
   {
    var pack=new ShopModel(catalog.items,25);var profile=new ShopProfile();
    Assert.That(MerchantStock.Items(catalog,pack,profile,true),Is.Empty);
    pack.Grant("plate",1,0,out _);
    Assert.That(MerchantStock.Items(catalog,pack,profile,true," BOLTED ","Equipment").Select(x=>x.id),Is.EqualTo(new[]{"plate"}));
    Assert.That(MerchantStock.Items(catalog,pack,profile,false,"water").Select(x=>x.id),Is.EqualTo(new[]{"water"}));
   }
   finally{Object.DestroyImmediate(catalog);}
  }
  [Test] public void StockSelectionUpdatesDetailedPaneAndPurchaseRemainsAtomic()
  {
   var catalog=AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
   var root=AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
   var go=new GameObject("merchant test");go.SetActive(false);
   try
   {
    var session=go.AddComponent<GameSession>();session.catalog=catalog;var pack=new ShopModel(catalog.items,25);
    typeof(GameSession).GetProperty("Shop").SetValue(session,pack);typeof(GameSession).GetProperty("State").SetValue(session,CityState.Shop);
    var panel=new MerchantPanel(root,session,null);panel.Refresh();panel.Select("water_flask");
    Assert.That(root.Q<Label>("merchant-name").text,Is.EqualTo("Water Flask"));
    Assert.That(root.Q<Label>("merchant-after").text,Does.Contain("21"));
    Assert.That(root.Q<Button>("merchant-trade").enabledSelf);
    panel.Select("medkit");
    Assert.That(root.Q<Button>("merchant-item-medkit").tabIndex,Is.Zero);
    Assert.That(root.Q<Button>("merchant-item-water_flask").tabIndex,Is.EqualTo(-1));
    panel.Select("water_flask");
    typeof(MerchantPanel).GetMethod("Trade",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(panel,null);
    Assert.That(pack.Credits,Is.EqualTo(21));Assert.That(pack.Quantity("water_flask"),Is.EqualTo(1));Assert.That(session.boughtFlask);
    panel.SetMode(true);panel.Select("scrap_coil");
    typeof(MerchantPanel).GetMethod("Trade",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(panel,null);
    Assert.That(pack.Credits,Is.EqualTo(22));Assert.That(pack.Quantity("scrap_coil"),Is.Zero);Assert.That(session.soldScrap);
    pack.CapacityFailure=_=>"Pack capacity is full.";panel.SetMode(false);panel.Select("water_flask");
    Assert.That(root.Q<Button>("merchant-trade").enabledSelf,Is.False);
    Assert.That(pack.Credits,Is.EqualTo(22));Assert.That(pack.Quantity("water_flask"),Is.EqualTo(1));
   }
   finally{Object.DestroyImmediate(go);Time.timeScale=1;}
  }

  [Test] public void TradeStationRulesApplyLockIconsScrollableCardAndScopedStyles()
  {
   var catalog=AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
   var charCatalog=AssetDatabase.LoadAssetAtPath<CharacterCatalog>("Assets/AthenHill/Resources/CharacterCatalog.asset");
   var root=AssetDatabase.LoadAssetAtPath<VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
   var go=new GameObject("trade rules test");go.SetActive(false);
   try
   {
    var session=go.AddComponent<GameSession>();session.catalog=catalog;
    var pack=new ShopModel(catalog.items,25);
    var character=new CharacterModel(charCatalog,pack);
    typeof(GameSession).GetProperty("Shop").SetValue(session,pack);
    typeof(GameSession).GetProperty("Character").SetValue(session,character);
    typeof(GameSession).GetProperty("State").SetValue(session,CityState.Shop);

    var merchant=new MerchantPanel(root,session,null);
    merchant.Opened();
    Assert.That(root.Q("shop-panel").ClassListContains(HudWindowLayout.NoDragClass));
    Assert.That(root.Q("modal").ClassListContains(TradeStationKit.CounterModalClass));
    var implant=catalog.items.FirstOrDefault(i=>i!=null&&i.HasTag("implant")&&MerchantStock.CanBuy(i,session.ActiveShop));
    if(implant!=null)
    {
     merchant.Select(implant.id);
     var tradeBtn=root.Q<Button>("merchant-trade");
     Assert.That(tradeBtn.enabledSelf,Is.False,"25 cr cannot afford an implant");
     var lockIc=tradeBtn.Q<AshfallIcon>(className:"st-btn-icon");
     Assert.That(lockIc,Is.Not.Null);
     Assert.That(lockIc.Icon,Is.EqualTo("lock"),"RULES 3: disabled trade button carries lock icon");
     var detailScroll=root.Q<ScrollView>("merchant-detail-scroll");
     Assert.That(detailScroll,Is.Not.Null);
     var unmet=root.Q("merchant-unmet");
     if(unmet!=null)Assert.That(detailScroll.Contains(unmet),"unmet warning lives inside the scrolling card middle");
    }

    // Locker: selecting a pack stack disables Take 1 and Take stack with RULES 3 lock icons (VERIFY-1 fix).
    typeof(GameSession).GetProperty("State").SetValue(session,CityState.Stash);
    var stash=new StashPanel(root.Q("stash-panel"),session,null);
    stash.Opened();
    var takeOne=root.Q<Button>("stash-take-one");
    var takeAll=root.Q<Button>("stash-take-all");
    Assert.That(takeOne.enabledSelf,Is.False);Assert.That(takeAll.enabledSelf,Is.False);
    Assert.That(takeOne.Q<AshfallIcon>(className:"st-btn-icon")?.Icon,Is.EqualTo("lock"),"RULES 3: disabled Take 1 carries lock icon");
    Assert.That(takeAll.Q<AshfallIcon>(className:"st-btn-icon")?.Icon,Is.EqualTo("lock"),"RULES 3: disabled Take stack carries lock icon");
    Assert.That(root.Q<Button>("stash-store-one").Q<AshfallIcon>(className:"st-btn-icon")?.Icon,Is.EqualTo("forward"));

    // Rest panel builds cleanly on a detached tree with all named choices.
    typeof(GameSession).GetProperty("State").SetValue(session,CityState.Rest);
    var rest=new RestPanel(root.Q("rest-panel"),session);
    Assert.DoesNotThrow(()=>rest.Opened());
    foreach(var id in new[]{"rest-morning","rest-evening","rest-short"})Assert.That(root.Q<Button>(id),Is.Not.Null,id);

    // Station.uss holds the folded trade section, has balanced braces, and scopes rules under #modal.station-trade.
    string uss=System.IO.File.ReadAllText("Assets/AthenHill/Resources/Interface/Station.uss");
    Assert.That(uss.Count(c=>c=='{'),Is.EqualTo(uss.Count(c=>c=='}')),"balanced braces in Station.uss");
    Assert.That(uss,Does.Contain("#modal.station-trade"));
   }
   finally{Object.DestroyImmediate(go);Time.timeScale=1;}
  }
 }
}
