using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// Bunk rest Lattice overlay (Wave 1B trade rebuild, art/ashfall_interface_20261124/boards/trade/SPEC.md §7).
 /// Bracket on the bunk with Elbow leader to the cut-corner plate (left 1100, top 300), RULES 2.2 choice focus,
 /// RULES 1.1 hints on the plate with #close at the end. Preserves rest-panel, rest-text, rest-actions, rest-morning/evening/short.
 public sealed class RestPanel
 {
  public const float Morning=6.5f,Evening=18.5f;
  readonly VisualElement panel,plate,closeHost;
  readonly Label text,noteText;
  readonly Button morning;
  readonly GameSession session;
  readonly TradeStationKit.ModalHost host;
  readonly TradeStationKit.WorldBracketAnchor worldAnchor;

  public RestPanel(VisualElement panel,GameSession session)
  {
   this.panel=panel;this.session=session;
   panel.AddToClassList("st-overlay-root");panel.AddToClassList("st-rest-root");
   TradeStationKit.HoldStation(panel);
   host=new TradeStationKit.ModalHost(panel,session);

   worldAnchor=new TradeStationKit.WorldBracketAnchor(panel);

   plate=new VisualElement{name="rest-plate"};plate.AddToClassList("st-rest-plate");
   var frame=new CutFrame{Cuts="16 6 16 6",LineWeight=1.5f,Tone="cyan-dim",Fill="bg-panel",Marks=true,MarkLength=12,MarkTone="cyan"};
   frame.AddToClassList("st-fill");
   plate.Add(frame);
   panel.Add(plate);

   var head=new VisualElement{pickingMode=PickingMode.Ignore};head.AddToClassList("st-ov-head");plate.Add(head);
   var ic=new AshfallIcon("bed"){Tone="cyan"};ic.AddToClassList("af-icon--m");ic.AddToClassList("st-ov-head-icon");head.Add(ic);
   var title=new Label("BUNK"){pickingMode=PickingMode.Ignore};title.AddToClassList("af-title");title.AddToClassList("st-ov-title");head.Add(title);
   var sub=new Label("Rest and save"){pickingMode=PickingMode.Ignore};sub.AddToClassList("st-ov-head-counts");head.Add(sub);

   plate.Add(TradeStationKit.OverlayRule());

   text=new Label{name="rest-text",pickingMode=PickingMode.Ignore};text.AddToClassList("body-copy");text.AddToClassList("af-body");text.AddToClassList("af-wrap");text.AddToClassList("st-rest-lead");
   plate.Add(text);

   noteText=new Label("Resting restores your vitality and nano charge and saves your progress. From now on, Continue wakes you here."){name="rest-note",pickingMode=PickingMode.Ignore};
   noteText.AddToClassList("af-body");noteText.AddToClassList("af-wrap");noteText.AddToClassList("st-rest-note");
   plate.Add(noteText);

   var actions=new VisualElement{name="rest-actions"};actions.AddToClassList("rest-actions");actions.AddToClassList("st-rest-actions");
   plate.Add(actions);

   Button Choice(string name,string label,string iconName,System.Action a)
   {
    var b=new Button(a){name=name,text=label};
    b.AddToClassList("rest-choice");
    new TradeStationKit.StationButton(b,null,iconName,false,false,true,false);
    actions.Add(b);
    return b;
   }
   morning=Choice("rest-morning","Sleep until morning · 06:30","moon",()=>session.Rest(Morning));
   Choice("rest-evening","Rest until evening · 18:30","sun",()=>session.Rest(Evening));
   Choice("rest-short","Rest a while","clock",()=>session.Rest(-1));

   // Hints sit on the plate (backing -> white-dim words, RULES 1.1)
   var hints=TradeStationKit.HintRow(false,
    h=>{TradeStationKit.AddCap(h,"Tab");TradeStationKit.AddWord(h,"Select");},
    h=>{TradeStationKit.AddCap(h,"Enter");TradeStationKit.AddWord(h,"Confirm");});
   hints.AddToClassList("st-ov-hints");hints.AddToClassList("st-rest-hints");
   closeHost=hints;
   plate.Add(hints);

   panel.RegisterCallback<GeometryChangedEvent>(_=>UpdateWorldBracket(false));
  }

  public void Opened()
  {
   host.Activate(CityState.Rest,closeHost,false);
   var clock=Object.FindAnyObjectByType<CityTimeOfDay>();
   string time=clock?$"{Mathf.FloorToInt(clock.Hour):00}:{Mathf.FloorToInt(clock.Hour%1*60):00}":"";
   var combat=session&&session.player?session.player.GetComponent<PlayerCombat>():null;
   string health=combat&&combat.Health?$" Vitality {Mathf.CeilToInt(combat.Health.Current)} / {Mathf.RoundToInt(combat.Health.max)}.":"";
   text.text=$"A thin mattress on a welded frame, a blanket that still smells of caravan dust.{(time.Length>0?" It is "+time+".":"")}{health}";
   panel.schedule.Execute(()=>
   {
    UpdateWorldBracket(true);
    morning.Focus();
   });
  }

  void UpdateWorldBracket(bool playLock)
  {
   var bunk=session&&session.ActiveHome?session.ActiveHome.bunk:null;
   if(!bunk||panel.panel==null){worldAnchor.Hide();return;}
   float plateLeft=plate.layout.x>40?plate.layout.x:1100f;
   float plateTop=plate.layout.y>10?plate.layout.y:300f;
   worldAnchor.Place(bunk,plateLeft-20f,new Vector2(plateLeft,plateTop+24f),playLock);
  }
 }
}
