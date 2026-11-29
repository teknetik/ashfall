#!/usr/bin/env python3
"""Produce only this brief's seven dispatch takes; never install into Assets."""
import argparse, datetime, difflib, importlib.util, json, re, subprocess, urllib.error, urllib.request
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
OLD=load('existing_opening_voice',ROOT/'art/opening_pacing_20261123/voices/voice_lines.py')
L=OLD.linn
VOICE='BuptxElFd80GDtsmyQIU'
MODEL='eleven_multilingual_v2'
FORMAT='mp3_44100_128'
CAP=1800
LINES={
 'accepted':'Three provision crates for Freight. Load them onto the Mule, drive north to receiving, then unload onto the marked pallets. Thirty credits when the whole load is received.',
 'loaded':'All three crates secured. Drive north to Freight receiving and park in the marked bay.',
 'arrival':'Brake on, then step out. Unload each crate onto the marked receiving pallets.',
 'paid':'All three crates received. Thirty credits transferred. Good work.',
 'cancel':"Job stood down. Unpaid crates are back at dispatch. Take the run again when you're ready.",
 'recover':'The Mule is back at dispatch. Secured freight and recorded receipts are retained.',
 'contact_fail':'Move closer and put both feet on clear, level ground before lifting.'
}
SETTINGS=OLD.STANDARD
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def dump(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def record_path(k):return HERE/'source'/f'{k}.json'
def body(k):return {'text':LINES[k],'model_id':MODEL,'voice_settings':SETTINGS}
def headers(r):return {k:r.headers[k] for k in ('request-id','history-item-id','character-cost','x-character-count') if k in r.headers}
def safe_error(exc,key):
    if isinstance(exc,urllib.error.HTTPError):return f'HTTP {exc.code}: '+exc.read().decode(errors='replace')[:400].replace(key,'[REDACTED]')
    return (type(exc).__name__+': '+str(exc)).replace(key,'[REDACTED]')[:400]
def tts(k,key):
    mp3=HERE/'source'/f'{k}.mp3'; rec=record_path(k)
    if rec.exists():
        old=json.loads(rec.read_text())
        if old.get('status')!='complete':raise RuntimeError('Pending/failed request retained; reconcile provider history before retry: '+k)
        assert old['request']==body(k) and old['voice_id']==VOICE and L.sha(mp3)==old['sha256']
        return old
    assert not mp3.exists()
    prior=sum(json.loads(p.read_text()).get('reserved_characters',0) for p in (HERE/'source').glob('*.json'))
    assert prior+len(LINES[k])<=CAP
    row={'key':k,'voice_id':VOICE,'voice_name':'Alfie - Clear & Expressive','model_id':MODEL,'output_format':FORMAT,'request':body(k),'caption_text':LINES[k],'reserved_characters':len(LINES[k]),'started':utc(),'status':'pending'}
    dump(rec,row) # durable before paid POST: no blind retries after interruption
    req=urllib.request.Request(OLD.API+'/text-to-speech/'+VOICE+'?output_format='+FORMAT,data=json.dumps(body(k)).encode(),headers={'xi-api-key':key,'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            row['response']=headers(r);ctype=r.headers.get('Content-Type','');dump(rec,row);audio=r.read()
        assert 'audio' in ctype and len(audio)>1000
        mp3.write_bytes(audio)
        subprocess.run(['ffprobe','-v','error',str(mp3)],check=True)
        row.update(status='complete',finished=utc(),sha256=L.sha(mp3));dump(rec,row);return row
    except BaseException as exc:
        row.update(error=safe_error(exc,key));dump(rec,row);raise RuntimeError(row['error']) from None
def words(t):
    t=re.sub(r'\b30\b','thirty',t.lower());t=re.sub(r'\b3\b','three',t)
    return re.findall(r"[a-z]+(?:'[a-z]+)?",t)
def master_all():
    for k in LINES:
        src=HERE/'source'/f'{k}.mp3'; dst=HERE/'master'/f'{k}.wav'
        if not dst.exists():L.master(src,dst)
    listing=HERE/'review/concat.txt';listing.write_text(''.join("file '"+str(HERE/'master'/f'{k}.wav')+"'\n" for k in LINES))
    combined=HERE/'review/all-lines.wav'
    if not combined.exists():subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy',str(combined)],check=True)
def stt(key):
    rec=HERE/'review/stt.json';wav=HERE/'review/all-lines.wav'
    if rec.exists():
        d=json.loads(rec.read_text());assert d['status']=='complete' and d['wav_sha256']==L.sha(wav);return d
    before=OLD.subscription(key);tts_total=sum(int(json.loads(record_path(k).read_text())['response'].get('character-cost') or len(LINES[k])) for k in LINES)
    # Conservative allowance for one minute-or-less Scribe audit; no repeated paid request.
    assert L.probe(wav)['seconds']<=65 and tts_total+1000<=CAP
    d={'status':'pending','started':utc(),'model_id':'scribe_v1','language_code':'eng','wav_sha256':L.sha(wav),'subscription_before':before,'reserved_credit_allowance':1000};dump(rec,d)
    try:
        transcript=OLD.stt(wav,key);after=OLD.subscription(key)
        expected=' '.join(LINES.values());a=words(expected);b=words(transcript);sm=difflib.SequenceMatcher(None,a,b)
        diffs=[{'op':op,'expected':' '.join(a[i:j]),'heard':' '.join(b[x:y])} for op,i,j,x,y in sm.get_opcodes() if op!='equal']
        d.update(status='complete',finished=utc(),transcript=transcript,expected_text=expected,word_match=sm.ratio(),differences=diffs,subscription_after=after,credits_delta=before['left']-after['left'],pass_check=sm.ratio()>=.97);dump(rec,d);return d
    except BaseException as exc:d.update(error=safe_error(exc,key));dump(rec,d);raise RuntimeError(d['error']) from None
def manifest():
    rows=[]
    for k,t in LINES.items():
        dst=HERE/'master'/f'{k}.wav';r={'key':k,'text':t,'characters':len(t)}
        if record_path(k).exists():r['request_record']='source/'+k+'.json'
        if dst.exists():
            r.update(wav='master/'+k+'.wav',wav_sha256=L.sha(dst),probe=L.probe(dst),levels=L.loudness(dst),silence=L.edges(dst))
            q=r['probe'];lev=r['levels'];edge=r['silence'];r['audio_check_pass']=q['codec']=='pcm_s16le' and q['channels']==1 and q['rate']==44100 and abs(lev['lufs']+20)<=.5 and lev['peak_dbfs']<=-1.9 and edge['lead_s']<=.2 and edge['tail_s']<=.35
        rows.append(r)
    d={'provider':'ElevenLabs','speaker':'Karaveen dispatch (unnamed)','voice_id':VOICE,'voice_name':'Alfie - Clear & Expressive','voice_provenance':'Existing shared professional library voice used for Pell; no new/private clone','model_id':MODEL,'voice_settings':SETTINGS,'character_cap':CAP,'planned_characters':sum(len(t) for t in LINES.values()),'mastering':'Existing Linn master(): trimmed edges, two-pass -20 LUFS/-2 dBTP, mono44.1k PCM16','api_reference':'https://elevenlabs.io/docs/api-reference/text-to-speech/convert','lines':rows}
    dump(HERE/'manifest.json',d)
    (HERE/'transcript.txt').write_text('\n\n'.join(k+'\n'+t for k,t in LINES.items())+'\n')
    return d
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--generate',action='store_true');ap.add_argument('--stt',action='store_true');a=ap.parse_args()
    for d in ('source','master','review'):(HERE/d).mkdir(exist_ok=True)
    assert sum(len(t) for t in LINES.values())<CAP
    key=OLD.credential() if a.generate or a.stt else None
    if a.generate:
        ledger=HERE/'ledger.json'
        if ledger.exists():led=json.loads(ledger.read_text())
        else:led={'started':utc(),'subscription_before':OLD.subscription(key),'character_cap':CAP};dump(ledger,led)
        for k in LINES:tts(k,key);print('TTS',k,'cached/complete',flush=True)
        master_all();led.update(subscription_after_tts=OLD.subscription(key),finished_tts=utc());dump(ledger,led)
    if a.stt:print('STT',stt(key)['word_match'],flush=True)
    d=manifest();print('CHECKS',len(d['lines']),'lines',d['planned_characters'],'characters',sum(bool(r.get('audio_check_pass')) for r in d['lines']),'audio checks pass',flush=True)
if __name__=='__main__':main()
