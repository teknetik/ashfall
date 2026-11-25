using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using UnityEngine;
namespace AthenHill.Tests
{
 /// Field Slate (crafting depth, 23 Nov 2026): the HTML subset, the archive's gates and search, the offline Archivist,
 /// the online request and reply handling, the generated archive on disk, and the made-goods sale rule.
 public class SlateTests
 {
  const string Manifest=@"{""home"":""index"",""pages"":[
   {""path"":""index"",""title"":""Ward Archive"",""kind"":""index"",""resource"":""r/index""},
   {""path"":""schematics/bored-alloy-barrel"",""title"":""Bored Alloy Barrel"",""kind"":""recipe"",""gate"":""recipe:recipe_barrel_bored_alloy"",""lockedHint"":""Ossa issues it with Bore It True."",""keywords"":[""barrel"",""pistol""],""resource"":""r/barrel"",""summary"":""Bored Alloy Barrel: made at Brann's bench from 1 Refined Alloy Plate, 2 Scrap Alloy.""},
   {""path"":""parts/scrap-alloy"",""title"":""Scrap Alloy"",""kind"":""item"",""resource"":""r/scrap"",""summary"":""Scrap Alloy. Found at the gate road.""},
   {""path"":""places/post-relay"",""title"":""The post relay"",""kind"":""place"",""resource"":""r/relay"",""summary"":""The post relay: known for sentinel optics.""}]}";
  static readonly Dictionary<string,string> Files=new Dictionary<string,string>
  {
   ["r/index"]="<html><body><h1>Ward Archive</h1><ul><li><a href=\"parts/scrap-alloy\">Scrap Alloy</a></li></ul></body></html>",
   ["r/barrel"]="<html><body><h1>Bored Alloy Barrel</h1><p>Needs <a href=\"parts/scrap-alloy\">Scrap Alloy</a> &amp; a plate.</p></body></html>",
   ["r/scrap"]="<html><body><h1>Scrap Alloy</h1><p>Common metal. Used in barrels and plates.</p></body></html>",
   ["r/relay"]="<html><body><h1>The post relay</h1><p>Sentinel optics and capacitor filament.</p></body></html>",
  };
  static SlateArchive Archive(bool barrelKnown){var a=new SlateArchive(Manifest,r=>Files.TryGetValue(r,out var t)?t:null);a.Gate=g=>g!="recipe:recipe_barrel_bored_alloy"||barrelKnown;return a;}

  [Test] public void HtmlSubsetParsesNestingEntitiesAndImpliedCloses()
  {
   var root=SlateHtml.Parse("<html><head><title>T &amp; U</title><style>p{}</style></head><body><h1>Head</h1><p>One <b>two</b><p>Three<ul><li>a<li><a href='x/y'>b</a></ul><!-- gone --><script>bad()</script><br/></body></html>");
   Assert.That(SlateHtml.Title(root),Is.EqualTo("T & U"));
   var body=SlateHtml.Body(root);
   var ps=body.children.Where(c=>c.tag=="p").ToList();
   Assert.That(ps.Count,Is.EqualTo(2),"a new <p> closes the open one");
   Assert.That(ps[0].InnerText(),Is.EqualTo("One two"));
   var lis=body.Descendants().Where(d=>d.tag=="li").ToList();
   Assert.That(lis.Count,Is.EqualTo(2),"a new <li> closes the open one");
   Assert.That(lis[1].children[0].Attr("href"),Is.EqualTo("x/y"),"single-quoted attributes");
   Assert.That(body.Descendants().Any(d=>d.tag=="script"||d.tag=="style"),Is.False);
   Assert.That(body.InnerText().Contains("bad()"),Is.False);
  }

  [Test] public void AddressesNormalise()
  {
   Assert.That(SlateArchive.Normalise("archive://ward/schematics/x#parts"),Is.EqualTo("schematics/x"));
   Assert.That(SlateArchive.Normalise("/parts/y.html"),Is.EqualTo("parts/y"));
   Assert.That(SlateArchive.Address("index"),Is.EqualTo("archive://ward/index"));
  }

  [Test] public void LockedSchematicShowsOnlyItsHint()
  {
   var locked=Archive(false);
   string html=locked.Html("schematics/bored-alloy-barrel",out var page);
   Assert.That(page.title,Is.EqualTo("Bored Alloy Barrel"));
   StringAssert.Contains("No schematic on file",html);StringAssert.Contains("Bore It True",html);
   StringAssert.DoesNotContain("plate",html);
   StringAssert.Contains("plate",Archive(true).Html("schematics/bored-alloy-barrel",out _));
   StringAssert.Contains("Page not found",locked.Html("nowhere",out var none));Assert.That(none,Is.Null);
  }

