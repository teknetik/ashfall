"""Additional conservative ceiling for only this integration's private native scope."""
from pathlib import Path
import json,subprocess,time,sys,datetime
scope,out=sys.argv[1:];assert scope.startswith('ward-native-integration-') and scope.endswith('.scope')
with (Path(out)/'gpu-guard.jsonl').open('a',buffering=1) as f:
 while True:
  try:
   v=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True,timeout=2).strip())
  except Exception as e:
   f.write(json.dumps({'error':str(e),'action':'stop owned scope: GPU monitoring unavailable'})+'\n');subprocess.run(['systemctl','--user','kill','--signal=SIGTERM',scope]);raise SystemExit(96)
  f.write(json.dumps({'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'gpuUsedMiB':v,'ceilingMiB':11000})+'\n')
  if v>=11000:
   subprocess.run(['systemctl','--user','kill','--signal=SIGTERM',scope]);raise SystemExit(95)
  time.sleep(.5)
