using System;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;
namespace AthenHill
{
 /// "Ask the Archivist" on the Field Slate (crafting depth, 23 Nov 2026). Answers are always grounded in the archive's
 /// pages. Offline (the default) it ranks the pages and answers from the best one's summary with links to the others.
 /// Online help is optional: when ATHEN_SLATE_API_KEY is set in the environment of a development build or the Editor and
 /// the player has turned it on, the question and the text of the matching open pages (never the save) go to the Claude
 /// Messages API, and the reply is told to stay inside those pages. The key is never stored by the game.
 public sealed class SlateAssistant
 {
  public const string KeyVariable="ATHEN_SLATE_API_KEY",ModelVariable="ATHEN_SLATE_MODEL";
  public const string DefaultModel="claude-opus-5-5";
  const string Endpoint="https://api.anthropic.com/v1/messages";
  readonly SlateArchive archive;
  readonly Func<string,string> fittingAdvice;
  public SlateAssistant(SlateArchive archive,Func<string,string> fittingAdvice=null)
  {
   this.archive=archive;
   this.fittingAdvice=fittingAdvice;
  }

  public sealed class Answer
  {
   /// Small HTML (the Slate draws it like a page): the reply, then "See" links.
   public string html="";
   public bool online;
   public List<SlatePageInfo> sources=new List<SlatePageInfo>();
  }

  /// Online help can run here (a key is set and this is the Editor or a development build). The player's setting is
  /// checked by the caller.
  public static bool OnlineAvailable=>(Application.isEditor||Debug.isDebugBuild)&&!string.IsNullOrEmpty(Environment.GetEnvironmentVariable(KeyVariable));

  // ------------------------------------------------------------------ offline
  public Answer AskOffline(string question)
  {
   var a=new Answer();
   string fitting=fittingAdvice?.Invoke(question);
   if(fitting!=null)
   {
    a.html="<p>"+E(fitting).Replace("\n","</p><p>")+"</p>";
    return a;
   }
   var hits=archive.Search(question,5);
   if(hits.Count==0)
   {
    a.html="<p>The archive has nothing on that. Try the name of a part, a mod or a place, for example <i>bored barrel</i> or <i>sentinel optic</i>.</p>";
    return a;
   }
   // a made part and its schematic share a name: the schematic answers (and says so when it is sealed)
   var best=hits[0];
   var schematic=archive.Pages.FirstOrDefault(p=>p.kind=="recipe"&&p.title==best.page.title);
   if(schematic!=null&&schematic!=best.page)best=new SlateArchive.Hit{page=schematic,score=best.score,snippet=schematic.lockedHint};a.sources.AddRange(hits.Select(h=>h.page));
   var sb=new StringBuilder();
   if(!archive.IsOpen(best.page))
   {
    sb.Append("<p><b>").Append(E(best.page.title)).Append("</b>: no schematic on file. ").Append(E(best.page.lockedHint)).Append("</p>");
   }
   else
   {
    string text=string.IsNullOrEmpty(best.page.summary)?best.snippet:best.page.summary;
    sb.Append("<p>").Append(E(text)).Append("</p>");
   }
   AppendSee(sb,hits.Select(h=>h.page));
   a.html=sb.ToString();
   return a;
  }

  static void AppendSee(StringBuilder sb,IEnumerable<SlatePageInfo> pages)
  {
   var list=pages.Where(p=>p!=null).GroupBy(p=>p.title).Select(g=>g.First()).Take(4).ToList();if(list.Count==0)return;
   sb.Append("<p class=\"see\">See: ");
   for(int i=0;i<list.Count;i++){if(i>0)sb.Append(" · ");sb.Append("<a href=\"").Append(E(list[i].path)).Append("\">").Append(E(list[i].title)).Append("</a>");}
   sb.Append("</p>");
  }
  static string E(string s)=>WebUtility.HtmlEncode(s??"");

