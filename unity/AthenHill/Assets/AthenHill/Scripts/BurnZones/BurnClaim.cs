using UnityEngine;
namespace AthenHill
{
 /// Rival scavengers warn before they fight: step into their claim and there are a few seconds to walk back out. A shot
 /// near them, or work on salvage inside the claim, ends the warning at once.
 [RequireComponent(typeof(DroidEncounter))]
 public class BurnClaim:MonoBehaviour
 {
  [Min(1)]public float radius=10,graceSeconds=6,warnMargin=5,shotRadius=22;
  public string warnLine="That is our pull. Walk back out and nobody bleeds.";
  public string turnLine="You were told.";
  public string speaker="Berms scavenger";
  public bool Provoked {get;private set;}
  public bool Warned {get;private set;}
  public float Grace {get;private set;}
  DroidEncounter encounter;BurnZone zone;
  float[] sight;float lastWarn=-99;bool held;

  public void Begin(BurnZone owner){zone=owner;encounter=GetComponent<DroidEncounter>();ResetClaim();}
  public void ResetClaim(){Provoked=Warned=false;Grace=0;Release();}
  void Release()
  {
   if(held&&encounter&&sight!=null)for(int i=0;i<encounter.Droids.Count&&i<sight.Length;i++)if(encounter.Droids[i])encounter.Droids[i].aggroRadius=sight[i];
   held=false;
  }
  void Hold()
  {
   if(held)return;held=true;
   var list=encounter.Droids;
   if(sight==null||sight.Length!=list.Count)
   {
    sight=new float[list.Count];
    for(int i=0;i<list.Count;i++)if(list[i])sight[i]=list[i].aggroRadius;
   }
   foreach(var d in list)if(d)d.aggroRadius=0; // they watch; they do not attack on sight
  }
  public void Tick(float now,float dt,Vector3 feet)
  {
   if(!zone||Provoked||!encounter||!encounter.Spawned||encounter.Remaining==0)return;
   Hold();
   foreach(var d in encounter.Droids)if(d&&d.Health&&d.Health.Alive&&(d.Engaged||d.Health.Current<d.Health.max)){Provoke();return;}
   float flat=BurnMath.Flat(feet,transform.position);
   if(flat<radius+warnMargin&&now-lastWarn>25&&!Warned)
   {
    lastWarn=now;Warned=true;
    if(zone.Session){zone.Session.Radio(warnLine,speaker,0,null,true);zone.Session.Notify($"{speaker}: step out of their claim ({graceSeconds:0} s once inside).","Outer Berms");}
   }
   if(flat<radius){Grace+=dt;if(Grace>=graceSeconds)Provoke();}
   else{Grace=Mathf.Max(0,Grace-dt);if(flat>radius+warnMargin*2)Warned=false;}
  }
  public void Disturbed(Vector3 at,bool shot)
  {
   if(Provoked||!encounter||!encounter.Spawned||encounter.Remaining==0)return;
   if(BurnMath.Flat(at,transform.position)<(shot?shotRadius:radius))Provoke();
  }
  public void Provoke()
  {
   if(Provoked)return;
   Provoked=true;Release();
   int i=0;foreach(var d in encounter.Droids)if(d&&d.gameObject.activeInHierarchy&&d.Health.Alive)d.JoinFight(.15f+.3f*i++);
   if(zone&&zone.Session)zone.Session.Radio(turnLine,speaker,0,null,true);
  }
 }
}
