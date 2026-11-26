using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The Field Slate window (L, crafting depth 23 Nov 2026): a small reader on the Ward Archive, drawn as the Anchor's
 /// Assistant since 25 Nov 2026 (apps boards, SPEC 3: art/ashfall_interface_20261124/boards/apps). It takes the shared
 /// modal's place like the world map: a bar with the history keys, home, the address (a caption path until it has
 /// focus) and Go; the page on the left; "Ask the Archivist" on the right. Pages are HTML files from Resources/Slate
 /// (generated from the game data by art/crafting_depth_20261123/wiki/build_wiki.py) drawn through SlateHtml into kit
 /// lettering. Styles: the applications section of Resources/Interface/Anchor.uss (Resources/Slate/Slate.uss still loads).
 public sealed class SlatePanel
 {
  public const string StylePath="Slate/Slate",ManifestPath="Slate/index",OnlinePref="slate.online";
  /// True while one of the Slate's text fields has the keyboard, so the session's letter keys (L, J, Tab) leave it alone.
  public static bool Typing {get;private set;}
  /// The index heading each kind of page is listed under (Resources/Slate/pages/index.html; "Field records" is added
  /// by Show), for the caption path and the search rows.
  public static string Section(string kind)=>kind switch{"recipe"=>"SCHEMATICS","item"=>"PARTS AND SALVAGE","place"=>"PLACES","guide"=>"GUIDES","record"=>"FIELD RECORDS",_=>(kind??"").ToUpperInvariant()};
  static string KindIcon(string kind)=>kind switch{"recipe"=>"craft","item"=>"materials","place"=>"map","guide"=>"info","record"=>"civilian",_=>"info"};

  readonly VisualElement root,modal,modalScroll,panel,pageBody,answerBody,path;
  readonly ScrollView pageScroll,answerScroll;
  readonly TextField address,question;
  readonly Button back,forward,home,ask,go;
  readonly AshfallIcon backLock,forwardLock;
  readonly Toggle online;
  readonly Label status;
  readonly GameSession session;
  public SlateArchive Archive {get;}
  public SlateAssistant Assistant {get;}
  readonly List<string> history=new List<string>();
  int historyAt=-1;bool shown,asking;
  public string CurrentPath=>historyAt>=0&&historyAt<history.Count?history[historyAt]:"";
  public bool Shown=>shown;
  /// The caption path shown in place of the address while the field does not have focus (QA, tests).
  public string PathCaption {get;private set;}="";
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

   // ---- the bar: [Alt] + [←] [→]   [home]   [search  WARD ARCHIVE › …]   [Go Enter]
   var bar=new VisualElement{name="slate-bar"};bar.AddToClassList("slate-bar");panel.Add(bar);
   var historyKeys=new VisualElement{name="slate-history",pickingMode=PickingMode.Ignore};historyKeys.AddToClassList("slate-history");bar.Add(historyKeys);
   AnchorAppKit.Key(historyKeys,"Alt");
   AnchorAppKit.Text(historyKeys,"+","count","white-dim","slate-history-plus");
   back=HistoryButton(historyKeys,"slate-back","←","Back · Alt ←",()=>Step(-1),out backLock);
   forward=HistoryButton(historyKeys,"slate-forward","→","Forward · Alt →",()=>Step(1),out forwardLock);
   home=new Button(()=>Go(Archive.Home)){name="slate-home",tooltip="Archive index"};home.AddToClassList("slate-bar-button");home.AddToClassList("slate-home");bar.Add(home);
   new AnchorAppFrame(home,"4 4 4 4","cyan-dim","bg-cell",1.5f);
   AnchorAppKit.Icon(home,"home","cyan","app-icon-18");
   address=new TextField{name="slate-address"};address.AddToClassList("slate-address");address.AddToClassList("app-field");address.AddToClassList(HudWindowLayout.NoDragClass);
   address.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Submit(address.value);e.StopPropagation();}},TrickleDown.TrickleDown);
   Typed(address);bar.Add(address);
   AnchorAppKit.Icon(address,"search","cyan").AddToClassList("app-field-icon");
   path=new VisualElement{name="slate-path",pickingMode=PickingMode.Ignore};path.AddToClassList("slate-path");address.Add(path);
   go=new Button(()=>Submit(address.value)){name="slate-go",tooltip="Open the address, or search the archive"};go.AddToClassList("slate-bar-button");go.AddToClassList("slate-go");go.AddToClassList("app-key-button");bar.Add(go);
   new AnchorAppFrame(go,"0 8 0 8","cyan","bg-raised",1.5f){HoverTone="cyan-bright"};
   AnchorAppKit.Text(go,"Go","body","white","app-button-text");AnchorAppKit.Key(go,"Enter");

   // ---- the page (left) and the Archivist (right)
   var columns=new VisualElement();columns.AddToClassList("slate-columns");panel.Add(columns);
   var pageFrame=new VisualElement{name="slate-page-frame"};pageFrame.AddToClassList("slate-page-frame");columns.Add(pageFrame);
   var pf=new CutFrame{Cuts="10 0 0 0",Tone="cyan-faint",Fill="bg-cell",LineWeight=1,pickingMode=PickingMode.Ignore};pf.AddToClassList("anchor-fill");pageFrame.Add(pf);
   pageScroll=AnchorAppKit.Scroll("slate-page","slate-page");pageFrame.Add(pageScroll);
   // The page is a reading surface, never a focus box (verify-3 item 10: no full-page white focus frame).
   pageScroll.focusable=false;pageScroll.tabIndex=-1;
   pageBody=new VisualElement();pageBody.AddToClassList("slate-body");pageScroll.Add(pageBody);

   var side=new VisualElement{name="slate-ask"};side.AddToClassList("slate-ask");columns.Add(side);
   AnchorAppKit.Head(side,"ASK THE ARCHIVIST","assistant").AddToClassList("slate-side-heading");
   question=new TextField{name="slate-question",multiline=false};question.AddToClassList("slate-question");question.AddToClassList("app-field");question.AddToClassList(HudWindowLayout.NoDragClass);
   question.textEdition.placeholder="What do I need for a bored barrel?";
   question.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.Return||e.keyCode==KeyCode.KeypadEnter){Ask();e.StopPropagation();}},TrickleDown.TrickleDown);
   Typed(question);side.Add(question);
   var row=new VisualElement();row.AddToClassList("slate-ask-row");side.Add(row);
   ask=new Button(Ask){name="slate-ask-button",tooltip="Ask the Archivist · Enter"};ask.AddToClassList("slate-button");ask.AddToClassList("app-key-button");row.Add(ask);
   new AnchorAppFrame(ask,"0 8 0 8","cyan","bg-raised",1.5f){HoverTone="cyan-bright"};
   AnchorAppKit.Text(ask,"Ask","body","white","app-button-text");AnchorAppKit.Key(ask,"Enter");
   online=new Toggle("Online help"){name="slate-online",value=PlayerPrefs.GetInt(OnlinePref,0)==1};online.AddToClassList("slate-online");
   online.RegisterValueChangedCallback(e=>{PlayerPrefs.SetInt(OnlinePref,e.newValue?1:0);});
   online.style.display=SlateAssistant.OnlineAvailable?DisplayStyle.Flex:DisplayStyle.None;row.Add(online);
   status=new Label(""){name="slate-status"};status.AddToClassList("slate-status");status.AddToClassList("af-caption");status.AddToClassList("af-tone-grey");row.Add(status);
   var answerFrame=new VisualElement{name="slate-answer-frame"};answerFrame.AddToClassList("slate-answer-frame");side.Add(answerFrame);
   answerScroll=AnchorAppKit.Scroll("slate-answer","slate-answer");answerFrame.Add(answerScroll);
   answerBody=new VisualElement();answerBody.AddToClassList("slate-body");answerScroll.Add(answerBody);
   void OnAltHistoryKey(KeyDownEvent e)
   {
    if(!shown||!e.altKey)return;
    if(e.keyCode==KeyCode.LeftArrow){Back();e.StopPropagation();}
    else if(e.keyCode==KeyCode.RightArrow){Forward();e.StopPropagation();}
   }
   void OnAltHistoryMove(NavigationMoveEvent e)
   {
    if(!shown||Typing)return;
    var k=UnityEngine.InputSystem.Keyboard.current;
    if(k!=null&&k.altKey.isPressed&&(e.direction==NavigationMoveEvent.Direction.Left||e.direction==NavigationMoveEvent.Direction.Right))
     UiNavigation.Consume(e,panel);
   }
   if(modal!=null)
   {
    modal.RegisterCallback<KeyDownEvent>(OnAltHistoryKey,TrickleDown.TrickleDown);
    modal.RegisterCallback<NavigationMoveEvent>(OnAltHistoryMove,TrickleDown.TrickleDown);
   }
   else
   {
    panel.RegisterCallback<KeyDownEvent>(OnAltHistoryKey,TrickleDown.TrickleDown);
    panel.RegisterCallback<NavigationMoveEvent>(OnAltHistoryMove,TrickleDown.TrickleDown);
   }
   Render(answerBody,"<p class=\"muted-answer\">Ask in plain words. The Archivist answers from the pages you hold.</p>");
  }

  Button HistoryButton(VisualElement host,string name,string glyph,string tip,Action click,out AshfallIcon lockMark)
  {
   var b=new Button(click){name=name,tooltip=tip};b.AddToClassList("slate-bar-button");b.AddToClassList("slate-history-button");host.Add(b);
   AnchorAppKit.Text(b,glyph,"label","white","slate-history-glyph");
   lockMark=AnchorAppKit.Icon(b,"lock","white-dim","app-icon-14");lockMark.AddToClassList("slate-history-lock");
   return b;
  }
  void Typed(TextField f)
  {
   f.RegisterCallback<FocusInEvent>(_=>{Typing=true;f.AddToClassList("app-editing");if(f==address)path.style.display=DisplayStyle.None;});
   f.RegisterCallback<FocusOutEvent>(_=>{Typing=false;f.RemoveFromClassList("app-editing");if(f==address)path.style.display=DisplayStyle.Flex;});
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
   bool b=historyAt>0,f=historyAt<history.Count-1;
   back.SetEnabled(b);forward.SetEnabled(f);
   backLock.style.display=b?DisplayStyle.None:DisplayStyle.Flex;forwardLock.style.display=f?DisplayStyle.None:DisplayStyle.Flex;
  }
  // The modal's labels are searched in the modal too: it lives in the Anchor workspace panel while the Slate is open.
  void SetText(string name,string text){var l=root.Q<Label>(name)??modal?.Q<Label>(name);if(l!=null)l.text=text;}

  public void Opened()
  {
   Archive.ClearCaches();
   if(historyAt<0)Go(Archive.Home);else Show(CurrentPath,false);
   online.style.display=SlateAssistant.OnlineAvailable?DisplayStyle.Flex:DisplayStyle.None;
   panel.schedule.Execute(()=>{if(shown&&!Typing)home.Focus();});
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
   string p=address.StartsWith("search?")?address:SlateArchive.Normalise(address);
   if(historyAt<history.Count-1)history.RemoveRange(historyAt+1,history.Count-historyAt-1);
   history.Add(p);historyAt=history.Count-1;
   Show(p,true);Refresh();
  }
  void Step(int delta)
  {
   int at=historyAt+delta;if(at<0||at>=history.Count)return;
   historyAt=at;Show(history[at],true);Refresh();
  }
  public void Back()=>Step(-1);
  public void Forward()=>Step(1);

  void Show(string p,bool scrollTop)
  {
   // a link or result row that had focus is about to be replaced: keep keyboard focus on a bar button (never a TextField)
   var focusedNow=panel.focusController?.focusedElement as VisualElement;
   if(focusedNow!=null&&pageBody.Contains(focusedNow))panel.schedule.Execute(()=>{if(shown&&!Typing&&(panel.focusController?.focusedElement==null||!panel.Contains(panel.focusController.focusedElement as VisualElement)))home.Focus();});
   if(p.StartsWith("search?"))
   {
    string query=p.Substring(7);
    SearchPage(query);
    SetPath(new[]{"WARD ARCHIVE","SEARCH: "+query.ToUpperInvariant()});
    address.SetValueWithoutNotify(query);
   }
   else
   {
    string html=Archive.Html(p,out var page);
    if(p==Archive.Home)
    {
     var records=new StringBuilder();
     foreach(var record in Archive.Pages.Where(x=>x.kind=="record"))
      records.Append("<li><a href=\"").Append(E(record.path)).Append("\">").Append(E(record.title)).Append("</a></li>");
     if(records.Length>0)html=html.Replace("<h2>Guides</h2>","<h2>Field records</h2><ul>"+records+"</ul><h2>Guides</h2>");
    }
    Render(pageBody,html);
    if(p==Archive.Home||page==null)SetPath(new[]{"WARD ARCHIVE"}.Concat(page==null&&p!=Archive.Home?new[]{"PAGE NOT FOUND"}:new string[0]).ToArray());
    else SetPath(new[]{"WARD ARCHIVE",Section(page.kind),(page.title??"").ToUpperInvariant()});
    address.SetValueWithoutNotify(SlateArchive.Address(p));
   }
   if(scrollTop)pageScroll.scrollOffset=Vector2.zero;
  }
  /// The address as a caption path while the field does not have focus: the parts grey, the last white, › cyan.
  void SetPath(string[] parts)
  {
   path.Clear();PathCaption=string.Join(" › ",parts);
   for(int i=0;i<parts.Length;i++)
   {
    bool last=i==parts.Length-1;
    var l=AnchorAppKit.Text(path,parts[i],"caption",last?"white":"grey","slate-path-part");
    if(last)l.AddToClassList("slate-path-last");
    if(!last)AnchorAppKit.Text(path,"›","caption","cyan","slate-path-sep");
   }
  }

  /// Search results as rows (SPEC 3.4): the row is the link; the page's kind as the index section's name; the snippet
  /// under the title; a sealed page with the lock and its hint in amber. The heading keeps the words the archive wrote
  /// ("Search: …", drawn in capitals).
  void SearchPage(string query)
  {
   var hits=Archive.Search(query,20);
   pageBody.Clear();
   pageBody.Add(Para("<uppercase><noparse>Search: "+query+"</noparse></uppercase>","slate-h1"));
   if(hits.Count==0)
   {
    var none=new VisualElement{pickingMode=PickingMode.Ignore};none.AddToClassList("slate-none");pageBody.Add(none);
    AnchorAppKit.Icon(none,"search","grey","app-icon-22");
    AnchorAppKit.Text(none,"No pages match. Try a part, a mod or a place.","body","white-dim","af-wrap","slate-none-text");
    return;
   }
   var list=new VisualElement{name="slate-results"};list.AddToClassList("slate-results");pageBody.Add(list);
   foreach(var h in hits)
   {
    string href=h.page.path;bool open=Archive.IsOpen(h.page);
    var b=new Button(()=>Follow(href)){name="slate-result-"+href,tooltip=h.page.title};b.AddToClassList("slate-link");b.AddToClassList("slate-result");b.EnableInClassList("sealed",!open);
    b.AddToClassList("slate-kind-"+h.page.kind);
    new AnchorAppFrame(b,"0 8 0 8","cyan-faint","bg-cell",1);
    AnchorAppKit.Icon(b,open?KindIcon(h.page.kind):"lock",open?"cyan":"amber","app-icon-18").AddToClassList("slate-result-icon");
    var col=new VisualElement{pickingMode=PickingMode.Ignore};col.AddToClassList("slate-result-copy");b.Add(col);
    var top=new VisualElement{pickingMode=PickingMode.Ignore};top.AddToClassList("slate-result-top");col.Add(top);
    AnchorAppKit.Text(top,h.page.title,"body",null,"slate-result-title","af-wrap");
    AnchorAppKit.Text(top,Section(h.page.kind),"caption","grey","slate-result-kind");
    AnchorAppKit.Text(col,h.snippet,"count",null,"slate-result-snippet","af-wrap");
    list.Add(b);
   }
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

  // ------------------------------------------------------------------ rendering: page HTML to kit lettering (SPEC 3.4)
  void Render(VisualElement target,string html)
  {
   target.Clear();
   var body=SlateHtml.Body(SlateHtml.Parse(html));
   foreach(var c in body.children)Block(target,c);
  }

  void Block(VisualElement parent,SlateNode n)
  {
   if(n.IsText){if(!string.IsNullOrWhiteSpace(n.text))parent.Add(Para(new[]{n},"slate-p"));return;}
   string cls=n.Attr("class");
   switch(n.tag)
   {
    case "title":case "head":return;
    case "h1":parent.Add(Para("<uppercase>"+Rich(Runs(n.children))+"</uppercase>","slate-h1",n));return;
    case "h2":
    {
     var h=AnchorAppKit.Head(null,n.InnerText().Trim().ToUpperInvariant());h.AddToClassList("slate-h2-head");
     h.Q<Label>().AddToClassList("slate-h2");
     parent.Add(h);return;
    }
    case "h3":case "h4":parent.Add(Para("<uppercase>"+Rich(Runs(n.children))+"</uppercase>","slate-"+n.tag,n));return;
    case "p":
    {
     if(cls.Contains("notice"))
     {
      var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("slate-notice");
      AnchorAppKit.Icon(row,"lock","amber","app-icon-18");row.Add(Para(n.children,"slate-p",n));parent.Add(row);return;
     }
     if(cls.Contains("see"))
     {
      // the Archivist's "See: a · b" line: a SEE head and one link row per page
      var head=AnchorAppKit.Head(null,"SEE");head.AddToClassList("slate-see-head");parent.Add(head);
      foreach(var a in n.Descendants().Where(d=>d.tag=="a"))parent.Add(LinkRow(a));
      return;
     }
     if(cls.Contains("muted")&&!cls.Contains("answer")){parent.Add(Para("<uppercase>"+Rich(Runs(n.children))+"</uppercase>","slate-p",n));return;}
     var kids=n.children.Where(c=>!(c.IsText&&string.IsNullOrWhiteSpace(c.text))).ToList();
     if(kids.Count==1&&kids[0].tag=="a"){parent.Add(LinkRow(kids[0]));return;}
     parent.Add(Para(n.children,"slate-p",n));return;
    }
    case "figcaption":case "dt":case "dd":parent.Add(Para(n.children,"slate-p",n));return;
    case "pre":{var l=new Label(n.InnerText());l.AddToClassList("slate-pre");l.AddToClassList("af-data");parent.Add(l);return;}
    case "hr":{var hr=new VisualElement();hr.AddToClassList("slate-hr");parent.Add(hr);return;}
    case "img":parent.Add(Image(n));return;
    case "ul":case "ol":
    {
     var list=Box(n,"slate-list");int i=0;
     foreach(var li in n.children.Where(c=>c.tag=="li"))
     {
      i++;
      var onlyLink=li.children.Where(c=>!(c.IsText&&string.IsNullOrWhiteSpace(c.text))).ToList();
      if(onlyLink.Count==1&&onlyLink[0].tag=="a"){list.Add(LinkRow(onlyLink[0]));continue;}
      var row=new VisualElement();row.AddToClassList("slate-li");
      var bullet=new Label(n.tag=="ol"?i+".":"•");bullet.AddToClassList("slate-bullet");bullet.AddToClassList("af-body");bullet.AddToClassList("af-tone-grey");row.Add(bullet);
      var content=new VisualElement();content.AddToClassList("slate-li-body");row.Add(content);
      if(li.children.Any(c=>IsBlock(c)))foreach(var c in li.children)Block(content,c);
      else content.Add(Para(li.children,"slate-p"));
      list.Add(row);
     }
     parent.Add(list);return;
    }
    case "table":
    {
     var table=Box(n,"slate-table");
     var rows=n.Descendants().Where(d=>d.tag=="tr").ToList();
     bool header=rows.Count>0&&rows[0].children.Where(c=>c.tag=="td"||c.tag=="th").All(c=>c.tag=="th");
     foreach(var tr in rows)
     {
      var row=new VisualElement();row.AddToClassList("slate-tr");
      int j=0;
      foreach(var cell in tr.children.Where(c=>c.tag=="td"||c.tag=="th"))
      {
       var l=cell.tag=="th"?Para("<uppercase>"+Rich(Runs(cell.children))+"</uppercase>","slate-th"):Para(cell.children,"slate-td");
       if(header){l.AddToClassList(j==0?"slate-col-a":j==1?"slate-col-b":"slate-col-c");}
       else if(cell.tag=="th")l.AddToClassList("slate-th-key");
       if(int.TryParse(cell.Attr("colspan"),out var span)&&span>1)l.style.flexGrow=span;
       row.Add(l);j++;
      }
      table.Add(row);
     }
     parent.Add(table);return;
    }
    case "a":parent.Add(LinkRow(n));return;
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
   var runs=Runs(nodes);
   if(!runs.Any(r=>r.href!=null))return Para(Rich(runs),cls,n);
   var row=new VisualElement();row.AddToClassList(cls);row.AddToClassList("slate-flow");Classes(row,n);
   foreach(var r in runs)
   {
    if(r.href!=null)
    {
     string href=r.href;
     var b=new Button(()=>Follow(href)){text=r.text.Trim()};b.AddToClassList("slate-link");b.AddToClassList("slate-link-inline");row.Add(b);continue;
    }
    foreach(var w in r.text.Split(new[]{' ','\n'},StringSplitOptions.RemoveEmptyEntries))
    {
     var l=new Label(r.open+"<noparse>"+w+"</noparse>"+r.close){enableRichText=true};l.AddToClassList("slate-word");row.Add(l);
    }
   }
   return row;
  }
  sealed class Run{public string text,open,close,href;}
  static List<Run> Runs(IEnumerable<SlateNode> nodes){var runs=new List<Run>();Runs(nodes,"","",null,runs);return runs;}
  // kit tones for inline text (SPEC 3.4): b white, span.value amber-text, span.muted grey, code in the number face
  const string White="#EEF2EC",AmberText="#F4CF8E",Grey="#A2B1B3",Good="#6CD9BF",Bad="#F2584C";
  static void Runs(IEnumerable<SlateNode> nodes,string open,string close,string href,List<Run> runs)
  {
   foreach(var n in nodes)
   {
    if(n.IsText){runs.Add(new Run{text=n.text,open=open,close=close,href=href});continue;}
    switch(n.tag)
    {
     case "b":case "strong":Runs(n.children,open+"<color="+White+"><b>","</b></color>"+close,href,runs);break;
     case "i":case "em":Runs(n.children,open+"<i>","</i>"+close,href,runs);break;
     case "code":Runs(n.children,open+"<color="+White+">","</color>"+close,href,runs);break;
     case "br":runs.Add(new Run{text="\n",open="",close="",href=href});break;
     case "a":Runs(n.children,open,close,n.Attr("href"),runs);break;
     case "span":
     {
      string cls=n.Attr("class"),c=cls.Contains("muted")?Grey:cls.Contains("value")?AmberText:cls.Contains("good")?Good:cls.Contains("bad")?Bad:null;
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

  /// A link standing on its own (a list item or a paragraph that is only a link, a SEE entry): "›" in cyan and the
  /// title; the whole row is the button (focus: the title brightens and the row takes the white outline).
  Button LinkRow(SlateNode a)
  {
   string href=a.Attr("href");
   var b=new Button(()=>Follow(href)){name="slate-link-"+href,tooltip=a.InnerText()};b.AddToClassList("slate-link");b.AddToClassList("slate-link-row");Classes(b,a);
   AnchorAppKit.Text(b,"›","body","cyan","slate-link-mark");
   AnchorAppKit.Text(b,a.InnerText(),"body",null,"slate-link-text","af-wrap");
   return b;
  }

  VisualElement Image(SlateNode n)
  {
   var v=new VisualElement();v.AddToClassList("slate-img");Classes(v,n);
   string src=n.Attr("src");if(src.EndsWith(".png")||src.EndsWith(".jpg"))src=src.Substring(0,src.Length-4);
   var tex=string.IsNullOrEmpty(src)?null:Resources.Load<Texture2D>("Slate/"+src.TrimStart('/'));
   if(tex){v.style.backgroundImage=new StyleBackground(tex);v.style.height=Mathf.Min(220,tex.height);v.style.width=Mathf.Min(380,tex.width*Mathf.Min(220,tex.height)/(float)tex.height);}
   else v.style.display=DisplayStyle.None;
   if(!string.IsNullOrEmpty(n.Attr("alt")))v.tooltip=n.Attr("alt");
   return v;
  }

  public void Follow(string href)
  {
   if(string.IsNullOrEmpty(href))return;
   if(href.StartsWith("http://",StringComparison.OrdinalIgnoreCase)||href.StartsWith("https://",StringComparison.OrdinalIgnoreCase))
   {
    status.text="That address is outside the Ward Archive.";status.AddToClassList("refused");
    if(session)session.Cue(CitySoundCue.Unavailable);
    return;
   }
   status.RemoveFromClassList("refused");
   if(href.StartsWith("#"))return;
   Go(href);
  }
 }
}
