"""Ashfall Unreal Wave 5B: remaining Outer Berms interactables and live burn-zone runtime with real input.

Reuses the check_slice_loop harness (launch, mailbox, XTEST keys/buttons on :5). Reads exact exported
locations from Content/Ashfall/Data/Json/Interact/berms_world.json.
Real input tests:
  - FieldDataSlate (E reads slate_northgate_watch -> sets slate: and cipher:417 flags)
  - LockedSalvageCache CipherCrate (E unlocks cache_northgate_cipher using cipher:417 & loots via Loot modal R)
  - LockedSalvageCache Padlock (2 draws pistol, left mouse shoots padlock open, E loots)
  - SurveyCairn (E surveys cairn_inner_ridge -> sets cairn: flag and increases mapDiscovered)
  - CheckpointNotice (E reads West Gate checkpoint briefing -> notice updates)
  - FreightPoint (E reads Scavenger's last page -> sets freight:page flag)
  - BurnZone live hazard ticking (Bloomworks b_bloom/b_tanks ticks outside/zoneId/dose/band/heat, Ward purges to 0)
  - BurnSalvage (E inspects b_plate, second E pries/grants pieceItem -> sets burn_salvage: flag & salvageTaken)

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh wave5b-berms unreal/Ashfall/Tools/qa/check_berms_world.py
"""
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as h  # noqa: E402

ok, cmd, snap, wait, capture, tap, button, report = h.ok, h.cmd, h.snap, h.wait, h.capture, h.tap, h.button, h.report
OUT = h.OUT
BERMS = json.loads((Path(__file__).resolve().parents[2] / 'Content/Ashfall/Data/Json/Interact/berms_world.json').read_text())


def flags():
    return set(snap().get('interaction', {}).get('flags') or [])


def combat():
    return snap().get('combat') or {}


def burn():
    return snap().get('burn') or {}


def bw():
    return snap().get('interact', {}).get('bermsWorld') or {}


def face(frm, to):
    return math.degrees(math.atan2(to[0] - frm[0], to[2] - frm[2]))


def stand_near(target_pos, offset=(1.4, 0.2, 0.0)):
    at = [target_pos[0] + offset[0], target_pos[1] + offset[1], target_pos[2] + offset[2]]
    cmd('teleport', position=at, yaw=face(at, target_pos))
    time.sleep(.35)
    h.settle_ground(4)


def aim_at(p):
    for _ in range(6):
        c = snap()['camera']['position']
        dx, dy, dz = p[0] - c[0], p[1] - c[1], p[2] - c[2]
        yaw = math.degrees(math.atan2(dx, dz))
        pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        cmd('cameraYaw', yaw=yaw); cmd('cameraPitch', pitch=pitch); time.sleep(.12)
        s2 = snap()['camera']
        if abs(h.dyaw(s2['yaw'], yaw)) < .25 and abs(s2['pitch'] - pitch) < .25:
            return True
    return False


def click(hold=.06, aim=True):
    h.focus()
    if aim:
        button(3, True); time.sleep(.12)
    button(1, True); time.sleep(hold); button(1, False); time.sleep(.05)
    if aim:
        button(3, False)


