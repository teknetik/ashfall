using System;
using System.Collections.Generic;
using UnityEngine;
namespace AthenHill
{
 /// Hit points shared by the player, feral droids and range targets. Tuning is serialized.
 public class Health:MonoBehaviour
 {
  [Min(1)]public float max=100;
  [Tooltip("Points restored per second once no damage has been taken for Regen Delay seconds.")]
  [Min(0)]public float regenPerSecond,regenDelay=5;
  [Tooltip("Hostile or practice targets the scrap pistol's aim assist may select.")]
  public bool aimTarget=true;
  [Tooltip("Aim assist and HUD bars use this point, relative to the transform.")]
  public Vector3 aimOffset=new Vector3(0,1,0);
  public float Current {get;private set;}
  public bool Alive=>Current>0;
  public float Fraction=>Current/max;
  public float LastDamageTime {get;private set;}=-99;
  public Vector3 AimPoint=>transform.TransformPoint(aimOffset);
  public event Action<float,Vector3> Damaged;
  public event Action Died;
  public Func<float,float> AdjustIncomingDamage {get;set;}
  public static readonly List<Health> Targets=new List<Health>();
  void Awake(){Current=max;}
  void OnEnable(){if(aimTarget)Targets.Add(this);}
  void OnDisable(){Targets.Remove(this);}
  /// How far passive regeneration may climb (1 = full). The expedition lowers it outside Ward; treatment does the rest.
  public float RegenCeiling {get;set;}=1;
  /// Menus keep time running: outside Ward they must not also heal (Expedition).
  public bool RegenPaused {get;set;}
  /// Survival (23 Nov 2026): hunger and thirst slow (0.5) or stop (0) passive regeneration. 1 = unchanged.
  public float RegenScale {get;set;}=1;
  /// A droid already put down in a saved run: down, with no death, loot or experience a second time.
  public void SetDead(){Current=0;}
  void Update(){if(RegenPaused)return;float top=max*Mathf.Clamp01(RegenCeiling);if(Alive&&regenPerSecond>0&&Current<top&&Time.time-LastDamageTime>regenDelay)Current=Mathf.Min(top,Current+regenPerSecond*Mathf.Clamp01(RegenScale)*Time.deltaTime);}
  /// What the last hit actually removed after armour and any weak-point multiplier (the HUD and QA read it).
  public float LastDamageDealt {get;private set;}
  public bool Damage(float amount,Vector3 point)=>Damage(amount,point,1);
  /// afterMitigation scales what is left once AdjustIncomingDamage (armour) has taken its share: a weak-point hit
  /// (DroidWeakPoint) rewards precision without letting a weak weapon ignore armour.
  public bool Damage(float amount,Vector3 point,float afterMitigation)
  {
   if(!Alive||amount<=0)return false;
   if(AdjustIncomingDamage!=null)amount=Mathf.Max(0,AdjustIncomingDamage(amount));
   if(amount<=0)return true;
   amount=WeakPointMath.AfterArmour(amount,afterMitigation);
   LastDamageDealt=Mathf.Min(amount,Current);
   Current=Mathf.Max(0,Current-amount);LastDamageTime=Time.time;
   Damaged?.Invoke(amount,point);
   if(Current<=0)Died?.Invoke();
   return true;
  }
  /// Slow wear (hunger, thirst): lowers health without a hit (no damage event, no hurt feedback, no regen delay) and
  /// never below floor, so it cannot kill.
  public void Drain(float amount,float floor)
  {
   if(!Alive||!(amount>0))return;
   float bottom=Mathf.Max(1,floor);
   if(Current<=bottom)return;
   Current=Mathf.Max(bottom,Current-amount);
  }
  public void Heal(float amount){if(Alive&&amount>0)Current=Mathf.Min(max,Current+amount);}
  public void SetMaximum(float value)
  {
   float fraction=max>0?Current/max:1;
   max=Mathf.Max(1,value);
   Current=Mathf.Clamp(max*fraction,0,max);
  }
  /// A saved run outside Ward resumes with the vitality it had.
  public void SetCurrent(float value){if(!float.IsNaN(value))Current=Mathf.Clamp(value,1,max);}
  public void Restore(){Current=max;LastDamageTime=-99;}
 }
}
