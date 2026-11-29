"""Prepare a durable original-media pack and a clearly derived viewing mux.

Default invocation prints a metadata-only plan: no media copies, hashes, probes or
encoding. Root may pass --execute-after-queue only after native/performance jobs
and the successful integrity audit close. Source/destination roots are fixed.
Video is stream-copied, never synthesized/re-encoded/graded. Original PNG/MP4/WAV
and QA metadata remain separately available. The native WAV is trimmed by the
encoder-launch monotonic delta, an approximate viewing alignment, not measured
first-frame/first-sample synchronization. No external service is called.
"""
from datetime import datetime,timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


ROOT=Path(__file__).resolve().parents[3]
STATE=Path('/home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128')
SOURCE=STATE/'native/mule-native-media-day-r2'
OUTPUT=ROOT/'art/karaveen_vehicle_delivery_20261128/review/native-r12'
INTEGRITY=ROOT/'unity/evidence/vehicle_delivery/20261128/integrity-before-promotion.json'
EXPECTED_OFFSET=15.265836984
TIMING_LIMIT='Approximate encoder-launch alignment; first-frame/first-sample latency was not measured.'
REFERENCE_FILES=('report.json','yard-mule-audio-routing.json','vehicle-capture-manifest.json',
                 'mission-voice-events.json','mission-voice-trace.json','worker-contact-trace.json',
                 'vehicle-route-trace.json','vehicle-animation-trace.json')


def utc():return datetime.now(timezone.utc).isoformat()


def read_json(path):return json.loads(Path(path).read_text())


def own_source(path,source):
    path=Path(path).resolve();source=Path(source).resolve()
    if not path.is_relative_to(source):raise ValueError('Media path escapes the fixed source run: '+str(path))
    if not path.is_file():raise FileNotFoundError(path)
    return path


def plan(source=SOURCE):
    source=Path(source)
    report=read_json(source/'report.json');routing=read_json(source/'yard-mule-audio-routing.json')
    captures=read_json(source/'vehicle-capture-manifest.json')
    if report.get('passed') is not True or report.get('summary')!='271/271 passed' or len(report.get('checks',[]))!=271 or not all(check.get('passed') is True for check in report['checks']):
        raise ValueError('Fixed R12 source is not the passing271/271 native media run')
    if len(captures)!=19 or len({row['name'] for row in captures})!=19 or not all(row.get('captured') is True for row in captures):
        raise ValueError('Expected19 distinct completed original PNGs')
    if len(report.get('videos',[]))!=1 or report['videos'][0].get('completed') is not True or report['videos'][0].get('exitCode')!=0:
        raise ValueError('Expected one completed original native-window video')
    if routing.get('complete') is not True or routing.get('defaultsUnchanged') is not True or routing.get('moduleUnloaded') is not True or routing.get('cleanupErrors'):
        raise ValueError('Private audio capture/routing did not complete cleanly')
    if len(routing.get('segments',[]))!=1:raise ValueError('Expected one continuous original native audio take')
    video=report['videos'][0];audio=routing['segments'][0]
    offset=float(video['startedHostMonotonic'])-float(audio['startedHostMonotonic'])
    if not math.isfinite(offset) or abs(offset-EXPECTED_OFFSET)>.00001:
        raise ValueError('Unexpected fixed-run encoder-launch delta: '+str(offset))
    files=[]
    for row in captures:
        name=row['name']
        if Path(name).name!=name:raise ValueError('Capture name is not a plain file stem')
        files.append(dict(source=str(own_source(row['file'],source)),destination='original/png/'+name+'.png',
                          role='original-unedited-native-png',expectedSHA256=row['sha256']))
    files.extend([
        dict(source=str(own_source(video['file'],source)),destination='original/yard-mule-native-01.mp4',role='original-native-window-video'),
        dict(source=str(own_source(audio['file'],source)),destination='original/yard-mule-native-audio-01.wav',
             role='original-native-game-audio',expectedSHA256=audio['sha256']),
    ])
    for name in REFERENCE_FILES:
        files.append(dict(source=str(own_source(source/name,source)),destination='provenance/'+name,
                          role='unaltered-native-qa-metadata'))
    return dict(source=str(source),output=str(OUTPUT),sourceResult=report['summary'],originalPNGs=19,
                sourceVideo=video,sourceAudio=audio,audioTrimSeconds=offset,timingLimit=TIMING_LIMIT,
                videoTreatment='stream copy; no new frames, filters, colour grading or frame interpolation',files=files)


