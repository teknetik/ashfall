using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;
namespace AthenHill
{
 /// The journal window (J, 5 Oct 2026), drawn as an Anchor application since 25 Nov 2026 (apps boards, SPEC 2:
 /// art/ashfall_interface_20261124/boards/apps). MISSIONS: active and completed missions in a list on the left; the
 /// selected one's giver, area, briefing, objective checklist, current instruction and reward on the right, with Track.
 /// WARD NOTES: the freight sketch and evidence, then the city notes. Up/Down move through the missions, T tracks the
 /// selected one. Styles: the applications section at the end of Resources/Interface/Anchor.uss.
 public sealed class JournalPanel
 {
  readonly VisualElement panel,missionsPage,steps,statusChip,rewardRow,sketchPlate,stampAnswerRow,wardNotesHead;
  readonly ScrollView list,detail,notesPage;
  readonly Button tabMissions,tabNotes,track,stampQuestion;
  readonly Label stampAnswer,title,meta,status,summary,now,reward,notesText,wardNotesText,empty,trackLabel;
  readonly AshfallIcon statusIcon,trackIcon;
  readonly KeyCap trackKey;
  readonly FreightSketch sketch;
  readonly AnchorAppFrame tabMissionsFrame,tabNotesFrame,trackFrame;
  readonly List<VisualElement> detailParts=new List<VisualElement>();
  readonly Dictionary<string,AnchorAppFrame> rowFrames=new Dictionary<string,AnchorAppFrame>();
  readonly GameSession session;
  readonly QuestJournal journal;
  string selected,signature,shownDetail;bool notes;
  public string Selected=>selected;
  public bool NotesShown=>notes;
  /// Whether T can currently track the selected mission (active and not already pinned).
  public bool CanTrackSelected
  {
   get
   {
    if(notes||journal==null||selected==null)return false;
    var m=journal.Find(selected);
    bool pinned=m!=null&&journal.TrackedId==m.id&&journal.TrackedChosen;
    return m!=null&&m.Active&&!pinned;
   }
  }
  /// Change token for LatticeShell footer hints (omits T Track on pinned/completed/Ward notes per verify-3 #3).
  public string FooterHintKey=>(notes?"notes":"m:"+(selected??"")+":"+(CanTrackSelected?"1":"0"));
  /// Contextual footer hints for the current Journal tab and mission state (boards/RULES.md 1.1, 1.3, 3; apps SPEC 2.1).
  public List<AnchorHint> Hints()
  {
   var list=new List<AnchorHint>();
   if(notes)list.Add(AnchorHint.Mouse("mouse-wheel","Scroll",AnchorHintClass.ScreenKey));
   else
   {
    list.Add(AnchorHint.Keys("Mission",AnchorHintClass.Nav,"↑","↓"));
    if(CanTrackSelected)list.Add(AnchorHint.Keys("Track",AnchorHintClass.ScreenKey,"T"));
   }
   return list;
  }
  public JournalPanel(VisualElement panel,GameSession session,QuestJournal journal)
  {
   this.panel=panel;this.session=session;this.journal=journal;
   if(panel==null)return;
   panel.userData=this;
   panel.AddToClassList("anchor-journal");
   var tabs=new VisualElement{name="journal-tabs"};tabs.AddToClassList("journal-tabs");panel.Add(tabs);
   tabMissions=Tab(tabs,"journal-tab-missions","MISSIONS",()=>ShowNotes(false),out tabMissionsFrame);
   tabNotes=Tab(tabs,"journal-tab-notes","WARD NOTES",()=>ShowNotes(true),out tabNotesFrame);

   // ---- missions: the list (a scroll of its own) and the selected mission (another)
   missionsPage=new VisualElement{name="journal-missions"};missionsPage.AddToClassList("journal-columns");panel.Add(missionsPage);
   list=AnchorAppKit.Scroll("journal-list","journal-list");missionsPage.Add(list);
   detail=AnchorAppKit.Scroll("journal-detail","journal-detail");missionsPage.Add(detail);
   var head=new VisualElement{pickingMode=PickingMode.Ignore};head.AddToClassList("journal-head");detail.Add(head);
   title=Text(head,"journal-title","journal-title");title.AddToClassList("af-heading");title.AddToClassList("af-glow-white");title.AddToClassList("af-wrap");
   statusChip=new VisualElement{name="journal-status-chip",pickingMode=PickingMode.Ignore};statusChip.AddToClassList("journal-status-chip");head.Add(statusChip);
   statusIcon=AnchorAppKit.Icon(statusChip,"objective","amber","app-icon-14");
   status=Text(statusChip,"journal-status","journal-status");status.AddToClassList("af-caption");
   meta=Text(detail,"journal-meta","journal-meta");meta.AddToClassList("af-caption");meta.AddToClassList("af-wrap");
   var briefHead=AnchorAppKit.Head(detail,"BRIEFING");
   summary=Text(detail,"journal-summary","journal-summary");summary.AddToClassList("af-body");summary.AddToClassList("af-wrap");
   var objectivesHead=AnchorAppKit.Head(detail,"OBJECTIVES");
   steps=new VisualElement{name="journal-steps",pickingMode=PickingMode.Ignore};steps.AddToClassList("journal-steps");detail.Add(steps);
   var nowHead=AnchorAppKit.Head(detail,"NOW","waypoint","amber");
   now=Text(detail,"journal-now","journal-now");now.AddToClassList("af-body");now.AddToClassList("af-wrap");now.enableRichText=true;
   var rewardHead=AnchorAppKit.Head(detail,"REWARD");
   rewardRow=new VisualElement{pickingMode=PickingMode.Ignore};rewardRow.AddToClassList("journal-reward-row");detail.Add(rewardRow);
   AnchorAppKit.Icon(rewardRow,"credits","amber");
   reward=Text(rewardRow,"journal-reward","journal-reward");reward.AddToClassList("af-body");reward.AddToClassList("af-wrap");reward.AddToClassList("af-tone-amber-text");
   track=new Button(Track){name="journal-track"};track.AddToClassList("journal-track");track.AddToClassList("app-key-button");detail.Add(track);
   trackFrame=new AnchorAppFrame(track,"0 10 0 10","cyan","bg-raised",1.5f){HoverTone="cyan-bright"};
   trackIcon=AnchorAppKit.Icon(track,"objective","amber");
   trackLabel=AnchorAppKit.Text(track,"","body","white","journal-track-text");
   trackKey=AnchorAppKit.Key(track,"T");
   empty=Text(detail,"journal-empty","journal-empty");empty.AddToClassList("af-body");empty.AddToClassList("af-wrap");empty.AddToClassList("af-tone-white-dim");
   empty.text="No missions yet. Linn is waiting on the hill.";
   detailParts.AddRange(new VisualElement[]{statusChip,meta,briefHead,summary,objectivesHead,steps,track});
   nowHead.AddToClassList("journal-now-head");rewardHead.AddToClassList("journal-reward-head");
   this.nowHead=nowHead;this.rewardHead=rewardHead;this.briefHead=briefHead;

   // ---- Ward notes: the sketch, the stamp question and its answer (left); the evidence and the city notes (right)
   notesPage=AnchorAppKit.Scroll("journal-notes","journal-notes");panel.Add(notesPage);
   var notesRow=new VisualElement{pickingMode=PickingMode.Ignore};notesRow.AddToClassList("journal-notes-row");notesPage.Add(notesRow);
   var left=new VisualElement{pickingMode=PickingMode.Ignore};left.AddToClassList("journal-notes-left");notesRow.Add(left);
   sketchPlate=new VisualElement{pickingMode=PickingMode.Ignore};sketchPlate.AddToClassList("journal-sketch-plate");left.Add(sketchPlate);
   var sketchFrame=new CutFrame{Cuts="10 0 10 0",Tone="amber-dim",Fill="#1E180E8C",LineWeight=1,pickingMode=PickingMode.Ignore};sketchFrame.AddToClassList("anchor-fill");sketchPlate.Add(sketchFrame);
   sketch=new FreightSketch();sketchPlate.Add(sketch);
   foreach(var l in sketch.Query<Label>().ToList()){l.text=(l.text??"").ToUpperInvariant();l.AddToClassList("af-caption");l.AddToClassList("af-tone-amber-text");}
   stampQuestion=new Button(()=>{stampAnswer.text=FreightFieldNotes.StampAnswer(session.Flags);stampAnswer.style.display=DisplayStyle.Flex;stampAnswerRow.style.display=DisplayStyle.Flex;}){name="journal-freight-stamp"};
   stampQuestion.AddToClassList("journal-stamp");stampQuestion.AddToClassList("app-key-button");
   new AnchorAppFrame(stampQuestion,"0 10 0 10","cyan","bg-raised",1.5f){HoverTone="cyan-bright"};
   AnchorAppKit.Icon(stampQuestion,"scan","cyan","app-icon-18");
   AnchorAppKit.Text(stampQuestion,"Lattice · Where have I seen this stamp?","body","white","journal-stamp-text","af-wrap");
   left.Add(stampQuestion);
   stampAnswerRow=new VisualElement{pickingMode=PickingMode.Ignore};stampAnswerRow.AddToClassList("journal-answer-row");left.Add(stampAnswerRow);
   AnchorAppKit.Icon(stampAnswerRow,"link","cyan");
   stampAnswer=Text(stampAnswerRow,"journal-freight-answer","body-copy");stampAnswer.AddToClassList("af-body");stampAnswer.AddToClassList("af-wrap");stampAnswer.AddToClassList("af-tone-cyan-bright");
   var right=new VisualElement{pickingMode=PickingMode.Ignore};right.AddToClassList("journal-notes-right");notesRow.Add(right);
   // journal-notes-text keeps every evidence entry (source, then finding) in one label: tools read it whole
   notesText=Text(right,"journal-notes-text","body-copy");notesText.AddToClassList("af-body");notesText.AddToClassList("af-wrap");notesText.enableRichText=true;
   wardNotesHead=AnchorAppKit.Head(right,"WARD NOTES");
   wardNotesText=AnchorAppKit.Text(right,"","body","white-dim","journal-ward-notes","af-wrap");wardNotesText.name="journal-ward-notes";
   panel.RegisterCallback<KeyDownEvent>(e=>{if(e.keyCode==KeyCode.T&&!notes){Track();e.StopPropagation();}},TrickleDown.TrickleDown);
   panel.RegisterCallback<NavigationMoveEvent>(Navigate,TrickleDown.TrickleDown);
   // The journal sits in the modal's scroll view: it takes exactly that view's height, so the list, the detail and the
   // notes scroll themselves (with the RULES 4 track) and the modal's own scroll never moves the tabs out of sight.
   host=panel.GetFirstAncestorOfType<ScrollView>();
   if(host!=null)host.contentViewport.RegisterCallback<GeometryChangedEvent>(_=>FitToViewport());
   panel.RegisterCallback<AttachToPanelEvent>(_=>panel.schedule.Execute(FitToViewport));
  }
  readonly ScrollView host;
  /// The panel's height from the host scroll view's viewport (0 or unknown: left to the layout).
  void FitToViewport()
  {
   if(host==null||panel==null)return;
   float h=host.contentViewport.layout.height;
   if(float.IsNaN(h)||h<=1)return;
   if(panel.style.height.keyword!=StyleKeyword.Undefined||Mathf.Abs(panel.style.height.value.value-h)>.5f)panel.style.height=h;
  }
  readonly VisualElement nowHead,rewardHead,briefHead;

