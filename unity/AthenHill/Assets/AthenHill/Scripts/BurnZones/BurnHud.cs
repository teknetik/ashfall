using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The burn-zone layer of the HUD: what is at risk outside Ward, heat and contamination, the inspection card, the
 /// work bar and what a death took. Styles live in CityHUD.uss under "Burn zones".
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
  VisualElement root,hud,identity,status,heatRow,heatFill,doseRow,doseFill,card,work,workFill,death,reticle,reticleFill;
  Label zoneLine,loadLine,treatLine,cardTitle,cardState,cardRead,workLabel,deathBody,reticleText;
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
  void Start()
  {
   root=GetComponent<UIDocument>().rootVisualElement;hud=root.Q("hud");
   if(hud==null||!session){enabled=false;return;}
   expedition=session.Expedition;
   if(!player&&session.player)player=session.player.GetComponent<PlayerCombat>();
   var tutorial=session.GetComponent<FieldOrders>()?.tutorial;
   departureGate=tutorial?tutorial.gateMarker:null;
   departureCard=Box("panel burn-status",hud);departureCard.name="burn-departure";
   Text("burn-zone",departureCard,"WEST GATE · EXPEDITION");
   departureText=Text("burn-card-read",departureCard);
   Show(departureCard,false);
   status=Box("panel burn-status",hud);status.name="burn-risk";
   identity=root.Q("identity");
   if(identity!=null)
   {
    identity.RegisterCallback<GeometryChangedEvent>(PlaceRiskBelowIdentity);
    PlaceRiskBelowIdentity(identity.layout);
   }
   zoneLine=Text("burn-zone",status);loadLine=Text("burn-line",status);treatLine=Text("burn-line",status);
   heatRow=Box("burn-gauge",status);Text("burn-gauge-name",heatRow,"HEAT");heatFill=Box("burn-fill heat",Box("burn-track",heatRow));
   doseRow=Box("burn-gauge",status);Text("burn-gauge-name",doseRow,"NANITE DOSE");doseFill=Box("burn-fill dose",Box("burn-track",doseRow));
   card=Box("panel burn-card",hud);cardTitle=Text("burn-card-title",card);cardState=Text("burn-card-state",card);cardRead=Text("burn-card-read",card);
   work=Box("panel burn-work",hud);workLabel=Text("burn-line",work);workFill=Box("burn-fill work",Box("burn-track",work));
   reticle=Box("burn-reticle",hud);reticleText=Text("burn-reticle-text",reticle);reticleFill=Box("burn-fill work",Box("burn-track",reticle));
   death=Box("panel burn-death",hud);Text("burn-death-title",death,"LOST IN THE BERMS");deathBody=Text("burn-card-read",death);
   foreach(var e in new[]{status,card,work,reticle,death})Show(e,false);
  }
  void PlaceRiskBelowIdentity(GeometryChangedEvent change)=>PlaceRiskBelowIdentity(change.newRect);
  void PlaceRiskBelowIdentity(Rect bounds)
  {
   if(float.IsNaN(bounds.yMax)||bounds.height<=0)return;
   status.style.top=bounds.yMax+8;
   departureCard.style.top=bounds.yMax+8;
  }
  void OnDestroy()
  {
   identity?.UnregisterCallback<GeometryChangedEvent>(PlaceRiskBelowIdentity);
  }
  void LateUpdate()
  {
   if(status==null||!player)return;
   bool play=session.State==CityState.Play;
   bool outside=play&&expedition&&player.InBerms&&expedition.Outside;
   Show(status,outside);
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
    zoneLine.EnableInClassList("hot",hurting||zone&&!zone.Quiet);
    float carried=expedition.CarriedKg,capacity=expedition.CapacityKg,scale=expedition.LoadScale;
    loadLine.text=$"Load {carried:0.#} / {capacity:0} kg"+(scale<.995f?$" · slowed {Mathf.RoundToInt((1-scale)*100)} %":"");
    loadLine.EnableInClassList("warn",scale<.995f);
    int left=expedition.TreatmentsLeft;float ceiling=expedition.HealCeiling;
    treatLine.text=$"Treatments {left} / {expedition.rules.treatments}"+(ceiling<1?$" · healing capped at {Mathf.RoundToInt(ceiling*100)} %":"");
    treatLine.EnableInClassList("warn",left==0||ceiling<1);
    Show(heatRow,expedition.Heat>.5f);heatFill.style.width=Length.Percent(expedition.Heat);
    heatFill.EnableInClassList("danger",expedition.Heat>=expedition.rules.heatHurtAt||expedition.Burning);
    Show(doseRow,expedition.Dose>.5f||zone);doseFill.style.width=Length.Percent(expedition.Dose);
    doseFill.EnableInClassList("danger",expedition.Dose>=75);
   }
   bool showCard=play&&inspect&&Time.unscaledTime<inspect.CardUntil;
   Show(card,showCard);
   if(showCard){cardTitle.text=(inspect.CardTitle??"").ToUpperInvariant();cardState.text=inspect.CardState;cardRead.text=inspect.CardRead;}
   var node=BurnSalvage.Current;
   bool working=play&&node&&node.Holding;
   Show(work,working);
   if(working){workLabel.text=$"{node.verb}: {node.title} · {node.Loudness}";workFill.style.width=Length.Percent(node.Progress*100);}
   bool aiming=play&&inspect&&inspect.Holding;
   Show(reticle,aiming);
   if(aiming)
   {
    reticleText.text=inspect.HasTarget?"Reading: "+(inspect.HazardTarget?inspect.HazardTarget.title:inspect.SalvageTarget.title):"Nothing to read there";
    reticleFill.style.width=Length.Percent(inspect.Progress*100);
   }
   UpdateTags(play);
   bool dead=play&&expedition&&expedition.LastDeath!=null&&Time.unscaledTime-expedition.LastDeathAt<deathSeconds;
   if(dead&&!DeathShown)deathBody.text=Describe(expedition.LastDeath);
   Show(death,dead);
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
    if(item!=null&&available)ready.Add(HotbarModel.Key(slot)+" "+Name(item));
   }
   string wornSummary=worn.Count==0?"none":string.Join(", ",worn.Take(3))+(worn.Count>3?$" (+{worn.Count-3})":"");
   string brief=$"At risk · {loose} loose in pack\nWorn gear · {wornSummary}\nField treatments · {expedition.rules.treatments} on gate departure"+
    "\nReady with pack down · "+(ready.Count==0?"none":string.Join(", ",ready));
   string forecast=FreightInvestigation.LaneForecast(session);
   return string.IsNullOrEmpty(forecast)?brief:brief+"\n"+forecast;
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
    if(!tags.TryGetValue(h,out var tag))tags[h]=tag=Text("burn-tag",hud);
    var world=h.Focus+Vector3.up*.8f;
    var v=worldCamera.WorldToViewportPoint(world);
    bool show=play&&v.z>0&&v.x>.04f&&v.x<.96f&&v.y>.12f&&v.y<.9f&&(world-player.transform.position).sqrMagnitude<tagRange*tagRange;
    Show(tag,show);
    if(!show)continue;
    string text=h.Tag();
    if(tag.text!=text)tag.text=text;
    var p=RuntimePanelUtils.CameraTransformWorldToPanel(root.panel,world,worldCamera);
    tag.style.left=p.x-40;tag.style.top=p.y-10;
   }
  }
  string Describe(ExpeditionDeath d)
  {
   var shop=session.Shop;
   string Name(string id)=>shop?.Spec(id)?.name??id;
   var text=new StringBuilder();
   if(d.lost.Count==0)text.Append("You carried nothing they could take.");
   else
   {
    var grouped=d.lost.GroupBy(x=>x.itemId).Select(g=>(id:g.Key,n:g.Sum(x=>x.quantity))).ToList();
    text.Append(string.Join("\n",grouped.Take(9).Select(x=>$"{x.n} × {Name(x.id)}")));
    if(grouped.Count>9)text.Append($"\nand {grouped.Count-9} more");
   }
   text.Append("\n\nKept: credits, skills, schematics, your locker, implants, pistol and issue pack.");
   if(d.returning.Count>0)text.Append("\nCan be found again: "+string.Join(", ",d.returning.Select(Name))+".");
   return text.ToString();
  }
 }
}
