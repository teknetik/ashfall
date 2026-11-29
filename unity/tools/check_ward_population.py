"""Opt-in standalone population trial. Counts are total Ward NPCs, excluding hero/enemies.
Raw frame samples and population scans are deliberately taken at separate times.
Texture resolution is explicitly recorded per run; no distance AI throttling or animation-rate reduction.
"""
import json,math,os,time,uuid,hashlib,traceback,sys,subprocess,threading
from pathlib import Path
import interface_qa as I
from interface_qa import S,qa,ok
from profile_vehicle_increment import distribution

ROWS=[]
MONITOR_STOP=threading.Event()
RECORDERS=[]
def save(name,data):
    (S.OUT/name).write_text(json.dumps(data,indent=2)+'\n')

def monitor_memory():
    """Read exact QA process/cgroup counters at1Hz; no driver calls inside profiles."""
    proc=Path('/proc')/str(qa.pid())
    with (S.OUT/'process-memory.jsonl').open('w') as output:
        while not MONITOR_STOP.is_set():
            row=dict(utc=time.time(),pid=qa.pid())
            try:
                args=proc.joinpath('cmdline').read_bytes().split(b'\0');i=args.index(b'--athen-qa')
                assert Path(os.fsdecode(args[i+1])).resolve()==qa.RUN.resolve()
                cg=proc.joinpath('cgroup').read_text().split('0::',1)[1].strip();root=Path('/sys/fs/cgroup')/cg.lstrip('/')
                row['cgroup']=cg
                for key in ['memory.current','memory.peak','memory.swap.current','memory.swap.peak','memory.events','memory.high','memory.max']:
                    text=(root/key).read_text().strip()
                    row[key]={k:int(v) for k,v in (line.split() for line in text.splitlines())} if key=='memory.events' else int(text) if text.isdigit() else text
                row['process']={k:v.strip() for line in proc.joinpath('status').read_text().splitlines() if ':' in line for k,v in [line.split(':',1)] if k in ['VmRSS','VmHWM','VmSwap']}
            except (OSError,ValueError,AssertionError,IndexError) as e:row['unavailable']=str(e)
            output.write(json.dumps(row)+'\n');output.flush();MONITOR_STOP.wait(1)

def population(action,**fields):
    command=dict(action=action,id=uuid.uuid4().hex,**fields)
    path=qa.RUN/'population-command.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(command));tmp.replace(path)
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        try:
            value=json.loads((qa.RUN/'population-state.json').read_text())
            if value.get('id')==command['id']:
                if not value['success']:raise AssertionError(value.get('error'))
                return value['state']
        except (FileNotFoundError,json.JSONDecodeError):pass
        time.sleep(.08)
    raise TimeoutError('Population fixture did not acknowledge '+str(command))

