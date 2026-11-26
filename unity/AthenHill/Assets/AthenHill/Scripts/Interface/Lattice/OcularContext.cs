using System;
using System.Collections.Generic;
using UnityEngine;

namespace AthenHill
{
 /// The Lattice ocular HUD's presentation states (ARCHITECTURE 4.3). One applies at a time; it picks what the HUD
 /// emphasises, never what the game does.
 public enum OcularState{Exploration,Navigation,Scan,Combat,Medical,Device}

 /// What the HUD knows this frame, for OcularContext.Decide. Every field comes from data the game already holds.
 public struct OcularInputs
 {
  /// CityState.Play.
  public bool play;
  /// A personal application (Inventory, Journal, Map, Slate, Lattice) is open: the Anchor workspace is up.
  public bool device;
  /// A weapon is drawn.
  public bool armed;
  /// Vitality fell within the hurt hold (6 s).
  public bool hurtRecently;
  /// A droid is engaged with the player (FeralDroid.Engaged) within the engagement distance.
  public bool droidEngaged;
  /// Vitality at or under the low line (the low-vitality edge's threshold).
  public float vitality;
  public float lowVitality;
  /// Food or water empty (SurvivalLevel.Empty).
  public bool needEmpty;
  /// The look-at selector has settled on something recognisable.
  public bool scanTarget;
  /// The burn-zone inspect key (Z) is held.
  public bool inspectHeld;
  /// A tracked target (or a map destination) is in front of the colonist (within NavigationCone degrees).
  public bool targetAhead;
  /// The colonist is moving (horizontal speed over MovingSpeed).
  public bool moving;
 }

 /// Decides the ocular state from OcularInputs (pure; tested). Priority: Device, Medical, Combat, Scan, Navigation,
 /// Exploration.
 public static class OcularContext
 {
  /// Degrees either side of the view a tracked target counts as "ahead" for Navigation.
  public const float NavigationCone=60;
  /// Metres per second over which the colonist counts as moving.
  public const float MovingSpeed=.6f;

  public static OcularState Decide(in OcularInputs i)
  {
   if(i.device)return OcularState.Device;
   if(!i.play)return OcularState.Exploration;
   if(i.vitality<=i.lowVitality||i.needEmpty)return OcularState.Medical;
   if(i.armed||i.hurtRecently||i.droidEngaged)return OcularState.Combat;
   if(i.scanTarget||i.inspectHeld)return OcularState.Scan;
   if(i.targetAhead&&i.moving)return OcularState.Navigation;
   return OcularState.Exploration;
  }

  /// QA and README id ("exploration", "navigation" ...).
  public static string Id(OcularState s)=>s.ToString().ToLowerInvariant();

  /// A target is ahead when its bearing from the view is within the cone.
  public static bool Ahead(float deltaDegrees,float cone=NavigationCone)=>Mathf.Abs(Mathf.DeltaAngle(0,deltaDegrees))<=cone;
 }

 /// The ocular HUD's groups: what the presentation rules wake, recede or expand (ARCHITECTURE 4.3).
 public enum OcularGroup
 {
  /// Screen-edge lines, side arcs and the corner falloff.
  Frame,
  /// ASHFALL mark, sector line and link line (top left).
  Mark,
  Compass,
  /// Local time, weather, Anchor link, signal (top right).
  Status,
  /// The one-line mission (diamond and the current instruction).
  Mission,
  /// The rest of the mission block: header, steps, side errands, progress.
  MissionDetail,
  Vitals,
  Level,
  Hotbar,
  /// Energy (nano), hydration, nutrition, carry (bottom right).
  Needs,
  Weapon,
  KeyHints,
  Comms,
  /// The scan card and the target brackets.
  Scan,
  /// Nearby threat and resource returns.
  Returns,
  /// The Left Alt buttons (field pack, credits, journal, pause).
  Actions,
  /// Nametags, world marks, the interaction prompt and the reticle: the middle of the view.
  World,
  /// The heading in degrees and the place label under the tape (the tape itself is Compass): they wake when the place
  /// changes and stay up in Navigation, so the quiet HUD is the tape alone.
  CompassDetail
 }

 /// One frame of what the group rules need (pure input).
 public struct OcularFrame
 {
  public InterfaceMode mode;
  public OcularState state;
  /// The lower-third conversation: every group gives way (as AdaptiveHudModel).
  public bool lowerThird;
  /// A station display or overlay (Shop, Loot, Stash, Rest): only the lens stays (trade SPEC 1.2).
  public bool station;
  /// A window that is not a personal application (dialogue, counter, bench station, pause, settings...).
  public bool window;
  /// The Steady Hands bench: only the mission block and the captions stay (AssemblyHud).
  public bool bench;
  public bool altHeld;
  public bool armed;
  public bool hasMission;
  public bool hasScan;
  public bool hasReturns;
  public bool hasCharacter;
  public bool levelBadge;
  public bool survival;
  public bool reducedMotion;
 }