  Button Tab(VisualElement tabs,string name,string text,System.Action click,out AnchorAppFrame frame)
  {
   var b=new Button(click){name=name};b.AddToClassList("journal-tab");tabs.Add(b);
   frame=new AnchorAppFrame(b,"6 6 0 0","cyan-faint","#00000000",1.5f);
   AnchorAppKit.Text(b,text,"caption",null,"journal-tab-text");
   return b;
  }
  void Navigate(NavigationMoveEvent e)
  {
   if(panel==null||!UiNavigation.IsArrow(e.direction))return;
   var focused=panel.focusController?.focusedElement as VisualElement;
   if(focused==null||!panel.Contains(focused))return;
   var dir=e.direction;
   if(focused==tabMissions||focused==tabNotes)
   {
    if(dir==NavigationMoveEvent.Direction.Right&&focused==tabMissions){tabNotes.Focus();UiNavigation.Consume(e,panel);return;}
    if(dir==NavigationMoveEvent.Direction.Left&&focused==tabNotes){tabMissions.Focus();UiNavigation.Consume(e,panel);return;}
    if(dir==NavigationMoveEvent.Direction.Down&&!notes){FocusSelected();UiNavigation.Consume(e,panel);return;}
    return;
   }
   if(notes)return;
   var rows=list.Query<Button>(className:"journal-mission").ToList();
   int idx=rows.IndexOf(focused as Button);
   if(idx>=0)
   {
    if(dir==NavigationMoveEvent.Direction.Up)
    {
     if(idx==0)tabMissions.Focus();else rows[idx-1].Focus();
     UiNavigation.Consume(e,panel);return;
    }
    if(dir==NavigationMoveEvent.Direction.Down)
    {
     int next=UiNavigation.ListStep(idx,rows.Count,1);
     rows[next].Focus();
     UiNavigation.Consume(e,panel);return;
    }
    if(dir==NavigationMoveEvent.Direction.Right&&track.style.display!=DisplayStyle.None&&track.enabledInHierarchy)
    {
     track.Focus();UiNavigation.Consume(e,panel);return;
    }
   }
   if(focused==track&&dir==NavigationMoveEvent.Direction.Left){FocusSelected();UiNavigation.Consume(e,panel);}
  }
  static Label Text(VisualElement parent,string name,string cls){var l=new Label{name=name};l.AddToClassList(cls);parent.Add(l);return l;}
  /// The journal opened: the tracked mission is selected and focused.
  public void Opened()
  {
   notes=false;signature=null;shownDetail=null;
   var tracked=journal?journal.Tracked:null;
   selected=tracked?.id??journal?.Missions.FirstOrDefault(m=>m.Active)?.id??journal?.Missions.FirstOrDefault()?.id;
   Refresh();
   if(list!=null)list.scrollOffset=Vector2.zero;
   panel?.schedule.Execute(FocusSelected);
  }
  void FocusSelected(){var b=list.Q<Button>("journal-mission-"+selected);if(b!=null)b.Focus();else (notes?tabNotes:tabMissions).Focus();}
  public void ShowNotes(bool show){notes=show;Refresh();panel.schedule.Execute(()=>{if(notes)tabNotes.Focus();else FocusSelected();});}
  public void Select(string id){if(journal?.Find(id)==null)return;selected=id;Refresh();}
  /// T or the Track button. A mission already pinned, or complete, cannot be tracked (RULES 3: the control is
  /// unavailable, so a press is refused with the amber outline and the unavailable cue; nothing changes).
  public void Track()
  {
   if(journal==null||selected==null)return;
   var m=journal.Find(selected);
   bool pinned=m!=null&&journal.TrackedId==m.id&&journal.TrackedChosen;
   if(m==null||!m.Active||pinned){if(m!=null){trackFrame?.Refuse();if(session)session.Cue(CitySoundCue.Unavailable);}return;}
   if(journal.Track(selected))Refresh();
  }
  public void Refresh()
  {
   if(panel==null||journal==null)return;
   tabMissions.EnableInClassList("active-tab",!notes);tabNotes.EnableInClassList("active-tab",notes);
   tabMissionsFrame.Selected=!notes;tabNotesFrame.Selected=notes;
   missionsPage.style.display=notes?DisplayStyle.None:DisplayStyle.Flex;notesPage.style.display=notes?DisplayStyle.Flex:DisplayStyle.None;
   if(notes)
   {
    string wardNotes=session?.catalog!=null&&!string.IsNullOrWhiteSpace(session.catalog.notes)?session.catalog.notes:"No Ward notes recorded yet.";
    string evidence=FreightFieldNotes.Entries(session?.Flags);
    if(string.IsNullOrEmpty(evidence))
    {
     // No freight evidence yet: catalog Ward notes live under journal-notes-text so native checks
     // (check_showcase_gate_names.py, tests-contract 6.10) always read them from that contracted id.
     notesText.text=wardNotes;
     notesText.AddToClassList("journal-ward-notes");
     notesText.style.display=DisplayStyle.Flex;
     wardNotesHead.style.display=DisplayStyle.Flex;
     wardNotesText.text="";
     wardNotesText.style.display=DisplayStyle.None;
     if(wardNotesHead.parent==notesText.parent&&wardNotesHead.parent.IndexOf(wardNotesHead)>wardNotesHead.parent.IndexOf(notesText))
      wardNotesHead.PlaceBehind(notesText);
    }
    else
    {
     notesText.text=EvidenceText(evidence);
     notesText.RemoveFromClassList("journal-ward-notes");
     notesText.style.display=DisplayStyle.Flex;
     wardNotesHead.style.display=DisplayStyle.Flex;
     wardNotesText.text=wardNotes;
     wardNotesText.style.display=DisplayStyle.Flex;
     if(wardNotesHead.parent==notesText.parent&&wardNotesHead.parent.IndexOf(wardNotesHead)<wardNotesHead.parent.IndexOf(notesText))
      wardNotesHead.PlaceInFront(notesText);
    }
    bool sketchShown=session&&session.HasFlag(FreightInvestigation.Notebook);
    sketch.style.display=sketchShown?DisplayStyle.Flex:DisplayStyle.None;sketchPlate.style.display=sketch.style.display;
    bool knowsStamp=session&&session.HasFlag(FreightInvestigation.Sketch);
    stampQuestion.style.display=knowsStamp?DisplayStyle.Flex:DisplayStyle.None;
    if(!string.IsNullOrEmpty(stampAnswer.text))stampAnswer.text=FreightFieldNotes.StampAnswer(session?.Flags);
    stampAnswer.style.display=knowsStamp&&!string.IsNullOrEmpty(stampAnswer.text)?DisplayStyle.Flex:DisplayStyle.None;
    stampAnswerRow.style.display=stampAnswer.style.display;
    return;
   }
   var missions=journal.Missions;
   if(selected==null||journal.Find(selected)==null)selected=missions.FirstOrDefault(m=>m.Active)?.id??missions.FirstOrDefault()?.id;
   string sig=string.Join(";",missions.Select(m=>m.id+":"+m.status+":"+m.title))+"|"+journal.TrackedId;
   if(sig!=signature)
   {
    signature=sig;var focused=panel.focusController?.focusedElement as VisualElement;bool listFocused=focused!=null&&list.Contains(focused);
    list.Clear();rowFrames.Clear();
    void Section(string heading,IEnumerable<Mission> items,bool later)
    {
     var group=items.ToList();if(group.Count==0)return;
     var h=AnchorAppKit.Head(list,heading);h.AddToClassList("journal-group");if(later)h.AddToClassList("journal-group-later");
     foreach(var m in group)list.Add(Row(m));
    }
    var active=missions.Where(m=>m.Active).ToList();
    Section("ACTIVE",active,false);
    Section("COMPLETED",missions.Where(m=>!m.Active),active.Count>0);
    if(listFocused)panel.schedule.Execute(FocusSelected);
   }
   MarkSelected(selected);
   Detail(journal.Find(selected));
  }
  void MarkSelected(string id)
  {
   foreach(var b in list.Query<Button>(className:"journal-mission").ToList())
   {
    bool on=b.name=="journal-mission-"+id;
    b.EnableInClassList("selected",on);
    if(rowFrames.TryGetValue(b.name,out var f))f.Selected=on;
   }
  }
  Button Row(Mission m)
  {
   string id=m.id;bool tracked=journal.TrackedId==id;
   var b=new Button(()=>Select(id)){name="journal-mission-"+id,tooltip=tracked?"Tracked":null};b.AddToClassList("journal-mission");
   b.EnableInClassList("complete",!m.Active);b.EnableInClassList("tracked",tracked);
   rowFrames[b.name]=new AnchorAppFrame(b,"0 8 0 8","cyan-faint","bg-cell",1){FillOnFocus=false};
   AnchorAppKit.Icon(b,!m.Active?"check":tracked?"objective":"waypoint",!m.Active?"mint":tracked?"amber":"cyan","app-icon-18").AddToClassList("journal-mission-marker");
   var copy=new VisualElement{pickingMode=PickingMode.Ignore};copy.AddToClassList("journal-mission-copy");b.Add(copy);
   var t=new Label(m.title){pickingMode=PickingMode.Ignore};t.AddToClassList("journal-mission-title");copy.Add(t);
   var a=new Label((m.giver??"").ToUpperInvariant()){pickingMode=PickingMode.Ignore};a.AddToClassList("journal-mission-area");copy.Add(a);
   b.RegisterCallback<FocusInEvent>(_=>{if(selected!=id){selected=id;MarkSelected(id);Detail(journal.Find(id));}});
   // double-click tracks
   b.RegisterCallback<ClickEvent>(e=>{if(e.clickCount==2){selected=id;Track();}});
   return b;
  }
  /// The freight evidence as one rich-text label: each source in the caption's amber over its finding.
  static string EvidenceText(string entries)
  {
   if(string.IsNullOrEmpty(entries))return "";
   var sb=new StringBuilder();
   foreach(var block in entries.Split(new[]{"\n\n"},System.StringSplitOptions.RemoveEmptyEntries))
   {
    int nl=block.IndexOf('\n');
    string source=nl<0?block:block.Substring(0,nl),finding=nl<0?"":block.Substring(nl+1);
    if(sb.Length>0)sb.Append("\n\n");
    sb.Append("<color=#F4CF8E><size=78%><uppercase><noparse>").Append(source).Append("</noparse></uppercase></size></color>\n<noparse>").Append(finding).Append("</noparse>");
   }
   return sb.ToString();
  }
  void Detail(Mission m)
  {
   bool any=m!=null;
   title.style.display=any?DisplayStyle.Flex:DisplayStyle.None;
   foreach(var e in detailParts)e.style.display=any?DisplayStyle.Flex:DisplayStyle.None;
   empty.style.display=any?DisplayStyle.None:DisplayStyle.Flex;
   if(!any){nowHead.style.display=now.style.display=rewardHead.style.display=rewardRow.style.display=DisplayStyle.None;return;}
   if(shownDetail!=m.id){shownDetail=m.id;detail.scrollOffset=Vector2.zero;}
   title.text=(m.title??"").ToUpperInvariant();
   meta.text=$"{m.giver} · {m.area}".ToUpperInvariant();
   bool tracked=journal.TrackedId==m.id;
   status.text=!m.Active?"COMPLETE":tracked?"TRACKED":"ACTIVE";
   status.EnableInClassList("complete",!m.Active);status.EnableInClassList("tracked",tracked);
   statusChip.EnableInClassList("complete",!m.Active);statusChip.EnableInClassList("tracked",tracked&&m.Active);
   statusIcon.Icon=!m.Active?"check":tracked?"objective":"waypoint";
   statusIcon.Tone=!m.Active?"mint":tracked?"amber":"cyan";
   summary.text=m.summary;
   steps.Clear();
   foreach(var s in m.steps)
   {
    var row=new VisualElement{pickingMode=PickingMode.Ignore};row.AddToClassList("journal-step");row.EnableInClassList("done",s.done);row.EnableInClassList("current",s.current);
    var mark=AnchorAppKit.Icon(row,s.done?"checkbox-done":s.current?"objective":"checkbox-empty",s.done?"mint":s.current?"amber":"grey","app-icon-18");mark.AddToClassList("journal-step-mark");
    var l=new Label(s.text){pickingMode=PickingMode.Ignore};l.AddToClassList("journal-step-text");row.Add(l);
    steps.Add(row);
   }
   bool showNow=m.Active&&!string.IsNullOrEmpty(m.objective);
   string where="";
   if(showNow&&m.target&&session!=null&&session.player)
    where=$"\n<color=#F4CF8E><noparse>{(m.targetLabel??"Marker").ToUpperInvariant()} · {Mathf.RoundToInt(Vector3.Distance(m.target.position,session.player.transform.position))} m · on your compass{(tracked?"":" once tracked")}</noparse></color>";
   now.text=showNow?"<noparse>"+m.objective+"</noparse>"+where:"";
   now.style.display=nowHead.style.display=showNow?DisplayStyle.Flex:DisplayStyle.None;
   reward.text=m.reward??"";
   rewardRow.style.display=rewardHead.style.display=string.IsNullOrEmpty(m.reward)?DisplayStyle.None:DisplayStyle.Flex;
   track.style.display=m.Active?DisplayStyle.Flex:DisplayStyle.None;
   // an automatically tracked mission can be pinned (it then stays tracked until it is done)
   bool pinned=tracked&&journal.TrackedChosen;
   trackLabel.text=pinned?"Tracking this mission":tracked?"Keep tracking this mission":"Track this mission";
   track.tooltip=pinned?"Pinned: it stays tracked until it is done":trackLabel.text+" · T";
   trackIcon.Icon=pinned?"pin":"objective";trackIcon.Tone=pinned?"white-dim":"amber";
   trackKey.style.display=pinned?DisplayStyle.None:DisplayStyle.Flex;
   track.SetEnabled(!pinned);
  }
 }

