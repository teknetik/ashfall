"""Scoped Area 4 Editor helper assembled from the qualified Area 3 operations."""
from pathlib import Path
R=Path(__file__).resolve().parents[2];P=R/'unity/AthenHill/Assets/AthenHill/Editor/WardAreaFour20261128.cs'
old=R/'unity/AthenHill/Assets/AthenHill/Editor/WardAreaThree20261128.cs'
s=old.read_text().replace('WardAreaThree20261128','WardAreaFour20261128').replace('area3/20261128','area4/20261128').replace('ward_area3_20261128','ward_area4_20261128').replace('Ward cistern lane (20261128)','Ward seed court (20261128)').replace('CisternLane20261128','SeedCourt20261128').replace('AreaThree','AreaFour').replace('Lived-in cistern lane','Lived-in seed court').replace('Laundry work items','Potting work items').replace('SouthHomes','EastHomes')
# Retain current Area 4 survey implementation.
current=P.read_text();a=current.index(' static object Survey()');b=current.index('        struct Vertex') if '        struct Vertex' in current else current.index('public static void RunBatch')
x=s.index(' static object Survey()');y=s.index('        struct Vertex');s=s[:x]+current[a:b]+s[y:]
a=s.index(' static readonly (string,Vector3)[] Marks=');b=s.index(' static Material ExistingMaterial')
s=s[:a]+''' static readonly (string,Vector3)[] Marks={
  ("seed_north",new Vector3(88.5f,0,-51)),("seed_south",new Vector3(88.5f,0,-83)),
  ("seed_court",new Vector3(98.5f,0,-64)),("seed_potting",new Vector3(93.5f,0,-76))};
 static object Install(){
  if(GameObject.Find(Root))throw new Exception("Already installed; edit saved content or explicitly roll back this layer");
  Directory.CreateDirectory(Art+"/Terrain");Directory.CreateDirectory(Evidence);AssetDatabase.Refresh();
  if(!File.Exists(Evidence+"scene-before-install.unity"))File.Copy(Scene,Evidence+"scene-before-install.unity");
  var root=Group(Root,null);var source=Group("Measured greybox and collision",root);
  var stone=Load<Material>("Assets/AthenHill/Art/VanguardHall/Materials/VH_Ashlar.mat");
  var pave=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags.mat");
  var lane=Load<Material>("Assets/AthenHill/Art/CityPaving/Materials/PV_CityFlags_Band.mat");
  Box(root,"Terrace - continuous ground",86,-86,110,-45,-2.4f,0,pave);
  Box(source,"North homes",91,-61,99,-54,0,6.4f,stone);
  Box(source,"East homes",101,-80,107,-62,0,9.6f,stone);
  var site=Group("Retaining boundary",source);
  Box(site,"East retaining south",110,-86.3f,110.3f,-79,-2.4f,7.8f,stone);
  Box(site,"East retaining middle",110,-79,110.3f,-64,-2.4f,6.4f,stone);
  Box(site,"East retaining north",110,-64,110.3f,-54,-2.4f,5.5f,stone);
  Box(site,"East retaining end",110,-54,110.3f,-44.7f,-2.4f,3,stone);
  Box(site,"South retaining",86.3f,-86.3f,110,-86,-2.4f,7.8f,stone);
  Box(site,"North retaining",86.3f,-45,110,-44.7f,-2.4f,3,stone);
  Box(source,"Potting rear wall",90,-79.25f,97.25f,-79,0,3.1f,stone);
  Box(source,"Potting west wall",89.75f,-79,90,-73,0,3.1f,stone);
  Box(source,"Potting east wall",97,-79,97.25f,-73,0,3.1f,stone);
  Box(source,"Potting north left",90,-73,91.9f,-72.75f,0,3.1f,stone);
  Box(source,"Potting north right",95.1f,-73,97,-72.75f,0,3.1f,stone);
  Box(source,"Potting lintel",91.9f,-73,95.1f,-72.75f,2.8f,3.1f,stone);
  Box(source,"Potting roof",89.8f,-79.2f,97.2f,-72.8f,3.14f,3.22f,stone);
  Box(source,"Potting bench",90.8f,-78.8f,96.1f,-77.8f,0,.9f,stone);
  foreach(float x in new[]{91f,94f})Box(source,"Propagation bed",x,-68.6f,x+1.7f,-65.5f,0,.64f,stone);
  foreach(float x in new[]{90.7f,96.1f})Box(source,"Drying line post",x-.045f,-69.045f,x+.045f,-68.955f,0,2.7f,stone);
  var paving=Group("Street surfaces",root);
  Box(paving,"North connection street",84,-53,109.4f,-49,0,.012f,lane,false);
  Box(paving,"South connection street",84,-85,109.4f,-81,0,.012f,lane,false);
  Box(paving,"West linking lane",86.6f,-83,90.2f,-51,0,.012f,lane,false);
  Box(paving,"East domestic lane",107.3f,-83,109.7f,-51,0,.012f,lane,false);
  Box(paving,"Court north crossing",88.5f,-64.7f,108.5f,-61.4f,0,.012f,lane,false);
  Box(paving,"Court working lane",97.8f,-83,100.8f,-51,0,.012f,lane,false);
  var originals=new JObject{["meshes"]=new JArray(),["disabledColliders"]=new JArray()};int changed=0;
  void Record(MeshFilter f){AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f.sharedMesh,out string guid,out long id);((JArray)originals["meshes"]).Add(new JObject{["path"]=PathOf(f.transform),["guid"]=guid,["localId"]=id});}
  foreach(var f in Need("Basin expanse").GetComponentsInChildren<MeshFilter>()){
   var bounds=f.GetComponent<Renderer>().bounds;if(bounds.max.x<=86.3f||bounds.min.x>=110.35f||bounds.max.z<=-86.35f||bounds.min.z>=-44.7f)continue;
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(86.3f,-86.35f,110.35f,-44.7f));
   AssetDatabase.CreateAsset(mesh,Art+"/Terrain/Basin_"+changed+".asset");f.sharedMesh=mesh;PrefabUtility.RecordPrefabInstancePropertyModifications(f);changed++;
  }
  var edge=Need("Ward cistern lane (20261128)/Measured greybox and collision/Retaining boundary/East retaining").GetComponent<Collider>();
  if(!edge.enabled)throw new Exception("Area 3 edge already changed");((JArray)originals["disabledColliders"]).Add(PathOf(edge.transform));edge.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(edge);
  foreach(var span in new[]{new Vector2(-86,-85.1f),new Vector2(-80.9f,-53.1f),new Vector2(-48.9f,-45)})Box(site,"Retained shared boundary",86,span.x,86.3f,span.y,-2.4f,3,stone);
  int openings=0;
  foreach(var f in Need("Ward cistern lane (20261128)/Finished architecture/Boundary").GetComponentsInChildren<MeshFilter>(true)){
   Record(f);var mesh=ClipMesh(f.sharedMesh,f.transform,Rect.MinMaxRect(85.5f,-53.1f,86.6f,-48.9f));var second=ClipMesh(mesh,f.transform,Rect.MinMaxRect(85.5f,-85.1f,86.6f,-80.9f));Object.DestroyImmediate(mesh);
   AssetDatabase.CreateAsset(second,Art+"/Terrain/PreviousBoundary_"+openings+".asset");f.sharedMesh=second;PrefabUtility.RecordPrefabInstancePropertyModifications(f);openings++;
  }
  if(openings!=4)throw new Exception("Expected both old boundary LODs / material objects; got "+openings);
  var bridge=Object.FindAnyObjectByType<AthenDebugBridge>();foreach(var row in Marks){if(bridge.landmarks.Find(row.Item1))throw new Exception("Landmark conflict");Group(row.Item1,bridge.landmarks).position=row.Item2;}
  var cams=Group("Seed court review cameras",root);
  CameraAt(cams,"cam_sc_entry",new Vector3(83.5f,1.7f,-51),new Vector3(101,3,-58));
  CameraAt(cams,"cam_sc_court",new Vector3(88.5f,1.7f,-64),new Vector3(100,2,-68));
  CameraAt(cams,"cam_sc_homes",new Vector3(98.5f,1.7f,-70),new Vector3(102,4,-65));
  CameraAt(cams,"cam_sc_potting",new Vector3(93.5f,1.7f,-71),new Vector3(93.5f,1.4f,-78));
  CameraAt(cams,"cam_sc_rear",new Vector3(108.5f,1.7f,-83),new Vector3(94,4,-76));
  CameraAt(cams,"cam_sc_overview",new Vector3(123,30,-95),new Vector3(98,0,-66));
  CameraAt(cams,"cam_sc_beds",new Vector3(98,1.65f,-66),new Vector3(93,1,-67));
  CameraAt(cams,"cam_sc_shared_boundary",new Vector3(90,1.65f,-65),new Vector3(86.3f,1.5f,-67));
  File.WriteAllText(Evidence+"originals.json",originals.ToString(Formatting.Indented));Save();return new{installed=Root,terrainCuts=changed,boundaryObjectsOpened=openings};
 }
 static readonly Vector3[][] Routes={
  new[]{new Vector3(83.5f,0,-51),new Vector3(108.5f,0,-51),new Vector3(108.5f,0,-83),new Vector3(83.5f,0,-83)},
  new[]{new Vector3(88.5f,0,-51),new Vector3(88.5f,0,-83)},
  new[]{new Vector3(88.5f,0,-63.4f),new Vector3(99.5f,0,-63.4f)},
  new[]{new Vector3(99.5f,0,-51),new Vector3(99.5f,0,-83)},
  new[]{new Vector3(99.5f,0,-71.6f),new Vector3(93.5f,0,-71.6f),new Vector3(93.5f,0,-76)},
  new[]{new Vector3(95,0,-63.4f),new Vector3(95,0,-61.4f)},
  new[]{new Vector3(99.5f,0,-75),new Vector3(100.6f,0,-75)},
  new[]{new Vector3(99.5f,0,-66),new Vector3(100.6f,0,-66)} };
''' + s[b:]
s=s.replace('foreach(var building in new[]{"NorthHomes","EastHomes","Utility","Boundary"})','foreach(var building in new[]{"NorthHomes","EastHomes","Utility","Boundary"})')
a=s.index('  var proxy=Box(');b=s.index('  var lamps=',a)
s=s[:a]+'''  var proxy=Box(root.Find("Measured greybox and collision"),"Balcony deck collision",91.75f,-61.925f,94.25f,-60.875f,3.04f,3.2f,ExistingMaterial("VH_Steel"));proxy.GetComponent<Renderer>().enabled=false;
''' +s[b:]
a=s.index('  foreach(var spec in new[]{new Vector4');b=s.index('){',a)+2
s=s[:a]+'''  foreach(var spec in new[]{new Vector4(94,2.8f,-61.02f,180),new Vector4(100.98f,2.8f,-68,-90),new Vector4(100.98f,2.8f,-77,-90),new Vector4(90.3f,2.7f,-78.92f,0),new Vector4(93.5f,2.7f,-78.92f,0),new Vector4(96.7f,2.7f,-78.92f,0),new Vector4(97.02f,2.8f,-75,90)}){''' +s[b:]
s=s.replace('(spec.x==77.02f||spec.x==80.98f&&spec.z==-77)?2.5f:2.1f','spec.z==-78.92f?2.8f:2.1f')
s=s.replace('string folder=name.StartsWith', 'if(name=="HY_Soil")return Load<Material>("Assets/AthenHill/Art/Hydroponics/Materials/HY_Soil.mat");\n  string folder=name.StartsWith')
# Remove legacy one-off corrections entirely.
a=s.index(' static object LightingFix()');b=s.index(' static object Refresh()',a);s=s[:a]+s[b:]
a=s.index('  if(finish){\n   var passage=');b=s.index('  var dressing=',a);s=s[:a]+s[b:]
s=s.replace('new[]{"cistern_north","cistern_south","cistern_square","cistern_wash"}','new[]{"seed_north","seed_south","seed_court","seed_potting"}')
s=s.replace('Removed only cistern lane and restored Area 2 terrain/shared edge references','Removed only seed court and restored Area 3 terrain/shared edge references')
s=s.replace('Removed only cistern lane and restored Area 2 terrain/shared edge references','Removed only seed court and restored Area 3 terrain/shared edge references')
s=s.replace('step=="lighting-fix"?LightingFix():step=="clearance-fix"?ClearanceFix():','')
s=s.replace('l.intensity=spec.z==-78.92f?2.8f:2.1f','l.intensity=spec.x==93.5f?4.2f:spec.z==-78.92f?2.8f:2.1f')
s=s.replace(' static object Refresh()', (R/'art/ward_area4_20261128/art_fix.csfrag').read_text()+'\n static object Refresh()')
s=s.replace('step=="refresh"?Refresh():','step=="art-fix"?ArtFix():step=="refresh"?Refresh():')
s=s.replace(' static object Refresh()', (R/'art/ward_area4_20261128/placement_fix.csfrag').read_text()+'\n static object Refresh()')
s=s.replace('step=="refresh"?Refresh():','step=="placement-fix"?PlacementFix():step=="refresh"?Refresh():')
P.write_text(s)
print(P)
