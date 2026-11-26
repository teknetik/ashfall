"""Exercise native Sound/Video settings through real keyboard and mouse input."""
import asyncio, json, os, pathlib, subprocess, time, shutil
from Xlib import X
from Xlib.ext import xtest
from native_client import Client
from settings_test_input import focus, key, click, window

ROOT=pathlib.Path(__file__).resolve().parents[1]
QA=pathlib.Path(os.environ['ATHEN_OUT']) if os.environ.get('ATHEN_OUT') else ROOT/'evidence/settings/20260908/options'
QA.mkdir(parents=True,exist_ok=True)
PLAYLIST={'Oasis of Ruins','Dust of the Giants','Dust of Alshain','Lamps of the Water Court','Cairns of the Outer Berms','Quiet of the Old Machines'}

async def main():
 p=None
 # Isolate Linux preferences, including Unity's own remembered window size.
 config=QA/'config'
 if config.exists():shutil.rmtree(config)
 config.mkdir()
 async def launch(restart=False):
  nonlocal p
  for name in ['snapshot.json','ack.json','command.json','qa-error.json']:(QA/name).unlink(missing_ok=True)
  exe=os.environ.get('ATHEN_EXE') or os.environ.get('ATHEN_SETTINGS_PLAYER',str(ROOT/'AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64'))
  # 25 Nov 2026: omit -screen-* CLI flags so Unity 6 Linux binds PlayerPrefs to Free Column/Athen Hill/prefs.
  args=[exe,'-force-glcore','-logFile',str(QA/('restart.log' if restart else 'Player.log')),'--athen-qa',str(QA)]
  p=subprocess.Popen(args,env=dict(os.environ,XDG_CONFIG_HOME=str(config)),stdout=open(QA/'launcher.log','w'),stderr=subprocess.STDOUT)
  os.environ.update(ATHEN_NATIVE_DIR=str(QA),ATHEN_NATIVE_PID=str(p.pid))
  (QA/'pid').write_text(str(p.pid))
  for _ in range(300):
   if (QA/'snapshot.json').exists():break
   if p.poll() is not None:raise RuntimeError('Player exited')
   await asyncio.sleep(.2)
  else:raise TimeoutError('No native snapshot')
  d=focus();await asyncio.sleep(1)
  return d
 def snap():return json.loads((QA/'snapshot.json').read_text())
 try:
  d=await launch()
  async def tap(k):
   key(d,k,True);await asyncio.sleep(.06);key(d,k,False);await asyncio.sleep(.15)
  async with Client() as c:
   async def state():
    await c.command({'action':'settingsSnapshot'});return json.loads((QA/'settings.json').read_text())
   async def capture(name):
    await c.command({'action':'uiSnapshot'});shutil.copy(QA/'ui-layout.json',QA/(name+'-layout.json'))
    await c.command({'action':'capture','name':name});await asyncio.sleep(.3)
    print('Captured '+name,flush=True)
   async def activate(name):
    focus();seen=[]
    for _ in range(90):
     cur=(await c.snapshot())['session']['focused'];seen.append(cur)
     if cur==name:
      # Confirm focus is settled (no queued Tab about to advance onto the next button, e.g. revert-video -> keep-video).
      await asyncio.sleep(.15)
      if (await c.snapshot())['session']['focused']==name:
       await tap('Return');return
      continue
     await tap('Tab');await asyncio.sleep(.1)
    raise AssertionError('Cannot focus '+name+'; seen='+str(seen[-20:]))
   async def focus_control(name):
    focus();seen=[]
    for _ in range(90):
     cur=(await c.snapshot())['session']['focused'];seen.append(cur)
     if cur==name:return
     await tap('Tab');await asyncio.sleep(.1)
    raise AssertionError('Cannot focus '+name+'; seen='+str(seen[-20:]))
   async def choose(name,label):
    await focus_control(name);await tap('Return');await tap('Home')
    # Read the actual control choices, then select with real keys.
    await c.command({'action':'uiSnapshot'})
    layout=json.loads((QA/'ui-layout.json').read_text())
    field=next(e for e in layout['elements'] if e['name']==name)
    values={name:field['choices']}
    idx=values[name].index(label)
    for _ in range(idx):await tap('Down')
    await tap('Return');await asyncio.sleep(.3)
   async def slider(name,value):
    await focus_control(name);await tap('Home')
    for _ in range(value):await tap('Right')
   if snap()['session']['state']=='MainMenu':
    await asyncio.sleep(.8);await tap('Return')
    for _ in range(120):
     if snap()['session']['state']=='Play':break
     await asyncio.sleep(.25)
    assert snap()['session']['state']=='Play',snap()
   if snap()['session']['state']=='Paused':await tap('Escape')
   await tap('Escape');await activate('settings-button')
   # Mouse input reaches the sliders, not the movable modal behind them.
   await c.command({'action':'uiSnapshot'})
   layout=json.loads((QA/'ui-layout.json').read_text())
   bounds=next(e['bounds'] for e in layout['elements'] if e['name']=='master-volume')
   hud=next(e['bounds'] for e in layout['elements'] if e['name']=='hud')
   scale=snap()['width']/hud[2]
   root=d.screen().root
   w=window(d)
   pos=root.translate_coords(w,0,0)
   x,y,width,height=bounds
   # System Settings slider: 300 px label column, 320 px track (SPEC §3).
   label_w=300 if width>=550 else 217
   focus();click(d,int(pos.x+(x+label_w+(width-label_w)*.5)*scale),int(pos.y+(y+height/2)*scale))
   await asyncio.sleep(.3)
   st=await state();assert .2<st['sound']['master']<.8,st
   assert abs(snap()['audio']['volume']-st['sound']['master'])<.01
   # 25 Nov 2026: check CityAudio's channel-scaled Ambience/Effects sources (other scene sources like Anchor hum loop,
   # Ash wind, and Weather dust front are intentionally silent when idle, and one-shot/world sources scale at play time).
   # WeatherAudio's "Weather wind bed" scales with Ambience via exponential smoothing (smoothing=0.6s, ~1s to stop).
   ambience_core={'Desert wind','Lattice hum','Market murmur','Ring hum'}
   effects_core={'Stone footsteps','Terminal feedback','Lattice activation and link','Interface audio'}
   await focus_control('master-volume');await tap('End')
   await focus_control('ambience-volume');await tap('Home')
   sources=snap()['audio']['sources']
   by_name={a['name']:a for a in sources}
   assert ambience_core<=by_name.keys() and all(by_name[n]['volume']==0 for n in ambience_core),sources
   assert effects_core<=by_name.keys() and all(by_name[n]['volume']>0 for n in effects_core),sources
   if 'Weather wind bed' in by_name:
    deadline=time.monotonic()+3.0
    while time.monotonic()<deadline:
     w=next((a for a in snap()['audio']['sources'] if a['name']=='Weather wind bed'),None)
     if w and (not w['playing'] or w['volume']<.001):break
     await asyncio.sleep(.15)
    w=next((a for a in snap()['audio']['sources'] if a['name']=='Weather wind bed'),None)
    assert w and (not w['playing'] or w['volume']<.001),w
   await focus_control('ambience-volume');await tap('End')
   await focus_control('effects-volume');await tap('Home')
   sources=snap()['audio']['sources']
   by_name={a['name']:a for a in sources}
   assert all(by_name[n]['volume']==0 for n in effects_core),sources
   assert all(by_name[n]['volume']>0 for n in ambience_core),sources
   await focus_control('effects-volume');await tap('End')
   await capture('sound-mouse-and-channels')
   await activate('video-tab')
   await choose('shadow-quality','Off')
   await choose('anti-aliasing','8× MSAA')
   await choose('texture-quality','Half resolution')
   await activate('post-processing')
   await activate('v-sync')
   await capture('video-custom-options')
   await activate('apply-video')
   st=await state()
   assert st['draft']['preset']==3 and st['shadowDistance']==0 and st['msaa']==8 and st['textureLimit']==1 and st['vSync']==1 and not st['postProcessing'],st
   await activate('revert-video')
   for _ in range(20):
    st=await state()
    if not st['previewing']:break
    await asyncio.sleep(.15)
   assert not st['previewing'] and not st['draft']['vSync'],('revert-video did not revert vSync',st)
   await asyncio.sleep(.5);focus()
   await focus_control('frame-limit');await tap('Return');await tap('Home');await tap('Down');await tap('Return')
   await activate('apply-video');st=await state();assert st['frameLimit']==30,st
   await activate('revert-video')
   for _ in range(20):
    st=await state()
    if not st['previewing']:break
    await asyncio.sleep(.15)
   assert not st['previewing'] and not st['draft']['vSync'],('revert-video did not revert vSync',st)
   await asyncio.sleep(.5);focus()
   await choose('window-mode','Fullscreen (borderless)')
   await choose('resolution','1280 × 720')
   await activate('apply-video');await asyncio.sleep(1);focus()
   assert (snap()['width'],snap()['height'])==(1280,720),snap()
   await capture('fullscreen-preview')
   await activate('revert-video')
   # Keep 1024x768 for a 4:3 layout check, then restore defaults for this QA profile.
   await choose('resolution','1024 × 768');await activate('apply-video');await asyncio.sleep(1);await activate('keep-video')
   await capture('video-1024x768')
   await activate('sound-tab');await capture('sound-1024x768')
   await c.command({'action':'settingsSnapshot'})
   st=await state()
   # Since 24 Nov 2026 the session opens on a shuffled track of 60-240 s (art/music_mix_20261124/README.md), so wait
   # for the automatic advance at the end of whichever track is playing, then check it moved to another playlist track.
   before_track,before_transitions=st['track'],st['transitions']
   deadline=time.monotonic()+250
   while st['transitions']<=before_transitions:
    assert time.monotonic()<deadline,'Playlist did not advance'
    await asyncio.sleep(1);focus();st=await state()
   await asyncio.sleep(3.3);st=await state()
   assert st['track']!=before_track and st['track'] in PLAYLIST,(before_track,st)
   await c.command({'action':'quit'});p.wait(timeout=10)

  issues=[line for file in ['Player.log'] for line in (QA/file).read_text().splitlines() if any(s in line for s in ['Exception:','NullReference','Unknown pseudo','warning: Expected','Could not load'])]
  assert not issues,issues
  report={'complete':True,'mouseSlider':True,'independentAudioChannels':True,'customGraphicsApplied':True,'vSync':True,'frameLimit':True,'borderlessResolutionPreview':True,'layout1024x768':True,'automaticPlaylistAdvance':True,'runtimeIssues':issues}
  (QA/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
 finally:
  if p and p.poll() is None:p.terminate();p.wait(timeout=10)

asyncio.run(main())
