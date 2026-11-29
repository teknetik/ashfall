import subprocess,time
from pathlib import Path
H=Path(__file__).resolve().parent
for _ in range(120):
 if all((H/'production/face'/n/'cams.json').exists() for n in ['grower','mender','child_a','child_b']):break
 time.sleep(5)
else:raise SystemExit('face views not ready; no requests sent')
raise SystemExit(subprocess.call(['uv','run','--offline','--with','pillow','--with','numpy','python',str(H/'finish_faces.py')]))
