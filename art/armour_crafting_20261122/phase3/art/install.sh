#!/usr/bin/env bash
# phase3/art/install.sh: copy the baked vest and armourfix families into the Unity project, ready for the bench to use.
#
#   art/armour_crafting_20261122/phase3/art/install.sh [--check] [--rollback] [--force]
#
# What it does (files only; no Unity, no scene, no prefab):
#   1. refuses unless validate.py passes (nodes, poses, helpers and params identical to the tested greybox) and both
#      exports are baked (stats.json "nobake": false);
#   2. copies export/<family>.glb and export/parts.json to
#        unity/AthenHill/Assets/AthenHill/Art/Bench/<Family>/<family>.glb and <family>.parts.json
#      (CONTRACT.md section A), with a .meta for the GLB that carries the same glTFast import settings as fixtures.glb
#      and a GUID of its own (written once, kept on later runs so references survive a re-export);
#   3. records what it wrote in art/.../phase3/art/installed.json (rollback removes exactly those files).
# --check: say what would change, change nothing. --force: overwrite a GLB that differs from the last install.
#
# What it does NOT do (the next steps, for whoever owns them):
#   - the bench materials: SteadyHandsBenchInstall20261120's `materials` step makes Bench Surface materials per family
#     from a family list; Vest and Armourfix are not on it yet;
#   - the switch: VestBenchPass20261122 builds both prefabs with spec.sources[family] = "greybox"; set vest and armourfix
#     to "Assets/AthenHill/Art/Bench/Vest/vest.glb" and ".../Armourfix/armourfix.glb", run its prefabs and selftest
#     steps, then the vest natives (192/192, 60/60 on greybox) on a new build.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
DEST="$REPO/unity/AthenHill/Assets/AthenHill/Art/Bench"
TEMPLATE="$DEST/Fixtures/fixtures.glb.meta"
MANIFEST="$HERE/installed.json"
CHECK=0; ROLLBACK=0; FORCE=0
for a in "$@"; do case "$a" in --check) CHECK=1;; --rollback) ROLLBACK=1;; --force) FORCE=1;; *) echo "unknown option $a"; exit 2;; esac; done

if [ $ROLLBACK = 1 ]; then
  [ -f "$MANIFEST" ] || { echo "nothing installed (no $MANIFEST)"; exit 0; }
  python3 - "$MANIFEST" "$CHECK" <<'EOF'
import json, os, sys
m = json.load(open(sys.argv[1])); check = sys.argv[2] == '1'
for f in m['files']:
    for p in (f, f + '.meta'):
        if os.path.exists(p):
            print(('would remove ' if check else 'removed ') + p)
            if not check:
                os.remove(p)
if not check:
    os.remove(sys.argv[1])
EOF
  exit 0
fi

python3 "$HERE/validate.py" vest armourfix
for fam in vest armourfix; do
  python3 -c "import json,sys; s=json.load(open('$HERE/$fam/export/stats.json')); sys.exit(0 if s.get('nobake') is False else 1)" \
    || { echo "$fam: export is not baked (run its build.py without --nobake)"; exit 1; }
done

python3 - "$HERE" "$DEST" "$TEMPLATE" "$MANIFEST" "$CHECK" "$FORCE" <<'EOF'
import hashlib, json, os, shutil, sys, time
here, dest, template, manifest, check, force = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] == '1', sys.argv[6] == '1'
old = json.load(open(manifest)) if os.path.exists(manifest) else {'files': [], 'sha': {}}
files, sha = [], {}
for fam, Cap in (('vest', 'Vest'), ('armourfix', 'Armourfix')):
    d = os.path.join(dest, Cap)
    pairs = [(os.path.join(here, fam, 'export', fam + '.glb'), os.path.join(d, fam + '.glb')),
             (os.path.join(here, fam, 'export', 'parts.json'), os.path.join(d, fam + '.parts.json'))]
    for src, dst in pairs:
        h = hashlib.sha256(open(src, 'rb').read()).hexdigest()
        sha[dst] = h; files.append(dst)
        if os.path.exists(dst):
            cur = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
            if cur == h:
                print('same      ' + os.path.relpath(dst, dest)); continue
            if dst not in old['sha'] or (cur != old['sha'][dst] and not force):
                sys.exit('%s exists and was not written by this script (or was changed since): refusing without --force' % dst)
        print(('would copy ' if check else 'copied    ') + os.path.relpath(dst, dest))
        if not check:
            os.makedirs(d, exist_ok=True); shutil.copyfile(src, dst)
    meta = os.path.join(d, fam + '.glb.meta')
    if not os.path.exists(meta):
        guid = hashlib.md5(('athenhill-armour-phase3-' + fam + '.glb').encode()).hexdigest()
        text = open(template).read().splitlines()
        text[1] = 'guid: ' + guid
        print(('would write ' if check else 'wrote     ') + os.path.relpath(meta, dest) + ' (guid %s, import settings of fixtures.glb)' % guid)
        if not check:
            open(meta, 'w').write('\n'.join(text) + '\n')
if not check:
    json.dump({'installed': time.strftime('%Y-%m-%dT%H:%M:%S'), 'files': files, 'sha': sha}, open(manifest, 'w'), indent=1)
    print('recorded in ' + manifest)
EOF
echo "Next (not done here): Bench Surface materials for Vest and Armourfix, then point VestBenchPass20261122's sources at the GLBs (see the header)."
