"""Native household and resident audition, separate from frame-time sampling."""
import json,math,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

NAMES={'CourtyardGrower','CourtyardMender','CourtyardBoy','CourtyardGirl'}
def actors():
    qa.cmd('actorSnapshot');return {a['name']:a for a in qa.read('actors.json') if a['name'] in NAMES}

def body():
    I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person()
    I.follow('residential_court');qa.cmd('cameraPitch',pitch=12)
    route=[('court_front',-9,-55),('west_households',-14.1,-55.5),('west_balcony_approach',-14.1,-60.8),('under_west_balcony',-15.5,-60.75),('balcony_exit',-14.1,-60.8),('west_garden',-13.7,-63.6),('court_clear_path',-9,-63),('rear_bench_approach',-7.1,-69.5)]
    if os.environ.get('RESIDENTIAL_SHARED_TABLE')=='1':
        # The inhabited east court now has a communal table. Walk around it
        # using real inputs rather than aiming a straight diagonal through it.
        route += [('table_west_rear',-8,-69.6),('table_west_front',-8,-60.6),('table_east_front',-3.4,-60.6)]
    route += [('east_households',-3.4 if os.environ.get('RESIDENTIAL_SHARED_TABLE')=='1' else -4,-63),('room_approach',-6,-58)]
    for name,x,z in route:
        R.walk(name,x,z)
    R.room_checks()
    qa.goto('residential_court');qa.view('cam_residential_children');time.sleep(1)
    first=actors();ok(set(first)==NAMES,'all four new residents exist',list(first))
    for name,a in first.items():
        ok(a['rendererCount']==2,name+' has near/far renderers',a['rendererCount'])
        low,high=a['meshLow'],a['meshHigh'];expected=1.23 if name=='CourtyardBoy' else 1.37 if name=='CourtyardGirl' else 1.67 if name=='CourtyardGrower' else 1.78
        ok(high-low<expected+.45 and high-low>expected-.4,name+' keeps intended human/child scale through its current pose',dict(low=low,high=high,expected=expected))
    observed={n:[] for n in NAMES};seen_play=set();seen_walk=set()
    deadline=time.monotonic()+55
    while time.monotonic()<deadline:
        snap=actors()
        for name,a in snap.items():
            observed[name].append(a)
            if name in ('CourtyardBoy','CourtyardGirl'):
                if a['CurrentClip'].endswith('_play'):seen_play.add(name)
                if a['CurrentClip'].endswith('_walk'):seen_walk.add(name)
        # The grower has an authored 18-second work stop. The children's shorter
        # cycle alone can finish before she takes her next step.
        gp=[a['position'] for a in observed['CourtyardGrower']]
        grower_travel=max((math.hypot(a[0]-b[0],a[2]-b[2]) for a in gp for b in gp),default=0)
        if len(seen_play)==2 and len(seen_walk)==2 and len(observed['CourtyardBoy'])>=10 and grower_travel>.6:break
        time.sleep(1.3)
    (S.OUT/'courtyard-resident-motion.json').write_text(json.dumps(observed,indent=1))
    for name in NAMES:
        times=[a['clipTime'] for a in observed[name]];ok(max(times)-min(times)>.1,name+' animation advances',dict(min=min(times),max=max(times)))
        if name!='CourtyardMender':
            positions=[a['position'] for a in observed[name]];travel=max(math.hypot(a[0]-b[0],a[2]-b[2]) for a in positions for b in positions)
            ok(travel>.6,name+' moves on its courtyard route',travel)
            ok(all(-15<a[0]<-9.8 and -69.2<a[2]<-60.5 for a in positions),name+' stays beside the through path',positions)
    for name in ('CourtyardBoy','CourtyardGirl'):
        ok(name in seen_walk and name in seen_play,name+' alternates walking and play',dict(walk=name in seen_walk,play=name in seen_play))
        land=[a['meshLow'] for a in observed[name] if a['CurrentClip'].endswith('_walk')]
        ok(land and min(land)>-.06 and max(land)<.08,name+' walking soles stay near paving',land)
    # Moving pictures are captured after diagnostics, so their mesh scans cannot interrupt the observed motion.
    video=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'children-playing.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
    time.sleep(18);video.communicate(b'q',timeout=20);ok(video.returncode==0,'native resident motion video recorded')
    for hour in (13.0,20.5):
        I.at(hour)
        for camera in ('court','overview','balcony_west','balcony_east','children','adults'):
            qa.goto('residential_court');qa.view('cam_residential_'+camera);time.sleep(1)
            I.shot('household-'+camera+'-'+I.hour_tag(hour))

if __name__=='__main__':S.run(body)
