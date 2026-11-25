using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace AthenHill
{
 /// One motion token from design/tokens.json (AshfallTokens.Motion): duration, its Reduced Motion form, a cubic-bezier
 /// curve and, for pulses, how many periods play.
 public readonly struct MotionToken
 {
  public readonly string Name;
  public readonly float Seconds,ReducedSeconds;
  public readonly Vector4 Curve;
  public readonly int Repeat;
  public MotionToken(string name,float seconds,float reducedSeconds,Vector4 curve,int repeat=1)
  {Name=name;Seconds=seconds;ReducedSeconds=reducedSeconds;Curve=curve;Repeat=Mathf.Max(1,repeat);}
 }

 /// The design kit's motion helper (24 Nov 2026, art/ashfall_interface_20261124/design/KIT.md). Tweens run on the owning
 /// element's scheduler on unscaled real time, so they work at time scale 0 and stop when the element leaves its panel.
 ///
 /// Reduced Motion (one static switch, ReducedMotion) follows tokens.json: movement and scale do not play, colour and
 /// opacity changes still do, in the token's reduced duration. A tween has two callbacks for that: fade (opacity and
 /// colour: plays over Seconds, or ReducedSeconds under Reduced Motion, and jumps only when that is 0) and move
 /// (position, scale, length: plays with the fade normally, jumps to 1 at once under Reduced Motion). Pulses hold
 /// steady when the token's reduced period is 0 (warning-pulse). Switching Reduced Motion on completes every running
 /// tween. Whoever owns the game's Reduced Motion setting sets it (see KIT.md: not wired yet).
 public static class AshfallMotion
 {
  static bool reduced;
  // Running tweens, weakly held: an element that is dropped while its tween runs is not kept alive by this list.
  static readonly List<WeakReference<AshfallTween>> running=new List<WeakReference<AshfallTween>>();

  /// Reduced Motion. Switching it on completes every running tween at once.
  public static bool ReducedMotion
  {
   get=>reduced;
   set
   {
    if(reduced==value)return;
    reduced=value;
    if(value)FinishAll();
    Changed?.Invoke(value);
   }
  }
  /// Raised when ReducedMotion changes, after running tweens were completed. The kit's own elements need nothing more
  /// (their tweens complete); a screen with its own looping effect uses this to stop or restart it.
  public static event Action<bool> Changed;

  /// Seconds the clock reads for tweens: real time, unaffected by the time scale.
  public static float Now=>Time.realtimeSinceStartup;

  /// The duration a token plays for now (its reduced form under Reduced Motion).
  public static float SecondsFor(MotionToken token)=>reduced?token.ReducedSeconds:token.Seconds;

  /// The cubic-bezier easing (x1, y1, x2, y2) at progress t in 0..1.
  public static float Ease(Vector4 c,float t)
  {
   if(t<=0)return 0;if(t>=1)return 1;
   if(c.x==c.y&&c.z==c.w)return t;   // linear
   // Solve x(u) = t for u (Newton, then bisection if it stalls), return y(u).
   float u=t;
   for(int i=0;i<8;i++)
   {
    float x=Bez(c.x,c.z,u)-t,dx=BezD(c.x,c.z,u);
    if(Mathf.Abs(x)<1e-6f)return Bez(c.y,c.w,u);
    if(Mathf.Abs(dx)<1e-6f)break;
    u-=x/dx;
   }
   float lo=0,hi=1;u=t;
   for(int i=0;i<40;i++)
   {
    float x=Bez(c.x,c.z,u);
    if(Mathf.Abs(x-t)<1e-6f)break;
    if(x<t)lo=u;else hi=u;
    u=(lo+hi)*.5f;
   }
   return Bez(c.y,c.w,u);
  }
  static float Bez(float p1,float p2,float u){float v=1-u;return 3*v*v*u*p1+3*v*u*u*p2+u*u*u;}
  static float BezD(float p1,float p2,float u){float v=1-u;return 3*v*v*p1+6*v*u*(p2-p1)+3*u*u*(1-p2);}

  /// Start a one-off tween. fade receives the eased progress 0..1 each frame, then 1, then done runs; move (optional)
  /// receives the same progress normally and 1 at once under Reduced Motion. Put opacity and colour in fade,
  /// position, scale and length in move.
  public static AshfallTween Tween(VisualElement owner,MotionToken token,Action<float> fade,Action done=null,Action<float> move=null)
  {var t=new AshfallTween(owner,fade,done,move);t.Play(token);return t;}

  /// A tween that is all movement (fade null): it jumps to its end under Reduced Motion.
  public static AshfallTween Move(VisualElement owner,MotionToken token,Action<float> move,Action done=null)
  {var t=new AshfallTween(owner,null,done,move);t.Play(token);return t;}

  /// Start a pulse (for example AshfallTokens.Motion.WarningPulse): apply receives 0 -> 1 -> 0 per period,
  /// token.Repeat times, then 0. Under Reduced Motion it plays at the reduced period, and applies 0 at once (a
  /// steady state) when that is 0.
  public static AshfallTween Pulse(VisualElement owner,MotionToken token,Action<float> apply,Action done=null)
  {var t=new AshfallTween(owner,apply,done);t.PlayPulse(token);return t;}

  internal static void Track(WeakReference<AshfallTween> handle,bool on)
  {
   if(!on){running.Remove(handle);return;}
   if(running.Count>=32)running.RemoveAll(w=>!w.TryGetTarget(out var t)||!t.Running);
   running.Add(handle);
  }

  static void FinishAll()
  {
   if(running.Count==0)return;
   var copy=running.ToArray();
   foreach(var w in copy)if(w.TryGetTarget(out var t))t.Complete();
   running.Clear();
  }

  /// Number of tweens currently running (for tests).
  public static int RunningCount{get{int n=0;foreach(var w in running)if(w.TryGetTarget(out var t)&&t.Running)n++;return n;}}
 }

 /// A reusable tween bound to one element and its callbacks (fade, move; see AshfallMotion). Play restarts it;
 /// nothing is allocated per frame.
 public sealed class AshfallTween
 {
  readonly VisualElement owner;
  readonly Action<float> fade,move;
  readonly Action done;
  readonly Action step;
  readonly WeakReference<AshfallTween> handle;
  IVisualElementScheduledItem item;
  float start=-1;
  Vector4 curve;
  int repeat;
  bool pulse,tracked;

  /// fade: opacity and colour (kept under Reduced Motion, in the reduced duration); move: position, scale, length
  /// (jumps to 1 under Reduced Motion). Either may be null.
  public AshfallTween(VisualElement owner,Action<float> fade,Action done=null,Action<float> move=null)
  {this.owner=owner;this.fade=fade;this.move=move;this.done=done;step=Step;handle=new WeakReference<AshfallTween>(this);}

  void Track(bool on){if(on==tracked)return;tracked=on;AshfallMotion.Track(handle,on);}

  public bool Running{get;private set;}
  /// The last value handed to the callbacks.
  public float Value{get;private set;}
  /// The duration of the current or last play, in seconds (the reduced one when it started under Reduced Motion).
  public float Seconds{get;private set;}
  /// Whether the current or last play started under Reduced Motion.
  public bool Reduced{get;private set;}

  public void Play(MotionToken token){pulse=false;repeat=1;Begin(token.Seconds,token.ReducedSeconds,token.Curve);}
  /// Play with an explicit duration (no reduced form: it jumps under Reduced Motion).
  public void Play(float seconds,Vector4 curve){pulse=false;repeat=1;Begin(seconds,0,curve);}
  public void PlayPulse(MotionToken token){pulse=true;repeat=token.Repeat;Begin(token.Seconds,token.ReducedSeconds,token.Curve);}

  void Begin(float full,float reducedSeconds,Vector4 c)
  {
   Reduced=AshfallMotion.ReducedMotion;
   float s=Reduced?reducedSeconds:full;
   // A pure movement tween has nothing to show in its reduced form.
   if(Reduced&&fade==null)s=0;
   Seconds=s;curve=c;start=-1;
   Running=true;
   if(s<=0){Complete();return;}
   Track(true);
   if(Reduced&&!pulse)move?.Invoke(1);
   Set(0);
   if(owner==null)return;
   if(item==null)item=owner.schedule.Execute(step).Every(0);
   else{item.Resume();}
  }

  void Step()
  {
   if(!Running){item?.Pause();return;}
   if(AshfallMotion.ReducedMotion&&!Reduced){Complete();return;}
   float now=AshfallMotion.Now;
   if(start<0)start=now;
   float t=(now-start)/Seconds;
   if(pulse)
   {
    if(t>=repeat){Complete();return;}
    float f=t-Mathf.Floor(t);   // 0..1 within the period: up for the first half, down for the second
    Set(AshfallMotion.Ease(curve,f<.5f?f*2:2-f*2));
   }
   else
   {
    if(t>=1){Complete();return;}
    Set(AshfallMotion.Ease(curve,t));
   }
  }

  void Set(float v)
  {
   Value=v;
   fade?.Invoke(v);
   if(!Reduced||pulse)move?.Invoke(v);
  }

  /// Stop where it is; done does not run.
  public void Stop(){if(!Running)return;Running=false;item?.Pause();Track(false);}

  /// Jump to the end state (1 for a tween, 0 for a pulse) and run done.
  public void Complete()
  {
   if(!Running)return;
   Running=false;item?.Pause();Track(false);
   float end=pulse?0:1;
   Value=end;
   fade?.Invoke(end);
   move?.Invoke(end);
   done?.Invoke();
  }
 }
}
