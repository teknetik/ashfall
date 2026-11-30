import os
from pathlib import Path
import runpy
import sys
here=Path(__file__).resolve().parent
script=Path(os.environ['ATHEN_TEST_SCRIPT']).resolve()
if script==here/'hauler'/'check_road_hauler.py':
    runpy.run_path(str(here/'hauler'/'driver.py'),run_name='__main__')
elif script==here/'workshop'/'combined_workshop.py':
    sys.path.insert(0,str(script.parent))
    runpy.run_path(str(script),run_name='__main__')
else:
    adapter=here/'pip'/'native-driver.py' if script==here/'pip'/'check_pip_rescue.py' else here/'resident_driver.py'
    runpy.run_path(str(adapter),run_name='__main__')