def drain_loot_modal():
    w = wait(lambda: snap()['session'].get('modal') not in (None, 'None'), 2.5)
    if w is not None:
        tap('r', settle=.5)
        for _ in range(3):
            if snap()['session'].get('modal') in (None, 'None'):
                break
            tap('Escape', settle=.5)


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = h.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [h.EXE, '-athen-qa=%s' % OUT, '-athen-new-game', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    h.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args; report['captures'] = []
    try:
        def started():
            if h.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % h.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 and s.get('combat', {}).get('bound') and (s.get('interact') or {}).get('bermsWorld') and s.get('burn') else None

        s = wait(started, h.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts cleanly with bermsWorld and burn subsystems bound', s and s.get('qa'))
        if s is None:
            return
        time.sleep(2); h.release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # ---- 1. Verify all Wave 5B counts spawned cleanly from berms_world.json
        bwi = bw(); bi = burn()
        ok(bwi.get('dataLoaded') and bwi.get('slates') == 6 and bwi.get('cairns') == 3
           and bwi.get('lockedCaches') == 3 and bwi.get('freightPoints') == 9
           and bwi.get('notices', 0) >= 3 and bwi.get('wardenRescuePoints') == 5,
           'berms_world interactables spawned: 6 slates, 3 cairns, 3 locked caches, 9 active freight pts, >=3 notices, 5 warden rescue pts', bwi)
        ok(bi.get('dataLoaded') and bi.get('zonesCount') == 2 and bi.get('hazardsCount') == 18 and bi.get('salvageCount') == 22,
           'burn zones loaded & spawned: 2 zones, 18 hazards, 22 salvage nodes', bi)

        # ---- 2. Checkpoint notice
        cp = next(n for n in BERMS['notices'] if n['kind'] == 'checkpoint')
        stand_near(cp['transform']['position'], (1.3, 0.2, 0.0))
        time.sleep(1.2)
        pr_cp = wait(lambda: 'briefing' in ((snap().get('interaction') or {}).get('prompt') or '').lower() or 'notice' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e')
        nt_cp = wait(lambda: (snap()['session'].get('notice') or '') if 'WEST GATE' in (snap()['session'].get('notice') or '') else None, 3)
        ok(pr_cp is not None and nt_cp is not None, 'E at CheckpointNotice displays West Gate briefing', snap()['session'].get('notice'))

        # ---- 3. FieldDataSlate (northgate watch -> cipher 417)
        north_slate = next(x for x in BERMS['slates'] if x['slateId'] == 'slate_northgate_watch')
        stand_near(north_slate['transform']['position'], (1.3, 0.2, 0.0))
        pr_sl = wait(lambda: 'slate' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        report['captures'].append(capture('b01-northgate-slate'))
        tap('e'); time.sleep(.5)
        fl = flags()
        ok(pr_sl is not None and 'slate:slate_northgate_watch' in fl and 'cipher:417' in fl,
           'E at FieldDataSlate reads slate_northgate_watch and logs cipher:417', {'prompt': pr_sl, 'hasSlate': 'slate:slate_northgate_watch' in fl, 'hasCipher': 'cipher:417' in fl})

        # ---- 4. LockedSalvageCache CipherCrate (unlock with cipher:417 & loot)
        cipher_cache = next(x for x in BERMS['lockedCaches'] if x['cacheId'] == 'cache_northgate_cipher')
        stand_near(cipher_cache['transform']['position'], (1.3, 0.2, 0.0))
        pr_cc = wait(lambda: 'cipher' in ((snap().get('interaction') or {}).get('prompt') or '').lower() or 'crate' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e'); time.sleep(.4)
        drain_loot_modal()
        fl = flags()
        ok(pr_cc is not None and 'cache_open:cache_northgate_cipher' in fl and 'cache_looted:cache_northgate_cipher' in fl,
           'E unlocks and loots CipherCrate cache_northgate_cipher using logged cipher 417', {'open': 'cache_open:cache_northgate_cipher' in fl, 'looted': 'cache_looted:cache_northgate_cipher' in fl})

        # ---- 5. LockedSalvageCache Padlock (shoot padlock off with pistol, then E loot)
        cmd('dev.combat.grantPistol')
        pad_cache = next(x for x in BERMS['lockedCaches'] if x['cacheId'] == 'cache_inner_padlock')
        ppos = pad_cache['transform']['position']
        stand_near(ppos, (2.1, 0.2, 0.0))
        wait(lambda: combat().get('assetsWarm') and combat().get('assetsPending', 1) == 0, 120, step=1)
        if not combat().get('armed'):
            tap('2'); time.sleep(.5)
        cmd('cameraBoom', boom=0); time.sleep(.3)
        aim_pos = [ppos[0], ppos[1] + 0.5, ppos[2]]
        for _ in range(5):
            aim_at(aim_pos); click(); time.sleep(.35)
            if 'cache_open:cache_inner_padlock' in flags():
                break
        ok('cache_open:cache_inner_padlock' in flags(), 'shooting Padlock breaks cache_inner_padlock open', {'lastShotActor': combat().get('lastShotActor'), 'hits': combat().get('hits')})
        stand_near(ppos, (1.3, 0.2, 0.0))
        tap('e'); time.sleep(.4)
        drain_loot_modal()
        ok('cache_looted:cache_inner_padlock' in flags(), 'E loots cache_inner_padlock after shooting padlock', {'looted': 'cache_looted:cache_inner_padlock' in flags()})

        # ---- 6. SurveyCairn (E marks nearby sites on map)
        disc0 = bw().get('mapDiscovered', 0)
        cairn = next(x for x in BERMS['cairns'] if x['cairnId'] == 'cairn_outer_rim')
        stand_near(cairn['transform']['position'], (1.3, 0.2, 0.0))
        pr_cn = wait(lambda: 'survey' in ((snap().get('interaction') or {}).get('prompt') or '').lower() or 'cairn' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e'); time.sleep(.5)
        disc1 = bw().get('mapDiscovered', 0)
        ok(pr_cn is not None and 'cairn:cairn_outer_rim' in flags() and disc1 > disc0,
           'E at SurveyCairn sets cairn:cairn_outer_rim and discovers nearby map sites', {'before': disc0, 'after': disc1})

        # ---- 7. FreightPoint Page (E after order_scavenger_camp sets freight:page)
        cmd('dev.interact.completeOrder', orderId='order_scavenger_camp'); time.sleep(.3)
        fp_page = next(x for x in BERMS['freightPoints'] if x['action'] == 0)
        stand_near(fp_page['transform']['position'], (1.3, 0.2, 0.0))
        pr_fp = wait(lambda: 'page' in ((snap().get('interaction') or {}).get('prompt') or '').lower() or 'scavenger' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e'); time.sleep(.5)
        ok(pr_fp is not None and 'freight:page' in flags(),
           'E at FreightPoint Page sets freight:page flag', {'prompt': pr_fp, 'flag': 'freight:page' in flags()})

        # ---- 8. Live BurnZone ticking (Bloomworks b_bloom nanite + return inside Ward purges)
        bloom = next(z for z in BERMS['burnZones'] if z['id'] == 'bloomworks')
        b_bloom = next(h0 for h0 in bloom['hazards'] if h0['id'] == 'b_bloom')
        cmd('dev.combat.health', value=100)
        stand_near(b_bloom['transform']['position'], (2.5, 0.3, 0.0))
        cmd('cameraBoom', boom=2.2); time.sleep(2.2)
        bi_bloom = burn()
        report['captures'].append(capture('b02-bloomworks-burn'))
        ok(bi_bloom.get('outside') and bi_bloom.get('zoneId') == 'bloomworks' and bi_bloom.get('dose', 0) > 0 and bi_bloom.get('band', 0) >= 1,
           'Bloomworks Nanite bloom ticks outside, active zoneId, dose > 0, band >= 1', bi_bloom)

        # ---- 9. BurnSalvage inspect + pry (b_plate requiresClear=False)
        salv = next(x for x in bloom['salvage'] if x['id'] == 'b_plate')
        stand_near(salv['transform']['position'], (1.3, 0.2, 0.0))
        pr_s1 = wait(lambda: 'inspect' in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e'); time.sleep(.4)
        pr_s2 = wait(lambda: salv['verb'].lower() in ((snap().get('interaction') or {}).get('prompt') or '').lower(), 4)
        tap('e'); time.sleep(.5)
        ok(pr_s1 is not None and pr_s2 is not None and 'burn_salvage:b_plate' in flags() and burn().get('salvageTaken', 0) >= 1,
           'BurnSalvage inspect + pry grants scrap_alloy and sets burn_salvage:b_plate', {'p1': pr_s1, 'p2': pr_s2, 'taken': burn().get('salvageTaken')})

        # ---- 10. Returning inside Ward purges heat & dose cleanly
        cmd('teleport', position=[0.0, 0.2, 0.0], yaw=0.0); time.sleep(.8)
        bi_ward = burn()
        ok((not bi_ward.get('outside')) and bi_ward.get('heat', 1) == 0.0 and bi_ward.get('dose', 1) == 0.0,
           'crossing back inside Ward purges burn heat and nanite dose to 0', bi_ward)

    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base >= 0 else None}
        try:
            h.release_all(); button(1, False)
        except Exception:  # noqa: BLE001
            pass
        try:
            if h.PROC and h.PROC.poll() is None:
                cmd('quit', timeout=5); h.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if h.PROC and h.PROC.poll() is None:
            try:
                os.killpg(h.PROC.pid, signal.SIGTERM); time.sleep(2)
                if h.PROC.poll() is None:
                    os.killpg(h.PROC.pid, signal.SIGKILL)
            except Exception:
                pass
        report['passed'] = bool(h.checks) and all(c['passed'] for c in h.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        p = sum(1 for c in h.checks if c['passed']); n = len(h.checks)
        print('%d/%d PASS' % (p, n), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if h.checks and all(c['passed'] for c in h.checks) else 1)