def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        before=os.fstat(stream.fileno())
        for data in iter(lambda:stream.read(1024*1024),b''):digest.update(data)
        after=os.fstat(stream.fileno())
    key=lambda info:(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
    if key(before)!=key(after) or key(before)!=key(Path(path).stat()):raise RuntimeError('Media changed while hashing: '+str(path))
    return digest.hexdigest()


def copy_original(item,output):
    source=Path(item['source']);destination=Path(output)/item['destination']
    source_hash=sha256(source)
    if item.get('expectedSHA256') and source_hash!=item['expectedSHA256']:
        raise RuntimeError('Original no longer matches retained native hash: '+str(source))
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        if sha256(destination)!=source_hash:raise RuntimeError('Refusing to replace different review media: '+str(destination))
    else:
        partial=destination.with_name(destination.name+'.partial')
        with source.open('rb') as src,partial.open('xb') as dst:
            shutil.copyfileobj(src,dst,1024*1024);dst.flush();os.fsync(dst.fileno())
        if sha256(partial)!=source_hash:raise RuntimeError('Copied original hash mismatch: '+str(source))
        shutil.copystat(source,partial);os.replace(partial,destination)
    return dict(**item,sha256=source_hash,bytes=destination.stat().st_size,
                mode=oct(stat.S_IMODE(destination.stat().st_mode)),originalBytesVerified=True)


def probe(path):
    result=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)],
                          check=True,text=True,capture_output=True,timeout=30)
    return json.loads(result.stdout)


def media_contract(video,audio,derived,offset):
    streams=lambda value,kind:[s for s in value['streams'] if s['codec_type']==kind]
    original_video=streams(video,'video');original_audio=streams(audio,'audio')
    if len(original_video)!=1 or streams(video,'audio') or len(original_audio)!=1 or streams(audio,'video'):
        raise ValueError('Originals must be one silent video and one separate audio stream')
    if original_audio[0]['codec_name']!='pcm_s16le' or int(original_audio[0]['sample_rate'])!=48000 or original_audio[0]['channels']!=2:
        raise ValueError('Original native audio is not stereo48kHz PCM16')
    expected=min(float(video['format']['duration']),float(audio['format']['duration'])-offset)
    if expected<=0:raise ValueError('Audio trim leaves no common viewing interval')
    if derived is None:return dict(expectedSeconds=expected,video=original_video[0],audio=original_audio[0])
    v=streams(derived,'video');a=streams(derived,'audio')
    if len(v)!=1 or len(a)!=1 or a[0]['codec_name']!='aac':raise ValueError('Viewing mux must contain one copied video stream and one AAC stream')
    for key in ('codec_name','width','height','avg_frame_rate'):
        if v[0].get(key)!=original_video[0].get(key):raise ValueError('Copied video stream differs: '+key)
    duration=float(derived['format']['duration'])
    if abs(duration-expected)>.4:raise ValueError('Viewing mux duration differs from expected interval: '+str((duration,expected)))
    if int(a[0]['sample_rate'])!=48000 or a[0]['channels']!=2:raise ValueError('Viewing audio format changed unexpectedly')
    return dict(passed=True,expectedSeconds=expected,actualSeconds=duration,
                durationToleranceSeconds=.4,timingLimit=TIMING_LIMIT)


def active_heavy_apps(proc=Path('/proc')):
    apps=[]
    for item in proc.iterdir():
        if not item.name.isdigit():continue
        try:executable=os.readlink(item/'exe')
        except OSError:continue
        if Path(executable).name in ('Unity','blender','Blender','AthenHill.x86_64'):
            apps.append(dict(pid=int(item.name),executable=executable))
    return apps


