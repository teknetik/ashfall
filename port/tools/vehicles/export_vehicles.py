#!/usr/bin/env python3
"""Export the Karaveen vehicles, the cargo mission, the Mule workshop/journey posts and Pip's rescue points from the saved
Unity scene (read-only YAML) plus the renderers in port/export/scene.json, to port/export/vehicles/vehicles.json.

Unity space throughout (contract section 2): metres, Unity axes, quaternions [x, y, z, w], matrices row-major. The
Unreal importer step `vehicles` converts. Plain python3 + numpy; never launches Unity.

  python3 port/tools/vehicles/export_vehicles.py [--scene-json port/export/scene.json] [--out port/export/vehicles]
"""
import argparse, json, math, re, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'characters'))
import unity_scene as U  # noqa: E402

ROOT = HERE.parents[2]
GUID = {
    'vehicle': '1233041e318705ba18f21ea8579efb93', 'mission': 'e24342669fe857de28857f1c4754f9c7',
    'service': '460e3503715b2ffdaa2878d125aafbe4', 'hauler_service': 'd3c65f81d74f2362bada4e97e5f33cf5',
    'mechanisms': '2beb4820c3288ea7484ff20255433af3', 'lights': 'd29875bc6f893d4e18ceff5a3cf4de57',
    'voice': '22acf514049d51ccab286824c83b2cf8', 'crate': '7947796f79498d9d38d57a57022f9e9e',
    'rescue': '812021d4c11b5cea8f8a74b6658d44d7', 'pip': 'dc222b190be0427f8f35eba8d9974ff3',
    'walker': '50ab82c59e875d11a94119f789ca7c1c', 'journey': '44a111b0da7663ef0b12c1fb2ed4f847',
    'interactable': '5e84c252aa8195609bd9a07158772638',
}
REF = re.compile(r'\{fileID: (-?\d+)(?:, guid: (\w+))?')


def fid_of(raw):
    m = REF.search(raw or '')
    return m.group(1) if m and m.group(1) != '0' else None


def fids(raw):
    return [m.group(1) for m in REF.finditer(raw or '') if m.group(1) != '0']


def num(raw, default=0.0):
    try:
        return float(str(raw).strip())
    except (TypeError, ValueError):
        return default


def vec3(raw):
    return U.vec(raw.strip(), 3) if raw and '{' in raw else None


