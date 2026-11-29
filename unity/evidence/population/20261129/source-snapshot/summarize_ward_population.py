"""Summarize raw population profiles without erasing failed/partial runs."""
import json,math,re,sys
from pathlib import Path

def read(path):return json.loads(path.read_text())

def run(folder):
    rows=read(folder/'profiles.json');groups={}
    qualification=read(folder/'validation.json') if (folder/'validation.json').exists() else {'populationCostAttributionAllowed':True}
    allowed=qualification['populationCostAttributionAllowed']
    for row in rows:
        match=re.fullmatch(r'(\d+)-n(\d+)-(.+)',row['label'])
        if not match:raise ValueError(row['label'])
        index,total,name=match.groups();groups.setdefault(int(index),dict(total=int(total),samples={} ))['samples'][name]=row
    comparisons=[]
    for index,group in sorted(groups.items()):
        if group['total']==21:continue
        before=groups.get(index-1);after=groups.get(index+1)
        if not before or not after or before['total']!=21 or after['total']!=21:
            comparisons.append(dict(total=group['total'],complete=False,reason='Missing neighbouring baseline; no added-cost conclusion'))
            continue
        for name,row in group['samples'].items():
            if name not in before['samples'] or name not in after['samples']:continue
            b0=before['samples'][name]['summary'];b1=after['samples'][name]['summary'];s=row['summary']
            base50=(b0['p50Ms']+b1['p50Ms'])/2
            comparisons.append(dict(total=group['total'],sample=name,complete=True,candidate=s,
                baselineBefore=b0,baselineAfter=b1,addedMedianMs=s['p50Ms']-base50,
                addedMedianRangeMs=[s['p50Ms']-max(b0['p50Ms'],b1['p50Ms']),s['p50Ms']-min(b0['p50Ms'],b1['p50Ms'])],
                baselineMedianSpreadMs=abs(b0['p50Ms']-b1['p50Ms'])))
    results=[]
    for total in (25,50,100):
        selected=[r for r in comparisons if r['total']==total and r['complete']] if allowed else []
        raw=[(name,row) for group in groups.values() if group['total']==total for name,row in group['samples'].items()]
        if not raw:continue
        matched={r['sample']:r for r in selected}
        walked=[]
        for name,row in raw:
            if not name.endswith('-walk'):continue
            c=row['summary'];m=matched.get(name)
            walked.append(dict(sample=name,fps=c['averageFps'],p50Ms=c['p50Ms'],p95Ms=c['p95Ms'],p99Ms=c['p99Ms'],maxMs=c['maxMs'],
                matched=m is not None,addedMedianMs=m['addedMedianMs'] if m else None,
                baselineSpreadMs=m['baselineMedianSpreadMs'] if m else None,hitches=c['hitchCounts']))
        summaries=[row['summary'] for name,row in raw]
        results.append(dict(total=total,matchedSamples=len(selected),rawSamples=len(raw),walks=walked,
            meanSampleFpsRange=[min(r['averageFps'] for r in summaries),max(r['averageFps'] for r in summaries)],
            addedMedianMsRange=[min(r['addedMedianMs'] for r in selected),max(r['addedMedianMs'] for r in selected)] if selected else None,
            frames=sum(r['frames'] for r in summaries),sampledSeconds=sum(r['seconds'] for r in summaries),
            hitches50=sum(r['hitchCounts']['50'] for r in summaries),hitches100=sum(r['hitchCounts']['100'] for r in summaries),
            worstFrameMs=max(r['maxMs'] for r in summaries),below30Mean=[name for name,row in raw if row['summary']['averageFps']<30]))
    memory=[]
    if (folder/'process-memory.jsonl').exists():
        memory=[json.loads(line) for line in (folder/'process-memory.jsonl').read_text().splitlines() if line.strip()]
    valid=[r for r in memory if 'unavailable' not in r]
    contract=read(folder/'contract.json');sequence=[21 if int(n)==0 else int(n) for n in contract['sequence'].split(',')]
    record=dict(folder=str(folder),contract=contract,qualification=qualification,summary=results,comparisons=comparisons if allowed else [],
        complete=len(groups)==len(sequence) and len(rows)==9*len(sequence) and all(groups.get(i,{}).get('total')==n and len(groups[i]['samples'])==9 for i,n in enumerate(sequence)),
        rawSamples=len(rows),memory=dict(samples=len(memory),validSamples=len(valid),
            peakCurrentBytes=max((r.get('memory.current',0) for r in valid),default=None),
            cgroupRecordedPeakBytes=max((r.get('memory.peak',0) for r in valid),default=None),
            peakSwapBytes=max((r.get('memory.swap.current',0) for r in valid),default=None),
            maxEvents={key:max((r.get('memory.events',{}).get(key,0) for r in valid),default=None) for key in ['high','max','oom','oom_kill']}),
        limits=['Bounded camera/walk samples; no whole-city steady30/default-budget High certification',
                'GPU execution timings unavailable; main-thread timings include waits',
                'Matched21-person baseline uses the same varied routine prototype as candidate populations',
                'Failed build/functional trials are retained separately; this file does not supersede them'])
    (folder/'analysis.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(folder=str(folder),complete=record['complete'],summary=results,memory=record['memory']),indent=2))

if __name__=='__main__':
    for argument in sys.argv[1:]:run(Path(argument))