def execute(prepared,output=OUTPUT,integrity=INTEGRITY):
    audit=read_json(integrity)
    if audit.get('passed') is not True:raise RuntimeError('Successful final pre-promotion integrity report is required first')
    busy=active_heavy_apps()
    if busy:raise RuntimeError('Native/Editor/Blender apps still running: '+str(busy))
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    manifest_path=output/'package-manifest.json'
    previous=read_json(manifest_path) if manifest_path.exists() else {}
    manifest=dict(complete=False,startedUTC=utc(),source=prepared['source'],sourceResult=prepared['sourceResult'],
                  originalPNGs=19,timingLimit=TIMING_LIMIT,audioTrimSeconds=prepared['audioTrimSeconds'],
                  integrityReport=str(integrity),integrityReportSHA256=sha256(integrity),
                  integrityFinishedUTC=audit.get('finishedUTC'),files=[],errors=[])
    def save():manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    save()
    try:
        for item in prepared['files']:
            manifest['files'].append(copy_original(item,output));save()
        video=output/'original/yard-mule-native-01.mp4';audio=output/'original/yard-mule-native-audio-01.wav'
        video_probe=probe(video);audio_probe=probe(audio);offset=prepared['audioTrimSeconds']
        media_contract(video_probe,audio_probe,None,offset)
        viewing=output/'yard-mule-review.mp4';partial=output/'yard-mule-review.partial.mp4'
        args=['ffmpeg','-nostdin','-v','error','-i',str(video),'-ss',format(offset,'.9f'),'-i',str(audio),
              '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','160k','-threads:a','1',
              '-shortest','-movflags','+faststart',str(partial)]
        if viewing.exists():
            old=previous.get('viewingMux',{})
            current_inputs={row['destination']:row['sha256'] for row in manifest['files']}
            old_inputs={row['destination']:row['sha256'] for row in previous.get('files',[])}
            if old_inputs!=current_inputs or old.get('sha256')!=sha256(viewing) or previous.get('audioTrimSeconds')!=offset:
                raise RuntimeError('Refusing to replace an unverified/different existing viewing mux')
        else:
            if partial.exists():raise RuntimeError('Prior partial viewing mux retained; inspect it before retrying')
            with (output/'mux.log').open('w') as log:
                subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=log,timeout=900)
            validation=media_contract(video_probe,audio_probe,probe(partial),offset)
            os.replace(partial,viewing)
        derived_probe=probe(viewing);validation=media_contract(video_probe,audio_probe,derived_probe,offset)
        manifest['originalVideoProbe']=video_probe;manifest['originalAudioProbe']=audio_probe
        manifest['viewingMux']=dict(file=viewing.name,derived=True,sha256=sha256(viewing),bytes=viewing.stat().st_size,
                                   command=args,videoTreatment=prepared['videoTreatment'],audioTreatment='native WAV trimmed by launch delta and encoded to AAC160k with one audio thread',
                                   probe=derived_probe,validation=validation)
        readme=output/'README.md'
        readme.write_text('# Yard Mule native R12 review\n\n'
                          'Original native day run:271/271, with19 unchanged PNGs and separate original window MP4/game WAV under `original/`. '
                          'Unaltered native reports, routing and event/contact traces are under `provenance/`.\n\n'
                          '`yard-mule-review.mp4` is a **derived viewing mux**: original video stream copied without new frames, re-encoding, filters or grading; '
                          'the captured native WAV is trimmed by %.9fseconds and encoded to AAC160k using one audio thread. '%offset+
                          TIMING_LIMIT+' The originals remain available for inspection. Capture is not performance evidence.\n\n'
                          'See `package-manifest.json` for original/source hashes, native routing provenance, ffprobe stream/duration validation and the exact mux command.\n')
        manifest['readmeSHA256']=sha256(readme);manifest['complete']=True
    except Exception as error:
        manifest['errors'].append(repr(error));raise
    finally:
        manifest['finishedUTC']=utc();save()
    return manifest


def main():
    if sys.argv[1:] not in ([],['--execute-after-queue']):
        print('Usage: package_native_review.py [--execute-after-queue]',file=sys.stderr);return 2
    prepared=plan()
    if not sys.argv[1:]:
        print(json.dumps(dict(action='PLAN ONLY; no media reads/copies/probes/encoding',source=prepared['source'],
                              output=prepared['output'],originalPNGs=19,audioTrimSeconds=prepared['audioTrimSeconds'],
                              timingLimit=TIMING_LIMIT,files=prepared['files']),indent=2));return 0
    result=execute(prepared)
    print('PASS durable native review package: '+str(OUTPUT));return 0 if result['complete'] else 1


if __name__=='__main__':sys.exit(main())
