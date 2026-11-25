using System;
using System.Collections.Generic;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// One part of a vector drawing: a parsed path drawn as a stroke (width in view-box units) or a fill.
 public sealed class VectorArtPart
 {
  public readonly VectorPath Path;
  public readonly bool Fill;
  public readonly float Width;
  public readonly FillRule Rule;
  public readonly string Role,Letter;
  public VectorArtPart(VectorPath path,bool fill,float width,FillRule rule,string role,string letter)
  {Path=path;Fill=fill;Width=width;Rule=rule;Role=role;Letter=letter;}
 }

 /// A drawing from the vector kit (an icon from icons.json or the wordmark): view box and parts, parsed once.
 public sealed class VectorArt
 {
  public readonly string Name;
  public readonly float ViewWidth,ViewHeight;
  public readonly VectorArtPart[] Parts;
  /// Below this cap height in px a small variant leaves out SmallOmitRole (wordmark.json variants.small; 0: none).
  public readonly float SmallBelow;
  public readonly string SmallOmitRole;
  public VectorArt(string name,float w,float h,VectorArtPart[] parts,float smallBelow=0,string smallOmitRole=null)
  {Name=name;ViewWidth=w;ViewHeight=h;Parts=parts;SmallBelow=smallBelow;SmallOmitRole=smallOmitRole;}
  public bool IsEmpty=>Parts==null||Parts.Length==0;

  /// Scale and offset that fit the view box into r, keeping its aspect ratio (align: 0 left/top, .5 centre, 1 right).
  public void Fit(Rect r,float alignX,out float scale,out Vector2 offset)
  {
   scale=Mathf.Min(r.width/ViewWidth,r.height/ViewHeight);
   offset=new Vector2(r.xMin+(r.width-ViewWidth*scale)*alignX,r.yMin+(r.height-ViewHeight*scale)*.5f);
  }

  /// Draw fitted into r. Strokes are drawn strokeWidthPerUnit pixels wide per view-box unit of their width, so a
  /// kit line (1.5 units) stays the same thickness at any size. Parts whose role is omitRole are skipped; parts
  /// with role "accent" use accent. With halo, every part gets its dark under-stroke first, at the halo alpha times
  /// the part colour's alpha (none under an invisible part).
  public void Draw(Painter2D p,Rect r,Color tone,Color accent,bool halo,float strokeWidthPerUnit,float alignX=.5f,string omitRole=null)
  {
   if(IsEmpty||r.width<=0||r.height<=0)return;
   Fit(r,alignX,out float k,out var o);
   if(k<=0)return;
   if(halo)
   {
    foreach(var part in Parts)
    {
     if(omitRole!=null&&part.Role==omitRole)continue;
     var h=AshfallDraw.HaloFor(part.Role=="accent"?accent:tone);
     if(h.a<=0)continue;
     float w=part.Fill?AshfallTokens.Line.HaloExtra:part.Width*strokeWidthPerUnit+AshfallTokens.Line.HaloExtra;
     part.Path.Stroke(p,o,k,w,h,!part.Fill);
    }
   }
   foreach(var part in Parts)
   {
    if(omitRole!=null&&part.Role==omitRole)continue;
    var c=part.Role=="accent"?accent:tone;
    if(part.Fill)part.Path.Fill(p,o,k,c,part.Rule);
    else part.Path.Stroke(p,o,k,part.Width*strokeWidthPerUnit,c);
   }
  }
 }

 /// The vector kit's data in the game: Resources/Interface/icons.json and wordmark.json, copies of design/vector/
 /// written by design/tools/gen_tokens.py. Loaded and parsed once, on first use.
 ///
 /// Malformed data: with Strict on (tests) parsing throws; otherwise the bad drawing is logged once and draws
 /// nothing. An unknown icon name is logged once and draws nothing.
 public static class AshfallVectorLibrary
 {
  public const string IconsResource="Interface/icons",WordmarkResource="Interface/wordmark";
  /// Throw on malformed data instead of logging once (tests turn it on).
  public static bool Strict;

  static Dictionary<string,VectorArt> icons;
  static VectorArt wordmark;
  static readonly HashSet<string> logged=new HashSet<string>();
  static VectorArt EmptyWordmark=>new VectorArt("wordmark",324.56f,36,new VectorArtPart[0],24,"accent");

  public static VectorArt Icon(string name)
  {
   if(string.IsNullOrEmpty(name))return null;
   var all=Icons();
   if(all.TryGetValue(name,out var art))return art;
   LogOnce("icon:"+name,"Ashfall icon '"+name+"' is not in "+IconsResource+".json; it draws nothing.");
   return null;
  }

  public static bool HasIcon(string name)=>!string.IsNullOrEmpty(name)&&Icons().ContainsKey(name);
  public static IEnumerable<string> IconNames=>Icons().Keys;

  public static IReadOnlyDictionary<string,VectorArt> Icons()
  {
   if(icons!=null)return icons;
   var text=Load(IconsResource);
   icons=text==null?new Dictionary<string,VectorArt>():ParseIcons(text,IconsResource);
   return icons;
  }

  public static VectorArt Wordmark
  {
   get
   {
    if(wordmark!=null)return wordmark;
    var text=Load(WordmarkResource);
    wordmark=text==null?EmptyWordmark:ParseWordmark(text,WordmarkResource);
    return wordmark;
   }
  }
  /// Below this cap height in pixels the wordmark leaves out WordmarkSmallOmitRole (wordmark.json variants.small).
  public static float WordmarkSmallBelow=>Wordmark.SmallBelow;
  public static string WordmarkSmallOmitRole=>Wordmark.SmallOmitRole;

  /// Forget the parsed data (tests, or after the files change in the Editor).
  public static void Reload(){icons=null;wordmark=null;logged.Clear();}

  static string Load(string resource)
  {
   var asset=Resources.Load<TextAsset>(resource);
   if(asset!=null)return asset.text;
   if(Strict)throw new InvalidOperationException("Resources/"+resource+".json is missing");
   LogOnce("missing:"+resource,"Ashfall vector data Resources/"+resource+".json is missing; icons draw nothing.");
   return null;
  }

  static void LogOnce(string key,string message){if(logged.Add(key))Debug.LogWarning(message);}

  static void Fail(string key,string message)
  {
   if(Strict)throw new FormatException(message);
   LogOnce(key,message+" It draws nothing.");
  }

  /// Parse an icons.json document: { name: { viewBox, group, paths: [ { d, mode, width, rule? } ] } }.
  public static Dictionary<string,VectorArt> ParseIcons(string json,string source="icons.json")
  {
   var result=new Dictionary<string,VectorArt>();
   JObject root;
   try{root=JObject.Parse(json);}
   catch(Exception e){Fail(source,source+" is not valid JSON: "+e.Message);return result;}
   foreach(var prop in root.Properties())
   {
    string where=source+": icon '"+prop.Name+"'";
    try
    {
     if(!(prop.Value is JObject icon)){Fail(source+":"+prop.Name,source+": '"+prop.Name+"' is not an icon object.");continue;}
     float box=icon.Value<float?>("viewBox")??24f;
     if(!(box>0)){Fail(where,where+": viewBox must be a positive number.");result[prop.Name]=new VectorArt(prop.Name,24,24,new VectorArtPart[0]);continue;}
     var parts=ParseParts(icon["paths"] as JArray,where,out bool ok);
     result[prop.Name]=new VectorArt(prop.Name,box,box,ok?parts:new VectorArtPart[0]);
    }
    catch(Exception e) when(!(Strict&&e is FormatException))
    {
     // A field of the wrong type (viewBox as an object, width as a string) throws from Newtonsoft.
     Fail(where,where+": "+e.Message);
     result[prop.Name]=new VectorArt(prop.Name,24,24,new VectorArtPart[0]);
    }
   }
   return result;
  }

  /// Parse wordmark.json: { viewBox: {width, height}, variants: { small: { belowCapPx, omitRoles } }, paths: [...] }.
  /// The small variant's settings travel on the returned VectorArt (SmallBelow, SmallOmitRole).
  public static VectorArt ParseWordmark(string json,string source="wordmark.json")
  {
   try
   {
    JObject root;
    try{root=JObject.Parse(json);}
    catch(Exception e){Fail(source,source+" is not valid JSON: "+e.Message);return EmptyWordmark;}
    float w=root["viewBox"]?.Value<float?>("width")??0,h=root["viewBox"]?.Value<float?>("height")??0;
    if(w<=0||h<=0){Fail(source,source+": viewBox needs a positive width and height.");return EmptyWordmark;}
    float smallBelow=24;string omitRole="accent";
    var small=root["variants"]?["small"];
    if(small!=null)
    {
     smallBelow=small.Value<float?>("belowCapPx")??smallBelow;
     var omit=small["omitRoles"] as JArray;
     if(omit!=null&&omit.Count>0)omitRole=(string)omit[0];
    }
    var parts=ParseParts(root["paths"] as JArray,source,out bool ok);
    return new VectorArt("wordmark",w,h,ok?parts:new VectorArtPart[0],smallBelow,omitRole);
   }
   catch(Exception e) when(!(Strict&&e is FormatException)){Fail(source,source+": "+e.Message);return EmptyWordmark;}
  }

  static VectorArtPart[] ParseParts(JArray paths,string where,out bool ok)
  {
   ok=false;
   if(paths==null||paths.Count==0){Fail(where,where+" has no paths.");return new VectorArtPart[0];}
   var parts=new VectorArtPart[paths.Count];
   for(int i=0;i<paths.Count;i++)
   {
    if(!(paths[i] is JObject o)){Fail(where,where+": path "+i+" is not an object.");return new VectorArtPart[0];}
    string d=(string)o["d"],mode=(string)o["mode"]??"stroke",rule=(string)o["rule"];
    float width=o.Value<float?>("width")??1.5f;
    if(mode!="stroke"&&mode!="fill"){Fail(where,where+": path "+i+" has mode '"+mode+"'.");return new VectorArtPart[0];}
    if(!VectorPath.TryParse(d,out var path,out var error)){Fail(where,where+": path "+i+": "+error+".");return new VectorArtPart[0];}
    parts[i]=new VectorArtPart(path,mode=="fill",width,rule=="evenodd"?FillRule.OddEven:FillRule.NonZero,(string)o["role"],(string)o["letter"]);
   }
   ok=true;
   return parts;
  }
 }
}
