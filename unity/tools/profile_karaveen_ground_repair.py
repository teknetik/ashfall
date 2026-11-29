"""Bounded alternating before/after cost check. Capture/video stay outside timing.

Both players use the same private 1920x1080 / 100% / TAA / half-texture setting,
chosen because full-texture regression launches hit the host GPU safety guard.
This measures relative cost in this private profile, not shipping High certification.
"""
import json,os,time,subprocess
from pathlib import Path
from PIL import Image,ImageStat
import interface_qa as I
from interface_qa import S,qa,ok
POINTS=[(80,0),(80,5),(86,5),(95,5),(86,5),(80,5),(80,-27)]

def route():
 for x,z in POINTS:
  qa.walk_to(x,z,tol=.25,timeout=35,run=False);qa.release_all();time.sleep(.1)

def body():
 I.launch();qa.wait_menu();qa.focus();qa.activate('continue-game');qa.wait(lambda:qa.state()=='Play',60,what='profile Play');qa.release_all();time.sleep(1);I.day();qa.focus()
 probe=qa.wait(lambda:json.loads((qa.RUN/'texture-streaming.jsonl').read_text().splitlines()[-1]),5,what='private streaming setting')
 (S.OUT/'streaming-applied.json').write_text(json.dumps(probe,indent=2));qa.cmd('setActive',prefix='Texture streaming probe',active=False)
 ok(probe['global']['mipmapLimit']==1 and probe['global']['budgetMB']==1024,'private texture conditions recorded; periodic probe disabled',probe['global'])
 qa.cmd('settingsSnapshot');settings=qa.read('settings.json')
 ok(settings['textureLimit']==1 and settings['renderScale']==1 and settings['frameLimit']<=0 and settings['vSync']==0,'identical private uncapped profile settings',settings)
 S.report['settings']=settings;S.report['route']=POINTS;S.report['qualification']='Relative cost only, private half-resolution textures; no default High qualification'
 for camera in ('cam_kav_overview','cam_kav_shoulder'):
  qa.goto('karaveen_spine');qa.view(camera);qa.focus();time.sleep(1);name=camera+'-matched-private';I.shot(name);stats=ImageStat.Stat(Image.open(I.wait_png(name)))
  if not ok(max(stats.stddev)>2,'valid matched native image '+camera):raise AssertionError('black matched image')
 I.follow('karaveen_south');I.third_person();video=None;log=None
 if os.environ.get('KGR_PROFILE_VIDEO')=='1':
  log=(S.OUT/'walkthrough-encoder.log').open('w');video=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-threads','2','-pix_fmt','yuv420p',str(S.OUT/'walkthrough-private-half-textures.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=log)
 try:route()
 finally:
  if video:
   video.communicate(b'q\n',timeout=15);log.close();ok(video.returncode==0,'original warm-route native video recorded outside timing')
 time.sleep(2);qa.cmd('profileStart');route();qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
 ms=[f['dt']*1000 for f in frames if f.get('dt',0)>0];summary['over50Ms']=sum(t>50 for t in ms);summary['over100Ms']=sum(t>100 for t in ms)
 (S.OUT/'frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));S.report['profile']=summary;ok(bool(frames),'warmed matched walk recorded',summary)
if __name__=='__main__':S.run(body)
