using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using Newtonsoft.Json;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

/// Full-resolution native copies: BC7 for POT textures, exact source bytes for NPOT; no GLB demo/material dependency.
public static class RoadHaulerRuntimeAssets
{
 public static string PrefabPath=>RoadHaulerAuthor20261129.Art+"/Prefabs/RoadHauler02Model.prefab";
 static string Key(Object value)
 {
  AssetDatabase.TryGetGUIDAndLocalFileIdentifier(value,out string guid,out long id);
  return Regex.Replace(value.name,"[^a-zA-Z0-9_-]+","_")+"_"+unchecked((ulong)id).ToString("x");
 }
 static T Save<T>(T value,string path)where T:Object
 {
  var existing=AssetDatabase.LoadAssetAtPath<T>(path);
  if(existing){EditorUtility.CopySerialized(value,existing);Object.DestroyImmediate(value);EditorUtility.SetDirty(existing);return existing;}
  AssetDatabase.CreateAsset(value,path);return value;
 }
 public static object Prepare(string source)
 {
  var art=RoadHaulerAuthor20261129.Art;
  foreach(string folder in new[]{"Textures","Materials","Meshes","Prefabs"})Directory.CreateDirectory(art+"/"+folder);
  AssetDatabase.Refresh();var textures=new Dictionary<Texture2D,Texture2D>();var materials=new Dictionary<Material,Material>();var meshes=new Dictionary<Mesh,Mesh>();var rows=new List<object>();
  var embedded=AssetDatabase.LoadAllAssetsAtPath(source).OfType<Texture2D>().ToArray();
  foreach(var original in embedded)
  {
   if(!original.isReadable)throw new InvalidOperationException("Own GLB must import readable for offline conversion: "+original.name);
   var copy=Object.Instantiate(original);copy.name=original.name;copy.hideFlags=HideFlags.None;
   int width=copy.width,height=copy.height,mips=copy.mipmapCount;long before=copy.GetRawTextureData().LongLength;
   bool powerOfTwo=Mathf.IsPowerOfTwo(width)&&Mathf.IsPowerOfTwo(height);
   var sourceFormat=original.format;
   if(powerOfTwo)EditorUtility.CompressTexture(copy,TextureFormat.BC7,TextureCompressionQuality.Normal);
   if(copy.width!=width||copy.height!=height||copy.mipmapCount!=mips||(powerOfTwo?copy.format!=TextureFormat.BC7:copy.format!=sourceFormat))throw new InvalidOperationException("Texture conversion changed dimensions/mips/codec: "+original.name);
   if(!powerOfTwo&&!copy.GetRawTextureData().SequenceEqual(original.GetRawTextureData()))throw new InvalidOperationException("NPOT native copy changed pixel/mip bytes: "+original.name);
   long after=copy.GetRawTextureData().LongLength;var saved=Save(copy,art+"/Textures/"+Key(original)+".asset");textures[original]=saved;
   rows.Add(new{original.name,width,height,mips,sourceFormat=original.format.ToString(),nativeFormat=saved.format.ToString(),sourceBytes=before,nativeBytes=after,quality=powerOfTwo?"BC7 normal; original dimensions/mips retained":"Source codec and exact pixel/mip bytes retained; Unity BC7 requires POT for mipmapped textures"});
  }
  foreach(var original in AssetDatabase.LoadAllAssetsAtPath(source).OfType<Material>())
  {
   var copy=new Material(original){name=original.name,hideFlags=HideFlags.None};
   foreach(string property in copy.GetTexturePropertyNames())if(copy.GetTexture(property) is Texture2D texture&&textures.TryGetValue(texture,out var native))copy.SetTexture(property,native);
   materials[original]=Save(copy,art+"/Materials/"+Key(original)+".mat");
  }
  var model=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(source));
  try
  {
   PrefabUtility.UnpackPrefabInstance(model,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
   foreach(var animation in model.GetComponentsInChildren<Animation>(true))Object.DestroyImmediate(animation);
   foreach(var animator in model.GetComponentsInChildren<Animator>(true))Object.DestroyImmediate(animator);
   foreach(var filter in model.GetComponentsInChildren<MeshFilter>(true))
   {
    var original=filter.sharedMesh;if(!original)continue;
    if(!meshes.TryGetValue(original,out var native)){var copy=Object.Instantiate(original);copy.name=original.name;copy.hideFlags=HideFlags.None;native=Save(copy,art+"/Meshes/"+Key(original)+".asset");meshes[original]=native;}
    filter.sharedMesh=native;
   }
   foreach(var renderer in model.GetComponentsInChildren<MeshRenderer>(true))renderer.sharedMaterials=renderer.sharedMaterials.Select(m=>m&&materials.TryGetValue(m,out var native)?native:m).ToArray();
   PrefabUtility.SaveAsPrefabAsset(model,PrefabPath);
  }
  finally{Object.DestroyImmediate(model);}
  AssetDatabase.SaveAssets();var dependencies=AssetDatabase.GetDependencies(PrefabPath,true);
  if(dependencies.Contains(source))throw new InvalidOperationException("Native prefab still depends on the original GLB/demo/raw textures");
  var report=new{prefab=PrefabPath,source,textureCount=textures.Count,materialCount=materials.Count,meshCount=meshes.Count,sourceGlbDependency=false,textures=rows,
   note="PBR shader, material values, UVs, mesh topology and transforms preserved; texture codec conversion is offline, not downsampling. Stored bytes are not a per-frame GPU residency claim."};
  File.WriteAllText(Path.Combine(RoadHaulerAuthor20261129.Programme,"review/native-asset-conversion.json"),JsonConvert.SerializeObject(report,Formatting.Indented));return report;
 }
}
