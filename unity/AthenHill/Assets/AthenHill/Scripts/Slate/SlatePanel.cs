using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The Field Slate window (L, crafting depth 23 Nov 2026): a small browser on the Ward Archive. It takes the shared
 /// modal's place like the world map: an address bar with back, forward, home and search, the page on the left, and
 /// "Ask the Archivist" on the right. Pages are HTML files from Resources/Slate (generated from the game data by
 /// art/crafting_depth_20261123/wiki/build_wiki.py) drawn through SlateHtml into UI Toolkit. Styles: Resources/Slate/Slate.uss.
 public sealed class SlatePanel
 {
  public const string StylePath="Slate/Slate",ManifestPath="Slate/index",OnlinePref="slate.online";
  /// True while one of the Slate's text fields has the keyboard, so the session's letter keys (L, J, Tab) leave it alone.
  public static bool Typing {get;private set;}

  readonly VisualElement root,modal,modalScroll,panel,pageBody,answerBody;
  readonly ScrollView pageScroll,answerScroll;
  readonly TextField address,question;
  readonly Button back,forward,home,ask;
  readonly Toggle online;
  readonly Label status;
  readonly GameSession session;
  public SlateArchive Archive {get;}
  public SlateAssistant Assistant {get;}
  readonly List<string> history=new List<string>();
  int historyAt=-1;bool shown,asking;
  public string CurrentPath=>historyAt>=0&&historyAt<history.Count?history[historyAt]:"";
  public bool Shown=>shown;
  /// The last answer shown (QA, tests).
  public SlateAssistant.Answer LastAnswer {get;private set;}

  public SlatePanel(VisualElement root,GameSession session)
  {
   this.root=root;this.session=session;
   var style=Resources.Load<StyleSheet>(StylePath);
   if(style)root.styleSheets.Add(style);else Debug.LogWarning("Slate styles missing: Resources/"+StylePath+".uss");
   var manifest=Resources.Load<TextAsset>(ManifestPath);
   if(!manifest)Debug.LogWarning("Slate archive missing: Resources/"+ManifestPath+".json (run art/crafting_depth_20261123/wiki/build_wiki.py)");
   Archive=new SlateArchive(manifest?manifest.text:null,res=>{var t=string.IsNullOrEmpty(res)?null:Resources.Load<TextAsset>(res);return t?t.text:null;}){Gate=GateOpen};
   Assistant=new SlateAssistant(Archive,q=>LatticeRequirementAdvisor.Answer(q,session.Character,session.Shop,session.GetComponent<CraftingSession>()?.Model));

   modal=root.Q("modal");modalScroll=root.Q("modal-scroll");
   panel=new VisualElement{name="slate-panel"};panel.AddToClassList("slate-panel");panel.style.display=DisplayStyle.None;
   if(modalScroll!=null&&modalScroll.parent!=null)modalScroll.parent.Insert(modalScroll.parent.IndexOf(modalScroll)+1,panel);else modal?.Add(panel);

   var bar=new VisualElement{name="slate-bar"};bar.AddToClassList("slate-bar");panel.Add(bar);
   back=BarButton(bar,"‹","Back",()=>Step(-1));forward=BarButton(bar,"›","Forward",()=>Step(1));home=BarButton(bar,"⌂","Archive index",()=>Go(Archive.Home));
   address=new TextField{name="slate-address"};address.AddToClassList("slate-address");address.AddToClassList(HudWindowLayout.NoDragClass);
   address.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Submit(address.value);e.StopPropagation();}},TrickleDown.TrickleDown);
   Typed(address);bar.Add(address);
   BarButton(bar,"Go","Open the address, or search the archive",()=>Submit(address.value));

   var columns=new VisualElement();columns.AddToClassList("slate-columns");panel.Add(columns);
   pageScroll=new ScrollView(ScrollViewMode.Vertical){name="slate-page"};pageScroll.AddToClassList("slate-page");pageScroll.AddToClassList(HudWindowLayout.NoDragClass);columns.Add(pageScroll);
   pageBody=new VisualElement();pageBody.AddToClassList("slate-body");pageScroll.Add(pageBody);

   var side=new VisualElement{name="slate-ask"};side.AddToClassList("slate-ask");columns.Add(side);
   var heading=new Label("ASK THE ARCHIVIST");heading.AddToClassList("slate-side-heading");side.Add(heading);
   question=new TextField{name="slate-question",multiline=false};question.AddToClassList("slate-question");question.AddToClassList(HudWindowLayout.NoDragClass);
   question.textEdition.placeholder="What do I need for a bored barrel?";
   question.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Ask();e.StopPropagation();}},TrickleDown.TrickleDown);
   Typed(question);side.Add(question);
   var row=new VisualElement();row.AddToClassList("slate-ask-row");side.Add(row);
   ask=new Button(Ask){text="Ask"};ask.AddToClassList("slate-button");row.Add(ask);
   online=new Toggle("Online help"){value=PlayerPrefs.GetInt(OnlinePref,0)==1};online.AddToClassList("slate-online");
   online.RegisterValueChangedCallback(e=>{PlayerPrefs.SetInt(OnlinePref,e.newValue?1:0);});
   online.style.display=SlateAssistant.OnlineAvailable?DisplayStyle.Flex:DisplayStyle.None;row.Add(online);
   status=new Label("");status.AddToClassList("slate-status");side.Add(status);
   answerScroll=new ScrollView(ScrollViewMode.Vertical);answerScroll.AddToClassList("slate-answer");answerScroll.AddToClassList(HudWindowLayout.NoDragClass);side.Add(answerScroll);
   answerBody=new VisualElement();answerBody.AddToClassList("slate-body");answerScroll.Add(answerBody);
   panel.RegisterCallback<KeyDownEvent>(e=>{if(!e.altKey)return;if(e.keyCode==KeyCode.LeftArrow){Back();e.StopPropagation();}else if(e.keyCode==KeyCode.RightArrow){Forward();e.StopPropagation();}},TrickleDown.TrickleDown);
   Render(answerBody,"<p class=\"muted\">Ask in plain words. The Archivist answers from the pages you hold.</p>");
  }

  Button BarButton(VisualElement bar,string text,string tip,Action click)
  {
   var b=new Button(click){text=text,tooltip=tip};b.AddToClassList("slate-bar-button");bar.Add(b);return b;
  }
  static void Typed(TextField f)
  {
   f.RegisterCallback<FocusInEvent>(_=>Typing=true);
   f.RegisterCallback<FocusOutEvent>(_=>Typing=false);
  }

  /// The gates of the archive, read from the live game (CraftingModel.Knows, WorldMap.Discovered).
  bool GateOpen(string gate)
  {
   if(string.IsNullOrEmpty(gate))return true;
   if(!session)return false;
   int colon=gate.IndexOf(':');if(colon<=0||colon==gate.Length-1)return false;
   string kind=gate.Substring(0,colon),id=gate.Substring(colon+1);
   switch(kind)
   {
    case "recipe":{var craft=session.GetComponent<CraftingSession>();return craft?.Model?.Knows(id)==true;}
    case "place":return session.Map?.Discovered(id)==true;
    case "npc":return session.Spoken.Contains(id)||session.Device?.HasDiscovery(gate)==true;
    case "terminal":
    case "scan":
    case "signal":return session.Device?.HasDiscovery(gate)==true;
    default:return false;
   }
  }

  // ------------------------------------------------------------------ window
  public void Refresh()
  {
   bool open=session&&session.State==CityState.Slate;
   if(open!=shown)
   {
    shown=open;panel.style.display=open?DisplayStyle.Flex:DisplayStyle.None;modal?.EnableInClassList("slate-modal",open);
    if(!open)Typing=false;
   }
   if(!open)return;
   if(modalScroll!=null)modalScroll.style.display=DisplayStyle.None;
   SetText("modal-title","Field Slate");
   SetText("modal-subtitle","Ward Archive · schematics, parts and places");
   SetText("modal-footer-right","Enter · Open / search     Alt ← → · Back / forward     L / Esc · Close");
   back.SetEnabled(historyAt>0);forward.SetEnabled(historyAt<history.Count-1);
  }
  void SetText(string name,string text){var l=root.Q<Label>(name);if(l!=null)l.text=text;}

  public void Opened()
  {
   Archive.ClearCaches();
   if(historyAt<0)Go(Archive.Home);else Show(CurrentPath,false);
   online.style.display=SlateAssistant.OnlineAvailable?DisplayStyle.Flex:DisplayStyle.None;
   panel.schedule.Execute(()=>pageScroll.Focus());
  }

  /// Opens an archive address, or searches when the text is not an address.
  public void Submit(string text)
  {
   text=(text??"").Trim();if(text.Length==0)return;
   if(Archive.Find(text)!=null)Go(text);
   else Go("search?"+text);
  }
  public void Go(string address)
  {
   string path=address.StartsWith("search?")?address:SlateArchive.Normalise(address);
   if(historyAt<history.Count-1)history.RemoveRange(historyAt+1,history.Count-historyAt-1);
   history.Add(path);historyAt=history.Count-1;
   Show(path,true);Refresh();
  }
  void Step(int delta)
  {
   int at=historyAt+delta;if(at<0||at>=history.Count)return;
   historyAt=at;Show(history[at],true);Refresh();
  }
  public void Back()=>Step(-1);
  public void Forward()=>Step(1);

  void Show(string path,bool scrollTop)
  {
   string html;
   if(path.StartsWith("search?"))html=SearchPage(path.Substring(7));
   else
   {
    html=Archive.Html(path,out _);
    if(path==Archive.Home)
    {
     var records=new StringBuilder();
     foreach(var record in Archive.Pages.Where(p=>p.kind=="record"))
      records.Append("<li><a href=\"").Append(E(record.path)).Append("\">").Append(E(record.title)).Append("</a></li>");
     if(records.Length>0)html=html.Replace("<h2>Guides</h2>","<h2>Field records</h2><ul>"+records+"</ul><h2>Guides</h2>");
    }
   }
   address.SetValueWithoutNotify(path.StartsWith("search?")?path.Substring(7):SlateArchive.Address(path));
   Render(pageBody,html);
   if(scrollTop)pageScroll.scrollOffset=Vector2.zero;
  }

  string SearchPage(string query)
  {
   var hits=Archive.Search(query,20);
   var sb=new StringBuilder("<h1>Search: ").Append(E(query)).Append("</h1>");
   if(hits.Count==0)sb.Append("<p>No pages match. Try a part, a mod or a place.</p>");
   else
   {
    sb.Append("<ul class=\"results\">");
    foreach(var h in hits)sb.Append("<li><a href=\"").Append(E(h.page.path)).Append("\">").Append(E(h.page.title)).Append("</a> <span class=\"muted\">").Append(E(h.snippet)).Append("</span></li>");
    sb.Append("</ul>");
   }
   return sb.ToString();
  }
  static string E(string s)=>System.Net.WebUtility.HtmlEncode(s??"");

  // ------------------------------------------------------------------ assistant
  public void Ask()=>Ask(question.value);
  public void Ask(string q)
  {
   q=(q??"").Trim();if(q.Length==0||asking)return;
   bool useOnline=online.value&&SlateAssistant.OnlineAvailable;
   if(!useOnline){ShowAnswer(Assistant.AskOffline(q));return;}
   asking=true;ask.SetEnabled(false);status.text="Asking…";
   Assistant.AskOnline(q,a=>{asking=false;ask.SetEnabled(true);ShowAnswer(a);});
  }
  void ShowAnswer(SlateAssistant.Answer a)
  {
   LastAnswer=a;status.text=a.online?"Online · from the pages below":"Offline archive";
   Render(answerBody,a.html);answerScroll.scrollOffset=Vector2.zero;
  }

  // ------------------------------------------------------------------ rendering
  void Render(VisualElement target,string html)
  {
   target.Clear();
   var body=SlateHtml.Body(SlateHtml.Parse(html));
   foreach(var c in body.children)Block(target,c);
  }

  void Block(VisualElement parent,SlateNode n)
  {
   if(n.IsText){if(!string.IsNullOrWhiteSpace(n.text))parent.Add(Para(new[]{n},"slate-p"));return;}
   switch(n.tag)
   {
    case "title":case "head":return;
    case "h1":case "h2":case "h3":case "h4":parent.Add(Para(n.children,"slate-"+n.tag,n));return;
    case "p":case "figcaption":case "dt":case "dd":parent.Add(Para(n.children,"slate-p",n));return;
    case "pre":{var l=new Label(n.InnerText());l.AddToClassList("slate-pre");parent.Add(l);return;}
    case "hr":{var hr=new VisualElement();hr.AddToClassList("slate-hr");parent.Add(hr);return;}
    case "img":parent.Add(Image(n));return;
    case "ul":case "ol":
    {
     var list=Box(n,"slate-list");int i=0;
     foreach(var li in n.children.Where(c=>c.tag=="li"))
     {
      i++;var row=new VisualElement();row.AddToClassList("slate-li");
      var bullet=new Label(n.tag=="ol"?i+".":"•");bullet.AddToClassList("slate-bullet");row.Add(bullet);
      var content=new VisualElement();content.AddToClassList("slate-li-body");row.Add(content);
      var onlyLink=li.children.Where(c=>!(c.IsText&&string.IsNullOrWhiteSpace(c.text))).ToList();
      if(onlyLink.Count==1&&onlyLink[0].tag=="a")content.Add(LinkButton(onlyLink[0]));
      else if(li.children.Any(c=>IsBlock(c)))foreach(var c in li.children)Block(content,c);
      else content.Add(Para(li.children,"slate-p"));
      list.Add(row);
     }
     parent.Add(list);return;
    }
    case "table":
    {
     var table=Box(n,"slate-table");
     foreach(var tr in n.Descendants().Where(d=>d.tag=="tr"))
     {
      var row=new VisualElement();row.AddToClassList("slate-tr");
      foreach(var cell in tr.children.Where(c=>c.tag=="td"||c.tag=="th"))
      {
       var l=Para(cell.children,cell.tag=="th"?"slate-th":"slate-td");
       if(int.TryParse(cell.Attr("colspan"),out var span)&&span>1)l.style.flexGrow=span;
       row.Add(l);
      }
      table.Add(row);
     }
     parent.Add(table);return;
    }
    case "a":parent.Add(LinkButton(n));return;
    default:
     if(IsBlock(n)||n.children.Any(IsBlock))
     {
      var box=Box(n,"slate-box");foreach(var c in n.children)Block(box,c);parent.Add(box);
     }
     else parent.Add(Para(new[]{n},"slate-p"));
     return;
   }
  }
  static bool IsBlock(SlateNode n)=>!n.IsText&&(SlateHtml.IsBlock(n.tag)||n.tag=="img"||n.tag=="hr");

  static VisualElement Box(SlateNode n,string cls)
  {
   var v=new VisualElement();v.AddToClassList(cls);Classes(v,n);return v;
  }
  static void Classes(VisualElement v,SlateNode n)
  {
   if(n==null)return;
   foreach(var c in n.Attr("class").Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries))v.AddToClassList("slate-c-"+c);
  }

  Label Para(string rich,string cls,SlateNode n=null)
  {
   var l=new Label(rich){enableRichText=true};l.AddToClassList(cls);Classes(l,n);
   return l;
  }
  /// A paragraph: one rich-text label, or, when it holds links, a wrapping row of word labels and link buttons (the
  /// links can then be clicked and reached with Tab).
  VisualElement Para(IEnumerable<SlateNode> nodes,string cls,SlateNode n=null)
  {
   var runs=new List<Run>();Runs(nodes,"","",null,runs);
   if(!runs.Any(r=>r.href!=null))return Para(Rich(runs),cls,n);
   var row=new VisualElement();row.AddToClassList(cls);row.AddToClassList("slate-flow");Classes(row,n);
   foreach(var r in runs)
   {
    if(r.href!=null){var b=new Button(()=>Follow(r.href)){text=r.text.Trim()};b.AddToClassList("slate-link");b.AddToClassList("slate-link-inline");row.Add(b);continue;}
    foreach(var w in r.text.Split(new[]{' ','\n'},StringSplitOptions.RemoveEmptyEntries))
    {
     var l=new Label(r.open+"<noparse>"+w+"</noparse>"+r.close){enableRichText=true};l.AddToClassList("slate-word");row.Add(l);
    }
   }
   return row;
  }
  sealed class Run{public string text,open,close,href;}
  static void Runs(IEnumerable<SlateNode> nodes,string open,string close,string href,List<Run> runs)
  {
   foreach(var n in nodes)
   {
    if(n.IsText){runs.Add(new Run{text=n.text,open=open,close=close,href=href});continue;}
    switch(n.tag)
    {
     case "b":case "strong":Runs(n.children,open+"<b>","</b>"+close,href,runs);break;
     case "i":case "em":Runs(n.children,open+"<i>","</i>"+close,href,runs);break;
     case "code":Runs(n.children,open+"<color=#c9d6c8>","</color>"+close,href,runs);break;
     case "br":runs.Add(new Run{text="\n",open="",close="",href=href});break;
     case "a":Runs(n.children,open,close,n.Attr("href"),runs);break;
     case "span":
     {
      string cls=n.Attr("class"),c=cls.Contains("muted")?"#8f9a90":cls.Contains("value")?"#d39a4a":cls.Contains("good")?"#7fc79a":cls.Contains("bad")?"#c65c4f":null;
      if(c!=null)Runs(n.children,open+"<color="+c+">","</color>"+close,href,runs);else Runs(n.children,open,close,href,runs);
      break;
     }
     default:Runs(n.children,open,close,href,runs);if(SlateHtml.IsBlock(n.tag))runs.Add(new Run{text=" ",open="",close="",href=href});break;
    }
   }
  }
  static string Rich(List<Run> runs)
  {
   var sb=new StringBuilder();
   foreach(var r in runs)sb.Append(r.open).Append("<noparse>").Append(r.text.Replace("</noparse>","")).Append("</noparse>").Append(r.close);
   return sb.ToString().Trim();
  }

  Button LinkButton(SlateNode a)
  {
   string href=a.Attr("href");
   var b=new Button(()=>Follow(href)){text=a.InnerText()};b.AddToClassList("slate-link");Classes(b,a);
   return b;
  }

  VisualElement Image(SlateNode n)
  {
   var v=new VisualElement();v.AddToClassList("slate-img");Classes(v,n);
   string src=n.Attr("src");if(src.EndsWith(".png")||src.EndsWith(".jpg"))src=src.Substring(0,src.Length-4);
   var tex=string.IsNullOrEmpty(src)?null:Resources.Load<Texture2D>("Slate/"+src.TrimStart('/'));
   if(tex){v.style.backgroundImage=new StyleBackground(tex);v.style.height=Mathf.Min(320,tex.height);v.style.width=Mathf.Min(560,tex.width*Mathf.Min(320,tex.height)/(float)tex.height);}
   else v.style.display=DisplayStyle.None;
   if(!string.IsNullOrEmpty(n.Attr("alt")))v.tooltip=n.Attr("alt");
   return v;
  }

  public void Follow(string href)
  {
   if(string.IsNullOrEmpty(href))return;
   if(href.StartsWith("http://",StringComparison.OrdinalIgnoreCase)||href.StartsWith("https://",StringComparison.OrdinalIgnoreCase))
   {
    status.text="That address is outside the Ward Archive.";return;
   }
   if(href.StartsWith("#"))return;
   Go(href);
  }


 }
}
