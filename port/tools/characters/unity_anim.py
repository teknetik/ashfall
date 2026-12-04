"""Parse a Unity legacy .anim (YAML, uncompressed m_RotationCurves / m_PositionCurves / m_ScaleCurves) into key arrays,
and convert Unity-space transform keys back to glTF space (glTFast imports glTF by negating X:
unity position = (-x, y, z), unity rotation = (x, -y, -z, w); the inverse is the same map)."""
import re
import numpy as np

V4 = re.compile(r'\{x: ([^,]+), y: ([^,]+), z: ([^,]+), w: ([^}]+)\}')
V3 = re.compile(r'\{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}')

def parse(path):
    out = {'rotation': {}, 'translation': {}, 'scale': {}}; meta = {}
    section = None; times = []; vals = []
    kinds = {'  m_RotationCurves:': 'rotation', '  m_PositionCurves:': 'translation', '  m_ScaleCurves:': 'scale'}
    with open(path) as f:
        for line in f:
            if line.startswith('  m_') and not line.startswith('    '):
                key = line.rstrip('\n').split(' []')[0]
                section = kinds.get(key)
                if line.startswith('  m_SampleRate:'): meta['sampleRate'] = float(line.split(':')[1])
                if line.startswith('  m_WrapMode:'): meta['wrapMode'] = int(line.split(':')[1])
                if line.startswith('  m_Legacy:'): meta['legacy'] = int(line.split(':')[1])
                if line.startswith('  m_Compressed:'): meta['compressed'] = int(line.split(':')[1])
                if line.startswith('  m_EditorCurves:') and '[]' not in line: meta['hasEditorCurves'] = True
                continue
            if line.startswith('    m_StopTime:'): meta['stopTime'] = float(line.split(':')[1])
            if line.startswith('    m_StartTime:'): meta['startTime'] = float(line.split(':')[1])
            if section is None: continue
            s = line.strip()
            if s.startswith('time:'): times.append(float(s[5:]))
            elif s.startswith('value:'):
                m = (V4 if section == 'rotation' else V3).search(s); vals.append([float(x) for x in m.groups()])
            elif line.startswith('    path:'):
                p = line.split('path:', 1)[1].strip()
                out[section][p] = (np.array(times), np.array(vals)); times, vals = [], []
    return out, meta

def to_gltf(kind, v):
    v = np.array(v, float)
    if kind == 'rotation': v[:, 1] *= -1; v[:, 2] *= -1
    elif kind == 'translation': v[:, 0] *= -1
    return v