  [Test] public void SearchRanksTitlesAndKeepsLockedPagesLow()
  {
   var a=Archive(true);
   var hits=a.Search("barrels");
   Assert.That(hits[0].page.path,Is.EqualTo("schematics/bored-alloy-barrel"),"plural finds the title word");
   Assert.That(a.Search("sentinel optics")[0].page.path,Is.EqualTo("places/post-relay"));
   var locked=Archive(false).Search("scrap alloy barrel");
   Assert.That(locked[0].page.path,Is.EqualTo("parts/scrap-alloy"),"a sealed page ranks below an open one");
   Assert.That(a.Search("the and of"),Is.Empty,"stop words alone find nothing");
   Assert.That(a.Search("index").Any(h=>h.page.kind=="index"),Is.False,"the index is not a search result");
  }

  [Test] public void OfflineArchivistAnswersFromTheBestPage()
  {
   var open=new SlateAssistant(Archive(true)).AskOffline("what do I need for a bored barrel?");
   StringAssert.Contains("Refined Alloy Plate",open.html);StringAssert.Contains("href=\"schematics/bored-alloy-barrel\"",open.html);
   var sealedAnswer=new SlateAssistant(Archive(false)).AskOffline("bored alloy barrel");
   StringAssert.Contains("no schematic on file",sealedAnswer.html);
   StringAssert.Contains("nothing on that",new SlateAssistant(Archive(true)).AskOffline("zzqx").html);
  }

  [Test] public void OnlineRequestCarriesOnlyOpenPagesAndReplyIsParsed()
  {
   var asst=new SlateAssistant(Archive(false));
   var body=JObject.Parse(asst.BuildRequest("bored alloy barrel scrap",SlateAssistant.DefaultModel,out var used));
   Assert.That(used.All(p=>p.path!="schematics/bored-alloy-barrel"),"a sealed page never goes out");
   Assert.That((string)body["model"],Is.EqualTo("claude-opus-5-5"));
   Assert.That((string)body["output_config"]["effort"],Is.EqualTo("low"));
   StringAssert.Contains("Scrap Alloy",(string)body["messages"][0]["content"]);
   StringAssert.Contains("never invent",(string)body["system"]);
   Assert.That(SlateAssistant.ParseReply("{\"stop_reason\":\"end_turn\",\"content\":[{\"type\":\"thinking\",\"thinking\":\"\"},{\"type\":\"text\",\"text\":\"Two scrap.\"}]}",out _),Is.EqualTo("Two scrap."));
   Assert.That(SlateAssistant.ParseReply("{\"stop_reason\":\"refusal\",\"content\":[]}",out var why),Is.Null);Assert.That(why,Is.EqualTo("refused"));
   Assert.That(SlateAssistant.ParseReply("not json",out _),Is.Null);
  }

  static string SlateDir=>Path.Combine(Application.dataPath,"AthenHill/Resources/Slate");

  [Test] public void GeneratedArchiveIsCompleteAndLinksResolve()
  {
   string manifest=File.ReadAllText(Path.Combine(SlateDir,"index.json"));
   var archive=new SlateArchive(manifest,res=>{var p=Path.Combine(Application.dataPath,"AthenHill/Resources",res+".html");return File.Exists(p)?File.ReadAllText(p):null;});
   Assert.That(archive.Manifest.pages.Length,Is.GreaterThan(50));
   var broken=new List<string>();
   foreach(var page in archive.Pages)
   {
    string html=archive.Html(page.path,out var found);
    Assert.That(found,Is.Not.Null);StringAssert.DoesNotContain("damaged in the archive",html,page.path);
    foreach(var a in SlateHtml.Parse(html).Descendants().Where(d=>d.tag=="a"))
     if(archive.Find(a.Attr("href"))==null)broken.Add(page.path+" -> "+a.Attr("href"));
   }
   Assert.That(broken,Is.Empty,"every archive link opens a page");
   var catalog=Resources.Load<CityCatalog>("CityCatalog")??UnityEditor.AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
   var crafting=UnityEditor.AssetDatabase.LoadAssetAtPath<CraftingCatalog>("Assets/AthenHill/Data/Crafting/WardCrafting.asset");
   foreach(var r in crafting.recipes.Where(r=>r.id!="recipe_field_vest_service"))
    Assert.That(archive.Pages.Any(p=>p.gate=="recipe:"+r.id),r.id+" has a schematic page (re-run build_wiki.py after changing recipes)");
  }

