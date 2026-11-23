#!/usr/bin/env bash
# Where a build allocates while it loads: gdb is the parent (yama scope 1), and a watcher interrupts at a size.
#   loadstack.sh BUILD_PATH TAG PREFS_DIR(config of an earlier muted probe) [break_at_MB]
# Hard cap without swap, so a runaway player can only kill itself.
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
W=$HOME/.local/state/ward-programme; . "$W/lib.sh"; . "$W/showcase-phase2-20261120/lib2.sh"
EXE=${1:?player}; TAG=${2:?tag}; PREFS=${3:?muted config dir}; AT=${4:-5200}
grep -rqs 'QA.Sound' "$PREFS" || { echo "that config is not muted; not launching"; exit 2; }
O=$R/unity/evidence/burn_zones/20261122/loadstack-$TAG-$(date +%H%M%S); mkdir -p "$O/save"; cp -r "$PREFS" "$O/config"
wait_for_user_player "loadstack"
exec 7>"$W/blender-1.lock"; flock -w 1500 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 1500 8 || exit 92
for i in $(seq 1 60); do [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge 12 ] && break; [ $i = 60 ] && { echo "not 12 GB free; not launching"; exit 93; }; sleep 5; done
cat > "$O/gdb.cmd" <<'G'
set pagination off
set debuginfod enabled off
set print thread-events off
handle SIGPWR SIGXCPU SIG35 SIG36 SIG37 SIG38 SIGUSR1 SIGUSR2 SIGPIPE nostop noprint pass
run
source /home/teknetik/code/ao2-burnzones/art/burn_zones_20261122/unity/whichclass.py
echo \n==== MAIN THREAD ====\n
thread 1
bt 70
echo \n==== ALL THREADS ====\n
thread apply all bt 16
kill
quit
G
U=ward-native-stack-$$
env -u WAYLAND_DISPLAY DISPLAY=:5 XDG_CONFIG_HOME="$O/config" systemd-run --user --scope -q --expand-environment=no --unit="$U" \
  -p OOMPolicy=kill -p MemoryMax=8G -p MemorySwapMax=0 timeout 170 \
  gdb -q -batch -x "$O/gdb.cmd" --args "$EXE" -force-glcore -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 \
  -logFile "$O/Player.log" --athen-qa "$O" --athen-qa-background --athen-save-dir "$O/save" 7>&- 8>&- > "$O/stack.txt" 2>&1 &
J=$!
trap 'systemctl --user kill --signal=SIGKILL "$U.scope" >/dev/null 2>&1' EXIT
CG=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/$U.scope
hit=0
while kill -0 $J 2>/dev/null; do
  if [ $hit = 0 ] && [ -d "$CG" ]; then
    a=$(awk '$1=="anon"{print int($2/1048576)}' "$CG/memory.stat" 2>/dev/null)
    if [ "${a:-0}" -ge "$AT" ]; then
      for p in $(cat "$CG/cgroup.procs" 2>/dev/null); do
        case "$(readlink /proc/$p/exe)" in */AthenHill.x86_64)
          echo "breaking in at ${a} MB, pid $p"
          ps -L -o tid,pcpu,time,comm -p "$p" --sort=-pcpu 2>/dev/null | head -8 | tee "$O/threads.txt"
          kill -INT "$p"; hit=1;;
        esac
      done
    fi
  fi
  sleep .1
done
echo "evidence $O"
