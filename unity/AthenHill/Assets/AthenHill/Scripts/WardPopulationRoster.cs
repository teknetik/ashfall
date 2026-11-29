using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Serialized authoring record for ordinary saved residents; no runtime spawning.
 public sealed class WardPopulationRoster:MonoBehaviour
 {
  public const string RootName="Ward residents (20261129)";
  [Range(21,100)] public int targetPopulation=50;
  public ResidentRoutine[] residents=new ResidentRoutine[0];
  public static object NativeSnapshot()
  {
   var roster=FindAnyObjectByType<WardPopulationRoster>();
   var people=PopulationTrial.WardPeople();
   var all=FindObjectsByType<ResidentRoutine>(FindObjectsSortMode.None);
   return new{actual=people.Length,target=roster?(int?)roster.targetPopulation:null,
    authored=roster?roster.residents.Length:0,activeAuthored=roster?roster.residents.Count(r=>r&&r.enabled&&r.gameObject.activeInHierarchy):0,
    scope="Unique Ward actor roots; hero/enemies excluded; ordinary saved residents, no QA population spawning",
    people=people.Select(a=>new{name=a.name,root=PopulationTrial.PersonRoot(a).name}).ToArray(),
    residents=roster?roster.residents.Where(r=>r).Select(r=>r.Snapshot()).ToArray():new object[0],
    children=all.Where(r=>r.child).Select(r=>r.Snapshot()).ToArray(),
    workers=FindObjectsByType<CargoWorkerLoop>(FindObjectsSortMode.None).Select(w=>w.NativeSnapshot()).ToArray()};
  }
 }
}
