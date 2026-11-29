"""Original Yard Mule native media, with audio isolated to this test player.

Run through the programme owner's locked/capped native.sh, with MULE_CAPTURE=1
and optionally MULE_VIDEO=1. This wrapper invokes the unchanged real-input
check_karaveen_vehicle flow. It creates one temporary null sink, supplies PULSE_SINK
only while launching its player, and records only that sink's monitor. The default
sink, desktop streams and microphones are never selected or changed. All audio
and video are original native output; this is not a performance run.
"""
import array
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import wave


def command(*args):
    return subprocess.check_output(args, text=True, timeout=8).strip()


def owned_streams(streams, player_pid):
    """FMOD can ignore PULSE_SINK; only the exact owned player PID may move."""
    return [stream for stream in streams
            if str(stream.get('properties', {}).get('application.process.id')) == str(player_pid)]


def owned_player_pids(executable, run, proc=Path('/proc')):
    """qa.pid may be the systemd-run parent. Match executable AND private QA path."""
    matches=[]
    for entry in proc.iterdir():
        if not entry.name.isdigit():continue
        try:
            if (entry/'exe').resolve() != executable.resolve():continue
            args=(entry/'cmdline').read_bytes().split(b'\0')
            index=args.index(b'--athen-qa')
            if Path(os.fsdecode(args[index+1])).resolve() != run.resolve():continue
            matches.append(int(entry.name))
        except (OSError, ValueError, IndexError):continue
    return matches


