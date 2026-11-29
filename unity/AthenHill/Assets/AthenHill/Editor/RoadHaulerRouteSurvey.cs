using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using AthenHill;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;

/// Hypothetical poses and actual current-scene physics queries. Never moves the city, actors or vehicle.
/// A successful authoring survey is not a wheel-driven native result.
public static class RoadHaulerRouteSurvey
{
 static Vector3 S(float x,float y,float z)=>new Vector3(y,z,-x);
 static bool Owned(Collider c,Transform root)=>c&&c.transform.IsChildOf(root);
 static string Path(Transform t)=>t.parent?Path(t.parent)+"/"+t.name:t.name;
 static float[] V(Vector3 p)=>new[]{p.x,p.y,p.z};
 static bool CrossesBox(Vector3 a,Vector3 b,Vector3 centre,Vector3 half,Quaternion rotation,float radius)
 {
  a=Quaternion.Inverse(rotation)*(a-centre);b=Quaternion.Inverse(rotation)*(b-centre);var d=b-a;
  float lo=0,hi=1;
  foreach(int axis in new[]{0,2})
  {
   float extent=half[axis]+radius;
   if(Mathf.Abs(d[axis])<1e-7f){if(Mathf.Abs(a[axis])>extent)return false;continue;}
   float one=(-extent-a[axis])/d[axis],two=(extent-a[axis])/d[axis];if(one>two){float tmp=one;one=two;two=tmp;}
   lo=Mathf.Max(lo,one);hi=Mathf.Min(hi,two);if(lo>hi)return false;
  }
  return true;
 }
 public static object Run(YardMuleVehicle hauler)
 {
  if(!hauler||hauler.IsPrimary||hauler.wheels.Length!=6)throw new ArgumentException("Requires the authored six-wheel Hauler");
  if(Application.isPlaying)throw new InvalidOperationException("This authoring survey does not qualify runtime driving");
  Physics.SyncTransforms();var owner=hauler.transform;var poses=new List<(Vector3 p,Quaternion q,float steer)>();
  // Rear-tandem centre follows the S curve. The body origin is2.625m ahead, so it does not slide laterally.
  for(int i=0;i<=140;i++)
  {
   float t=i/140f,blend=t*t*(3-2*t),dx=-16.2f*t*(1-t)/13;
   float heading=Mathf.Atan(dx),curvature=(-16.2f+32.4f*t)/(13*13)/Mathf.Pow(1+dx*dx,1.5f);
   var q=Quaternion.Euler(0,heading*Mathf.Rad2Deg,0);var rear=new Vector3(83-2.7f*blend,0,-6.625f+13*t);
   poses.Add((rear+q*Vector3.forward*2.625f,q,Mathf.Atan(5.275f*curvature)*Mathf.Rad2Deg));
  }
  for(int i=1;i<=195;i++)poses.Add((new Vector3(80.3f,0,9+i*.2f),Quaternion.identity,0));
  var rows=new List<object>();var failures=new List<string>();float minimumUnderbody=float.PositiveInfinity,maxSupportDelta=0,maxSteer=0;
  float restBodyHeight=hauler.wheels.Max(w=>w.collider.radius-(owner.InverseTransformPoint(w.collider.transform.TransformPoint(w.collider.center)).y-w.collider.suspensionDistance*(1-w.collider.suspensionSpring.targetPosition)));
  var hubLocals=hauler.wheels.Select(w=>owner.InverseTransformPoint(w.visual.position)).ToArray();
  var half=hauler.snapshotBodyHalfSize;var boxCentre=hauler.bodyQueryCentre;
  bool External(Collider c)=>c&&!Owned(c,owner)&&c.gameObject.layer!=8;
  var parkedP=poses[0].p;Quaternion parkedQ=poses[0].q;
  for(int index=0;index<poses.Count;index++)
  {
   var pose=poses[index];maxSteer=Mathf.Max(maxSteer,Mathf.Abs(pose.steer));
   var supports=new List<Vector3>();var corners=new List<object>();bool supported=true;
   foreach(var hub in hubLocals)
   {
    var sample=pose.p+pose.q*new Vector3(hub.x,0,hub.z);
    var hits=Physics.RaycastAll(sample+Vector3.up*2,Vector3.down,4,hauler.groundMask,QueryTriggerInteraction.Ignore).Where(h=>External(h.collider)).OrderBy(h=>h.distance).ToArray();
    bool ok=hits.Length>0&&hits[0].normal.y>=.96f&&Mathf.Abs(hits[0].point.y)<.25f;
    if(hits.Length>0)supports.Add(hits[0].point);supported&=ok;
    corners.Add(new{point=V(sample),supported=ok,surface=hits.Length>0?Path(hits[0].transform):null,height=hits.Length>0?(float?)hits[0].point.y:null});
   }
   float height=supports.Count==6?supports.Max(p=>p.y):0;pose.p.y=height+restBodyHeight;
   float delta=supports.Count==6?supports.Max(p=>p.y)-supports.Min(p=>p.y):float.PositiveInfinity;
   maxSupportDelta=Mathf.Max(maxSupportDelta,delta);supported&=delta<=.10f;
   var overlaps=Physics.OverlapBox(pose.p+pose.q*boxCentre,half,pose.q,~0,QueryTriggerInteraction.Ignore).Where(External).Select(c=>Path(c.transform)).Distinct().ToArray();
   float belly=float.PositiveInfinity;
   foreach(float x in new[]{-1.30f,-.60f,0,.60f,1.30f})foreach(float z in new[]{-4.25f,-3.35f,-1.9f,0,1.9f,2.65f,4.2f})
   {
    var origin=pose.p+pose.q*new Vector3(x,.39f,z);
    var hits=Physics.RaycastAll(origin+Vector3.up*.1f,Vector3.down,2,hauler.groundMask,QueryTriggerInteraction.Ignore).Where(h=>External(h.collider)).OrderBy(h=>h.distance).ToArray();
    if(hits.Length==0){supported=false;continue;}belly=Mathf.Min(belly,origin.y-hits[0].point.y);
   }
   minimumUnderbody=Mathf.Min(minimumUnderbody,belly);
   if(!supported||overlaps.Length>0||belly<.4f||Mathf.Abs(pose.steer)>30)failures.Add("pose"+index);
   rows.Add(new{index,position=V(pose.p),yaw=pose.q.eulerAngles.y,steer=pose.steer,supported,supportHeightDelta=delta,belly,overlaps,corners});
  }
  var graphPath="Assets/AthenHill/Resources/PopulationTrialNetwork.json";var graph=JObject.Parse(File.ReadAllText(graphPath));var points=graph["points"].ToArray();var blockedEdges=new List<object>();
  Vector3 Point(int i){var p=points[i]["position"];return new Vector3((float)p["x"],(float)p["y"],(float)p["z"]);}
  for(int i=0;i<points.Length;i++)foreach(int j in points[i]["links"].Values<int>())
  {
   if(j<=i)continue;var a=Point(i);var b=Point(j);if(Mathf.Abs(a.y)>1||Mathf.Abs(b.y)>1)continue;
   if(CrossesBox(a,b,parkedP,new Vector3(1.60f,1.45f,4.72f),parkedQ,.28f))blockedEdges.Add(new{from=i,to=j,a=V(a),b=V(b),fromLabel=(string)points[i]["label"],toLabel=(string)points[j]["label"]});
  }
  if(blockedEdges.Count>0)failures.Add("parked pedestrian graph");
  var report=new{scope="Current static colliders,6tyres,35conservative underside rays below the lowest step/stringer, steered/mirror envelope and complete exported parked graph; not continuous or native qualification",passed=failures.Count==0,failures,minimumUnderbody,maxSupportDelta,maxSteer,restBodyHeight,bodyHalf=V(half),graphPath,graphPoints=points.Length,blockedEdges,rows};
  File.WriteAllText(System.IO.Path.Combine(RoadHaulerAuthor20261129.Programme,"review/current-scene-route-survey.json"),JsonConvert.SerializeObject(report,Formatting.Indented));return report;
 }
}
