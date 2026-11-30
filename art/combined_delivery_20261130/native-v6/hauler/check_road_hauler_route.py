"""Real keyboard forward/reverse route. Static guide is never injected into vehicle poses.
Pursuit controls the rear tandem centre; body origin is2.625m ahead of that point.
A frame-aware controller holds real keys until the next observed game frame.
Functional evidence only: polling/controller instrumentation is not a performance run.
"""
from pathlib import Path
import math,json,time
import check_road_hauler as R
I,S,qa,K=R.I,R.S,R.qa,R.K
CONTROL=[]
def clamp(v,a,b):return min(b,max(a,v))
def angle(v):return math.atan2(v[0],v[1])
def wrap(v):return (v+math.pi)%(2*math.pi)-math.pi
class Keys:
    def __init__(self,direction):
        self.direction=direction;self.held=set();self.last_frame=None;self.last_seconds=None;self.dt=.1;self.steer_debt=0.;self.pending_axis=0;self.crawl_mode=False;self.crawl_settled=0;self.motor_pulse=False
    def start(self):qa.release_all();qa.focus()
    def close(self):qa.release_all();self.held=set()
    def update(self,s,desired,goal,crawl=False):
        if s['frame']==self.last_frame:return None
        seconds=s['seconds'];v=s['vehicle']
        if self.last_seconds is not None:self.dt=clamp(seconds-self.last_seconds,.02,1/3)
        self.last_seconds=seconds;self.last_frame=s['frame']
        # Actual adjacent-frame replay fits the previous command, not the one
        # just submitted: MAE .00746 versus .26317. Forecast that pending axis
        # first, then choose the next real key over the delayed horizon.
        actual=v['steering'];step=1.5*self.dt
        pending_end=actual+clamp(self.pending_axis-actual,-step,step)
        def forecast(axis):
            end=pending_end+clamp(axis-pending_end,-step,step)
            moving=abs(end-pending_end)/1.5
            # Vehicle yaw integrates steering through each fixed step. Target
            # the interval average, preserving the endpoint in diagnostics.
            average=((pending_end+end)*.5*moving+axis*(self.dt-moving))/self.dt
            return end,average
        target=clamp(desired+self.steer_debt,-1,1)
        axis=min((-1,0,1),key=lambda x:(abs(forecast(x)[1]-target),abs(x)))
        predicted,average=forecast(axis)
        self.steer_debt=clamp(self.steer_debt+desired-average,-step,step)
        wanted=set(['d']if axis>0 else ['a']if axis<0 else [])
        speed=abs(v['speedMps'])
        if crawl:
            # Exactly one observed-frame motor pulse, followed by real Space
            # until two measured stopped/braked frames drain the pending key.
            # Never changes simulation delta, physical acceleration or poses.
            if not self.crawl_mode:self.crawl_settled=0
            if self.motor_pulse:self.crawl_settled=0
            elif speed<.03 and v['mechanisms']['brake']>.95:self.crawl_settled+=1
            else:self.crawl_settled=0
            self.motor_pulse=self.crawl_settled>=2
            if self.motor_pulse:
                wanted.add('w'if self.direction>0 else's');self.crawl_settled=0
            else:wanted.add('space')
        else:
            self.crawl_settled=0;self.motor_pulse=False
            if speed>goal+.15:wanted.add('space')
            elif speed<goal-.05:wanted.add('w'if self.direction>0 else's')
        self.crawl_mode=crawl;self.pending_axis=axis
        for key in sorted(self.held-wanted):qa.key(key,False)
        for key in sorted(wanted-self.held):qa.key(key,True)
        self.held=wanted
        return dict(simulationStep=self.dt,axis=axis,keys=sorted(wanted),steerDebt=self.steer_debt,pendingSteeringEnd=pending_end,delayedSteeringEnd=predicted,delayedSteeringAverage=average,crawl=crawl,stoppedBrakeFrames=self.crawl_settled,motorPulse=self.motor_pulse)

