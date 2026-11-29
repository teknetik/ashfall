// Optional read-only helper for the scene owner to stage in an Editor pass or invoke through MCP.
// This file is NOT compiled or run by the QA subagent. It does not modify any object/mesh/collider.
// Physics.OverlapBox is a conservative envelope query, not wheel-driven native qualification.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class YardMuleRouteReadOnlySurvey
{
    static string PathOf(Transform t) => t.parent ? PathOf(t.parent)+"/"+t.name : t.name;
    static bool Excluded(Collider c, Transform ownedVehicle) => !c || c.isTrigger ||
        (ownedVehicle && c.transform.IsChildOf(ownedVehicle)) || c.gameObject.layer == 8;

    public static object SurveyDepotEgress(Transform ownedVehicle)
    {
        Physics.SyncTransforms();
        var route=new[]{new Vector3(83.5f,0,12),new Vector3(80,0,22),new Vector3(80,0,28),new Vector3(80,0,48)};
        var blockers=new Dictionary<string,object>();var floorProblems=new List<object>();int poses=0,rays=0;float maxFloorDelta=0;
        void Probe(Vector3 p,float yaw,int leg)
        {
            poses++;var rotation=Quaternion.Euler(0,yaw,0);
            foreach(var c in Physics.OverlapBox(p+Vector3.up*1.208f,new Vector3(.918f,.908f,1.794f),rotation,~(1<<8),QueryTriggerInteraction.Ignore))
            {
                if(Excluded(c,ownedVehicle))continue;
                string id=c.GetEntityId().ToString();if(blockers.ContainsKey(id))continue;
                string guid=null;long localId=0;string asset=null;
                if(c is MeshCollider mesh&&mesh.sharedMesh){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mesh.sharedMesh,out guid,out localId);asset=AssetDatabase.GetAssetPath(mesh.sharedMesh);}
                blockers[id]=new{path=PathOf(c.transform),type=c.GetType().Name,c.enabled,
                    position=new[]{c.transform.position.x,c.transform.position.y,c.transform.position.z},
                    rotation=new[]{c.transform.rotation.x,c.transform.rotation.y,c.transform.rotation.z,c.transform.rotation.w},
                    localScale=new[]{c.transform.localScale.x,c.transform.localScale.y,c.transform.localScale.z},
                    center=new[]{c.bounds.center.x,c.bounds.center.y,c.bounds.center.z},size=new[]{c.bounds.size.x,c.bounds.size.y,c.bounds.size.z},
                    min=new[]{c.bounds.min.x,c.bounds.min.y,c.bounds.min.z},max=new[]{c.bounds.max.x,c.bounds.max.y,c.bounds.max.z},
                    meshGuid=guid,meshLocalId=localId,meshAsset=asset,firstProbe=new[]{p.x,p.y,p.z},yaw,leg,
                    action="Read only: root chooses a reversible move/trim, retains ground support, and re-surveys."};
            }
            foreach(float x in new[]{-.74f,.74f})foreach(float z in new[]{-1.02f,1.02f})
            {
                var q=p+rotation*new Vector3(x,0,z);rays++;
                var hits=Physics.RaycastAll(q+Vector3.up,Vector3.down,2.5f,~(1<<8),QueryTriggerInteraction.Ignore).Where(h=>!Excluded(h.collider,ownedVehicle)).OrderBy(h=>h.distance).ToArray();
                if(hits.Length==0){floorProblems.Add(new{kind="missingFloor",position=new[]{q.x,q.y,q.z},yaw,leg});continue;}
                float delta=Mathf.Abs(hits[0].point.y);maxFloorDelta=Mathf.Max(maxFloorDelta,delta);
                if(delta>.075f||Vector3.Angle(hits[0].normal,Vector3.up)>12)
                    floorProblems.Add(new{kind="stepOrSlope",position=new[]{q.x,q.y,q.z},floorY=hits[0].point.y,collider=PathOf(hits[0].transform),yaw,leg});
            }
        }
        Probe(route[0],0,0);
        for(int leg=0;leg<route.Length-1;leg++)
        {
            var delta=route[leg+1]-route[leg];var direction=delta.normalized;var right=Vector3.Cross(Vector3.up,direction);
            int count=Mathf.CeilToInt(delta.magnitude/.25f);
            // Includes the departure heading, its correction/overshoot range, and stationary north-facing poses.
            float heading=Mathf.Atan2(delta.x,delta.z)*Mathf.Rad2Deg;
            var yaws=leg==0?new[]{heading-15,heading,heading+15,0f}:leg==1?new[]{-25f,-15f,0f,10f}:new[]{-10f,0f,10f};
            for(int step=0;step<=count;step++)foreach(float offset in new[]{-.55f,0f,.55f})foreach(float yaw in yaws)
                Probe(Vector3.Lerp(route[leg],route[leg+1],(float)step/count)+right*offset,yaw,leg);
        }
        return new{status="Read-only current-scene depot-egress and complete outbound swept envelopes; not wheel-driven qualification",
            route=route.Select(p=>new[]{p.x,p.y,p.z}).ToArray(),poses,wheelRays=rays,maxFloorDelta,
            fullBodyEnvelope=new{width=1.836f,length=3.588f,bottom=.30f,top=2.116f},lateralMargin=.55f,
            bodyCandidates=blockers.Values.ToArray(),floorProblems,passed=blockers.Count==0&&floorProblems.Count==0,
            limitation="Conservative pose corridor includes steering error; convex envelope can overflag empty concave regions. Do not remove support ground."};
    }

    public static object Survey(Transform ownedVehicle)
    {
        Physics.SyncTransforms();
        var bodyHits = new Dictionary<string, object>();
        var floorProblems = new List<object>();
        float maxFloorDelta = 0;
        int samples = 0, wheelRays = 0;
        // Body starts .30m above authored floor; wheels are checked by ray separately.
        // This deliberately includes the complete1.836 x3.588m visual footprint.
        for (float z=12; z<=48.0001f; z+=.25f)
        foreach (float offset in new [] {-.55f,0,.55f})
        foreach (float yaw in new [] {-10f,0,10f})
        {
            var p = new Vector3(80+offset,0,z);
            var rotation = Quaternion.Euler(0,yaw,0);
            samples++;
            foreach (var c in Physics.OverlapBox(p+Vector3.up*1.208f,
                new Vector3(.918f,.908f,1.794f),rotation,~(1<<8),QueryTriggerInteraction.Ignore))
            {
                if (Excluded(c,ownedVehicle)) continue;
                string guid=null; long localId=0; string asset=null;
                if (c is MeshCollider mc && mc.sharedMesh)
                {
                    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mc.sharedMesh,out guid,out localId);
                    asset=AssetDatabase.GetAssetPath(mc.sharedMesh);
                }
                bodyHits[c.GetEntityId().ToString()] = new {
                    path=PathOf(c.transform),type=c.GetType().Name,c.enabled,
                    activeSelf=c.gameObject.activeSelf,activeInHierarchy=c.gameObject.activeInHierarchy,
                    center=new[]{c.bounds.center.x,c.bounds.center.y,c.bounds.center.z},
                    size=new[]{c.bounds.size.x,c.bounds.size.y,c.bounds.size.z},
                    meshGuid=guid,meshLocalId=localId,meshAsset=asset,
                    lastProbe=new[]{p.x,p.y,p.z},yaw,
                    proposedAction="None: inspect before any scoped trim/removal; retain support floor."
                };
            }
            foreach (float xWheel in new [] {-.74f,.74f})
            foreach (float zWheel in new [] {-1.02f,1.02f})
            {
                var q=p+rotation*new Vector3(xWheel,0,zWheel);
                var hits=Physics.RaycastAll(q+Vector3.up,Vector3.down,2.5f,~(1<<8),QueryTriggerInteraction.Ignore)
                    .Where(c=>!Excluded(c.collider,ownedVehicle)).OrderBy(c=>c.distance).ToArray();
                wheelRays++;
                if (hits.Length==0) { floorProblems.Add(new{kind="missingFloor",position=new[]{q.x,q.y,q.z}}); continue; }
                var hit=hits[0];var delta=Mathf.Abs(hit.point.y);
                maxFloorDelta=Mathf.Max(maxFloorDelta,delta);
                if (delta>.075f || Vector3.Angle(hit.normal,Vector3.up)>12f)
                    floorProblems.Add(new{kind="floorStepOrSlope",position=new[]{q.x,q.y,q.z},
                        floorY=hit.point.y,normal=new[]{hit.normal.x,hit.normal.y,hit.normal.z},
                        collider=PathOf(hit.transform)});
            }
        }
        return new {
            status="Current-scene conservative envelope survey only; native loaded wheel driving remains required",
            samples,wheelRays,maxFloorDelta,
            bodyCandidates=bodyHits.Values.ToArray(),floorProblems,
            sourceEnvelope=new{width=1.836f,length=3.588f,bodyBottom=.30f,bodyTop=2.116f},
            connector="X77.9..82.1,Z32..36; preserve supported ground",
            passed=bodyHits.Count==0&&floorProblems.Count==0,
            limitation="Can overflag concave empty space; no support object may be removed on this result alone."
        };
    }
}
