using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace AthenHill
{
    // Select a real stance and, when the bed blocks it, a short walk around the
    // vehicle. Every segment keeps the CharacterController's floor and clearance.
    public static class CargoHandlingApproach
    {
        static bool Ignore(Collider c, PlayerMotor player, CargoCrateInteractable crate) =>
            !c || c.transform.IsChildOf(player.transform) || c.transform.IsChildOf(crate.transform);

        sealed class Probe
        {
            public readonly PlayerMotor player;
            public readonly CargoCrateInteractable crate;
            public readonly Vector3 from;
            public readonly float radius, height, stepClearance;
            public Probe(PlayerMotor player,CargoCrateInteractable crate)
            {
                this.player=player;this.crate=crate;from=player.transform.position;
                var cc=player.GetComponent<CharacterController>();
                radius=cc?cc.radius:.3f;height=cc?cc.height:1.8f;stepClearance=(cc?cc.stepOffset:.3f)+.03f;
            }
            Vector3 Low(Vector3 p)=>p+Vector3.up*(radius+stepClearance);
            Vector3 High(Vector3 p)=>p+Vector3.up*Mathf.Max(radius+stepClearance,height-radius);
            public bool Ground(Vector3 p,out Vector3 result)
            {
                result=p;
                var hits=Physics.RaycastAll(new Vector3(p.x,from.y+.6f,p.z),Vector3.down,1.2f,player.worldMask,QueryTriggerInteraction.Ignore)
                    .Where(h=>!Ignore(h.collider,player,crate)&&!h.collider.GetComponentInParent<YardMuleVehicle>()&&h.normal.y>.85f).OrderBy(h=>h.distance).ToArray();
                if(hits.Length==0)return false;
                result.y=hits[0].point.y+.015f;
                return Mathf.Abs(result.y-from.y)<=.3f&&!Physics.OverlapCapsule(Low(result),High(result),radius,player.worldMask,QueryTriggerInteraction.Ignore)
                    .Any(c=>!Ignore(c,player,crate));
            }
            public RaycastHit[] Hits(Vector3 a,Vector3 b)
            {
                var delta=b-a;
                return delta.magnitude<=.05f?Array.Empty<RaycastHit>():Physics.CapsuleCastAll(Low(a),High(a),radius,delta.normalized,delta.magnitude,
                    player.worldMask,QueryTriggerInteraction.Ignore).Where(h=>!Ignore(h.collider,player,crate)).ToArray();
            }
            public bool Supported(Vector3 a,Vector3 b)
            {
                float distance=Vector3.Distance(a,b);
                for(float d=.25f;d<distance;d+=.25f)
                {
                    var q=Vector3.Lerp(a,b,d/distance);
                    if(!Physics.RaycastAll(q+Vector3.up*.5f,Vector3.down,.9f,player.worldMask,QueryTriggerInteraction.Ignore)
                        .Any(h=>!Ignore(h.collider,player,crate)&&!h.collider.GetComponentInParent<YardMuleVehicle>()&&h.normal.y>.8f))return false;
                }
                return true;
            }
            public bool Clear(Vector3 a,Vector3 b)=>Hits(a,b).Length==0&&Supported(a,b);
        }
        sealed class VehicleBypass
        {
            readonly Probe probe;
            readonly Vector3[] nodes=new Vector3[6];
            readonly bool[] valid=new bool[6];
            readonly float[,] edges=new float[6,6];
            public VehicleBypass(Probe probe,YardMuleVehicle vehicle)
            {
                this.probe=probe;nodes[0]=probe.from;valid[0]=true;
                float x=vehicle.bodyQueryHalfSize.x+probe.radius+.35f,z=vehicle.bodyQueryHalfSize.z+probe.radius+.35f;
                int at=1;
                foreach(float side in new[]{-1f,1f})foreach(float end in new[]{-1f,1f})
                {
                    var p=vehicle.transform.TransformPoint(new Vector3(vehicle.bodyQueryCentre.x+side*x,0,vehicle.bodyQueryCentre.z+end*z));
                    valid[at]=probe.Ground(p,out nodes[at]);at++;
                }
                for(int a=0;a<6;a++)for(int b=0;b<6;b++)edges[a,b]=a==b?0:float.PositiveInfinity;
                for(int a=0;a<5;a++)for(int b=a+1;b<5;b++)
                    if(valid[a]&&valid[b]&&probe.Clear(nodes[a],nodes[b]))edges[a,b]=edges[b,a]=Vector3.Distance(nodes[a],nodes[b]);
            }
            public bool Find(Vector3 goal,float maximum,out Vector3[] route)
            {
                route=null;nodes[5]=goal;valid[5]=true;
                for(int a=0;a<5;a++)edges[a,5]=edges[5,a]=valid[a]&&probe.Clear(nodes[a],goal)?Vector3.Distance(nodes[a],goal):float.PositiveInfinity;
                var cost=Enumerable.Repeat(float.PositiveInfinity,6).ToArray();cost[0]=0;
                var previous=Enumerable.Repeat(-1,6).ToArray();var used=new bool[6];
                for(int step=0;step<6;step++)
                {
                    int current=-1;
                    for(int n=0;n<6;n++)if(!used[n]&&(current<0||cost[n]<cost[current]))current=n;
                    if(current<0||cost[current]>maximum)break;
                    if(current==5)
                    {
                        var points=new List<Vector3>();
                        for(int n=5;n>0;n=previous[n])points.Add(nodes[n]);
                        points.Reverse();route=points.ToArray();return true;
                    }
                    used[current]=true;
                    for(int n=0;n<6;n++)if(cost[current]+edges[current,n]<cost[n])
                    {cost[n]=cost[current]+edges[current,n];previous[n]=current;}
                }
                return false;
            }
        }
        public static bool TrySelect(PlayerMotor player,CargoCrateInteractable crate,Vector3 target,float range,out Vector3 stance)
        {
            stance=player.transform.position;
            if(!TrySelectPath(player,crate,target,range,out var path))return false;
            stance=path[path.Length-1];return true;
        }
        public static bool TrySelectPath(PlayerMotor player,CargoCrateInteractable crate,Vector3 target,float range,out Vector3[] path)
        {
            path=null;var probe=new Probe(player,crate);var from=probe.from;
            if(Vector3.ProjectOnPlane(target-from,Vector3.up).magnitude>range)return false;
            var outward=Vector3.ProjectOnPlane(from-target,Vector3.up).normalized;
            if(outward.sqrMagnitude<.01f)outward=-player.transform.forward;
            float best=float.PositiveInfinity;
            var bypasses=new Dictionary<YardMuleVehicle,VehicleBypass>();
            for(int i=0;i<16;i++)foreach(float reach in new[]{.72f,.65f,.85f,1f,.60f,.55f})
            {
                var candidate=target+Quaternion.Euler(0,i*22.5f,0)*outward*reach;
                if(!probe.Ground(candidate,out var p))continue;
                // Floor-level trays need a closer crouch than raised provision
                // cases. Measure above the candidate's supported feet so an
                // uneven trail does not turn world elevation into arm reach.
                float preferred=target.y+crate.gripHeight-p.y<.34f?.55f:.72f;
                float direct=Vector3.Distance(from,p),penalty=Mathf.Abs(reach-preferred)*3;
                if(direct>range||direct+penalty>=best)continue;
                var trial=new[]{p};var hits=probe.Hits(from,p);
                if(hits.Length>0)
                {
                    var vehicle=hits.Select(h=>h.collider.GetComponentInParent<YardMuleVehicle>()).FirstOrDefault(v=>v);
                    if(!vehicle)continue;
                    if(!bypasses.TryGetValue(vehicle,out var bypass))bypasses[vehicle]=bypass=new VehicleBypass(probe,vehicle);
                    if(!bypass.Find(p,Mathf.Min(8,range+3),out trial))continue;
                }
                else if(!probe.Supported(from,p))continue;
                float length=0;var previous=from;
                foreach(var point in trial){length+=Vector3.Distance(previous,point);previous=point;}
                float score=length+penalty;
                if(score>=best)continue;
                best=score;path=trial;
            }
            return path!=null;
        }
    }
}
