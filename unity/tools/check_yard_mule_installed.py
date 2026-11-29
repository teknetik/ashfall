"""Short post-promotion smoke of the normal installed Linux development player.

Root launches serially through vehicle-delivery/native.sh with ATHEN_EXE set to
unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64 and MULE_CAPTURE=0,
MULE_VIDEO=0. Uses a private initial save, not Carl's save. No goto, reset, clock,
inventory/vehicle mutation, profile or capture commands. Camera heading/follow
commands are the existing real-key walking harness's look controls.

Scope: original gate conversation, actual East Gate traversal, one physical
crate loaded by E, seated E entry, Inventory/Pause input blocking, real loaded
steering/forward/reverse/braking, safe animated E exit and walking back through
the gate. Full mission/payment, resume, service and city/range tests are separate.
Exact package byte identity must be established by root's promotion record;
this script verifies the executed installed path and behaviour, not package hashes.
"""
import json
import math
from pathlib import Path
import time

import check_karaveen_vehicle as K

I = S = qa = None
INSTALLED = Path(__file__).resolve().parents[1]/'AthenHill/Builds/batch-final-20261127/AthenHill.x86_64'
GATE_OUT = [[43,0,0],[54,0,0],[80,0,0]]
GATE_HOME = [[80,0,0],[54,0,0],[43,0,0]]


def modal(key, expected, occupied):
    K.brake() if occupied else qa.release_all()
    before = K.read_state(); player = qa.pos()
    qa.tap(key); qa.wait(lambda:qa.state()==expected,5,what=expected+' opens')
    try:
        qa.hold('w',.4); qa.tap('e')
        after=K.read_state()
        K.require(math.dist(before['vehicle']['position'],after['vehicle']['position'])<.04,
                  expected+' blocks vehicle movement',after['vehicle']['position'])
        K.require(math.dist(player,qa.pos())<.04,expected+' blocks player movement',qa.pos())
        K.require(after['vehicle']['occupied'] is occupied,expected+' blocks entry/exit E')
    finally:
        if qa.state()==expected:qa.tap('Escape')
    qa.wait(lambda:qa.state()=='Play',5,what='Play restored after '+expected)


def body():
    K.require(Path(qa.EXE).resolve()==INSTALLED.resolve(),'executes the normal installed player path',str(qa.EXE))
    K.require(not K.CAPTURE and not K.VIDEO,'installed smoke disables capture and encoding')
    save=I.fixture_save(); I.launch(save=save)
    # I.start() also repairs weapon condition through a dev command. This smoke
    # deliberately starts using only the normal menu key instead.
    qa.wait_menu(); qa.focus(); qa.tap('Return')
    qa.wait(lambda:qa.state()=='Play',60,what='installed player reaches Play')
    qa.release_all(); time.sleep(1)
    K.validate_telemetry(K.read_state())
    K.require(math.hypot(qa.pos()[0]-43,qa.pos()[2])<1,'private save starts inside actual East Gate',qa.pos())
    S.report['installedSmokeContract']=dict(executable=str(INSTALLED),privateSave=str(save),
        packageIdentity='root promotion byte-comparison record required separately',
        outboundGate=GATE_OUT,sourceApproach=K.RESUME_SOURCE_ROUTE,loadedDrive=[[83.5,0,12],[80,0,22],[80,0,12]],
        inboundGate=GATE_HOME,teleports=0,debugProgressMutations=0,performanceQualification=False,
        limits='One crate, short loaded drive and original gate conversation; not full mission/payment, resume/service or full city/range coverage.')

    K.prompt_contains('Talk to Vex'); qa.tap('e')
    qa.wait(lambda:qa.state()=='Dialogue',5,what='original Vex dialogue')
    K.require('npc_vex' in S.snap()['session']['spoken'],'original city conversation records Vex')
    before=qa.pos(); qa.hold('w',.35)
    K.require(math.dist(before,qa.pos())<.04,'original dialogue blocks walking')
    qa.tap('Escape'); qa.wait(lambda:qa.state()=='Play',5,what='Play after original dialogue')
    qa.view('follow')
    for point in GATE_OUT+K.RESUME_SOURCE_ROUTE:K.walk_to(point)
    K.approach_station('dispatch')
    K.interact('Take a freight run',lambda state:state['mission']['accepted'],'installed dispatch accepts real E')
    K.carry_and_load(); state=K.read_state()
    K.require(state['mission']['loadedCount']==1 and state['mission']['carriedIndex']<0,'one physical crate secured before installed drive')
    crate=next(crate for crate in K.crates(state) if crate['onVehicle'])
    K.require(math.dist(crate['position'],K.slot('cargoSockets',crate['index'],state)['position'])<.01,
              'installed crate physically seated at vehicle socket',crate)
    K.enter_vehicle()
    modal('Tab','Inventory',True); modal('Escape','Paused',True)
    K.drive_to([80,0,22]); K.drive_to([80,0,12],reverse=True)
    K.require(K.mission()['loadedCount']==1,'short forward/reverse drive preserves secured crate')
    K.exit_vehicle()
    for point in GATE_HOME:K.walk_to(point)
    K.require(S.snap()['player']['grounded'],'restored walking returns grounded inside East Gate',qa.pos())
    modal('Tab','Inventory',False)
    K.require(not K.vehicle()['occupied'] and K.mission()['loadedCount']==1,
              'installed smoke ends outside cab with secured cargo intact')


def main():
    global I,S,qa
    import interface_qa as interface
    I=interface; S=I.S; qa=I.qa; K.I=I; K.S=S; K.qa=qa; K.ok=I.ok
    def checked():
        try:body()
        finally:
            qa.release_all()
            for name,rows in (('installed-driving-trace.json',K.TRACE),('installed-animation-trace.json',K.ANIMATION_TRACE),
                              ('installed-worker-trace.json',K.WORKER_TRACE)):
                (S.OUT/name).write_text(json.dumps(rows,indent=2)+'\n')
    S.run(checked)


if __name__=='__main__':main()
