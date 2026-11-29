"""Native visual-only lookbook, after profiles and before promotion/integrity.

Run through the owner's native.sh with ATHEN_TEXSTREAM_PROBE=1 and
ATHEN_TEXSTREAM_BUDGET=3072. Twelve original 1920x1080 PNGs: six saved cameras
at 13:00/20:30. Only private initial-save, visual staging, clock and saved-camera
selection; no graphics-settings changes, performance sampling or video encoding.
"""
import json
import os
import time

I = S = qa = None
VIEWS = (
    ('cam_mule_dispatch','km_dispatch'),
    ('cam_mule_workers','km_workers'),
    ('cam_mule_receiving','km_receiving'),
    ('cam_hill','west_gate'),
    ('cam_avenue','west_gate'),
    ('cam_gate','west_gate'),
)
HOURS = (13.,20.5)


def require(value,label,detail=None):
    if not S.ok(bool(value),label,detail):raise AssertionError(label)


def save_json(name,value):
    (S.OUT/name).write_text(json.dumps(value,indent=2)+'\n')


def streaming():
    def latest():
        try:
            lines=(qa.RUN/'texture-streaming.jsonl').read_text().splitlines()
            return json.loads(lines[-1]) if lines else None
        except (FileNotFoundError,IndexError,json.JSONDecodeError):return None
    value=qa.wait(latest,5,what='applied private texture-streaming target')
    settings=value['global']
    require(settings['active'] is True and abs(settings['budgetMB']-3072)<.1,
            'native lookbook uses active private 3072 MB streaming target',settings)
    require(settings['mipmapLimit']==0,'native lookbook preserves global mipmap limit zero',settings)
    save_json('streaming-applied.json',value)
    qa.cmd('setActive',prefix='Texture streaming probe',active=False)
    require(qa.read('set-active.json')['changed']==1,'periodic diagnostic scans stop after budget verification')


def body():
    require(os.environ.get('ATHEN_TEXSTREAM_PROBE')=='1' and os.environ.get('ATHEN_TEXSTREAM_BUDGET')=='3072'
            and os.environ.get('ATHEN_TEXSTREAM_OFF')!='1','wrapper supplies the private streaming environment')
    I.launch();qa.wait_menu();qa.focus();qa.tap('Return')
    qa.wait(lambda:qa.state()=='Play',60,what='lookbook player reaches Play')
    qa.release_all();time.sleep(1)
    require(S.snap()['width']==1920 and S.snap()['height']==1080,'native launch resolution is 1920x1080')
    streaming();qa.cmd('settingsSnapshot');settings=qa.read('settings.json')
    require(settings['textureLimit']==0,'native settings retain source-texture mipmap limit zero')
    save_json('settings-start.json',settings);save_json('environment.json',qa.read('environment.json'))
    contract=dict(executable=str(qa.EXE),hours=list(HOURS),views=[dict(camera=camera,stagingLandmark=landmark) for camera,landmark in VIEWS],
                  resolution=[1920,1080],settleSeconds=1,originalNativePNGs=True,graphicsSettingsChanged=False,
                  privateStreamingTargetMB=3072,mipmapLimit=0,periodicTextureScans=False,
                  performanceQualification=False,videoEncoding=False,gpuTimingClaims=False,
                  residencyLimit='A private target and mipmap limit zero do not certify full-resolution residency every frame.')
    S.report['lookbookContract']=contract;save_json('lookbook-contract.json',contract)
    for hour in HOURS:
        I.at(hour)
        for camera,landmark in VIEWS:
            qa.goto(landmark);qa.view(camera);time.sleep(1)
            observed=S.snap();name=camera+'-'+I.hour_tag(hour)
            require(observed['width']==1920 and observed['height']==1080,name+' render resolution retained')
            result=I.shot(name,layout=False,savedCamera=camera,stagingLandmark=landmark,hour=hour,
                          settleSeconds=1,performanceQualification=False,
                          observedPlayer=observed['player'],observedCamera=observed['camera'])
            require(bool(result) and result['size']==(1920,1080),name+' original native PNG saved',result)
    qa.cmd('settingsSnapshot');end=qa.read('settings.json');save_json('settings-end.json',end)
    require(end['video']==settings['video'] and end['textureLimit']==settings['textureLimit'],
            'graphics settings unchanged across all twelve native views')
    manifest=S.report.get('manifest',[])
    require(len(manifest)==12 and all(row.get('captured') for row in manifest),'all twelve native views captured')
    save_json('lookbook-manifest.json',manifest)


def main():
    global I,S,qa
    import interface_qa as interface
    I=interface;S=I.S;qa=I.qa
    S.run(body)


if __name__=='__main__':main()