  [TestCase("scan:walker")]
  [TestCase("npc:npc_mira")]
  [TestCase("terminal:berms_mid")]
  [TestCase("signal:identity_conflict")]
  [TestCase("bad:future")]
  public void HiddenFieldRecordsCannotReachAnyReader(string gate)
  {
   bool found=false;
   var manifest=new SlateManifest{pages=new[]{new SlatePageInfo{
    title="Violet transponder",path="records/unknown",resource="r",gate=gate,kind="record",summary="Secret witness report."
   }}};
   var archive=new SlateArchive(Newtonsoft.Json.JsonConvert.SerializeObject(manifest),_=>"<p>Secret witness report.</p>"){Gate=_=>found};
   var assistant=new SlateAssistant(archive);
   Assert.That(archive.Find("records/unknown"),Is.Null);
   Assert.That(archive.Pages,Is.Empty);
   Assert.That(archive.PlainText(manifest.pages[0]),Is.Empty);
   StringAssert.DoesNotContain("Violet",archive.Html("records/unknown",out _));
   Assert.That(archive.Search("transponder"),Is.Empty);
   Assert.That(assistant.AskOffline("transponder").sources,Is.Empty);
   StringAssert.DoesNotContain("Secret witness",assistant.BuildRequest("transponder","local-test",out _));
   found=true;
   Assert.That(archive.Find("records/unknown"),Is.Not.Null);
   StringAssert.Contains("Secret witness",assistant.AskOffline("transponder").html);
   StringAssert.Contains("Secret witness",assistant.BuildRequest("transponder","local-test",out _));
   found=false;
   Assert.That(archive.PlainText(manifest.pages[0]),Is.Empty,"A cached record must respect a newly loaded character.");
  }

  [Test] public void RifleAdviceUsesCurrentSkillsAndOnlyDisclosesKnownEquipment()
  {
   var data=ScriptableObject.CreateInstance<CharacterCatalog>();
   try
   {
    data.skills=new[]{new CharacterSkill{id="rifle",label="Rifle",initial=7,trainingStep=5,cost=1}};
    data.slots=new[]{new CharacterSlot{id="primary"},new CharacterSlot{id="head"}};
    data.equipment=new[]{
     new CharacterEquipment{itemId="field_rifle",slots=new[]{"primary"},requirements=new[]{new CharacterRequirement{stat="rifle",minimum=20}}},
     new CharacterEquipment{itemId="scope",slots=new[]{"head"},modifiers=new[]{new CharacterModifier{stat="rifle",flat=8}}}
    };
    var pack=new ShopModel(new[]{new ItemSpec{id="field_rifle",name="Field Rifle",startingQuantity=1},new ItemSpec{id="scope",name="Copper optic"}});
    var character=new CharacterModel(data,pack);
    string Ask()=>LatticeRequirementAdvisor.Answer("What would let me equip this rifle?",character,pack,null);
    StringAssert.Contains("Need 13 more",Ask());
    StringAssert.Contains("Train Rifle",Ask());
    StringAssert.DoesNotContain("Copper optic",Ask());
    Assert.That(pack.TryApply(new[]{new KeyValuePair<string,int>("scope",1)},0,out _),Is.True);
    StringAssert.Contains("Copper optic (in pack)",Ask());
    character.SetEffects("test",new[]{new CharacterModifier{stat="rifle",flat=13}});
    StringAssert.Contains("Ready to fit",Ask());
    Assert.That(character.Equipped("primary"),Is.Null,"Advice must never equip the item.");
   }
   finally{UnityEngine.Object.DestroyImmediate(data);}
  }

