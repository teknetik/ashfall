using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

namespace AthenHill.Editor
{
    // Four new, ambient-only Rodin residents. No replacement of old NPCs, dialogue or save identifiers.
    public static class CourtyardResidents20261127
    {
        const string ScenePath="Assets/AthenHill/Scenes/AthenHill.unity";
        const string RootName="Courtyard residents (Rodin 20261127)";
        const string Runtime="../../art/courtyard_residents_20261127/runtime/";
        const string Evidence="../evidence/residential_dressing/20261127/residents/";
        const string Prefabs="Assets/AthenHill/Prefabs/CourtyardResidents20261127";
        const string ArtRoot="Assets/AthenHill/Art/CourtyardResidents20261127";
        static readonly WardNpcInstall.Spec[] Specs={
            new WardNpcInstall.Spec{key="grower",title="CourtyardGrower",height=1.67f,idle="idle",talk="rest",record=Runtime,artRoot=ArtRoot,prefabPath=Prefabs+"/CourtyardGrower.prefab"},
            new WardNpcInstall.Spec{key="mender",title="CourtyardMender",height=1.78f,idle="idle",talk="rest",record=Runtime,artRoot=ArtRoot,prefabPath=Prefabs+"/CourtyardMender.prefab"},
            new WardNpcInstall.Spec{key="child_a",title="CourtyardBoy",height=1.23f,idle="idle",talk="play",record=Runtime,artRoot=ArtRoot,prefabPath=Prefabs+"/CourtyardBoy.prefab"},
            new WardNpcInstall.Spec{key="child_b",title="CourtyardGirl",height=1.37f,idle="idle",talk="play",record=Runtime,artRoot=ArtRoot,prefabPath=Prefabs+"/CourtyardGirl.prefab"}
        };
        static void Write(string name,object value){Directory.CreateDirectory(Evidence);File.WriteAllText(Evidence+name,JsonConvert.SerializeObject(value,Formatting.Indented));}
        static Transform Bone(Component root,string name)=>root.GetComponentsInChildren<Transform>(true).First(t=>t.name==name);
        static Transform Group(string name,Transform parent){var t=new GameObject(name).transform;t.SetParent(parent,false);return t;}
        static void Legacy(string path)
        {
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);var so=new SerializedObject(AssetImporter.GetAtPath(path));var m=so.FindProperty("importSettings.animationMethod");
            if(m==null)throw new Exception("No glTFast importer settings: "+path);int value=Array.IndexOf(m.enumNames,"Legacy");
            if(m.enumValueIndex!=value){m.enumValueIndex=value;so.ApplyModifiedPropertiesWithoutUndo();AssetImporter.GetAtPath(path).SaveAndReimport();}
        }
        static object Assets()
        {
            Directory.CreateDirectory(Prefabs);AssetDatabase.Refresh();var import=WardNpcInstall.Import(Specs);
            foreach(var s in Specs)
            {
                string path=s.Folder+"/Source/walk.glb";File.Copy(Runtime+s.key+"/anim_only/walk.glb",path,true);AssetDatabase.Refresh();Legacy(path);
                // Rebuild only these new residents' saved materials if their derived texture set changes.
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(s.Model);var source=model.GetComponentsInChildren<SkinnedMeshRenderer>(true).First().sharedMaterial;
                var mat=AssetDatabase.LoadAssetAtPath<Material>(s.Material);if(mat){EditorUtility.CopySerialized(source,mat);mat.name=s.title;EditorUtility.SetDirty(mat);}
            }
            AssetDatabase.SaveAssets();return import;
        }
        static object BuildPrefabs()
        {
            var baseReport=WardNpcInstall.BuildPrefabs(Specs);var walks=new Dictionary<string,object>();
            foreach(var s in Specs)
            {
                var root=PrefabUtility.LoadPrefabContents(s.Prefab);
                try
                {
                    var actor=root.GetComponent<ActorAnimation>();var host=actor.animationSource.gameObject;
                    var source=AssetDatabase.LoadAllAssetsAtPath(s.Folder+"/Source/walk.glb").OfType<AnimationClip>().First(c=>c.legacy);
                    var paths=AnimationUtility.GetCurveBindings(source).Select(b=>b.path).Distinct();
                    if(paths.Any(p=>p.Length>0 && !host.transform.Find(p)))throw new Exception("Walk clip does not bind: "+s.key);
                    var smr=root.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r=>r.name=="char1");
                    string dest=s.Folder+"/Clips/"+s.key+"_walk.anim";
                    var derived=WardWalkerInstall.DeriveWalk(source,dest,host,smr,root.transform,Bone(actor,"Hips"),out float rootSpeed);
                    var walk=AssetDatabase.LoadAssetAtPath<AnimationClip>(dest);var stride=WardWalkerInstall.StrideSpeed(walk,host,root.transform);
                    if(stride.speed<.4f || stride.speed>2.3f)throw new Exception("Implausible walk stride: "+s.key+" "+stride.speed);
                    actor.walk=actor.run=walk;actor.walkStrideSpeed=actor.runStrideSpeed=stride.speed;
                    AnimationUtility.SetAnimationClips(actor.animationSource,new[]{actor.idle,actor.talk,walk});EditorUtility.SetDirty(actor.animationSource);
                    if(s.key.StartsWith("child"))actor.idleSpeedJitter=0; // two complete play cycles end on the planted landing pose
                    // Rodin's own performance is retained. Do not apply the old Meshy arm-correction profile.
                    foreach(var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)){r.localBounds=WardNpcInstall.PoseBounds(r,host,new[]{actor.idle,actor.talk,walk});PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
                    actor.idle.SampleAnimation(host,0);PrefabUtility.SaveAsPrefabAsset(root,s.Prefab);
                    walks[s.key]=new{derived,stride=stride.info,walkStrideSpeed=stride.speed,rootSpeed};
                }
                finally{PrefabUtility.UnloadPrefabContents(root);}
            }
            AssetDatabase.SaveAssets();return new{baseReport,walks};
        }
        static AmbientWalker Route(Transform root,ActorAnimation actor,Vector3[] positions,float phase,int stop,float facing,string label,bool play)
        {
            var points=Group("Waypoints "+actor.name,root.parent);var list=new List<Transform>();
            for(int i=0;i<positions.Length;i++){var t=Group(actor.name+" point "+i,points);t.position=positions[i];list.Add(t);}
            var w=root.gameObject.AddComponent<AmbientWalker>();w.actor=actor;w.waypoints=list.ToArray();w.speed=actor.walkStrideSpeed*(play?1.02f:.94f);w.phase=phase;
            w.easeDistance=0;w.slowFactor=1;w.reactToWeatherAndTime=false;w.turnLookAhead=.2f;w.turnSharpness=10;
            float total=Enumerable.Range(0,positions.Length).Sum(i=>Vector3.Distance(positions[i],positions[(i+1)%positions.Length]));float at=total*phase;
            for(int i=0;i<positions.Length;i++){var delta=positions[(i+1)%positions.Length]-positions[i];float length=delta.magnitude;if(at<=length){root.position=Vector3.Lerp(positions[i],positions[(i+1)%positions.Length],at/Mathf.Max(.001f,length));root.rotation=Quaternion.LookRotation(delta);break;}at-=length;}
            w.stops=new[]{new AmbientWalker.WorkStop{waypoint=stop,seconds=play?actor.talk.length*2:18,facingYaw=facing,talkClip=play,label=label}};return w;
        }
        static Vector3[] Oval(float x,float z,float rx,float rz)
            =>Enumerable.Range(0,8).Select(i=>{float a=i*Mathf.PI/4;return new Vector3(x+Mathf.Sin(a)*rx,.014f,z+Mathf.Cos(a)*rz);}).ToArray();
        static object Install()
        {
            var parent=GameObject.Find("Ward residential greybox (20261127)")?.transform ?? throw new Exception("Residential block missing");
            if(parent.Find(RootName))throw new Exception("Residents already installed");var root=Group(RootName,parent);
            var report=new List<object>();
            foreach(var s in Specs)
            {
                var holder=Group("Courtyard resident "+s.key,root);holder.gameObject.layer=8;
                var ob=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(s.Prefab));ob.transform.SetParent(holder,false);ob.name=s.title;
                var actor=ob.GetComponent<ActorAnimation>();
                // Match the existing ambient collision layer. Routes never cross the central walk or room approach.
                var col=holder.gameObject.AddComponent<CapsuleCollider>();col.height=s.height;col.radius=s.key.StartsWith("child")?.17f:.23f;col.center=Vector3.up*s.height*.5f;
                if(s.key=="mender"){holder.position=new Vector3(-8.7f,.014f,-70.65f);holder.rotation=Quaternion.Euler(0,-10,0);}
                if(s.key=="grower")
                    Route(holder,actor,new[]{new Vector3(-14.8f,.014f,-61.8f),new Vector3(-14.4f,.014f,-63.0f),new Vector3(-13.5f,.014f,-63.3f),new Vector3(-13.3f,.014f,-61.7f)},.05f,0,-90,"checking courtyard plants",false);
                if(s.key=="child_a")Route(holder,actor,Oval(-13,-66.9f,.65f,1.8f),.1f,4,90,"hopping with a friend",true);
                if(s.key=="child_b")Route(holder,actor,Oval(-10.7f,-66.5f,.6f,1.7f),.55f,4,-90,"playful jumps with a friend",true);
                foreach(var t in holder.GetComponentsInChildren<Transform>(true))t.gameObject.layer=8;
                PrefabUtility.RecordPrefabInstancePropertyModifications(ob);report.Add(new{s.key,s.title,s.height,actor.walkStrideSpeed});
            }
            var cams=Group("Courtyard resident review cameras",root);
            foreach(var s in new[]{("cam_residential_children",new Vector3(-9.4f,1.35f,-61.6f),new Vector3(-12,1,-66.7f)),("cam_residential_adults",new Vector3(-6,1.7f,-66.8f),new Vector3(-10.4f,1.2f,-70.5f))})
            {var t=Group(s.Item1,cams);t.position=s.Item2;t.rotation=Quaternion.LookRotation(s.Item3-s.Item2);var c=t.gameObject.AddComponent<Camera>();c.enabled=false;c.fieldOfView=50;c.nearClipPlane=.05f;c.farClipPlane=1600;}
            EditorSceneManager.MarkSceneDirty(parent.gameObject.scene);AssetDatabase.SaveAssets();EditorSceneManager.SaveOpenScenes();return report;
        }
        static object Verify()
        {
            var root=GameObject.Find(RootName) ?? throw new Exception("Courtyard residents missing");var problems=new List<string>();var list=new List<object>();
            foreach(var s in Specs)
            {
                var actor=root.GetComponentsInChildren<ActorAnimation>().SingleOrDefault(a=>a.name==s.title);
                if(!actor || !actor.idle || !actor.walk || !actor.talk){problems.Add("Incomplete actor "+s.key);continue;}
                if(actor.GetComponent<NpcAgent>())problems.Add("Unrequested talking NPC: "+s.key);
                var skins=actor.GetComponentsInChildren<SkinnedMeshRenderer>(true);if(skins.Length!=2)problems.Add("LOD roster "+s.key);
                foreach(var r in skins)
                {if(!r.sharedMaterial || r.sharedMaterial.shader.name.Contains("Error"))problems.Add("Invalid material "+s.key);if(r.sharedMesh.boneWeights.Any(w=>w.weight0+w.weight1+w.weight2+w.weight3<.99f))problems.Add("Unweighted skin "+s.key);}
                actor.idle.SampleAnimation(actor.animationSource.gameObject,0);var smr=skins.First(r=>r.name=="char1");var v=WardNpcInstall.Skin(smr,actor.transform);
                float height=v.Max(p=>p.y)-v.Min(p=>p.y);if(Mathf.Abs(height-s.height)>.04f)problems.Add("Idle height "+s.key+": "+height);
                var w=actor.GetComponentInParent<AmbientWalker>();
                if(s.key!="mender" && !w)problems.Add("Walker missing "+s.key);
                if(w && (w.waypoints.Length<4 || w.reactToWeatherAndTime || w.easeDistance!=0))problems.Add("Route pacing changed "+s.key);
                foreach(var c in new[]{actor.idle,actor.talk,actor.walk})if(AnimationUtility.GetCurveBindings(c).Any(b=>b.path.Length>0 && !actor.animationSource.transform.Find(b.path)))problems.Add("Clip path mismatch "+s.key+"/"+c.name);
                list.Add(new{s.key,height,low=v.Min(p=>p.y),triangles=skins.Select(r=>r.sharedMesh.triangles.Length/3).ToArray(),bones=smr.bones.Length,actor.walkStrideSpeed,routeSpeed=w?w.speed:0});
            }
            var report=new{passed=problems.Count==0,problems,actors=list};Write("verify.json",report);if(problems.Count>0)throw new Exception(string.Join("; ",problems));return report;
        }
        static object Rollback(){var r=GameObject.Find(RootName);if(r)Object.DestroyImmediate(r);EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());EditorSceneManager.SaveOpenScenes();return "Removed only four new courtyard residents";}
        public static void RunBatch()
        {
            int code=0;try
            {var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,"--steps");foreach(var step in (i>=0?a[i+1]:"verify").Split(',')){if(step=="install"||step=="verify"||step=="verify-all"||step=="rollback")EditorSceneManager.OpenScene(ScenePath);object r=step=="assets"?Assets():step=="prefabs"?BuildPrefabs():step=="install"?Install():step=="verify"?Verify():step=="verify-all"?new{residents=Verify(),dressing=WardResidentialDressing20261127.Verify(),block=WardResidentialGreybox20261127.Verify()}:step=="rollback"?Rollback():throw new ArgumentException(step);Debug.Log("[CourtyardResidents] "+step+" "+JsonConvert.SerializeObject(r));}}
            catch(Exception e){Debug.LogException(e);code=1;}EditorApplication.Exit(code);
        }
    }
}
