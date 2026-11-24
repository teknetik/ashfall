using System;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Text;
using Newtonsoft.Json;
namespace AthenHill
{
 /// One page in the archive's manifest (Resources/Slate/index.json, written by
 /// art/crafting_depth_20261123/wiki/build_wiki.py from the game data).
 [Serializable] public sealed class SlatePageInfo
 {
  /// Address after archive://ward/, e.g. "recipes/bored-alloy-barrel".
  public string path="";
  public string title="";
  /// recipe, item, place, guide, lore, index
  public string kind="";
  /// What the player must have for the page to open: "recipe:&lt;id&gt;", "place:&lt;map id&gt;", "" = always.
  public string gate="";
  /// Shown on a locked page: who sells the schematic or where it drops.
  public string lockedHint="";
  public string[] keywords=new string[0];
  /// Resources path of the HTML file (without extension).
  public string resource="";
  /// Plain-text summary used by search snippets and the assistant.
  public string summary="";
 }
 [Serializable] public sealed class SlateManifest
 {
  public string generated="";
  public string home="index";
  public SlatePageInfo[] pages=new SlatePageInfo[0];
 }

 /// The Field Slate's page store: the manifest, page text, gates and search. Pure C# (the loader and the gate test are
 /// passed in), so Edit Mode tests run it without Resources or a game session.
 public sealed class SlateArchive
 {
  public const string Scheme="archive://ward/";
  readonly Dictionary<string,SlatePageInfo> byPath=new Dictionary<string,SlatePageInfo>(StringComparer.OrdinalIgnoreCase);
  readonly Func<string,string> load;
  readonly Dictionary<string,string> textCache=new Dictionary<string,string>();
  readonly Dictionary<string,string> plainCache=new Dictionary<string,string>();
  /// Returns true when the player holds what a gate names. Null = everything open (tools, tests).
  public Func<string,bool> Gate;
  public SlateManifest Manifest {get;}
  public string Home=>string.IsNullOrEmpty(Manifest.home)?"index":Manifest.home;
  public IEnumerable<SlatePageInfo> Pages=>Manifest.pages.Where(Listed);
  bool Listed(SlatePageInfo page)
  {
   if(IsOpen(page))return true;
   return page.gate.StartsWith("recipe:",StringComparison.Ordinal)||page.gate.StartsWith("place:",StringComparison.Ordinal);
  }

  public SlateArchive(string manifestJson,Func<string,string> loadResource)
  {
   Manifest=string.IsNullOrEmpty(manifestJson)?new SlateManifest():JsonConvert.DeserializeObject<SlateManifest>(manifestJson)??new SlateManifest();
   Manifest.pages??=new SlatePageInfo[0];
   foreach(var p in Manifest.pages){p.keywords??=new string[0];p.gate??="";p.lockedHint??="";p.summary??="";if(!string.IsNullOrEmpty(p.path))byPath[p.path]=p;}
   load=loadResource;
  }

  /// "archive://ward/recipes/x", "/recipes/x", "recipes/x#part" -> "recipes/x".
  public static string Normalise(string address)
  {
   if(string.IsNullOrWhiteSpace(address))return "";
   string a=address.Trim();
   if(a.StartsWith(Scheme,StringComparison.OrdinalIgnoreCase))a=a.Substring(Scheme.Length);
   int hash=a.IndexOf('#');if(hash>=0)a=a.Substring(0,hash);
   a=a.Trim('/');
   if(a.EndsWith(".html",StringComparison.OrdinalIgnoreCase))a=a.Substring(0,a.Length-5);
   return a;
  }
  public static string Address(string path)=>Scheme+path;

  public SlatePageInfo Find(string address)=>byPath.TryGetValue(Normalise(address),out var p)&&Listed(p)?p:null;
  /// Forget page text read so far (the archive files do not change in play; this is for a fresh open).
  public void ClearCaches(){plainCache.Clear();}
  public bool IsOpen(SlatePageInfo page)=>page!=null&&(string.IsNullOrEmpty(page.gate)||Gate==null||Gate(page.gate));

  /// The HTML to show for an address: the page, a locked notice, or a not-found page.
  public string Html(string address,out SlatePageInfo page)
  {
   page=Find(address);
   if(page==null)return Notice("Page not found","Nothing in the archive answers to <code>"+WebUtility.HtmlEncode(Address(Normalise(address)))+"</code>.");
   if(!IsOpen(page))return Notice(page.title,"<b>No schematic on file.</b> "+(string.IsNullOrEmpty(page.lockedHint)?"The archive holds this page sealed until you have the schematic.":WebUtility.HtmlEncode(page.lockedHint)));
   return Raw(page)??Notice(page.title,"This page is damaged in the archive.");
  }
  string Raw(SlatePageInfo page)
  {
   if(textCache.TryGetValue(page.path,out var t))return t;
   t=load?.Invoke(page.resource);
   if(t!=null)textCache[page.path]=t;
   return t;
  }
  /// The page as plain text (for search and the assistant). Locked pages give only their title and hint.
  public string PlainText(SlatePageInfo page)
  {
   if(page==null||!Listed(page))return "";
   if(!IsOpen(page))return page.title+". No schematic on file. "+page.lockedHint;
   if(plainCache.TryGetValue(page.path,out var s))return s;
   var raw=Raw(page);
   s=raw==null?page.summary:SlateHtml.Body(SlateHtml.Parse(raw)).InnerText();
   plainCache[page.path]=s;return s;
  }
  static string Notice(string title,string body)=>"<html><head><title>"+WebUtility.HtmlEncode(title)+"</title></head><body><h1>"+WebUtility.HtmlEncode(title)+"</h1><p class=\"notice\">"+body+"</p><p><a href=\"index\">Archive index</a></p></body></html>";

