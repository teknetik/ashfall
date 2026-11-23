using System;
using System.Collections.Generic;
using UnityEngine;
namespace AthenHill
{
 /// Hold Z on something in a burn zone to read it from a safe distance before committing to it. Free, changes nothing.
 public class BurnInspect:MonoBehaviour
 {
  public GameSession session;
  public PlayerCombat player;
  public Camera view;
  [Tooltip("Slack round the target's own size (degrees).")]
  [Range(1,20)]public float aimSlack=4;
  public BurnHazard HazardTarget {get;private set;}
  public BurnSalvage SalvageTarget {get;private set;}
  public bool HasTarget=>HazardTarget||SalvageTarget;
  public float Progress {get;private set;}
  public bool Holding {get;private set;}
  public string CardTitle {get;private set;}
  public string CardState {get;private set;}
  public string CardRead {get;private set;}
  public float CardUntil {get;private set;}=-1;
  public int Inspections {get;private set;}
  /// Hazards read this run: the HUD keeps a short tag on each.
  public IReadOnlyCollection<BurnHazard> Known=>known;
  readonly HashSet<BurnHazard> known=new HashSet<BurnHazard>();
  readonly RaycastHit[] hits=new RaycastHit[8];
  bool completed;
  Expedition expedition;

  void OnEnable(){BurnZone.SalvageInspected+=OnSalvage;}
  void OnDisable(){BurnZone.SalvageInspected-=OnSalvage;if(expedition){expedition.Renewed-=known.Clear;expedition.Died-=Dismiss;}}
  void Dismiss(){CardUntil=-1;}
  void Start()
  {
   if(!session)return;
   expedition=session.Expedition;
   if(expedition){expedition.Renewed+=known.Clear;expedition.Died+=Dismiss;}
   if(!player&&session.player)player=session.player.GetComponent<PlayerCombat>();
   if(!view&&player)view=player.view;
  }
  void OnSalvage(BurnZone zone,BurnSalvage node){Show(node.title,node.State(),node.read);}

  void Update()
  {
   if(!session||!player)return;
   if(!view)view=player.view;
   if(!view||session.State!=CityState.Play||!player.InBerms){Holding=false;Progress=0;HazardTarget=null;SalvageTarget=null;return;}
   Holding=session.input&&session.input.Held("Inspect");
   if(!Holding){Progress=0;completed=false;HazardTarget=null;SalvageTarget=null;return;}
   if(completed)return;
   var oldHazard=HazardTarget;var oldNode=SalvageTarget;
   Find();
   if(!HasTarget||oldHazard!=HazardTarget||oldNode!=SalvageTarget)Progress=0;
   if(!HasTarget)return;
   float seconds=expedition?expedition.rules.inspectSeconds:.7f;
   Progress=Mathf.Min(1,Progress+Time.deltaTime/Mathf.Max(.05f,seconds));
   if(Progress<1)return;
   completed=true;
   if(HazardTarget){known.Add(HazardTarget);Show(HazardTarget.title,HazardTarget.State(),HazardTarget.read);}
   else Show(SalvageTarget.title,SalvageTarget.State(),SalvageTarget.read);
  }
  void Show(string title,string state,string read)
  {
   CardTitle=title;CardState=state;CardRead=read;CardUntil=Time.unscaledTime+7;Inspections++;
  }
  void Find()
  {
   HazardTarget=null;SalvageTarget=null;
   float range=expedition?expedition.rules.inspectRange:16,best=float.MaxValue;
   var eye=view.transform.position;var forward=view.transform.forward;var body=player.transform.position+Vector3.up;
   foreach(var zone in BurnZone.All)
   {
    if(!zone||zone.Distance>zone.radius+range)continue;
    foreach(var h in zone.hazards)
    {
     if(!h||!h.isActiveAndEnabled)continue;
     float score=Score(eye,forward,body,h.Focus,h.FocusRadius,range,zone.WorldMask,h.transform);
     if(score<best){best=score;HazardTarget=h;SalvageTarget=null;}
    }
    foreach(var s in zone.salvage)
    {
     if(!s||!s.isActiveAndEnabled)continue;
     float score=Score(eye,forward,body,s.transform.position+Vector3.up*.5f,.7f,range,zone.WorldMask,s.transform);
     if(score<best){best=score;SalvageTarget=s;HazardTarget=null;}
    }
   }
  }
  /// Degrees off the crosshair, or MaxValue when out of range, off aim or hidden.
  float Score(Vector3 eye,Vector3 forward,Vector3 body,Vector3 target,float size,float range,LayerMask mask,Transform own)
  {
   if(Vector3.Distance(body,target)-size>range)return float.MaxValue;
   var to=target-eye;float d=to.magnitude;
   if(d<.01f)return float.MaxValue;
   float angle=Vector3.Angle(forward,to),allowed=aimSlack+Mathf.Atan2(size,Mathf.Max(d,size))*Mathf.Rad2Deg;
   if(angle>allowed)return float.MaxValue;
   // something solid well short of it hides it
   float clear=d-size-.8f;
   if(clear>0)
   {
    int n=Physics.RaycastNonAlloc(eye,to/d,hits,clear,mask,QueryTriggerInteraction.Ignore);
    for(int i=0;i<n;i++)
    {
     var c=hits[i].collider;
     if(c.transform.IsChildOf(own)||c.GetComponentInParent<PlayerMotor>()||c.GetComponentInParent<FeralDroid>())continue;
     return float.MaxValue;
    }
   }
   // the middle of a small thing beats the edge of a large one
   return angle+allowed*.15f;
  }
 }
}
