using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The burn-zone layer of the HUD: what is at risk outside Ward, heat and contamination, the inspection card, the
 /// work bar and what a death took. 24 Nov 2026 (Lattice ocular HUD, hud/README.md): heat and nanite dose are rows of
 /// the vitals block with segmented meters; the expedition card sits under the vitals; the inspection card takes the
 /// scan card's place on the right; the work and reading bars are centre read-outs. Styles: Resources/Interface/Ocular.uss.
 [RequireComponent(typeof(UIDocument))]
 public class BurnHud:MonoBehaviour
 {
  public GameSession session;
  public PlayerCombat player;
  public BurnInspect inspect;
  public Camera worldCamera;
  [Min(1)]public float deathSeconds=14,tagRange=18;
  Expedition expedition;
  Transform departureGate;
  Label departureText;
  VisualElement departureCard;
  float nextDepartureRefresh;
  VisualElement root,hud,world,identity,status,heatRow,doseRow,card,work,death,deathList,reticle;
  SegmentMeter heatMeter,doseMeter;LineMeter workFill,reticleFill,deathMeter;
  Label zoneLine,loadLine,treatLine,cardTitle,cardState,cardRead,workLabel,deathMore,deathEmpty,deathKept,deathFound,reticleText,heatValue,doseValue;
  bool deathBuiltCompact;
  AshfallTween deathTween;
  readonly Dictionary<BurnHazard,Label> tags=new Dictionary<BurnHazard,Label>();

  public bool StatusShown=>status!=null&&status.style.display==DisplayStyle.Flex;
  public bool CardShown=>card!=null&&card.style.display==DisplayStyle.Flex;
  public bool DeathShown=>death!=null&&death.style.display==DisplayStyle.Flex;

  static VisualElement Box(string classes,VisualElement parent)
  {
   var e=new VisualElement{pickingMode=PickingMode.Ignore};
   foreach(var c in classes.Split(' '))e.AddToClassList(c);
   parent.Add(e);return e;
  }
  static Label Text(string classes,VisualElement parent,string text="")
  {
   var e=new Label(text){pickingMode=PickingMode.Ignore};
   foreach(var c in classes.Split(' '))e.AddToClassList(c);
   parent.Add(e);return e;
  }
  float nextText;
  static void Show(VisualElement e,bool show)
  {
   var want=show?DisplayStyle.Flex:DisplayStyle.None;
   if(e.style.display!=want)e.style.display=want;
  }
  static CutFrame Frame(VisualElement parent,string cuts,string tone,string fill,bool marks=false)
  {
   var f=new CutFrame{Cuts=cuts,Tone=tone,Fill=fill,Halo=true,Marks=marks,LineWeight=AshfallTokens.Line.Regular};
   f.style.position=Position.Absolute;f.style.left=0;f.style.top=0;f.style.right=0;f.style.bottom=0;f.style.paddingLeft=f.style.paddingRight=f.style.paddingTop=f.style.paddingBottom=0;
   parent.Add(f);return f;
  }
  void Start()
  {
   root=GetComponent<UIDocument>().rootVisualElement;hud=root.Q("hud");
   if(hud==null||!session){enabled=false;return;}
   world=hud.Q("oc-world")??hud;
   expedition=session.Expedition;
   if(!player&&session.player)player=session.player.GetComponent<PlayerCombat>();
   var tutorial=session.GetComponent<FieldOrders>()?.tutorial;
   departureGate=tutorial?tutorial.gateMarker:null;
   // Expedition cards under the vitals (left column): the departure brief at the gate, the risk card outside.
   departureCard=Box("oc-burn-card",hud);departureCard.name="burn-departure";
   Text("af-caption oc-burn-zone",departureCard,"WEST GATE · EXPEDITION");
   departureText=Text("af-caption oc-burn-read",departureCard);
   Show(departureCard,false);
   status=Box("oc-burn-card",hud);status.name="burn-risk";
   identity=root.Q("identity");
   if(identity!=null)
   {
    identity.RegisterCallback<GeometryChangedEvent>(PlaceRiskBelowIdentity);
    PlaceRiskBelowIdentity(identity.layout);
   }
   zoneLine=Text("af-caption oc-burn-zone",status);loadLine=Text("af-caption oc-burn-line",status);treatLine=Text("af-caption oc-burn-line",status);
   // feathered backings with the scan card's strength (review-2 hud-4, hud-20: the cards read at 1.7-2.1:1 over sand)
   OcularTextures.AddBacking(status,12,"burn-risk-backing");OcularTextures.AddBacking(departureCard,12,"burn-departure-backing");
   // Heat and nanite dose: rows of the vitals block (CityHUD.uxml oc-heat-row, oc-dose-row).
   heatRow=root.Q("oc-heat-row");doseRow=root.Q("oc-dose-row");
   heatMeter=root.Q<SegmentMeter>("oc-heat-meter");doseMeter=root.Q<SegmentMeter>("oc-dose-meter");
   heatValue=root.Q<Label>("oc-heat-value");doseValue=root.Q<Label>("oc-dose-value");
   // The inspection card takes the scan card's place (OcularHud hides its own while this shows).
   // It joins the right column first, above the returns and the notice, so the three stack without overlapping.
   var column=hud.Q("oc-right");
   card=Box("oc-scan oc-burn-inspect",column??hud);
   if(column!=null){card.RemoveFromHierarchy();column.Insert(0,card);}
   // fills are kit backings at the game's linear-light alphas (KIT "Linear blending"), never hand-written hex
   Frame(card,"12 6 12 6","amber-dim/0.85","bg-panel/0.6",true);
   Text("af-caption af-tone-amber oc-scan-heading",card,"SCAN // HAZARD");
   cardTitle=Text("af-title oc-scan-title",card);cardState=Text("af-caption oc-scan-subtitle",card);cardRead=Text("af-caption oc-burn-read",card);
   work=Box("oc-centre-read oc-burn-work",hud);workLabel=Text("af-label oc-centre-label",work);
   workFill=new LineMeter{Halo=true,Animate=false};workFill.AddToClassList("oc-centre-meter");work.Add(workFill);
   reticle=Box("oc-centre-read oc-burn-reticle",hud);reticleText=Text("af-label oc-centre-label",reticle);
   reticleFill=new LineMeter{Halo=true,Animate=false};reticleFill.AddToClassList("oc-centre-meter");reticle.Add(reticleFill);
   // Knock-down card (Lattice notice, BOARDS/system/SPEC.md 7, FIN/a4/REQUESTS.md): last child of #oc-right after #notice.
   death=Box("oc-death kd-card",column??hud);death.name="oc-death";
   var kdFrame=Frame(death,"20 9 10 26","red-dim","bg-panel");kdFrame.AddToClassList("kd-frame");kdFrame.LineWeight=AshfallTokens.Line.Plate;
   var kdHead=Box("kd-head",death);
   var kdIcon=new AshfallIcon("warning"){Tone="red",Halo=true,pickingMode=PickingMode.Ignore};kdIcon.AddToClassList("kd-icon");kdHead.Add(kdIcon);
   Text("af-title kd-title",kdHead,"LOST IN THE BERMS");
   Box("kd-rule",death);
   deathList=Box("kd-list",death);
   deathMore=Text("kd-more",deathList);Show(deathMore,false);
   deathEmpty=Text("kd-empty",death,"You carried nothing they could take.");Show(deathEmpty,false);
   deathKept=Text("kd-kept",death,"Kept: credits, skills, schematics, your locker, implants, pistol and issue pack.");
   deathFound=Text("kd-found",death);Show(deathFound,false);
   deathMeter=new LineMeter{Thickness=4,Tick=false,Animate=false,Pulse=false,Low=0,Critical=0,Tone="grey",TrackTone="cyan-faint",Halo=true,pickingMode=PickingMode.Ignore};
   deathMeter.AddToClassList("kd-meter");death.Add(deathMeter);
   foreach(var e in new[]{status,card,work,reticle,death})Show(e,false);
  }
  void PlaceRiskBelowIdentity(GeometryChangedEvent change)=>PlaceRiskBelowIdentity(change.newRect);
  void PlaceRiskBelowIdentity(Rect bounds)
  {
   if(float.IsNaN(bounds.yMax)||bounds.height<=0)return;
   // Under the vitals, in the left column. While the survey disc shows, the risk card keeps to one line (zone · state:
   // review-2 hud-20, it floated beside the vitals over the scene); only a card that still cannot fit above the disc
   // sits beside the vitals (24 Nov 2026: it lay on the disc's SURVEY title), on its backing.
   minimap??=hud.Q("minimap");
   bool discShown=minimap!=null&&minimap.resolvedStyle.display==DisplayStyle.Flex&&minimap.layout.height>1;
   float disc=discShown?minimap.layout.y:float.MaxValue;
   Compact=discShown;
   if(loadLine!=null){Show(loadLine,!Compact);Show(treatLine,!Compact);}
   foreach(var c in new[]{status,departureCard})
   {
    if(c==null)continue;
    float h=c==status&&Compact?OneLineHeight:c.layout.height>1?c.layout.height:72;
    bool beside=bounds.yMax+8+h>disc-8;
    c.style.top=beside?bounds.y:bounds.yMax+8;
    c.style.left=beside?bounds.xMax+12:StyleKeyword.Null;
   }
   placedFor=bounds;placedDisc=disc;
  }
  /// The risk card is one line (the survey disc shows).
  public bool Compact{get;private set;}
  const float OneLineHeight=24;
  VisualElement minimap;Rect placedFor;float placedDisc=float.NaN;
  /// Re-place the cards when the survey disc comes or goes (it has no geometry event of its own here).
  void KeepRiskClear()
  {
   if(identity==null)return;
   minimap??=hud.Q("minimap");
   float disc=minimap!=null&&minimap.resolvedStyle.display==DisplayStyle.Flex&&minimap.layout.height>1?minimap.layout.y:float.MaxValue;
   if(disc!=placedDisc||identity.layout!=placedFor)PlaceRiskBelowIdentity(identity.layout);
  }
  void OnDestroy()
  {
   identity?.UnregisterCallback<GeometryChangedEvent>(PlaceRiskBelowIdentity);
  }
  void LateUpdate()
  {
   if(status==null||!player)return;
   KeepRiskClear();
   bool play=session.State==CityState.Play;
   bool outside=play&&expedition&&player.InBerms&&expedition.Outside;
   Show(status,outside);
   if(!outside){if(heatRow!=null)Show(heatRow,false);if(doseRow!=null)Show(doseRow,false);}
   bool atGate=play&&expedition&&!player.InBerms&&departureGate&&
    (player.transform.position-departureGate.position).sqrMagnitude<12f*12f;
   Show(departureCard,atGate);
   if(atGate&&Time.unscaledTime>=nextDepartureRefresh)
   {
    nextDepartureRefresh=Time.unscaledTime+1;
    departureText.text=DepartureBrief();
   }
   if(outside&&Time.unscaledTime>=nextText)
   {
    nextText=Time.unscaledTime+.15f;
    var zone=BurnZone.Current;
    zoneLine.text=zone?zone.title.ToUpperInvariant()+(zone.Quiet?" · QUIET FOR NOW":" · HOSTILE"):"OUTSIDE WARD · CARRIED GEAR AT RISK";
    // what is hurting right now outranks the pocket's name
    bool hurting=expedition.Choking||expedition.Burning;
    if(hurting)zoneLine.text=expedition.Burning?"ON FIRE · GET CLEAR":"CHOKING · GET OUT OF THE GAS";
    // red only while it hurts now (on fire, choking); a hostile pocket is amber, the word says it (a3-hud, verify-1 #9)
    zoneLine.EnableInClassList("hot",hurting);
    float carried=expedition.CarriedKg,capacity=expedition.CapacityKg,scale=expedition.LoadScale;
    loadLine.text=$"Load {carried:0.#} / {capacity:0} kg"+(scale<.995f?$" · slowed {Mathf.RoundToInt((1-scale)*100)} %":"");
    loadLine.EnableInClassList("warn",scale<.995f);
    int left=expedition.TreatmentsLeft;float ceiling=expedition.HealCeiling;
    treatLine.text=$"Treatments {left} / {expedition.rules.treatments}"+(ceiling<1?$" · healing capped at {Mathf.RoundToInt(ceiling*100)} %":"");
    treatLine.EnableInClassList("warn",left==0||ceiling<1);
    // Heat hurts from rules.heatHurtAt: the meter's critical line sits there, and Low a fifth below it.
    float hurtAt=Mathf.Clamp01(expedition.rules.heatHurtAt/100f);
    if(heatRow!=null)Show(heatRow,expedition.Heat>.5f);
    if(heatMeter!=null){heatMeter.Critical=hurtAt;heatMeter.Low=Mathf.Max(0,hurtAt-.2f);heatMeter.Value=expedition.Burning?1:expedition.Heat/100f;}
    if(heatValue!=null)heatValue.text=Mathf.RoundToInt(expedition.Heat).ToString();
    if(doseRow!=null)Show(doseRow,expedition.Dose>.5f||zone);
    if(doseMeter!=null)doseMeter.Value=expedition.Dose/100f;
    if(doseValue!=null)doseValue.text=Mathf.RoundToInt(expedition.Dose).ToString();
   }
   bool showCard=play&&inspect&&Time.unscaledTime<inspect.CardUntil;
   Show(card,showCard);
   if(showCard){cardTitle.text=inspect.CardTitle??"";cardState.text=inspect.CardState;cardRead.text=inspect.CardRead;}
   var node=BurnSalvage.Current;
   bool working=play&&node&&node.Holding;
   Show(work,working);
   if(working){workLabel.text=$"{node.verb}: {node.title} · {node.Loudness}";workFill.Value=node.Progress;}
   bool aiming=play&&inspect&&inspect.Holding;
   Show(reticle,aiming);
   if(aiming)
   {
    reticleText.text=inspect.HasTarget?"Reading: "+(inspect.HazardTarget?inspect.HazardTarget.title:inspect.SalvageTarget.title):"Nothing to read there";
    reticleFill.Value=inspect.Progress;
   }
   UpdateTags(play);
   bool dead=play&&expedition&&expedition.LastDeath!=null&&Time.unscaledTime-expedition.LastDeathAt<deathSeconds;
   bool compactKd=AshfallKit.LargerText||root.ClassListContains("small-window");
   if(dead)
   {
    bool opening=!DeathShown;
    if(opening||compactKd!=deathBuiltCompact){deathBuiltCompact=compactKd;FillDeathCard(expedition.LastDeath,compactKd);}
    float left=Mathf.Max(0,deathSeconds-(Time.unscaledTime-expedition.LastDeathAt));
    if(AshfallMotion.ReducedMotion)left=Mathf.Ceil(left);
    if(deathMeter!=null)deathMeter.Value=Mathf.Clamp01(left/deathSeconds);
    Show(death,true);
    if(opening&&death.panel!=null)
    {
     deathTween??=new AshfallTween(death,t=>death.style.opacity=t,()=>{death.style.opacity=StyleKeyword.Null;death.style.translate=StyleKeyword.Null;},t=>death.style.translate=new Translate(0,-6f*(1-t),0));
     deathTween.Play(AshfallTokens.Motion.NoticeIn);
    }
   }
   else
   {
    if(DeathShown){deathTween?.Stop();death.style.opacity=StyleKeyword.Null;death.style.translate=StyleKeyword.Null;}
    Show(death,false);
   }
  }
  string DepartureBrief()
  {
   var pack=session.Shop;
   if(pack==null)return "";
   var character=session.Character;
   var model=session.GetComponent<CraftingSession>()?.Model;
   bool primerDone=((IQuestState)session).PrimerComplete;
   int loose=pack.Carried.Sum(pair=>pair.Value-ExpeditionLoss.KeepFromPack(pack.Spec(pair.Key),pair.Value,session.soldScrap,primerDone));
   string Name(string id)=>pack.Spec(id)?.name??id;
   var worn=new List<string>();
   if(character!=null)
   {
    foreach(var pair in character.EquippedItems)
    {
     var weapon=model?.FindWeapon(pair.Value);
     if(!ExpeditionLoss.KeepEquipped(pair.Key,pair.Value,weapon!=null&&model.OnBench(weapon.id)))
      worn.Add(Name(pair.Value));
    }
    foreach(var mod in character.InstalledModifications)
     if(!mod.slot.StartsWith("implant",System.StringComparison.Ordinal)&&!ExpeditionLoss.KeepModule(mod.slot,mod.itemId))
      worn.Add(Name(mod.itemId));
   }
   var carry=CarryMounts.Evaluate(character,session.Quickbar.Item,slot=>slot=="storage");
   var ready=new List<string>();
   for(int slot=1;slot<=HotbarModel.Slots;slot++)
   {
    string weaponSlot=HotbarModel.WeaponSlot(slot);
    string item=weaponSlot==null?session.Quickbar.Item(slot):character?.Equipped(weaponSlot);
    bool available=weaponSlot==null?carry.HotbarReady(slot)&&pack.Quantity(item??"")>0:
     carry.WeaponReady(weaponSlot)&&model?.OnBench(model.FindWeapon(item)?.id)!=true;
    // short names, as the hotbar reads them (review-2 hud-20: the full names wrapped "Medkit" onto a line of its own)
    if(item!=null&&available)ready.Add(HotbarModel.Key(slot)+" "+ShortName(item,weaponSlot!=null));
   }
   string wornSummary=worn.Count==0?"none":string.Join(", ",worn.Take(3))+(worn.Count>3?$" (+{worn.Count-3})":"");
   string brief=$"At risk · {loose} loose in pack\nWorn gear · {wornSummary}\nField treatments · {expedition.rules.treatments} on gate departure"+
    "\nReady with pack down · "+(ready.Count==0?"none":string.Join(", ",ready));
   string forecast=FreightInvestigation.LaneForecast(session);
   return string.IsNullOrEmpty(forecast)?brief:brief+"\n"+forecast;
  }
  /// A weapon by its kind (the last word: Field Rifle → Rifle), an item by its hotbar label.
  string ShortName(string id,bool weapon)
  {
   var spec=session.Shop?.Spec(id);
   if(spec==null)return id;
   if(!weapon)return HotbarView.ShortName(session,spec);
   var words=(spec.name??spec.id).Split(' ');
   return words[words.Length-1];
  }
  void UpdateTags(bool play)
  {
   if(!inspect)return;
   if(tags.Count>0&&inspect.Known.Count==0){foreach(var t in tags.Values)t.RemoveFromHierarchy();tags.Clear();return;}
   if(!worldCamera)worldCamera=player.view;
   if(!worldCamera)return;
   foreach(var h in inspect.Known)
   {
    if(!h)continue;
    if(!tags.TryGetValue(h,out var tag))tags[h]=tag=Text("af-caption oc-burn-tag",this.world);
    var world=h.Focus+Vector3.up*.8f;
    var v=worldCamera.WorldToViewportPoint(world);
    bool show=play&&v.z>0&&v.x>.04f&&v.x<.96f&&v.y>.12f&&v.y<.9f&&(world-player.transform.position).sqrMagnitude<tagRange*tagRange;
    Show(tag,show);
    if(!show)continue;
    string text=h.Tag();
    if(tag.text!=text)tag.text=text;
    var p=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,world,worldCamera);
    tag.style.left=p.x-100;tag.style.top=p.y-10;
   }
  }
  void FillDeathCard(ExpeditionDeath d,bool compact)
  {
   var shop=session.Shop;
   string Name(string id)=>shop?.Spec(id)?.name??id;
   // Remove old item rows while keeping deathMore at the end of deathList.
   for(int i=deathList.childCount-1;i>=0;i--)if(deathList[i]!=deathMore)deathList.RemoveAt(i);
   if(d.lost.Count==0)
   {
    Show(deathList,false);Show(deathMore,false);Show(deathEmpty,true);
   }
   else
   {
    Show(deathEmpty,false);Show(deathList,true);
    int limit=compact?3:6;
    var grouped=d.lost.GroupBy(x=>x.itemId).Select(g=>(id:g.Key,n:g.Sum(x=>x.quantity))).ToList();
    int idx=0;
    foreach(var x in grouped.Take(limit))
    {
     var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("kd-row");
     Text("af-data kd-n",row,x.n.ToString());
     Text("kd-x",row,"×");
     Text("af-body kd-name",row,Name(x.id));
     deathList.Insert(idx++,row);
    }
    bool more=grouped.Count>limit;
    Show(deathMore,more);
    if(more)deathMore.text=$"and {grouped.Count-limit} more";
   }
   bool hasFound=d.returning.Count>0;
   Show(deathFound,hasFound);
   if(hasFound)deathFound.text="Can be found again: "+string.Join(", ",d.returning.Select(Name))+".";
  }
 }
}
