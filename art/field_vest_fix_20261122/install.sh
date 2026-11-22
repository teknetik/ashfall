#!/usr/bin/env bash
# Install the two normals-only torso pieces through the hero base's own route. Never saves the scene, never commits.
# Usage: install.sh check | install | rollback
#   check     refuses unless Carl's game is closed, the native before captures exist, and the only differences the
#             `files` step could copy are this task's two files
#   install   check, copy out/ over the two hero base sources, `files` through guard.sh, then `verify` alone
#   rollback  the same route with rollback/ (the files as they were on 22 Nov before this task)
set -u
R=$(cd "$(dirname "$0")/../.." && pwd); cd "$R"
D=art/field_vest_fix_20261122; H=art/hero_base_20261120; G=art/npc_rebuild_20261122/unity/guard.sh
S=~/.local/state/ward-programme/steady-hands-20261120
. "$S/lib2.sh"
set +e

check() {
  user_player_running && { echo "refused: Carl's game is running"; return 10; }
  local item
  for item in field_vest warden_plate_carrier; do
    [ -f "unity/evidence/field_vest_fix/20261122/before/$item/conversation-linn.png" ] || { echo "refused: no native before capture for $item"; return 11; }
  done
  python3 -I - <<'P'
import hashlib, json, sys
D = 'art/field_vest_fix_20261122/'; H = 'art/hero_base_20261120/'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
mine = ('TS_FieldVest.glb', 'TS_WardenCarrier.glb'); bad = []
files = json.load(open(H + 'rollback/installed.json'))['files']
for asset in files:
    f = asset.split('/')[-1]
    src = H + ('build/out/' + f if f in ('colonist.glb', 'TS_FPArms.glb') else 'build/out/source/' + f if f.startswith('Player_') else 'armour/out/' + f)
    a, b = sha(src), sha('unity/AthenHill/' + asset)
    if f in mine:
        known = {sha(D + 'out/' + f), sha(D + 'rollback/' + f)}
        if a not in known or b not in known: bad.append(f + ': changed by someone else')
    elif a != b:
        bad.append(f + ': source differs from the project, `files` would overwrite it')
print('refused: ' + '; '.join(bad) if bad else 'check ok: %d files, only the two torso pieces can change' % len(files))
sys.exit(12 if bad else 0)
P
}

apply() {
  check || return $?
  local f
  for f in TS_FieldVest.glb TS_WardenCarrier.glb; do cp --reflink=auto "$D/$1/$f" "$H/armour/out/$f" || return 20; done
  "$G" "$H/unity/install.sh" files || { echo "files step failed: sources and project may differ, see the log"; return 21; }
  "$G" "$S/seq.sh" install "field-vest-$1-verify" AthenHill.Editor.HeroBasePass20261120.RunBatch verify || { echo "verify failed"; return 22; }
  for f in TS_FieldVest.glb TS_WardenCarrier.glb; do
    cmp "$D/$1/$f" "unity/AthenHill/Assets/AthenHill/Art/Armour/TutorialSet/$f" || return 23
  done
  echo "$1 installed and verified"
}

case "${1:-}" in
  check) check ;;
  install) apply out ;;
  rollback) apply rollback ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
