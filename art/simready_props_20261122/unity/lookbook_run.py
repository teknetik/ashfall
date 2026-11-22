"""lookbook.py for native_check.sh, which passes settings by environment: ATHEN_EXE, ATHEN_OUT, LB_CAMS, LB_HOURS."""
import os, pathlib, subprocess, sys
E = os.environ
tool = pathlib.Path(__file__).resolve().parents[3] / 'unity/tools/lookbook.py'
sys.exit(subprocess.call([sys.executable, str(tool), E['ATHEN_OUT'], '--exe', E['ATHEN_EXE'], '--cams', E['LB_CAMS'], '--hours', E.get('LB_HOURS', '13,20.5'), '--sheet']))