 /// Per-group targets from the state, the interface mode and whether the group was woken lately (pure; tested).
 /// Full mode: everything that has something to show is on. Adaptive: the edge groups wake, recede and expand by state.
 /// The six legacy panels keep their AdaptiveHudModel timing on top (CityHud multiplies the two).
 public static class OcularRules
 {
  /// The opacity a receding group holds in Combat.
  public const float Recede=.42f;

  public static float Target(OcularGroup g,in OcularFrame f,bool awake)
  {
   if(f.lowerThird)return 0;
   if(f.station)return g==OcularGroup.Frame?1:0;
   // The bench keeps only the mission's one line (title-less instruction), inside the rectangle the bench's sight
   // contract leaves for it (AssemblyHud.Covered "Field Notes"): the steps and checklist would cover the work.
   if(f.bench)return g==OcularGroup.Mission?(f.hasMission?1:0):0;
   bool adaptive=f.mode==InterfaceMode.Adaptive;
   bool edges=f.state==OcularState.Device||f.window;
   switch(g)
   {
    case OcularGroup.Frame:return 1;
    case OcularGroup.Compass:return 1;
    case OcularGroup.CompassDetail:
     // With the Anchor up the heading and the place go (the tape stays): they hang under the compass, where the
     // projected workspace's top edge comes up to (CONTENT-v2 HD7: the place label lay on the panel's corner).
     if(f.state==OcularState.Device)return 0;
     if(edges||!adaptive||f.state==OcularState.Navigation)return 1;
     return f.state==OcularState.Combat?0:awake?1:0;
    case OcularGroup.Hotbar:return 1;
    case OcularGroup.World:return f.window||f.state==OcularState.Device?0:1;
    case OcularGroup.Actions:return f.altHeld&&!f.window&&f.state!=OcularState.Device?1:0;
    case OcularGroup.Weapon:return f.armed&&!edges?1:0;
    case OcularGroup.Scan:return f.hasScan&&!edges?1:0;
    case OcularGroup.Mission:
     // With nothing tracked, Full mode keeps the line that says how to track a mission (as Field Notes did).
     if(!f.hasMission)return adaptive?0:1;
     // Combat: Adaptive recedes the one line; Full keeps it whole, as one line (review-2 hud-15: never a faded block)
     return f.state==OcularState.Combat&&adaptive?Recede:1;
    case OcularGroup.MissionDetail:
     // AdaptiveHudModel's FieldNotes panel times it (a changed instruction wakes it); in Combat (either mode) and in
     // Adaptive's Medical it recedes to the one line.
     if(!f.hasMission)return 0;
     if(f.state==OcularState.Combat)return 0;
     if(edges||!adaptive)return 1;
     return f.state==OcularState.Combat||f.state==OcularState.Medical?0:1;
    case OcularGroup.Vitals:
     return 1; // AdaptiveHudModel's Identity panel times it (vitalsActive and combat hold it)
    case OcularGroup.KeyHints:
     return edges?0:1; // AdaptiveHudModel's KeyHints panel times it
    case OcularGroup.Comms:
     // the Log panel times it; it no longer recedes in Combat (a3-hud task 5: at 0.62 its backing faded with it and the
     // lines read about 2:1 over bright ground; what it says in a fight, a jam or an EMP pulse, matters then)
     return 1;
    case OcularGroup.Level:
     if(!f.hasCharacter)return 0;
     if(edges||!adaptive||f.levelBadge)return 1;
     return f.state==OcularState.Combat?0:awake?1:0;
    case OcularGroup.Needs:
     if(edges||!adaptive)return 1;
     if(f.state==OcularState.Medical||f.state==OcularState.Combat)return 1;
     return awake?1:0;
    case OcularGroup.Mark:
     if(edges||!adaptive)return 1;
     return f.state==OcularState.Combat?0:awake?1:0;
    case OcularGroup.Status:
     if(edges||!adaptive)return 1;
     return f.state==OcularState.Combat?0:awake?1:0;
    case OcularGroup.Returns:
     if(!f.hasReturns||edges)return 0;
     if(!adaptive||f.state==OcularState.Combat||f.state==OcularState.Scan)return 1;
     return awake?1:0;
    default:return 1;
   }
  }

