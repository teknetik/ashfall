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
#if UNITY_EDITOR || DEBUG
  // Controlled development fixture: eight existing saved residents, one setup placement,
  // then ordinary RequestDestination/Update movement. The vehicle is never moved here.
  public static object PrepareTrafficReview(bool placeResidents=true)
  {
   var roster=FindAnyObjectByType<WardPopulationRoster>();
   var vehicle=Application.isPlaying?YardMuleVehicle.Current:FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None).Single(v=>v.IsPrimary);
   if(!roster||!vehicle||!vehicle.Parked||vehicle.IsOccupied)throw new System.InvalidOperationException("Park an unoccupied Mule before the traffic review");
   var selected=roster.residents.OrderBy(r=>r.identity).Take(8).ToArray();
   var used=new System.Collections.Generic.HashSet<int>();var places=new System.Collections.Generic.List<Vector3>();var assignments=new System.Collections.Generic.List<object>();
   var network=ResidentNetwork.FromAsset(selected[0].networkAsset);
   Physics.SyncTransforms();
   var traffic=ResidentNavigation.Capture(.28f,1.8f,null,FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None));
   int FreeNode(Vector3 desired)
   {
    foreach(int node in Enumerable.Range(0,network.points.Length).OrderBy(i=>(network.points[i].position-desired).sqrMagnitude))
    {
     var p=network.points[node].position;
     if((p-desired).sqrMagnitude>4)break;
     if(used.Contains(node)||places.Any(other=>Vector3.Distance(other,p)<.8f)||!ResidentNavigation.Clear(p,p,traffic))continue;
     var bodies=Physics.OverlapCapsule(p+Vector3.up*.36f,p+Vector3.up*1.52f,.28f,~0,QueryTriggerInteraction.Ignore);
     if(bodies.Any(c=>!c.GetComponentInParent<ResidentRoutine>()))continue;
     used.Add(node);places.Add(p);return node;
    }
    throw new System.InvalidOperationException("No clear authored review node near "+desired);
   }
   // Validate the whole setup before changing any resident.
   var starts=new int[8];var ends=new int[8];
   for(int i=0;i<8;i++)
   {
    float side=i%2==0?-1:1,queue=i/2;
    starts[i]=FreeNode(vehicle.transform.TransformPoint(new Vector3(side*(3+queue*1.2f),0,-.55f)));
    ends[i]=FreeNode(vehicle.transform.TransformPoint(new Vector3(-side*(3.8f+queue*1.5f),0,.65f)));
    if(network.Path(starts[i],ends[i],(a,b)=>ResidentNavigation.Clear(network.points[a].position,network.points[b].position,traffic)).Count==0&&
       !ResidentNavigation.TryDetour(network.points[starts[i]].position,network.points[ends[i]].position,selected[i].transform,.28f,1.8f,selected[i].identity,out _,FindObjectsByType<YardMuleVehicle>(FindObjectsSortMode.None)))
     throw new System.InvalidOperationException("No supported detour for review resident "+i);
   }
   for(int i=0;i<8;i++)
   {
    var r=selected[i];var from=network.points[starts[i]].position;var to=network.points[ends[i]].position;
    if(placeResidents)
    {
     r.transform.SetPositionAndRotation(from,Quaternion.LookRotation(Vector3.ProjectOnPlane(to-from,Vector3.up)));
     if(!r.RequestDestination(to))throw new System.InvalidOperationException("Resident routine not initialized for review "+r.identity);
    }
    assignments.Add(new{r.identity,start=new[]{from.x,from.y,from.z},destination=new[]{to.x,to.y,to.z}});
   }
   Physics.SyncTransforms();
   if(placeResidents)
   {
    foreach(int side in new[]{-1,1})
    {
     string cameraName=side<0?"Resident traffic review camera":"Resident traffic reverse review camera";
     var cameraObject=GameObject.Find(cameraName);if(!cameraObject)cameraObject=new GameObject(cameraName);
     var camera=cameraObject.GetComponent<Camera>();if(!camera)camera=cameraObject.AddComponent<Camera>();
     camera.enabled=false;camera.fieldOfView=65;camera.nearClipPlane=.05f;camera.farClipPlane=350;
     var eye=vehicle.transform.TransformPoint(new Vector3(0,2.1f,side*8));var aim=vehicle.transform.position+Vector3.up;
     camera.transform.SetPositionAndRotation(eye,Quaternion.LookRotation(aim-eye));
    }
   }
   return new{scope="Controlled initial placement of eight existing residents; all subsequent motion is the shipping routine on the unchanged saved graph. No vehicle pose, clock or physics injection.",assignments,vehiclePosition=new[]{vehicle.transform.position.x,vehicle.transform.position.y,vehicle.transform.position.z}};
  }
#endif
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
