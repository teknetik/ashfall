"""Untimed child motion review from the existing court landmark; no performance claim."""
import os,time,sys,subprocess,traceback,json
from check_ward_population import prepare,population,save,MONITOR_STOP
from interface_qa import S,qa,ok
import interface_qa as I
recording=None
try:
    prepare();state=population('set',total=100)
    qa.goto('residential_court');qa.view('follow');I.first_person();qa.face(-12,-67);qa.pitch(8);time.sleep(2)
    I.shot('children-court-start')
    recording=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],
        '-c:v','libx264','-threads','2','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'children-court-motion.mp4')],
        stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
    trace=[]
    for i in range(16):
        state=population('snapshot');trace.append(state['children']);time.sleep(5)
        if i in (5,11):I.shot('children-court-'+str(i))
        if i==7:qa.face(-8,-69)
    recording.communicate(b'q',timeout=10)
    save('children-trace.json',trace);save('population-final.json',state)
    ok(recording.returncode==0,'child motion review video captured')
    ok(state['actual']==100 and len(state['children'])==2,'100-person child review retains census')
    I.at(20.5);qa.face(-12,-67);time.sleep(3);I.shot('children-court-night')
except Exception as e:
    S.report['error']=traceback.format_exc();ok(False,'child visual review completed',str(e))
finally:
    MONITOR_STOP.set()
    if recording and recording.poll() is None:
        try:recording.communicate(b'q',timeout=5)
        except Exception:recording.kill()
    try:qa.release_all()
    except Exception:pass
sys.exit(S.finish())
