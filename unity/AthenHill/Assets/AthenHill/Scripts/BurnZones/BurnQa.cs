using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// What the native checks read about the burn zones (NativeQa snapshot "burn").
 public static class BurnQa
 {
  static float[] V(Vector3 v)=>new[]{v.x,v.y,v.z};
  public static object State(GameSession session)
  {
   var e=session?session.Expedition:null;
   if(!e)return null;
   var inspect=Object.FindAnyObjectByType<BurnInspect>();
   var hud=Object.FindAnyObjectByType<BurnHud>();
   var combat=session.player?session.player.GetComponent<PlayerCombat>():null;
   return new
   {
    e.Outside,e.Sortie,e.Seed,e.Heat,e.Dose,e.TreatmentsLeft,e.HealCeiling,e.CarriedKg,e.PackKg,e.CapacityKg,e.LoadScale,
    burning=e.Burning,maxHealth=combat&&combat.Health?combat.Health.max:0,
    lastDeath=e.LastDeath==null?null:new{lost=e.LastDeath.lost.Select(x=>new{x.itemId,x.quantity}).ToArray(),returning=e.LastDeath.returning.ToArray()},
    inspect=inspect?new{inspect.Holding,inspect.Progress,inspect.CardTitle,inspect.CardState,inspect.Inspections,cardShown=hud&&hud.CardShown,deathShown=hud&&hud.DeathShown,statusShown=hud&&hud.StatusShown}:null,
    current=BurnZone.Current?BurnZone.Current.id:null,
    zones=BurnZone.All.Where(z=>z).Select(z=>new
    {
     z.id,z.Quiet,z.Noise,z.Inside,z.Responded,responders=z.Responders.Count(d=>d&&d.Health.Alive),
     gradeWeight=z.grade?z.grade.weight:0,ash=z.ashField&&z.ashField.isEmitting,
     hazards=z.hazards.Where(h=>h).Select(h=>new{h.id,kind=h.kind.ToString(),at=V(h.Centre),focus=V(h.Focus),phase=h.Phase.ToString(),condition=h.Condition.ToString(),fallen=h.HasFallen,blasts=h.Blasts}).ToArray(),
     salvage=z.salvage.Where(s=>s).Select(s=>new{s.id,at=V(s.transform.position),s.Inspected,s.Progress,s.Holding,s.Finished,s.Loose}).ToArray(),
     pieces=z.PieceRoot?z.PieceRoot.GetComponentsInChildren<BurnPiece>().Select(p=>new{item=p.ItemId,at=V(p.transform.position)}).ToArray():null,
     claims=z.claims.Where(c=>c).Select(c=>new{c.Warned,c.Provoked,c.Grace}).ToArray(),
     encounters=z.encounters.Where(x=>x).Select(x=>new{name=x.displayName,x.Spawned,x.Remaining,x.Total}).ToArray()
    }).ToArray()
   };
  }
 }
}