def measure(label,work):
    started=time.time()
    qa.cmd('profileStart')
    try:work()
    finally:qa.release_all();qa.cmd('profileStop')
    frames=qa.read('profile.json');save(label+'-frames.json',frames);summary,hitches=distribution(frames)
    save(label+'-hitches.json',hitches)
    # Recorder validity is recorded in environment.json. Preserve raw timing fields;
    # report CPU medians only when that recorder is available. GPU is not certified.
    env=qa.read('environment.json')
    for raw,valid,key in [('mainMs','mainThreadCounter','cpuMainMedianMs'),('renderMs','renderThreadCounter','cpuRenderMedianMs')]:
        values=sorted(f[raw] for f in frames if isinstance(f.get(raw),(int,float)) and math.isfinite(f[raw]))
        summary[key]=values[len(values)//2] if env.get(valid) and values else None
    row=dict(label=label,startUtc=started,endUtc=time.time(),summary=summary);ROWS.append(row);save(label+'-summary.json',row);save('profiles.json',ROWS)
    print('PROFILE',label,json.dumps(summary),flush=True)

VIEWS=[('oa_hill','cam_hill'),('basic_general','cam_avenue'),('karaveen_spine','cam_kav_trade'),
       ('west_gate','cam_routine_children'),('karaveen_spine','cam_frt_arrival'),
       ('seed_court','cam_wrk_shop'),('karaveen_spine','cam_grw_street')]

def prepare():
    assert os.environ.get('ATHEN_POPULATION_TRIAL')=='1'
    I.launch();qa.wait_menu();qa.release_all();qa.activate('continue-game');qa.wait(lambda:qa.state()=='Play',60,what='Play')
    threading.Thread(target=monitor_memory,daemon=True).start()
    qa.release_all();time.sleep(1);S.full_condition();I.at(float(os.environ.get('POPULATION_HOUR','13')))
    qa.cmd('resize',width=1920,height=1080)
    # The streaming probe applies the requested budget once; its scans then stop.
    if os.environ.get('ATHEN_TEXSTREAM_PROBE')=='1':
        qa.cmd('setActive',prefix='Texture streaming probe',active=False)
    qa.cmd('settingsSnapshot');settings=qa.read('settings.json');save('settings.json',settings)
    expected_limit=int(os.environ.get('POPULATION_TEXTURE_LIMIT','0'));assert expected_limit in (0,1)
    assert settings['textureLimit']==expected_limit,settings
    assert settings['renderScale']==1,settings
    assert settings['vSync']==0 and settings['frameLimit']==-1,settings
    assert S.snap()['width']==1920 and S.snap()['height']==1080
    save('environment.json',qa.read('environment.json'))
    identity=Path(qa.EXE).parent/'POPULATION-TRIAL-IDENTITY.json'
    if identity.exists():save('candidate-identity.json',json.loads(identity.read_text()))
    save('contract.json',dict(hour=float(os.environ.get('POPULATION_HOUR','13')),views=VIEWS,
         sequence=os.environ.get('POPULATION_SEQUENCE','0,25,0,50,0,100,0'),resolution=[1920,1080],
         mipmapLimit=expected_limit,streamingBudgetMB=os.environ.get('ATHEN_TEXSTREAM_BUDGET'),
         helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         exe=str(qa.EXE),runtimeSha256=hashlib.sha256((Path(qa.EXE).parent/'AthenHill_Data/Managed/AthenHill.Runtime.dll').read_bytes()).hexdigest(),populationScope='unique people by actor root, including Ward gate posts; player and enemies excluded',
         animation='original assets and normal playback; offscreen renderer culling retained',
         routineSimulation='every frame at all distances',gpuTimingAvailable=False))

def body():
    prepare();phase=os.environ.get('POPULATION_PHASE','profile')
    if phase=='behaviour':return behaviour()
    sequence=[int(x) for x in os.environ.get('POPULATION_SEQUENCE','0,25,0,50,0,100,0').split(',')]
    for index,total in enumerate(sequence):
        state=population('set',total=total);time.sleep(12)
        state=population('snapshot');tag='%02d-n%d'%(index,state['actual']);save(tag+'-population-before.json',state)
        assert state['actual']==(state['baseline'] if total==0 else total),state
        assert len({p['root'] for p in state['existing']})==state['baseline'],state
        assert len({r['identity'] for r in state['residents']})==state['added'],state
        assert state['activeRoutines']==state['added'],state
        ok(True,tag+' exact population established',dict(total=state['actual'],baseline=state['baseline'],added=state['added'],zones=state['zones']))
        for landmark,camera in VIEWS:
            qa.goto(landmark);qa.view(camera);time.sleep(3)
            measure(tag+'-'+camera,lambda:time.sleep(6))
        # Ordinary W-key traversal through the avenue and arrival yard, with fixed
        # follow-camera settings. No entity/mesh scans occur inside frame samples.
        for zone,landmark,route in [('core','west_gate',[(43,0),(20,0),(13,0),(13,12),(13,0),(43,0)]),
                                    ('yard','karaveen_spine',[(80,0),(80,20),(80,0)])]:
            qa.goto(landmark);qa.view('follow');I.third_person(boom=4.2);qa.pitch(12)
            x,z=route[0];qa.walk_to(x,z,tol=.3,timeout=55,run=False);time.sleep(4)
            def walk():
                for x,z in route[1:]:qa.walk_to(x,z,tol=.35,timeout=60,run=False)
            measure(tag+'-'+zone+'-walk',walk)
        end=population('snapshot');save(tag+'-population-after.json',end)
        qa.cmd('memorySnapshot');save(tag+'-memory.json',qa.read('memory.json'))
        moved=sum(r['Travelled']>.5 for r in end['residents'])
        journeys=sum(r['CompletedJourneys'] for r in end['residents'])
        ok(not state['added'] or moved>=state['added']*.8,tag+' at least80pct of added residents move',dict(moved=moved,added=state['added'],journeys=journeys))
    qa.cmd('settingsSnapshot');end_settings=qa.read('settings.json')
    assert end_settings['video']==json.loads((S.OUT/'settings.json').read_text())['video']
    assert end_settings['textureLimit']==int(os.environ.get('POPULATION_TEXTURE_LIMIT','0')) and end_settings['renderScale']==1

def behaviour():
    state=population('set',total=100);save('population-start.json',state)
    assert len({p['root'] for p in state['existing']})==state['baseline'] and state['actual']==100
    def record(name):
        process=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),
            '-i',os.environ['DISPLAY'],'-c:v','libx264','-threads','2','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/(name+'.mp4'))],
            stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/(name+'-video.log')).open('w'))
        RECORDERS.append(process);return process
    qa.goto('west_gate');qa.view('cam_mule_workers');recording=record('finite-delivery-and-empty-return')
    trace=[];started=time.monotonic();deadline=started+float(os.environ.get('POPULATION_SOAK_SECONDS','360'));child_recorded=False
    while time.monotonic()<deadline:
        state=population('snapshot');trace.append(state);save('behaviour-trace.json',trace)
        elapsed=time.monotonic()-started
        if recording and elapsed>75 and not child_recorded:
            recording.communicate(b'q',timeout=15);ok(recording.returncode==0,'finite delivery motion video captured')
            qa.goto('residential_court');qa.view('cam_routine_children');recording=record('children-destination-choices');child_recorded=True
        elif recording and child_recorded and elapsed>150:
            recording.communicate(b'q',timeout=15);ok(recording.returncode==0,'children routine motion video captured');recording=None
        time.sleep(5)
    residents=state['residents'];children=state['children'];workers=state['workers']
    ok(len(residents)==state['added'],'100-NPC population survives soak',dict(actual=state['actual'],added=len(residents)))
    ok(sum(r['CompletedJourneys']>=2 for r in residents)>=len(residents)*.8,'at least80pct complete multiple purposeful journeys',
       dict(completed=sum(r['CompletedJourneys']>=2 for r in residents),total=len(residents)))
    ok(len(children)==2 and all(c['CompletedJourneys']>=2 for c in children),'both children choose multiple destinations',children)
    ok(all(c['PlayActions']>=1 for c in children),'both children perform intermittent single play actions',children)
    ok(all(w['placements']==1 and w['stage']=='AwaitingCargo' for w in workers),'workers leave delivered freight in place and wait for new cargo',workers)
    save('population-final.json',state)
    # Captures/encoding are separate from the measured performance runs.
    for landmark,camera in VIEWS:
        qa.goto(landmark);qa.view(camera);time.sleep(2);I.shot(camera)

if __name__=='__main__':
    try:body()
    except Exception as e:S.report['error']=traceback.format_exc();ok(False,'population trial completed',str(e))
    finally:
        MONITOR_STOP.set()
        for recorder in RECORDERS:
            if recorder.poll() is None:
                try:recorder.communicate(b'q',timeout=10)
                except Exception:recorder.kill()
        try:qa.release_all()
        except Exception:pass
    sys.exit(S.finish())
