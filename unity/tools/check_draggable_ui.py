"""Real native pointer checks for movable HUD groups, Pause reset-ui, and held modals.

Uses NativeQa's separate QA layout preference namespace and an isolated config/save dir; never changes
the player's saved layout or save.
Run via: $P/native.sh <name> unity/tools/check_draggable_ui.py
Or standalone: uv run --with python-xlib python unity/tools/check_draggable_ui.py

Retired pre-Anchor / pre-Ocular checks (25 Nov 2026):
- Square 1:1 hotbar slots and 6-enabled / 4-disabled slot split (replaced by Ocular 2 weapon + 8 item slots).
- .window-drag-grip handles (hidden in Ocular HUD; quickbar moves via Ctrl-drag while Left Alt frees cursor).
- Modal dragging in Inventory, Journal, Paused, and stations (CityHud.ShouldHoldModal holds Anchor-hosted apps,
  stations, and system screens in place per VERIFY-1 Q2 default; verified held instead).
- Legacy September city_loop_check.py sub-invocation (superseded by check_hall_district_city_loop.py).
"""
import asyncio,json,os,pathlib,subprocess,sys,math,shutil,time
from Xlib import X,display
from Xlib.ext import xtest
from native_client import Client
from desktop_input import focus as desktop_focus,key,click
R=pathlib.Path(__file__).resolve().parents[1]
Q=pathlib.Path(os.environ['ATHEN_OUT']).resolve() if os.environ.get('ATHEN_OUT') else (R/'evidence/ui/20260908/draggable/native')
Q.mkdir(parents=True,exist_ok=True)
EXE=os.environ.get('ATHEN_EXE') or str(R/'AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64')

def focus():
 if not os.environ.get('ATHEN_UI_XVFB'):return desktop_focus()
 # A private Xvfb display needs no window manager. Publish the player window for
 # the shared keyboard tests, then focus it directly without touching the desktop.
 d=display.Display();root=d.screen().root
 d.change_keyboard_control(auto_repeat_mode=X.AutoRepeatModeOff)
 for w in root.query_tree().children:
  pid=w.get_full_property(d.intern_atom('_NET_WM_PID'),X.AnyPropertyType)
  if pid is not None and int(pid.value[0])==int(os.environ['ATHEN_NATIVE_PID']):
   root.change_property(d.intern_atom('_NET_CLIENT_LIST'),d.intern_atom('WINDOW'),32,[w.id])
   w.configure(stack_mode=X.Above);w.set_input_focus(X.RevertToParent,X.CurrentTime);d.sync();time.sleep(.15)
   return d
 raise RuntimeError('QA player window not found on private display')

