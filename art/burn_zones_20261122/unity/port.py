"""Carry this checkout's own changes onto another worktree of the same repository (22 Nov 2026).

  python3 art/burn_zones_20261122/unity/port.py PORT_DIR MAIN_REV

Run from ~/code/ao2-burnzones. A file counts as ours when it differs from what it was when this checkout was made (the
baseline copy in ~/.local/state/ward-programme/burnzones-20261122/baseline for files that were already modified then,
HEAD for the rest). New files are copied; files MAIN_REV left as they were are copied; files both sides changed are
merged three-way (git merge-file, conflict markers left in place and reported). Skipped: evidence, builds, Library and
the scene, which the Editor passes rebuild in the port (see PORT.md). Idempotent: a merged file is not merged twice.
"""
import collections, os, shutil, subprocess, sys, tempfile

PORT, MAIN = sys.argv[1].rstrip('/') + '/', sys.argv[2]
B = os.path.expanduser('~/.local/state/ward-programme/burnzones-20261122/baseline/')
SKIP = ('unity/evidence/', 'unity/AthenHill/Builds/', 'unity/AthenHill/Library/')


def show(rev, f):
    r = subprocess.run(['git', 'show', f'{rev}:{f}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None


changed = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=all', '-z'], capture_output=True).stdout.decode().split('\0')
n = collections.Counter(); log = []
tmp = tempfile.mkdtemp()
for entry in changed:
    f = entry[3:]
    if not f or os.path.isdir(f) or f.startswith(SKIP) or f.endswith('.unity'): n['skipped'] += 1; continue
    cur = open(f, 'rb').read()
    base = open(B + f, 'rb').read() if os.path.exists(B + f) else show('HEAD', f)
    if base == cur: n['not ours'] += 1; continue
    main = show(MAIN, f); dst = PORT + f
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if main == cur: n['already there'] += 1; continue
    if base is None and main is None: shutil.copyfile(f, dst); n['new'] += 1; continue
    if base is None: n['not ours (exists in main)'] += 1; log.append('skip-main ' + f); continue
    if main == base: shutil.copyfile(f, dst); n['ours on unchanged main'] += 1; continue
    if os.path.exists(dst) and open(dst, 'rb').read() != main: n['merged before'] += 1; log.append('merged-before ' + f); continue
    open(tmp + '/base', 'wb').write(base); open(tmp + '/ours', 'wb').write(cur)
    r = subprocess.run(['git', 'merge-file', '-L', 'main', '-L', 'base', '-L', 'burnzones', dst, tmp + '/base', tmp + '/ours'], capture_output=True)
    n['merged' if r.returncode == 0 else 'CONFLICT'] += 1; log.append(('merged ' if r.returncode == 0 else 'CONFLICT ') + f)
print(dict(n)); print('\n'.join(log))
