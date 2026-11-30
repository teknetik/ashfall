using System.Collections.Generic;
using UnityEngine;
namespace AthenHill
{
 /// Current traffic footprints filter the authored graph; geometry and route assets stay editable.
 public static class ResidentNavigation
 {
  public readonly struct Obstacle
  {
   readonly Matrix4x4 inverse;
   readonly Bounds bounds;
   readonly Vector3 worldMin,worldMax;
   public Obstacle(Matrix4x4 inverse,Bounds bounds)
   {
    this.inverse=inverse;this.bounds=bounds;var matrix=inverse.inverse;
    var min=Vector3.one*float.PositiveInfinity;var max=Vector3.one*float.NegativeInfinity;
    for(int i=0;i<8;i++)
    {
     var corner=matrix.MultiplyPoint3x4(new Vector3((i&1)==0?bounds.min.x:bounds.max.x,(i&2)==0?bounds.min.y:bounds.max.y,(i&4)==0?bounds.min.z:bounds.max.z));
     min=Vector3.Min(min,corner);max=Vector3.Max(max,corner);
    }
    worldMin=min;worldMax=max;
   }
   public bool Contains(Vector3 point)=>bounds.Contains(inverse.MultiplyPoint3x4(point));
   public bool Intersects(Vector3 from,Vector3 to)
   {
    // Most graph edges are in another district. Reject them before doing matrix/slab work.
    if(Mathf.Max(from.x,to.x)<worldMin.x||Mathf.Min(from.x,to.x)>worldMax.x||
       Mathf.Max(from.z,to.z)<worldMin.z||Mathf.Min(from.z,to.z)>worldMax.z||
       Mathf.Max(from.y,to.y)<worldMin.y||Mathf.Min(from.y,to.y)>worldMax.y)return false;
    from=inverse.MultiplyPoint3x4(from);to=inverse.MultiplyPoint3x4(to);
    var delta=to-from;float enter=0,leave=1;
    for(int axis=0;axis<3;axis++)
    {
     if(Mathf.Abs(delta[axis])<.00001f){if(from[axis]<bounds.min[axis]||from[axis]>bounds.max[axis])return false;continue;}
     float a=(bounds.min[axis]-from[axis])/delta[axis],b=(bounds.max[axis]-from[axis])/delta[axis];
     if(a>b){float swap=a;a=b;b=swap;}enter=Mathf.Max(enter,a);leave=Mathf.Min(leave,b);if(enter>leave)return false;
    }
    return true;
   }
  }
  public static List<Obstacle> Capture(float radius,float height,Collider encountered=null,IEnumerable<YardMuleVehicle> vehicles=null)
  {
   var result=new List<Obstacle>();
   foreach(var vehicle in vehicles??YardMuleVehicle.Instances)
   {
    var half=vehicle.bodyQueryHalfSize;half.x=Mathf.Max(half.x,vehicle.halfTrack+.2f);
    var bounds=new Bounds(vehicle.bodyQueryCentre,half*2);
    // Minkowski sum with an upright pedestrian plus personal space. Test the feet segment.
    var min=bounds.min;var max=bounds.max;min.x-=radius+.2f;min.z-=radius+.2f;min.y-=height;
    max.x+=radius+.2f;max.z+=radius+.2f;max.y+=.05f;bounds.SetMinMax(min,max);
    result.Add(new Obstacle(vehicle.transform.worldToLocalMatrix,bounds));
   }
   if(encountered&&!encountered.GetComponentInParent<YardMuleVehicle>())
   {
    var bounds=encountered.bounds;var min=bounds.min;var max=bounds.max;
    min-=new Vector3(radius+.12f,height,radius+.12f);max+=new Vector3(radius+.12f,.05f,radius+.12f);bounds.SetMinMax(min,max);
    result.Add(new Obstacle(Matrix4x4.identity,bounds));
   }
   return result;
  }
  public static bool Clear(Vector3 from,Vector3 to,List<Obstacle> traffic,bool allowExit=false)
  {
   foreach(var obstacle in traffic)
   {
    if(allowExit&&obstacle.Contains(from)&&!obstacle.Contains(to))continue;
    if(obstacle.Intersects(from,to))return false;
   }
   return true;
  }
  static readonly RaycastHit[] hits=new RaycastHit[32];
  static readonly Collider[] overlaps=new Collider[32];
  static bool Floor(Vector3 position,out Vector3 grounded)
  {
   grounded=position;
   if(!Physics.Raycast(position+Vector3.up*.65f,Vector3.down,out var hit,1.4f,~(1<<8),QueryTriggerInteraction.Ignore)||hit.normal.y<.7f||Mathf.Abs(hit.point.y-position.y)>.25f)return false;
   grounded=hit.point;return true;
  }
  static bool Segment(Vector3 from,Vector3 to,Transform owner,float radius,float height,List<Obstacle> traffic)
  {
   if(!Clear(from,to,traffic,true))return false;
   var delta=to-from;float length=delta.magnitude;if(length<.001f)return true;
   int count=Physics.CapsuleCastNonAlloc(from+Vector3.up*(radius+.08f),from+Vector3.up*(height-radius),radius,delta/length,hits,length,~0,QueryTriggerInteraction.Ignore);
   if(count==hits.Length)return false;
   for(int i=0;i<count;i++)
   {
    var hit=hits[i];if(!hit.collider||hit.transform.IsChildOf(owner)||hit.normal.y>.65f||hit.collider.GetComponentInParent<ResidentRoutine>())continue;
    return false;
   }
   int steps=Mathf.CeilToInt(length/.35f);float previous=from.y;
   for(int i=1;i<=steps;i++)
   {
    if(!Floor(Vector3.Lerp(from,to,i/(float)steps),out var p)||Mathf.Abs(p.y-previous)>.22f)return false;
    previous=p.y;
   }
   return true;
  }
  public static bool WalkableSegment(Vector3 from,Vector3 to,Transform owner,float radius,float height)
   =>Segment(from,to,owner,radius,height,Capture(radius,height));
  /// A small visibility graph around the blocking vehicle. Every connector has
  /// capsule clearance and sampled floor support; this never creates city geometry.
  public static bool TryDetour(Vector3 from,Vector3 to,Transform owner,float radius,float height,int preference,out List<Vector3> result,IEnumerable<YardMuleVehicle> vehicles=null)
  {
   result=null;var cars=vehicles??YardMuleVehicle.Instances;var traffic=Capture(radius,height,null,cars);
   foreach(var car in cars)
   {
    var one=Capture(radius,height,null,new[]{car});if(Clear(from,to,one)||!Clear(to,to,one))continue;
    var half=car.bodyQueryHalfSize;half.x=Mathf.Max(half.x,car.halfTrack+.2f);
    half.x+=radius+.35f;half.z+=radius+.35f;
    var nodes=new List<Vector3>{from,to};
    // Opposing residents get a stable different tie-break, rather than all choosing one corner.
    for(int sideIndex=0;sideIndex<2;sideIndex++)
    {
     float side=(sideIndex==0?1:-1)*(preference%2==0?1:-1);
     foreach(float z in new[]{-1f,0f,1f})
     {
      var p=car.transform.TransformPoint(new Vector3(car.bodyQueryCentre.x+side*half.x,0,car.bodyQueryCentre.z+z*half.z));
      if(!Floor(p,out p)||!Clear(p,p,traffic))continue;
      int n=Physics.OverlapCapsuleNonAlloc(p+Vector3.up*(radius+.08f),p+Vector3.up*(height-radius),radius,overlaps,~0,QueryTriggerInteraction.Ignore);
      bool clear=n<overlaps.Length;
      for(int k=0;k<n;k++)if(overlaps[k]&&!overlaps[k].transform.IsChildOf(owner)&&!overlaps[k].GetComponentInParent<ResidentRoutine>())clear=false;
      if(clear)nodes.Add(p);
     }
    }
    int size=nodes.Count;var distances=new float[size];var previous=new int[size];var visited=new bool[size];
    for(int i=0;i<size;i++){distances[i]=float.PositiveInfinity;previous[i]=-1;}distances[0]=0;
    for(int iteration=0;iteration<size;iteration++)
    {
     int current=-1;float best=float.PositiveInfinity;
     for(int i=0;i<size;i++)if(!visited[i]&&distances[i]<best){current=i;best=distances[i];}
     if(current<0)break;if(current==1)
     {
      result=new List<Vector3>();for(int p=1;p!=0;p=previous[p])result.Add(nodes[p]);result.Reverse();return true;
     }
     visited[current]=true;
     for(int next=1;next<size;next++)
     {
      if(visited[next])continue;float cost=best+Vector3.Distance(nodes[current],nodes[next]);
      if(cost>=distances[next]||!Segment(nodes[current],nodes[next],owner,radius,height,traffic))continue;
      distances[next]=cost;previous[next]=current;
     }
    }
   }
   return false;
  }
  public static int ReachableStart(ResidentNetwork network,Vector3 position,List<Obstacle> traffic,Transform owner,float radius,float height)
  {
   int best=-1;float nearest=float.MaxValue;
   for(int i=0;i<network.points.Length;i++)
   {
    var target=network.points[i].position;float distance=(target-position).sqrMagnitude;
    if(distance>=nearest||distance>9||Mathf.Abs(target.y-position.y)>.25f||!Clear(position,target,traffic,true))continue;
    var delta=target-position;float length=delta.magnitude;bool blocked=false;
    if(length>.07f)
    {
     int n=Physics.CapsuleCastNonAlloc(position+Vector3.up*(radius+.08f),position+Vector3.up*(height-radius),radius,delta/length,hits,length,~0,QueryTriggerInteraction.Ignore);
     for(int k=0;k<n;k++)if(hits[k].collider&&!hits[k].transform.IsChildOf(owner)&&hits[k].normal.y<.65f){blocked=true;break;}
    }
    if(!blocked){best=i;nearest=distance;}
   }
   return best;
  }
 }
}