 /// Shared parts for the Anchor's Map, Journal and Assistant (apps boards, 25 Nov 2026): kit lettering, section heads,
 /// key caps, scroll views with the RULES 4 track, and cut frames whose outline follows idle, hover, selection and
 /// focus (boards/RULES.md 2.3). Sizes and colours are in the applications section of Resources/Interface/Anchor.uss.
 public static class AnchorAppKit
 {
  public static Label Text(VisualElement parent,string text,string step,string tone=null,params string[] classes)
  {
   var l=new Label(text??""){pickingMode=PickingMode.Ignore};
   l.AddToClassList("af-"+step);
   if(!string.IsNullOrEmpty(tone))l.AddToClassList("af-tone-"+tone);
   if(classes!=null)foreach(var c in classes)if(!string.IsNullOrEmpty(c))l.AddToClassList(c);
   parent?.Add(l);return l;
  }
  /// A kit icon; size by class (app-icon-14, -16, -18, -20, -22).
  public static AshfallIcon Icon(VisualElement parent,string name,string tone,string cls="app-icon-16")
  {
   var i=new AshfallIcon(name){Tone=tone,pickingMode=PickingMode.Ignore};
   i.AddToClassList("app-icon");i.AddToClassList(cls);
   parent?.Add(i);return i;
  }
  /// A section head: a 16 icon, the caption in cyan, a cyan-faint rule under it (22 units; 27 with Larger Text).
  public static VisualElement Head(VisualElement parent,string text,string icon=null,string iconTone="cyan")
  {
   var h=new VisualElement{pickingMode=PickingMode.Ignore};h.AddToClassList("app-head");
   if(icon!=null)Icon(h,icon,iconTone);
   Text(h,text,"caption","cyan","app-head-text");
   parent?.Add(h);return h;
  }
  /// A key cap (RULES 1.1: caption-step glyph in white, white-dim outline).
  public static KeyCap Key(VisualElement parent,string key)
  {
   var k=new KeyCap(key){Tone="white-dim",pickingMode=PickingMode.Ignore};k.AddToClassList("app-key");
   parent?.Add(k);return k;
  }
  /// A vertical scroll view with the RULES 4 track (styled under .app-scroll), nothing sideways.
  public static ScrollView Scroll(string name,string cls)
  {
   var s=new ScrollView(ScrollViewMode.Vertical){name=name};
   s.AddToClassList(cls);s.AddToClassList("app-scroll");s.AddToClassList(HudWindowLayout.NoDragClass);
   s.horizontalScrollerVisibility=ScrollerVisibility.Hidden;
   s.verticalScrollerVisibility=ScrollerVisibility.Auto;
   UiNavigation.KeepFocusVisible(s);
   return s;
  }
 }