async def main():
 p=None;checks=[]
 config=Q/'config';save=Q/'save'
 if config.exists():shutil.rmtree(config)
 if save.exists():shutil.rmtree(save)
 config.mkdir();save.mkdir()
 async def launch(restart=False):
  nonlocal p,d,c
  for n in ['snapshot.json','ack.json','command.json','qa-error.json']:(Q/n).unlink(missing_ok=True)
  # Omit -screen-* CLI flags so Unity 6 Linux binds PlayerPrefs to Free Column/Athen Hill/prefs consistently across restart.
  args=[EXE,'-force-glcore','-logFile',str(Q/('restart.log' if restart else 'Player.log')),'--athen-qa',str(Q),'--athen-save',str(save)]
  p=subprocess.Popen(args,env=dict(os.environ,XDG_CONFIG_HOME=str(config)),stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
  os.environ.update(ATHEN_NATIVE_DIR=str(Q),ATHEN_NATIVE_PID=str(p.pid),ATHEN_EVIDENCE=str(Q))
  (Q/'pid').write_text(str(p.pid))
  for _ in range(300):
   if (Q/'snapshot.json').exists():break
   assert p.poll() is None,'Native player exited'
   await asyncio.sleep(.2)
  else:raise TimeoutError('No native snapshot')
  d=focus();c=Client();await asyncio.sleep(1)
  if snap()['session']['state']=='MainMenu':
   await tap('Return')
   for _ in range(200):
    st=snap()['session']['state']
    if st=='Play':break
    await asyncio.sleep(.25)
  if snap()['session']['state']=='Paused':await tap('Escape')
  assert snap()['session']['state']=='Play',snap()['session']
  await asyncio.sleep(.5)
 def snap():return json.loads((Q/'snapshot.json').read_text())
 async def tap(k):
  nonlocal d
  d=focus()
  key(d,k,True)
  try:
   if os.environ.get('ATHEN_UI_XVFB'):await c.command({'action':'uiSnapshot'})
   else:await asyncio.sleep(.08)
  finally:key(d,k,False)
  await asyncio.sleep(.25)
 async def layout():
  await c.command({'action':'uiSnapshot'});j=json.loads((Q/'ui-layout.json').read_text())
  return {e['name']:e for e in j['elements'] if e['name']}
 def screen_point(pos,els):
  root=d.screen().root
  prop=root.get_full_property(d.intern_atom('_NET_CLIENT_LIST'),X.AnyPropertyType)
  candidates=[d.create_resource_object('window',wid) for wid in prop.value] if prop is not None else root.query_tree().children
  for w in candidates:
   pid=w.get_full_property(d.intern_atom('_NET_WM_PID'),X.AnyPropertyType)
   if pid is not None and int(pid.value[0])==p.pid:
    origin=root.translate_coords(w,0,0);s=snap();scale=s['width']/els['hud']['bounds'][2]
    return int(origin.x+pos[0]*scale),int(origin.y+pos[1]*scale)
  raise RuntimeError('QA window not found')
 async def press(name):
  nonlocal d
  d=focus()
  els=await layout();e=els[name];assert e['visible'] and e['enabled'],(name,e)
  x,y,w,h=e['bounds'];xx,yy=screen_point((x+w/2,y+h/2),els)
  if os.environ.get('ATHEN_UI_XVFB'):
   xtest.fake_input(d,X.MotionNotify,x=xx,y=yy);xtest.fake_input(d,X.ButtonPress,1);d.sync()
   await c.command({'action':'uiSnapshot'});xtest.fake_input(d,X.ButtonRelease,1);d.sync();await c.command({'action':'uiSnapshot'})
  else:click(d,xx,yy)
  await asyncio.sleep(.35)
 async def reset():
  for _ in range(4):
   if snap()['session']['state']=='Play':break
   await tap('Escape')
  assert snap()['session']['state']=='Play',snap()['session']
  await tap('Escape')
  assert snap()['session']['state']=='Paused',snap()['session']
  await press('reset-ui')
  assert 'reset' in (snap()['session'].get('notice') or '').lower(),snap()['session']
  await tap('Escape')
  assert snap()['session']['state']=='Play',snap()['session']
 async def capture(name):
  await c.command({'action':'capture','name':name});await asyncio.sleep(.3)
  await c.command({'action':'uiSnapshot'});shutil.copy(Q/'ui-layout.json',Q/(name+'-layout.json'))
 async def drag(name,delta=(65,50),handle=None,local=(35,20),ctrl=False,free_cursor=True,expect_move=True):
  nonlocal d
  d=focus()
  # In Play mode, Left Alt frees the cursor and wakes adaptive HUD groups for dragging.
  alt_held=free_cursor and snap()['session']['state']=='Play'
  if alt_held:
   key(d,'Alt_L',True);await asyncio.sleep(.25)
  try:
   els=await layout();e=els[name];assert e['visible'],(name,e)
   rect=e['bounds'];grab=els[handle]['bounds'] if handle else rect
   pos=(grab[0]+grab[2]/2,grab[1]+grab[3]/2) if handle else (grab[0]+local[0],grab[1]+local[1])
   start=screen_point(pos,els);end=screen_point((pos[0]+delta[0],pos[1]+delta[1]),els)
   before=snap();xtest.fake_input(d,X.MotionNotify,x=start[0],y=start[1]);d.sync();await asyncio.sleep(.1)
   if ctrl:
    key(d,'Control_L',True);await asyncio.sleep(.15)
    if os.environ.get('ATHEN_UI_XVFB'):await c.command({'action':'uiSnapshot'})
   xtest.fake_input(d,X.ButtonPress,1);d.sync();await asyncio.sleep(.08)
   if os.environ.get('ATHEN_UI_XVFB'):await c.command({'action':'uiSnapshot'})
   try:
    steps=4 if os.environ.get('ATHEN_UI_XVFB') else 12
    for i in range(1,steps+1):
     t=i/steps;xtest.fake_input(d,X.MotionNotify,x=int(start[0]+(end[0]-start[0])*t),y=int(start[1]+(end[1]-start[1])*t));d.sync();await asyncio.sleep(.025)
     if os.environ.get('ATHEN_UI_XVFB'):await c.command({'action':'uiSnapshot'})
   finally:
    xtest.fake_input(d,X.ButtonRelease,1);d.sync()
    if ctrl:key(d,'Control_L',False)
   await asyncio.sleep(.3)
   after=snap();new=(await layout())[name]['bounds']
  finally:
   if alt_held:key(d,'Alt_L',False);await asyncio.sleep(.15)
  moved=math.dist(rect[:2],new[:2])
  if expect_move:
   assert moved>15,(name,'did not move',rect,new)
  else:
   assert moved<4,(name,'expected held in place but moved',rect,new)
  assert after['session']['state']==before['session']['state'],(name,'drag activated a button')
  for field in ['yaw','pitch']:assert abs(before['camera'][field]-after['camera'][field])<.2,(name,'camera moved')
  assert math.dist(before['player']['position'],after['player']['position'])<.05,(name,'player moved')
  checks.append({'window':name,'ctrl':ctrl,'expectMove':expect_move,'before':rect,'after':new,'cameraAndPlayerStable':True})
  (Q/'report.json').write_text(json.dumps({'complete':False,'checks':checks},indent=2))
  print('PASS:',('drag' if expect_move else 'held'),name,'with Ctrl' if ctrl else '',flush=True)
  return new
 d=None;c=None
 try:
  await launch();await reset();await capture('default-hotbar')
  els=await layout();slots=[els['slot'+str(i)] for i in range(1,11)]
  # Ocular HUD (24 Nov 2026): 10 enabled slots, 2 wider weapon slots (82x70) + 8 item slots (62x70).
  assert all(s['visible'] and s['enabled'] and s['bounds'][2]>40 and s['bounds'][3]>40 for s in slots),[s['bounds'] for s in slots]
  assert all(abs(s['bounds'][3]-slots[0]['bounds'][3])<2 for s in slots),[s['bounds'] for s in slots]
  assert slots[0]['bounds'][2]>=slots[2]['bounds'][2],[s['bounds'] for s in slots]
  if os.environ.get('ATHEN_UI_CHECK_STAGE')=='finish':
   checks=json.loads((Q/'report.json').read_text())['checks']
  else:
   # Movable HUD groups in Play (Alt frees cursor; Ctrl-drag moves quickbar from a live slot without opening a menu).
   await drag('quickbar',(-70,-120),handle='slot5',ctrl=True);assert snap()['session']['state']=='Play';await reset()
   for name,delta,local in [('identity',(120,130),(100,42)),('compass',(-120,150),(150,22)),('objective-box',(140,120),(90,28))]:
    await drag(name,delta,local=local);await reset()
   # Personal apps (Inventory, Journal) are hosted on the Anchor workspace (held in place); Paused is a system screen
   # held in place per VERIFY-1 Q2 default (CityHud.ShouldHoldModal).
   for shortcut,state in [('Tab','Inventory'),('j','Journal'),('Escape','Paused')]:
    await tap(shortcut);await asyncio.sleep(.5)
    assert snap()['session']['state']==state,(shortcut,snap()['session']['state'])
    assert snap().get('hud',{}).get('modalHeld') is True,(state,'modal not held')
    if state in ('Inventory','Journal'):
     assert snap().get('anchor',{}).get('modalHosted') is True,(state,'modal not hosted on the Anchor')
     await capture('opened-'+state.lower());await tap('Escape');await reset();continue
    await drag('modal',(-210,-60),local=(160,38),free_cursor=False,expect_move=False)
    await capture('held-'+state.lower());await tap('Escape');await reset()
  await reset()
  for name,delta,kw in [('identity',(220,150),dict(local=(100,42))),('quickbar',(100,-170),dict(handle='slot5',ctrl=True))]:
   await drag(name,delta,**kw)
  expected={n:(await layout())[n]['bounds'] for n in ['identity','quickbar']}
  await capture('custom-layout');await c.command({'action':'quit'});await asyncio.to_thread(p.wait,10)
  await launch(restart=True)
  # Hold Alt briefly so adaptive HUD wakes both groups before measuring persisted bounds.
  key(d,'Alt_L',True);await asyncio.sleep(.25)
  try:els=await layout()
  finally:key(d,'Alt_L',False)
  for name,b in expected.items():assert math.dist(b[:2],els[name]['bounds'][:2])<2,(name,'position did not persist',b,els[name]['bounds'])
  await capture('restored-layout')
  for width,height in [(1280,720),(1024,768)]:
   await c.command({'action':'resize','width':width,'height':height});await asyncio.sleep(.8);d=focus()
   if snap()['session']['state']=='Paused':await tap('Escape')
   key(d,'Alt_L',True);await asyncio.sleep(.25)
   try:els=await layout()
   finally:key(d,'Alt_L',False)
   root=els['hud']['bounds']
   for name in ['identity','quickbar']:
    x,y,w,h=els[name]['bounds'];assert x>=0 and y>=0 and x+w<=root[2]+1 and y+h<=root[3]+1,(width,name,'offscreen',els[name]['bounds'],root)
   await capture(f'custom-{width}x{height}')
  await reset();await c.command({'action':'quit'});await asyncio.to_thread(p.wait,10)
  log=(Q/'Player.log').read_text();assert 'Exception:' not in log and 'NullReference' not in log and 'Unknown pseudo' not in log
  report={'complete':True,'hotbarSlots':10,'checks':checks,'modalsHeld':True,'persistenceAcrossRestart':True,'clampedToScreen':True,'resetUi':True,'responsive':[[1920,1080],[1280,720],[1024,768]]}
  (Q/'report.json').write_text(json.dumps(report,indent=2));print('PASS: Ocular hotbar, HUD group dragging, held modals, persistence across restart, reset-ui and responsive layouts.')
 finally:
  if d is not None:
   for k in ('Alt_L','Control_L'):
    try:key(d,k,False)
    except Exception:pass
  if p and p.poll() is None:p.terminate();p.wait(timeout=10)
asyncio.run(main())
