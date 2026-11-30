"""Measure a loaded standing start using a real fitted-save record and real freight-save record."""
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time
root=Path('/home/teknetik/code/ao2-mule-workshop')
state=Path.home()/'.local/state/ward-programme/mule-workshop'
sys.path[:0]=[str(root/'unity/tools'),str(state)]
import interface_qa as I
from workshop_mule_inputs import install_inputs
S=I.S
qa=I.qa
I.PARK_PIXEL=(635,180)
S.full_condition=lambda:None
launch=qa.launch
def launch_private(*args,**kwargs):
    video=dict(kwargs.pop('video',None) or {})
    video.update(width=640,height=360,windowMode=0,textureLimit=2,renderPercent=50,shadows=0,antiAliasing=1,postProcessing=False,vSync=False)
    return launch(*args,video=video,**kwargs)
def menu(timeout=160):
    qa.wait(lambda:qa.state()=='MainMenu',timeout,what='private software-rendered Main Menu')
    qa.focus();qa.cmd('setActive',prefix='Texture streaming probe',active=False)
qa.launch=launch_private
qa.wait_menu=menu
install_inputs(qa,lambda:None)
def require(condition,label,detail=None):
    if not S.ok(condition,label,detail):raise AssertionError(label)
def vehicle():
    qa.cmd('vehicleState')
    return qa.read('vehicle-state.json')
def check_settings():
    qa.cmd('settingsSnapshot')
    actual=qa.read('settings.json');env=qa.read('environment.json');video=actual['video']
    require('llvmpipe' in env['gpu'].lower() and env['api']=='OpenGLCore','Unity reports the private software OpenGL renderer',env)
    require((env['width'],env['height'],video['width'],video['height'])==(640,360,640,360)
            and video['renderPercent']==50 and abs(actual['renderScale']-.5)<.001
            and actual['textureLimit']==video['textureLimit']==2 and actual['msaa']==video['antiAliasing']==1
            and actual['shadowDistance']==video['shadows']==0 and not actual['postProcessing'] and not video['postProcessing'],
            'Unity applied the declared resolution, render scale, mip limit, antialiasing, shadows and post-processing',actual)

def load_sample(s,index,mass):
    v=s['vehicle'];m=s['mission'];clear=v['clearance'];wheels=v['wheels']
    crate=next(c for c in m['crates'] if c['index']==index)
    socket=next(c for c in m['cargoSockets'] if c['index']==index)
    error=math.dist(crate['position'],socket['position'])
    assert v['motorUpgraded'] and v['pullBonusPercent']==20 and abs(v['condition']-100)<.01
    assert m['loadedCount']==1 and abs(m['loadedMassKg']-mass)<.001 and mass>0 and crate['onVehicle'] and error<.02
    assert len(wheels)==4 and v['groundedWheelCount']==4 and all(w['grounded'] and w['contactNormal'][1]>=.65 for w in wheels)
    assert clear['bodyOverlapPaths']==[] and clear['minUnderbodyClearance']>=.12
    return dict(frame=s['frame'],torqueNm=[w['driveTorque'] for w in wheels],throttle=v['throttle'],condition=v['condition'],
                loadedMassKg=m['loadedMassKg'],socketIndex=index,socketErrorMetres=error,cratePosition=crate['position'],
                socketPosition=socket['position'],groundedWheels=v['groundedWheelCount'],wheelContacts=[w['contactNormal'] for w in wheels],
                clearanceMetres=clear['minUnderbodyClearance'],bodyOverlaps=clear['bodyOverlapPaths'],speedMps=v['speedMps'])

def check():
    original=Path(os.environ['MULE_WORKSHOP_DRIVE_SAVE'])
    dest=S.OUT/'save';dest.mkdir()
    shutil.copy2(original,dest/'ward-save.json')
    S.report['fixture']=json.loads(Path(__file__).with_name('fixture-receipt.json').read_text())
    I.launch(save=dest)
    qa.wait_menu();qa.release_all();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',85,what='actual Continue restored the fitted save')
    qa.release_all();qa.PARK=I.PARK_PIXEL
    check_settings()
    qa.goto('km_mule_entry')
    s=vehicle();v=s['vehicle'];m=s['mission']
    require(v['motorUpgraded'] and v['pullBonusPercent']==20 and S.snap()['session']['credits']==180,'Continue restored the earned Fine winding and paid balance')
    cargo=next(c for c in m['crates'] if c['onVehicle'])
    index=cargo['index'];mass=m['loadedMassKg']
    initial=load_sample(s,index,mass)
    require(True,'Recorded freight load restored on its actual vehicle socket with four supported tyres',initial)
    qa.face(v['position'][0],v['position'][2]);qa.wait(lambda:'Drive Yard Mule' in (S.snap()['interaction']['prompt'] or ''),10,what='yard cab interaction')
    qa.tap('e')
    limit=time.monotonic()+35
    while time.monotonic()<limit:
        s=vehicle();v=s['vehicle'];driver=v.get('driver') or {}
        if v['occupied'] and driver.get('ready') and not driver.get('transitioning') and driver.get('weight',0)>.99:break
    else:raise AssertionError('Cab did not settle after actual interact key')
    require(True,'Driver entered and settled in the upgraded Mule')
    require(True,'Four supported tyres and a healthy loaded Fine motor before throttle',load_sample(s,index,mass))
    start=v['position'];distance=0;samples=[];frames=set();limit=time.monotonic()+40
    qa.focus();qa.key('w',True)
    try:
        with (S.OUT/'loaded-wheel-torque.jsonl').open('w',buffering=1) as out:
            while time.monotonic()<limit and (distance<2 or len(samples)<2):
                s=vehicle();v=s['vehicle'];m=s['mission']
                distance=math.hypot(v['position'][0]-start[0],v['position'][2]-start[2])
                if v['throttle']<=.1 or s['frame'] in frames:continue
                frames.add(s['frame'])
                row=load_sample(s,index,mass)
                expected=500*v['throttle']*(1+v['pullBonusPercent']/100)*(.55+.45*v['condition']/100)
                assert all(abs(t-expected/4)<.025 for t in row['torqueNm']) and v['occupied'] and distance<8
                row['distanceMetres']=distance
                samples.append(row);out.write(json.dumps(row)+'\n')
    finally:qa.key('w',False)
    require(len(frames)>=2 and distance>=2,'Physical W input moved the loaded Mule at the measured Fine-winding torque',
            dict(distanceMetres=distance,samples=samples,bonusPercent=v['pullBonusPercent']))
    qa.key('space',True)
    try:
        limit=time.monotonic()+15
        while time.monotonic()<limit:
            stopped=vehicle()
            if abs(stopped['vehicle']['speedMps'])<.15 and abs(stopped['vehicle']['throttle'])<.01:break
        else:raise AssertionError('Brake did not stop the test vehicle')
    finally:qa.key('space',False)
    rest=load_sample(stopped,index,mass)
    require(rest['frame']>samples[-1]['frame'] and all(abs(t)<.025 for t in rest['torqueNm']),
            'Loaded Mule stopped under braking with zero applied drive torque',rest)
S.run(check)