 /// A cut-corner outline and fill behind a control (its first child) that follows the Anchor's looks (RULES 2.3): idle,
 /// hover (cyan-dim), selected (cyan 1.5 over cyan-faint), focused (white 2.5), refused (amber for 60 ms, RULES 3).
 public sealed class AnchorAppFrame
 {
  public readonly CutFrame Frame;
  readonly VisualElement host;
  public string IdleTone,IdleFill,HoverTone="cyan-dim",SelectedTone="cyan",SelectedFill="cyan-faint";
  public float IdleWeight,SelectedWeight=1.5f;
  /// Whether focus alone fills the control (buttons do; list rows keep their own fill and show focus by the outline).
  public bool FillOnFocus=true;
  bool selected,focused,hovered,refused;
  public AnchorAppFrame(VisualElement host,string cuts,string idleTone,string idleFill,float idleWeight)
  {
   this.host=host;IdleTone=idleTone;IdleFill=idleFill;IdleWeight=idleWeight;
   Frame=new CutFrame{Cuts=cuts,pickingMode=PickingMode.Ignore};Frame.AddToClassList("anchor-fill");Frame.AddToClassList("app-frame");
   host.Insert(0,Frame);
   host.RegisterCallback<FocusInEvent>(e=>{if(e.target==host){focused=true;Apply();}});
   host.RegisterCallback<FocusOutEvent>(e=>{if(e.target==host){focused=false;Apply();}});
   host.RegisterCallback<PointerEnterEvent>(_=>{hovered=true;Apply();});
   host.RegisterCallback<PointerLeaveEvent>(_=>{hovered=false;Apply();});
   Apply();
  }
  public bool Selected{get=>selected;set{if(selected==value)return;selected=value;Apply();}}
  public bool Focused=>focused;
  /// A refused press: the outline turns amber for the press token's 60 ms (the same under Reduced Motion: a colour).
  public void Refuse()
  {
   refused=true;Apply();
   host.schedule.Execute(()=>{refused=false;Apply();}).StartingIn(60);
  }
  public void Apply()
  {
   Frame.Tone=refused?"amber":focused?"white":selected?SelectedTone:hovered?HoverTone:IdleTone;
   Frame.LineWeight=refused?Mathf.Max(1.5f,IdleWeight):focused?2.5f:selected?SelectedWeight:IdleWeight;
   Frame.Fill=selected||(focused&&FillOnFocus)?SelectedFill:IdleFill;
  }
 }
}
