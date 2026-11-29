"""Stage the editor survey outside Assets while another session owns Unity.

Publication/import/execution happen only after explicit owner release. Reuse
the current existing pass's terrain cutter; do not duplicate old scene data.
"""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
old=(R/'unity/AthenHill/Assets/AthenHill/Editor/WardAreaFour20261128.cs').read_text()
a=old.index(' static object Survey()');b=old.index('        struct Vertex',a)
survey=old[a:b]
survey=survey.replace('new[]{new Rect(86,-86,36,41),new Rect(16,-124,70,38),new Rect(60,-45,50,40),new Rect(-68,-86,38,41)}','new[]{new Rect(43,-30,57,64),new Rect(58,32,38,38),new Rect(76,-52,68,26),new Rect(-46,38,74,36)}')
survey=survey.replace('new[]{"east","south","northeast","west"}','new[]{"karaveen","freight","works_links","growers"}')
header=old[:old.index(' static Rect Cut;')].replace('WardAreaFour20261128','WardKaraveen20261128').replace('area4/20261128','karaveen/20261128').replace('Ward seed court (20261128)','Ward Karaveen arrival yard (20261128)').replace('SeedCourt20261128','Karaveen20261128').replace('ward_area4_20261128','ward_area5_karaveen_20261128')
helpers=old[old.index(' static string PathOf('):old.index(' static object Survey()')]
methods=(H/'integration_methods.cs.txt').read_text() if (H/'integration_methods.cs.txt').exists() else ''
tail='''
 public static object SurveyLive(){return Survey();}
 public static void OpenLive(){EditorSceneManager.OpenScene(Scene);ConnectLocalMcp.Connect();Debug.Log("[Karaveen] nographics MCP ready");}
 public static void RunBatch(){int rc=0;try{EditorSceneManager.OpenScene(Scene);var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,"--steps");foreach(var step in (i>=0?args[i+1]:"survey").Split(',')){object result=step=="survey"?Survey():step=="install"?InstallLive():step=="finish"?FinishLive():step=="dressing"?DressingLive():step=="signs"?SignsLive():step=="verify"?VerifyLive():step=="rollback"?RollbackLive():throw new Exception(step);Debug.Log("[Karaveen] "+step+" "+JsonConvert.SerializeObject(result));}}catch(Exception e){Debug.LogException(e);rc=1;}EditorApplication.Exit(rc);}
}}
'''
(H/'WardKaraveen20261128.staged.cs').write_text(header+helpers+survey+methods+tail)
print('Staged editor source only; Assets unchanged')
