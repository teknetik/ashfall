"""Post-case native fatal-signature check; complements, never replaces, assertions."""
import hashlib,json,re,sys
from pathlib import Path
case=Path(sys.argv[1]);output=Path(sys.argv[2]);native_rc=int(sys.argv[3])
if output.exists():raise FileExistsError(output)
log=case/'run/Player.log'
layout='modern-run'
if not log.exists() and (case/'Player.log').exists():
 log=case/'Player.log';layout='legacy-root'
markers=[]
patterns=[r'Got a SIG(?:SEGV|ABRT|BUS|ILL)',r'^\s*Native Crash Reporting\s*$',r'XIO:\s+fatal IO error',r'Crash!!!',r'Fatal signal\s+\d+']
if log.exists():
 raw=log.read_bytes();lines=raw.decode(errors='replace').splitlines()
 for i,line in enumerate(lines,1):
  if any(re.search(pattern,line) for pattern in patterns):markers.append({'line':i,'text':line})
else:raw=b''
report_path=case/'report.json';report=json.loads(report_path.read_text()) if report_path.exists() else {}
result={'checkerVersion':'v2-known-legacy-layout','layout':layout,'scope':'Native Player.log fatal-signature review only; separate from assertion/route/pressure acceptance','nativeRunnerRc':native_rc,'playerLog':str(log),'playerLogSha256':hashlib.sha256(raw).hexdigest() if raw else None,'reportSummary':report.get('summary'),'reportPassed':report.get('passed'),'nativeFatalMarkers':markers,'passed':bool(raw) and not markers,'limits':'No signature is not a general crash-free or resource-health certificate. Require successful native assertions/runner, exact package identity and separate pressure evidence.'}
output.write_text(json.dumps(result,indent=2));print(json.dumps({'case':case.name,'nativeLogReviewPassed':result['passed'],'nativeFatalMarkers':len(markers),'runnerRc':native_rc}));sys.exit(0 if result['passed'] else 1)