def follow(rows,direction):
    rows=rows if direction>0 else list(reversed(rows));points=[r['rear']for r in rows];length=[0.]
    for a,b in zip(points,points[1:]):length.append(length[-1]+math.dist(a,b))
    index=0;start=time.monotonic();initial=R.state()['seconds'];last_progress=initial;best=0.;last_frame=None;keys=Keys(direction);keys.start()
    try:
        while time.monotonic()-start<600:
            s=R.safety('route-forward'if direction>0 else 'route-reverse')
            if s['seconds']-initial>160:raise AssertionError('Route exceeded160simulation seconds')
            if s['frame']==last_frame:
                time.sleep(.05);continue
            last_frame=s['frame'];v=s['vehicle'];p=v['position'];f=v['forward'];norm=math.hypot(f[0],f[2]);fx,fz=f[0]/norm,f[2]/norm
            rear=[p[0]-2.625*fx,p[2]-2.625*fz]
            nearest=min(range(max(0,index-2),min(len(points),index+55)),key=lambda i:math.dist(points[i],rear));index=max(index,nearest)
            cross=math.dist(points[nearest],rear);progress=length[index]
            if progress>best+.05:best=progress;last_progress=s['seconds']
            if s['seconds']-last_progress>8:raise AssertionError('Route stalled for8simulation seconds')
            if cross>.55:raise AssertionError(('rear path error exceeds bounded correction envelope',cross,index,v))
            remaining=length[-1]-progress
            if remaining<.35 and math.dist([p[0],p[2]],rows[-1]['body'])<.5:break
            target=index
            while target<len(points)-1 and length[target]<progress+2.7:target+=1
            delta=[points[target][0]-rear[0],points[target][1]-rear[1]];distance=max(.3,math.hypot(*delta));alpha=wrap(angle(delta)-angle([fx*direction,fz*direction]))
            if abs(alpha)>math.radians(50):raise AssertionError(('heading correction exceeds route envelope',math.degrees(alpha),index))
            central=math.atan(direction*2*5.275*math.sin(alpha)/distance);desired=clamp(math.degrees(central)/30,-1,1)
            source_index=index if direction>0 else len(rows)-1-index
            # Same source guide in either direction; enter braking well before
            # case1's eight-centimetre nominal clearance at source row128.
            crawl=95<=source_index<=155
            goal=min(.85,max(.35,remaining*.6));input_step=keys.update(s,desired,goal,crawl=crawl)
            CONTROL.append(dict(frame=s['frame'],direction=direction,index=index,rear=rear,cross=cross,remaining=remaining,desiredSteering=desired,actualSteering=v['steering'],goalSpeed=goal,actualSpeed=v['speedMps'],inputStep=input_step,sourceIndex=source_index,bodyYaw=v['yaw'],guideYaw=rows[index]['yaw'],headingErrorDegrees=math.degrees(wrap(math.radians(v['yaw']-rows[index]['yaw'])))))
            time.sleep(.035)
        else:raise AssertionError('Route exceeded600wall-second CPU bound')
    finally:keys.close();K.brake()
    s=R.safety('route-end');R.check(math.dist([s['vehicle']['position'][0],s['vehicle']['position'][2]],rows[-1]['body'])<.65,'actual keyboard route endpoint reached',s['vehicle']);return s

def body():
    K.I=I;K.S=S;K.qa=qa;K.ok=I.ok;K.read_state=R.state;K.safety_sample=R.safety
    I.launch();R.start_continue();R.settings_check();I.at(13);qa.view('follow');qa.goto('km_dispatch');R.safety('initial')
    qa.walk_to(80,0,tol=.4,timeout=35,run=False);qa.walk_to(80,-2.7,tol=.3,timeout=20,run=False);R.boarding();R.steering_check()
    rows=json.loads(Path(__file__).with_name('survey-path.json').read_text())['rows'];start=R.state()['vehicle'];R.check(math.dist([start['position'][0],start['position'][2]],rows[0]['body'])<.25,'route begins at authored supported bay')
    follow(rows,1);follow(rows,-1);s=R.state();R.check(abs(s['vehicle']['condition']-start['condition'])<.01,'bidirectional route adds no collision wear')

def main():
    def run():
        try:body()
        finally:
            qa.release_all();(S.OUT/'hauler-route-trace.json').write_text(json.dumps(R.TRACE,indent=2)+'\n');(S.OUT/'hauler-keyboard-controller.json').write_text(json.dumps(CONTROL,indent=2)+'\n');S.stop();R.review_logs()
    S.run(run)
if __name__=='__main__':main()
