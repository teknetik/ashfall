"""Manifest metadata policy tests with synthetic files only; no native harness."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import generate_profile_manifest as G
import summarize_profiles as S

HERE = Path(__file__).resolve().parent
REAL_QUEUE = Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128/run-r3b-profiles-health-v2.sh')


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=HERE)
        self.base = Path(self.temp.name); self.native = self.base/'native'; self.native.mkdir()
        self.queue = self.base/'run-r3b-profiles-health-v2.sh'; self.queue.write_text(REAL_QUEUE.read_text())
        self.old_root = G.ROOT; G.ROOT = self.base
        self.plan = G.profile_plan(self.queue)
        names = {r['script'] for r in self.plan} | {
            'unity/tools/interface_qa.py','unity/tools/showcase_qa.py',
            'unity/tools/check_residential_greybox.py','unity/evidence/gameplay-v2/20260930-reqa2/qa.py',
            G.DISTRICT+'check_ward_districts.py',G.DISTRICT+'route_contract.py'}
        names |= {str(self.base/n) for n in ['native.sh','run-case-health-v2.sh','run-case-instrumented.sh',
                                           'check_native_health_v2.py','watch_player_pressure.py']}
        sources = {}
        for name in names:
            p = G.paths(self.base,name); p.parent.mkdir(parents=True,exist_ok=True);p.write_text('CPU fixture; never executed\n')
            sources[name] = G.sha(p)
        self.owner = dict(builds={role:dict(buildId=role+'-fixture',sceneSha256=scene,
            executablePath=str(self.base/role/'AthenHill.x86_64'), packageHashes={},identityEvidenceFiles=[])
            for role,scene in G.SCENES.items()},queueSha256=G.sha(self.queue),approvedSourceHashes=sources,
            collectionConditions={'fixtureOnly':True,'capturesDuringSample':False,'videoDuringSample':False,
                'streamingScansDuringSample':False,'displayFixture':'CPU-only fixture','samplerCadenceSeconds':1,
                'concurrentEngineJobs':0})

    def tearDown(self):
        G.ROOT = self.old_root; self.temp.cleanup()

    def save_case(self, name, *, failed=False, vsync=0, workload=100):
        spec = next(p for p in self.plan if p['caseId']==name)
        case = self.native/name; run = case/'run';run.mkdir(parents=True)
        def save(path,value):path.write_text(json.dumps(value))
        report = dict(finished='CPU-fixture-completed',passed=not failed,
            checks=[dict(check='texture diagnostic scans stopped after private budget applied',passed=True)],
            profiles=[dict(camera=s['camera'],hour=s['hour'])for s in spec['samples']if s['kind']=='inherited-camera'],
            matchedWalk={'frames':2})
        save(case/'report.json',report)
        video={'width':1920,'height':1080,'vSync':bool(vsync)}
        save(run/'launch.json',dict(pid=42,video=video,args=[self.owner['builds'][spec['role']]['executablePath'],
                                                         '-force-glcore','--athen-qa',str(run)]))
        save(run/'settings.json',dict(video=video,renderScale=1,msaa=1,shadowDistance=150,textureLimit=0,vSync=vsync,frameLimit=-1))
        save(run/'environment.json',dict(api='OpenGLCore',gpu='CPU fixture only',width=1920,height=1080,actorCount=workload))
        save(run/'texture-streaming-full.json',dict(overrides={'budget':'3072'},global_='unused',**{'global':dict(
            active=True,budgetMB=3072,maxLevelReduction=2,renderersPerFrame=512,addAllCameras=True,
            mipmapLimit=0,discardUnused=False,renderers=workload,currentMB=workload)}))
        save(run/'set-active.json',dict(prefix='Texture streaming probe',active=False,changed=1))
        save(run/'dev-state.json',dict(clock=dict(hour=13.,paused=True)))
        (run/'Player.log').write_text('CPU-only fixture; no engine executed\n')
        save(self.native/(name+'.native-health.json'),dict(passed=True,reportPassed=not failed,nativeRunnerRc=1 if failed else 0,
             nativeFatalMarkers=[],playerLogSha256=G.sha(run/'Player.log')))
        (self.native/(name+'.rc')).write_text('1'if failed else'0')
        (self.native/(name+'.health.rc')).write_text('0')
        (self.native/(name+'.player-pressure.jsonl')).write_text(json.dumps({'pid':42,'memory.max':12,
            'memory.high':10,'memory.swap.max':1,'memory.peak':workload,'memory.events':{'high':workload}})+'\n')
        for sample in spec['samples']:save(case/sample['frameFile'],[{'dt':.016},{'dt':.02}])
        return case

    def test_future_plan_is70_incomplete_and14_refused_pairs(self):
        d=G.generate(self.owner,self.native,self.queue)
        self.assertEqual(d['generation']['plannedCases'],13)
        self.assertEqual(d['generation']['sampleStatuses'],dict(complete=0,failed=0,incomplete=70))
        self.assertEqual(len(d['comparisons']),14)
        self.assertTrue(all(not p['metadataEligible']for p in d['generation']['pairDecisions']))
        self.assertTrue(all(r['frameFile']is None for r in d['samples']))
        S.validate_manifest(d)

    def test_saved_pair_complete_despite_different_workload(self):
        self.save_case('oasis-r5-inherited-profile-a',workload=100)
        self.save_case('districts-r3b-inherited-profile-a',workload=500)
        d=G.generate(self.owner,self.native,self.queue)
        self.assertEqual(d['generation']['sampleStatuses']['complete'],14)
        self.assertEqual(sum(p['metadataEligible']for p in d['generation']['pairDecisions']),7)
        a=S.analyze(d,self.base)
        self.assertEqual(sum(p['comparable']for p in a['comparisons']),7)
        self.assertEqual(d['samples'][0]['observation']['observedPressureMaxEvents'],{'high':100})

    def test_actual_condition_mismatch_is_refused(self):
        self.save_case('oasis-r5-inherited-profile-a')
        self.save_case('districts-r3b-inherited-profile-a',vsync=1)
        d=G.generate(self.owner,self.native,self.queue)
        pairs=d['generation']['pairDecisions'][:7]
        self.assertTrue(all('actual recorded conditions mismatch'in p['reasons']for p in pairs))
        self.assertFalse(any(p['comparable']for p in S.analyze(d,self.base)['comparisons']))

    def test_failed_attempt_frames_retained(self):
        self.save_case('oasis-r5-inherited-profile-a',failed=True)
        d=G.generate(self.owner,self.native,self.queue)
        rows=[r for r in d['samples']if r['caseId']=='oasis-r5-inherited-profile-a']
        self.assertTrue(all(r['status']=='failed'and r['frameFile']for r in rows))
        self.assertEqual(len(d['samples']),70)

    def test_missing_scan_and_freeze_are_not_completed(self):
        case=self.save_case('oasis-r5-inherited-profile-a')
        (case/'run/set-active.json').write_text('{malformed')
        self.owner['queueSha256']=None
        d=G.generate(self.owner,self.native,self.queue)
        self.assertEqual(d['generation']['sampleStatuses']['complete'],0)
        self.assertTrue(d['generation']['savedArtifactReadErrors'])
        self.assertIn('owner queue freeze',d['samples'][0]['failureReason'])

    def test_extra_queue_case_rejected(self):
        self.queue.write_text(self.queue.read_text()+'\nrun unreviewed-case /unreviewed/script.py\n')
        with self.assertRaises(ValueError):G.profile_plan(self.queue)

    def test_owner_named_retry_does_not_replace_failed_attempt(self):
        self.save_case('oasis-r5-inherited-profile-a',failed=True)
        self.owner['additionalAttempts']=[dict(caseId='owner-explicit-retry',plannedCaseId='oasis-r5-inherited-profile-a')]
        d=G.generate(self.owner,self.native,self.queue)
        self.assertEqual(len(d['samples']),77)
        self.assertEqual(sum(r['status']=='failed'for r in d['samples']),7)
        self.assertEqual(sum(r['caseId']=='owner-explicit-retry'for r in d['samples']),7)

    def test_embedded_district_source_mismatch_blocks_completion(self):
        name='districts-r3b-freight-moving-profile-13';case=self.save_case(name)
        report=json.loads((case/'report.json').read_text())
        report.update(movingProfile={'frames':2},districtContract=dict(phase='profile',zones=['freight'],
            scriptSha256='0'*64,routeSha256=self.owner['approvedSourceHashes'][G.DISTRICT+'route_contract.py']))
        (case/'report.json').write_text(json.dumps(report))
        d=G.generate(self.owner,self.native,self.queue)
        row=next(r for r in d['samples']if r['caseId']==name)
        self.assertEqual(row['status'],'incomplete')
        self.assertIn('recorded district phase/zone/source identity mismatch',row['failureReason'])


if __name__=='__main__':unittest.main()
