"""Full legacy household check, with one capsule-clear QA route point.

No game source/geometry/assertion change. Retains the failed original91/92 case.
"""
import hashlib
import os
from pathlib import Path
import sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'unity/tools/interface_qa.py').is_file())
sys.path.insert(0,str(ROOT/'unity/tools'))
import check_residential_dressing as legacy
from interface_qa import S


def body():
    if os.environ.get('RESIDENTIAL_SHARED_TABLE') != '1':
        raise ValueError('This reviewed route requires RESIDENTIAL_SHARED_TABLE=1')
    original=legacy.R.walk
    S.report['householdRouteAdjustment']={
        'scope':'One QA point only; existing basket, courtyard, assertions and game package unchanged',
        'originalCase':'districts-r3b-households (91/92,rc1)',
        'originalXZ':[-3.4,-63], 'reviewedXZ':[-3.9,-63],
        'reason':'Saved .35m-radius player capsule intersects old basket at original point;82 samples on revised approach/return have no nonfloor overlap',
        'floorSurvey':str(ROOT/'unity/evidence/districts/20261128/household-floor-readonly-survey.json'),
        'capsuleSurvey':str(ROOT/'unity/evidence/districts/20261128/household-route-capsule-survey.json'),
        'legacySourceSha256':hashlib.sha256(Path(legacy.__file__).read_bytes()).hexdigest(),
        'wrapperSha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    changed=[]
    def reviewed_walk(name,x,z,*args,**kwargs):
        if name=='east_households':
            if (x,z)!=(-3.4,-63):raise ValueError('Legacy household route changed; re-review before using adjustment')
            changed.append(name)
            x=-3.9
        return original(name,x,z,*args,**kwargs)
    legacy.R.walk=reviewed_walk
    try:
        legacy.body()
        if changed!=['east_households']:raise AssertionError('Expected exactly one reviewed route-point change')
    finally:
        legacy.R.walk=original

if __name__=='__main__':S.run(body)