  // ------------------------------------------------------------------ online
  /// The request body for a question, built from the open pages that match it (public for tests).
  public string BuildRequest(string question,string model,out List<SlatePageInfo> used)
  {
   used=archive.Search(question,6).Where(h=>archive.IsOpen(h.page)).Select(h=>h.page).Take(4).ToList();
   var pages=new StringBuilder();
   foreach(var p in used)
   {
    string text=archive.PlainText(p);if(text.Length>4000)text=text.Substring(0,4000);
    pages.Append("<page path=\"").Append(p.path).Append("\" title=\"").Append(p.title).Append("\">\n").Append(text).Append("\n</page>\n");
   }
   if(used.Count==0)pages.Append("(no matching pages)\n");
   string fitting=fittingAdvice?.Invoke(question);
   if(fitting!=null)pages.Append("<fitting-report>").Append(E(fitting)).Append("</fitting-report>\n");
   string system="You are the Archivist, a small reference program on a Warden field slate in Ward, an oasis city on the planet Tir. "+
    "You help a salvager plan crafting: what a schematic needs, where its parts are found, which bench makes it and what it sells for. "+
    "Answer only from the fitting report and archive pages given with the question. If they do not say, reply that the archive does not hold it; never invent recipes, parts, places, prices or history. "+
    "Nobody in Ward knows why Tir is cut off; do not suggest an answer. Plain prose, at most four short sentences, no markdown, no lists. "+
    "When you rely on a page, end with 'See: ' and the page titles.";
   var body=new JObject
   {
    ["model"]=model,
    ["max_tokens"]=1024,
    ["system"]=system,
    ["output_config"]=new JObject{["effort"]="low"},
    ["fallbacks"]="default",
    ["messages"]=new JArray{new JObject{["role"]="user",["content"]="<archive>\n"+pages+"</archive>\n\nQuestion: "+question}}
   };
   return body.ToString(Formatting.None);
  }

  /// Reads the reply text from a Messages API response. Null with a reason when there is no usable answer.
  public static string ParseReply(string json,out string reason)
  {
   reason="";
   try
   {
    var o=JObject.Parse(json);
    string stop=(string)o["stop_reason"]??"";
    if(stop=="refusal"){reason="refused";return null;}
    var parts=(o["content"] as JArray)?.Where(c=>(string)c["type"]=="text").Select(c=>(string)c["text"]).Where(t=>!string.IsNullOrEmpty(t)).ToList();
    if(parts==null||parts.Count==0){reason="empty";return null;}
    return string.Join("\n",parts).Trim();
   }
   catch(Exception e){reason="bad json: "+e.Message;return null;}
  }

  /// Asks online; calls done on the main thread with the answer, or with the offline answer when the call fails.
  public void AskOnline(string question,Action<Answer> done)
  {
   string key=Environment.GetEnvironmentVariable(KeyVariable);
   if(string.IsNullOrEmpty(key)||!OnlineAvailable){done(AskOffline(question));return;}
   string model=Environment.GetEnvironmentVariable(ModelVariable);if(string.IsNullOrEmpty(model))model=DefaultModel;
   string body=BuildRequest(question,model,out var used);
   var req=new UnityWebRequest(Endpoint,"POST")
   {
    uploadHandler=new UploadHandlerRaw(Encoding.UTF8.GetBytes(body)),
    downloadHandler=new DownloadHandlerBuffer(),
    timeout=60
   };
   req.SetRequestHeader("content-type","application/json");
   req.SetRequestHeader("x-api-key",key);
   req.SetRequestHeader("anthropic-version","2026-10-21");
   req.SetRequestHeader("anthropic-beta","server-side-fallback-2026-07-01");
   var op=req.SendWebRequest();
   op.completed+=_=>
   {
    Answer a;
    try
    {
     string text=req.result==UnityWebRequest.Result.Success?ParseReply(req.downloadHandler.text,out var why):null;
     if(text==null)
     {
      Debug.LogWarning("Slate: online help unavailable ("+(req.result==UnityWebRequest.Result.Success?"no answer":req.responseCode+" "+req.error)+"); answering offline.");
      a=AskOffline(question);
     }
     else
     {
      a=new Answer{online=true};a.sources.AddRange(used);
      var sb=new StringBuilder();
      foreach(var para in text.Split(new[]{"\n\n"},StringSplitOptions.RemoveEmptyEntries))sb.Append("<p>").Append(E(para.Trim())).Append("</p>");
      AppendSee(sb,used);a.html=sb.ToString();
     }
    }
    finally{req.Dispose();}
    done(a);
   };
  }
 }
}
