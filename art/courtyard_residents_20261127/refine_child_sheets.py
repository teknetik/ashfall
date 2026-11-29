import concurrent.futures,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def run(n):
 p=subprocess.run([sys.executable,str(H/'fal_run.py'),'sheet',n,'--version','v2'],capture_output=True,text=True);print(n,p.stdout,p.stderr,flush=True);return p.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(run,['child_a','child_b']))
raise SystemExit(1 if any(r) else 0)
