from pathlib import Path
import shutil
old=Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128')
new=old.parent/'vehicle-delivery-20261128'
new.mkdir(exist_ok=True)
for name in ['env.sh','pass.sh','build-final.sh','native.sh','ensure-display.sh','cleanup_qa.py']:
    text=(old/name).read_text().replace('ward-programme/karaveen-20261128','ward-programme/vehicle-delivery-20261128').replace('$W/karaveen-20261128','$W/vehicle-delivery-20261128')
    if name=='pass.sh':
        text=text.replace('exec 8>', 'exec 7>"$W/blender-1.lock"; flock -w 7200 7 || exit 92\nexec 8>',1).replace('--steps "$STEPS" 8>&-','--steps "$STEPS" 7>&- 8>&-')
    (new/name).write_text(text);(new/name).chmod(0o755)
shutil.copytree(old/'bin',new/'bin',dirs_exist_ok=True)
live='''#!/usr/bin/env bash
set -u
. /home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128/env.sh
cd "$R"
python3 unity/tools/compile_check.py > "$S/live-compile.log" 2>&1 || exit 90
exec 7>"$W/blender-1.lock";flock -w 7200 7 || exit 92
exec 8>"$W/unity.lock";flock -w 7200 8 || exit 92
wait_for_user_player "vehicle live Editor";wait_gate 9 22 240 || exit 93
settings_keep
run_capped unity 13G 4G timeout 3600 env UNITY_MCP_ALLOW_BATCH=1 "$U" -batchmode -nographics -job-worker-count 2 -projectPath "$R/unity/AthenHill" -logFile "$S/unity-live.log" 7>&- 8>&-
rc=$?
settings_restore
exit "$rc"
'''
(new/'live-editor.sh').write_text(live);(new/'live-editor.sh').chmod(0o755)
print(new)