  [Test] public void MadeGoodsSellOnlyToTheirTrader()
  {
   var grip=new ItemSpec{id="grip",name="Grip",sellPrice=120,tags=new[]{"weapon_mod","made","made:weapon"}};
   var brann=new ShopProfile{supplies=false,parts=true,salvage=true,buysMade=new[]{"made:weapon","made:component"}};
   var mira=new ShopProfile{supplies=true,parts=true,salvage=true};
   var tamsin=new ShopProfile{supplies=true,stockTags=new[]{"field_supply"},buysMade=new[]{"made:pack"}};
   Assert.That(MerchantStock.CanSell(grip,brann),Is.True);
   Assert.That(MerchantStock.CanSell(grip,mira),Is.False,"Mira's supplies counter no longer takes made work");
   Assert.That(MerchantStock.CanSell(grip,tamsin),Is.False);
   var scrap=new ItemSpec{id="scrap",name="Scrap",sellPrice=1,sellOnly=true,tags=new[]{"salvage"}};
   Assert.That(MerchantStock.CanSell(scrap,mira)&&MerchantStock.CanSell(scrap,brann),Is.True,"salvage sells as before");
  }

  [Test] public void CatalogMadeGoodsAreWorthTenTimesTheirSalvage()
  {
   var catalog=UnityEditor.AssetDatabase.LoadAssetAtPath<CityCatalog>("Assets/AthenHill/Data/CityCatalog.asset");
   var values=JObject.Parse(File.ReadAllText(Path.Combine(Application.dataPath,"../../../art/crafting_depth_20261123/data/values.json")));
   foreach(var row in values["rows"])
   {
    var item=catalog.items.First(i=>i.id==(string)row["item"]);
    Assert.That(item.HasTag("made"),item.id);Assert.That(item.excludeFromTrade,Is.False,item.id);
    Assert.That(item.sellPrice,Is.GreaterThanOrEqualTo(10*(int)row["salvage"]),item.id+" (re-run apply_data.py)");
   }
  }

  /// The Assistant on the Anchor (apps boards SPEC 3, 25 Nov 2026), built on the HUD on a detached tree: the names
  /// tools read, the caption path in place of the raw address, search hits as rows that say their page's kind (a
  /// sealed page with its lock), the empty search, the heading keeping the archive's own words ("Search: …").
  [Test] public void AssistantDrawsPathsSearchRowsAndSealedPages()
  {
   var root=UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.UIElements.VisualTreeAsset>("Assets/AthenHill/UI/CityHUD.uxml").CloneTree();
   var panel=new SlatePanel(root,null);
   foreach(var n in new[]{"slate-panel","slate-bar","slate-history","slate-back","slate-forward","slate-home","slate-address","slate-path","slate-go","slate-page","slate-ask","slate-question","slate-ask-button","slate-status","slate-answer"})
    Assert.That(UnityEngine.UIElements.UQueryExtensions.Q(root,n),Is.Not.Null,n);
   Assert.That(UnityEngine.UIElements.UQueryExtensions.Q(root,"slate-address"),Is.InstanceOf<UnityEngine.UIElements.TextField>());
   panel.Go(panel.Archive.Home);
   Assert.That(panel.PathCaption,Is.EqualTo("WARD ARCHIVE"));
   var recipe=panel.Archive.Manifest.pages.First(p=>p.kind=="recipe"&&p.gate.StartsWith("recipe:"));
   panel.Go(recipe.path);
   Assert.That(panel.PathCaption,Is.EqualTo("WARD ARCHIVE › SCHEMATICS › "+recipe.title.ToUpperInvariant()));
   var page=UnityEngine.UIElements.UQueryExtensions.Q(root,"slate-page");
   Assert.That(UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.VisualElement>(page,className:"slate-notice").ToList(),Is.Not.Empty,"a sealed schematic: the lock and its hint");
   panel.Go("search?barrel");
   Assert.That(panel.PathCaption,Is.EqualTo("WARD ARCHIVE › SEARCH: BARREL"));
   var texts=UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.TextElement>(page).ToList().Select(t=>t.text).ToList();
   Assert.That(texts.Any(t=>t.Contains("Search: barrel")),"the heading keeps the archive's words (drawn in capitals)");
   var rows=UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.Button>(page,className:"slate-result").ToList();
   Assert.That(rows,Is.Not.Empty);
   Assert.That(rows.Any(r=>r.ClassListContains("sealed")),"sealed schematics are found by title, with the lock");
   Assert.That(texts,Does.Contain("SCHEMATICS"));
   panel.Go("search?zzzzqq");
   Assert.That(UnityEngine.UIElements.UQueryExtensions.Query<UnityEngine.UIElements.Label>(page).ToList().Select(l=>l.text),Does.Contain("No pages match. Try a part, a mod or a place."));
   panel.Back();
   Assert.That(panel.CurrentPath,Is.EqualTo("search?barrel"));
  }
 }
}