  /// Groups that use their own wake timer (the six legacy panels use AdaptiveHudModel's).
  public static bool Wakes(OcularGroup g)=>g==OcularGroup.Mark||g==OcularGroup.Status||g==OcularGroup.Level||g==OcularGroup.Needs||g==OcularGroup.Returns||g==OcularGroup.CompassDetail;

  /// The legacy adaptive panel that times a group, if any.
  public static bool Panel(OcularGroup g,out HudPanel panel)
  {
   switch(g)
   {
    case OcularGroup.Vitals:panel=HudPanel.Identity;return true;
    case OcularGroup.MissionDetail:panel=HudPanel.FieldNotes;return true;
    case OcularGroup.Comms:panel=HudPanel.Log;return true;
    case OcularGroup.KeyHints:panel=HudPanel.KeyHints;return true;
    case OcularGroup.Hotbar:panel=HudPanel.Hotbar;return true;
    case OcularGroup.Compass:panel=HudPanel.Compass;return true;
    default:panel=HudPanel.Identity;return false;
   }
  }

  public static string Id(OcularGroup g)
  {
   var s=g.ToString();
   return char.ToLowerInvariant(s[0])+s.Substring(1);
  }
 }

 /// Group opacity over time (pure; tested): each group moves toward OcularRules.Target with the adaptive fade lengths;
 /// groups that wake on their own stay up for quietSeconds after their last Wake. Reduced Motion cuts.
 public sealed class OcularPresentation
 {
  public static readonly OcularGroup[] Groups=(OcularGroup[])Enum.GetValues(typeof(OcularGroup));
  public float quietSeconds=6,fadeInSeconds=.2f,fadeOutSeconds=.6f;
  readonly float[] alpha=new float[Groups.Length],lastWake=new float[Groups.Length];

  public OcularPresentation(){for(int i=0;i<alpha.Length;i++){alpha[i]=0;lastWake[i]=float.NegativeInfinity;}}

  public float Alpha(OcularGroup g)=>alpha[(int)g];
  public bool Awake(OcularGroup g,float now)=>now-lastWake[(int)g]<quietSeconds;
  /// Seconds since the group was last woken (infinity when never): QA waits on this instead of a fixed sleep.
  public float SinceWake(OcularGroup g,float now)=>now-lastWake[(int)g];
  /// What last woke each group that wakes on its own ("sector", "link", "hour" ...; QA, so a stray wake can be named).
  public readonly string[] WakeReason=new string[Groups.Length];
  public void Wake(OcularGroup g,float now,string reason){lastWake[(int)g]=now;WakeReason[(int)g]=reason;}
  public void Wake(OcularGroup g,float now){lastWake[(int)g]=now;}
  public void WakeAll(float now){for(int i=0;i<lastWake.Length;i++)lastWake[i]=now;}

  /// Advance every group toward its target. Returns true when any opacity changed.
  public bool Step(in OcularFrame f,float now,float dt)
  {
   // Holding conditions count as activity (as AdaptiveHudModel): the quiet time starts when they end.
   if(f.mode==InterfaceMode.Adaptive&&(f.window||f.altHeld||f.state==OcularState.Device))WakeAll(now);
   bool changed=false;
   foreach(var g in Groups)
   {
    int i=(int)g;
    float target=OcularRules.Target(g,f,Awake(g,now)),a=alpha[i];
    float next=f.reducedMotion?target:Mathf.MoveTowards(a,target,Mathf.Max(0,dt)/Mathf.Max(1e-4f,target>a?fadeInSeconds:fadeOutSeconds));
    if(next!=a){alpha[i]=next;changed=true;}
   }
   return changed;
  }

  /// Jump every group to its target (first frame, Reduced Motion switched on).
  public void Settle(in OcularFrame f,float now)
  {
   foreach(var g in Groups)alpha[(int)g]=OcularRules.Target(g,f,Awake(g,now));
  }
 }