class Capture:
    def __init__(self, out):
        self.out=Path(out);self.sink='yard_mule_audio_'+str(os.getpid())+'_'+uuid.uuid4().hex[:8]
        self.module=None;self.recording=None;self.log=None;self.segment=0
        self.report=dict(complete=False,source='original native Unity audio; private Pulse null-sink monitor',
                         sink=self.sink,defaultSinkChanged=False,desktopOrMicrophoneCaptured=False,
                         maxSegmentSeconds=900,segments=[],cleanupErrors=[])

    def write(self):
        (self.out/'yard-mule-audio-routing.json').write_text(json.dumps(self.report,indent=2)+'\n')

    def open(self):
        self.report['defaultsBefore']=dict(sink=command('pactl','get-default-sink'),
                                           source=command('pactl','get-default-source'))
        self.module=command('pactl','load-module','module-null-sink','sink_name='+self.sink,
                            'sink_properties=device.description=YardMulePrivateQA')
        if not self.module.isdigit():raise RuntimeError('Unexpected Pulse module ID '+self.module)
        self.report['moduleId']=int(self.module);self.write()

    def start(self, qa):
        self.stop_segment()
        deadline=time.monotonic()+35
        player=None;routed=[]
        while time.monotonic()<deadline:
            matches=owned_player_pids(Path(qa.EXE),Path(qa.RUN))
            if len(matches)>1:raise RuntimeError('Ambiguous owned player PIDs: '+str(matches))
            if matches:
                player=matches[0]
                streams=owned_streams(json.loads(command('pactl','-f','json','list','sink-inputs')),player)
                if streams:
                    for stream in streams:
                        command('pactl','move-sink-input',str(stream['index']),self.sink)
                        routed.append(dict(index=stream['index'],playerPID=player,
                                           previousSink=stream.get('sink'),properties=stream.get('properties',{})))
                    break
            time.sleep(.15)
        if not routed:raise RuntimeError('No Pulse stream for exact test-player executable and private QA path')
        sinks=json.loads(command('pactl','-f','json','list','sinks'))
        sink=next((item for item in sinks if item.get('name')==self.sink),None)
        if sink is None:raise RuntimeError('Owned null sink disappeared before recording')
        all_after=json.loads(command('pactl','-f','json','list','sink-inputs'))
        after=owned_streams(all_after,player)
        if not after or any(str(stream.get('sink'))!=str(sink['index']) for stream in after):
            raise RuntimeError('Owned player stream did not reach private null sink')
        foreign=[stream['index'] for stream in all_after
                 if str(stream.get('sink'))==str(sink['index']) and stream not in after]
        if foreign:raise RuntimeError('Unexpected unrelated stream on private sink: '+str(foreign))
        self.segment+=1
        path=self.out/('yard-mule-native-audio-%02d.wav'%self.segment)
        args=['ffmpeg','-y','-loglevel','error','-f','pulse','-i',self.sink+'.monitor',
              '-t','900','-ar','48000','-ac','2','-c:a','pcm_s16le','-threads','1',str(path)]
        self.log=(self.out/('yard-mule-audio-%02d.log'%self.segment)).open('wb')
        self.recording=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=self.log)
        row=dict(segment=self.segment,file=str(path),run=str(qa.RUN),playerPID=player,
                 qaWrapperPID=qa.pid(),sinkIndex=sink['index'],monitor=self.sink+'.monitor',
                 ownStreams=routed,verifiedStreams=[dict(index=s['index'],sink=s.get('sink')) for s in after],
                 recorderPID=self.recording.pid,startedHostMonotonic=time.monotonic(),
                 startedUTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),command=args)
        self.report['segments'].append(row);self.write()
        time.sleep(.35)
        if self.recording.poll() is not None:raise RuntimeError('Audio recorder stopped during startup')

    def stop_segment(self):
        if self.recording is None:return
        process=self.recording;row=self.report['segments'][-1]
        try:
            if process.poll() is None:
                process.stdin.write(b'q\n');process.stdin.flush()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:process.wait(timeout=3)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
                    self.report['cleanupErrors'].append('Audio encoder needed termination')
            row['recorderRC']=process.returncode
            row['finishedHostMonotonic']=time.monotonic()
            path=Path(row['file'])
            row['probe']=json.loads(command('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)))
            # Stream the PCM measurement; never load a long capture into memory.
            squares=0.;peak=0;count=0
            with wave.open(str(path)) as wav:
                row.update(channels=wav.getnchannels(),rate=wav.getframerate(),samples=wav.getnframes(),
                           seconds=wav.getnframes()/wav.getframerate())
                if wav.getsampwidth()!=2:raise RuntimeError('Expected original PCM16 capture')
                while True:
                    data=wav.readframes(48000)
                    if not data:break
                    values=array.array('h',data)
                    if sys.byteorder!='little':values.byteswap()
                    squares+=sum(float(value)*value for value in values)
                    peak=max(peak,max(abs(value) for value in values));count+=len(values)
            row.update(rms=math.sqrt(squares/count)/32768 if count else 0.,peak=peak/32768)
            digest=hashlib.sha256()
            with path.open('rb') as stream:
                for data in iter(lambda:stream.read(1024*1024),b''):digest.update(data)
            row['sha256']=digest.hexdigest()
            row['audioCheckPass']=process.returncode==0 and row['seconds']>.5 and row['rms']>.00001
            if not row['audioCheckPass']:self.report['cleanupErrors'].append('Audio capture failed or was silent: '+path.name)
        except Exception as error:
            self.report['cleanupErrors'].append('Audio finalization: '+repr(error))
        finally:
            if process.poll() is None:
                process.kill();process.wait(timeout=3)
                self.report['cleanupErrors'].append('Audio encoder forcibly closed in final cleanup')
            if process.stdin:process.stdin.close()
            if self.log:self.log.close()
            self.recording=None;self.log=None;self.write()

    def close(self, remaining_player_pids=()):
        self.stop_segment()
        if remaining_player_pids:
            # Unloading a sink can reroute a surviving stream to the desktop. Keep
            # this isolated sink in that exceptional case and report it for root.
            self.report['cleanupErrors'].append('Private sink retained for surviving owned player PIDs: '+str(remaining_player_pids))
            self.report['retainedModuleId']=self.module
        elif self.module is not None:
            try:
                command('pactl','unload-module',self.module)
                self.report['moduleUnloaded']=True
            except Exception as error:self.report['cleanupErrors'].append('Owned null sink cleanup: '+repr(error))
            self.module=None
        try:
            self.report['defaultsAfter']=dict(sink=command('pactl','get-default-sink'),
                                              source=command('pactl','get-default-source'))
            self.report['defaultsUnchanged']=self.report.get('defaultsBefore')==self.report['defaultsAfter']
        except Exception as error:self.report['cleanupErrors'].append('Default audio device readback: '+repr(error))
        self.report['complete']=bool(self.report['segments']) and not self.report['cleanupErrors']
        self.write()


def main():
    if os.environ.get('MULE_CAPTURE')!='1':raise RuntimeError('Audio capture requires separate MULE_CAPTURE=1 run')
    if os.environ.get('MULE_PHASE','capture')=='resume':raise RuntimeError('Use ordinary capture phase for one continuous audio take')
    os.environ['MULE_PHASE']='capture'
    # Only private QA settings are affected; never write the user's preferences.
    previous_mute=os.environ.get('ATHEN_QA_MUTE');os.environ['ATHEN_QA_MUTE']='0'
    import interface_qa as interface
    import check_karaveen_vehicle as vehicle
    capture=Capture(interface.S.OUT);original=interface.S.launch
    def launch(*args,**kwargs):
        previous_sink=os.environ.get('PULSE_SINK');os.environ['PULSE_SINK']=capture.sink
        try:result=original(*args,**kwargs)
        finally:
            if previous_sink is None:os.environ.pop('PULSE_SINK',None)
            else:os.environ['PULSE_SINK']=previous_sink
        capture.start(interface.qa)
        return result
    code=1
    try:
        capture.open();interface.S.launch=launch
        try:vehicle.main();code=0
        except SystemExit as done:code=done.code if isinstance(done.code,int) else 1
    finally:
        interface.S.launch=original
        remaining=[]
        if interface.qa.RUN is not None:
            remaining=owned_player_pids(Path(interface.qa.EXE),Path(interface.qa.RUN))
            if remaining:
                interface.S.stop()
                remaining=owned_player_pids(Path(interface.qa.EXE),Path(interface.qa.RUN))
        capture.close(remaining)
        if previous_mute is None:os.environ.pop('ATHEN_QA_MUTE',None)
        else:os.environ['ATHEN_QA_MUTE']=previous_mute
    interface.S.ok(capture.report['complete'],'private original native audio captured and owned sink closed',
                   dict(segments=len(capture.report['segments']),errors=capture.report['cleanupErrors']))
    interface.S.report['nativeAudio']=capture.report
    checks=interface.S.report['checks'];failed=sum(not check['passed'] for check in checks)
    interface.S.report.update(passed=not failed,summary='%d/%d passed'%(len(checks)-failed,len(checks)))
    interface.S.save_report()
    return code if code else (0 if capture.report['complete'] else 1)


if __name__=='__main__':sys.exit(main())