class Exporter:
    def __init__(self, scene_json):
        self.S = U.Scene()
        self.scene = json.loads(Path(scene_json).read_text())
        self.missing = []

    # ---- transforms
    def tf(self, fid):
        """Transform of a component or GameObject fid (None when unknown)."""
        if not fid or fid not in self.S.d:
            return None
        cls = self.S.cls(fid)
        if cls in ('4', '224'):
            return fid
        if cls == '1':
            return self.S.go_tf.get(fid)
        go = self.S.go_of(fid)
        return self.S.go_tf.get(go) if go else None

    def point(self, fid, frame=None):
        t = self.tf(fid)
        if not t:
            if fid:
                self.missing.append(fid)
            return None
        try:
            M = self.S.world(t)
            path = self.S.path(t)
        except (UnicodeDecodeError, OSError, AttributeError, KeyError):
            # A node inside a model (.glb) prefab instance: the YAML cannot place it. Callers fall back to renderers.
            self.missing.append(fid)
            return None
        return self.point_from(M, path, frame)

    def point_from(self, M, path, frame=None):
        pos, rot, scale = U.mat_to_tr(M)
        out = {'path': path, 'position': pos, 'rotation': rot, 'matrix': M.reshape(-1).tolist()}
        if frame is not None:
            L = np.linalg.inv(frame) @ M
            lp, lr, ls = U.mat_to_tr(L)
            out.update(localPosition=lp, localRotation=lr, localMatrix=L.reshape(-1).tolist())
        return out

    def interactable(self, fid, frame=None):
        p = self.point(fid, frame)
        if not p:
            return None
        if fid in self.S.d and self.S.cls(fid) == '114':
            f = U.fields(self.S.body(fid))
            p['range'] = num(f.get('range'), 2.5)
            p['prompt'] = U.yaml_str(f.get('prompt', '')).strip()
        return p

    def clip(self, raw):
        m = REF.search(raw or '')
        return U.guid_path(m.group(2)) if m and m.group(2) else None

    # ---- renderers under a root path, grouped by moving pivot
    def parts(self, root_path, frame, pivots):
        """pivots: {role: path}; deepest prefix wins. Returns part records with pivot role and matrices."""
        out = []
        prefix = root_path + '/'
        order = sorted(pivots.items(), key=lambda kv: -len(kv[1]))
        for r in self.scene['renderers']:
            if not r['path'].startswith(prefix):
                continue
            M = np.array(r['matrix'], float).reshape(4, 4)
            role = next((k for k, p in order if r['path'] == p.split('#')[0] or r['path'].startswith(p.split('#')[0] + '/')), None)
            base = frame if role is None else self.pivot_world[pivots[role]]
            L = np.linalg.inv(base) @ M
            out.append({'path': r['path'], 'mesh': r['mesh'], 'materials': r['materials'], 'pivot': role,
                        'castShadows': r.get('castShadows', 'on'), 'localMatrix': L.reshape(-1).tolist()})
        return out

    # ---- components
    def vehicles(self):
        result = []
        for fid, f in self.S.behaviours(GUID['vehicle']):
            t = self.S.tf_of_comp(fid)
            frame = self.S.world(t)
            path = self.S.path(t)
            v = {'path': path, 'vehicleId': U.yaml_str(f.get('vehicleId', 'yard_mule')), 'displayName': U.yaml_str(f.get('displayName', ''))}
            pos, rot, _ = U.mat_to_tr(frame)
            v.update(position=pos, rotation=rot, matrix=frame.reshape(-1).tolist())
            for k in ('baseMass', 'motorTorque', 'brakeTorque', 'maxForwardSpeed', 'maxReverseSpeed', 'maxSteerAngle', 'steeringWheelDegrees',
                      'steerRate', 'antiRoll', 'maxExitSpeed', 'entryRange', 'axleReference', 'halfTrack', 'drivingCameraBoom',
                      'drivingCameraMaximum', 'drivingCameraFocusHeight', 'drivingCameraMinimum', 'baseRangeMetres', 'upgradedRangeMetres',
                      'cellRangeMetres', 'upgradedForwardSpeed', 'underbodyProbeY', 'condition', 'fuelMetres', 'entryPriority'):
                v[k] = num(f.get(k))
            v['allowRearDismount'] = f.get('allowRearDismount', '1').strip() == '1'
            for k in ('steeringVehicleAxis', 'savedEnvelopeCentre', 'savedEnvelopeSize', 'bodyQueryCentre', 'bodyQueryHalfSize',
                      'fallbackLeftExit', 'fallbackRightExit', 'fallbackRearExit', 'snapshotBodyHalfSize', 'centreOfMass'):
                v[k] = vec3(f.get(k))
            v['underbodyXs'] = [num(x) for x in re.findall(r'- (-?[\d.]+)', f.get('underbodyXs', ''))]
            v['underbodyZs'] = [num(x) for x in re.findall(r'- (-?[\d.]+)', f.get('underbodyZs', ''))]
            je = f.get('journeyEnvelope', '')
            c = re.search(r'm_Center: \{([^}]*)\}', je); e = re.search(r'm_Extent: \{([^}]*)\}', je)
            if c and e:
                v['journeyEnvelopeCentre'] = U.vec(c.group(1), 3); v['journeyEnvelopeSize'] = [2 * x for x in U.vec(e.group(1), 3)]
            points = {}
            for k in ('seatHip', 'leftHandTarget', 'rightHandTarget', 'leftPedal', 'rightPedal', 'entryStep', 'leftExit', 'rightExit',
                      'cameraTarget', 'depot', 'steeringVisualOverride'):
                p = self.point(fid_of(f.get(k)), frame)
                if p:
                    points[k] = p
            v['points'] = points
            v['entry'] = self.interactable(fid_of(f.get('entry')), frame)
            boxes = []
            for c in self.scene['colliders']:
                if c['type'] != 'box' or c.get('isTrigger') or not c['path'].startswith(path + '/'):
                    continue
                L = np.linalg.inv(frame) @ np.array(c['matrix'], float).reshape(4, 4)
                lin = L[:3, :3]; sc = np.linalg.norm(lin, axis=0)
                centre = (L @ np.array(list(c['center']) + [1.0]))[:3]
                lp, lr, _ = U.mat_to_tr(L)
                boxes.append({'path': c['path'], 'centre': centre.tolist(), 'halfSize': (np.array(c['size']) * sc / 2).tolist(), 'rotation': lr})
            v['bodyBoxes'] = boxes
            motor = fid_of(f.get('motorAudio'))
            if motor:
                af = U.fields(self.S.body(motor)) if motor in self.S.d else {}
                v['motorAudio'] = {'clip': self.clip(af.get('m_audioClip')), 'volume': num(af.get('m_Volume'), 1)}
            # wheels
            wheels = []
            pivots = {}
            for block in re.split(r'\n  - ', '\n' + f.get('wheels', ''))[1:]:
                col = fid_of(re.search(r'collider: (\{[^}]*\})', block).group(1)) if 'collider:' in block else None
                vis = fid_of((re.search(r'visual: (\{[^}]*\})', block) or [None, ''])[1]) if 'visual:' in block else None
                upr = fid_of((re.search(r'upright: (\{[^}]*\})', block) or [None, ''])[1]) if 'upright:' in block else None
                if not col:
                    continue
                wc = U.fields(self.S.body(col))
                spring = wc.get('m_SuspensionSpring', '')
                ff, sf = wc.get('m_ForwardFriction', ''), wc.get('m_SidewaysFriction', '')
                def fr(raw):
                    g = lambda n: num((re.search(n + r': (-?[\d.]+)', raw) or [None, 0])[1])
                    return {'extremumSlip': g('m_ExtremumSlip'), 'extremumValue': g('m_ExtremumValue'), 'asymptoteSlip': g('m_AsymptoteSlip'),
                            'asymptoteValue': g('m_AsymptoteValue'), 'stiffness': g('m_Stiffness')}
                i = len(wheels)
                w = {'index': i, 'collider': self.point(col, frame), 'center': vec3(wc.get('m_Center')), 'radius': num(wc.get('m_Radius')),
                     'suspensionDistance': num(wc.get('m_SuspensionDistance')), 'forceAppPointDistance': num(wc.get('m_ForceAppPointDistance')),
                     'mass': num(wc.get('m_Mass')), 'dampingRate': num(wc.get('m_WheelDampingRate')),
                     'spring': num((re.search(r'spring: (-?[\d.]+)', spring) or [None, 0])[1]),
                     'damper': num((re.search(r'damper: (-?[\d.]+)', spring) or [None, 0])[1]),
                     'targetPosition': num((re.search(r'targetPosition: (-?[\d.]+)', spring) or [None, .5])[1]),
                     'forwardFriction': fr(ff), 'sidewaysFriction': fr(sf)}
                key = (['FL', 'FR', 'ML', 'MR', 'RL', 'RR'] if len(re.split(r'\n  - ', '\n' + f.get('wheels', ''))) - 1 == 6 else ['FL', 'FR', 'RL', 'RR'])[i]
                for role, ref, name in (('visual', vis, 'wheel'), ('upright', upr, 'upright')):
                    p = self.point(ref, frame) if ref else None
                    if not p:
                        # C# Bind: Named("EXPORT_YM_<name>_<key>"); its EXPORT_MESH child sits at identity under it. The
                        # hauler's batches (RH_BATCH_RH_wheel_<key> under RH_EXPORT_RH_<wheel|steer>_<key>) are placed by
                        # their renderer, with the pivot moved onto the wheel collider's axle (local x/z) so spin and
                        # steer turn about the hub.
                        rname = {'wheel': ('/EXPORT_MESH_YM_wheel_%s' % key, '/RH_BATCH_RH_wheel_%s' % key),
                                 'upright': ('/EXPORT_MESH_YM_upright_%s' % key, '/RH_EXPORT_RH_steer_%s/' % key)}[name]
                        r = next((r for r in self.scene['renderers'] if r['path'].startswith(path + '/') and (r['path'].endswith(rname[0]) or rname[1] in r['path'] and (name != 'upright' or 'wheel_' not in r['path']))), None)
                        if r:
                            M = np.array(r['matrix'], float).reshape(4, 4).copy()
                            if name == 'wheel' and w['collider']:
                                L = np.linalg.inv(frame) @ M
                                hub = np.array(w['collider']['localPosition'])
                                L[0, 3], L[2, 3] = hub[0], hub[2]
                                M = frame @ L
                            pivot_path = r['path'].rsplit('/', 1)[0] + ('#hub' if name == 'wheel' else '')
                            p = self.point_from(M, pivot_path, frame)
                    if p:
                        w[role] = p
                        pivots[('wheel_%d' if role == 'visual' else 'upright_%d') % i] = p['path']
                wheels.append(w)
            v['wheels'] = wheels
            steer = points.get('steeringVisualOverride')
            if not steer:
                st = next((r['path'] for r in self.scene['renderers'] if r['path'].startswith(path + '/') and 'steering_input' in r['path']), None)
                if st:
                    pivots['steering'] = st.rsplit('/', 1)[0]
            else:
                pivots['steering'] = steer['path']
            # Road Hauler mechanisms: hinges
            mech = fid_of(f.get('haulerMechanisms'))
            hinges = {}
            if mech and mech in self.S.d:
                mf = U.fields(self.S.body(mech))
                for k in ('leftDoor', 'rightDoor', 'leftService', 'rightService', 'brakePedal', 'throttlePedal'):
                    raw = mf.get(k, '')
                    pv = fid_of((re.search(r'pivot: (\{[^}]*\})', raw) or [None, ''])[1])
                    ax = re.search(r'localAxis: \{([^}]*)\}', raw)
                    od = re.search(r'openDegrees: (-?[\d.]+)', raw)
                    p = self.point(pv, frame) if pv else None
                    if p:
                        hinges[k] = {'pivot': p, 'localAxis': U.vec(ax.group(1), 3) if ax else [0, 1, 0], 'openDegrees': num(od.group(1)) if od else 0}
                        pivots['hinge_' + k] = p['path']
                for k in ('leftDoorSweepCentre', 'rightDoorSweepCentre', 'doorSweepHalfSize'):
                    hinges[k] = vec3(mf.get(k))
                hinges['hingeSpeed'] = num(mf.get('hingeSpeed'), 2.2)
                hinges['servicePost'] = self.interactable(fid_of(mf.get('servicePost')))
                hinges['leftBoardingPath'] = [self.point(x, frame) for x in fids(mf.get('leftBoardingPath'))]
                hinges['rightBoardingPath'] = [self.point(x, frame) for x in fids(mf.get('rightBoardingPath'))]
            v['mechanisms'] = hinges
            self.tf_by_path = {}
            for t2 in self.S.descendants(t):
                if t2.startswith('pi:') or self.S.d[t2][1]:
                    continue  # nodes of model prefab instances are resolved through their renderers
                try:
                    self.tf_by_path[self.S.path(t2)] = t2
                except (UnicodeDecodeError, OSError, AttributeError):
                    pass
            self.pivot_world = {}
            for w in wheels:
                for role in ('visual', 'upright'):
                    if w.get(role) and w[role]['path'] not in self.tf_by_path:
                        self.pivot_world[w[role]['path']] = np.array(w[role]['matrix'], float).reshape(4, 4)
            for k, p in pivots.items():
                if p in self.pivot_world:
                    continue
                if p in self.tf_by_path:
                    self.pivot_world[p] = self.S.world(self.tf_by_path[p])
                else:
                    r = next((r for r in self.scene['renderers'] if r['path'].startswith(p + '/EXPORT_MESH_')), None)
                    if r:
                        self.pivot_world[p] = np.array(r['matrix'], float).reshape(4, 4)
            # Mule suspension (C# AnimateMechanism): arm pivots and shock parts per wheel, placed by their renderers
            # (EXPORT_MESH_* children sit at identity under the glb nodes; shock parts are renderers themselves).
            suspension = []
            for w in wheels:
                key = (['FL', 'FR', 'ML', 'MR', 'RL', 'RR'] if len(wheels) == 6 else ['FL', 'FR', 'RL', 'RR'])[w['index']]
                entry = {'wheel': w['index'], 'arms': [], 'shock': {}}
                for r in self.scene['renderers']:
                    rp = r['path']
                    if not rp.startswith(path + '/'):
                        continue
                    for kind in ('lower', 'upper'):
                        tag = '/EXPORT_MESH_YM_%s_%s_pivot_' % (key, kind)
                        if tag in rp:
                            name = 'arm_%d_%s_%s' % (w['index'], kind, rp.rsplit('_', 1)[-1])
                            pv = rp.rsplit('/', 1)[0]
                            self.pivot_world[pv] = np.array(r['matrix'], float).reshape(4, 4)
                            pivots[name] = pv
                            entry['arms'].append({'pivot': name, 'kind': kind})
                    for part in ('shock_body', 'shock_rod', 'coil', 'shock_foot_mount'):
                        if rp.endswith('/EXPORT_%s_%s' % (key, part)):
                            name = '%s_%d' % (part, w['index'])
                            self.pivot_world[rp + '#node'] = np.array(r['matrix'], float).reshape(4, 4)
                            pivots[name] = rp + '#node'
                            entry['shock'][part] = name
                if entry['arms'] or entry['shock']:
                    suspension.append(entry)
            v['suspension'] = suspension
            pivots = {k: p for k, p in pivots.items() if p in self.pivot_world}
            v['pivots'] = {k: self.point_from(self.pivot_world[p], p, frame) for k, p in pivots.items()}
            v['parts'] = self.parts(path, frame, pivots)
            # lights
            lights = []
            for lf_id, lf in self.S.behaviours(GUID['lights']):
                if self.S.path(self.S.tf_of_comp(lf_id)).startswith(path):
                    for kind, raw in (('headlight', lf.get('headlights', '')), ('service', lf.get('serviceLamp', ''))):
                        for lid in fids(raw):
                            p = self.point(lid, frame)
                            if p:
                                body = self.S.body(lid)
                                p.update(kind=kind, spotAngle=num((re.search(r'm_SpotAngle: (-?[\d.]+)', body) or [None, 60])[1]),
                                         range=num((re.search(r'm_Range: (-?[\d.]+)', body) or [None, 10])[1]),
                                         color=[num(x) for x in re.findall(r'[rgb]: (-?[\d.]+)', (re.search(r'm_Color: \{([^}]*)\}', body) or [None, ''])[1])])
                                lights.append(p)
                    v['headlightIntensity'] = num(lf.get('headlightIntensity'), 2.6)
                    v['serviceIntensity'] = num(lf.get('serviceIntensity'), 1.25)
            v['lights'] = lights
            result.append(v)
        return result

    def _pivot_fids(self, wheels, points, hinges):
        out = []
        for w in wheels:
            for k in ('visual', 'upright'):
                if w.get(k):
                    out.append(self._fid_by_path(w[k]['path']))
        if points.get('steeringVisualOverride'):
            out.append(self._fid_by_path(points['steeringVisualOverride']['path']))
        for k, h in hinges.items():
            if isinstance(h, dict) and h.get('pivot'):
                out.append(self._fid_by_path(h['pivot']['path']))
        return [x for x in out if x]

    def _fid_by_path(self, p):
        if not hasattr(self, '_paths'):
            self._paths = {}
            for fid, (cls, st, body) in self.S.d.items():
                if cls == '4' and not st:
                    self._paths.setdefault(self.S.path(fid), fid)
        return self._paths.get(p)

    def crate(self, fid):
        t = self.S.tf_of_comp(fid)
        f = U.fields(self.S.body(fid))
        frame = self.S.world(t)
        path = self.S.path(t)
        box = next((c for c in self.scene['colliders'] if c['type'] == 'box' and c['path'].startswith(path + '/')), None)
        return {'path': path, 'collider': {'center': box['center'], 'size': box['size'], 'matrix': box['matrix']} if box else None, 'index': int(num(f.get('index'))), 'kilograms': num(f.get('kilograms'), 18), 'halfWidth': num(f.get('halfWidth'), .27),
                'gripHeight': num(f.get('gripHeight'), .26), 'interaction': self.interactable(fid_of(f.get('interaction')) or fid),
                'transform': self.point(t), 'parts': self.parts(path, frame, {})}

    def mission(self):
        for fid, f in self.S.behaviours(GUID['mission']):
            m = {'path': self.S.path(self.S.tf_of_comp(fid))}
            for k in ('rewardCredits', 'handoffReach', 'receiverBayRadius', 'cargoHandlingRange', 'maxHandlingSpeed', 'carryMassKg'):
                m[k] = num(f.get(k))
            m['destinationName'] = U.yaml_str(f.get('destinationName', 'Freight receiving'))
            for k in ('dispatch', 'loadingPoint', 'receiver', 'cancelPost'):
                m[k] = self.interactable(fid_of(f.get(k)))
            m['receiverBay'] = self.point(fid_of(f.get('receiverBay')))
            vf_ = fid_of(f.get('vehicle'))
            mule_frame = self.S.world(self.S.tf_of_comp(vf_)) if vf_ else None
            for k in ('sourceSlots', 'cargoSockets', 'receiverSlots', 'sourceApproaches', 'cargoApproaches', 'receiverApproaches'):
                m[k] = [self.point(x, mule_frame if k.startswith('cargo') else None) for x in fids(f.get(k))]
            m['crates'] = [self.crate(x) for x in fids(f.get('crates'))]
            vf = fid_of(f.get('voice'))
            if vf and vf in self.S.d:
                body = U.fields(self.S.body(vf))
                lines = []
                for block in re.split(r'\n  - ', '\n' + body.get('lines', ''))[1:]:
                    key = re.search(r'key: (.*)', block); text = re.search(r'text: (.*)', block); clip = re.search(r'clip: (\{[^}]*\})', block)
                    lines.append({'key': U.yaml_str(key.group(1)) if key else '', 'text': U.yaml_str(text.group(1)) if text else '',
                                  'clip': self.clip(clip.group(1)) if clip else None})
                m['voice'] = {'speaker': U.yaml_str(body.get('speaker', 'Karaveen dispatch')), 'lines': lines,
                              'voiceGain': num(body.get('voiceGain'), .8), 'repeatedHelpCooldown': num(body.get('repeatedHelpCooldown'), 6)}
            return m
        return None

    def services(self):
        out = {}
        for fid, f in self.S.behaviours(GUID['service']):
            out['mule'] = {k: self.interactable(fid_of(f.get(k))) for k in ('repairPost', 'motorPost', 'recoveryPost')}
        for fid, f in self.S.behaviours(GUID['hauler_service']):
            out['hauler'] = {k: self.interactable(fid_of(f.get(k))) for k in ('repair', 'motor', 'recovery')}
        return out

    def journey(self):
        for fid, f in self.S.behaviours(GUID['journey']):
            ups = []
            for block in re.split(r'\n  - ', '\n' + f.get('upgrades', ''))[1:]:
                g = lambda k: (re.search(r'(?m)^\s*' + k + r': (.*)$', block) or [None, ''])[1]
                ups.append({'id': U.yaml_str(g('id')), 'title': U.yaml_str(g('title')), 'recipe': U.yaml_str(g('recipe')), 'part': U.yaml_str(g('part')),
                            'donor': U.yaml_str(g('donor')), 'brief': U.yaml_str(g('brief')), 'reward': U.yaml_str(g('reward')),
                            'kind': int(num(g('kind'))), 'fittingCredits': int(num(g('fittingCredits'), 10)),
                            'post': self.interactable(fid_of(g('post'))), 'salvage': self.point(fid_of(g('salvage')))})
            return {'upgrades': ups, 'departureBoard': self.interactable(fid_of(f.get('departureBoard'))),
                    'trailEntry': self.point(fid_of(f.get('trailEntry'))), 'expeditionCells': int(num(f.get('expeditionCells'), 10))}
        return None

    def rescue(self):
        # The encounter is a component of a prefab instance ("West Gate robot recovery.prefab"): resolve its fields
        # through the prefab, and place prefab-internal transforms with the instance root's world matrix.
        for fid, (cls, st, body) in self.S.d.items():
            if cls != '114' or not st or ('guid: ' + GUID['rescue']) not in body:
                continue
            inst, src_fid, guid = self.S.stripped_info(fid)
            P = U.prefab(U.guid_path(guid))
            f = U.resolve_fields(self.S, fid)
            for k, (val, ref) in f.get('__overrides', {}).items():
                pass
            root_tf = next(x for x, (c2, st2, b2) in P.d.items() if c2 == '4' and not st2 and re.search(r'\n  m_Father: \{fileID: 0\}', b2))
            ovs = {t: props for (t, g), props in self.S.instance_overrides(inst).items()}
            def pworld(t, P=P, ovs=ovs):
                if t in ('0', None):
                    return np.eye(4)
                b2 = P.body(t)
                def v(k, n):
                    m = re.search(r'\n  ' + k + r': \{([^}]*)\}', b2); base_v = U.vec(m.group(1), n)
                    o = ovs.get(t, {})
                    return [float(o[k + '.' + c][0]) if (k + '.' + c) in o else base_v[i] for i, c in enumerate('xyzw'[:n])]
                L = U.G.trs(v('m_LocalPosition', 3), v('m_LocalRotation', 4), v('m_LocalScale', 3))
                return pworld(P.father(t)) @ L
            base = self.S.instance_world(inst) @ np.linalg.inv(pworld(root_tf))
            def ppoint(ref, base=base, P=P, pworld=pworld):
                r = fid_of(ref)
                if not r or r not in P.d:
                    return None
                t = r if P.cls(r) == '4' else P.go_tf.get(P.go_of(r))
                if not t:
                    return None
                return self.point_from(base @ pworld(t), self.S.instance_name(inst) + '/' + P.path(t))
            def pinteract(ref, P=P):
                p = ppoint(ref)
                r = fid_of(ref)
                if p and r in P.d and P.cls(r) == '114':
                    ff = U.fields(P.body(r)); p['range'] = num(ff.get('range'), 2.5); p['prompt'] = U.yaml_str(ff.get('prompt', '')).strip()
                return p
            r = {'path': self.S.instance_name(inst)}
            for k in ('fieldSeat', 'fieldBay', 'shopSeat', 'shopBay', 'legacyFieldSeat', 'legacyFieldBay', 'feederReel', 'legacyFeederReel', 'brushPart', 'spindlePart'):
                r[k] = ppoint(f.get(k))
            for k in ('brushRack', 'spindleRack', 'shop', 'tray'):
                r[k] = pinteract(f.get(k))
            for k in ('distressCall', 'firstAnswer', 'fieldAnswer', 'linkRequest', 'linkedAnswer', 'waitingAnswer'):
                r[k] = U.yaml_str(f.get(k, ''))
            r['hearingRange'] = num(f.get('hearingRange'), 12); r['parkingRange'] = num(f.get('parkingRange'), 5)
            ov = f.get('__overrides', {})
            c = [num(ov.get('westRoad.m_Center.' + a, (None,))[0]) for a in 'xyz']
            e = [num(ov.get('westRoad.m_Extent.' + a, (None,))[0]) for a in 'xyz']
            wr = f.get('westRoad', '')
            mc = re.search(r'm_Center: \{([^}]*)\}', wr); me = re.search(r'm_Extent: \{([^}]*)\}', wr)
            if mc and me:
                c0, e0 = U.vec(mc.group(1), 3), U.vec(me.group(1), 3)
                c = [c[i] if ('westRoad.m_Center.' + 'xyz'[i]) in ov else c0[i] for i in range(3)]
                e = [e[i] if ('westRoad.m_Extent.' + 'xyz'[i]) in ov else e0[i] for i in range(3)]
                r['westRoadCentre'] = c; r['westRoadSize'] = [2 * x for x in e]
            r['call'] = self.clip(f.get('call'))
            w = ppoint(f.get('walker'))
            r['walker'] = w
            wf_id = fid_of(f.get('walker'))
            if wf_id and wf_id in P.d and P.cls(wf_id) == '114':
                wf = U.fields(P.body(wf_id))
                r['cradle'] = ppoint(wf.get('cradle')); r['strutTravel'] = num(wf.get('strutTravel'), .16)
            return r
        return None

    def rescue_scene(self):
        for fid, f in self.S.behaviours(GUID['rescue']):
            r = {'path': self.S.path(self.S.tf_of_comp(fid))}
            for k in ('fieldSeat', 'fieldBay', 'shopSeat', 'shopBay', 'legacyFieldSeat', 'legacyFieldBay', 'feederReel', 'legacyFeederReel'):
                r[k] = self.point(fid_of(f.get(k)))
            for k in ('brushRack', 'spindleRack', 'shop'):
                r[k] = self.interactable(fid_of(f.get(k)))
            for k in ('brushPart', 'spindlePart'):
                p = self.point(fid_of(f.get(k)))
                if p:
                    p['parts'] = self.parts(p['path'], np.array(p['matrix']).reshape(4, 4), {})
                r[k] = p
            for k in ('distressCall', 'firstAnswer', 'fieldAnswer', 'linkRequest', 'linkedAnswer', 'waitingAnswer'):
                r[k] = U.yaml_str(f.get(k, ''))
            r['hearingRange'] = num(f.get('hearingRange'), 12); r['parkingRange'] = num(f.get('parkingRange'), 5)
            wr = f.get('westRoad', '')
            c = re.search(r'm_Center: \{([^}]*)\}', wr); e = re.search(r'm_Extent: \{([^}]*)\}', wr)
            if c and e:
                r['westRoadCentre'] = U.vec(c.group(1), 3); r['westRoadSize'] = [2 * x for x in U.vec(e.group(1), 3)]
            r['call'] = self.clip(f.get('call'))
            tray = fid_of(f.get('tray'))
            r['tray'] = self.crate(tray) if tray else None
            walker = fid_of(f.get('walker'))
            r['walker'] = self.point(walker)
            if walker and walker in self.S.d:
                wf = U.fields(self.S.body(walker))
                r['cradle'] = self.point(fid_of(wf.get('cradle')))
                r['strutTravel'] = num(wf.get('strutTravel'), .16)
            return r
        return None

    def run(self):
        out = {'schema': 'ashfall-port/vehicles/1', 'scene': str(U.SCENE.relative_to(ROOT)), 'vehicles': self.vehicles(),
               'mission': self.mission(), 'services': self.services(), 'journey': self.journey(), 'rescue': self.rescue()}
        out['missingRefs'] = sorted(set(self.missing))
        return out