 /// The communications feed's rules (pure; tested; review-2 hud-19).
 public static class CommsRules
 {
  /// A feed line repeats what is on screen when the words shown (the radio caption or the notice) are in it: the log
  /// writes them with a speaker or a source in front ("Warden Ossa: …", "Map: …").
  public static bool Repeats(string line,string shown)
  {
   if(string.IsNullOrEmpty(line)||string.IsNullOrEmpty(shown))return false;
   shown=shown.Trim();
   if(shown.Length<6)return false;
   return line.IndexOf(shown,StringComparison.Ordinal)>=0;
  }
  /// The line with its count when it came more than once ("Weapon condition restored.  ×4").
  public static string Counted(string text,int count)=>count>1?text+"  ×"+count:text;
  /// A line the development bridge wrote ("Dev: survival food 85 water 85"): developer wording, never in the player's
  /// feed (a3-hud task 7, verify-1 #10). It stays in the session log.
  public static bool Developer(string line)=>line!=null&&line.StartsWith("Dev:",StringComparison.Ordinal);
  /// A notice raised by DevBridgeCommands (verify-1 #7: "survival food 20 water 18" reached #notice).
  public static bool DeveloperNotice(string notice,IReadOnlyList<string> log)
  {
   if(string.IsNullOrEmpty(notice))return false;
   if(notice.StartsWith("Dev:",StringComparison.Ordinal)||notice.StartsWith("dev.",StringComparison.Ordinal)||notice.StartsWith("survival ",StringComparison.Ordinal))return true;
   if(log!=null)
    for(int i=log.Count-1;i>=0&&i>=log.Count-4;i--)
    {
     var line=log[i];
     if(line!=null&&line.Length==notice.Length+5&&line.StartsWith("Dev: ",StringComparison.Ordinal)&&line.EndsWith(notice,StringComparison.Ordinal))return true;
    }
   return false;
  }
 }

 /// One line of a mission instruction after its first ("• Any servo 0/1"): the text without bullet or rich-text tags, and
 /// whether its count is met.
 public struct MissionLine{public string text;public bool done;public bool counted;}

 /// The tracked mission's instruction as the mission block shows it (pure; tested). Field orders write a checklist
 /// ("Collect for the Stabilised Pistol Grip:\n<color=…>• Scavenger's Broken Pistol 1/1</color>\n• Any servo 0/1 …"): the
 /// first line is the instruction, every further line a row with a check box ticked when its count is met.
 public static class OcularMissionText
 {
  /// Rows the block holds for the checklist, the "+ n more" row included (it takes the last row when there are more).
  public const int MaxLines=4;

  /// The first line (tags stripped); the other non-empty lines into lines (cleared first), at most MaxLines rows with the
  /// "+ n more" row: more is how many were left out (0 when all fit).
  public static string Split(string objective,List<MissionLine> lines,out int more)
  {
   lines?.Clear();more=0;
   if(string.IsNullOrEmpty(objective))return "";
   var parts=objective.Split('\n');
   string first=StripTags(parts[0]).Trim();
   int total=0;
   for(int i=1;i<parts.Length;i++)
   {
    var t=StripTags(parts[i]).Trim().TrimStart('•','-','*','·',' ','\t').Trim();
    if(t.Length==0)continue;
    total++;
    if(lines==null)continue;
    bool done=Done(t,out bool counted);
    lines.Add(new MissionLine{text=t,done=done,counted=counted});
   }
   if(total>MaxLines)
   {
    more=total-(MaxLines-1);
    if(lines!=null&&lines.Count>MaxLines-1)lines.RemoveRange(MaxLines-1,lines.Count-(MaxLines-1));
   }
   return first;
  }

  /// A line's last "have/need" count ("Scrap Alloy 0/2", "1 / 1"): counted when there is one, done when have reaches need.
  public static bool Done(string line,out bool counted)
  {
   counted=false;
   if(string.IsNullOrEmpty(line))return false;
   int slash=line.LastIndexOf('/');
   if(slash<=0)return false;
   int a=slash-1;while(a>=0&&line[a]==' ')a--;
   int aEnd=a;while(a>=0&&char.IsDigit(line[a]))a--;
   int b=slash+1;while(b<line.Length&&line[b]==' ')b++;
   int bStart=b;while(b<line.Length&&char.IsDigit(line[b]))b++;
   if(aEnd<0||a==aEnd||b==bStart)return false;
   if(!int.TryParse(line.Substring(a+1,aEnd-a),out int have)||!int.TryParse(line.Substring(bStart,b-bStart),out int need))return false;
   counted=true;
   return need>0&&have>=need;
  }

  /// Removes rich-text tags ("<color=#8C877A>", "</color>", "<b>"); other angle brackets stay.
  public static string StripTags(string s)
  {
   if(string.IsNullOrEmpty(s)||s.IndexOf('<')<0)return s??"";
   var sb=new System.Text.StringBuilder(s.Length);
   for(int i=0;i<s.Length;i++)
   {
    if(s[i]=='<'&&i+1<s.Length&&(char.IsLetter(s[i+1])||s[i+1]=='/'))
    {
     int close=s.IndexOf('>',i+1);
     if(close>i&&close-i<=48&&s.IndexOf(' ',i,close-i)<0){i=close;continue;}
    }
    sb.Append(s[i]);
   }
   return sb.ToString();
  }
 }
}
