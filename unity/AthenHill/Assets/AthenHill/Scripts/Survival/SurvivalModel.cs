using System;
using UnityEngine;
namespace AthenHill
{
 /// Food and water tuning (23 Nov 2026, first survival slice). Serialized on CityCatalog.survival so it is edited with
 /// the rest of the economy. Meters run 0–100; they drain with play time (not the day clock, which is often paused),
 /// faster while running and outside Ward, and by the hours slept at the home bunk.
 [Serializable] public class SurvivalRules
 {
  [Tooltip("Off: no drain, no effects, meters hidden.")]
  public bool enabled=true;
  [Min(1),Tooltip("Real minutes of ordinary play for a full food meter to run out.")]
  public float foodMinutesToEmpty=90;
  [Min(1),Tooltip("Real minutes of ordinary play for a full water meter to run out.")]
  public float waterMinutesToEmpty=60;
  [Range(0,100),Tooltip("A new game starts here.")]
  public float startFood=85,startWater=85;
  [Min(0),Tooltip("Drain multipliers while sprinting.")]
  public float runFoodScale=1.25f,runWaterScale=1.6f;
  [Min(0),Tooltip("Water drain multiplier outside the walls (the Berms' heat).")]
  public float outsideWaterScale=1.5f;
  [Min(0),Tooltip("Points lost per hour slept at the bunk.")]
  public float foodPerSleptHour=1.5f,waterPerSleptHour=2f;
  [Range(1,99),Tooltip("At or below this the colonist is Hungry / Thirsty: health regenerates at Low Regen Scale.")]
  public float lowThreshold=25;
  [Range(0,1)]public float lowRegenScale=.5f;
  [Min(0),Tooltip("Health lost per second while a meter is empty (they add up). Never below Health Floor.")]
  public float starvingHealthPerSecond=.25f,dehydratedHealthPerSecond=.5f;
  [Range(0,1),Tooltip("Hunger and thirst never take health below this fraction of maximum: they wear you down, they do not kill.")]
  public float healthFloor=.15f;
  [Tooltip("An empty water meter stops sprinting.")]
  public bool dehydrationStopsSprint=true;
  [Range(0,100),Tooltip("After going down, the Warden patrol gives you water and a ration: meters are raised to at least this.")]
  public float downedMinimum=30;
 }
 public enum SurvivalLevel { Fine,Low,Empty }
 /// Saved food and water (additive, still save version 4). JsonUtility fills a missing field with an empty record, so
 /// saved marks a real one; older saves (saved false) load at the start values.
 [Serializable] public class SurvivalState {public float food,water;public bool saved;}
 /// The two meters and their rules. Plain C# so Edit Mode tests can drive it without a scene.
 public sealed class SurvivalModel
 {
  public const float Max=100;
  public readonly SurvivalRules Rules;
  public float Food {get;private set;}
  public float Water {get;private set;}
  public event Action Changed;
  public SurvivalModel(SurvivalRules rules){Rules=rules??new SurvivalRules();Reset();}
  public void Reset(){Food=Mathf.Clamp(Rules.startFood,0,Max);Water=Mathf.Clamp(Rules.startWater,0,Max);Changed?.Invoke();}
  public SurvivalLevel FoodLevel=>Level(Food);
  public SurvivalLevel WaterLevel=>Level(Water);
  SurvivalLevel Level(float v)=>v<=0?SurvivalLevel.Empty:v<=Rules.lowThreshold?SurvivalLevel.Low:SurvivalLevel.Fine;
  /// Drain for seconds of play.
  public void Tick(float seconds,bool running,bool outside)
  {
   if(!Rules.enabled||!(seconds>0))return;
   float minutes=seconds/60f;
   float food=Max/Rules.foodMinutesToEmpty*minutes*(running?Rules.runFoodScale:1);
   float water=Max/Rules.waterMinutesToEmpty*minutes*(running?Rules.runWaterScale:1)*(outside?Rules.outsideWaterScale:1);
   Set(Food-food,Water-water);
  }
  /// The bunk: hours slept.
  public void Sleep(float hours){if(Rules.enabled&&hours>0)Set(Food-hours*Rules.foodPerSleptHour,Water-hours*Rules.waterPerSleptHour);}
  /// Eat or drink. Returns the points actually restored (0 when already full).
  public float Eat(float amount){float before=Food;Set(Food+Mathf.Max(0,amount),Water);return Food-before;}
  public float Drink(float amount){float before=Water;Set(Food,Water+Mathf.Max(0,amount));return Water-before;}
  public bool FoodFull=>Food>=Max-.5f;
  public bool WaterFull=>Water>=Max-.5f;
  /// Multiplier on passive health regeneration: 1 when fed and watered, Low Regen Scale when either is low, 0 when
  /// either is empty.
  public float RegenScale=>!Rules.enabled?1:FoodLevel==SurvivalLevel.Empty||WaterLevel==SurvivalLevel.Empty?0:FoodLevel==SurvivalLevel.Low||WaterLevel==SurvivalLevel.Low?Rules.lowRegenScale:1;
  /// Health lost per second right now (both meters empty add up).
  public float HealthLossPerSecond=>!Rules.enabled?0:(FoodLevel==SurvivalLevel.Empty?Rules.starvingHealthPerSecond:0)+(WaterLevel==SurvivalLevel.Empty?Rules.dehydratedHealthPerSecond:0);
  public bool SprintBlocked=>Rules.enabled&&Rules.dehydrationStopsSprint&&WaterLevel==SurvivalLevel.Empty;
  /// After going down: a Warden patrol's water and ration.
  public void Revive(){Set(Mathf.Max(Food,Rules.downedMinimum),Mathf.Max(Water,Rules.downedMinimum));}
  public SurvivalState Capture()=>new SurvivalState{food=Food,water=Water,saved=true};
  /// Null (older saves) starts at the rules' start values.
  public void Restore(SurvivalState state){if(state==null||!state.saved){Reset();return;}Set(Finite(state.food,Rules.startFood),Finite(state.water,Rules.startWater));}
  static float Finite(float v,float fallback)=>float.IsNaN(v)||float.IsInfinity(v)?fallback:v;
  void Set(float food,float water)
  {
   food=Mathf.Clamp(food,0,Max);water=Mathf.Clamp(water,0,Max);
   if(food==Food&&water==Water)return;
   Food=food;Water=water;Changed?.Invoke();
  }
  /// "Hungry", "Thirsty", "Starving", "Parched" or "" for the HUD and notices.
  public static string Word(SurvivalLevel level,bool water)=>level==SurvivalLevel.Empty?(water?"Parched":"Starving"):level==SurvivalLevel.Low?(water?"Thirsty":"Hungry"):"";
 }
}