  // ------------------------------------------------------------------ search
  public sealed class Hit{public SlatePageInfo page;public float score;public string snippet;}

  public static List<string> Tokens(string text)
  {
   var list=new List<string>();if(string.IsNullOrEmpty(text))return list;
   var sb=new StringBuilder();
   foreach(char c in text.ToLowerInvariant())
   {
    if(char.IsLetterOrDigit(c))sb.Append(c);
    else{if(sb.Length>0){list.Add(Stem(sb.ToString()));sb.Clear();}}
   }
   if(sb.Length>0)list.Add(Stem(sb.ToString()));
   return list.Where(w=>w.Length>1&&!Stop.Contains(w)).ToList();
  }
  static readonly HashSet<string> Stop=new HashSet<string>{"the","a","an","of","to","and","or","in","on","for","is","it","do","does","how","what","where","which","who","can","i","me","my","you","your","with","make","get","need","from","at","be","are","this","that","there","find","any"};
  /// Very light stemming: plurals and -ing, so "barrels" finds "barrel".
  static string Stem(string w)
  {
   if(w.Length>4&&w.EndsWith("ies"))return w.Substring(0,w.Length-3)+"y";
   if(w.Length>4&&w.EndsWith("ing"))return w.Substring(0,w.Length-3);
   if(w.Length>3&&w.EndsWith("s")&&!w.EndsWith("ss"))return w.Substring(0,w.Length-1);
   return w;
  }

  /// Pages ranked for a query: title words count most, then keywords, then the body. Locked pages are found by title
  /// only (so the player learns the schematic exists) and rank below open ones.
  public List<Hit> Search(string query,int max=8)
  {
   var terms=Tokens(query).Distinct().ToList();
   var hits=new List<Hit>();
   if(terms.Count==0)return hits;
   var visible=Pages.ToList();
   int docs=Math.Max(1,visible.Count);
   var df=new Dictionary<string,int>();
   var bodies=new Dictionary<SlatePageInfo,List<string>>();
   foreach(var p in visible)
   {
    var words=Tokens(PlainText(p));bodies[p]=words;
    foreach(var t in terms)if(words.Contains(t)||Tokens(p.title).Contains(t))df[t]=(df.TryGetValue(t,out var c)?c:0)+1;
   }
   foreach(var p in visible)
   {
    if(p.kind=="index")continue;
    var title=Tokens(p.title);var keys=p.keywords.SelectMany(Tokens).ToList();var body=bodies[p];
    bool open=IsOpen(p);float score=0;int matched=0;
    foreach(var t in terms)
    {
     float idf=(float)Math.Log(1+docs/(1.0+(df.TryGetValue(t,out var c)?c:0)));
     float s=0;
     if(title.Contains(t))s+=4;
     if(open&&keys.Contains(t))s+=2.5f;
     if(open){int tf=body.Count(w=>w==t);if(tf>0)s+=1+(float)Math.Log(tf);}
     if(s>0)matched++;
     score+=s*idf;
    }
    if(score<=0)continue;
    score*=0.5f+0.5f*matched/terms.Count;
    if(!open)score*=0.4f;
    // a schematic, place or guide answers a question better than a part page of the same name
    if(p.kind=="recipe"||p.kind=="place"||p.kind=="guide")score*=1.15f;
    hits.Add(new Hit{page=p,score=score,snippet=Snippet(open?PlainText(p):p.lockedHint,terms)});
   }
   return hits.OrderByDescending(h=>h.score).ThenBy(h=>h.page.title).Take(max).ToList();
  }

  static string Snippet(string text,List<string> terms,int length=160)
  {
   if(string.IsNullOrEmpty(text))return "";
   string lower=text.ToLowerInvariant();int at=-1;
   foreach(var t in terms){at=lower.IndexOf(t,StringComparison.Ordinal);if(at>=0)break;}
   int start=Math.Max(0,at<0?0:at-50);
   string s=text.Substring(start,Math.Min(length,text.Length-start)).Trim();
   return (start>0?"…":"")+s+(start+length<text.Length?"…":"");
  }
 }
}
