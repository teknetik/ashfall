using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
namespace AthenHill
{
 /// Dispatch shares the existing caption queue; its audio may only accompany its own visible caption.
 [DisallowMultipleComponent]
 public sealed class KaraveenMissionVoice:MonoBehaviour
 {
  [Serializable]public sealed class Line {public string key;[TextArea]public string text;public AudioClip clip;}
  sealed class Request {public Line line;public string tag;public bool started,complete;}
  sealed class VoiceEvent
  {
   public int serial,frame;public string @event,key,tag,clipName,captionTag,reason;public bool captionShowing;public float seconds;
  }
  public GameSession session;
  public KaraveenCargoMission mission;
  public AudioSource source,effectsBus;
  public string speaker="Karaveen dispatch";
  public Line[] lines=Array.Empty<Line>();
  [Range(0,1)]public float voiceGain=.8f;
  [Min(1)]public float repeatedHelpCooldown=6;
  public const string TagPrefix="karaveen:voice:";
  readonly Dictionary<string,Request> requests=new Dictionary<string,Request>();
  readonly HashSet<string> once=new HashSet<string>();
  readonly Dictionary<string,float> lastHelp=new Dictionary<string,float>();
  readonly List<VoiceEvent> events=new List<VoiceEvent>();int eventSerial;
  Request playing;bool paused;int run,serial,queuedCount,playedCount,completedCount;
  string lastQueuedKey,lastQueuedTag,lastStartedKey,lastStartedTag;
  public bool CaptionAllowsPlayback=>Eligible()!=null;
  bool Playing=>session&&session.HasStarted&&session.State==CityState.Play&&!PhotoMode.Active;
  Request Eligible()
  {
   if(!Playing||!session.RadioLine.Showing||session.RadioLine.Tag==null)return null;
   return requests.TryGetValue(session.RadioLine.Tag,out var request)&&!request.complete&&request.line.clip?request:null;
  }
  public bool BeginRun(){DropOwnPending();once.Clear();run++;return Say("accepted");}
  public bool Say(string key)
  {
   if(!session||string.IsNullOrWhiteSpace(key))return false;
   var line=lines.FirstOrDefault(l=>l!=null&&l.key==key&&!string.IsNullOrWhiteSpace(l.text));if(line==null)return false;
   bool help=key=="recover"||key=="contact_fail";
   if(help&&lastHelp.TryGetValue(key,out float previous)&&Time.unscaledTime-previous<repeatedHelpCooldown)return false;
   if(!help&&once.Contains(key))return false;
   if(key=="cancel"||key=="paid")DropOwnPending();
   string tag=TagPrefix+run+":"+key+":"+(++serial);
   session.Radio(line.text,speaker,.15f,tag);
   // RadioQueue can suppress an identical visible/queued line. Never invent an audio request without its caption.
   bool queued=session.RadioLine.Tag==tag||session.RadioLine.PendingTags.Contains(tag);
   if(help)lastHelp[key]=Time.unscaledTime;else once.Add(key);
   if(!queued)return false;
   var request=new Request{line=line,tag=tag};requests[tag]=request;queuedCount++;lastQueuedKey=key;lastQueuedTag=tag;Record("queued",request);return true;
  }
  void Record(string kind,Request request,string reason=null)
  {
   if(request==null)return;
   events.Add(new VoiceEvent{serial=++eventSerial,@event=kind,key=request.line.key,tag=request.tag,clipName=request.line.clip?request.line.clip.name:null,captionTag=session?session.RadioLine.Tag:null,captionShowing=session&&session.RadioLine.Showing,frame=Time.frameCount,seconds=Time.unscaledTime,reason=reason});
   if(events.Count>128)events.RemoveAt(0);
  }
  void DropOwnPending()
  {
   if(!session)return;
   session.RadioLine.Drop(tag=>tag!=null&&tag.StartsWith(TagPrefix,StringComparison.Ordinal));
   string visible=session.RadioLine.Showing?session.RadioLine.Tag:null;
   var pending=new HashSet<string>(session.RadioLine.PendingTags);
   foreach(var item in requests.Values)if(item.tag!=visible&&!pending.Contains(item.tag)){if(!item.complete)Record("completed",item,"caption_dropped");item.complete=true;}
  }
  void BindSource()
  {
   if(!source)return;
   source.playOnAwake=false;source.loop=false;source.spatialBlend=0;source.priority=80;
   if(!effectsBus){var city=FindAnyObjectByType<CityAudio>();if(city)effectsBus=city.confirmation;}
   if(effectsBus)source.outputAudioMixerGroup=effectsBus.outputAudioMixerGroup;
   source.volume=voiceGain*(session&&session.Settings?Mathf.Clamp01(session.Settings.Sound.effects):1);
  }
  void LateUpdate()
  {
   BindSource();if(!session||!source)return;
   var eligible=Eligible();
   if(playing!=null&&playing!=eligible)
   {
    bool willResume=session.RadioLine.PendingTags.Contains(playing.tag)||session.RadioLine.Tag==playing.tag;
    if(willResume&&!playing.complete)
    {if(!paused){source.Pause();paused=true;}}
    else {source.Stop();playing.complete=true;completedCount++;Record("completed",playing,"caption_end");playing=null;paused=false;}
   }
   if(eligible==null)return;
   if(playing==eligible)
   {
    if(paused){source.UnPause();paused=false;}
    else if(eligible.started&&!source.isPlaying){eligible.complete=true;completedCount++;Record("completed",eligible,"audio_end");playing=null;}
    return;
   }
   // A different own line cannot overlap the previous one, even if an urgent external caption intervened.
   if(playing!=null){source.Stop();playing.complete=true;completedCount++;Record("completed",playing,"superseded");}
   playing=eligible;paused=false;source.clip=eligible.line.clip;source.Play();eligible.started=true;
   playedCount++;lastStartedKey=eligible.line.key;lastStartedTag=eligible.tag;Record("played",eligible);
  }
  void OnDisable(){if(source)source.Stop();playing=null;paused=false;DropOwnPending();}
  public object NativeSnapshot()=>new{queuedCount,playedCount,completedCount,currentKey=playing?.line.key,currentTag=playing?.tag,paused,sourcePlaying=source&&source.isPlaying,clip=source&&source.clip?source.clip.name:null,captionTag=session?session.RadioLine.Tag:null,captionAllowsPlayback=CaptionAllowsPlayback,lastQueuedKey,lastQueuedTag,lastStartedKey,lastStartedTag,events=events.ToArray(),
   sourcePresent=source!=null,sourceEnabled=source&&source.enabled,sourceActive=source&&source.gameObject.activeInHierarchy,sourcePlayOnAwake=source&&source.playOnAwake,sourceLoop=source&&source.loop,sourceSpatialBlend=source?source.spatialBlend:-1,sourceVolume=source?source.volume:0,sourceMixerGroup=source&&source.outputAudioMixerGroup?source.outputAudioMixerGroup.name:null,effectsBusPresent=effectsBus!=null,effectsMixerGroup=effectsBus&&effectsBus.outputAudioMixerGroup?effectsBus.outputAudioMixerGroup.name:null,mixerMatchesEffectsBus=source&&effectsBus&&source.outputAudioMixerGroup==effectsBus.outputAudioMixerGroup,
   pendingOwnTags=session?session.RadioLine.PendingTags.Where(t=>t!=null&&t.StartsWith(TagPrefix,StringComparison.Ordinal)).ToArray():Array.Empty<string>(),lineKeys=lines.Where(l=>l!=null).Select(l=>new{l.key,hasClip=l.clip!=null,l.text,clipName=l.clip?l.clip.name:null,clipSeconds=l.clip?l.clip.length:0,clipFrequency=l.clip?l.clip.frequency:0,clipChannels=l.clip?l.clip.channels:0,clipSamples=l.clip?l.clip.samples:0}).ToArray()};
 }
}