GROWERS_WAYPOINTS = [[80, 32], [80, 45], [79, 50], [76, 53.8], [65, 54], [-20, 54], [-28, 54]]
REPAIR_ROOTS = ('Local ground seam repairs', 'Graded western service crossing', 'North wall and Growers ground continuity',
                'Growers western service opening')


def growers_route(data, scene):
    """The provision delivery route (Unity R17 qualification waypoints, art/berms_journey_20261130/native_checks.py
    cargo()) and the ground repairs it relies on, as data for the C++ route follower and its tests."""
    mule = next(v for v in data['vehicles'] if v['vehicleId'] == 'yard_mule')
    depot = mule['points'].get('depot', mule)['position']
    pts = [[depot[0], depot[2]]] + GROWERS_WAYPOINTS
    length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    repairs = [{'path': c['path'], 'type': c['type']} for c in scene['colliders'] if any(k in c['path'] for k in REPAIR_ROOTS)]
    return {'schema': 'ashfall-port/vehicles-route/1', 'source': 'art/berms_journey_20261130/native_checks.py cargo() drive_to waypoints',
            'id': 'growers_delivery', 'start': [depot[0], depot[2]], 'waypoints': GROWERS_WAYPOINTS, 'lengthMetres': round(length, 2),
            'unityRecordedMetres': 147.8,
            'controller': {'arriveRadius': .45, 'maxSpeed': 2.4, 'slowdownGain': .55, 'minCeiling': .3, 'turnErrorDegrees': 25,
                           'turnCeiling': .8, 'steerDeadbandDegrees': 2, 'rechargeBelowMetres': 22},
            'receiverBay': data['mission']['receiverBay']['position'], 'groundRepairs': repairs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene-json', default=str(ROOT / 'port/export/scene.json'))
    ap.add_argument('--out', default=str(ROOT / 'port/export/vehicles'))
    a = ap.parse_args()
    data = Exporter(a.scene_json).run()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'vehicles.json').write_text(json.dumps(data, indent=1))
    route = growers_route(data, json.loads(Path(a.scene_json).read_text()))
    (out / 'growers_route.json').write_text(json.dumps(route, indent=1))
    print('growers route %.2f m, %d ground repair colliders' % (route['lengthMetres'], len(route['groundRepairs'])))
    for v in data['vehicles']:
        print('%-16s parts %3d wheels %d pivots %s' % (v['vehicleId'], len(v['parts']), len(v['wheels']), sorted(v['pivots'])))
    m = data['mission']
    print('mission crates %d voice lines %d' % (len(m['crates']), len(m.get('voice', {}).get('lines', []))) if m else 'no mission')
    print('missing refs', len(data['missingRefs']))


if __name__ == '__main__':
    main()
