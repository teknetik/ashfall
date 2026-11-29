"""Private-display startup adapter. Retries mapping only this test player's PID.
The game/input assertions remain in the original driver, with no gameplay changes.
"""
import os,sys,time,runpy
from pathlib import Path
source=Path(os.environ['ATHEN_TEST_SCRIPT']).resolve();sys.argv[0]=str(source);sys.path.insert(0,str(source.parent))
sys.path.insert(0,'/home/teknetik/code/ao2/unity/tools')
import interface_qa as I
qa=I.qa
if os.environ.get('KGR_QA_TEXTURE_LIMIT'):
 original_launch=qa.launch
 def launch(*args,**kwargs):
  video=dict(kwargs.pop('video',None) or {});video['textureLimit']=int(os.environ['KGR_QA_TEXTURE_LIMIT']);video['renderPercent']=int(os.environ.get('WARD_QA_RENDER_PERCENT','100'));kwargs['video']=video
  return original_launch(*args,**kwargs)
 qa.launch=launch
old_wait_menu=qa.wait_menu
def wait_menu(*args,**kwargs):
 result=old_wait_menu(*args,**kwargs)
 if os.environ.get('ATHEN_TEXSTREAM_PROBE')=='1':qa.cmd('setActive',prefix='Texture streaming probe',active=False)
 return result
qa.wait_menu=wait_menu
original=qa.window

def window():
 end=time.monotonic()+15
 while True:
  try:return original()
  except RuntimeError as e:
   if 'player window not found' not in str(e) or time.monotonic()>end:raise
   from Xlib import X
   d=qa._display()
   for w in d.screen().root.query_tree().children:
    try:
     p=w.get_full_property(d.intern_atom('_NET_WM_PID'),X.AnyPropertyType)
     if p is not None and int(p.value[0])==qa.pid():w.map();d.sync()
    except Exception:pass
   time.sleep(.2)
qa.window=window
runpy.run_path(str(source),run_name='__main__')
