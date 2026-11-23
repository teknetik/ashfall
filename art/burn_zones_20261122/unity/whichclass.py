# gdb script: name the managed classes and fields the Loading.Preload thread is deserialising. Reads memory only.
import gdb, struct, re
inf = gdb.selected_inferior()
NAME = re.compile(rb'[A-Za-z_<][\w<>`]{1,80}$')
def word(a):
    try: return struct.unpack('<Q', inf.read_memory(a, 8).tobytes())[0]
    except Exception: return None
def text(p):
    if not p: return None
    try: b = inf.read_memory(p, 96).tobytes().split(b'\0')[0]
    except Exception: return None
    return b.decode() if NAME.match(b) else None
def mono_class(p):
    """A MonoClass keeps name and namespace as two neighbouring char pointers; the offset moves with the build."""
    for off in (0x40, 0x48, 0x50):
        n = text(word(p + off) or 0)
        ns = word(p + off + 8)
        if not n or not ns: continue
        try: s = inf.read_memory(ns, 64).tobytes().split(b'\0')[0]
        except Exception: continue
        if s in (b'AthenHill', b'UnityEngine', b'UnityEngine.Rendering', b'UnityEngine.Rendering.Universal'): return s.decode() + '.' + n
    return None
def mono_field(p):
    n = text(word(p + 8) or 0); parent = word(p + 16)
    if n and parent:
        c = mono_class(parent)
        if c: return c + '::' + n
    return None
for th in inf.threads():
    th.switch()
    if th.name != 'Loading.Preload': continue
    frames = []; f = gdb.newest_frame()
    while f and len(frames) < 18: frames.append(f); f = f.older()
    seen = set()
    for i, f in enumerate(frames[:-1]):
        words = []
        for r in ('rbx', 'rbp', 'r12', 'r13', 'r14', 'r15'):
            try: words.append(int(f.read_register(r)) & (2**64 - 1))
            except Exception: pass
        lo = int(f.read_register('rsp')); hi = int(frames[i + 1].read_register('rsp'))
        for a in range(lo, min(hi, lo + 4096), 8):
            v = word(a)
            if v: words.append(v)
        for v in words:
            if v < 0x10000: continue
            p1 = word(v); p2 = word(p1) if p1 else None
            for kind, name in (('field', mono_field(v)), ('class', mono_class(v)), ('object', mono_class(p2) if p2 else None)):
                if name and (i, name) not in seen:
                    seen.add((i, name)); print('WHICH frame %2d %-6s %s' % (i, kind, name))
