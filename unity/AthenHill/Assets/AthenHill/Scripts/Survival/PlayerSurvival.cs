using UnityEngine;
namespace AthenHill
{
 /// Food and water in play (23 Nov 2026). Added to the GameSession object at start (like the journal), so no scene edit
 /// is needed. Tuning is CityCatalog.survival. Meters drain only during play (not in menus, dialogue, the bench job or
 /// photo mode), faster while sprinting and outside the walls, and by the hours slept (GameSession.Rest). Low meters
 /// halve health regeneration; an empty one stops it and wears health down to a floor (never a kill); an empty water
 /// meter also stops sprinting. Food and water are CityCatalog consumables (restoreFood / restoreWater), sold by Nadje
 /// at the caravan market by the West Gate (and water flasks by Mira at Basic General).
 public sealed class PlayerSurvival:MonoBehaviour
 {
  GameSession session;PlayerCombat combat;PlayerMotor motor;bool bound;
  /// Made on first use, so a session given its catalog after AddComponent (tests) still reads the catalog's rules.
  public SurvivalModel Model{get{if(model==null){model=new SurvivalModel(session&&session.catalog?session.catalog.survival:null);Settle();}return model;}}
  SurvivalModel model;
  SurvivalLevel lastFood,lastWater;
  public bool Enabled=>Model.Rules.enabled;
  void Awake(){session=GetComponent<GameSession>();}
  void Bind()
  {
   if(bound||!session||!session.player)return;bound=true;
   motor=session.player;combat=session.player.GetComponent<PlayerCombat>();
   if(combat)combat.Downed+=OnDowned;
  }
  void OnDestroy(){if(combat)combat.Downed-=OnDowned;}
  void OnDowned(){Model.Revive();Settle();}
  void Update()
  {
   if(!session)return;Bind();
   bool play=session.State==CityState.Play;
   if(play&&Enabled)
   {
    bool outside=session.Expedition&&session.Expedition.Outside;
    Model.Tick(Time.deltaTime,motor&&motor.Sprinting,outside);
    var health=combat?combat.Health:null;
    float loss=Model.HealthLossPerSecond;
    if(health&&loss>0)health.Drain(loss*Time.deltaTime,health.max*Model.Rules.healthFloor);
   }
   if(combat&&combat.Health)combat.Health.RegenScale=Enabled?Model.RegenScale:1;
   if(motor)motor.SprintBlocked=Enabled&&Model.SprintBlocked;
   if(play)Announce();
  }
  /// The bunk: hours slept drain both meters (GameSession.Rest). A meter that got worse is announced on waking.
  public void Sleep(float hours)=>Model.Sleep(hours);
  /// Save restore: no warning for a state the player already knew about.
  public void Restore(SurvivalState state){Model.Restore(state);Settle();}
  void Settle(){lastFood=model.FoodLevel;lastWater=model.WaterLevel;}
  /// One notice when a meter gets worse (Fine → Low → Empty). Getting better is silent.
  void Announce()
  {
   if(!Enabled)return;
   var food=Model.FoodLevel;var water=Model.WaterLevel;
   string text=null;
   if(water>lastWater)text=water==SurvivalLevel.Empty
    ?"You're parched. No sprinting, and you're getting weaker. Drink something: water flasks from Nadje at the caravan market by the West Gate, or Mira at Basic General."
    :"You're thirsty. Drink from your hotbar. Nadje at the caravan market by the West Gate sells water, and Mira at Basic General has flasks.";
   else if(food>lastFood)text=food==SurvivalLevel.Empty
    ?"You're starving and getting weaker. Eat something: Nadje at the caravan market by the West Gate sells food."
    :"You're hungry. Eat from your hotbar. Nadje at the caravan market by the West Gate sells bread, dates and trail rations.";
   lastFood=food;lastWater=water;
   if(text!=null){session.Notify(text,"Field Pack");session.Cue(CitySoundCue.Unavailable);}
  }
 }
}
